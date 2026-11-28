"""Главное окно приложения."""
from __future__ import annotations

import os
import threading
from pathlib import Path

import PySimpleGUI as sg

from svt import __version__
from svt.ffmpeg import (
    FORMATS, VIDEO_FILE_TYPES, TranscodeError, build_command, cancel,
    find_tool, percent, probe_duration, run,
)

TUTORIAL_TEXT = '''1.1 To select the source video file, click the "Select Input" button
1.2 Locate and select a video file in the window that appears and click the "Open" button
2.1 Select a video format from the "Video Format" list
3.1 To select the export path, click the "Select Path" button (optional)
3.2 Select the directory where you want to save the output video file and click the "Select Folder" button
4.1 Change the output file name in the "Output Name" field (if there is no file with such name and extension in the export directory)
5.1 To start the conversion process, click the "Launch" button
6.1 Wait for the end of the conversion process
7.1 When the conversion process is complete, the program will open the directory where the output file was saved.
\nCongratulations! You know how to use "Simple Video Transcoding"!'''

ABOUT_TEXT = f'''Simple Video Transcoding
Version {__version__}
Author: DanRedTMF'''

# Элементы, которые блокируются на время кодирования.
_INTERACTIVE = ('-INPUT-', '-INPUT-BROWSE-', '-FORMAT-', '-OUTPUT-', '-OUTPUT-BROWSE-', '-NAME-', '-LAUNCH-')

def _layout() -> list[list]:
    return [
        [sg.Menu([['Info', ['Tutorial', 'About']]])],
        [
            sg.Text('Input File:', size=(12, 1)),
            sg.Input(readonly=True, key='-INPUT-', enable_events=True),
            sg.FileBrowse('Select Input', target='-INPUT-', key='-INPUT-BROWSE-',
                          file_types=VIDEO_FILE_TYPES, enable_events=True),
        ],
        [
            sg.Text('Video Format:', size=(12, 1)),
            sg.Combo(list(FORMATS), readonly=True, enable_events=True, key='-FORMAT-'),
        ],
        [
            sg.Text('Output Path:', size=(12, 1)),
            sg.Input(readonly=True, key='-OUTPUT-', enable_events=True),
            sg.FolderBrowse('Select Path', target='-OUTPUT-', key='-OUTPUT-BROWSE-', enable_events=True),
        ],
        [
            sg.Text('Output Name:', size=(12, 1)),
            sg.Input(key='-NAME-', enable_events=True),
            sg.Button('Launch', key='-LAUNCH-'),
        ],
        [
            sg.Text('Progress:', size=(12, 1), key='-PROGRESS-INFO-'),
            sg.ProgressBar(100, orientation='h', expand_x=True, size=(0, 20), key='-PROGRESS-BAR-'),
        ],
    ]


