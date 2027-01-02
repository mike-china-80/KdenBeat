"""In-app player of the preview window (v1.6.0): plays the original rush and lets
the user choose which part of it the shot keeps.

Frames are decoded by ffmpeg into a raw pipe and shown in a Tk canvas; the sound
is played by ffplay (montage music, rush sound, or none). Nothing is written.
"""
import queue
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

FPS = 25                    # frames per second decoded for display
MIN_DURATION = 0.5          # seconds, same floor as the preview cards
MARGIN = 0.5                # seconds kept unused at the end of a rush
DETAIL_SPAN = 20.0          # seconds shown by the zoomed timeline
DETAIL_HEIGHT, OVERVIEW_HEIGHT = 96, 48
FILM_WIDTH, FILM_HEIGHT = 80, 45
HANDLE_PIXELS = 12          # distance to an edge of the selection that grabs it
QUEUE_FRAMES = 8
TICK_MS = 15
SPEEDS = {"0,25×": 0.25, "0,5×": 0.5, "1×": 1.0}
SOUND_MUSIC, SOUND_RUSH, SOUND_NONE = "Musique du montage", "Son du rush", "Muet"

BACK, TEXT, SOFT = "#15181c", "#e8eaed", "#a8b0ba"
SELECTION, FOCUS, OTHER = "#ffb020", "#4da3ff", "#6b7684"

PLAY, PAUSE = "▶ Lecture", "❚❚ Pause"
MODE_SELECTION, MODE_FULL = "Boucle sur la partie retenue", "Toute la vidéo"
VALIDATE = "Valider la partie"
VALIDATE_BACK = "Valider et réintégrer le plan"
ABANDON = "Abandonner la partie choisie ?"
UNREADABLE = "⚠ Lecture impossible : fichier illisible ou absent. Vérifiez le rush."
HELP = ("Espace lecture/pause · ←/→ une image · Maj+←/→ une seconde · I entrée · "
        "O sortie · Origine début de la partie · Entrée valide · Échap annule")


