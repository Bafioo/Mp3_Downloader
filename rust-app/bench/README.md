# Windows GUI benchmark

Run the **Rust port Windows benchmark** workflow on branch `rust-port`. The control is the actual GitHub v1.1.6 x64 portable ZIP, verified against its SHA-256; both packages use byte-identical Tcl/Tk 8.6.15 runtimes. The Rust package does not embed yt-dlp, so package sizes are not download-stack comparisons.

The script alternates the order of the two applications on one machine (AB, then BA). The unrecorded warm-ups prime the OS file cache. Each launch runs in its own process from the same directory and ends when a visible `mp3-downloader` top-level window responds to a no-op Win32 message. Memory is sampled 750 ms later; private bytes and working set measure the GUI process itself. The p95 is nearest rank. No external tools are launched in these idle tests.

After timing is complete, the script collects window client captures of both implementations at default and narrow widths, attempts to activate both source modes and generates three-panel comparison PNGs (Python, Rust, absolute-delta outline). Exact mismatch and differences over 20 RGB levels are documented, not hidden. Actual screenshots depend on the runner desktop; a blocked capture or input is recorded as unverified. This does not time YouTube network searches, FFmpeg transcoding, cold disk access or third-party process memory.

If both portable builds are already extracted locally on Windows:

```powershell
python rust-app/bench/compare_windows.py --python path/to/Mp3_Downloader.exe --rust path/to/Mp3_Downloader_Rust.exe --out bench-out --rounds 16
```

Artifacts: `benchmark.json` (all samples and GUI comparison data), PNG screenshots and a separate Rust Windows portable ZIP.
