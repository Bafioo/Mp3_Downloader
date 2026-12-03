"""Verify the Rust GUI with local tones or public-domain songs from Wikimedia."""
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
    parser.add_argument("--public-music", action="store_true", help="Use two live Wikimedia recordings with reuse permission")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="mp3-rust-fixture-") as directory:
        root = Path(directory)
        if not args.public_music:
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                            "-i", "sine=frequency=440:duration=1", "-c:a", "aac",
                            str(root / "tone.m4a")], check=True)
            subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                            "-i", "sine=frequency=660:duration=1", "-c:a", "libvorbis",
                            str(root / "tone-ogg.ogg")], check=True)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=root)) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            report = root / "gui-report.txt"
            urls = (
                ("https://upload.wikimedia.org/wikipedia/commons/d/d9/Greensleaves.ogg",
                 "https://upload.wikimedia.org/wikipedia/commons/0/02/Freesoftwaresong_126_mix.ogg")
                if args.public_music else
                (f"http://127.0.0.1:{server.server_port}/tone-ogg.ogg",
                 f"http://127.0.0.1:{server.server_port}/tone.m4a")
            )
            env = dict(os.environ, MP3_GUI_TEST_RESULT=str(report), MP3_GUI_TEST_SCRIPT=str(Path(__file__).with_name("gui_fixture.tcl").resolve()),
                       MP3_GUI_FIXTURE_URL=urls[0], MP3_GUI_EXTRA_URL=urls[1],
                       MP3_GUI_FIXTURE_TIMEOUT_MS="55000" if args.public_music else "20000",
                       MP3_GUI_INVALID_URL=f"http://127.0.0.1:{server.server_port}/missing.ogg",
                       MP3_GUI_FIXTURE_DIR=str(root / "output"),
                       NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
            try:
                try:
                    subprocess.run([args.executable], env=env, cwd=root, check=True, timeout=62 if args.public_music else 30)
                finally:
                    if report.is_file():
                        print(report.read_text(encoding="utf-8").strip(), flush=True)
                outputs = list((root / "output").glob("*.mp3"))
                assert len(outputs) == 2, outputs
                for output in outputs:
                    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "mp3",
                                    "-i", str(output), "-f", "null", "-"], check=True)
                archive = (root / "output" / "downloaded.txt").read_text(encoding="utf-8").splitlines()
                assert len(archive) == len(set(archive)) == 2, archive
                if not args.public_music:
                    subprocess.run([args.executable], env=dict(env, MP3_GUI_ARCHIVE_ONLY="1"),
                                   cwd=root, check=True, timeout=30)
                    print(report.read_text(encoding="utf-8").strip(), flush=True)
                    assert (root / "output" / "downloaded.txt").read_text(encoding="utf-8").splitlines() == archive
                source = "two Wikimedia songs" if args.public_music else "Ogg and M4A fixtures"
                print(f"GUI passed: {source} converted to MP3; one missing URL reported, duplicate skipped")
            finally:
                server.shutdown()


if __name__ == "__main__":
    main()
