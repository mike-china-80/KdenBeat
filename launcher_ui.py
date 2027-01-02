"""Launcher window « Lancer un montage », opened by `auto_beat.py` when run with no argument.

Uses tkinter (standard library), loaded lazily by `auto_beat.py` so that
`import auto_beat` never imports tkinter. Nothing is written and no pipeline
action runs before « Lancer »; « Annuler », Escape or closing the window return
None. Every state (L0–L13) and every disabled reason (C-R1..C-R8) is conveyed by
French text, never by color alone (spec v1.3.0 D13). On a present, valid
resume file, C-R1/C-R4 no longer block « Lancer »: the folder is derived and
the music restored from the project, and both entries are pre-filled read-only
with « repris du projet » in their group captions (MD-11, F7).
"""
from __future__ import annotations

import os
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from tkinter import filedialog, messagebox, ttk

import project_io

WINDOW_TITLE = "Lancer un montage"
FOLDER_GROUP = "Dossier des vidéos"
MUSIC_GROUP = "Musique"
RESUME_GROUP = "Reprendre un projet existant"
DRAW_GROUP = "Tirage"
PREVIEW_GROUP = "Aperçu"
BROWSE = "Parcourir…"
RANDOM, SEED = "Aléatoire", "Graine"
SEED_LABEL = "Graine"
PREVIEW_LABEL = "Aperçu avant écriture"
LAUNCH, CANCEL = "Lancer", "Annuler"
ABOUT = "À propos"
ABOUT_TITLE = "À propos de montage_beat"
RESUME_NOTE = "repris du projet"  # appended to the folder/music captions on a valid resume (MD-11)

RANDOM_MODE, SEED_MODE = "random", "seed"
POLL_MS = 50  # UI-thread polling interval for the folder-check job
LENGTH_GROUP = "Durée moyenne d'un plan (s)"
LENGTH_HINT = "vide = 4 temps de la musique ; plus court = plus d'extraits"
LENGTH_INVALID = "⚠ Durée moyenne : un nombre entre 0,8 et 30, ou vide."
TAB_SLOTS = 14

VIDEO_EXTENSIONS = frozenset(
    {".mp4", ".mov", ".avi", ".mkv", ".m4v", ".mpg", ".mpeg", ".webm", ".ts"})
AUDIO_EXTENSIONS = frozenset(
    {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".wma"})
PROJECT_SUFFIX = ".kdenlive"

# Status wordings of the window, L0–L13 (shown as text in the status label).
L0 = "Prêt — remplissez les champs, puis « Lancer »."
L1 = "Vérification du dossier en cours…"
L2 = "Dossier introuvable."
L3 = "Aucune vidéo dans ce dossier."
L4 = "Musique introuvable."
L5 = "Projet à reprendre introuvable."
L6 = "Graine invalide : entrez un nombre entier."
L7 = "Prêt à lancer."
L8 = "Lancement…"
L9 = "Annulé."
L10 = "Choisissez d'abord un dossier de vidéos."
L11 = "Dossier dérivé du projet absent ou illisible."
L12 = "Aucune vidéo utilisable dans le dossier dérivé du projet."
L13 = "Aucune correspondance de catalogue pour ce projet (les avertissements de correspondance par nom de fichier seul sont affichés en texte)."
STATES = (L0, L1, L2, L3, L4, L5, L6, L7, L8, L9, L10, L11, L12, L13)

# Disabled-reasons of « Lancer », C-R1..C-R8 (shown as text next to the button).
C_R1 = "C-R1 — choisissez un dossier de vidéos."
C_R2 = "C-R2 — ce dossier est introuvable."
C_R3 = "C-R3 — ce dossier ne contient aucune vidéo."
C_R4 = "C-R4 — indiquez une musique (fichier ou nom dans le dossier)."
C_R5 = "C-R5 — musique introuvable."
C_R6 = "C-R6 — projet à reprendre introuvable."
C_R7 = "C-R7 — graine invalide : entrez un nombre entier."
C_R8 = "C-R8 — vérification du dossier en cours…"
DISABLED_REASONS = (C_R1, C_R2, C_R3, C_R4, C_R5, C_R6, C_R7, C_R8)


def display_available():
    """Returns True when tkinter can open a window (a display is present)."""
    try:
        root = tk.Tk()
    except tk.TclError:
        return False
    root.destroy()
    return True


