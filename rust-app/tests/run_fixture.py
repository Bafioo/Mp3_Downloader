"""Convert self-generated local audio via the actual Rust GUI, not YouTube."""
from __future__ import annotations

import argparse
import functools
import http.server
import os
from pathlib import Path
import subprocess
import tempfile
import threading


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, _format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="mp3-rust-fixture-") as directory:
        root = Path(directory)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=frequency=440:duration=1", "-c:a", "aac",
                        str(root / "tone.m4a")], check=True)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=root)) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            report = root / "gui-report.txt"
            env = dict(os.environ, MP3_GUI_TEST_RESULT=str(report), MP3_GUI_TEST_SCRIPT=str(Path(__file__).with_name("gui_fixture.tcl").resolve()),
                       MP3_GUI_FIXTURE_URL=f"http://127.0.0.1:{server.server_port}/tone.m4a",
                       MP3_GUI_FIXTURE_DIR=str(root / "output"),
                       NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
            try:
                try:
                    subprocess.run([args.executable], env=env, cwd=root, check=True, timeout=30)
                finally:
                    if report.is_file():
                        print(report.read_text(encoding="utf-8").strip(), flush=True)
                outputs = list((root / "output").glob("*.mp3"))
                assert len(outputs) == 1
                subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "mp3",
                                "-i", str(outputs[0]), "-f", "null", "-"], check=True)
                print("GUI fixture passed: valid MP3, progress, and duplicate archive")
            finally:
                server.shutdown()


if __name__ == "__main__":
    main()
