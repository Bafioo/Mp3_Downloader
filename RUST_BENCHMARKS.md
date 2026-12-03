# Rust vs Python portable: benchmark

Windows x64, same GitHub Actions runner, 16 measured launches per build in
alternating order, warmed filesystem cache. Timing ends at a responsive,
visible Tk window; memory is sampled after 750 ms idle.

| Metric | Python portable v1.1.6 | Rust portable | Reduction |
|---|---:|---:|---:|
| Median startup | 228.641 ms | 61.116 ms | 73.27% |
| Startup p95 | 234.735 ms | 66.080 ms | 71.85% |
| Median private memory | 27.248 MiB | 5.609 MiB | 79.42% |
| Median working set | 45.645 MiB | 18.477 MiB | 59.52% |

All four Windows client-area comparisons were pixel-identical: Brani and Link
at both 760×700 and 420×430. The Windows job also checked Rust GUI controls
and converted a local synthesized audio file to MP3 while verifying progress
and archive creation.

[Windows raw samples](windows-benchmark.json) ·
[Windows screenshot/benchmark artifact](https://github.com/Bafioo/Mp3_Downloader/actions/runs/47106544259/artifacts/15718827493) ·
[Windows Rust portable artifact](https://github.com/Bafioo/Mp3_Downloader/actions/runs/47106544259/artifacts/15721410365)

## Offline download-path test (Linux)

The original Python source GUI and Rust GUI both used yt-dlp 2026.11.23
and FFmpeg for a synthetic title result followed by real loopback HTTP and
MP3 conversion. Eight measured runs, alternating, excluding GUI startup.
Median click-to-completion was **1.280 s for Python** and **1.859 s for Rust**.
The Rust GUI invokes an external yt-dlp process for search and for conversion,
while Python calls its library in-process. This is not a live YouTube
benchmark. [Raw samples](offline-search-benchmark.json).