def check_folder(folder):
    """Classifies a footage folder: "missing", "empty" (no media file) or "ok"."""
    if not folder or not os.path.isdir(folder):
        return "missing"
    for name in os.listdir(folder):
        if os.path.splitext(name)[1].lower() in VIDEO_EXTENSIONS:
            return "ok"
    return "empty"


def music_exists(folder, music):
    """True when music is a full path to a file, or a name present inside folder."""
    if os.path.isfile(music):
        return True
    return bool(folder) and os.path.isfile(os.path.join(folder, music))


def parse_seed(text):
    """Integer value of a seed entry, or None when empty or not an integer."""
    try:
        return int(str(text).strip())
    except ValueError:
        return None


def load_resume(resume):
    """ProjectState of a present, valid resume file, or None.

    A resume text that is empty, not a file, or not a readable Kdenlive
    project (E9) yields None; the caller turns that into C-R6.
    """
    if not resume or not os.path.isfile(resume):
        return None
    try:
        return project_io.load_project(resume)
    except project_io.ProjectLoadError:
        return None


def catalog_note(folder, state):
    """L13 text when no video of the resumed project matches the derived folder.

    A project video counts as matched when its basename is present in the
    folder; the basename-only fallback warning of the catalog (SEC-7) is
    surfaced as this text (L13), never by color alone.
    """
    if state is None or not folder or not os.path.isdir(folder):
        return ""
    names = set(os.listdir(folder))
    for video in state.videos:
        base = os.path.basename(str(video).replace("\\", "/"))
        if base in names:
            return ""
    return L13


def launch_blocker(folder, folder_status, music, resume, seed_mode, seed_text):
    """First disabled-reason (C-R*) blocking « Lancer », or None when launchable.

    MD-11: on a present, valid resume file, C-R1 and C-R4 no longer block —
    the folder is derived (SEC-6) and the music restored from the project —
    and the folder-status checks apply to the derived folder; clearing the
    resume re-engages C-R1/C-R4. C-R6 is unchanged: a resume text that is not
    a valid project file.

    Args:
        folder: footage folder text (empty when not chosen).
        folder_status: "unchecked" | "checking" | "missing" | "empty" | "ok".
        music: music text (full path or name inside the folder).
        resume: resume project text (empty when none).
        seed_mode: RANDOM_MODE or SEED_MODE.
        seed_text: raw text of the seed entry (only read in SEED_MODE).
    """
    state = load_resume(resume)
    if state is None:
        if not folder:
            return C_R1
        if folder_status == "checking":
            return C_R8
        if folder_status == "missing":
            return C_R2
        if folder_status != "ok":
            return C_R3
        if not music:
            return C_R4
        if not music_exists(folder, music):
            return C_R5
        if resume:
            return C_R6
    else:
        # Valid resume: the derived folder replaces the typed one (L11/L12).
        if folder_status == "checking":
            return C_R8
        if folder_status == "missing":
            return C_R2
        if folder_status == "empty":
            return C_R3
    if seed_mode == SEED_MODE and parse_seed(seed_text) is None:
        return C_R7
    return None


def state_for(blocker, launching=False, resume=False):
    """Status wording (L*) for a disabled-reason: L8 while launching, else L1–L13.

    With resume=True (a valid resume file is present), the derived-folder
    triggers map to L11/L12 instead of L2/L3 (D13).
    """
    if launching:
        return L8
    mapping = {
        None: L7,
        C_R1: L10,
        C_R2: L2,
        C_R3: L3,
        C_R4: L4,
        C_R5: L4,
        C_R6: L5,
        C_R7: L6,
        C_R8: L1,
    }
    if resume:
        mapping = dict(mapping, **{C_R2: L11, C_R3: L12})
    return mapping[blocker]


@dataclass
class LauncherConfig:
    """Parameters chosen in the launcher and returned by show_launcher on « Lancer ».

    With a valid resume, folder and music are None: no path is entered — the
    pipeline derives the folder (SEC-6) and restores the music from the
    project (D12), through the resume-first prologue (MD-11).
    """
    folder: str | None     # footage folder, or None when resumed from the project
    music: str | None      # music file, or None when resumed from the project
    resume: str | None     # existing .kdenlive project to resume, or None
    seed: int | None       # integer seed, or None for a random draw
    preview: bool          # open the preview window before writing
    shot_length: float | None = None  # average shot length in seconds, None: 4 beats


def parse_shot_length(text):
    """None for an empty field, the seconds when within 0.8 to 30, else False."""
    if not text.strip():
        return None
    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        return False
    return value if 0.8 <= value <= 30.0 else False


