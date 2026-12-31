"""Tests of preview_ui.py that need no display (pure helpers, mocked tkinter)."""
import importlib
import os
import subprocess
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

import preview_ui  # noqa: E402


@pytest.mark.parametrize("seconds, expected", [
    (0, "00:00.0"), (5.5, "00:05.5"), (61.5, "01:01.5"), (-3, "00:00.0"), (600, "10:00.0"),
])
def test_format_time(seconds, expected):
    assert preview_ui.format_time(seconds) == expected


def test_display_available_false_on_tclerror():
    with mock.patch.object(preview_ui.tk, "Tk", side_effect=preview_ui.tk.TclError("no display")):
        assert preview_ui.display_available() is False


def test_display_available_true_and_destroys_root():
    root = mock.MagicMock()
    with mock.patch.object(preview_ui.tk, "Tk", return_value=root):
        assert preview_ui.display_available() is True
    root.destroy.assert_called_once()


def test_extract_thumbnail_success(tmp_path):
    out = tmp_path / "t.png"
    out.write_bytes(b"png")
    with mock.patch.object(preview_ui.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0)) as run:
        assert preview_ui.extract_thumbnail("ffmpeg", "v.mp4", 1.5, str(out)) is True
    cmd = run.call_args.args[0]
    assert cmd[0] == "ffmpeg" and "1.500" in cmd and "v.mp4" in cmd
    assert run.call_args.kwargs["timeout"] == preview_ui.THUMBNAIL_TIMEOUT


def test_extract_thumbnail_failure_codes(tmp_path):
    out = tmp_path / "missing.png"
    with mock.patch.object(preview_ui.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 1)):
        assert preview_ui.extract_thumbnail("ffmpeg", "v.mp4", 0, str(out)) is False
    with mock.patch.object(preview_ui.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0)):
        assert preview_ui.extract_thumbnail("ffmpeg", "v.mp4", 0, str(out)) is False


@pytest.mark.parametrize("error", [OSError("no ffmpeg"), subprocess.TimeoutExpired("ffmpeg", 1)])
def test_extract_thumbnail_errors(tmp_path, error):
    with mock.patch.object(preview_ui.subprocess, "run", side_effect=error):
        assert preview_ui.extract_thumbnail("ffmpeg", "v.mp4", 0, str(tmp_path / "x.png")) is False


def test_show_preview_returns_result_and_cleans_thumbnails():
    seen = {}
    window = mock.MagicMock(result=[(0, 1.0), None])

    def make_window(root, *args):
        seen["dir"] = args[-1]
        assert os.path.isdir(seen["dir"])
        return window

    with mock.patch.object(preview_ui.tk, "Tk", return_value=mock.MagicMock()), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=make_window):
        result = preview_ui.show_preview([], [0, 1, 2], [], "m.mp3", [(0, 1.0), (0, 2.0)],
                                         None, None, "ffmpeg")
    assert result == [(0, 1.0), None]
    assert not os.path.exists(seen["dir"])


def test_show_preview_cleans_up_on_error():
    seen = {}

    def boom(root, *args):
        seen["dir"] = args[-1]
        raise RuntimeError("x")

    with mock.patch.object(preview_ui.tk, "Tk", return_value=mock.MagicMock()), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=boom):
        with pytest.raises(RuntimeError):
            preview_ui.show_preview([], [0, 1], [], "m.mp3", [(0, 0.0)], None, None, "ffmpeg")
    assert not os.path.exists(seen["dir"])
