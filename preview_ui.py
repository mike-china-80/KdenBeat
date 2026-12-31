"""Preview window of the selected shots, opened only by `auto_beat.py --preview`.

Uses tkinter (standard library). Nothing is written to the footage folder:
thumbnails live in a temporary folder removed when the window closes.
"""
import os
import shutil
import subprocess
import tempfile
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import ttk

THUMB_WIDTH, THUMB_HEIGHT = 160, 90
TIMELINE_WIDTH, TIMELINE_HEIGHT = 1000, 70
KEPT, EXCLUDED = "Gardé", "Exclu"
THUMBNAIL_TIMEOUT = 60  # seconds, per ffmpeg call


def display_available():
    """Returns True when tkinter can open a window (a display is present)."""
    try:
        root = tk.Tk()
    except tk.TclError:
        return False
    root.destroy()
    return True


def format_time(seconds):
    """Formats seconds as mm:ss.s."""
    minutes, rest = divmod(max(0.0, seconds), 60)
    return f"{int(minutes):02d}:{rest:04.1f}"


def extract_thumbnail(ffmpeg, video_path, seconds, output_path):
    """Writes one 160x90 PNG frame of the video; returns True on success."""
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{seconds:.3f}",
               "-i", video_path, "-frames:v", "1",
               "-vf", f"scale={THUMB_WIDTH}:{THUMB_HEIGHT}", output_path]
    try:
        result = subprocess.run(command, capture_output=True, timeout=THUMBNAIL_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and os.path.isfile(output_path)


class PreviewWindow:
    """The window: timeline, scrolling list of shot cards, action bar."""

    def __init__(self, root, catalog, cuts, beat_times, music_path, shots,
                 reroll, regenerate, ffmpeg, thumb_dir):
        self.root, self.catalog, self.cuts = root, catalog, cuts
        self.beat_times, self.reroll, self.regenerate = beat_times, reroll, regenerate
        self.ffmpeg, self.thumb_dir = ffmpeg, thumb_dir
        self.shots = list(shots)
        self.kept = [True] * len(shots)
        self.durations = [b - a for a, b in zip(cuts, cuts[1:])]
        self.result = None
        self.images = [None] * len(shots)    # references kept so tkinter does not drop them
        self.cards = []
        self.generation = 0                  # makes thumbnail names unique after a redraw
        self.pool = ThreadPoolExecutor(max_workers=4)
        root.title(f"Aperçu des plans — {os.path.basename(music_path)} — "
                   f"{len(shots)} plans sur {len(catalog)} rushs")
        self.build_timeline()
        self.build_list()
        self.build_actions()
        root.protocol("WM_DELETE_WINDOW", self.cancel)
        self.load_thumbnails(range(len(shots)))
        self.refresh_all()

    # ---- construction -------------------------------------------------
    def build_timeline(self):
        self.timeline = tk.Canvas(self.root, width=TIMELINE_WIDTH, height=TIMELINE_HEIGHT,
                                  background="white", highlightthickness=1)
        self.timeline.pack(side="top", fill="x", padx=6, pady=6)

    def build_list(self):
        frame = ttk.Frame(self.root)
        frame.pack(side="top", fill="both", expand=True, padx=6)
        self.scroll_canvas = tk.Canvas(frame, highlightthickness=0, height=420)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.scroll_canvas.yview)
        self.scroll_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.scroll_canvas.pack(side="left", fill="both", expand=True)
        self.list_frame = ttk.Frame(self.scroll_canvas)
        window = self.scroll_canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_frame.bind("<Configure>", lambda e: self.scroll_canvas.configure(
            scrollregion=self.scroll_canvas.bbox("all")))
        self.scroll_canvas.bind("<Configure>", lambda e: self.scroll_canvas.itemconfigure(
            window, width=e.width))
        self.root.bind_all("<MouseWheel>", lambda e: self.scroll_canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))
        self.root.bind_all("<Button-4>", lambda e: self.scroll_canvas.yview_scroll(-1, "units"))
        self.root.bind_all("<Button-5>", lambda e: self.scroll_canvas.yview_scroll(1, "units"))
        for index in range(len(self.shots)):
            self.cards.append(self.build_card(index))

    def build_card(self, index):
        card = ttk.Frame(self.list_frame, relief="groove", padding=4)
        card.pack(fill="x", pady=2)
        thumbnail = tk.Label(card, width=THUMB_WIDTH // 8, height=THUMB_HEIGHT // 16,
                             background="#cccccc")
        thumbnail.pack(side="left")
        info = ttk.Label(card, justify="left", width=52)
        info.pack(side="left", padx=8)
        status = ttk.Label(card, width=14)
        status.pack(side="left")
        buttons = ttk.Frame(card)
        buttons.pack(side="right")
        for label, action in (("Garder", self.keep), ("Exclure", self.exclude),
                              ("Remplacer", self.replace)):
            ttk.Button(buttons, text=label, command=lambda a=action, i=index: a(i)).pack(side="left", padx=2)
        return {"thumbnail": thumbnail, "info": info, "status": status}

    def build_actions(self):
        bar = ttk.Frame(self.root, padding=6)
        bar.pack(side="bottom", fill="x")
        ttk.Button(bar, text="Tout régénérer", command=self.regenerate_all).pack(side="left")
        ttk.Button(bar, text="Annuler", command=self.cancel).pack(side="right", padx=4)
        self.confirm_button = ttk.Button(bar, text="Confirmer", command=self.confirm)
        self.confirm_button.pack(side="right")
        self.summary = ttk.Label(bar)
        self.summary.pack(side="right", padx=12)

    # ---- thumbnails ---------------------------------------------------
    def load_thumbnails(self, indexes):
        """Extracts the frames in parallel, then shows them (or a substitute)."""
        self.generation += 1
        jobs = []
        for index in indexes:
            video, start = self.shots[index]
            path = os.path.join(self.thumb_dir, f"shot_{index:04d}_{self.generation}.png")
            jobs.append((index, path, self.pool.submit(
                extract_thumbnail, self.ffmpeg, self.catalog[video]["path"], start, path)))
        for index, path, job in jobs:
            self.images[index] = self.read_image(path) if job.result() else None
            self.show_thumbnail(index)

    @staticmethod
    def read_image(path):
        try:
            return tk.PhotoImage(file=path)
        except tk.TclError:
            return None

    def show_thumbnail(self, index):
        label = self.cards[index]["thumbnail"]
        image = self.images[index]
        if image is None:
            label.configure(image="", text="Vignette\nindisponible")
        else:
            label.configure(image=image, text="", width=THUMB_WIDTH, height=THUMB_HEIGHT)

    # ---- display ------------------------------------------------------
    def refresh_card(self, index):
        video, start = self.shots[index]
        end = start + self.durations[index]
        card = self.cards[index]
        card["info"].configure(text=(
            f"Plan {index + 1} — {os.path.basename(self.catalog[video]['path'])}\n"
            f"Entrée {format_time(start)}  Sortie {format_time(end)}\n"
            f"Position {format_time(self.cuts[index])}  Durée {self.durations[index]:.1f} s"))
        card["status"].configure(text=KEPT if self.kept[index] else EXCLUDED)

    def refresh_all(self):
        for index in range(len(self.shots)):
            self.refresh_card(index)
        self.draw_timeline()
        count = sum(self.kept)
        self.summary.configure(text=f"{count} plan(s) gardé(s) sur {len(self.shots)}")
        self.confirm_button.state(["!disabled"] if count else ["disabled"])

    def draw_timeline(self):
        canvas, end = self.timeline, self.cuts[-1]
        canvas.delete("all")
        scale = (TIMELINE_WIDTH - 2) / end
        for beat in self.beat_times:
            x = beat * scale
            canvas.create_line(x, 0, x, 12, fill="#bbbbbb")
        for index, (a, b) in enumerate(zip(self.cuts, self.cuts[1:])):
            kept = self.kept[index]
            canvas.create_rectangle(a * scale, 20, b * scale, 60,
                                    fill="#9ecbff" if kept else "white",
                                    stipple="" if kept else "gray50", outline="black")
            if (b - a) * scale >= 14:
                canvas.create_text((a + b) / 2 * scale, 40,
                                   text=str(index + 1) if kept else f"{index + 1}✗")
        for cut in self.cuts:
            canvas.create_line(cut * scale, 14, cut * scale, 64, fill="red")

    # ---- actions ------------------------------------------------------
    def keep(self, index):
        self.kept[index] = True
        self.refresh_all()

    def exclude(self, index):
        self.kept[index] = False
        self.refresh_all()

    def replace(self, index):
        self.shots[index] = self.reroll(self.shots, index)
        self.load_thumbnails([index])
        self.refresh_all()

    def regenerate_all(self):
        self.shots = list(self.regenerate())
        self.kept = [True] * len(self.shots)
        self.load_thumbnails(range(len(self.shots)))
        self.refresh_all()

    def confirm(self):
        if not any(self.kept):
            return
        self.result = [shot if kept else None for shot, kept in zip(self.shots, self.kept)]
        self.close()

    def cancel(self):
        self.result = None
        self.close()

    def close(self):
        self.pool.shutdown(wait=False)
        self.root.destroy()


def show_preview(catalog, cuts, beat_times, music_path, shots, reroll, regenerate, ffmpeg):
    """Opens the preview window and blocks until Confirm or Cancel.

    Args:
        catalog: list of {"path", "duration", "action"} per usable video.
        cuts: cut times in seconds; there are len(cuts) - 1 shots.
        beat_times: beat times for the timeline grid.
        music_path: music file, shown in the title.
        shots: list of (video index, start in seconds), one per shot.
        reroll: reroll(shots, index) -> new (video index, start) for that shot.
        regenerate: regenerate() -> a fresh list of shots.
        ffmpeg: ffmpeg executable used for the thumbnails.

    Returns:
        A list aligned with the shots, with None for each excluded shot, or
        None when cancelled (or the window was closed).
    """
    thumb_dir = tempfile.mkdtemp(prefix="montage_beat_preview_")
    try:
        root = tk.Tk()
        window = PreviewWindow(root, catalog, cuts, beat_times, music_path, shots,
                               reroll, regenerate, ffmpeg, thumb_dir)
        root.mainloop()
        return window.result
    finally:
        shutil.rmtree(thumb_dir, ignore_errors=True)
