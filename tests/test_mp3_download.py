from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import mp3_download


class QueryLoadingTests(unittest.TestCase):
    def test_load_queries_normalizes_supported_separators(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            input_file = Path(temp_dir) / "songs.txt"
            input_file.write_text(
                "\n".join(
                    [
                        "# ignored",
                        "",
                        "Artist; Title",
                        "Other | Song",
                        "Plain Artist - Plain Title",
                    ]
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                mp3_download.load_queries(input_file),
                [
                    "Artist - Title",
                    "Other - Song",
                    "Plain Artist - Plain Title",
                ],
            )


class ErrorHandlingTests(unittest.TestCase):
    def test_classify_javascript_runtime_error(self) -> None:
        category, detail = mp3_download.classify_download_error(
            RuntimeError("No supported JavaScript runtime could be found")
        )

        self.assertEqual(category, "JAVASCRIPT RUNTIME ERROR")
        self.assertIn("JavaScript runtime", detail)

    def test_short_error_uses_first_non_empty_line(self) -> None:
        self.assertEqual(
            mp3_download.short_error(RuntimeError("\nfirst line\nsecond line")),
            "first line",
        )


class RuntimeOptionTests(unittest.TestCase):
    def test_build_ydl_options_sets_js_runtime_and_ejs_policy(self) -> None:
        runtime_path = Path("tools") / "node.exe"
        ffmpeg_path = Path("ffmpeg") / "bin" / "ffmpeg.exe"
        archive_file = Path("downloads") / "downloaded.txt"
        runtime = mp3_download.JavascriptRuntime(
            "node",
            runtime_path,
            "24.18.0",
        )

        options = mp3_download.build_ydl_options(
            Path("downloads"),
            archive_file,
            ffmpeg_path,
            quiet=True,
            progress_hook=None,
            js_runtime=runtime,
            cookies_browser=None,
        )

        self.assertEqual(
            options["js_runtimes"],
            {"node": {"path": str(runtime_path)}},
        )
        self.assertEqual(options["remote_components"], [])
        self.assertEqual(options["ffmpeg_location"], str(ffmpeg_path.parent))
        self.assertEqual(options["download_archive"], str(archive_file))
        self.assertEqual(options["source_address"], "0.0.0.0")
        self.assertEqual(options["retries"], 3)
        self.assertEqual(options["fragment_retries"], 3)

    def test_build_ydl_options_accepts_browser_cookies(self) -> None:
        options = mp3_download.build_ydl_options(
            Path("downloads"),
            None,
            Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
            quiet=True,
            progress_hook=None,
            js_runtime=None,
            cookies_browser="chrome",
        )

        self.assertEqual(options["cookiesfrombrowser"], ("chrome",))

    def test_iter_cookie_browsers_accepts_fallbacks(self) -> None:
        self.assertEqual(
            list(mp3_download._iter_cookie_browsers(("edge", "chrome"))),
            ["edge", "chrome"],
        )

    def test_search_query_variants_cover_thasupreme_typo(self) -> None:
        self.assertIn(
            "fuck 3x thasup",
            mp3_download._search_query_variants("fuck ex thasupreme"),
        )

    def test_cookie_database_missing_is_cookie_load_error(self) -> None:
        self.assertTrue(
            mp3_download._is_cookie_load_error(
                RuntimeError("could not find firefox cookies database")
            )
        )

    def test_find_cookies_file_prefers_env_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            cookies_file = Path(temp_dir) / "cookies.txt"
            cookies_file.write_text("# Netscape HTTP Cookie File\n", encoding="utf-8")

            with mock.patch.dict(
                os.environ,
                {"MP3_DOWNLOADER_COOKIES_FILE": str(cookies_file)},
            ):
                self.assertEqual(mp3_download.find_cookies_file(), cookies_file)

    @mock.patch.dict(
        os.environ,
        {
            "MP3_DOWNLOADER_JS_RUNTIME": "node",
            "MP3_DOWNLOADER_NODE_PATH": r"C:\Program Files\nodejs\node.exe",
        },
    )
    @mock.patch("mp3_download._safe_exists", return_value=False)
    @mock.patch("mp3_download._check_executable_output", return_value="v24.18.0")
    def test_find_javascript_runtime_uses_configured_node(
        self,
        _check_output: mock.Mock,
        _safe_exists: mock.Mock,
    ) -> None:
        runtime = mp3_download.find_javascript_runtime()

        self.assertIsNotNone(runtime)
        assert runtime is not None
        self.assertEqual(runtime.name, "node")
        self.assertEqual(runtime.version, "24.18.0")

    @mock.patch.dict(
        os.environ,
        {
            "MP3_DOWNLOADER_JS_RUNTIME": "node",
            "MP3_DOWNLOADER_NODE_PATH": r"C:\Program Files\nodejs\node.exe",
        },
    )
    @mock.patch("mp3_download._safe_exists", return_value=False)
    @mock.patch("mp3_download._check_executable_output")
    def test_find_javascript_runtime_rejects_old_node(
        self,
        check_output: mock.Mock,
        _safe_exists: mock.Mock,
    ) -> None:
        def fake_output(path: Path, _args: tuple[str, ...]) -> str | None:
            return "v20.19.2" if "node" in str(path).lower() else None

        check_output.side_effect = fake_output

        self.assertIsNone(mp3_download.find_javascript_runtime())


class ExecutableProbeTests(unittest.TestCase):
    @mock.patch("mp3_download._safe_exists", return_value=True)
    @mock.patch("subprocess.run")
    def test_windows_probe_hides_the_console(self, run: mock.Mock, _exists: mock.Mock) -> None:
        run.return_value = SimpleNamespace(returncode=0, stdout="v24.18.0", stderr="")
        exe = Path("node.exe")
        with mock.patch.object(sys, "platform", "win32"), mock.patch.object(
            subprocess, "CREATE_NO_WINDOW", 0x08000000, create=True
        ):
            self.assertEqual(
                mp3_download._check_executable_output(exe, ("--version",)), "v24.18.0"
            )

        self.assertEqual(run.call_args.args[0], [str(exe), "--version"])
        self.assertEqual(run.call_args.kwargs["creationflags"], 0x08000000)
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)

    @mock.patch("mp3_download._safe_exists", return_value=True)
    @mock.patch("subprocess.run")
    def test_other_platform_probe_does_not_pass_windows_flags(
        self, run: mock.Mock, _exists: mock.Mock
    ) -> None:
        run.return_value = SimpleNamespace(returncode=0, stdout="v24.18.0", stderr="")
        exe = Path("node")
        with mock.patch.object(sys, "platform", "linux"):
            mp3_download._check_executable_output(exe, ("--version",))

        self.assertNotIn("creationflags", run.call_args.kwargs)

    @mock.patch("mp3_download._safe_exists", return_value=False)
    @mock.patch("subprocess.run")
    def test_missing_candidate_does_not_spawn_a_process(
        self, run: mock.Mock, _exists: mock.Mock
    ) -> None:
        self.assertIsNone(mp3_download._check_executable_output(Path("missing"), ("--version",)))
        run.assert_not_called()


class SearchSessionTests(unittest.TestCase):
    @mock.patch("mp3_download._search_query_variants", return_value=["first", "second"])
    @mock.patch("mp3_download.build_ydl_options")
    def test_variants_share_a_metadata_only_session(
        self, build_options: mock.Mock, _variants: mock.Mock
    ) -> None:
        built_options = {
            "postprocessors": [{"key": "FFmpegExtractAudio"}],
            "progress_hooks": [object()],
            "download_archive": "archive.txt",
            "cookiefile": "cookies.txt",
        }
        build_options.return_value = built_options
        metadata = mock.MagicMock()
        metadata.__enter__.return_value = metadata
        metadata.extract_info.side_effect = [None, {"entries": [{"id": "test-id"}]}]
        downloader = mock.MagicMock()
        downloader.__enter__.return_value = downloader
        downloader.extract_info.return_value = {"title": "Test song"}
        youtube_dl = mock.Mock(side_effect=[metadata, downloader])
        runtime = mp3_download.JavascriptRuntime("node", Path("node"), "24.0.0")

        with mock.patch.dict(sys.modules, {"yt_dlp": SimpleNamespace(YoutubeDL=youtube_dl)}):
            title = mp3_download.download_mp3(
                "test song", Path("downloads"), None, Path("ffmpeg"), js_runtime=runtime
            )

        self.assertEqual(title, "Test song")
        self.assertEqual(youtube_dl.call_count, 2)
        search_options = youtube_dl.call_args_list[0].args[0]
        self.assertEqual(
            search_options,
            {"skip_download": True, "extract_flat": "in_playlist", "cookiefile": "cookies.txt"},
        )
        self.assertIs(youtube_dl.call_args_list[1].args[0], built_options)
        metadata.extract_info.assert_has_calls([
            mock.call("ytsearch8:first", download=False),
            mock.call("ytsearch8:second", download=False),
        ])
        downloader.extract_info.assert_called_once_with(
            "https://www.youtube.com/watch?v=test-id", download=True
        )


class FfmpegDiscoveryTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "WinGet fallback is Windows-only")
    @mock.patch("mp3_download._is_usable_executable", return_value=False)
    @mock.patch("mp3_download._iter_ffmpeg_candidates")
    def test_find_ffmpeg_trusts_winget_package_layout(
        self,
        iter_candidates: mock.Mock,
        _is_usable: mock.Mock,
    ) -> None:
        candidate = Path(
            r"C:\Users\me\AppData\Local\Microsoft\WinGet\Packages"
            r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
            r"\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"
        )
        iter_candidates.return_value = [candidate]

        self.assertEqual(mp3_download.find_ffmpeg(), candidate)


if __name__ == "__main__":
    unittest.main()
