"""Read-only progress window « Préparation du montage », shown before the preview.

Uses tkinter (standard library), loaded lazily by the `auto_beat` script so that
importing that script never imports tkinter. The window is driven by the caller's
thread: `pump()` processes pending events and never blocks, so the caller calls
it between its own steps. The only action is « Annuler » (button, Escape, Enter
or closing the window), which raises the `cancelled` flag; the caller decides
when to stop. Every state is conveyed by French text, never by color alone.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

WINDOW_TITLE = "Préparation du montage"
INTRO = "Le montage se prépare : la fenêtre d'aperçu s'ouvrira automatiquement."
CANCEL = "Annuler"
CANCELLING = "Annulation en cours — fin de l'analyse en cours…"
STEP_COUNT = 4
WINDOW_WIDTH = 480
MAX_LABEL_CHARS = 60
PADDING = 12


def display_available() -> bool:
    """Returns True when tkinter can open a window (a display is present)."""
    try:
        root = tk.Tk()
    except tk.TclError:
        return False
    root.destroy()
    return True


def shorten_middle(text: str, limit: int = MAX_LABEL_CHARS) -> str:
    """Shortens `text` to at most `limit` characters by eliding its middle with « … »."""
    if len(text) <= limit:
        return text
    keep = limit - 1
    head = (keep + 1) // 2
    return text[:head] + "…" + text[len(text) - (keep - head):]


def step_text(step: int, label: str) -> str:
    """Returns the step line « Étape k/4 — label », long file names shortened in the middle."""
    return f"Étape {step}/{STEP_COUNT} — {shorten_middle(label)}"


def counter_text(done: int, total: int) -> str:
    """Returns the video counter « n sur m vidéos analysées »."""
    return f"{done} sur {total} vidéos analysées"


class ProgressWindow:
    """Non-modal progress window driven by the caller through `pump()`.

    Attributes:
        cancelled: True once the user asked to cancel (or the window was destroyed).
    """

    def __init__(self) -> None:
        """Opens the window centred on screen.

        Raises:
            tkinter.TclError: when no display is available (callers check
                `display_available()` first).
        """
        self.cancelled = False
        self._closed = False
        self._step = 0
        self.root = tk.Tk()
        self.root.title(WINDOW_TITLE)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.cancel)
        self.root.bind("<Escape>", self.cancel)
        self.root.bind("<Return>", self.cancel)
        self.step_var = tk.StringVar(value="")
        self.counter_var = tk.StringVar(value="")
        self.bar_value = tk.DoubleVar(value=0.0)
        self._build()
        self._center()
        self.pump()

    def _build(self) -> None:
        """Creates the widgets; the bar and counter stay hidden outside the video step."""
        frame = ttk.Frame(self.root, padding=PADDING)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=INTRO, wraplength=WINDOW_WIDTH - 2 * PADDING,
                  justify="left").pack(anchor="w")
        ttk.Label(frame, textvariable=self.step_var, justify="left").pack(anchor="w", pady=(PADDING, 0))
        self.bar = ttk.Progressbar(frame, orient="horizontal", mode="determinate",
                                   maximum=1.0, variable=self.bar_value)
        self.counter = ttk.Label(frame, textvariable=self.counter_var)
        self.cancel_button = ttk.Button(frame, text=CANCEL, command=self.cancel, takefocus=True)
        self.cancel_button.pack(anchor="e", pady=(PADDING, 0), side="bottom")
        self.cancel_button.focus_set()

    def _center(self) -> None:
        """Fixes the width and centres the window on the screen."""
        self.root.update_idletasks()
        height = self.root.winfo_reqheight()
        x = (self.root.winfo_screenwidth() - WINDOW_WIDTH) // 2
        y = (self.root.winfo_screenheight() - height) // 2
        self.root.geometry(f"{WINDOW_WIDTH}x{height}+{max(x, 0)}+{max(y, 0)}")

    def _hide_progress(self) -> None:
        """Hides the bar and the counter."""
        self.bar.pack_forget()
        self.counter.pack_forget()

    def set_stage(self, label: str) -> None:
        """Starts the next step (« Étape k/4 — label ») and hides the bar and counter."""
        if self._closed:
            return
        self._step = min(self._step + 1, STEP_COUNT)
        self.step_var.set(step_text(self._step, label))
        self._hide_progress()
        self.pump()

    def set_progress(self, done: int, total: int, detail: str = "") -> None:
        """Shows the bar and « done sur total vidéos analysées »; hidden when `total` is 0.

        Args:
            done: videos analysed so far (clamped to `total`).
            total: videos to analyse.
            detail: optional file name shown on the step line, shortened in the middle.
        """
        if self._closed:
            return
        if total <= 0:
            self._hide_progress()
            self.pump()
            return
        done = max(0, min(done, total))
        self.bar_value.set(done / total)
        self.counter_var.set(counter_text(done, total))
        if detail:
            self.step_var.set(step_text(max(self._step, 1), detail))
        self.bar.pack(fill="x", pady=(PADDING, 0), before=self.cancel_button)
        self.counter.pack(anchor="w", before=self.cancel_button)
        # the window grows with them, so that « Annuler » is never pushed out
        self.root.update_idletasks()
        self.root.geometry(f"{WINDOW_WIDTH}x{self.root.winfo_reqheight()}")
        self.pump()

    def cancel(self, _event: object = None) -> None:
        """Requests cancellation; idempotent. The caller stops at its next check."""
        if self.cancelled:
            return
        self.cancelled = True
        if self._closed:
            return
        try:
            self.cancel_button.configure(text=CANCELLING, state="disabled")
        except tk.TclError:
            self._closed = True

    def pump(self) -> None:
        """Processes pending events without blocking; a destroyed window counts as cancel."""
        if self._closed:
            return
        try:
            self.root.update()
        except tk.TclError:
            self.cancelled = True
            self._closed = True

    def close(self) -> None:
        """Destroys the window; calling it again, or after a failure, does nothing."""
        if self._closed:
            return
        self._closed = True
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def open_progress() -> ProgressWindow | None:
    """Returns a new ProgressWindow, or None when no display is available."""
    if not display_available():
        return None
    try:
        return ProgressWindow()
    except tk.TclError:
        return None
