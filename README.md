<p align="center">
  <img src="Images/icon.png" width="112" height="112" alt="MP3 Downloader logo: headphones around a download arrow">
</p>

# MP3 Downloader

MP3 Downloader is a small Python tool that reads a list of songs, searches
YouTube for each entry, and saves the best audio result as an MP3 file. It can
be used from the command line or through a simple desktop interface.

It is built on top of [`yt-dlp`](https://github.com/yt-dlp/yt-dlp),
`yt-dlp-ejs`, a supported JavaScript runtime, and `ffmpeg`, with a simple
text-file workflow that makes it easy to process many tracks at once.

## Features

- Read songs from a plain-text file
- Use the DESIGN.md-styled GUI to choose the source and output folder
- Download direct YouTube links without creating a song-list file
- Display a custom app icon in the desktop interface
- Search YouTube automatically using the artist and title
- Convert downloaded audio to MP3
- Skip duplicate downloads with a local archive file
- Preview search queries with `--dry-run`
- Keep personal song lists and downloaded audio out of Git

## Requirements

- Python 3.10 or newer
- [`ffmpeg`](https://ffmpeg.org/) installed and available in your system PATH
  or installed through Gyan.FFmpeg on Windows
- A supported JavaScript runtime for `yt-dlp` YouTube extraction:
  Deno 2.3+ is recommended, Node.js 22+ is also supported
- Python dependencies from `requirements.txt`
- Tkinter for the desktop GUI

Tkinter is included with the standard Python installer on Windows and macOS. On
some Linux distributions, it may need to be installed separately, for example
with `sudo apt install python3-tk`.

If you use Homebrew Python on macOS, install the Tkinter package that matches
your Python minor version. For example, Homebrew Python 3.14 needs:

```shell
brew install python-tk@3.14
```

Then recreate the virtual environment before launching the GUI.

On macOS, install ffmpeg and Deno with Homebrew:

```shell
brew install ffmpeg deno
```

On Windows, you can install ffmpeg with:

```powershell
winget install --id Gyan.FFmpeg -e
```

After installing ffmpeg, open a new terminal if the `ffmpeg` command is not
found immediately. The app also checks the standard Gyan.FFmpeg WinGet package
folder when ffmpeg is installed but not exposed in PATH.

Install Deno:

```powershell
winget install --id DenoLand.Deno -e
```

Or use Node.js LTS:

```powershell
winget install --id OpenJS.NodeJS.LTS -e
```

If you need to point the app at a manual install, use these environment
variables:

```text
MP3_DOWNLOADER_FFMPEG_PATH=/path/to/ffmpeg-or-bin-folder
MP3_DOWNLOADER_JS_RUNTIME=node
MP3_DOWNLOADER_NODE_PATH=/path/to/node-or-bin-folder
MP3_DOWNLOADER_SOURCE_ADDRESS=0.0.0.0
MP3_DOWNLOADER_COOKIES_FILE=/path/to/cookies.txt
MP3_DOWNLOADER_COOKIES_BROWSER=chrome
```

If YouTube asks for age confirmation or login, put an exported Netscape-format
`cookies.txt` next to the executable or in the project folder. The app uses it
automatically before trying browser cookies.

## Installation

### Desktop Executables

If you are using a desktop executable release, you do not need to clone the
repository or install the Python dependencies manually.

Download the executable from the
[latest GitHub release](https://github.com/Bafioo/Mp3_Downloader/releases/latest).

1. Open the latest GitHub release linked above.
2. Download the asset for your operating system, such as the Windows `.exe` or
   the macOS `.app` archive.
3. Place or extract the executable in a folder where you want to run the app.
4. Run the executable. On macOS, if Gatekeeper blocks the app, right-click it,
   choose **Open**, and confirm that you want to open it.
5. Choose an output folder from the GUI.
6. Use either:
   - `[brani]` to type songs manually or select a text file
   - `[link]` to paste one or more direct YouTube URLs

If the release notes say that `ffmpeg` or a JavaScript runtime is not bundled,
install them separately and make sure they are available in your system PATH:

```powershell
winget install --id Gyan.FFmpeg -e
winget install --id DenoLand.Deno -e
```

On macOS:

```shell
brew install ffmpeg deno
```

Native Linux executable releases are planned and will be added in a future
version. For now, Linux users should run the app with Python by following the
installation steps below.

### Python Installation

Clone the repository:

```shell
git clone https://github.com/Bafioo/Mp3_Downloader.git
cd Mp3_Downloader
```

Check that your Python version satisfies the requirement:

```shell
python3 --version
```

On macOS, `/usr/bin/python3` may report Python 3.9, which is too old for the
current `yt-dlp` dependency. If so, install Python with Homebrew and create the
virtual environment with the Homebrew interpreter:

```shell
brew install python
"$(brew --prefix)/bin/python3" -m venv .venv
source .venv/bin/activate
```

On Windows, create and activate a virtual environment with Python 3.10 or
newer:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the Python dependencies inside the activated virtual environment:

```shell
python -m pip install -U pip
python -m pip install -U -r requirements.txt
```

`requirements.txt` uses `yt-dlp[default]`, which installs `yt-dlp-ejs` together
with the matching `yt-dlp` release.

For complete Windows, macOS, and Linux setup commands, see
[`SETUP_COMMANDS.md`](SETUP_COMMANDS.md).

## Song List

Create a `songs.txt` file in the project folder. Add one song per line:

```text
Artist - Title
Artist; Title
Artist | Title
```

Blank lines and lines starting with `#` are ignored.

You can start from the included template:

On macOS:

```shell
cp songs.txt.example songs.txt
```

On Windows:

```powershell
copy .\songs.txt.example .\songs.txt
```

## Usage

The project has two entry points:

- `mp3_download.py` contains the core download logic and the command-line
  interface.
- `mp3_downloader_gui.py` is the desktop interface. It follows the flat mono
  style in `DESIGN.md` and imports the download functions from
  `mp3_download.py`, so both files must stay in the same project folder.

### Desktop GUI

Launch the graphical interface:

```powershell
python .\mp3_downloader_gui.py
```

On macOS or Linux, use:

```shell
python mp3_downloader_gui.py
```

From the GUI you can:

- Choose the output folder for downloaded MP3 files
- Use `[brani]` to select a text file containing song names
- Type song names manually in `[brani]`, one song per line
- Use `[link]` to paste one or more direct YouTube URLs, one link per line
- Enable or disable duplicate-download tracking
- Read an activity log with the current title, percentage bar, and completion status
- Start the download without typing command-line arguments

### Build Executables

Install build dependencies:

```shell
python -m pip install -r requirements-build.txt
```

On Windows:

```powershell
.\scripts\build_windows_app.ps1
```

On macOS:

```shell
./scripts/build_macos_app.sh
```

The build scripts include the full `yt-dlp-ejs` package and try to bundle
ffmpeg, ffprobe, and a JavaScript runtime when those binaries are available and
readable on the build machine.

### GUI Tutorial

1. Activate the virtual environment you created during installation.

   On macOS:

   ```shell
   source .venv/bin/activate
   ```

   On Windows:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Start the GUI:

   On macOS:

   ```shell
   python mp3_downloader_gui.py
   ```

   On Windows:

   ```powershell
   python .\mp3_downloader_gui.py
   ```

3. Choose the output folder.

   This is where the downloaded MP3 files will be saved. The default folder is
   `downloads`.

4. Choose how to provide songs.

   In `[brani]`, you can either click `file...` and select a text file, or
   write song names manually in the text box above the file selector.
   Use one song per line, for example:

   ```text
   Artist - Title
   Artist; Title
   Artist | Title
   ```

   If the manual text box contains songs, the GUI uses those manual entries
   first. If the manual box is empty, it uses the selected file.

   In `[link]`, paste one or more direct YouTube URLs, using one link per line.

5. Keep duplicate protection enabled unless you want to download the same video
   again.

   When enabled, the app writes a `downloaded.txt` archive inside the output
   folder and uses it to skip videos that were already downloaded.

6. Start the download.

   The activity log shows the current title, percentage bar, completion status,
   or failure reason.

### Command Line

Preview the YouTube search queries without downloading anything:

On macOS:

```shell
source .venv/bin/activate
python mp3_download.py --dry-run
```

On Windows:

```powershell
.\.venv\Scripts\Activate.ps1
python .\mp3_download.py --dry-run
```

Download the MP3 files into the default `downloads` folder:

On macOS:

```shell
python mp3_download.py
```

On Windows:

```powershell
python .\mp3_download.py
```

Use a custom input file or output folder:

On macOS:

```shell
python mp3_download.py -i my_songs.txt -o music
```

On Windows:

```powershell
python .\mp3_download.py -i .\my_songs.txt -o .\music
```

## CLI Options

```text
-i, --input       Input text file with the song list
-o, --output      Folder where MP3 files will be saved
--dry-run         Show search queries without downloading
--no-archive      Disable the duplicate-download archive
```

By default, the script creates `downloads/downloaded.txt` to avoid downloading
the same YouTube video more than once.

## Project Structure

```text
.
|-- mp3_download.py      # Main downloader script
|-- mp3_downloader_gui.py  # Desktop GUI
|-- Images/
|   |-- icon.svg         # Editable logo source
|   |-- icon.png         # README and desktop app icon
|   `-- icon.ico         # Windows executable icon
|-- scripts/
|   `-- build_macos_app.sh  # macOS app build helper
|   `-- build_windows_app.ps1  # Windows app build helper
|-- tests/
|   `-- test_mp3_download.py  # Unit tests
|-- SETUP_COMMANDS.md    # Cross-platform setup commands
|-- requirements.txt     # Python dependency list
|-- requirements-build.txt  # Build dependency list
|-- songs.txt.example    # Example input file
|-- README.md
`-- .gitignore
```

## Legal Notice

This tool is intended for downloading content you own, content in the public
domain, Creative Commons content, or content you have explicit permission to
download. Make sure your usage complies with YouTube's Terms of Service and the
copyright laws that apply to you.
