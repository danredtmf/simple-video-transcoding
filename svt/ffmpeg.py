"""Всё, что связано с ffmpeg: поиск утилит, команда, разбор прогресса."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

# Подпись в интерфейсе -> (расширение выходного файла, опции ffmpeg).
FORMATS: dict[str, tuple[str, dict[str, str]]] = {
    '.ogv': ('.ogv', {'c:v': 'libtheora', 'q:v': '0', 'c:a': 'libvorbis', 'q:a': '0'}),
    '.mp4 (H264)': ('.mp4', {'c:v': 'libx264', 'c:a': 'aac'}),
    '.mp4 (H265)': ('.mp4', {'c:v': 'libx265', 'c:a': 'aac'}),
}

VIDEO_FILE_TYPES = (('Video Files', ('*.mp4', '*.ogv', '*.mkv')),)

_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

# Ключи, которые ffmpeg пишет при `-progress pipe:1`. Всё остальное в потоке - сообщения об ошибках.
_PROGRESS_KEYS = frozenset({
    'frame', 'fps', 'stream_0_0_q', 'bitrate', 'total_size',
    'out_time_us', 'out_time_ms', 'out_time',
    'dup_frames', 'drop_frames', 'speed', 'progress',
})

_current: subprocess.Popen | None = None


class TranscodeError(RuntimeError):
    """ffmpeg завершился с ошибкой."""


def find_tool(name: str) -> str:
    """Возвращает путь к `ffmpeg`/`ffprobe`: сначала ищет рядом с программой, затем в PATH."""
    filename = f'{name}.exe' if os.name == 'nt' else name
    module_dir = Path(__file__).resolve().parent
    for root in (module_dir, module_dir.parent, Path(sys.executable).parent, Path(sys.argv[0]).resolve().parent):
        for candidate in (root / filename, root / 'resources' / filename):
            if candidate.is_file():
                return str(candidate)

    found = shutil.which(name)
    if found:
        return found
    raise FileNotFoundError(f'{name} не найден. Положите его рядом с программой или добавьте в PATH.')


def probe_duration(ffprobe: str, path: str) -> float | None:
    """Длительность файла в секундах. None, если ffprobe её не сообщил."""
    result = subprocess.run(
        [ffprobe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', path],
        capture_output=True, text=True, encoding='utf-8', errors='replace',
        creationflags=_NO_WINDOW, timeout=30,
    )
    if result.returncode != 0:
        raise TranscodeError(result.stderr.strip() or f'ffprobe завершился с кодом {result.returncode}')
    try:
        return float(json.loads(result.stdout)['format']['duration'])
    except (KeyError, TypeError, ValueError):
        return None


def build_command(ffmpeg: str, input_path: str, output_path: str,
                  options: dict[str, str]) -> list[str]:
    """Собирает команду ffmpeg с машиночитаемым прогрессом в stdout."""
    command = [
        ffmpeg, '-hide_banner', '-nostdin', '-loglevel', 'error', '-y',
        '-i', input_path,
        '-progress', 'pipe:1', '-nostats',
    ]
    for key, value in options.items():
        command += [f'-{key}', value]
    command.append(output_path)
    return command


def parse_progress_line(line: str) -> tuple[str, str] | None:
    """Разбирает строку `key=value`. None, если строка не в этом формате."""
    key, separator, value = line.strip().partition('=')
    if not separator or not key:
        return None
    return key, value


def percent(out_time_us: int, duration: float | None) -> int | None:
    """Процент готовности. None, если длительность неизвестна."""
    if not duration or duration <= 0:
        return None
    return max(0, min(100, round(out_time_us / 1_000_000 / duration * 100)))


def cancel() -> None:
    """Прерывает текущее кодирование, если оно идёт."""
    if _current is not None:
        _current.kill()


def run(command: list[str]) -> Iterator[dict[str, str]]:
    """Запускает ffmpeg и отдаёт блоки прогресса. При ошибке бросает TranscodeError.

    stderr слит в stdout: так два потока не блокируют друг друга, а строки,
    не похожие на прогресс, складываются в текст ошибки.
    """
    global _current

    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace', bufsize=1,
        creationflags=_NO_WINDOW,
    )
    _current = process
    assert process.stdout is not None

    block: dict[str, str] = {}
    errors: list[str] = []
    try:
        for raw in process.stdout:
            line = raw.strip()
            if not line:
                continue

            parsed = parse_progress_line(line)
            if parsed is None or parsed[0] not in _PROGRESS_KEYS:
                errors.append(line)
                continue

            key, value = parsed
            block[key] = value
            if key == 'progress':
                yield block
                block = {}

        process.wait()
    finally:
        _current = None

    if process.returncode:
        raise TranscodeError('\n'.join(errors[-20:]) or f'ffmpeg завершился с кодом {process.returncode}')
