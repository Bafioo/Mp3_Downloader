# Stage the Rust app, the Tcl/Tk runtime already exercised by the benchmark,
# and the unmodified upstream yt-dlp Windows onedir package.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$root = Join-Path $env:RUNNER_TEMP 'test-rust-stage'
if (Test-Path -LiteralPath $root) { throw "Staging directory already exists: $root" }
$app = Join-Path $root 'Mp3_Downloader_Rust'
New-Item -ItemType Directory -Force "$app/lib", "$app/Images", 'dist' | Out-Null

function Fetch-Verified($Url, $Path, $Hash) {
    Invoke-WebRequest -Uri $Url -OutFile $Path
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Hash) {
        throw "Unexpected SHA256 for $Url"
    }
}

$pythonZip = Join-Path $root 'python-baseline.zip'
Fetch-Verified 'https://github.com/Bafioo/Mp3_Downloader/releases/download/v1.1.6/Mp3_Downloader_portable_win64.zip' $pythonZip '06460bb4156561dddabcfbb3215edf97d8fa9ee003c35369067d0b8678081ca1'
Expand-Archive -LiteralPath $pythonZip -DestinationPath "$root/baseline"
$tk = "$root/baseline/Mp3_Downloader/_internal"
Copy-Item 'rust-app/target/release/mp3-downloader-rust.exe' "$app/Mp3_Downloader_Rust.exe"
Copy-Item 'Images/icon.png' "$app/Images/icon.png"
Copy-Item "$tk/tcl86t.dll", "$tk/tk86t.dll", "$tk/zlib1.dll", "$tk/VCRUNTIME140.dll", "$tk/VCRUNTIME140_1.dll" $app
Copy-Item -Recurse "$tk/_tcl_data" "$app/lib/tcl8.6"
Copy-Item -Recurse "$tk/_tk_data" "$app/lib/tk8.6"
Copy-Item -Recurse "$tk/tcl8" "$app/lib/tcl8"
Fetch-Verified 'https://raw.githubusercontent.com/tcltk/tcl/core-8-6-15/license.terms' "$app/lib/tcl8.6/license.terms" 'c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16'
Fetch-Verified 'https://raw.githubusercontent.com/madler/zlib/v1.3.1/LICENSE' "$app/LICENSE-zlib.txt" '845efc77857d485d91fb3e0b884aaa929368c717ae8186b66fe1ed2495753243'

$ytZip = Join-Path $root 'yt-dlp-official.zip'
Fetch-Verified 'https://github.com/yt-dlp/yt-dlp/releases/download/2026.11.23/yt-dlp_win.zip' $ytZip '824860984b96ca01de09f98f7bfd74ed7bbdce72a3340b51af8b9dc5ee037a5f'
Expand-Archive -LiteralPath $ytZip -DestinationPath $app
if (!(Test-Path -LiteralPath "$app/yt-dlp.exe" -PathType Leaf) -or !(Test-Path -LiteralPath "$app/_internal/THIRD_PARTY_LICENSES.txt" -PathType Leaf)) {
    throw 'Missing yt-dlp executable or upstream third-party licenses'
}
Fetch-Verified 'https://raw.githubusercontent.com/yt-dlp/yt-dlp/2026.11.23/LICENSE' "$app/LICENSE-yt-dlp.txt" '7e12e5df4bae12cb21581ba157ced20e1986a0508dd10d0e8a4ab9a4cf94e85c'
Copy-Item 'rust-app/THIRD_PARTY_SOURCES.md' "$app/THIRD_PARTY_SOURCES.md"
Copy-Item 'rust-app/START_HERE.txt' "$app/START_HERE.txt"
Compress-Archive -LiteralPath $app -DestinationPath 'dist/Mp3_Downloader_Test-rust_win64.zip'
