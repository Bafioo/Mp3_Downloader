# MP3 Downloader: experimental Rust port

This branch does not replace the Python app, the default branch, or its release.
Rust owns input parsing, dependency discovery, worker scheduling and process
integration. The desktop uses the same Tcl/Tk 8.6 widget engine and styling as
the original Tkinter GUI. There is no Python interpreter in the GUI process.
Search/extraction and MP3 encoding still run through upstream yt-dlp and FFmpeg.

## Try it on Windows x64

Download the single `Mp3_Downloader_Test-rust_win64.zip` from the
[Test-rust prerelease](https://github.com/Bafioo/Mp3_Downloader/releases/tag/v0.1.0-test-rust),
extract it once, and start `Mp3_Downloader_Rust.exe`. Keep the DLLs, `lib`,
`Images`, `yt-dlp.exe`, and `_internal` together. This build is unsigned.

The portable already contains the official yt-dlp x64 onedir distribution.
You still need FFmpeg and Deno ≥ 2.3 or Node.js ≥ 22. Python need not be
installed separately. The app searches for bundled yt-dlp before PATH;
`MP3_DOWNLOADER_YTDLP_PATH` may override it. See [third-party notices and
sources](THIRD_PARTY_SOURCES.md). Use only media you have rights or permission
to download.

## Build and verify

- Use Rust 1.88+ and `cargo test --locked` / `cargo build --locked --release`
  from this directory. The [Windows packaging script](package_windows.ps1)
  stages the pinned Tcl/Tk and yt-dlp distributions. The [release workflow](../.github/workflows/test-rust-release.yml) tests the extracted bundle before publishing.
- [Windows benchmark methodology and raw-output locations](bench/README.md).
  The reported times concern the actual packaged GUIs, not an estimate of
  internet search or transfer speed. The ZIP sizes aren't directly comparable
  because the Python portable embeds yt-dlp while this one does not.
- On Linux/X11 with Tcl/Tk 8.6, create a **test-only** release build with
  `cargo build --release --features gui-test-hook`. From the repository root,
  pass that binary to `rust-app/tests/visual_parity.py` or
  `rust-app/tests/run_fixture.py`. The latter requires yt-dlp, FFmpeg and a JS
  runtime and uses synthesized local audio with no external media requests.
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
