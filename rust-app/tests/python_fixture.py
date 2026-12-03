"""Start the original Python GUI and run the same synthetic-search fixture."""
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mp3_downloader_gui import Mp3DownloaderGui

app = Mp3DownloaderGui()
output = Path(os.environ["MP3_GUI_FIXTURE_DIR"])
app.output_dir.set(str(output))
if os.environ.get("MP3_GUI_FIXTURE_MODE") == "songs":
    app.manual_songs_text.insert("1.0", "Artista | Titolo")
else:
    app._set_mode("links")
    app.youtube_urls_text.insert("1.0", os.environ["MP3_GUI_FIXTURE_URL"])
start = 0


def check():
    if app.download_button["state"] == "disabled":
        if time.perf_counter() - start > 20:
            app.destroy()
            raise SystemExit("fixture timed out")
        app.after(5, check)
        return
    log = app.log_text.get("1.0", "end")
    if "[ok]" not in log or "%" not in log or len(list(output.glob("*.mp3"))) != 1 or not (output / "downloaded.txt").is_file():
        app.destroy()
        raise SystemExit(f"conversion/archive/progress failed: {log}")
    print(f"click-to-completion-ms={round((time.perf_counter() - start) * 1000)}", flush=True)
    app.destroy()


def begin():
    global start
    start = time.perf_counter()
    app.download_button.invoke()
    if app.download_button["state"] != "disabled":
        app.destroy()
        raise SystemExit("worker did not start")
    app.after(1, check)


app.after(1, begin)
app.mainloop()
