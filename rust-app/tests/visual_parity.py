"""Compare live client-area renders under the same X11/Tcl-Tk installation.

From the repo root, with Tkinter, Tcl/Tk, ImageMagick, and an X11 display
(or xvfb-run):
    python3 rust-app/tests/visual_parity.py
On systems with multiple Python installs, use the Python whose Tk matches
tclsh (e.g. /usr/bin/python3 on Debian 13). To compare the actual
executable instead, build Rust with --features gui-test-hook and pass the
path to that executable as the only argument.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from mp3_downloader_gui import Mp3DownloaderGui  # noqa: E402

STATES = (
    ("songs", "760x700"),
    ("links", "760x700"),
    ("songs", "360x320"),
    ("links", "360x320"),
)


def snapshot(window_id: str, where: Path) -> None:
    subprocess.run(["import", "-window", window_id, str(where)], check=True)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        reference = Mp3DownloaderGui()
        assert reference.tk.call("tk", "windowingsystem") == "x11", "Use an X11 display"
        try:
            tk_version = reference.tk.call("package", "provide", "Tk")
            for index, (mode, size) in enumerate(STATES):
                reference.geometry(size)
                if index:
                    reference._set_mode(mode)
                reference.update()
                snapshot(hex(reference.winfo_id()), folder / f"python-{index}.png")
        finally:
            reference.destroy()

        # Use the same Tk patch level for both versions to compare our
        # presentation rather than antialiasing differences between Tcl/Tk.
        tcl_capture = r"""
if {[catch {
    set location $::env(MP3_GUI_RENDER_DIR)
    package require -exact Tk $::env(MP3_GUI_RENDER_TK)
    proc bgerror {message} { puts stderr $::errorInfo; exit 1 }
    if {![namespace exists ::ui]} {
        set app_icon Images/icon.png
        source rust-app/src/ui.tcl
    }
    set index 0
    foreach {mode size} {songs 760x700 links 760x700 songs 360x320 links 360x320} {
        wm geometry . $size
        if {$index} { ::ui::set_mode $mode }
        update
        exec import -window [winfo id .] [file join $location rust-$index.png]
        incr index
    }
    destroy .
} e]} {
    puts stderr $::errorInfo
    exit 1
}
"""
        driver = folder / "capture.tcl"
        driver.write_text(tcl_capture, encoding="utf-8")
        env = dict(os.environ, MP3_GUI_RENDER_DIR=str(folder), MP3_GUI_RENDER_TK=tk_version)
        if len(sys.argv) > 1:
            env["MP3_GUI_TEST_SCRIPT"] = str(driver)
            command = [str(Path(sys.argv[1]).resolve())]
        else:
            command = ["tclsh", str(driver)]
        subprocess.run(command, cwd=ROOT, env=env, check=True, timeout=30)

        for index, (mode, size) in enumerate(STATES):
            result = subprocess.run(
                ["compare", "-metric", "AE", str(folder / f"python-{index}.png"),
                 str(folder / f"rust-{index}.png"), "null:"],
                text=True, capture_output=True,
            )
            print(f"{mode} / {size}: {result.stderr.strip()} differing pixels")
            if result.returncode:
                raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