def main() -> None:
    sg.theme('dark grey 2')
    window = sg.Window('Simple Video Transcoding', _layout(), modal=True, finalize=True)

    duration: float | None = None
    output_dir = ''
    current_output = ''
    busy = False
    closing = threading.Event()

    while True:
        event, values = window.read()

        if event in (sg.WIN_CLOSED, None):
            closing.set()
            cancel()  # не оставляем ffmpeg работать после закрытия окна
            break

        if event in ('-INPUT-', '-INPUT-BROWSE-', '-OUTPUT-', '-OUTPUT-BROWSE-'):
            _fill_defaults(window, values)
        elif event == 'Tutorial':
            window.disappear()
            sg.Window('Tutorial', [[sg.Text(TUTORIAL_TEXT)]], modal=True,
                      disable_minimize=True).read(close=True)
            window.reappear()
        elif event == 'About':
            window.disappear()
            sg.Window('About', [[sg.Text(ABOUT_TEXT, justification='center')]], modal=True, size=(225, 70),
                      element_justification='center', disable_minimize=True).read(close=True)
            window.reappear()
        elif event == '-PROGRESS-':
            block = values['-PROGRESS-']
            value = percent(int(block.get('out_time_us') or 0), duration)
            window['-PROGRESS-BAR-'].update(current_count=value or 0)
            window['-PROGRESS-INFO-'].update(_progress_text(block, value))
        elif event == '-DONE-':
            busy = False
            _set_enabled(window, True)
            window['-PROGRESS-BAR-'].update(current_count=100)
            window['-PROGRESS-INFO-'].update('Progress: 100%')
            if output_dir and os.name == 'nt':
                os.startfile(output_dir)
        elif event == '-FAILED-':
            busy = False
            _set_enabled(window, True)
            window['-PROGRESS-BAR-'].update(current_count=0)
            window['-PROGRESS-INFO-'].update('Progress:')
            try:  # недописанный файл блокировал бы повторный запуск
                if current_output:
                    Path(current_output).unlink(missing_ok=True)
            except OSError:
                pass
            sg.popup('Error!', values['-FAILED-'])
        elif event == '-LAUNCH-':
            if busy:
                continue

            source = values['-INPUT-']
            label = values['-FORMAT-']
            name = values['-NAME-'].strip()
            out_dir = values['-OUTPUT-']

            error = _validate(source, label, name, out_dir)
            if error:
                sg.popup('Error!', error)
                continue

            extension, options = FORMATS[label]
            if name.lower().endswith(extension):
                name = name[:-len(extension)]
            target = Path(out_dir) / f'{name}{extension}'
            if target.exists():
                sg.popup('Error!', 'Output file name already exists!')
                continue

            try:
                ffmpeg, ffprobe = find_tool('ffmpeg'), find_tool('ffprobe')
                duration = probe_duration(ffprobe, source)
            except (FileNotFoundError, TranscodeError) as error:
                sg.popup('Error!', str(error))
                continue

            output_dir = str(target.parent)
            current_output = str(target)
            busy = True
            _set_enabled(window, False)
            window['-PROGRESS-BAR-'].update(current_count=0)
            window['-PROGRESS-INFO-'].update('Progress: 0%')
            _start(window, build_command(ffmpeg, source, str(target), options), closing)

    window.close()


def _validate(source: str, label: str, name: str, out_dir: str) -> str | None:
    """Возвращает текст ошибки или None, если всё готово к запуску."""
    if not source or not Path(source).is_file():
        return 'Input file does not exist!'
    if label not in FORMATS:
        return 'Select a video format!'
    if not out_dir:
        return 'Select an output path!'
    if not name:
        return 'Enter an output file name!'
    return None


def _fill_defaults(window: sg.Window, values: dict) -> None:
    """Подставляет имя и папку выходного файла, если пользователь их ещё не задал."""
    source = values['-INPUT-']
    if not source:
        return
    if not values['-NAME-']:
        window['-NAME-'].update(Path(source).stem)
    if not values['-OUTPUT-']:
        window['-OUTPUT-'].update(str(Path(source).parent))


def _progress_text(block: dict[str, str], value: int | None) -> str:
    if value is None:
        return f"Progress: {block.get('out_time', '')}".strip()
    return f'Progress: {value}%'


def _set_enabled(window: sg.Window, enabled: bool) -> None:
    for key in _INTERACTIVE:
        window[key].update(disabled=not enabled)


def _start(window: sg.Window, command: list[str], closing: threading.Event) -> None:
    """Кодирует в отдельном потоке и присылает события в окно."""

    def worker() -> None:
        try:
            for block in run(command):
                if closing.is_set():
                    return
                window.write_event_value('-PROGRESS-', block)
            if not closing.is_set():
                window.write_event_value('-DONE-', None)
        except Exception as error:  # любая ошибка должна дойти до пользователя
            if not closing.is_set():
                window.write_event_value('-FAILED-', str(error))

    threading.Thread(target=worker, daemon=True).start()
