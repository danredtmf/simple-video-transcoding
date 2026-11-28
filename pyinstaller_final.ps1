# Сборка exe через PyInstaller.
# Перед сборкой положите resources\ffmpeg.exe и resources\ffprobe.exe (install_ffmpeg.ps1).
./venv/Scripts/python.exe -m PyInstaller --windowed --onefile `
--add-binary "./resources/ffmpeg.exe;." `
--add-binary "./resources/ffprobe.exe;." `
--name "Simple Video Transcoding" main.py
