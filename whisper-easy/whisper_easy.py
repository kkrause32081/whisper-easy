"""
Whisper Easy - simple offline audio/video transcriber for Windows.

Revision: rev A
Date:     2026-12-11
Engine:   faster-whisper (open-source Whisper, CPU only, int8)

Behavior:
  1. User clicks the big "Choose a recording" button.
  2. User clicks "Start". Progress bar shows percent done.
  3. A .txt file is saved next to the recording and opened in Notepad.
  4. Every run writes a diagnostic log to:
       %LOCALAPPDATA%\\WhisperEasy\\whisper_easy.log
     (If something fails, the error window shows this path.)
"""

import os
import sys
import time
import logging
import platform
import threading
import traceback
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Whisper Easy"
APP_REV = "rev A"

# ---------------------------------------------------------------- paths / log


def app_dir():
    """Folder that holds the .exe (installed) or this script (development)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def model_dir():
    return os.path.join(app_dir(), "model")


def log_path():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    folder = os.path.join(base, "WhisperEasy")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "whisper_easy.log")


LOG_FILE = log_path()
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("whisper_easy")

MEDIA_TYPES = [
    ("Audio and video", "*.mp3 *.wav *.m4a *.mp4 *.mov *.wma *.aac *.flac *.ogg *.opus *.mkv *.avi *.webm *.m4v *.3gp"),
    ("All files", "*.*"),
]

LANGUAGES = [
    ("Detect automatically", None),
    ("English", "en"),
    ("Spanish", "es"),
    ("French", "fr"),
    ("German", "de"),
    ("Italian", "it"),
    ("Portuguese", "pt"),
]


def log_environment():
    log.info("=== %s %s starting ===", APP_NAME, APP_REV)
    log.info("python=%s platform=%s", sys.version.replace("\n", " "), platform.platform())
    log.info("frozen=%s app_dir=%s", getattr(sys, "frozen", False), app_dir())
    log.info("model_dir=%s exists=%s", model_dir(), os.path.isdir(model_dir()))
    if os.path.isdir(model_dir()):
        try:
            log.info("model files=%s", sorted(os.listdir(model_dir())))
        except Exception:
            log.exception("could not list model dir")
    log.info("cpu_count=%s", os.cpu_count())


# ---------------------------------------------------------------- core


def pick_output_path(media_path):
    """Save the .txt beside the recording; fall back to Documents if not writable."""
    stem = os.path.splitext(media_path)[0]
    candidate = stem + " - transcript.txt"
    try:
        with open(candidate, "a", encoding="utf-8"):
            pass
        return candidate
    except OSError:
        docs = os.path.join(os.path.expanduser("~"), "Documents")
        os.makedirs(docs, exist_ok=True)
        name = os.path.basename(stem) + " - transcript.txt"
        return os.path.join(docs, name)


def transcribe(media_path, language, on_progress, cancel_event):
    """Run Whisper. Returns the output .txt path, or None if cancelled."""
    from faster_whisper import WhisperModel  # imported late so the window opens fast

    on_progress(0, "Getting ready... (the first start can take a minute)")
    t0 = time.time()
    threads = max(1, (os.cpu_count() or 2) - 1)
    model = WhisperModel(
        model_dir(),
        device="cpu",
        compute_type="int8",
        cpu_threads=threads,
        local_files_only=True,
    )
    log.info("model loaded in %.1fs threads=%s", time.time() - t0, threads)

    on_progress(1, "Listening to your recording...")
    segments, info = model.transcribe(
        media_path,
        language=language,
        beam_size=1,           # fastest setting; fine for older PCs
        vad_filter=False,      # avoids an extra dependency
        condition_on_previous_text=False,
    )
    total = max(info.duration or 1.0, 1.0)
    log.info("language=%s prob=%.2f duration=%.1fs", info.language, info.language_probability, total)

    lines = []
    for seg in segments:
        if cancel_event.is_set():
            log.info("cancelled by user")
            return None
        text = seg.text.strip()
        if text:
            lines.append(text)
        pct = min(99, int(seg.end / total * 100))
        on_progress(pct, "Working... %d%% done" % pct)

    out = pick_output_path(media_path)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    log.info("wrote %s (%d lines) total %.1fs", out, len(lines), time.time() - t0)
    return out


# ---------------------------------------------------------------- GUI


class App:
    def __init__(self, root):
        self.root = root
        self.media_path = None
        self.worker = None
        self.cancel_event = threading.Event()

        root.title(APP_NAME)
        root.geometry("640x520")
        root.minsize(560, 460)

        big = ("Segoe UI", 16)
        huge = ("Segoe UI", 20, "bold")
        self.big = big

        style = ttk.Style()
        style.configure("Big.TButton", font=huge, padding=14)
        style.configure("Med.TButton", font=big, padding=8)

        pad = {"padx": 24, "pady": 8}

        ttk.Label(root, text="Turn a recording into text", font=huge).pack(**pad)

        self.choose_btn = ttk.Button(
            root, text="1.  Choose a recording", style="Big.TButton", command=self.choose
        )
        self.choose_btn.pack(fill="x", **pad)

        self.file_label = ttk.Label(
            root, text="No recording chosen yet", font=big, wraplength=580, justify="center"
        )
        self.file_label.pack(**pad)

        lang_row = ttk.Frame(root)
        lang_row.pack(**pad)
        ttk.Label(lang_row, text="Language spoken:", font=big).pack(side="left", padx=(0, 10))
        self.lang_var = tk.StringVar(value=LANGUAGES[0][0])
        self.lang_box = ttk.Combobox(
            lang_row,
            textvariable=self.lang_var,
            values=[n for n, _ in LANGUAGES],
            state="readonly",
            font=big,
            width=20,
        )
        self.lang_box.pack(side="left")

        self.start_btn = ttk.Button(
            root, text="2.  Start", style="Big.TButton", command=self.start, state="disabled"
        )
        self.start_btn.pack(fill="x", **pad)

        self.progress = ttk.Progressbar(root, maximum=100, length=560)
        self.progress.pack(fill="x", **pad)

        self.status = ttk.Label(root, text="", font=big, wraplength=580, justify="center")
        self.status.pack(**pad)

        self.cancel_btn = ttk.Button(
            root, text="Stop", style="Med.TButton", command=self.cancel, state="disabled"
        )
        self.cancel_btn.pack(**pad)

        root.protocol("WM_DELETE_WINDOW", self.on_close)

    # -- actions
    def choose(self):
        path = filedialog.askopenfilename(title="Choose a recording", filetypes=MEDIA_TYPES)
        if path:
            self.media_path = path
            self.file_label.config(text=os.path.basename(path))
            self.start_btn.config(state="normal")
            self.status.config(text="Ready. Click Start.")
            self.progress["value"] = 0
            log.info("chosen file: %s", path)

    def start(self):
        if not self.media_path:
            return
        if not os.path.isdir(model_dir()):
            self.fail("The speech model is missing.\n\nExpected folder:\n" + model_dir())
            return
        self.cancel_event.clear()
        self.choose_btn.config(state="disabled")
        self.start_btn.config(state="disabled")
        self.lang_box.config(state="disabled")
        self.cancel_btn.config(state="normal")
        lang = dict(LANGUAGES)[self.lang_var.get()]
        self.worker = threading.Thread(target=self.run, args=(self.media_path, lang), daemon=True)
        self.worker.start()

    def cancel(self):
        self.cancel_event.set()
        self.status.config(text="Stopping...")

    def on_close(self):
        if self.worker and self.worker.is_alive():
            if not messagebox.askyesno(APP_NAME, "Still working. Close anyway?"):
                return
        self.root.destroy()
        os._exit(0)

    # -- worker thread
    def run(self, path, lang):
        try:
            out = transcribe(path, lang, self.set_progress, self.cancel_event)
            if out is None:
                self.root.after(0, self.finish_cancelled)
            else:
                self.root.after(0, lambda: self.finish_ok(out))
        except Exception:
            tb = traceback.format_exc()
            log.error("transcription failed:\n%s", tb)
            self.root.after(0, lambda: self.fail("Something went wrong.\n\n" + tb.strip().splitlines()[-1]))

    def set_progress(self, pct, msg):
        self.root.after(0, lambda: (self.progress.config(value=pct), self.status.config(text=msg)))

    # -- UI updates (main thread)
    def reset_buttons(self):
        self.choose_btn.config(state="normal")
        self.start_btn.config(state="normal" if self.media_path else "disabled")
        self.lang_box.config(state="readonly")
        self.cancel_btn.config(state="disabled")

    def finish_ok(self, out):
        self.progress["value"] = 100
        self.status.config(text="Done! Your text file is open.")
        self.reset_buttons()
        try:
            os.startfile(out)  # Windows only: opens in Notepad
        except Exception:
            log.exception("could not open output")
            messagebox.showinfo(APP_NAME, "Done. Your text file is here:\n\n" + out)

    def finish_cancelled(self):
        self.progress["value"] = 0
        self.status.config(text="Stopped.")
        self.reset_buttons()

    def fail(self, message):
        self.status.config(text="Something went wrong.")
        self.progress["value"] = 0
        self.reset_buttons()
        messagebox.showerror(
            APP_NAME,
            message + "\n\nA report was saved here, for whoever helps you:\n" + LOG_FILE,
        )


def main():
    log_environment()
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log.exception("fatal error at startup")
        raise
