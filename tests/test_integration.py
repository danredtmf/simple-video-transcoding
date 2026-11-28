"""Проверки на настоящем ffmpeg. Пропускаются, если его нет в PATH."""
import shutil
import subprocess

import pytest

from svt import ffmpeg

pytestmark = pytest.mark.skipif(shutil.which('ffmpeg') is None or shutil.which('ffprobe') is None,
                                reason='ffmpeg/ffprobe не найдены в PATH')


@pytest.fixture(scope='module')
def sample(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp('media') / 'sample.mp4'
    subprocess.run(
        [shutil.which('ffmpeg'), '-hide_banner', '-loglevel', 'error',
         '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=30',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-y', str(path)],
        check=True,
    )
    return str(path)


def test_probe_duration(sample):
    assert ffmpeg.probe_duration(shutil.which('ffprobe'), sample) == pytest.approx(1.0, abs=0.1)


def test_transcode_produces_file_and_progress(sample, tmp_path):
    target = tmp_path / 'out.mp4'
    extension, options = ffmpeg.FORMATS['.mp4 (H264)']
    assert extension == '.mp4'

    command = ffmpeg.build_command(shutil.which('ffmpeg'), sample, str(target), options)
    blocks = list(ffmpeg.run(command))

    assert blocks[-1]['progress'] == 'end'
    assert [int(block['frame']) for block in blocks] == sorted(int(block['frame']) for block in blocks)
    assert all(0 <= ffmpeg.percent(int(block['out_time_us']), 1.0) <= 100 for block in blocks)

    assert target.stat().st_size > 1000
    assert ffmpeg.probe_duration(shutil.which('ffprobe'), str(target)) == pytest.approx(1.0, abs=0.2)


def test_cyrillic_paths(sample, tmp_path):
    folder = tmp_path / 'Видео папка'
    folder.mkdir()
    source = folder / 'вход видео.mp4'
    shutil.copy(sample, source)
    target = folder / 'выход видео.mp4'

    command = ffmpeg.build_command(shutil.which('ffmpeg'), str(source), str(target),
                                   ffmpeg.FORMATS['.mp4 (H264)'][1])
    list(ffmpeg.run(command))

    assert target.stat().st_size > 1000


def test_missing_input_raises_error(tmp_path):
    command = ffmpeg.build_command(
        shutil.which('ffmpeg'), str(tmp_path / 'nope.mp4'), str(tmp_path / 'out.mp4'), {'c:v': 'libx264'},
    )

    with pytest.raises(ffmpeg.TranscodeError) as error:
        list(ffmpeg.run(command))

    assert 'nope.mp4' in str(error.value)


def test_cancel_stops_running_ffmpeg(tmp_path):
    # Медленное кодирование: 10 секунд исходника в libx265.
    source = tmp_path / 'slow.mp4'
    subprocess.run(
        [shutil.which('ffmpeg'), '-hide_banner', '-loglevel', 'error',
         '-f', 'lavfi', '-i', 'testsrc=duration=10:size=1280x720:rate=30',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-y', str(source)],
        check=True,
    )
    command = ffmpeg.build_command(
        shutil.which('ffmpeg'), str(source), str(tmp_path / 'out.mp4'),
        {'c:v': 'libx265', 'preset': 'veryslow'},
    )

    with pytest.raises(ffmpeg.TranscodeError):
        for _ in ffmpeg.run(command):
            ffmpeg.cancel()
