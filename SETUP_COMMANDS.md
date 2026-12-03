# Setup Commands

This guide covers the Python GUI and CLI. For the Rust app, see the
[Rust setup guide](https://github.com/Bafioo/Mp3_Downloader/blob/Test-rust/rust-app/README.md).
The published v1.2.0 ZIP is Windows x64 only.

## Windows

Open PowerShell in a clone of the repository.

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

Use Terminal on the Mac that will run the app. If you don't have Homebrew,
follow the [Homebrew installation instructions](https://brew.sh/) first and
complete its step to add `brew` to your shell PATH.

```bash
brew install python@3.14 python-tk@3.14 git ffmpeg deno
git clone https://github.com/Bafioo/Mp3_Downloader.git
cd Mp3_Downloader
"$(brew --prefix python@3.14)/bin/python3.14" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Python and its Tkinter package must have the same minor version. You can use
a current [python.org macOS installer](https://www.python.org/downloads/macos/)
instead; use that installer's `python3` to create the virtual environment,
and keep FFmpeg and Deno installed separately. If `.venv` was already created
with a different interpreter, rename the old `.venv` before creating a new one.

Follow [Verify and run](#verify-and-run) before packaging.

### Optional: build a local macOS app

From the repository root, with the working virtual environment active and on
the architecture you plan to run (Apple Silicon or Intel):

```bash
python -m pip install -r requirements-build.txt
PYTHON="$VIRTUAL_ENV/bin/python" ./scripts/build_macos_app.sh
open "dist/MP3 Downloader.app"
```

The script creates a local Python-based `.app`, not the Rust port. It tries
to bundle FFmpeg, FFprobe, and an available JavaScript runtime. A local build
is not a Developer ID-signed or notarized public distribution. For sharing,
follow [Apple's distribution guidance](https://developer.apple.com/macos/distribution/)
and test on the target architecture. An optional ZIP of the local bundle:

```bash
ditto -c -k --sequesterRsrc --keepParent \
  "dist/MP3 Downloader.app" "dist/MP3 Downloader-macOS.zip"
```

## Linux

Choose one system package command. Run the GUI from a graphical desktop
session; a headless terminal or an SSH session without a display can use
the CLI instead.

### Debian / Ubuntu

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk ffmpeg git curl unzip
```

### Fedora

```bash
sudo dnf install python3 python3-pip python3-tkinter ffmpeg-free git curl unzip
```

If your FFmpeg build lacks an MP3 encoder, install a build that includes
`libmp3lame` (see [RPM Fusion's multimedia guide](https://rpmfusion.org/Howto/Multimedia)).
Check with `ffmpeg -hide_banner -encoders | grep libmp3lame`.

### Arch Linux

```bash
sudo pacman -Syu --needed python python-pip tk ffmpeg git deno
```

### Install the Python app

If you don't already have a compatible JavaScript runtime, use the
[official Deno installation instructions](https://docs.deno.com/runtime/getting_started/installation/).
Deno 2.3+ is recommended; an existing Node.js 22+ is also supported.
If you used Deno's default shell installer and your shell hasn't picked up
its PATH yet, run `export PATH="$HOME/.deno/bin:$PATH"`.

```bash
git clone https://github.com/Bafioo/Mp3_Downloader.git
cd Mp3_Downloader
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If an installed distribution Python is older than 3.10, use a supported
Python interpreter instead. Install dependencies inside the virtual
environment, not with system-wide `sudo pip`.

## Verify and run

These commands work on macOS and Linux from the repository root, with your
virtual environment active. Use `node --version` instead of `deno --version`
if you chose Node.js.

```bash
python --version
python -m yt_dlp --version
ffmpeg -version
deno --version
python -m tkinter
```

`python -m tkinter` should open a small test window. Close it and run:

```bash
python mp3_downloader_gui.py
```

In the GUI, choose an output folder. Use **[brani]** for a text list or
**[link]** for individual URLs, then click **[scarica mp3]**. Only use
content you own or have permission to download.

To verify CLI input without making a download or opening a GUI:

```bash
sample_file="$(mktemp)"
printf '%s\n' 'Example Artist - Example Song' > "$sample_file"
python mp3_download.py --dry-run -i "$sample_file"
rm "$sample_file"
```

To run the CLI with your own input file:

```bash
python mp3_download.py -i songs.txt -o downloads
```

When you open a new terminal, return to the repository and activate the
same virtual environment. Update `yt-dlp` and its matching EJS package
inside that environment with:

```bash
python -m pip install --upgrade -r requirements.txt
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
