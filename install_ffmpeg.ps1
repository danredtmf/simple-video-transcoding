# Кладёт ffmpeg.exe и ffprobe.exe в resources/ рядом с проектом.
# Если ffmpeg уже есть в PATH, этот шаг можно пропустить.
$resources = Join-Path $PSScriptRoot 'resources'
$ffmpeg_exe = Join-Path $resources 'ffmpeg.exe'
$ffprobe_exe = Join-Path $resources 'ffprobe.exe'

if ((Test-Path $ffmpeg_exe) -and (Test-Path $ffprobe_exe)) {
    Write-Host 'FFmpeg already installed.' -ForegroundColor Green
    return
}

$zip = Join-Path $resources 'ffmpeg.zip'
New-Item -Path $resources -ItemType Directory -Force | Out-Null

Write-Host 'Downloading FFmpeg...' -ForegroundColor Green
Invoke-WebRequest -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile $zip

Write-Host 'Unpacking...' -ForegroundColor Green
Expand-Archive -Path $zip -DestinationPath $resources -Force
$bin = Join-Path (Get-ChildItem -Path $resources -Directory -Filter 'ffmpeg-*' | Select-Object -First 1).FullName 'bin'
Copy-Item (Join-Path $bin 'ffmpeg.exe') $resources -Force
Copy-Item (Join-Path $bin 'ffprobe.exe') $resources -Force

Remove-Item (Split-Path $bin) -Recurse -Force
Remove-Item $zip -Force
Write-Host 'Done: resources\ffmpeg.exe, resources\ffprobe.exe' -ForegroundColor Green