def frame_command(ffmpeg, path, seconds, width, height, frames=None, hwaccel=False):
    """ffmpeg argv writing raw RGB frames of `path` from `seconds` to stdout (never a shell)."""
    command = [ffmpeg, "-hide_banner", "-loglevel", "error"]
    if hwaccel:
        command += ["-hwaccel", "cuda"]
    scale = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
             f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2")
    # SEC-3 (B-1): the whitelist immediately precedes -i
    command += ["-ss", f"{seconds:.3f}", "-protocol_whitelist", "file,pipe", "-i", path,
                "-an", "-vf", f"fps={FPS},{scale}" if frames is None else scale]
    if frames is not None:
        command += ["-frames:v", str(frames)]
    return command + ["-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]


def sound_command(ffplay, path, seconds, duration, speed=1.0):
    """ffplay argv playing `duration` seconds of the sound of `path`, without a window."""
    command = [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet",
               "-ss", f"{seconds:.3f}", "-t", f"{duration:.3f}"]
    if speed != 1.0:  # atempo accepts 0.5 and above: 0.25 is two halves
        command += ["-af", "atempo=0.5,atempo=0.5" if speed < 0.5 else f"atempo={speed}"]
    return command + ["-protocol_whitelist", "file,pipe", "-i", path]


def ppm(width, height, data):
    """One raw RGB frame as a PPM image, readable by tk.PhotoImage."""
    return b"P6 %d %d 255\n" % (width, height) + data


def format_position(seconds):
    minutes, rest = divmod(max(0.0, seconds), 60.0)
    return f"{int(minutes):02d}:{rest:04.1f}"


class Selection:
    """The retained part of a rush: a start and a duration, always within bounds.

    `limit` is the room the montage leaves for the shot; `source` is the length of
    the rush, of which the last MARGIN seconds are never used.
    """

    def __init__(self, start, duration, source, limit):
        self.end_of_source = max(MIN_DURATION, source - MARGIN)
        self.limit = max(MIN_DURATION, limit)
        self.duration = max(MIN_DURATION, min(duration, self.limit, self.end_of_source))
        self.start = max(0.0, min(start, self.end_of_source - self.duration))

    @property
    def end(self):
        return self.start + self.duration

    def move(self, start):
        """Moves the part, same duration."""
        self.start = max(0.0, min(start, self.end_of_source - self.duration))

    def set_in(self, start):
        """New entry point, the exit stays where it is as far as the bounds allow."""
        end = self.end
        start = max(0.0, end - self.limit, min(start, end - MIN_DURATION))
        self.start, self.duration = start, end - start

    def set_out(self, end):
        """New exit point, the entry stays."""
        end = max(self.start + MIN_DURATION,
                  min(end, self.start + self.limit, self.end_of_source))
        self.duration = end - self.start

    def markers(self):
        """Why the part cannot grow or shrink any further, in words."""
        found = []
        if self.duration <= MIN_DURATION + 1e-6:
            found.append("(min)")
        if self.duration >= self.limit - 1e-6:
            found.append("(max : plan suivant)")
        if self.start <= 1e-6:
            found.append("(début du rush)")
        if self.end >= self.end_of_source - 1e-6:
            found.append("(fin du rush)")
        return " ".join(found)


class FrameStream:
    """Decodes frames in a thread; the UI takes them from a bounded queue."""

    def __init__(self, command, frame_size):
        self.frames = queue.Queue(maxsize=QUEUE_FRAMES)
        self.stopped = threading.Event()
        self.process = subprocess.Popen(command, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL)
        self.frame_size = frame_size
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        try:
            while not self.stopped.is_set():
                data = self.process.stdout.read(self.frame_size)
                if len(data) < self.frame_size:
                    break
                self.put(data)
        except (OSError, ValueError):
            pass  # the pipe was closed by stop()
        self.put(None)  # end of the stream

    def put(self, item):
        while not self.stopped.is_set():
            try:
                self.frames.put(item, timeout=0.1)
                return
            except queue.Full:
                continue

    def stop(self):
        self.stopped.set()
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()
        self.process.stdout.close()


class PlayerWindow:
    """The player of one shot. `on_validate(start, duration)` receives the chosen part."""

    def __init__(self, root, *, title, path, source, start, duration, limit, position,
                 slot, music_path, ffmpeg, ffplay, others=(), refused=(), excluded=False,
                 on_validate=None):
        self.path, self.source, self.slot = path, source, slot
        self.position, self.music_path = position, music_path
        self.ffmpeg, self.ffplay = ffmpeg, ffplay
        self.others, self.refused = list(others), list(refused)
        self.excluded, self.on_validate = excluded, on_validate
        self.selection = Selection(start, duration, source, limit)
        self.initial = (self.selection.start, self.selection.duration)
        self.head = self.selection.start
        self.stream = None
        self.sound = None
        self.playing = False
        self.clock = 0.0
        self.shown = 0
        self.play_from = self.head
        self.drag = None
        self.hwaccel = True
        self.film = {}
        self.closed = False
        self.still_wanted = None
        self.still_running = False
        self.results = queue.Queue()
        self.after_id = None

        self.window = tk.Toplevel(root)
        self.window.title(title)
        self.window.configure(background=BACK)
        screen_height = self.window.winfo_screenheight()
        self.height = max(270, min(540, screen_height - 470))
        self.width = self.height * 16 // 9
        self.build(title)
        self.bind()
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        try:
            self.window.state("zoomed")
        except tk.TclError:
            pass  # not supported by this window manager
        self.window.grab_set()
        self.window.focus_set()
        self.refresh()
        self.show_still(self.head)
        threading.Thread(target=self.load_film, daemon=True).start()
        self.tick()

    # ---- layout -------------------------------------------------------
    def label(self, parent, **options):
        options.setdefault("foreground", TEXT)
        return tk.Label(parent, background=BACK, **options)

    def build(self, title):
        window = self.window
        header = tk.Frame(window, background=BACK)
        header.pack(side="top", fill="x", padx=8, pady=4)
        self.label(header, text=title, font=("TkDefaultFont", 12, "bold")).pack(side="left")
        self.sound_choice = ttk.Combobox(header, state="readonly", width=20,
                                         values=[SOUND_MUSIC, SOUND_RUSH, SOUND_NONE])
        self.sound_choice.set(SOUND_MUSIC if self.ffplay else SOUND_NONE)
        if not self.ffplay:
            self.sound_choice.state(["disabled"])
        self.sound_choice.pack(side="right")
        self.label(header, text="Son :" if self.ffplay else "Son indisponible (ffplay absent) :",
                   foreground=SOFT).pack(side="right", padx=4)

        # the footer is packed before the video, so that a small screen never hides it
        footer = tk.Frame(window, background=BACK)
        footer.pack(side="bottom", fill="x", padx=8, pady=6)
        self.validate_button = ttk.Button(footer, command=self.validate, default="active",
                                          text=VALIDATE_BACK if self.excluded else VALIDATE)
        self.validate_button.pack(side="right", padx=(24, 0))
        ttk.Button(footer, text="Annuler", command=self.cancel).pack(side="right", padx=4)
        ttk.Button(footer, text="Revenir au choix initial", command=self.restore).pack(side="right")
        self.message = self.label(footer, anchor="w", justify="left")
        self.message.pack(side="left")
        self.label(window, text=HELP, foreground=SOFT).pack(side="bottom")

        fields = tk.Frame(window, background=BACK)
        fields.pack(side="bottom", pady=2)
        self.fields = {}
        for name, change, less, more in (
                ("Entrée", self.nudge_in, "−0,5 s", "+0,5 s"),
                ("Sortie", self.nudge_out, "−0,5 s", "+0,5 s"),
                ("Déplacer", self.nudge_move, "◀ 0,5 s", "0,5 s ▶")):
            self.label(fields, text=name).pack(side="left", padx=(16, 4))
            ttk.Button(fields, text=less, width=8,
                       command=lambda c=change: c(-0.5)).pack(side="left")
            value = self.label(fields, width=12)
            value.pack(side="left")
            ttk.Button(fields, text=more, width=8,
                       command=lambda c=change: c(0.5)).pack(side="left")
            self.fields[name] = value

        self.overview = tk.Canvas(window, height=OVERVIEW_HEIGHT, background=BACK,
                                  highlightthickness=2, highlightcolor=FOCUS,
                                  highlightbackground=BACK)
        self.overview.pack(side="bottom", fill="x", padx=8, pady=2)
        self.detail = tk.Canvas(window, height=DETAIL_HEIGHT, background=BACK,
                                highlightthickness=2, highlightcolor=FOCUS,
                                highlightbackground=BACK)
        self.detail.pack(side="bottom", fill="x", padx=8, pady=2)

        transport = tk.Frame(window, background=BACK)
        transport.pack(side="bottom", pady=4)
        self.play_button = ttk.Button(transport, text=PLAY, width=12, command=self.toggle)
        self.play_button.pack(side="left", padx=4)
        ttk.Button(transport, text="−1 image", command=lambda: self.step(-1 / FPS)).pack(side="left")
        ttk.Button(transport, text="+1 image", command=lambda: self.step(1 / FPS)).pack(side="left")
        ttk.Button(transport, text="Entrée ici (I)", command=self.mark_in).pack(side="left", padx=(12, 0))
        ttk.Button(transport, text="Sortie ici (O)", command=self.mark_out).pack(side="left")
        self.mode = ttk.Combobox(transport, state="readonly", width=28,
                                 values=[MODE_SELECTION, MODE_FULL])
        self.mode.set(MODE_SELECTION)
        self.mode.pack(side="left", padx=12)
        self.speed = ttk.Combobox(transport, state="readonly", width=6, values=list(SPEEDS))
        self.speed.set("1×")
        self.speed.pack(side="left")
        self.clock_label = self.label(transport, width=24)
        self.clock_label.pack(side="left", padx=8)

        self.screen = tk.Canvas(window, width=self.width, height=self.height,
                                background="black", highlightthickness=0)
        self.screen.pack(side="top", expand=True)

    def bind(self):
        keys = {"<space>": self.toggle,
                "<Left>": lambda: self.step(-1 / FPS), "<Right>": lambda: self.step(1 / FPS),
                "<Shift-Left>": lambda: self.step(-1.0), "<Shift-Right>": lambda: self.step(1.0),
                "<KeyPress-i>": self.mark_in, "<KeyPress-o>": self.mark_out,
                "<KeyPress-I>": self.mark_in, "<KeyPress-O>": self.mark_out,
                "<Home>": lambda: self.seek(self.selection.start),
                "<Return>": self.validate, "<Escape>": self.cancel}
        for key, action in keys.items():
            self.window.bind(key, lambda event, run=action, name=key: self.on_key(event, run, name))
        # the wheel stays in the player: the list behind it must not scroll
        self.window.bind("<MouseWheel>", lambda e: (self.step(-1.0 if e.delta > 0 else 1.0), "break")[1])
        for canvas in (self.detail, self.overview):
            canvas.bind("<ButtonPress-1>", self.on_press)
            canvas.bind("<B1-Motion>", self.on_drag)
            canvas.bind("<ButtonRelease-1>", self.on_release)
            canvas.bind("<Configure>", lambda _e: self.draw())
        self.detail.bind("<Motion>", self.on_hover)
        self.mode.bind("<<ComboboxSelected>>", lambda _e: self.restart())
        self.speed.bind("<<ComboboxSelected>>", lambda _e: self.restart())
        self.sound_choice.bind("<<ComboboxSelected>>", lambda _e: self.restart())

    def on_key(self, event, run, key):
        # on a focused button, space already presses it and Entrée must press it
        # (never validate from « Annuler »)
        if isinstance(event.widget, ttk.Button) and key in ("<space>", "<Return>"):
            if key == "<Return>":
                event.widget.invoke()
        else:
            run()
        return "break"

    # ---- frames -------------------------------------------------------
    def frame_size(self, width, height):
        return width * height * 3

    def grab(self, seconds, width, height):
        """One frame as PPM bytes, or None. Called from worker threads."""
        for hwaccel in ([True, False] if self.hwaccel else [False]):
            command = frame_command(self.ffmpeg, self.path, seconds, width, height,
                                    frames=1, hwaccel=hwaccel)
            try:
                data = subprocess.run(command, capture_output=True, timeout=30).stdout
            except (OSError, subprocess.TimeoutExpired):
                return None
            if len(data) == self.frame_size(width, height):
                return ppm(width, height, data)
        return None

    def show_still(self, seconds):
        """Shows the frame at `seconds`; while one is decoding only the last request is kept."""
        self.still_wanted = seconds
        if not self.still_running:
            self.still_running = True
            threading.Thread(target=self.decode_still, args=(seconds,), daemon=True).start()

    def decode_still(self, seconds):
        self.results.put(("still", seconds, self.grab(seconds, self.width, self.height)))

    def load_film(self):
        """Thumbnails of the whole rush, for the overview."""
        count = 16
        for i in range(count):
            if self.closed:
                return
            seconds = (i + 0.5) * self.source / count
            self.results.put(("film", seconds, self.grab(seconds, FILM_WIDTH, FILM_HEIGHT)))

    def paint(self, data):
        self.image = tk.PhotoImage(master=self.window, data=data, format="PPM")
        self.screen.delete("all")
        self.screen.create_image(self.width // 2, self.height // 2, image=self.image)

    def collect(self):
        """Applies what the worker threads have decoded."""
        while not self.results.empty():
            kind, seconds, data = self.results.get()
            if kind == "film":
                if data is not None:
                    self.film[seconds] = tk.PhotoImage(master=self.window, data=data, format="PPM")
                    self.draw()
                continue
            self.still_running = False
            if not self.playing:
                if data is None:
                    self.screen.delete("all")
                    self.screen.create_text(self.width // 2, self.height // 2,
                                            text=UNREADABLE, fill=TEXT)
                    self.validate_button.state(["disabled"])
                else:
                    self.paint(data)
                    self.validate_button.state(["!disabled"])
                if self.still_wanted != seconds:
                    self.show_still(self.still_wanted)

    # ---- playback -----------------------------------------------------
    def span(self):
        """(start, end) of what is being played."""
        if self.mode.get() == MODE_SELECTION:
            return self.selection.start, self.selection.end
        return 0.0, self.source

    def toggle(self):
        if self.playing:
            self.pause()
        else:
            self.play()

    def play(self):
        start, end = self.span()
        if not start <= self.head < end - 1 / FPS:
            self.head = start
        self.stop_process()
        self.playing = True
        self.play_from = self.head
        self.shown = 0
        self.clock = None  # starts with the first frame, so the sound stays in step
        command = frame_command(self.ffmpeg, self.path, self.head, self.width, self.height,
                                hwaccel=self.hwaccel)
        self.stream = FrameStream(command, self.frame_size(self.width, self.height))
        self.play_button.configure(text=PAUSE)

    def start_sound(self):
        choice, speed = self.sound_choice.get(), SPEEDS[self.speed.get()]
        if not self.ffplay or choice == SOUND_NONE:
            return
        length = self.span()[1] - self.play_from
        if choice == SOUND_RUSH:
            command = sound_command(self.ffplay, self.path, self.play_from, length, speed)
        elif self.mode.get() == MODE_SELECTION:
            # the music the shot will be heard on: its place in the song
            offset = self.position + self.play_from - self.selection.start
            command = sound_command(self.ffplay, self.music_path, offset, length, speed)
        else:
            return  # the whole rush has no place in the song
        self.sound = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def stop_process(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream = None
        if self.sound is not None:
            if self.sound.poll() is None:
                self.sound.kill()
            self.sound.wait()
            self.sound = None

    def pause(self):
        self.stop_process()
        self.playing = False
        self.play_button.configure(text=PLAY)

    def restart(self):
        self.window.focus_set()
        if self.playing:
            self.play()
        self.refresh()

    def advance(self):
        """Shows the frame due now, dropping the late ones."""
        speed = SPEEDS[self.speed.get()]
        due = 1 if self.clock is None else int((time.monotonic() - self.clock) * FPS * speed) + 1
        data, ended = None, False
        while self.shown < due:
            try:
                item = self.stream.frames.get_nowait()
            except queue.Empty:
                break
            if item is None:
                ended = True
                break
            data, self.shown = item, self.shown + 1
        if data is not None:
            if self.clock is None:
                self.clock = time.monotonic()
                self.start_sound()
            self.head = self.play_from + (self.shown - 1) / FPS
            self.paint(ppm(self.width, self.height, data))
        end = self.span()[1]
        if ended and self.shown == 0:
            if self.hwaccel:  # no NVIDIA decoder here: decode on the processor
                self.hwaccel = False
                self.play()
            else:
                self.pause()
                self.message.configure(text=UNREADABLE)
        elif ended or self.head + 1 / FPS >= end:
            if self.mode.get() == MODE_SELECTION:
                self.head = self.selection.start
                self.play()  # loops on the retained part
            else:
                self.pause()
        if data is not None:
            self.refresh()

    def tick(self):
        if self.closed:
            return
        self.collect()
        if self.playing:
            self.advance()
        self.after_id = self.window.after(TICK_MS, self.tick)

    # ---- editing ------------------------------------------------------
    def seek(self, seconds):
        self.head = max(0.0, min(seconds, self.source - 1 / FPS))
        if self.playing:
            self.play()
        else:
            self.show_still(self.head)
        self.refresh()

    def step(self, delta):
        self.pause()
        self.seek(self.head + delta)

    def changed(self, shown):
        """After an edit of the part: the picture shows the edge that moved."""
        self.pause()
        self.head = shown
        self.show_still(shown)
        self.refresh()

    def nudge_in(self, delta):
        self.selection.set_in(self.selection.start + delta)
        self.changed(self.selection.start)

    def nudge_out(self, delta):
        self.selection.set_out(self.selection.end + delta)
        self.changed(max(self.selection.start, self.selection.end - 1 / FPS))

    def nudge_move(self, delta):
        self.selection.move(self.selection.start + delta)
        self.changed(self.selection.start)

    def mark_in(self):
        """I: the part starts on the shown frame, the exit stays; past the exit,
        the whole part moves there."""
        if self.head < self.selection.end:
            self.selection.set_in(self.head)
        else:
            self.selection.move(self.head)
        self.changed(self.selection.start)

    def mark_out(self):
        """O: the part ends on the shown frame."""
        self.selection.set_out(self.head)
        self.changed(self.head)

    def restore(self):
        self.selection.start, self.selection.duration = self.initial
        self.changed(self.selection.start)

    def modified(self):
        return any(abs(a - b) > 1e-6 for a, b in
                   zip(self.initial, (self.selection.start, self.selection.duration)))

    def refresh(self):
        s = self.selection
        self.fields["Entrée"].configure(text=format_position(s.start))
        self.fields["Sortie"].configure(text=format_position(s.end))
        self.fields["Déplacer"].configure(text=f"durée {s.duration:.1f} s")
        self.clock_label.configure(
            text=f"Position {format_position(self.head)} / {format_position(self.source)}")
        notes = [f"Partie retenue : {s.duration:.1f} s, créneau {self.slot:.1f} s. {s.markers()}"]
        if s.duration < self.slot - 0.05:
            notes.append(f"⚠ Trou de {self.slot - s.duration:.1f} s : « Combler » rallongera ce plan.")
        elif s.duration > self.slot + 0.05:
            notes.append(f"Déborde de {s.duration - self.slot:.1f} s sur l'emplacement exclu suivant ; "
                         f"s'il n'est pas couvert en entier, « Combler » ramènera ce plan à {self.slot:.1f} s.")
        if self.mode.get() == MODE_FULL and self.sound_choice.get() == SOUND_MUSIC:
            notes.append("Musique muette en « Toute la vidéo ».")
        overlap = [name for name, a, b in self.others if a < s.end and s.start < b]
        if overlap:
            notes.append(f"⚠ Mêmes images que : {', '.join(overlap)}.")
        if self.modified():
            notes.append("Modifié (non validé).")
        self.message.configure(text="\n".join(notes))
        self.draw()

    # ---- timelines ----------------------------------------------------
    def bounds(self, canvas):
        """(first, last) second shown by a timeline."""
        if canvas is self.overview:
            return 0.0, self.source
        if self.drag is not None and self.drag[0] is canvas:
            return self.drag[3]  # the zoom window stays still during a drag
        span = min(self.source, max(DETAIL_SPAN, self.selection.duration * 2))
        center = self.selection.start + self.selection.duration / 2
        if (self.drag is None and self.mode.get() == MODE_FULL
                and not self.selection.start <= self.head <= self.selection.end):
            center = self.head  # watching elsewhere in the rush: the zoom follows
        first = max(0.0, min(center - span / 2, self.source - span))
        return first, first + span

    def x_of(self, canvas, seconds):
        first, last = self.bounds(canvas)
        return (seconds - first) / (last - first) * max(1, canvas.winfo_width())

    def seconds_of(self, canvas, x):
        first, last = self.bounds(canvas)
        return first + x / max(1, canvas.winfo_width()) * (last - first)

    def draw(self):
        for canvas, height in ((self.overview, OVERVIEW_HEIGHT), (self.detail, DETAIL_HEIGHT)):
            canvas.delete("all")
            if canvas is self.overview:
                for seconds, image in self.film.items():
                    canvas.create_image(self.x_of(canvas, seconds), height // 2, image=image)
            else:
                first, last = self.bounds(canvas)
                mark = int(first) + 1
                while mark < last:
                    x = self.x_of(canvas, mark)
                    canvas.create_line(x, height - 14, x, height - 8, fill=SOFT)
                    if mark % 2 == 0:
                        canvas.create_text(x, height - 4, text=format_position(mark)[:5],
                                           fill=SOFT, font=("TkDefaultFont", 7))
                    mark += 1
            for name, a, b in self.others:
                self.band(canvas, a, b, height, OTHER, name)
            for a in self.refused:
                self.band(canvas, a, a + self.slot, height, "#8c2f39", "exclu")
            s = self.selection
            left, right = self.x_of(canvas, s.start), self.x_of(canvas, s.end)
            canvas.create_rectangle(left, 4, right, height - 18 if canvas is self.detail else height - 4,
                                    outline=SELECTION, width=3)
            if canvas is self.detail:
                for x, letter in ((left, "E"), (right, "S")):
                    canvas.create_rectangle(x - 6, 12, x + 6, height - 26, fill=SELECTION, outline="")
                    canvas.create_text(x, height // 2 - 6, text=letter, fill="black")
                limit = self.x_of(canvas, s.start + s.limit)
                canvas.create_line(limit, 4, limit, height - 18, fill=TEXT, dash=(3, 3))
                canvas.create_text(limit + 3, 10, anchor="w", fill=TEXT, text=f"max {s.limit:.1f} s")
            head = self.x_of(canvas, self.head)
            canvas.create_line(head, 0, head, height, fill=FOCUS, width=2)

    def band(self, canvas, a, b, height, color, name):
        left, right = self.x_of(canvas, a), self.x_of(canvas, b)
        canvas.create_rectangle(left, height - 30, right, height - 20, fill=color,
                                outline="", stipple="gray50")
        if canvas is self.detail:
            canvas.create_text((left + right) / 2, height - 25, text=name, fill=TEXT,
                               font=("TkDefaultFont", 7))

    # ---- mouse --------------------------------------------------------
    def target(self, canvas, x):
        """What is under the pointer: an edge of the part, the part, or the rush."""
        left = self.x_of(canvas, self.selection.start)
        right = self.x_of(canvas, self.selection.end)
        if canvas is self.detail:
            if abs(x - right) <= HANDLE_PIXELS:
                return "out"
            if abs(x - left) <= HANDLE_PIXELS:
                return "in"
        return "move" if left <= x <= right else "seek"

    def on_hover(self, event):
        cursor = {"in": "sb_h_double_arrow", "out": "sb_h_double_arrow", "move": "fleur"}
        self.detail.configure(cursor=cursor.get(self.target(self.detail, event.x), ""))

    def on_press(self, event):
        canvas = event.widget
        canvas.focus_set()
        self.pause()
        kind = self.target(canvas, event.x)
        offset = self.seconds_of(canvas, event.x) - self.selection.start
        self.drag = (canvas, kind, offset, self.bounds(canvas))
        if kind == "seek":
            self.seek(self.seconds_of(canvas, event.x))

    def on_drag(self, event):
        if self.drag is None:
            return
        canvas, kind, offset, _ = self.drag
        seconds = self.seconds_of(canvas, event.x)
        if kind == "in":
            self.selection.set_in(seconds)
            self.changed(self.selection.start)
        elif kind == "out":
            self.selection.set_out(seconds)
            self.changed(max(self.selection.start, self.selection.end - 1 / FPS))
        elif kind == "move":
            self.selection.move(seconds - offset)
            self.changed(self.selection.start)
        else:
            self.seek(seconds)

    def on_release(self, _event):
        self.drag = None
        self.draw()

    # ---- closing ------------------------------------------------------
    def validate(self):
        if self.validate_button.instate(["disabled"]):
            return
        if self.on_validate is not None:
            self.on_validate(self.selection.start, self.selection.duration)
        self.close()

    def cancel(self):
        if self.modified() and not messagebox.askokcancel("Lecteur", ABANDON, parent=self.window):
            return
        self.close()

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.stop_process()
        if self.after_id is not None:
            self.window.after_cancel(self.after_id)
        self.window.grab_release()
        self.window.destroy()
