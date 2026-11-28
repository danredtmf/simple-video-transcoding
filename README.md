# Simple Video Transcoding

Перекодирование видео в OGV (Theora), MP4 (H.264) и MP4 (H.265) в пару кликов. Обёртка над `ffmpeg` с прогресс-баром.

Целевая платформа - Windows.

## Что нужно

- Python 3.11+ (проверено на 3.13)
- `ffmpeg` и `ffprobe` - либо в `PATH`, либо в `resources/` рядом с программой

## Запуск из исходников

```powershell
python -m venv venv
./venv/Scripts/activate.ps1
pip install -r requirements.txt
python -m svt
```

Если `ffmpeg` не установлен глобально, положите его в проект:

```powershell
./install_ffmpeg.ps1
```

## Тесты

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

Интеграционные тесты сами генерируют видео через `ffmpeg` и пропускаются, если его нет.

## Сборка exe

Установите зависимости сборки и убедитесь, что в `resources/` лежат `ffmpeg.exe` и `ffprobe.exe`.

**PyInstaller:**

```powershell
./pyinstaller_final.ps1
```

**Nuitka** (быстрее работает, дольше собирается). Нужны компоненты из `Visual Studio Installer`:

![](https://github.com/danredtmf/simple-video-transcoding/blob/main/readme-images/vsi-req.jpg)

Верхняя часть галочек ставится автоматически вместе с `Desktop Development with C++`. Сборка идёт через компилятор MSVC из этого набора, отдельный Clang не нужен. При необходимости поправьте `--company-name` и `--product-version` в `nuitka_final.ps1` и запустите:

```powershell
./nuitka_final.ps1
```

## Зависимости

Единственная runtime-зависимость - `PySimpleGUI` 6.x (LGPLv3). `ffmpeg` вызывается через `subprocess`, поэтому `python-ffmpeg`, `pymediainfo`, `psutil` и `pywin32` больше не нужны.
