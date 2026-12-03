# MP3 Downloader: Rust desktop app

This branch contains the Rust GUI. The Python GUI and CLI remain on
[`main`](https://github.com/Bafioo/Mp3_Downloader/tree/main). The Rust GUI
uses Tcl/Tk 8.6 and launches yt-dlp and FFmpeg as separate processes.
It does not load a Python interpreter in the GUI process.

## Windows x64 portable

Download `Mp3_Downloader_Test-rust_win64.zip` from
[Rust v1.2.0](https://github.com/Bafioo/Mp3_Downloader/releases/tag/v1.2.0),
extract the ZIP once, and start `Mp3_Downloader_Rust.exe`. Keep the DLLs,
`lib`, `Images`, `yt-dlp.exe` and `_internal` together. This build is unsigned.

The ZIP includes yt-dlp. Install FFmpeg and Deno 2.3+ or Node.js 22+
separately. See [third-party notices and sources](THIRD_PARTY_SOURCES.md).

## macOS and Linux from source

There are no prebuilt macOS or Linux Rust packages. The ZIP above runs
on Windows only. For the Python alternative, follow the
[Python setup guide](https://github.com/Bafioo/Mp3_Downloader/blob/main/SETUP_COMMANDS.md).

Install Rust 1.88+ with [rustup](https://rustup.rs/) and make sure `cargo`
is on your PATH. This source currently targets **Tcl/Tk 8.6**, not Tcl/Tk 9.
For downloads you also need a recent **yt-dlp**, **FFmpeg** with MP3 encoding,
and **Deno 2.3+** or **Node.js 22+**.

### Linux (Debian and Ubuntu)

```bash
sudo apt update
sudo apt install build-essential git tcl8.6 tk8.6 ffmpeg curl unzip
```

Install [yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/Installation) and
[Deno](https://docs.deno.com/runtime/getting_started/installation/) or
Node.js and make sure they are on your PATH before opening the app. If your distribution's yt-dlp
package is outdated, use an official yt-dlp build for your architecture.
Use a Desktop session with an X11 display; on a Wayland desktop, Tk 8.6
uses XWayland. A terminal without display access cannot run this GUI.

```bash
git clone --branch Test-rust --single-branch https://github.com/Bafioo/Mp3_Downloader.git
cd Mp3_Downloader
cargo test --locked --manifest-path rust-app/Cargo.toml
cargo build --locked --release --manifest-path rust-app/Cargo.toml
./rust-app/target/release/mp3-downloader-rust
```

On another distribution, install its Tcl/Tk 8.6 runtime packages and check
that `libtcl8.6.so` and `libtk8.6.so` are visible to the dynamic loader.
If the libraries are missing, install the matching 8.6 packages rather than
symlinking Tcl/Tk 9 libraries.

### macOS (local source build)

Open Terminal on the Mac that will run the app. Use a native shell/toolchain
for your Mac: `aarch64-apple-darwin` on Apple Silicon or
`x86_64-apple-darwin` on Intel. If the Xcode Command Line Tools are missing,
run `xcode-select --install` and wait for installation to finish.

```bash
brew install tcl-tk@8 yt-dlp ffmpeg deno
git clone --branch Test-rust --single-branch https://github.com/Bafioo/Mp3_Downloader.git
cd Mp3_Downloader
cargo test --locked --manifest-path rust-app/Cargo.toml
cargo build --locked --release --manifest-path rust-app/Cargo.toml
tk_prefix="$(brew --prefix tcl-tk@8)"
DYLD_FALLBACK_LIBRARY_PATH="$tk_prefix/lib" \
  ./rust-app/target/release/mp3-downloader-rust
```

Install [Homebrew](https://brew.sh/) first if needed. The `tcl-tk@8` formula
is [versioned and keg-only](https://formulae.brew.sh/formula/tcl-tk%408).
The launch command adds the 8.6 library directory for this process only.
Keep this Terminal open for startup messages. This is a local executable, not a signed or notarized Finder
`.app`. The repository's macOS `.app` script builds the **Python** version.

### Check the tools and try a download

```bash
yt-dlp --version
ffmpeg -version
deno --version   # or: node --version
```

In the GUI, choose an output folder, open **[link]**, paste an audio URL
you have permission to use, and click **[scarica mp3]**. Check the log for
`[ok]` and the output folder for the MP3. The app looks for executables
in its bundle and on PATH. Set `MP3_DOWNLOADER_YTDLP_PATH` to the full
yt-dlp executable path if it isn't found automatically.

## Build and verification notes

- The [Windows packaging script](package_windows.ps1) stages the pinned
  Tcl/Tk and yt-dlp distributions.
- [Benchmarks](../RUST_BENCHMARKS.md) and [Windows test details](bench/README.md)
  distinguish startup time from download time.
- For development on Linux/X11, use a separate **test-only** release build:
  `cargo build --locked --release --features gui-test-hook --manifest-path rust-app/Cargo.toml`.
  From the repository root, pass the resulting executable to
  `python3 rust-app/tests/run_fixture.py rust-app/target/release/mp3-downloader-rust`.
  The fixture uses synthesized local audio with no external media requests.
  Never distribute a build with the test hook enabled.

## Download verification

The Windows regression test passes an invalid link, an Ogg link, an M4A
link, and a duplicate through the real Rust GUI. It checks that both valid
files are decodable MP3s, the invalid link does not stop the queue, and the
duplicate is reported as skipped instead of newly downloaded. The optional
`--public-music` run uses [Greensleeves (public domain)](https://commons.wikimedia.org/wiki/File:Greensleaves.ogg)
and [PJH's Sadi Moma mix (CC0)](https://commons.wikimedia.org/wiki/File:Freesoftwaresong_126_mix.ogg).
A remote HTTP 403 means the server refused the request; it does not prove a
login is missing.