def census_ok(window):
    """True when every authored control of the launcher window is alive (14 tab slots)."""
    return (len(window.tab_order) == TAB_SLOTS
            and all(widget is not None for widget in window.tab_order))


class LauncherWindow:
    """The « Lancer un montage » window: five field groups plus « Lancer »/« Annuler »/« À propos »."""

    def __init__(self, root, defaults=None):
        self.root = root
        self.result = None
        self._closed = False
        self._launching = False
        self._resume_state = None  # ProjectState of a valid resume, or None
        self.folder_status = "unchecked"  # unchecked | checking | missing | empty | ok
        self._check_future = None
        self._check_after = None
        self.pool = ThreadPoolExecutor(max_workers=2)
        defaults = defaults or LauncherConfig(folder="", music="", resume=None, seed=None,
                                               preview=True)
        root.title(WINDOW_TITLE)
        root.protocol("WM_DELETE_WINDOW", self.cancel)  # window close = Annuler
        root.bind("<Escape>", lambda _event: self.cancel())  # Escape = Annuler
        self.folder_var = tk.StringVar(value=defaults.folder)
        self.music_var = tk.StringVar(value=defaults.music)
        self.resume_var = tk.StringVar(value=defaults.resume or "")
        self.seed_mode_var = tk.StringVar(
            value=SEED_MODE if defaults.seed is not None else RANDOM_MODE)
        self.seed_var = tk.StringVar(value="" if defaults.seed is None else str(defaults.seed))
        self.preview_var = tk.BooleanVar(value=defaults.preview)
        self.length_var = tk.StringVar(value="" if defaults.shot_length is None
                                       else str(defaults.shot_length))
        self.tab_order = []  # focusable widgets, in authored Tab order (14 slots)
        self.build_form()
        self.apply_resume()
        if self._resume_state is None and self.folder_var.get():
            self.schedule_check()

    # ---- construction -------------------------------------------------
    def build_form(self):
        form = ttk.Frame(self.root, padding=8)
        form.pack(side="top", fill="both", expand=True, padx=6, pady=6)

        self.folder_group = ttk.LabelFrame(form, text=FOLDER_GROUP, relief="groove", padding=6)
        self.folder_group.pack(fill="x", pady=4)
        self.folder_entry = ttk.Entry(self.folder_group, textvariable=self.folder_var, width=48)
        self.folder_entry.pack(side="left", fill="x", expand=True)
        self.folder_entry.bind("<KeyRelease>", lambda _event: self.schedule_check())
        self.folder_browse = ttk.Button(self.folder_group, text=BROWSE, command=self.browse_folder)
        self.folder_browse.pack(side="left", padx=4)

        self.music_group = ttk.LabelFrame(form, text=MUSIC_GROUP, relief="groove", padding=6)
        self.music_group.pack(fill="x", pady=4)
        self.music_entry = ttk.Entry(self.music_group, textvariable=self.music_var, width=48)
        self.music_entry.pack(side="left", fill="x", expand=True)
        self.music_entry.bind("<KeyRelease>", lambda _event: self.refresh())
        self.music_browse = ttk.Button(self.music_group, text=BROWSE, command=self.browse_music)
        self.music_browse.pack(side="left", padx=4)

        resume_group = ttk.LabelFrame(form, text=RESUME_GROUP, relief="groove", padding=6)
        resume_group.pack(fill="x", pady=4)
        self.resume_entry = ttk.Entry(resume_group, textvariable=self.resume_var, width=48)
        self.resume_entry.pack(side="left", fill="x", expand=True)
        self.resume_entry.bind("<KeyRelease>", lambda _event: self.apply_resume())
        self.resume_browse = ttk.Button(resume_group, text=BROWSE, command=self.browse_resume)
        self.resume_browse.pack(side="left", padx=4)

        draw_group = ttk.LabelFrame(form, text=DRAW_GROUP, relief="groove", padding=6)
        draw_group.pack(fill="x", pady=4)
        self.random_radio = ttk.Radiobutton(draw_group, text=RANDOM, value=RANDOM_MODE,
                                            variable=self.seed_mode_var, command=self.refresh)
        self.random_radio.pack(side="left")
        self.seed_radio = ttk.Radiobutton(draw_group, text=SEED, value=SEED_MODE,
                                          variable=self.seed_mode_var, command=self.refresh)
        self.seed_radio.pack(side="left", padx=(12, 2))
        self.seed_entry = ttk.Entry(draw_group, textvariable=self.seed_var, width=12)
        self.seed_entry.pack(side="left", padx=2)
        self.seed_entry.bind("<KeyRelease>", lambda _event: self.refresh())
        ttk.Label(draw_group, text=SEED_LABEL).pack(side="left", padx=2)

        length_group = ttk.LabelFrame(form, text=LENGTH_GROUP, relief="groove", padding=6)
        length_group.pack(fill="x", pady=4)
        self.length_box = ttk.Spinbox(length_group, from_=0.8, to=30, increment=0.5, width=6,
                                      textvariable=self.length_var)
        # typing and arrows alike: the error shows and clears as the value changes
        self.length_box.bind("<KeyRelease>", lambda _event: self.refresh())
        self.length_box.configure(command=self.refresh)
        self.length_box.pack(side="left")
        ttk.Label(length_group, text=LENGTH_HINT).pack(side="left", padx=8)

        preview_group = ttk.LabelFrame(form, text=PREVIEW_GROUP, relief="groove", padding=6)
        preview_group.pack(fill="x", pady=4)
        self.preview_check = ttk.Checkbutton(preview_group, text=PREVIEW_LABEL,
                                             variable=self.preview_var, command=self.refresh)
        self.preview_check.pack(side="left")

        actions = ttk.Frame(self.root, padding=6)
        actions.pack(side="bottom", fill="x")
        self.launch_button = ttk.Button(actions, text=LAUNCH, command=self.launch)
        self.launch_button.pack(side="left")
        self.cancel_button = ttk.Button(actions, text=CANCEL, command=self.cancel)
        self.cancel_button.pack(side="left", padx=4)
        self.about_button = ttk.Button(actions, text=ABOUT, command=self.about)
        self.about_button.pack(side="left", padx=4)
        self.status = ttk.Label(actions, text=L0)
        self.status.pack(side="left", padx=12)
        self.reason = ttk.Label(actions, text="")
        self.reason.pack(side="left", padx=4)

        # Tab order is authored explicitly (D13): widgets are created in the order they
        # receive Tab — the 10 field widgets, then « Lancer », « Annuler », « À propos ».
        self.tab_order = [self.folder_entry, self.folder_browse,
                          self.music_entry, self.music_browse,
                          self.resume_entry, self.resume_browse,
                          self.random_radio, self.seed_radio, self.seed_entry,
                          self.length_box, self.preview_check,
                          self.launch_button, self.cancel_button, self.about_button]

    # ---- browse handlers --------------------------------------------------
    def browse_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title=FOLDER_GROUP)
        if folder:
            self.folder_var.set(folder)
            self.schedule_check()

    def browse_music(self):
        path = filedialog.askopenfilename(
            parent=self.root, title=MUSIC_GROUP,
            filetypes=[("Fichiers audio", " ".join(f"*{ext}" for ext in sorted(AUDIO_EXTENSIONS))),
                       ("Tous les fichiers", "*")])
        if path:
            self.music_var.set(path)
            self.refresh()

    def browse_resume(self):
        path = filedialog.askopenfilename(
            parent=self.root, title=RESUME_GROUP,
            filetypes=[("Projet Kdenlive", f"*{PROJECT_SUFFIX}"), ("Tous les fichiers", "*")])
        if path:
            self.resume_var.set(path)
            self.refresh()

    # ---- resume pre-fill (MD-11, D13) --------------------------------------
    def apply_resume(self):
        """Applies the resume field: on a present, valid project, pre-fill folder/music.

        The folder is derived (project_io.default_folder, SEC-6) and the music
        restored from chain_music (D12); both entries become read-only and the
        group captions gain « repris du projet ». Clearing the resume (or an
        invalid project, C-R6) makes the entries editable again and re-engages
        C-R1/C-R4.
        """
        resume = self.resume_var.get().strip()
        state = load_resume(resume) if resume else None
        self._resume_state = state
        if state is not None:
            try:
                folder = project_io.default_folder(state)
            except project_io.ProjectLoadError:
                folder = ""  # L11: the derived folder is missing or unreadable
            self.folder_var.set(folder)
            self.music_var.set(state.music_path)
            self.folder_entry.state(["readonly"])
            self.music_entry.state(["readonly"])
            self.folder_group.configure(text=f"{FOLDER_GROUP} — {RESUME_NOTE}")
            self.music_group.configure(text=f"{MUSIC_GROUP} — {RESUME_NOTE}")
            self.schedule_check()  # folder_status now classifies the derived folder
        else:
            self.folder_entry.state(["!readonly"])
            self.music_entry.state(["!readonly"])
            self.folder_group.configure(text=FOLDER_GROUP)
            self.music_group.configure(text=MUSIC_GROUP)
        self.refresh()

    # ---- folder check (never blocking the UI thread) ---------------------
    def schedule_check(self):
        """Submits the folder classification to the pool; the UI thread only polls."""
        folder = self.folder_var.get()
        self.folder_status = "checking" if folder else "unchecked"
        self._check_future = self.pool.submit(check_folder, folder)
        self._check_after = self.root.after(POLL_MS, self.poll_check)
        self.refresh()

    def poll_check(self):
        future = self._check_future
        if future is not None and future.done():
            self.folder_status = future.result()
            self._check_future = None
        self.refresh()
        if self.folder_status == "checking":
            self._check_after = self.root.after(POLL_MS, self.poll_check)

    # ---- display ------------------------------------------------------
    def current_blocker(self):
        return launch_blocker(self.folder_var.get(), self.folder_status,
                              self.music_var.get(), self.resume_var.get().strip(),
                              self.seed_mode_var.get(), self.seed_var.get())

    def refresh(self):
        """Recomputes the status wording (L*), the disabled-reason (C-R*) and the controls."""
        blocker = self.current_blocker()
        resume_active = self._resume_state is not None
        note = catalog_note(self.folder_var.get(), self._resume_state) if resume_active else ""
        if blocker is None and note:
            self.status.configure(text=note)  # L13 surfaced as text
        else:
            self.status.configure(text=state_for(blocker, self._launching, resume=resume_active))
        length_error = parse_shot_length(self.length_var.get()) is False
        self.reason.configure(text=blocker or (LENGTH_INVALID if length_error else ""))
        if blocker is None and not length_error and not self._closed:
            self.launch_button.state(["!disabled"])
        else:
            self.launch_button.state(["disabled"])
        if self.seed_mode_var.get() == SEED_MODE:
            self.seed_entry.state(["!disabled"])
        else:
            self.seed_entry.state(["disabled"])  # « Aléatoire » needs no seed entry

    # ---- actions ------------------------------------------------------
    def launch(self):
        """« Lancer »: builds the LauncherConfig from the fields; does nothing when blocked."""
        if self.current_blocker() is not None or self._closed:
            return
        shot_length = parse_shot_length(self.length_var.get())
        if shot_length is False:
            self.refresh()
            return
        self._launching = True
        resume = self.resume_var.get().strip()
        if load_resume(resume) is not None:
            # MD-11: no path entered — folder=None reaches the resume-first
            # prologue (derivation SEC-6); the music is restored from chain_music.
            folder, music = None, None
        else:
            folder, music = self.folder_var.get().strip(), self.music_var.get().strip()
        self.result = LauncherConfig(
            shot_length=shot_length,
            folder=folder,
            music=music,
            resume=resume or None,
            seed=(parse_seed(self.seed_var.get())
                  if self.seed_mode_var.get() == SEED_MODE else None),
            preview=bool(self.preview_var.get()),
        )
        self.refresh()
        self.close()

    def cancel(self):
        """« Annuler » (also Escape / window close): no result, nothing written."""
        self.status.configure(text=L9)
        self.result = None
        self.close()

    def about(self):
        """« À propos » (MD-25): shows the version read from the VERSION file."""
        import auto_beat  # lazy: importing the launcher never pulls in the pipeline
        messagebox.showinfo(ABOUT_TITLE,
                            f"montage_beat\nVersion : {auto_beat.read_version()}",
                            parent=self.root)

    def close(self):
        """Safe teardown: pending polling cancelled, pool shut down, then the window."""
        if self._closed:
            return
        self._closed = True
        if self._check_after is not None:
            try:
                self.root.after_cancel(self._check_after)
            except tk.TclError:
                pass  # the window is already gone
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()


def show_launcher(defaults=None):
    """Opens the « Lancer un montage » window and blocks until « Lancer » or « Annuler ».

    Args:
        defaults: optional LauncherConfig used to pre-fill the fields
            (preview checked by default when omitted).

    Returns:
        The LauncherConfig chosen with « Lancer », or None when cancelled
        (« Annuler », Escape or window close — nothing is written in that case).
    """
    root = tk.Tk()
    window = LauncherWindow(root, defaults)
    try:
        root.mainloop()
    finally:
        window.close()  # also on Ctrl+C: futures cancelled before the window goes away
    return window.result
