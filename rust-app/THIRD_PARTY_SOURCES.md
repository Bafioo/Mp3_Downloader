# Bundled third-party programs and sources

The Windows package includes the unmodified official yt-dlp Windows x64 onedir
distribution as a separate program alongside the Rust executable. Its
`yt-dlp.exe` and `_internal` files originate from
[`yt-dlp_win.zip`, release 2026.11.23](https://github.com/yt-dlp/yt-dlp/releases/tag/2026.11.23).
The upstream SHA-256 of that ZIP is
`824860984b96ca01de09f98f7bfd74ed7bbdce72a3340b51af8b9dc5ee037a5f`.
The upstream notice classifies its PyInstaller distribution as GPLv3+; the
yt-dlp source itself is under the Unlicense (`LICENSE-yt-dlp.txt`). The
upstream third-party license text is preserved at `_internal/THIRD_PARTY_LICENSES.txt`.

Obtain the corresponding source without charge:

- [yt-dlp source at the matching release tag](https://github.com/yt-dlp/yt-dlp/archive/refs/tags/2026.11.23.tar.gz).
- [Upstream build workflow](https://github.com/yt-dlp/yt-dlp/blob/2026.11.23/.github/workflows/build.yml),
  [PyInstaller build scripts](https://github.com/yt-dlp/yt-dlp/tree/2026.11.23/bundle/pyinstaller),
  and [version-locked build and runtime requirements](https://github.com/yt-dlp/yt-dlp/tree/2026.11.23/bundle/requirements).
- [Mutagen 1.48.1 source distributions](https://pypi.org/project/mutagen/1.48.1/#files),
  [curl-cffi 0.17.0 source and build scripts](https://github.com/lexiforest/curl_cffi/tree/v0.17.0),
  and [yt-dlp-ejs 0.8.0 source](https://github.com/yt-dlp/ejs/tree/0.8.0).
  Upstream's third-party notice has the full list and source locations for the
  remaining dependencies; use the versions in the lock files above.
- [Tcl 8.6.15 source](https://github.com/tcltk/tcl/tree/core-8-6-15),
  [Tk 8.6.15 source](https://github.com/tcltk/tk/tree/core-8-6-15), and
  [zlib 1.3.1 source](https://github.com/madler/zlib/tree/v1.3.1).
  Tcl/Tk licenses are in `lib`; zlib's notice is in `LICENSE-zlib.txt`.

The runtime Microsoft Visual C++ DLLs accompany the Tcl/Tk Windows runtime.
The separate FFmpeg and Deno/Node installations are not redistributed in this ZIP.
