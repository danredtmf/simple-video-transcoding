import pytest

from svt import ffmpeg


def test_formats_have_extension_and_options():
    assert list(ffmpeg.FORMATS) == ['.ogv', '.mp4 (H264)', '.mp4 (H265)']
    for extension, options in ffmpeg.FORMATS.values():
        assert extension.startswith('.')
        assert 'c:v' in options


def test_build_command_order():
    command = ffmpeg.build_command('ffmpeg.exe', 'in.mp4', 'out.mp4', {'c:v': 'libx264', 'c:a': 'aac'})

    assert command[0] == 'ffmpeg.exe'
    assert command[command.index('-i') + 1] == 'in.mp4'
    assert command[command.index('-c:v') + 1] == 'libx264'
    assert command[command.index('-c:a') + 1] == 'aac'
    assert command[command.index('-progress') + 1] == 'pipe:1'
    assert command[-1] == 'out.mp4'


@pytest.mark.parametrize('line, expected', [
    ('frame=42', ('frame', '42')),
    ('out_time_us=1933333', ('out_time_us', '1933333')),
    ('progress=end', ('progress', 'end')),
    ('', None),
    ('no separator here', None),
])
def test_parse_progress_line(line, expected):
    assert ffmpeg.parse_progress_line(line) == expected


@pytest.mark.parametrize('out_time_us, duration, expected', [
    (0, 10.0, 0),
    (5_000_000, 10.0, 50),
    (20_000_000, 10.0, 100),
    (5_000_000, None, None),
    (5_000_000, 0, None),
])
def test_percent(out_time_us, duration, expected):
    assert ffmpeg.percent(out_time_us, duration) == expected
