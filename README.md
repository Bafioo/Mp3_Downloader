<div align="center">
  <img src="Images/icon.png" width="112" height="112" alt="MP3 Downloader logo: black headphones around a download arrow on a white background">
  <h1>MP3 Downloader</h1>
  <p>Turn a list of songs or individual YouTube links into MP3 files.<br>Use the desktop app or run it from the command line.</p>
  <p>Built with <a href="https://github.com/yt-dlp/yt-dlp">yt-dlp</a> and FFmpeg.</p>
</div>

## Get started

| Platform | Recommended setup |
| --- | --- |
| Windows x64 | [Rust v1.2.0 portable](https://github.com/Bafioo/Mp3_Downloader/releases/tag/v1.2.0): extract the ZIP once and open `Mp3_Downloader_Rust.exe`. |
| macOS | [Run the Python desktop app](SETUP_COMMANDS.md#macos). You can also build a local Python `.app`. |
| Linux | [Run the Python desktop app](SETUP_COMMANDS.md#linux) on Debian/Ubuntu, Fedora, or Arch. |

There is no prebuilt macOS or Linux download. To try the Rust desktop app on
either system, use the [Rust build-from-source guide](rust-app/README.md#macos-and-linux-from-source).
Both versions live on `main`: the Rust desktop app is in [`rust-app/`](rust-app/),
and the Python desktop app and CLI are at the repository root. See the
[benchmark results](RUST_BENCHMARKS.md) for what was measured.

## Python app features

- Read songs from a plain-text file
- Use the desktop GUI to choose the source and output folder
- Download direct YouTube links without creating a song-list file
- Display a custom app icon in the desktop interface
- Search YouTube automatically using the artist and title
- Convert downloaded audio to MP3
- Skip duplicate downloads with a local archive file
- Preview search queries with `--dry-run`
- Keep personal song lists and downloaded audio out of Git

## Python installation

- **macOS:** [install Python, matching Tkinter, FFmpeg and Deno](SETUP_COMMANDS.md#macos).
- **Linux:** [install the system packages and create a virtual environment](SETUP_COMMANDS.md#linux).
- **Windows from source:** [follow the PowerShell setup](SETUP_COMMANDS.md#windows).
- **Windows Python portable:** download `Mp3_Downloader_portable_win64.zip` from
  [Python v1.1.6](https://github.com/Bafioo/Mp3_Downloader/releases/tag/v1.1.6). Extract the entire ZIP, open
  `Mp3_Downloader.exe`, and keep the `_internal` folder next to it.
  The build is unsigned and needs FFmpeg plus Deno or Node.js.

The Python app requires Python 3.10+ and the packages in
`requirements.txt`. The desktop app needs Tkinter; the CLI does not need
a graphical session. Use Deno 2.3+ or Node.js 22+ for YouTube extraction.

## Song List

Create a `songs.txt` file in the project folder. Add one song per line:

```text
Artist - Title
Artist; Title
Artist | Title
```

Blank lines and lines starting with `#` are ignored.

You can start from the included template:

On macOS or Linux:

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
- `mp3_downloader_gui.py` is the desktop interface. It imports the download functions from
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
python -m pip install -r requirements.txt -r requirements-build.txt
```

On Windows:

```powershell
.\scripts\build_windows_app.ps1
```

The Windows script creates the app folder and the portable ZIP in `dist/`.
Use `-SkipToolBundle` to match the Python v1.1.6 release, which uses FFmpeg and a
JavaScript runtime installed separately.

For a macOS `.app` made from the Python version, follow the
[local build instructions](SETUP_COMMANDS.md#optional-build-a-local-macos-app).
There is no Linux packaging script in this repository.

The Python build scripts include `yt-dlp-ejs`. They can also bundle FFmpeg,
FFprobe, and a JavaScript runtime when available on the build machine.

### GUI Tutorial

1. Activate the virtual environment you created during installation.

   On macOS or Linux:

   ```shell
   source .venv/bin/activate
   ```

   On Windows:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Start the GUI:

   On macOS or Linux:

   ```shell
   python mp3_downloader_gui.py
   ```

   On Windows:

   ```powershell
   python .\mp3_downloader_gui.py
   ```

3. Choose the output folder.

   The app saves MP3 files in the folder you choose.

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

On macOS or Linux:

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

On macOS or Linux:

```shell
python mp3_download.py
```

On Windows:

```powershell
python .\mp3_download.py
```

Use a custom input file or output folder:

On macOS or Linux:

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
|-- rust-app/                   # Rust desktop app and source-build guide
|-- RUST_BENCHMARKS.md           # Rust and Python benchmark results
|-- mp3_download.py             # Downloader and CLI
|-- mp3_downloader_gui.py       # Desktop GUI
|-- Images/                    # Shared logo and platform icons
|-- scripts/                   # Windows and macOS packaging
|-- tests/                     # Downloader and GUI tests
|-- .github/workflows/          # Windows build checks
|-- SETUP_COMMANDS.md           # Platform-specific setup
|-- requirements.txt
|-- requirements-build.txt
`-- songs.txt.example
```

## Legal Notice

This tool is intended for downloading content you own, content in the public
domain, Creative Commons content, or content you have explicit permission to
download. Make sure your usage complies with YouTube's Terms of Service and the
copyright laws that apply to you.
