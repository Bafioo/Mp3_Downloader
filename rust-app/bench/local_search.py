"""Offline Linux GUI benchmark: synthetic song result, real HTTP + MP3 conversion."""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import threading

# yt-dlp discovers plugins via XDG_CONFIG_HOME. Only the exact fixture query
# produces a result. The subsequent media request stays on the loopback server.
PLUGIN = """
import os
from yt_dlp.extractor.youtube import YoutubeSearchIE

class FixtureSearchIE(YoutubeSearchIE, plugin_name='OfflineFixture'):
    def _real_extract(self, url):
        if url != 'ytsearch8:Artista - Titolo':
            raise RuntimeError(f'unexpected query {url}')
        entry = self.url_result(os.environ['MP3_GUI_FIXTURE_URL'], 'Generic', 'tone')
        entry['webpage_url'] = os.environ['MP3_GUI_FIXTURE_URL']
        return self.playlist_result([entry], 'fixture')
"""
TESTS = Path(__file__).resolve().parents[1] / "tests"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rust", type=lambda p: Path(p).resolve())
    parser.add_argument("python", type=lambda p: Path(p).absolute())
    parser.add_argument("yt_dlp", type=lambda p: Path(p).absolute())
    parser.add_argument("--rounds", default=8, type=int)
    args = parser.parse_args()
    assert args.rounds > 0
    with tempfile.TemporaryDirectory(prefix="mp3-rust-offline-") as directory:
        root = Path(directory)
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=frequency=440:duration=1", "-c:a", "aac",
                        str(root / "tone.m4a")], check=True)
        config = root / "config"
        extractor = config / "yt-dlp/plugins/fixture/yt_dlp_plugins/extractor"
        extractor.mkdir(parents=True)
        (extractor / "offline.py").write_text(PLUGIN, encoding="utf-8")
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=root)
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            env = dict(os.environ, XDG_CONFIG_HOME=str(config),
                       MP3_DOWNLOADER_YTDLP_PATH=str(args.yt_dlp),
                       MP3_GUI_TEST_SCRIPT=str(TESTS / "gui_fixture.tcl"),
                       MP3_GUI_FIXTURE_URL=f"http://127.0.0.1:{server.server_port}/tone.m4a",
                       MP3_GUI_FIXTURE_MODE="songs",
                       NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
            commands = {"python": [args.python, TESTS / "python_fixture.py"], "rust": [args.rust]}

            def run_once(impl, label):
                output = root / f"{impl}-{label}"
                result = subprocess.run(commands[impl], env=dict(env, MP3_GUI_FIXTURE_DIR=str(output)),
                                        cwd=root, check=True, stdout=subprocess.PIPE,
                                        text=True, timeout=30)
                assert len(list(output.glob("*.mp3"))) == 1
                match = re.search(r"click-to-completion-ms=(\d+)", result.stdout)
                if match is None:
                    raise RuntimeError(result.stdout)
                return int(match[1])

            samples = {key: [] for key in commands}
            try:
                for impl in commands:
                    run_once(impl, "warmup")
                for i in range(args.rounds):
                    for impl in ("python", "rust") if i % 2 == 0 else ("rust", "python"):
                        samples[impl].append(run_once(impl, str(i)))
            finally:
                server.shutdown()
        print(json.dumps({"iterations_each": args.rounds,
                          "method": "Linux/X11, Python source vs Rust release, offline song lookup followed by real HTTP/MP3, excludes GUI launch",
                          "yt_dlp": subprocess.check_output([args.yt_dlp, "--version"], text=True).strip(),
                          "median_ms": {key: statistics.median(values) for key, values in samples.items()},
                          "samples_ms": samples}, indent=2))


if __name__ == "__main__":
    main()
