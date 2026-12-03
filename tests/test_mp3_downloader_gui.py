from __future__ import annotations

import queue
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

import mp3_downloader_gui


class GuiQueryLoadingTests(unittest.TestCase):
    def test_load_queries_from_text_normalizes_manual_songs(self) -> None:
        self.assertEqual(
            mp3_downloader_gui.load_queries_from_text(
                "# ignore\n\nArtist; Title\nOther | Song\nPlain - Track\n"
            ),
            ["Artist - Title", "Other - Song", "Plain - Track"],
        )

    def test_wordmark_uses_mp3_downloader_only(self) -> None:
        self.assertIn("____   _____", mp3_downloader_gui.WORDMARK)
        self.assertNotIn("MP3 Downloader", mp3_downloader_gui.WORDMARK)

    def test_progress_bar_is_ascii_percent(self) -> None:
        self.assertEqual(
            mp3_downloader_gui.Mp3DownloaderGui._progress_bar(50),
            "[############............]  50%",
        )

    def test_progress_percent_uses_downloaded_and_total_bytes(self) -> None:
        self.assertEqual(
            mp3_downloader_gui.Mp3DownloaderGui._progress_percent(
                {"downloaded_bytes": 25, "total_bytes": 100}
            ),
            25.0,
        )


class GuiLogTests(unittest.TestCase):
    def test_log_queue_retains_recent_entries_and_limits_message_size(self) -> None:
        app = SimpleNamespace(log_queue=queue.Queue(maxsize=2))
        log = mp3_downloader_gui.Mp3DownloaderGui._log
        log(app, "old")
        log(app, "recent")
        log(app, "x" * (mp3_downloader_gui.LOG_MESSAGE_LIMIT + 10))

        self.assertEqual(app.log_queue.get_nowait()[0], "recent")
        message, _ = app.log_queue.get_nowait()
        self.assertEqual(len(message), mp3_downloader_gui.LOG_MESSAGE_LIMIT)
        self.assertTrue(message.endswith("…"))

    def test_log_poll_batches_and_preserves_a_scrolled_view(self) -> None:
        log_text = Mock()
        log_text.yview.return_value = (0.25, 0.75)
        log_text.index.return_value = f"{mp3_downloader_gui.LOG_LINES + 4}.0"
        log_text.tag_names.return_value = ()
        app = SimpleNamespace(
            ui_queue=queue.Queue(),
            log_queue=queue.Queue(),
            log_text=log_text,
            after=Mock(),
            _poll_log_queue=Mock(),
        )
        for i in range(mp3_downloader_gui.LOG_BATCH + 1):
            app.log_queue.put((f"line {i}", mp3_downloader_gui.ON_DARK))

        mp3_downloader_gui.Mp3DownloaderGui._poll_log_queue(app)

        self.assertEqual(app.log_queue.qsize(), 1)
        log_text.insert.assert_called_once()
        log_text.tag_configure.assert_called_once()
        log_text.delete.assert_called_once_with("1.0", "4.0")
        log_text.see.assert_not_called()
        log_text.configure.assert_called_with(state="disabled")
        app.after.assert_called_once_with(16, app._poll_log_queue)

    def test_worker_posts_button_state_back_to_gui_thread(self) -> None:
        app = SimpleNamespace(ui_queue=queue.Queue(), download_button=Mock())
        apply = mp3_downloader_gui.Mp3DownloaderGui._set_buttons_enabled
        worker = threading.Thread(target=apply, args=(app, True))
        worker.start()
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        app.download_button.configure.assert_not_called()
        app.ui_queue.get_nowait()()
        app.download_button.configure.assert_called_once_with(state="normal")


if __name__ == "__main__":
    unittest.main()
