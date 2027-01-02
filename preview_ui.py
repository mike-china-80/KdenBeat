"""Preview window of the selected shots, opened only by `auto_beat.py --preview`.

Uses tkinter (standard library). Nothing is written to the footage folder:
thumbnails and playback excerpts live in a temporary folder removed when the
window closes.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from tkinter import filedialog, messagebox, ttk

THUMB_WIDTH, THUMB_HEIGHT = 160, 90
TIMELINE_WIDTH, TIMELINE_HEIGHT = 1000, 70
KEPT, EXCLUDED = "Gardé", "Exclu"
KEEP, EXCLUDE = "Garder", "Exclure"
KEEP_ACTIVE, EXCLUDE_ACTIVE = "✓ Garder", "✗ Exclure"  # D16: the active state is text, never color alone
BEFORE, AFTER = "Avant", "Après"
BEFORE_ACTIVE, AFTER_ACTIVE = "✓ Avant", "✓ Après"  # D18/D16: the active direction is text, never color alone
DIRECTION_BEFORE, DIRECTION_AFTER = "avant", "après"
START_MARKER = "(début)"  # D18/D19: shown on the card when the start reached 0 s
PLAY, STOP = "Lire", "Arrêter"
PLAYER_UNAVAILABLE = "Lecture indisponible"
REGENERATE_ALL = "Tout régénérer"
CONFIRM_REGENERATE = "Confirmer la régénération ?"
CONFIRM_TIMEOUT_MS = 5000     # seconds*1000: the confirm label reverts after 5 s (D15)
EXCLUDED_REPLACED = "Plan {n} exclu : remplacé par {fichier} (entrée {t})."
EXCLUDED_NO_ALTERNATIVE = ("Plan {n} exclu : aucun autre plan disponible pour cet emplacement. "
                           "Trou restant : {hole:.1f} s — ajoutez des rushs ou gardez des plans plus longs.")
EXCLUDED_ALREADY_COVERED = ("Plan {n} exclu : la sélection couvre déjà toute la chanson "
                            "({song:.1f} s), aucun remplacement nécessaire.")
STATUS_PREFIXES = ("Trou", "Plan ", "Durée moyenne")  # fill_status texts that refresh_all may clear as stale
STATUS_MIN_WRAP = 240     # pixels: narrowest wraplength of the status line
STATUS_MARGIN = 24        # pixels: window width not available to the status line
FILL_HOLE = "Trou restant : {hole:.1f} s — ajoutez des rushs ou gardez des plans plus longs."
CLOSE_GAPS = "Combler les trous"
ABOUT = "À propos"
ABOUT_TITLE = "À propos de montage_beat"
HOLES_QUESTION = ("Il reste {hole:.1f} s sans image (écran noir).\n\n"
                  "OK : combler puis écrire le projet.\nAnnuler : ne rien écrire.")
IMPOSSIBLE_COVERAGE = ("Couverture impossible : {hole:.1f} s restent sans plan — "
                       "ajoutez des rushs utilisables.")
ADD_MUSIC = "Ajouter un morceau…"
ADD_MUSIC_WARNING = ("Ajouter un morceau retire tous les plans sur la nouvelle durée : "
                     "vos réglages actuels seront perdus. Continuer ?")
HOLE_TOLERANCE = 0.05     # seconds: a smaller gap is only rounding
ZOOM_IN, ZOOM_OUT = "Zoom +", "Zoom −"
ZOOM_STEP, ZOOM_MAX = 1.5, 20.0
SHORT_SLOT = 1.0          # an empty slot shorter than this goes to the previous shot
GRAB_PIXELS = 7           # distance to a red bar that grabs it
SLIDE_LEFT, SLIDE_RIGHT = "◀", "▶"
SHOT_LENGTH = "Durée moyenne d'un plan (s) :"
SHOT_LENGTH_APPLY = "Redécouper"
SHOT_LENGTH_MIN, SHOT_LENGTH_MAX = 0.8, 30.0
SHOT_LENGTH_WARNING = ("Redécouper en plans de {length:.1f} s en moyenne (environ {count} plans) "
                       "retire tous les plans : vos réglages actuels seront perdus. Continuer ?")
SHOT_LENGTH_INVALID = "Durée moyenne : un nombre de secondes entre 0,8 et 30."
ABANDON_EDITS = "Fermer sans écrire le projet ? Vos réglages seront perdus."
TRANSITION_LEGEND = ("C = coupe sèche · F = fondu (court 0,2 s / long 0,6 s) · B = balayage (0,3 s). "
                     "Chaque transition peut glisser dans sa bande de slack (± la moitié de sa durée) "
                     "autour de la coupe : le timing entre transitions n'est pas strict.")
SLACK_COLOR = "#a04000"       # slack bands: 6.5:1 contrast on white (>= 3:1 non-text, WCAG 1.4.11)
THUMBNAIL_TIMEOUT = 60    # seconds, per ffmpeg call
THUMBNAIL_POLL_MS = 50    # UI-thread polling interval for thumbnail jobs
PLAYBACK_POLL_MS = 200    # UI-thread polling interval for running players
PLAYBACK_TIMEOUT = 120    # seconds, per ffmpeg excerpt cut (fallback player)
MIN_DURATION = 0.5         # seconds, shortest shot allowed by the resize controls
RESIZE_STEP = 0.5          # seconds, one « − »/« + » press
RESIZE_STEP_LABEL = f"{RESIZE_STEP:.1f}".replace(".", ",") + " s"  # French label: 0,5 s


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
    # SEC-3 (B-1): the whitelist immediately precedes -i
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{seconds:.3f}",
               "-protocol_whitelist", "file,pipe", "-i", video_path, "-frames:v", "1",
               "-vf", f"scale={THUMB_WIDTH}:{THUMB_HEIGHT}", output_path]
    try:
        result = subprocess.run(command, capture_output=True, timeout=THUMBNAIL_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and os.path.isfile(output_path)


class ShotLength(float):
    """Result of the window asking for another cut: the average shot length, in seconds."""


def resolve_ffplay(ffplay):
    """Returns the ffplay executable to use: the one passed in, else the one on the PATH."""
    return ffplay or shutil.which("ffplay")


def playback_command(ffplay, video_path, start, duration):
    """ffplay argv playing exactly [start, start+duration] of video_path (list argv, never a shell)."""
    # SEC-3 (B-1): the whitelist immediately precedes -i
    return [ffplay, "-autoexit",
            "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
            "-protocol_whitelist", "file,pipe", "-i", video_path]


def system_opener():
    """Path of an OS file opener (xdg-open/open), or None when none is on the PATH."""
    if sys.platform == "win32":
        return None  # Windows uses os.startfile directly
    return shutil.which("xdg-open") or shutil.which("open")


def player_available(ffplay):
    """True when some playback path exists: ffplay, or the OS default player."""
    return ffplay is not None or sys.platform == "win32" or system_opener() is not None


def open_with_system(path):
    """Opens path with the OS default player; returns a Popen handle, or None when impossible."""
    if sys.platform == "win32":
        os.startfile(path)  # local excerpt file produced by this preview
        return None
    opener = system_opener()
    if opener is None:
        return None
    return subprocess.Popen([opener, path],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def write_excerpt(ffmpeg, video_path, start, duration, output_path):
    """Cuts [start, start+duration] of video_path into a temp mp4; returns True on success."""
    # SEC-3 (B-1): the whitelist immediately precedes -i
    command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
               "-ss", f"{start:.3f}", "-t", f"{duration:.3f}",
               "-protocol_whitelist", "file,pipe", "-i", video_path,
               "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
               "-c:a", "aac", output_path]
    try:
        result = subprocess.run(command, capture_output=True, timeout=PLAYBACK_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and os.path.isfile(output_path)


def transition_marker(duration, pattern):
    """D17: the marker letter of one transition — C = coupe sèche (0 s),
    B = balayage (wipe pattern), F = fondu (dissolve, short or long)."""
    if duration <= 0:
        return "C"
    return "B" if pattern else "F"


def terminate_process(process):
    """Terminates a player process: terminate, then kill if it ignores terminate."""
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()


class ToolTip:
    """Small hover tooltip (used for the « − »/« + » resize buttons)."""

    def __init__(self, widget, text):
        self.widget, self.text = widget, text
        self.tip = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, _event=None):
        if self.tip is not None:
            return
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{self.widget.winfo_rootx() + 20}+{self.widget.winfo_rooty() + 10}")
        tk.Label(tip, text=self.text, background="#ffffe0", relief="solid", borderwidth=1).pack()
        self.tip = tip

    def hide(self, _event=None):
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None


class PreviewWindow:
    """The window: timeline, scrolling list of shot cards, action bar."""

    @staticmethod
    def _slot_shot(slot):
        """Normalizes one D4 slot entry to None (empty slot) or a (video index, start) pair."""
        return None if slot is None else (slot[0], slot[1])

    def __init__(self, root, catalog, cuts, beat_times, music_path, shots,
                 reroll, regenerate, ffmpeg, thumb_dir, ffplay=None, initial=None,
                 transitions=None, add_music=False, player=None, shot_length=None):
        self.add_music_available = add_music
        self.player = player             # opens the in-app player; None: external playback
        self.player_window = None
        self.shot_length = shot_length   # None: no re-cut control
        self.music_path = music_path
        self.root, self.catalog, self.cuts = root, catalog, list(cuts)
        self.source_cuts = cuts
        self.beat_times, self.reroll, self.regenerate = beat_times, reroll, regenerate
        self.ffmpeg, self.thumb_dir = ffmpeg, thumb_dir
        self.ffplay = resolve_ffplay(ffplay)
        self.play_available = player_available(self.ffplay)
        # One shots contract (ADR-4), shared with write_project (D4): each slot is
        # None (excluded/empty slot), (video index, start), or (video index, start,
        # duration) for a resumed duration override. `initial` carries the resumed
        # state and takes precedence over the freshly computed `shots`.
        state = list(shots if initial is None else initial)
        if len(state) != len(shots):
            raise ValueError("initial state must have one entry per shot")
        self.shots = [self._slot_shot(slot) for slot in state]
        # D18/D19: per-card extension direction (default Après, never persisted) and
        # the drawn starts, restored by « Garder » after an Avant extension.
        self.directions = [DIRECTION_AFTER] * len(shots)
        self.drawn = [slot[1] if slot is not None else None for slot in self.shots]
        # D15 (MD-13): a fresh preview opens with every shot kept; only a resumed
        # excluded slot opens excluded. The fill never fires on open (AC-UX-fill).
        self.kept = [slot is not None for slot in state]
        # D17 (MD-14): one (duration in seconds, wipe pattern or None) per cut
        # between two shots; None means no information, shown as hard cuts.
        if transitions is None:
            transitions = [(0.0, None)] * max(0, len(shots) - 1)
        self.transitions = list(transitions)
        self.durations = [slot[2] if slot is not None and len(slot) > 2 else b - a
                          for slot, a, b in zip(state, cuts, cuts[1:])]  # single source of durations
        self.result = None
        self.images = [None] * len(shots)    # references kept so tkinter does not drop them
        self.cards = []
        self.tab_order = []                   # focusable widgets, in authored Tab order
        self.zoom = 1.0                       # timeline zoom factor
        self.drag = None                      # slot pressed on the timeline
        self.rejected = [set() for _ in shots]  # excerpts refused for each slot
        self.generation = 0                   # makes thumbnail names unique after a redraw
        self.pending_thumbnails = {}          # index -> (path, future), polled via root.after
        self.players = {}                     # index -> Popen handle of a running player
        self.playing = None                   # index of the card being played, or None
        self._playback_after = None
        self._confirming = False              # « Tout régénérer » confirm mode (D15)
        self._confirm_after = None            # root.after handle of the 5 s label revert
        self._closed = False
        self.pool = ThreadPoolExecutor(max_workers=4)
        root.title(f"Aperçu des plans — {os.path.basename(music_path)} — "
                   f"{len(shots)} plans sur {len(catalog)} rushs")
        self.build_timeline()
        self.build_list()
        self.build_actions()
        root.protocol("WM_DELETE_WINDOW", self.cancel)
        self.load_thumbnails(range(len(shots)))
        self.refresh_all()
        self.opened_state = self.state()
        self._playback_after = root.after(PLAYBACK_POLL_MS, self.poll_playback)

    # ---- construction -------------------------------------------------
    def build_timeline(self):
        self.timeline = tk.Canvas(self.root, width=TIMELINE_WIDTH, height=TIMELINE_HEIGHT,
                                  background="white", highlightthickness=1)
        self.timeline.pack(side="top", fill="x", padx=6, pady=(6, 0))
        xscroll = ttk.Scrollbar(self.root, orient="horizontal", command=self.timeline.xview)
        xscroll.pack(side="top", fill="x", padx=6, pady=(0, 6))
        self.timeline.configure(xscrollcommand=xscroll.set)
        self.timeline.bind("<ButtonPress-1>", self.on_press)
        self.timeline.bind("<ButtonRelease-1>", self.on_release)
        self.timeline.bind("<B1-Motion>", self.on_drag)
        self.timeline.bind("<Motion>", self.on_hover)
        self.timeline.bind("<MouseWheel>", self.scroll_timeline)
        self.timeline.bind("<Control-MouseWheel>", self.on_zoom_wheel)
        self.timeline.bind("<Configure>", lambda e: self.draw_timeline())
        # D17/AC-UI-5: the transition legend is widget text (the only AT channel in tkinter)
        self.legend = tk.Label(self.root, text=TRANSITION_LEGEND, anchor="w", justify="left",
                               wraplength=TIMELINE_WIDTH)
        self.legend.pack(side="top", fill="x", padx=6)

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
        resize = ttk.Frame(card)
        resize.pack(side="right", padx=4)
        # Tab order is authored explicitly (D5/D18): widgets are created in the order they
        # receive Tab: Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après,
        # then the action bar.
        keep = ttk.Button(buttons, text=KEEP, command=lambda i=index: self.keep(i))
        keep.pack(side="left", padx=2)
        exclude = ttk.Button(buttons, text=EXCLUDE, command=lambda i=index: self.exclude(i))
        exclude.pack(side="left", padx=2)
        replace = ttk.Button(buttons, text="Remplacer", command=lambda i=index: self.replace(i))
        replace.pack(side="left", padx=2)
        play = ttk.Button(buttons,
                          text=PLAY if self.play_available else PLAYER_UNAVAILABLE,
                          command=lambda i=index: self.watch(i))
        if not self.play_available or self.shots[index] is None:
            play.state(["disabled"])  # an empty (resumed excluded) slot has nothing to play
        play.pack(side="left", padx=2)
        minus = ttk.Button(resize, text="−", width=3, command=lambda i=index: self.shrink(i))
        minus.pack(side="left")
        ToolTip(minus, f"Réduire de {RESIZE_STEP_LABEL}")
        duration = ttk.Label(resize, width=10, anchor="center")
        duration.pack(side="left", padx=2)
        plus = ttk.Button(resize, text="+", width=3, command=lambda i=index: self.lengthen(i))
        plus.pack(side="left")
        ToolTip(plus, f"Allonger de {RESIZE_STEP_LABEL}")
        # D18: the Avant/Après direction selector sits right after « + » (9 tab stops per card)
        before = ttk.Button(resize, text=BEFORE,
                            command=lambda i=index: self.set_direction(i, DIRECTION_BEFORE))
        before.pack(side="left", padx=2)
        ToolTip(before, f"Allonger avant le début de l'extrait ({RESIZE_STEP_LABEL})")
        after = ttk.Button(resize, text=AFTER,
                           command=lambda i=index: self.set_direction(i, DIRECTION_AFTER))
        after.pack(side="left", padx=2)
        ToolTip(after, f"Allonger après la fin de l'extrait ({RESIZE_STEP_LABEL})")
        left = ttk.Button(resize, text=SLIDE_LEFT, width=3,
                          command=lambda i=index: self.slide(i, -RESIZE_STEP))
        left.pack(side="left", padx=(8, 0))
        ToolTip(left, f"Début et fin {RESIZE_STEP_LABEL} plus tôt dans la vidéo")
        right = ttk.Button(resize, text=SLIDE_RIGHT, width=3,
                           command=lambda i=index: self.slide(i, RESIZE_STEP))
        right.pack(side="left")
        ToolTip(right, f"Début et fin {RESIZE_STEP_LABEL} plus tard dans la vidéo")
        self.tab_order.extend([keep, exclude, replace, play, minus, duration, plus,
                               before, after, left, right])
        return {"frame": card, "thumbnail": thumbnail, "info": info, "status": status,
                "play": play, "keep": keep, "exclude": exclude, "replace": replace,
                "minus": minus, "duration": duration, "plus": plus,
                "before": before, "after": after, "left": left, "right": right}

    def build_actions(self):
        bar = ttk.Frame(self.root, padding=6)
        bar.pack(side="bottom", fill="x")
        self.regenerate_button = ttk.Button(bar, text=REGENERATE_ALL, command=self.regenerate_all)
        self.regenerate_button.pack(side="left")
        extra = [ttk.Button(bar, text=CLOSE_GAPS, command=self.close_gaps),
                 ttk.Button(bar, text=ZOOM_OUT, command=lambda: self.set_zoom(self.zoom / ZOOM_STEP)),
                 ttk.Button(bar, text=ZOOM_IN, command=lambda: self.set_zoom(self.zoom * ZOOM_STEP))]
        if self.add_music_available:
            extra.append(ttk.Button(bar, text=ADD_MUSIC, command=self.ask_music))
        for button in extra:
            button.pack(side="left", padx=4)
        if self.shot_length is not None:
            ttk.Label(bar, text=SHOT_LENGTH).pack(side="left", padx=(12, 2))
            self.length_var = tk.StringVar(value=f"{self.shot_length:.1f}")
            self.length_box = ttk.Spinbox(bar, from_=SHOT_LENGTH_MIN, to=SHOT_LENGTH_MAX,
                                          increment=0.5, width=6, textvariable=self.length_var)
            self.length_box.pack(side="left")
            self.length_box.bind("<Return>", lambda _event: self.ask_shot_length())
            apply_button = ttk.Button(bar, text=SHOT_LENGTH_APPLY, command=self.ask_shot_length)
            apply_button.pack(side="left", padx=4)
            extra += [self.length_box, apply_button]
        # F9/AC-UI-8: the fill state is announced by this widget's text, on its own
        # full-width line above the bar so that a long message wraps instead of being cut
        self.fill_status = ttk.Label(self.root, anchor="w", justify="left",
                                     wraplength=STATUS_MIN_WRAP)
        self.fill_status.pack(side="bottom", fill="x", padx=6)
        self.root.bind("<Configure>", self.on_window_resize)
        # MD-25: « À propos » is appended after « Annuler » (rightmost of the bar)
        self.about_button = ttk.Button(bar, text=ABOUT, command=self.about)
        self.about_button.pack(side="right")
        cancel = ttk.Button(bar, text="Annuler", command=self.cancel)
        cancel.pack(side="right", padx=4)
        self.confirm_button = ttk.Button(bar, text="Confirmer", command=self.ask_confirm)
        self.confirm_button.pack(side="right")
        self.summary = ttk.Label(bar)
        self.summary.pack(side="right", padx=12)
        self.tab_order.extend([self.regenerate_button, *extra, self.confirm_button, cancel,
                               self.about_button])

    def on_window_resize(self, event):
        """Keeps the status line wrapped inside the window (never narrower than STATUS_MIN_WRAP)."""
        wraplength = max(STATUS_MIN_WRAP, event.width - STATUS_MARGIN)
        self.fill_status.configure(wraplength=wraplength)

    # ---- thumbnails (never blocking the UI thread) ---------------------
    def load_thumbnails(self, indexes):
        """Submits the frame extractions, then polls them with root.after (no blocking .result())."""
        self.generation += 1
        generation = self.generation
        for index in indexes:
            if self.shots[index] is None:  # empty slot: no source frame to extract
                continue
            video, start = self.shots[index]
            path = os.path.join(self.thumb_dir, f"shot_{index:04d}_{generation}.png")
            self.pending_thumbnails[index] = (path, self.pool.submit(
                extract_thumbnail, self.ffmpeg, self.catalog[video]["path"], start, path))
        if self.pending_thumbnails:
            root_after = self.root.after
            root_after(THUMBNAIL_POLL_MS, lambda: self.poll_thumbnails(generation))

    def poll_thumbnails(self, generation):
        for index in list(self.pending_thumbnails):
            path, job = self.pending_thumbnails[index]
            if not job.done():
                continue
            del self.pending_thumbnails[index]
            image = self.read_image(path) if job.result() else None
            if generation == self.generation:  # stale-generation guard: ignore redrawn cards
                self.images[index] = image
                self.show_thumbnail(index)
        if self.pending_thumbnails:
            self.root.after(THUMBNAIL_POLL_MS, lambda: self.poll_thumbnails(generation))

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

    # ---- playback -----------------------------------------------------
    def toggle_play(self, index):
        """« Lire »/« Arrêter » on one card; only one playback at a time."""
        if self.playing == index:
            self.stop_playback()
            return
        self.stop_playback()
        handle = self.start_playback(index)
        if handle is None:
            return
        self.players[index] = handle
        self.playing = index
        self.refresh_play_buttons()

    def start_playback(self, index):
        """Plays [start, start+current duration] of the shot; returns a Popen handle or None."""
        if self.shots[index] is None:  # empty slot: nothing to play
            return None
        video, start = self.shots[index]
        source = self.catalog[video]["path"]
        duration = self.durations[index]
        if self.ffplay is not None:
            return subprocess.Popen(
                playback_command(self.ffplay, source, start, duration),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # fallback: cut the excerpt to a temp mp4 in the preview temp dir, OS opener
        excerpt = os.path.join(self.thumb_dir, f"excerpt_{index:04d}_{self.generation}.mp4")
        if not write_excerpt(self.ffmpeg, source, start, duration, excerpt):
            return None
        return open_with_system(excerpt)

    def stop_playback(self):
        """Terminates every registered player and resets the play state."""
        for handle in self.players.values():
            terminate_process(handle)
        self.players.clear()
        if self.playing is not None:
            self.playing = None
            self.refresh_play_buttons()

    def poll_playback(self):
        """Detects the natural end of the excerpt: the label goes back to « Lire »."""
        if self.playing is not None and self.playing in self.players:
            if self.players[self.playing].poll() is not None:
                del self.players[self.playing]
                self.playing = None
                self.refresh_play_buttons()
        self._playback_after = self.root.after(PLAYBACK_POLL_MS, self.poll_playback)

    def refresh_play_buttons(self):
        for index, card in enumerate(self.cards):
            card["play"].configure(text=STOP if index == self.playing else PLAY)
            if self.shots[index] is None:
                card["play"].state(["disabled"])
            elif self.play_available:
                card["play"].state(["!disabled"])

    # ---- display ------------------------------------------------------
    def refresh_card(self, index):
        card = self.cards[index]
        if self.shots[index] is None:  # resumed excluded slot: no source video
            card["info"].configure(text=(
                f"Plan {index + 1} — aucun rush\n"
                f"Position {format_time(self.cuts[index])}  Durée {self.durations[index]:.1f} s"))
        else:
            video, start = self.shots[index]
            end = start + self.durations[index]
            card["info"].configure(text=(
                f"Plan {index + 1} — {os.path.basename(self.catalog[video]['path'])}\n"
                f"Entrée {format_time(start)}  Sortie {format_time(end)}\n"
                f"Position {format_time(self.cuts[index])}  Durée {self.durations[index]:.1f} s"))
        card["status"].configure(text=KEPT if self.kept[index] else EXCLUDED)
        # D16 (MD-12): the active button carries the text marker, plus the status
        # word above — no state is ever conveyed by color alone (WCAG 1.4.1).
        card["keep"].configure(text=KEEP_ACTIVE if self.kept[index] else KEEP)
        card["exclude"].configure(text=EXCLUDE_ACTIVE if not self.kept[index] else EXCLUDE)
        self.update_resize_controls(index)
        self.update_direction_controls(index)

    def update_direction_controls(self, index):
        """D18/F10: the Avant/Après selector carries the active direction as a text
        marker (✓, never color alone) and is disabled on an excluded shot — the
        « (exclu) » marker on the duration label conveys that state by text too."""
        card = self.cards[index]
        is_before = self.directions[index] == DIRECTION_BEFORE
        card["before"].configure(text=BEFORE_ACTIVE if is_before else BEFORE)
        card["after"].configure(text=AFTER_ACTIVE if not is_before else AFTER)
        for button in (card["before"], card["after"]):
            button.state(["disabled"] if not self.kept[index] else ["!disabled"])

    def update_resize_controls(self, index):
        """Refreshes the « − / durée / + » controls: disabled at the bounds or when excluded.

        A disabled control still conveys its state by text, not by color alone
        (spec F2): the duration label carries the (min)/(max)/(exclu) marker.
        """
        card = self.cards[index]
        duration = self.durations[index]
        at_min = duration <= MIN_DURATION + 1e-9
        at_max = duration >= self.max_duration(index) - 1e-9
        for button, blocked in ((card["minus"], at_min), (card["plus"], at_max)):
            button.state(["disabled"] if not self.kept[index] or blocked else ["!disabled"])
        start = self.shots[index][1] if self.shots[index] is not None else 0.0
        movable = self.kept[index] and self.shots[index] is not None
        can_left = movable and start > 1e-9
        can_right = movable and start < self.latest_start(index) - 1e-9
        card["left"].state(["!disabled"] if can_left else ["disabled"])
        card["right"].state(["!disabled"] if can_right else ["disabled"])
        markers = []
        if not self.kept[index]:
            markers.append("(exclu)")
        elif at_max:
            markers.append("(max)")
        elif at_min:
            markers.append("(min)")
        if self.shots[index] is not None and self.shots[index][1] <= 1e-9:
            markers.append(START_MARKER)  # D18/D19: the start reached 0 s
        card["duration"].configure(
            text=(f"{duration:.1f} s" + (f" {' '.join(markers)}" if markers else "")))

    def limit_durations(self):
        """No overlap: a kept shot stops at the next kept one, and an empty
        slot shows its own length."""
        for index in range(len(self.shots)):
            limit = self.slot_max(index) if self.kept[index] else self.cut_duration(index)
            self.durations[index] = (min(self.durations[index], limit)
                                     if self.kept[index] else limit)

    def refresh_all(self):
        self.limit_durations()
        for index in range(len(self.shots)):
            self.refresh_card(index)
        self.draw_timeline()
        self.refresh_play_buttons()
        count = sum(self.kept)
        total = sum(d for d, kept in zip(self.durations, self.kept) if kept)
        self.summary.configure(text=f"{count} plan(s) gardé(s) sur {len(self.shots)} — {total:.1f} s")
        self.confirm_button.state(["!disabled"] if count else ["disabled"])
        hole = self.cuts[-1] - self.cuts[0] - total
        if hole > HOLE_TOLERANCE:
            self.fill_status.configure(text=FILL_HOLE.format(hole=hole))
        elif str(self.fill_status.cget("text")).startswith(STATUS_PREFIXES):
            self.fill_status.configure(text="")

    def draw_timeline(self):
        canvas, end = self.timeline, self.cuts[-1]
        canvas.delete("all")
        scale = self.timeline_scale()
        canvas.configure(scrollregion=(0, 0, end * scale + 2, TIMELINE_HEIGHT))
        for beat in self.beat_times:
            x = beat * scale
            canvas.create_line(x, 0, x, 12, fill="#bbbbbb")
        for index, duration in enumerate(self.durations):
            a = self.cuts[index]
            b = a + duration
            kept = self.kept[index]
            if not kept and self.covered(index):
                continue  # the previous shot is drawn over this slot
            canvas.create_rectangle(a * scale, 20, b * scale, 60,
                                    fill="#9ecbff" if kept else "white",
                                    stipple="" if kept else "gray50", outline="black")
            if duration * scale >= 14:
                # D16 (MD-12): {n}✓ on kept rectangles, {n}✗ on excluded ones
                canvas.create_text((a + b) / 2 * scale, 40, text=f"{index + 1}{'✓' if kept else '✗'}")
        for index in range(len(self.shots)):
            if not self.kept[index] and not self.covered(index):
                middle = (self.cuts[index] + self.cuts[index + 1]) / 2 * scale
                canvas.create_text(middle, 56, text="+", fill="#006400",
                                   font=("TkDefaultFont", 14, "bold"))
        for index in range(len(self.shots)):
            gap = self.cut_duration(index) - self.durations[index]
            if self.kept[index] and gap > HOLE_TOLERANCE:
                middle = (self.cuts[index + 1] - gap / 2) * scale
                canvas.create_text(middle, 40, text="+", fill="#006400",
                                   font=("TkDefaultFont", 14, "bold"))
        for cut in self.cuts:
            canvas.create_line(cut * scale, 14, cut * scale, 64, fill="red")
        self.draw_transition_markers(scale)

    def draw_transition_markers(self, scale):
        """D17 (MD-14)/AC-UI-5: one C/F/B marker per transition, drawn in a labeled
        slack band (± half the transition duration, clamped to the adjacent shots)
        around its cut line. The shot positions themselves stay on the beat grid."""
        canvas = self.timeline
        for i, (duration, pattern) in enumerate(self.transitions[:max(0, len(self.shots) - 1)]):
            cut = self.cuts[i + 1]  # transition i straddles the cut between shot i and i+1
            slack = max(0.0, min(duration / 2.0, cut - self.cuts[i], self.durations[i + 1]))
            canvas.create_rectangle((cut - slack) * scale, 14, (cut + slack) * scale, 64,
                                    outline=SLACK_COLOR)
            canvas.create_text(cut * scale, 8, text=transition_marker(duration, pattern),
                               fill=SLACK_COLOR)

    # ---- per-shot duration (D2: cuts stay on the beat grid, the duration is overridden)
    def cut_duration(self, index):
        """Duration of the slot on the beat grid: the default before any override."""
        return self.cuts[index + 1] - self.cuts[index]

    def slot_max(self, index):
        """A lengthened shot may fill the following excluded slots, never a kept one (D2)."""
        allowed = self.cut_duration(index)
        following = index + 1
        while following < len(self.shots) and not self.kept[following]:
            allowed += self.cut_duration(following)
            following += 1
        return allowed

    def source_max(self, index):
        """Longest excerpt the source video can still provide (0.5 s margin)."""
        if self.shots[index] is None:  # empty slot: no source video
            return MIN_DURATION
        video, start = self.shots[index]
        return max(MIN_DURATION, self.catalog[video]["duration"] - start - 0.5)

    def max_duration(self, index):
        """Direction-aware cap (F6 amendé): Après is capped by the slot and the source;
        Avant is additionally capped by the headroom `durée + début` (fin fixe, D19)."""
        cap = min(self.slot_max(index), self.source_max(index))
        if self.directions[index] == DIRECTION_BEFORE and self.shots[index] is not None:
            cap = min(cap, self.durations[index] + self.shots[index][1])
        return cap

    def clamp_duration(self, index, value):
        return max(MIN_DURATION, min(value, self.max_duration(index)))

    def shrink(self, index):
        # D19: « − » always trims the end, whatever the chosen direction
        self.resize(index, -RESIZE_STEP)

    def lengthen(self, index):
        """« + » extends in the card's chosen direction (D19/F6 amendé)."""
        if self.directions[index] == DIRECTION_BEFORE:
            self.lengthen_before(index)
        else:
            self.resize(index, RESIZE_STEP)

    def lengthen_before(self, index):
        """« + Avant »: the end stays fixed, the start moves back (D19). The clamp at
        start == 0 absorbs the remaining partial step into the duration, so no
        click is ever ignored; the (début) marker then shows on the card."""
        if not self.kept[index]:  # excluded shots are not resizable
            return
        if index == self.playing:  # any state change on the playing card stops playback
            self.stop_playback()
        video, start = self.shots[index]
        # the end stays fixed: the step is bounded by the slot room and the headroom
        # start ≥ 0; at start == 0 the remaining partial step is absorbed into the duration
        room = min(self.slot_max(index) - self.durations[index], start)
        step = min(RESIZE_STEP, max(0.0, room))
        new_start = start - step
        self.shots[index] = (video, new_start)
        self.durations[index] += step
        if new_start < start:  # AC-UI-13: the thumbnail -ss follows the new start
            self.load_thumbnails([index])
        self.refresh_all()

    def set_direction(self, index, direction):
        """F10: chooses the extension direction of one card (kept shots only, D18)."""
        if not self.kept[index]:
            return
        self.directions[index] = direction
        self.refresh_all()

    def resize(self, index, delta):
        """Allonger/réduire one shot by delta seconds, clamped to [0.5 s, max] (D2)."""
        if not self.kept[index]:  # excluded shots are not resizable
            return
        if index == self.playing:  # any state change on the playing card stops playback
            self.stop_playback()
        self.durations[index] = self.clamp_duration(index, self.durations[index] + delta)
        self.refresh_all()

    # ---- move, align, add music ----------------------------------------
    def latest_start(self, index):
        """Last start that still leaves the current duration in the source (0.5 s margin)."""
        video = self.shots[index][0]
        return max(0.0, self.catalog[video]["duration"] - 0.5 - self.durations[index])

    def slide(self, index, delta):
        """Moves both ends of the excerpt: same duration, same place on the beat."""
        if not self.kept[index] or self.shots[index] is None:
            return
        if index == self.playing:
            self.stop_playback()
        video, start = self.shots[index]
        moved = max(0.0, min(start + delta, self.latest_start(index)))
        if moved != start:
            self.shots[index] = (video, moved)
            self.load_thumbnails([index])
        self.refresh_all()

    def close_gaps(self):
        """Every slot gets a shot exactly as long as the slot: excluded or empty
        slots are redrawn, shortened shots get their full length back, and the
        start moves earlier when the source video ends too soon."""
        self.stop_playback()
        changed = []
        for index in range(len(self.shots)):
            slot = self.cut_duration(index)
            if not self.kept[index] and self.covered(index):
                continue
            if self.kept[index] and self.covered_slots(index) > 0:
                continue  # an extended shot keeps its length
            if not self.kept[index] and slot < SHORT_SLOT and self.absorb(index):
                continue
            if not self.kept[index] or self.shots[index] is None:
                self.shots[index] = self.draw_between(index)
                self.drawn[index] = self.shots[index][1]
                self.directions[index] = DIRECTION_AFTER
                self.kept[index] = True
                changed.append(index)
            video, start = self.shots[index]
            source = self.catalog[video]["duration"] - 0.5
            self.durations[index] = max(MIN_DURATION, min(slot, source))
            aligned = max(0.0, min(start, source - self.durations[index]))
            if aligned != start:
                self.shots[index] = (video, aligned)
                self.drawn[index] = aligned
                changed.append(index)
        if changed:
            self.load_thumbnails(sorted(set(changed)))
        self.refresh_all()

    def ask_music(self):
        """Closes the window asking for one more song: the result is its path."""
        if not messagebox.askokcancel(ADD_MUSIC, ADD_MUSIC_WARNING, parent=self.root):
            return
        path = filedialog.askopenfilename(
            parent=self.root, title=ADD_MUSIC,
            filetypes=[("Audio", "*.mp3 *.wav *.flac *.m4a *.ogg"), ("Tous", "*.*")])
        if path:
            self.result = path
            self.close()

    def ask_shot_length(self):
        """Closes the window asking for another cut of the song."""
        try:
            length = float(self.length_var.get().replace(",", "."))
        except ValueError:
            length = 0.0
        if not SHOT_LENGTH_MIN <= length <= SHOT_LENGTH_MAX:
            self.fill_status.configure(text=SHOT_LENGTH_INVALID)
            return
        count = max(1, round(self.cuts[-1] / length))
        if messagebox.askokcancel(SHOT_LENGTH_APPLY,
                                  SHOT_LENGTH_WARNING.format(length=length, count=count),
                                  parent=self.root):
            self.result = ShotLength(length)
            self.close()

    # ---- in-app player ---------------------------------------------------
    def watch(self, index):
        """« Lire »: the in-app player on the original rush, else external playback."""
        if self.player is None or self.shots[index] is None:
            self.toggle_play(index)
            return
        self.stop_playback()
        video, start = self.shots[index]
        item = self.catalog[video]
        others = [(f"P{i + 1}", shot[1], shot[1] + self.durations[i])
                  for i, shot in enumerate(self.shots)
                  if i != index and self.kept[i] and shot[0] == video]
        self.player_window = self.player(
            self.root,
            title=f"Plan {index + 1} — {os.path.basename(item['path'])}",
            path=item["path"], source=item["duration"], start=start,
            duration=self.durations[index], limit=self.slot_max(index),
            position=self.cuts[index], slot=self.cut_duration(index),
            music_path=self.music_path, ffmpeg=self.ffmpeg, ffplay=self.ffplay,
            others=others, refused=[t for v, t in self.rejected[index] if v == video],
            excluded=not self.kept[index],
            on_validate=lambda s, d, i=index: self.apply_selection(i, s, d))

    def apply_selection(self, index, start, duration):
        """The part chosen in the player becomes the shot (and brings it back if excluded)."""
        self.release(index)
        video = self.shots[index][0]
        self.shots[index], self.drawn[index] = (video, start), start
        self.kept[index] = True
        self.directions[index] = DIRECTION_AFTER
        self.durations[index] = duration
        self.load_thumbnails([index])
        self.refresh_all()

    def state(self):
        return (list(self.shots), list(self.durations), list(self.kept), list(self.cuts))

    # ---- holes, neighbours and block moves --------------------------------
    def previous_kept(self, index):
        return next((j for j in range(index - 1, -1, -1) if self.kept[j]), None)

    def span(self, first, last):
        """Duration of the slots first..last on the beat grid."""
        return sum(self.cut_duration(i) for i in range(first, last + 1))

    def covered(self, index):
        """True when an excluded slot is fully covered by the previous kept shot."""
        j = self.previous_kept(index)
        return j is not None and self.durations[j] >= self.span(j, index) - 1e-6

    def covered_slots(self, index):
        """Number of following excluded slots covered by this shot."""
        count, following = 0, index + 1
        while (following < len(self.shots) and not self.kept[following]
               and self.durations[index] >= self.span(index, following) - 1e-6):
            count, following = count + 1, following + 1
        return count

    def absorb(self, index):
        """Drops a slot: the previous kept shot is lengthened over it. Returns
        False when there is no previous shot or its video is too short."""
        j = self.previous_kept(index)
        if j is None or self.shots[j] is None:
            return False
        video, start = self.shots[j]
        needed = max(self.durations[j], self.span(j, index))
        source = self.catalog[video]["duration"] - 0.5
        if needed > source:
            return False
        self.kept[index] = False
        self.durations[j] = needed
        aligned = max(0.0, min(start, source - needed))
        if aligned != start:
            self.shots[j] = (video, aligned)
            self.drawn[j] = aligned
            self.load_thumbnails([j])
        return True

    def release(self, index):
        """Gives a slot back: shortens the previous shot that covered it."""
        j = self.previous_kept(index)
        if j is not None and not self.kept[index] and self.durations[j] > self.span(j, index - 1):
            self.durations[j] = self.span(j, index - 1)

    def between(self, index):
        """An excerpt for this slot, filmed between the neighbouring kept shots so
        that the chronology holds, and showing nothing the user refused for it.
        None when there is no such excerpt."""
        need = self.cut_duration(index)
        starts, total = [], 0.0
        for item in self.catalog:
            starts.append(total)
            total += item["duration"]
        low, high = 0.0, total
        j = self.previous_kept(index)
        if j is not None and self.shots[j] is not None:
            low = starts[self.shots[j][0]] + self.shots[j][1] + self.durations[j]
        k = next((k for k in range(index + 1, len(self.shots)) if self.kept[k]), None)
        if k is not None and self.shots[k] is not None:
            high = starts[self.shots[k][0]] + self.shots[k][1]

        found = [(v, t) for v, item in enumerate(self.catalog) for t in item["action"]
                 if low <= starts[v] + t and starts[v] + t + need <= high
                 and t + need < item["duration"] - 0.5 and not self.refused(index, (v, t))]
        if found:
            return random.choice(found)
        # no action moment there: any start of the same interval, minus the refused ones
        windows = []
        for v, item in enumerate(self.catalog):
            free = [(max(0.0, low - starts[v]),
                     min(item["duration"] - 0.5 - need, high - starts[v] - need) - 0.001)]
            for video, t in self.rejected[index]:
                if video == v:
                    free = [part for a, b in free
                            for part in ((a, min(b, t - need)), (max(a, t + need), b))]
            windows.extend((v, a, b) for a, b in free if b > a)
        if not windows:
            return None
        v, a, b = random.choices(windows, weights=[b - a for _, a, b in windows])[0]
        return v, random.uniform(a, b)

    def alternative(self, index):
        """The replacement of an excluded shot when the fill mode has none."""
        return self.between(index)

    def refused(self, index, shot):
        """True when the excerpt shows images of one the user excluded from this slot."""
        need = self.cut_duration(index)
        return any(shot[0] == video and abs(shot[1] - t) < need for video, t in self.rejected[index])

    def draw_between(self, index):
        """Like between(), but always returns a shot: the « + » must fill the hole."""
        return self.between(index) or self._slot_shot(self.reroll(self.shots, index))

    def fill_hole(self, index):
        """The « + » of the timeline: puts an excerpt in this hole."""
        self.stop_playback()
        if self.cut_duration(index) < SHORT_SLOT and self.absorb(index):
            self.refresh_all()
            return
        self.release(index)
        self.shots[index] = self.draw_between(index)
        self.drawn[index] = self.shots[index][1]
        self.directions[index] = DIRECTION_AFTER
        self.kept[index] = True
        self.durations[index] = self.cut_duration(index)
        self.load_thumbnails([index])
        self.refresh_all()

    def move_block(self, source, target):
        """Swaps two blocks (a block dropped on a hole moves there). The cuts
        stay on the beat: each excerpt takes the length of its new slot."""
        self.stop_playback()
        for index in (source, target):
            self.release(index)
        for values in (self.shots, self.drawn, self.kept):
            values[source], values[target] = values[target], values[source]
        changed = []
        for index in (source, target):
            self.durations[index] = self.cut_duration(index)
            self.directions[index] = DIRECTION_AFTER
            if self.shots[index] is not None:
                video, start = self.shots[index]
                limit = self.catalog[video]["duration"] - 0.5
                self.durations[index] = max(MIN_DURATION, min(self.durations[index], limit))
                start = max(0.0, min(start, limit - self.durations[index]))
                self.shots[index], self.drawn[index] = (video, start), start
                changed.append(index)
        self.load_thumbnails(changed)
        self.refresh_all()

    # ---- timeline mouse and zoom ------------------------------------------
    def timeline_scale(self):
        """Pixels per second: the whole song fills the window at zoom 1."""
        width = self.timeline.winfo_width()
        if not isinstance(width, int) or width <= 1:
            width = TIMELINE_WIDTH  # not displayed yet
        return (width - 2) / self.cuts[-1] * self.zoom

    def seconds_at(self, x):
        return self.timeline.canvasx(x) / self.timeline_scale()

    def slot_at(self, x):
        seconds = self.seconds_at(x)
        return next((i for i in range(len(self.shots))
                     if self.cuts[i] <= seconds < self.cuts[i + 1]), None)

    def block_at(self, x):
        """The slot whose drawn block is under the pointer (None in a gap)."""
        index = self.slot_at(x)
        if (index is None or not self.kept[index]
                or self.seconds_at(x) >= self.cuts[index] + self.durations[index]):
            return None
        return index

    def bar_at(self, x):
        """The red bar between two shots under the pointer, or None."""
        position, scale = self.timeline.canvasx(x), self.timeline_scale()
        near = [(abs(self.cuts[i] * scale - position), i) for i in range(1, len(self.shots))]
        distance, index = min(near, default=(None, None))
        return index if index is not None and distance <= GRAB_PIXELS else None

    def fit(self, index):
        """Gives a kept shot the length of its slot, moving its start earlier
        when the video ends too soon."""
        if not self.kept[index] or self.shots[index] is None:
            return
        video, start = self.shots[index]
        source = self.catalog[video]["duration"] - 0.5
        self.durations[index] = max(MIN_DURATION, min(self.cut_duration(index), source))
        start = max(0.0, min(start, source - self.durations[index]))
        self.shots[index], self.drawn[index] = (video, start), start

    def snapshot(self, bar):
        """State of the two shots around a bar, to replay a drag from its origin."""
        return (self.cuts[bar], [(i, self.shots[i], self.drawn[i], self.durations[i])
                                 for i in (bar - 1, bar)])

    def move_bar(self, bar, seconds, origin):
        """Moves the cut between two shots: one gets longer, the other shorter.
        The right shot keeps showing the same images at the same time."""
        cut, slots = origin
        for i, shot, drawn, duration in slots:
            self.shots[i], self.drawn[i], self.durations[i] = shot, drawn, duration
        self.cuts[bar] = cut
        covers = {i: self.covered_slots(i) for i in range(len(self.shots)) if self.kept[i]}
        moved = max(self.cuts[bar - 1] + MIN_DURATION,
                    min(seconds, self.cuts[bar + 1] - MIN_DURATION))
        self.cuts[bar] = moved
        if covers.get(bar - 1) == 0:
            self.fit(bar - 1)
        if self.shots[bar] is not None:
            video, start = self.shots[bar]
            self.shots[bar] = (video, max(0.0, start + moved - cut))
            if covers.get(bar, 0) == 0:
                self.fit(bar)
        for index, count in covers.items():
            if count:  # still covers the same empty slots, at their new length
                self.durations[index] = self.span(index, index + count)
        self.limit_durations()

    def on_hover(self, event):
        self.timeline.configure(
            cursor="sb_h_double_arrow" if self.bar_at(event.x) is not None else "")

    def on_press(self, event):
        bar = self.bar_at(event.x)
        if bar is not None:
            self.stop_playback()
            self.drag = ("bar", bar, self.snapshot(bar))
        else:
            self.drag = ("block", self.slot_at(event.x), self.block_at(event.x))

    def on_drag(self, event):
        if self.drag is None:
            return
        if self.drag[0] == "bar":
            self.move_bar(self.drag[1], self.seconds_at(event.x), self.drag[2])
            self.draw_timeline()
        elif self.drag[2] is not None:
            self.timeline.configure(cursor="fleur")  # a block is being carried

    def on_release(self, event):
        drag, self.drag = self.drag, None
        if drag is None:
            return
        self.timeline.configure(cursor="")
        if drag[0] == "bar":
            bar = drag[1]
            self.move_bar(bar, self.seconds_at(event.x), drag[2])
            self.load_thumbnails([i for i in (bar - 1, bar) if self.shots[i] is not None])
            self.refresh_all()
            return
        _, pressed, block = drag
        slot, target = self.slot_at(event.x), self.block_at(event.x)
        if block is None:  # pressed on a gap: a click on its « + » fills it
            if slot is not None and slot == pressed:
                if not self.kept[slot]:
                    if not self.covered(slot):
                        self.fill_hole(slot)
                else:
                    self.fit(slot)
                    self.load_thumbnails([slot])
                    self.refresh_all()
        elif target == block:  # a click on a block shows its card in the list
            self.scroll_canvas.yview_moveto(
                self.cards[block]["frame"].winfo_y() / max(1, self.list_frame.winfo_height()))
        elif target is not None:
            self.move_block(block, target)
        elif slot == block - 1 and self.kept[slot]:
            # Dragged into the gap before it: the block sticks to the previous one
            origin = self.snapshot(block)
            self.stop_playback()
            self.move_bar(block, self.cuts[slot] + self.durations[slot], origin)
            self.load_thumbnails([block])
            self.refresh_all()
        elif slot is not None and not self.kept[slot]:
            self.move_block(block, slot)

    def set_zoom(self, zoom):
        left = self.timeline.xview()[0]
        self.zoom = max(1.0, min(ZOOM_MAX, zoom))
        self.draw_timeline()
        self.timeline.xview_moveto(left)

    def on_zoom_wheel(self, event):
        self.set_zoom(self.zoom * ZOOM_STEP if event.delta > 0 else self.zoom / ZOOM_STEP)
        return "break"  # the list must not scroll as well

    def scroll_timeline(self, event):
        self.timeline.xview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    # ---- actions ------------------------------------------------------
    def keep(self, index):
        if index == self.playing:  # any state change on the playing card stops playback
            self.stop_playback()
        if self.kept[index] and self.shots[index] is not None:
            return  # already kept: its adjustments are not thrown away
        if self.shots[index] is None:  # resumed empty slot: pick a shot for it first
            self.shots[index] = self._slot_shot(self.reroll(self.shots, index))
            self.drawn[index] = self.shots[index][1]
            self.load_thumbnails([index])
        else:
            # D19: « Garder » après « Exclure » restores the drawn start and the Après direction
            video, _ = self.shots[index]
            self.shots[index] = (video, self.drawn[index])
        self.release(index)
        self.kept[index] = True
        self.durations[index] = self.cut_duration(index)  # Garder resets the override (D2)
        self.directions[index] = DIRECTION_AFTER
        self.refresh_all()

    def exclude(self, index):
        if index == self.playing:
            self.stop_playback()
        if self.shots[index] is not None:
            video = self.shots[index][0]
            # both the shot and its drawn start: a moved shot must not come back at either
            self.rejected[index].update({(video, self.shots[index][1]), (video, self.drawn[index])})
        self.kept[index] = False
        message = self.fill_excluded(index)  # F9: an explicit in-session Exclure triggers the auto-fill
        self.refresh_all()
        self.fill_status.configure(text=message)  # after refresh_all, which would overwrite it

    def kept_coverage(self):
        """Total duration of the kept shots (duration overrides included)."""
        return sum(d for d, kept in zip(self.durations, self.kept) if kept)

    def fill_excluded(self, index):
        """F9/D15 auto-fill after the exclusion of slot `index`: replaces that slot
        only, so the slots excluded before stay excluded. Kept shots and duration
        overrides stay untouched.

        The shot proposed by the fill mode of the regenerate callback is used when
        it is new to this slot; otherwise an excerpt filmed between the neighbouring
        shots is drawn (D41). Never fires when the song is already covered.

        Args:
            index: the slot just excluded, named in the returned message.

        Returns:
            The French status text: replaced, no other plan available, or already covered.
        """
        song = self.cuts[-1]
        if self.kept_coverage() >= song - 1e-9 or self.covered(index):
            return EXCLUDED_ALREADY_COVERED.format(n=index + 1, song=song)
        current = [slot if kept else None for slot, kept in zip(self.shots, self.kept)]
        filled = self.regenerate(current, mode="fill", rejected=self.rejected)
        shot = self._slot_shot(filled[index])
        if shot is None or shot in self.rejected[index]:
            shot = self.alternative(index)
        if shot is None:
            return EXCLUDED_NO_ALTERNATIVE.format(n=index + 1, hole=song - self.kept_coverage())
        self.shots[index] = shot
        self.drawn[index] = shot[1]
        self.directions[index] = DIRECTION_AFTER  # D19: a fresh draw opens Après
        self.kept[index] = True
        self.durations[index] = self.cut_duration(index)  # fresh draw: default duration
        self.load_thumbnails([index])
        return EXCLUDED_REPLACED.format(n=index + 1, fichier=os.path.basename(self.catalog[shot[0]]["path"]),
                                        t=format_time(shot[1]))

    def replace(self, index):
        self.stop_playback()
        self.shots[index] = self._slot_shot(self.reroll(self.shots, index))
        self.drawn[index] = self.shots[index][1]
        self.directions[index] = DIRECTION_AFTER  # D19: Remplacer resets the direction
        # the current duration is kept, re-clamped against the new source (D2)
        self.durations[index] = self.clamp_duration(index, self.durations[index])
        self.load_thumbnails([index])
        self.refresh_all()

    def regenerate_all(self):
        """« Tout régénérer » enters confirm mode (D15/AC-UI-6): the first click swaps
        the label to « Confirmer la régénération ? »; a second click within 5 s executes
        the regeneration, and a root.after callback reverts the label at the timeout —
        no wipe happens on a single click."""
        if self._confirming:
            self._leave_confirm_mode()
            self._regenerate_all_now()
        else:
            self._confirming = True
            self.regenerate_button.configure(text=CONFIRM_REGENERATE)
            self._confirm_after = self.root.after(CONFIRM_TIMEOUT_MS, self._leave_confirm_mode)

    def _leave_confirm_mode(self):
        if self._confirm_after is not None:
            try:
                self.root.after_cancel(self._confirm_after)
            except tk.TclError:
                pass  # the window is already gone
            self._confirm_after = None
        self._confirming = False
        self.regenerate_button.configure(text=REGENERATE_ALL)

    def _regenerate_all_now(self):
        self.stop_playback()
        self.shots = [self._slot_shot(slot) for slot in self.regenerate()]
        self.drawn = [slot[1] for slot in self.shots]
        self.directions = [DIRECTION_AFTER] * len(self.shots)  # D19: régénérer resets to Après
        self.kept = [True] * len(self.shots)
        self.rejected = [set() for _ in self.shots]
        self.durations = [self.cut_duration(i) for i in range(len(self.shots))]  # overrides reset
        self.load_thumbnails(range(len(self.shots)))
        self.refresh_all()

    def ask_confirm(self):
        """The « Confirmer » button: never writes a black hole without asking.

        MD-27: with a remaining hole the dialog offers exactly two choices
        (combler puis écrire / Annuler, default Annuler) — « écrire avec les
        trous » is gone. When the coverage stays impossible after the fill
        (footage shorter than the song), the « Couverture impossible » message
        is shown and Confirmer is blocked: no project is written with a hole.
        """
        song = self.cuts[-1] - self.cuts[0]
        hole = song - self.kept_coverage()
        if any(self.kept) and hole > HOLE_TOLERANCE:
            answer = messagebox.askokcancel("Trous dans le montage",
                                            HOLES_QUESTION.format(hole=hole),
                                            default="cancel", parent=self.root)
            if not answer:
                return
            self.close_gaps()
            hole = song - self.kept_coverage()
            if hole > HOLE_TOLERANCE:
                messagebox.showwarning("Couverture impossible",
                                       IMPOSSIBLE_COVERAGE.format(hole=hole), parent=self.root)
                return
        self.confirm()

    def confirm(self):
        if not any(self.kept):
            return
        self.source_cuts[:] = self.cuts  # the project is written on the moved bars
        # D4: (video index, start, duration) per kept shot, None per excluded one
        self.result = [(shot[0], shot[1], self.durations[i]) if self.kept[i] else None
                       for i, shot in enumerate(self.shots)]
        self.close()

    def about(self):
        """« À propos » (MD-25): stops playback, then shows the version read from
        the VERSION file."""
        self.stop_playback()
        import auto_beat  # lazy: importing the preview never pulls in the pipeline
        messagebox.showinfo(ABOUT_TITLE,
                            f"montage_beat\nVersion : {auto_beat.read_version()}",
                            parent=self.root)

    def cancel(self):
        if self.state() != self.opened_state and not messagebox.askokcancel(
                "Annuler", ABANDON_EDITS, default="cancel", parent=self.root):
            return
        self.result = None
        self.close()

    def close(self):
        """Safe teardown: players, polling, pool (cancelling futures), then the window."""
        if self._closed:
            return
        self._closed = True
        self.stop_playback()
        if self.player_window is not None:
            self.player_window.close()
        if self._playback_after is not None:
            try:
                self.root.after_cancel(self._playback_after)
            except tk.TclError:
                pass  # the window is already gone
        if self._confirm_after is not None:
            try:
                self.root.after_cancel(self._confirm_after)
            except tk.TclError:
                pass
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def show_preview(catalog, cuts, beat_times, music_path, shots, reroll, regenerate, ffmpeg,
                 ffplay=None, initial=None, transitions=None, add_music=False,
                 shot_length=None):
    """Opens the preview window and blocks until Confirm or Cancel.

    Args:
        catalog: list of {"path", "duration", "action"} per usable video.
        cuts: cut times in seconds; there are len(cuts) - 1 shots.
        beat_times: beat times for the timeline grid.
        music_path: music file, shown in the title.
        shots: list of (video index, start in seconds), one per shot.
        reroll: reroll(shots, index) -> new (video index, start) for that shot.
        regenerate: regenerate(current=None, mode="all", rejected=None) -> a fresh
            list of shots; mode="fill" (D15/F9) draws only the None slots of `current`,
            never an excerpt listed in `rejected[slot]` (a set of (video index, start)
            per slot, the excerpts the user excluded).
        ffmpeg: ffmpeg executable used for the thumbnails and the fallback excerpt.
        ffplay: ffplay executable used for playback; resolved from the PATH when None.
        initial: optional resumed state (D12/F8), one entry per shot in the D4
            contract — None for an excluded slot, (video index, start), or
            (video index, start, duration) for a duration override. When given,
            the window opens pre-filled with that state instead of the fresh
            `shots`.
        transitions: optional list of (duration in seconds, wipe pattern or None),
            one per cut between two shots (D17); None shows hard cuts (C).

    Returns:
        A list aligned with the shots, with (video index, start, duration)
        for each kept shot and None for each excluded shot (D4), or None
        when cancelled (or the window was closed). With add_music=True, the
        path (str) of a song to append may be returned instead, and with
        shot_length (the current average, in seconds) a ShotLength to cut again.
    """
    import player_ui  # lazy, like the preview itself
    thumb_dir = tempfile.mkdtemp(prefix="montage_beat_preview_")
    try:
        root = tk.Tk()
        try:
            root.state("zoomed")  # full screen, title bar kept (Windows)
        except tk.TclError:
            root.attributes("-zoomed", True)
        window = PreviewWindow(root, catalog, cuts, beat_times, music_path, shots,
                               reroll, regenerate, ffmpeg=ffmpeg, thumb_dir=thumb_dir,
                               ffplay=ffplay, initial=initial, transitions=transitions,
                               add_music=add_music, player=player_ui.PlayerWindow,
                               shot_length=shot_length)
        try:
            root.mainloop()
        finally:
            window.close()  # also on Ctrl+C: players stopped, futures cancelled
        return window.result
    finally:
        shutil.rmtree(thumb_dir, ignore_errors=True)  # temp dir removed last
