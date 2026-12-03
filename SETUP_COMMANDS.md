# Setup Commands

This file contains the commands needed to prepare MP3 Downloader on Windows,
macOS, and Linux.

Run the commands from the project folder after cloning the repository.

## Windows

Open PowerShell.

Install Python, Git, ffmpeg, and Deno:

```powershell
winget install --id Python.Python.3.13 -e
winget install --id Git.Git -e
winget install --id Gyan.FFmpeg -e
winget install --id DenoLand.Deno -e
```

Node.js 22+ also works instead of Deno:

```powershell
winget install --id OpenJS.NodeJS.LTS -e
```

Close and reopen PowerShell so PATH changes are loaded.

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script activation, run this once and then activate again:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Install Python dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
```

`requirements.txt` installs `yt-dlp[default]`, including the matching
`yt-dlp-ejs` package. To update it directly:

```powershell
python -m pip install --upgrade "yt-dlp[default]"
```

Verify the installation:

```powershell
python -m yt_dlp --version
python -c "import yt_dlp_ejs; print('yt-dlp-ejs ok')"
python -c "import tkinter; print('tkinter ok')"
ffmpeg -version
deno --version
python -m py_compile .\mp3_download.py .\mp3_downloader_gui.py
python -c "from mp3_download import check_dependencies; print(check_dependencies())"
```

Run the GUI:

```powershell
python .\mp3_downloader_gui.py
```

Build the portable Windows app and ZIP:

```powershell
python -m pip install -r requirements.txt -r requirements-build.txt
.\scripts\build_windows_app.ps1 -SkipToolBundle
```

On x64, the archive is `dist/Mp3_Downloader_portable_win64.zip`. Extract
the entire archive and run `Mp3_Downloader.exe` inside the extracted folder.
Keep `_internal` next to it. Omit `-SkipToolBundle` to bundle FFmpeg and a
JavaScript runtime when available on the build machine.

Run the CLI:

```powershell
python .\mp3_download.py --dry-run
python .\mp3_download.py
```

## macOS

Open Terminal.

Install Homebrew if it is not installed:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Install Python, Git, ffmpeg, and Deno:

```bash
brew install python git ffmpeg deno
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install Python dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
```

`requirements.txt` installs `yt-dlp[default]`, including the matching
`yt-dlp-ejs` package. To update it directly:

```bash
python -m pip install --upgrade "yt-dlp[default]"
```

Verify the installation:

```bash
python -m yt_dlp --version
python -c "import yt_dlp_ejs; print('yt-dlp-ejs ok')"
python -c "import tkinter; print('tkinter ok')"
ffmpeg -version
deno --version
python -m py_compile mp3_download.py mp3_downloader_gui.py
python -c "from mp3_download import check_dependencies; print(check_dependencies())"
```

If Tkinter is missing when using Homebrew Python, install the Tkinter package
that matches your Python minor version or install Python from python.org:

```bash
python3 --version
brew install python-tk@3.14
```

For example, Homebrew Python 3.14 needs `python-tk@3.14`, Python 3.13 needs
`python-tk@3.13`, and so on. After installing the matching package, recreate the
virtual environment so it uses the fixed interpreter:

```bash
deactivate 2>/dev/null || true
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
python -c "import tkinter; print('tkinter ok')"
```

Run the GUI:

```bash
python mp3_downloader_gui.py
```

Build a macOS `.app` bundle:

```bash
python -m pip install -r requirements-build.txt
./scripts/build_macos_app.sh
```

The build output is written to `dist/MP3 Downloader.app`. Build the app on the
same CPU architecture you plan to release, for example Apple Silicon on Apple
Silicon or Intel on Intel. If ffmpeg, ffprobe, and a JavaScript runtime are
available and readable during the build, the script includes them in the app
bundle; otherwise users must install missing binaries separately.

Create a zip archive for a GitHub release:

```bash
cd dist
ditto -c -k --sequesterRsrc --keepParent "MP3 Downloader.app" "MP3 Downloader-macOS.zip"
```

Run the CLI:

```bash
python mp3_download.py --dry-run
python mp3_download.py
```

## Linux

### Debian / Ubuntu

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv python3-tk ffmpeg git curl
curl -fsSL https://deno.land/install.sh | sh
export PATH="$HOME/.deno/bin:$PATH"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
python -m yt_dlp --version
python -c "import yt_dlp_ejs; print('yt-dlp-ejs ok')"
python -c "import tkinter; print('tkinter ok')"
ffmpeg -version
deno --version
python -m py_compile mp3_download.py mp3_downloader_gui.py
python -c "from mp3_download import check_dependencies; print(check_dependencies())"
```

### Fedora

```bash
sudo dnf install -y python3 python3-pip python3-tkinter ffmpeg git curl
curl -fsSL https://deno.land/install.sh | sh
export PATH="$HOME/.deno/bin:$PATH"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
python -m yt_dlp --version
python -c "import yt_dlp_ejs; print('yt-dlp-ejs ok')"
python -c "import tkinter; print('tkinter ok')"
ffmpeg -version
deno --version
python -m py_compile mp3_download.py mp3_downloader_gui.py
python -c "from mp3_download import check_dependencies; print(check_dependencies())"
```

If Fedora cannot find `ffmpeg`, enable RPM Fusion for your Fedora version and
then install `ffmpeg` again.

### Arch Linux

```bash
sudo pacman -Syu --needed python python-pip tk ffmpeg git deno
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
python -m yt_dlp --version
python -c "import yt_dlp_ejs; print('yt-dlp-ejs ok')"
python -c "import tkinter; print('tkinter ok')"
ffmpeg -version
deno --version
python -m py_compile mp3_download.py mp3_downloader_gui.py
python -c "from mp3_download import check_dependencies; print(check_dependencies())"
```

## yt-dlp Notes

`yt-dlp` is the Python library and command-line engine used to search YouTube
and download audio streams. This project installs it with the `default` extra
so `yt-dlp-ejs` stays aligned with the installed `yt-dlp` release:

```bash
python -m pip install -r requirements.txt
```

To update `yt-dlp` and EJS later:

```bash
python -m pip install --upgrade "yt-dlp[default]"
```

To check the installed version:

```bash
python -m yt_dlp --version
```

Run the GUI:

```bash
python mp3_downloader_gui.py
```

Run the CLI:

```bash
python mp3_download.py --dry-run
python mp3_download.py
```

## Optional Security Checks

Install audit tools:

```bash
python -m pip install --upgrade pip-audit bandit
```

Check dependency vulnerabilities:

```bash
python -m pip_audit -r requirements.txt
```

Run a static security scan on the Python code:

```bash
python -m bandit -r . -x .git,.venv,venv,env,__pycache__,downloads
```
