"""Tests of progress_ui.py that need no display (mocked tkinter)."""
import os
import sys
from unittest import mock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    import tkinter  # noqa: F401
except ImportError:  # headless interpreter without tkinter: stub it, tests mock the GUI anyway
    _tk = mock.MagicMock()
    _tk.TclError = type("TclError", (Exception,), {})
    sys.modules["tkinter"] = _tk
    sys.modules["tkinter.ttk"] = _tk.ttk

import progress_ui  # noqa: E402


class FakeVar:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class TclError(Exception):
    pass


@pytest.fixture
def env():
    """Patches tk/ttk in progress_ui; yields (window, tk_mock, ttk_mock, root)."""
    tk_mock, ttk_mock, root = mock.MagicMock(), mock.MagicMock(), mock.MagicMock()
    tk_mock.TclError = TclError
    tk_mock.Tk.return_value = root
    tk_mock.StringVar.side_effect = lambda value="": FakeVar(value)
    tk_mock.DoubleVar.side_effect = lambda value=0.0: FakeVar(value)
    ttk_mock.Button.side_effect = lambda *a, **k: mock.MagicMock(name="button")
    root.winfo_screenwidth.return_value = 1920
    root.winfo_screenheight.return_value = 1080
    root.winfo_reqheight.return_value = 200
    with mock.patch.object(progress_ui, "tk", tk_mock), mock.patch.object(progress_ui, "ttk", ttk_mock):
        window = progress_ui.ProgressWindow()
        yield window, tk_mock, ttk_mock, root


def test_title_fixed_size_and_centred(env):
    _, _, _, root = env
    root.title.assert_called_with("Préparation du montage")
    root.resizable.assert_called_with(False, False)
    root.geometry.assert_called_with("480x200+720+440")


def test_intro_sentence_exact(env):
    _, _, ttk_mock, _ = env
    texts = [c.kwargs.get("text") for c in ttk_mock.Label.call_args_list]
    assert "Le montage se prépare : la fenêtre d'aperçu s'ouvrira automatiquement." in texts


def test_single_button_with_initial_focus(env):
    window, _, ttk_mock, _ = env
    assert ttk_mock.Button.call_count == 1
    assert ttk_mock.Button.call_args.kwargs["text"] == "Annuler"
    window.cancel_button.focus_set.assert_called_once()


def test_stage_lines_count_steps_and_cap_at_four(env):
    window, *_ = env
    for label in ("a", "b", "c", "d", "e"):
        window.set_stage(label)
    assert window.step_var.get() == "Étape 4/4 — e"


def test_long_file_names_shortened_in_the_middle():
    name = "x" * 40 + "y" * 40
    short = progress_ui.shorten_middle(name)
    assert len(short) == 60 and "…" in short
    assert short.startswith("x") and short.endswith("y")
    assert progress_ui.shorten_middle("court.mp4") == "court.mp4"


def test_bar_only_in_video_step(env):
    window, *_ = env
    window.set_stage("Analyse des vidéos")
    window.bar.pack_forget.assert_called()
    window.bar.pack.assert_not_called()
    window.set_progress(2, 5, "a.mp4")
    window.bar.pack.assert_called_once()
    assert window.counter_var.get() == "2 sur 5 vidéos analysées"
    assert abs(window.bar_value.get() - 0.4) < 1e-9
    window.set_stage("Assemblage")
    assert window.bar.pack_forget.call_count >= 2


def test_zero_total_hides_bar(env):
    window, *_ = env
    window.set_progress(0, 0)
    window.bar.pack.assert_not_called()
    window.bar.pack_forget.assert_called()


def test_progress_is_clamped(env):
    window, *_ = env
    window.set_progress(9, 3)
    assert window.counter_var.get() == "3 sur 3 vidéos analysées"


@pytest.mark.parametrize("trigger", ["button", "escape", "enter", "delete"])
def test_every_cancel_path_sets_flag_and_disables(env, trigger):
    window, _, ttk_mock, root = env
    handlers = {
        "button": ttk_mock.Button.call_args.kwargs["command"],
        "escape": next(c.args[1] for c in root.bind.call_args_list if c.args[0] == "<Escape>"),
        "enter": next(c.args[1] for c in root.bind.call_args_list if c.args[0] == "<Return>"),
        "delete": next(c.args[1] for c in root.protocol.call_args_list if c.args[0] == "WM_DELETE_WINDOW"),
    }
    handlers[trigger]()
    assert window.cancelled is True
    window.cancel_button.configure.assert_called_once_with(
        text="Annulation en cours — fin de l'analyse en cours…", state="disabled")


def test_cancel_is_idempotent(env):
    window, *_ = env
    window.cancel()
    window.cancel()
    window.cancel_button.configure.assert_called_once()


def test_pump_never_blocks_uses_update(env):
    window, _, _, root = env
    root.mainloop.assert_not_called()
    window.pump()
    root.update.assert_called()


def test_tcl_error_in_pump_means_cancel(env):
    window, _, _, root = env
    root.update.side_effect = TclError("gone")
    window.pump()
    assert window.cancelled is True
    window.pump()  # no raise after the failure
    window.close()
    root.destroy.assert_not_called()


def test_close_twice_and_pump_after_close_do_not_raise(env):
    window, _, _, root = env
    window.close()
    window.close()
    window.pump()
    window.set_stage("x")
    window.set_progress(1, 2)
    window.cancel()
    root.destroy.assert_called_once()


def test_close_swallows_tcl_error(env):
    window, _, _, root = env
    root.destroy.side_effect = TclError("gone")
    window.close()


def test_no_tk_instance_without_display():
    tk_mock = mock.MagicMock()
    tk_mock.TclError = TclError
    tk_mock.Tk.side_effect = TclError("no display")
    with mock.patch.object(progress_ui, "tk", tk_mock):
        assert progress_ui.display_available() is False
        assert progress_ui.open_progress() is None


def test_module_does_not_import_auto_beat():
    assert not hasattr(progress_ui, "auto_beat")
    with open(progress_ui.__file__, encoding="utf-8") as source:
        assert "import auto_beat" not in source.read()
