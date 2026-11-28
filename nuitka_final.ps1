# Сборка exe через Nuitka. Требуется Visual Studio Build Tools (Desktop Development with C++) - см. README.
# Перед сборкой положите resources\ffmpeg.exe и resources\ffprobe.exe (install_ffmpeg.ps1).
# --company-name подставьте своё, если будете распространять программу.
./venv/Scripts/python.exe -m nuitka --windows-console-mode=disable --standalone --onefile --enable-plugin=tk-inter `
--include-data-files=./resources/ffmpeg.exe=ffmpeg.exe `
--include-data-files=./resources/ffprobe.exe=ffprobe.exe `
--nofollow-import-to=pytest `
--company-name="DanRedTMF" `
--product-name="Simple Video Transcoding" `
--product-version="1.1.0" `
--output-filename="Simple Video Transcoding" `
--output-dir="dist-nuitka" `
--assume-yes-for-downloads `
--jobs=6 `
main.py
