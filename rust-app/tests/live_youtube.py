"""Opt-in connectivity diagnostic for an author-released public-domain track."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import tempfile

URL = "https://www.youtube.com/watch?v=KGQjkyo6Wnw"
HOOK = Path(__file__).with_name("gui_fixture.tcl").resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    failed = []
    with tempfile.TemporaryDirectory(prefix="mp3-rust-youtube-") as directory:
        root = Path(directory)
        for mode in ("links",):
            output = root / mode
            report = root / f"{mode}.txt"
            env = dict(os.environ, MP3_GUI_TEST_RESULT=str(report), MP3_GUI_TEST_SCRIPT=str(HOOK),
                       MP3_GUI_FIXTURE_URL=URL,
                       MP3_GUI_FIXTURE_MODE=mode, MP3_GUI_FIXTURE_DIR=str(output),
                       MP3_GUI_FIXTURE_TIMEOUT_MS="65000")
            try:
                subprocess.run([args.executable], cwd=root, env=env, check=True, timeout=72)
                files = list(output.glob("*.mp3"))
                if len(files) != 1:
                    raise RuntimeError(f"expected a single MP3, got {len(files)}")
                # Don't report success if search picked a different song.
                name = "".join(c for c in files[0].stem.casefold() if c.isalnum())
                if "december12017incmajor" not in name:
                    raise RuntimeError(f"unexpected recording: {files[0].name}")
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "mp3",
                                "-i", str(files[0]), "-f", "null", "-"], check=True)
                print(f"{mode}: verified MP3 {files[0].name}", flush=True)
            except (subprocess.SubprocessError, RuntimeError) as error:
                failed.append(mode)
                print(f"{mode}: {error}", flush=True)
            finally:
                if report.is_file():
                    print(report.read_text(encoding="utf-8").strip(), flush=True)
    if failed:
        raise SystemExit(f"Live YouTube download not verified: {', '.join(failed)}")


if __name__ == "__main__":
    main()
