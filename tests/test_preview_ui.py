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

CATALOG = [
    {"path": "/footage/clip_a.MP4", "duration": 10.0, "action": []},
    {"path": "/footage/-evil.MP4", "duration": 12.0, "action": []},
]
CUTS = [0.0, 2.0, 5.0]
SHOTS = [(0, 0.0), (1, 2.0)]


def make_window(tmp_path, ffplay="ffplay", ffmpeg="ffmpeg", shots=None, cuts=None, initial=None,
                transitions=None, regenerate=None, redraw=False):
    """Builds a PreviewWindow with tkinter/ttk and the thread pool mocked out.

    The default `regenerate` stub honours the frozen D15 signature
    (current=None, mode="all", rejected=None); every call is recorded in window.regenerate_calls.

    Unless `redraw`, the between-neighbours replacement of an excluded shot (D41) is
    switched off, so that the regenerate stub alone decides what refills a slot.
    """
    ttk_mock = mock.MagicMock()
    ttk_mock.Button.side_effect = lambda *a, **k: mock.MagicMock(name=f"button:{k.get('text')}")
    ttk_mock.Label.side_effect = lambda *a, **k: mock.MagicMock(name="label")  # one mock per call
    root = mock.MagicMock()
    root.after.side_effect = lambda ms, cb: f"after:{ms}"
    pool = mock.MagicMock()
    pool.submit.side_effect = lambda fn, *a: mock.MagicMock(name="future", done=lambda: False)
    calls = []

    def recording_regenerate(current=None, mode="all", rejected=None):
        calls.append({"current": current, "mode": mode, "rejected": rejected})
        if regenerate is not None:
            return regenerate(current, mode, rejected)
        if mode == "fill":
            return list(current) if current is not None else [(0, 0.0), (1, 2.0)]
        return [(0, 0.0), (1, 2.0)]

    with mock.patch.object(preview_ui, "tk") as tk_mock, \
         mock.patch.object(preview_ui, "ttk", ttk_mock), \
         mock.patch.object(preview_ui, "ThreadPoolExecutor", return_value=pool):
        window = preview_ui.PreviewWindow(
            root, CATALOG, cuts or CUTS, [0.0, 2.5], "music.mp3", shots or list(SHOTS),
            reroll=lambda current, i: (1, 3.0),
            regenerate=recording_regenerate,
            ffmpeg=ffmpeg, thumb_dir=str(tmp_path), ffplay=ffplay, initial=initial,
            transitions=transitions)
    window.pool = pool
    window.root = root
    window.mock_ttk = ttk_mock
    window.mock_tk = tk_mock
    window.regenerate_calls = calls
    if not redraw:
        window.alternative = lambda index: None
    return window, root, pool


def running_process():
    process = mock.MagicMock()
    process.poll.return_value = None
    process.wait.return_value = 0
    return process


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

    def make_window(root, *args, **kwargs):
        seen["dir"] = kwargs["thumb_dir"]
        seen["ffplay"] = kwargs["ffplay"]
        assert os.path.isdir(seen["dir"])
        return window

    with mock.patch.object(preview_ui.tk, "Tk", return_value=mock.MagicMock()), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=make_window):
        result = preview_ui.show_preview([], [0, 1, 2], [], "m.mp3", [(0, 1.0), (0, 2.0)],
                                         None, None, "ffmpeg", ffplay="/usr/bin/ffplay")
    assert result == [(0, 1.0), None]
    assert not os.path.exists(seen["dir"])
    assert seen["ffplay"] == "/usr/bin/ffplay"
    window.close.assert_called_once()


def test_show_preview_cleans_up_on_error():
    seen = {}

    def boom(root, *args, **kwargs):
        seen["dir"] = kwargs["thumb_dir"]
        raise RuntimeError("x")

    with mock.patch.object(preview_ui.tk, "Tk", return_value=mock.MagicMock()), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=boom):
        with pytest.raises(RuntimeError):
            preview_ui.show_preview([], [0, 1], [], "m.mp3", [(0, 0.0)], None, None, "ffmpeg")
    assert not os.path.exists(seen["dir"])


def test_ctrl_c_during_preview_stops_players_and_removes_temp_dir():
    seen = {}
    root = mock.MagicMock()
    root.mainloop.side_effect = KeyboardInterrupt
    window = mock.MagicMock()

    def make_window(*args, **kwargs):
        seen["dir"] = kwargs["thumb_dir"]
        return window

    with mock.patch.object(preview_ui.tk, "Tk", return_value=root), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=make_window):
        with pytest.raises(KeyboardInterrupt):
            preview_ui.show_preview([], [0, 1], [], "m.mp3", [(0, 0.0)], None, None, "ffmpeg")
    assert not os.path.exists(seen["dir"])  # no orphan montage_beat_preview_* dir
    window.close.assert_called_once()        # players stopped before the rmtree


# ---- AC-P2-1: ffplay command shape ------------------------------------

def test_playback_command_shape():
    cmd = preview_ui.playback_command("/usr/bin/ffplay", "/footage/-evil.MP4", 2.0, 3.0)
    assert cmd[0] == "/usr/bin/ffplay"
    assert "-autoexit" in cmd
    assert cmd[cmd.index("-ss") + 1] == "2.000"
    assert cmd[cmd.index("-t") + 1] == "3.000"
    # the crafted filename stays the -i value, not an option
    assert cmd[cmd.index("-i") + 1] == "/footage/-evil.MP4"
    assert cmd[cmd.index("-protocol_whitelist") + 1] == "file,pipe"
    # SEC-3 (B-1): the whitelist immediately precedes -i
    assert cmd[cmd.index("-i") - 2:cmd.index("-i")] == ["-protocol_whitelist", "file,pipe"]
    assert isinstance(cmd, list)


def test_toggle_play_uses_ffplay_list_argv_no_shell(tmp_path):
    window, root, _ = make_window(tmp_path)
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        popen.return_value = running_process()
        window.toggle_play(0)
        args, kwargs = popen.call_args
        assert isinstance(args[0], list)
        assert args[0] == ["ffplay", "-autoexit", "-ss", "0.000", "-t", "2.000",
                            "-protocol_whitelist", "file,pipe", "-i", "/footage/clip_a.MP4"]
        assert not kwargs.get("shell", False)
    assert window.playing == 0
    window.cards[0]["play"].configure.assert_called_with(text="Arrêter")


def test_play_button_plays_every_card_including_excluded(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.exclude(1)  # excluded card stays playable
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        popen.return_value = running_process()
        window.toggle_play(1)
        cmd = popen.call_args.args[0]
        assert cmd[cmd.index("-i") + 1] == "/footage/-evil.MP4"
    assert window.playing == 1


def test_single_playback_at_a_time_and_toggle_stops(tmp_path):
    window, _, _ = make_window(tmp_path)
    first = running_process()
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        popen.return_value = first
        window.toggle_play(0)
        window.toggle_play(1)  # stop-on-new-play
        first.terminate.assert_called_once()
        assert window.playing == 1
        window.toggle_play(1)  # « Arrêter » on the playing card
        assert window.playing is None
        window.cards[1]["play"].configure.assert_called_with(text="Lire")


def test_natural_end_of_excerpt_restores_lire_label(tmp_path):
    window, _, _ = make_window(tmp_path)
    process = running_process()
    process.poll.return_value = 0  # ffplay exited on its own (-autoexit)
    window.players[0] = process
    window.playing = 0
    window.poll_playback()
    assert window.playing is None
    window.cards[0]["play"].configure.assert_called_with(text="Lire")


def test_state_change_on_playing_card_stops_playback(tmp_path):
    window, _, _ = make_window(tmp_path)
    process = running_process()
    window.players[0] = process
    window.playing = 0
    window.exclude(0)
    process.terminate.assert_called_once()
    assert window.playing is None
    assert window.kept[0] is False
    window.players[1] = process
    window.playing = 1
    window.keep(1)
    process.terminate.assert_called()
    assert window.playing is None


def test_replace_and_regenerate_all_stop_playback(tmp_path):
    window, _, _ = make_window(tmp_path)
    process = running_process()
    window.players[0] = process
    window.playing = 0
    window.replace(0)
    process.terminate.assert_called_once()
    assert window.playing is None
    window.players[1] = process
    window.playing = 1
    window.regenerate_all()  # first click: confirm mode only
    assert window._confirming is True
    window.regenerate_all()  # second click within 5 s: executes
    process.terminate.assert_called()
    assert window.playing is None


# ---- AC-P2-2: fallback and unavailable player --------------------------

def test_fallback_cuts_temp_mp4_and_uses_os_opener(tmp_path):
    with mock.patch.object(preview_ui.shutil, "which",
                           side_effect=lambda name: None if name == "ffplay" else "/usr/bin/xdg-open"):
        window, _, _ = make_window(tmp_path, ffplay=None)
        assert window.play_available is True
        handle = running_process()
        with mock.patch.object(preview_ui, "write_excerpt", return_value=True) as cut, \
             mock.patch.object(preview_ui, "open_with_system", return_value=handle) as opener, \
             mock.patch.object(preview_ui.subprocess, "Popen") as popen:
            window.toggle_play(0)
            popen.assert_not_called()  # no direct ffplay
        cut_args = cut.call_args.args
        assert cut_args[0] == "ffmpeg"
        assert cut_args[1] == "/footage/clip_a.MP4"
        assert cut_args[2] == 0.0 and cut_args[3] == 2.0
        excerpt = cut_args[4]
        assert os.path.dirname(excerpt) == str(tmp_path)
        assert excerpt.endswith(".mp4")
        opener.assert_called_once_with(excerpt)
        assert window.playing == 0


def test_play_button_disabled_with_french_note_when_no_player(tmp_path):
    with mock.patch.object(preview_ui.shutil, "which", return_value=None), \
         mock.patch.object(preview_ui.sys, "platform", "linux"):
        window, _, _ = make_window(tmp_path, ffplay=None)
        assert window.play_available is False
        play = window.cards[0]["play"]
        play.state.assert_called_once_with(["disabled"])
        assert play is window.tab_order[3]  # Garder → Exclure → Remplacer → Lire (D5)
        # the disabled state is conveyed by its text, not by color alone (F2)
        texts = [c.kwargs.get("text") for c in window.mock_ttk.Button.call_args_list]
        assert preview_ui.PLAYER_UNAVAILABLE in texts


def test_resolve_ffplay_falls_back_to_path(tmp_path):
    with mock.patch.object(preview_ui.shutil, "which", return_value="/usr/bin/ffplay") as which:
        assert preview_ui.resolve_ffplay(None) == "/usr/bin/ffplay"
        which.assert_called_with("ffplay")
    assert preview_ui.resolve_ffplay("/opt/ffplay") == "/opt/ffplay"


# ---- AC-P2-3: non-blocking thumbnails ---------------------------------

def test_load_thumbnails_returns_without_blocking(tmp_path):
    window, root, pool = make_window(tmp_path)
    pending = mock.MagicMock()
    pending.done.return_value = False
    pool.submit.side_effect = None
    pool.submit.return_value = pending
    scheduled = []
    root.after.side_effect = lambda ms, cb: scheduled.append(cb) or "id"
    window.load_thumbnails([0, 1])
    pending.result.assert_not_called()  # no synchronous .result() on the UI thread
    assert scheduled  # polling was scheduled via root.after
    # drive the polling: jobs finish, thumbnails appear
    pending.done.return_value = True
    pending.result.return_value = True
    window.read_image = mock.MagicMock(return_value="img")
    for callback in list(scheduled):
        callback()
    assert window.images[0] == "img" and window.images[1] == "img"
    assert not window.pending_thumbnails


def test_stale_generation_thumbnails_are_ignored(tmp_path):
    window, root, pool = make_window(tmp_path)
    future = mock.MagicMock()
    future.done.return_value = True
    future.result.return_value = True
    pool.submit.side_effect = None
    pool.submit.return_value = future
    window.read_image = mock.MagicMock(return_value="img")
    window.load_thumbnails([0])
    generation = window.generation
    window.generation += 1  # a newer redraw happened meanwhile
    window.poll_thumbnails(generation)
    assert window.images[0] is None  # stale generation did not touch the UI


# ---- AC-P2-4: safe teardown --------------------------------------------

def test_close_terminates_players_and_shuts_down_with_cancel_futures(tmp_path):
    window, root, pool = make_window(tmp_path)
    process = running_process()
    window.players[0] = process
    window.playing = 0
    window.close()
    process.terminate.assert_called_once()
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    root.destroy.assert_called_once()
    assert window.playing is None
    window.close()  # idempotent
    root.destroy.assert_called_once()


def test_terminate_process_kills_on_ignored_terminate():
    process = mock.MagicMock()
    process.poll.return_value = None
    process.wait.side_effect = [subprocess.TimeoutExpired("ffplay", 2), 0]
    preview_ui.terminate_process(process)
    process.terminate.assert_called_once()
    process.kill.assert_called_once()


def test_confirm_and_cancel_close_safely(tmp_path):
    window, root, pool = make_window(tmp_path)
    window.confirm()
    assert window.result == [(0, 0.0, 2.0), (1, 2.0, 3.0)]  # D4: (idx, start, duration)
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    window2, root2, _ = make_window(tmp_path)
    window2.cancel()
    assert window2.result is None
    root2.destroy.assert_called_once()


# ---- card census / tab order (C1, G1, G2) ----------------------------

def test_card_dict_census_and_authored_tab_order(tmp_path):
    window, _, _ = make_window(tmp_path)
    for card in window.cards:
        assert set(card) == {"frame", "thumbnail", "info", "status", "play", "keep",
                             "exclude", "replace", "minus", "duration", "plus",
                             "before", "after", "left", "right"}
    # D5/D18 authored tab order, 9 stops per card:
    # Garder → Exclure → Remplacer → Lire → − → durée → + → Avant → Après
    assert window.tab_order[:9] == [window.cards[0]["keep"], window.cards[0]["exclude"],
                                     window.cards[0]["replace"], window.cards[0]["play"],
                                     window.cards[0]["minus"], window.cards[0]["duration"],
                                     window.cards[0]["plus"], window.cards[0]["before"],
                                     window.cards[0]["after"]]
    # durations are single-sourced: the timeline reads the same list as the info line
    assert window.durations == [2.0, 3.0]


# ---- AC-P3-1: per-shot duration controls (allonger/réduire) -------------

def test_resize_clamps_to_bounds_and_disables_buttons(tmp_path):
    window, _, _ = make_window(tmp_path)
    assert window.durations == [2.0, 3.0]
    window.lengthen(0)  # already at the slot max (next shot kept): capped, no change
    assert window.durations[0] == 2.0
    window.cards[0]["plus"].state.assert_called_with(["disabled"])
    for _ in range(4):
        window.shrink(0)
    assert window.durations[0] == 0.5  # 0.5 s minimum
    window.shrink(0)  # capped at the minimum
    assert window.durations[0] == 0.5
    window.cards[0]["minus"].state.assert_called_with(["disabled"])
    window.cards[0]["plus"].state.assert_called_with(["!disabled"])
    # the disabled state is conveyed by text, not by color alone (F2)
    text = window.cards[0]["duration"].configure.call_args.kwargs["text"]
    assert "0.5 s" in text and "(min)" in text


def test_resize_disabled_and_marked_by_text_when_excluded(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.exclude(0)
    window.cards[0]["minus"].state.assert_called_with(["disabled"])
    window.cards[0]["plus"].state.assert_called_with(["disabled"])
    text = window.cards[0]["duration"].configure.call_args.kwargs["text"]
    assert "(exclu)" in text
    window.shrink(0)  # excluded shots are not resizable
    assert window.durations[0] == 2.0


def test_keep_after_exclude_resets_override_to_cut_interval(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.shrink(0)
    assert window.durations[0] == 1.5
    window.exclude(0)
    window.keep(0)
    assert window.durations[0] == 2.0  # back to the cut interval (D2)


def test_regenerate_all_resets_all_overrides(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.shrink(0)
    window.shrink(1)
    window.regenerate_all()  # confirm mode: first click arms, second executes
    window.regenerate_all()
    assert window.durations == [2.0, 3.0]


def test_replace_reclamps_duration_against_new_source(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.exclude(1)                 # shot 0 may then fill both slots: max 5.0 s
    window.resize(0, 10.0)           # capped at 5.0 s
    assert window.durations[0] == 5.0
    window.reroll = lambda current, i: (0, 9.0)  # new source: only 0.5 s left in it
    window.replace(0)
    assert window.durations[0] == 0.5  # re-clamped against the new source (D2)


def test_resize_on_playing_card_stops_playback(tmp_path):
    window, _, _ = make_window(tmp_path)
    process = running_process()
    window.players[0] = process
    window.playing = 0
    window.shrink(0)
    process.terminate.assert_called_once()
    assert window.playing is None


def test_timeline_width_and_summary_follow_override(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.shrink(0)  # 2.0 -> 1.5 s
    scale = (preview_ui.TIMELINE_WIDTH - 2) / 5.0
    rects = [c.args for c in window.timeline.create_rectangle.call_args_list]
    last_first_shot = [r for r in rects if r[0] == 0][-1]  # the latest redraw
    assert abs(last_first_shot[2] - 1.5 * scale) < 1e-9  # right edge follows the override
    text = window.summary.configure.call_args.kwargs["text"]
    assert "2 plan(s) gardé(s) sur 2" in text and "4.5 s" in text  # kept total: 1.5 + 3.0


def test_playback_uses_current_effective_duration(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.shrink(0)  # 2.0 -> 1.5 s
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        popen.return_value = running_process()
        window.toggle_play(0)
        cmd = popen.call_args.args[0]
        assert cmd[cmd.index("-t") + 1] == "1.500"  # -t composes with the override


def test_confirm_returns_idx_start_duration_per_kept_shot(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.shrink(0)   # 2.0 -> 1.5 s
    window.exclude(1)
    window.confirm()
    assert window.result == [(0, 0.0, 1.5), None]  # D4 contract


# ---- P4-preview-resume: a resumed project renders pre-filled (D12, F8) ----

CUTS3 = [0.0, 2.0, 5.0, 8.0]                       # three slots
RESUMED = [(0, 0.0, 1.5), None, (1, 2.0)]         # override, excluded empty slot, default


def test_resumed_state_renders_prefilled(tmp_path):
    window, _, pool = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    assert window.shots == [(0, 0.0), None, (1, 2.0)]
    assert window.kept == [True, False, True]
    assert window.durations == [1.5, 3.0, 3.0]    # override kept, slots from the cuts
    # cards show the resumed status and the empty slot has an info line
    assert window.cards[0]["status"].configure.call_args.kwargs["text"] == preview_ui.KEPT
    assert window.cards[1]["status"].configure.call_args.kwargs["text"] == preview_ui.EXCLUDED
    assert "aucun rush" in window.cards[1]["info"].configure.call_args.kwargs["text"]
    summary = window.summary.configure.call_args.kwargs["text"]
    assert "2 plan(s) gardé(s) sur 3" in summary and "4.5 s" in summary  # 1.5 + 3.0 kept
    assert pool.submit.call_count == 2            # no thumbnail job for the empty slot


def test_resumed_confirm_returns_d4_contract(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    window.confirm()
    assert window.result == [(0, 0.0, 1.5), None, (1, 2.0, 3.0)]  # 3-tuples / None (D4)


def test_resumed_cancel_still_returns_none(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    window.cancel()
    assert window.result is None


def test_empty_resumed_slot_play_is_disabled_and_a_noop(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    assert mock.call(["disabled"]) in window.cards[1]["play"].state.call_args_list
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        window.toggle_play(1)
        popen.assert_not_called()
    assert window.playing is None
    # excluded slots with a real shot stay playable (unchanged behavior)
    window.exclude(0)
    with mock.patch.object(preview_ui.subprocess, "Popen") as popen:
        popen.return_value = running_process()
        window.toggle_play(0)
        assert window.playing == 0


def test_keep_on_empty_resumed_slot_rerolls_then_keeps(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    window.keep(1)  # the reroll stub returns (1, 3.0)
    assert window.shots[1] == (1, 3.0)
    assert window.kept[1] is True
    assert window.durations[1] == 3.0            # back to the cut interval (D2)
    assert mock.call(["!disabled"]) in window.cards[1]["play"].state.call_args_list
    window.confirm()
    assert window.result == [(0, 0.0, 1.5), (1, 3.0, 3.0), (1, 2.0, 3.0)]


def test_resumed_override_still_resizes_within_bounds(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    window.shrink(0)   # 1.5 -> 1.0 s, the resumed override is editable
    assert window.durations[0] == 1.0
    window.shrink(1)   # excluded empty slot: not resizable
    assert window.durations[1] == 3.0
    window.confirm()
    assert window.result == [(0, 0.0, 1.0), None, (1, 2.0, 3.0)]


def test_initial_kwarg_threads_through_show_preview_to_window():
    seen = {}
    window = mock.MagicMock(result=[(0, 0.0, 1.5), None])

    def make_win(root, *args, **kwargs):
        seen["initial"] = kwargs.get("initial")
        return window

    with mock.patch.object(preview_ui.tk, "Tk", return_value=mock.MagicMock()), \
         mock.patch.object(preview_ui, "PreviewWindow", side_effect=make_win):
        result = preview_ui.show_preview([], [0, 1, 2], [], "m.mp3", [(0, 1.0), (0, 2.0)],
                                         None, None, "ffmpeg",
                                         initial=[(0, 1.0, 1.5), None])
    assert result == [(0, 0.0, 1.5), None]
    assert seen["initial"] == [(0, 1.0, 1.5), None]


def test_initial_state_must_align_with_shots(tmp_path):
    with pytest.raises(ValueError, match="one entry per shot"):
        make_window(tmp_path, shots=list(SHOTS), initial=[(0, 0.0)])


# ---- P5-1: keep-all default, fill never fires on open (D15, AC-UX-fill) ----

def test_fresh_preview_opens_all_kept_and_fill_never_fires_on_open(tmp_path):
    window, _, _ = make_window(tmp_path)
    assert window.kept == [True, True]        # D15: every shot kept by default
    assert window.regenerate_calls == []      # AC-UX-fill: 0 regenerate calls on open


def test_resumed_preview_opens_verbatim_and_fill_never_fires_on_open(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    assert window.kept == [True, False, True]  # restored state, verbatim
    assert window.regenerate_calls == []       # AC-UX-fill


# ---- P5-2/P5-4: auto-fill draws only the excluded slots, exact state strings ----

def test_exclude_triggers_fill_that_draws_only_the_excluded_slot(tmp_path):
    def regen(current=None, mode="all", rejected=None):
        if mode == "fill":
            assert current == [None, (1, 2.0)]   # only the excluded slot is None
            return [(0, 0.5), (1, 2.0)]           # the hole is filled with a new draw
        return [(0, 0.0), (1, 2.0)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    window.shrink(1)          # kept override on slot 1: 3.0 -> 2.5 s
    window.exclude(0)         # in-session Exclure -> auto-fill (F9)
    assert [c["mode"] for c in window.regenerate_calls] == ["fill"]
    assert window.kept == [True, True]
    assert window.shots[0] == (0, 0.5)   # newly filled slot
    assert window.durations[0] == 2.0    # fresh draw: back to the cut interval
    assert window.durations[1] == 2.5    # kept override untouched (D4)
    text = window.fill_status.configure.call_args.kwargs["text"]
    assert text == "Plan 1 exclu : remplacé par clip_a.MP4 (entrée 00:00.5)."


def test_fill_replaced_reports_exact_string(tmp_path):
    def regen(current=None, mode="all", rejected=None):
        if mode == "fill":
            return [(0, 0.5), (1, 2.0)]  # fills the hole: coverage reaches the song
        return [(0, 0.0), (1, 2.0)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    window.exclude(0)
    assert window.kept == [True, True]
    text = window.fill_status.configure.call_args.kwargs["text"]
    assert text == "Plan 1 exclu : remplacé par clip_a.MP4 (entrée 00:00.5)."


# ---- P5-3: newly filled shots are excludable, re-excluding re-enters the fill ----

def test_newly_filled_shots_are_excludable_and_reexclude_reenters_fill(tmp_path):
    draws = iter([[(0, 0.5), (1, 2.0)], [(1, 1.0), (1, 2.0)]])

    def regen(current=None, mode="all", rejected=None):
        if mode == "fill":
            return next(draws)
        return [(0, 0.0), (1, 2.0)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    window.exclude(0)
    assert window.kept == [True, True] and window.shots[0] == (0, 0.5)
    window.exclude(0)  # re-excluding the filled shot re-enters the fill loop
    assert window.shots[0] == (1, 1.0)
    assert window.kept[0] is True
    assert [c["mode"] for c in window.regenerate_calls] == ["fill", "fill"]


# ---- P5-5: no over-fill, no false « Trou restant » when the song is already covered ----

def test_no_overfill_and_no_false_trou_restant_when_song_already_covered(tmp_path):
    # the override spans both first slots: kept coverage (5.0 + 3.0) == song (8.0) with a hole
    state = [(0, 0.0, 5.0), None, (1, 2.0)]
    window, _, _ = make_window(tmp_path, shots=list(state), cuts=CUTS3)
    assert window.kept_coverage() >= CUTS3[-1] - 1e-9
    window.exclude(1)  # already excluded: coverage still spans the whole song
    assert window.regenerate_calls == []  # draw count 0: regenerate never called
    texts = [c.kwargs.get("text") for c in window.fill_status.configure.call_args_list]
    assert not any(t and "Trou restant" in t for t in texts)


def test_exclusion_messages_exact_text_for_each_outcome(tmp_path):
    # nothing else fits: the default stub fills nothing
    window, _, _ = make_window(tmp_path)
    window.exclude(0)
    assert window.fill_status.configure.call_args.kwargs["text"] == (
        "Plan 1 exclu : aucun autre plan disponible pour cet emplacement. "
        "Trou restant : 2.0 s — ajoutez des rushs ou gardez des plans plus longs.")
    # song already covered: zero regenerate call
    state = [(0, 0.0, 5.0), None, (1, 2.0)]
    window, _, _ = make_window(tmp_path, shots=list(state), cuts=CUTS3)
    window.exclude(1)
    assert window.regenerate_calls == []
    assert window.fill_status.configure.call_args.kwargs["text"] == (
        "Plan 2 exclu : la sélection couvre déjà toute la chanson (8.0 s), aucun remplacement nécessaire.")


def test_refresh_all_clears_a_stale_exclusion_message(tmp_path):
    window, _, _ = make_window(tmp_path, regenerate=lambda c, m, r: [(0, 0.5), (1, 2.0)])
    window.exclude(0)
    window.fill_status.cget.return_value = window.fill_status.configure.call_args.kwargs["text"]
    window.refresh_all()
    assert window.fill_status.configure.call_args.kwargs["text"] == ""


def test_status_line_is_full_width_above_the_action_bar_and_wraps(tmp_path):
    window, root, _ = make_window(tmp_path)
    status_call = next(c for c in window.mock_ttk.Label.call_args_list if c.kwargs.get("anchor") == "w")
    assert status_call.kwargs["anchor"] == "w" and status_call.kwargs["justify"] == "left"
    assert status_call.args == (root,)  # the parent is the window, not the action bar
    window.fill_status.pack.assert_called_once_with(side="bottom", fill="x", padx=6)
    assert window.fill_status not in window.tab_order  # non-focusable: Tab order unchanged
    window.on_window_resize(mock.Mock(width=1000))
    assert window.fill_status.configure.call_args.kwargs == {"wraplength": 976}
    window.on_window_resize(mock.Mock(width=100))
    assert window.fill_status.configure.call_args.kwargs == {"wraplength": 240}


# ---- P2-exclusion-ui: the excluded excerpts are never drawn again ----

def test_exclusion_single_candidate_stays_excluded(tmp_path):
    """AC-01b: a fill callback that honours `rejected` (as the real fill_shots does)
    cannot hand the excluded excerpt back, so the slot stays excluded."""
    def regen(current=None, mode="all", rejected=None):
        if mode != "fill":
            return [(0, 0.0), (1, 2.0)]
        return [slot if slot is not None or (0, 0.0) in rejected[i] else (0, 0.0)
                for i, slot in enumerate(current)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    window.exclude(0)
    assert window.kept[0] is False and window.shots[0] == (0, 0.0)  # the fill left the slot excluded


def test_exclude_records_shot_and_drawn_start_and_forwards_rejected(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.drawn[0] = 0.5  # the shot was moved after its draw
    window.shots[0] = (0, 1.0)
    window.exclude(0)
    assert window.rejected[0] == {(0, 1.0), (0, 0.5)}
    call = window.regenerate_calls[0]
    assert call["mode"] == "fill" and call["rejected"] is window.rejected


def test_fill_guard_ignores_a_naive_callback_returning_a_rejected_shot(tmp_path):
    window, _, _ = make_window(tmp_path, regenerate=lambda c, m, r: [(0, 0.0), (1, 2.0)])
    window.exclude(0)
    assert window.kept[0] is False  # (0, 0.0) is rejected for slot 0: not accepted back


def test_regenerate_all_still_resets_rejected(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.exclude(0)
    assert window.rejected[0]
    window._regenerate_all_now()
    assert window.rejected == [set(), set()]


# ---- P5-6: « Tout régénérer » confirm mode (accept / timeout revert) ----

def test_regenerate_confirm_mode_second_click_executes(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.regenerate_all()  # first click: arms the confirm mode only
    assert window._confirming is True
    assert window.regenerate_button.configure.call_args.kwargs["text"] == preview_ui.CONFIRM_REGENERATE
    assert window.regenerate_calls == []
    window.regenerate_all()  # second click within 5 s: executes
    assert window._confirming is False
    assert [c["mode"] for c in window.regenerate_calls] == ["all"]
    assert window.regenerate_button.configure.call_args.kwargs["text"] == preview_ui.REGENERATE_ALL


def test_regenerate_confirm_mode_timeout_reverts_label_without_executing(tmp_path):
    window, root, _ = make_window(tmp_path)
    scheduled = {}
    root.after.side_effect = lambda ms, cb: scheduled.setdefault(ms, cb) or f"after:{ms}"
    window.regenerate_all()
    assert window.regenerate_button.configure.call_args.kwargs["text"] == preview_ui.CONFIRM_REGENERATE
    assert preview_ui.CONFIRM_TIMEOUT_MS in scheduled
    scheduled[preview_ui.CONFIRM_TIMEOUT_MS]()  # 5 s elapsed: root.after reverts the label
    assert window._confirming is False
    assert window.regenerate_button.configure.call_args.kwargs["text"] == preview_ui.REGENERATE_ALL
    assert window.regenerate_calls == []  # no wipe on timeout


# ---- P5-7: active Garder/Exclure state readable on the button text (D16, AC-UI-1..3) ----

def test_active_state_readable_on_button_text_plus_status_never_color_alone(tmp_path):
    window, _, _ = make_window(tmp_path)
    assert window.cards[0]["keep"].configure.call_args.kwargs["text"] == "✓ Garder"
    assert window.cards[0]["exclude"].configure.call_args.kwargs["text"] == "Exclure"
    assert window.cards[0]["status"].configure.call_args.kwargs["text"] == preview_ui.KEPT
    window.exclude(0)  # the default fill stub fills nothing: the slot stays excluded
    assert window.kept[0] is False
    assert window.cards[0]["exclude"].configure.call_args.kwargs["text"] == "✗ Exclure"
    assert window.cards[0]["keep"].configure.call_args.kwargs["text"] == "Garder"
    assert window.cards[0]["status"].configure.call_args.kwargs["text"] == preview_ui.EXCLUDED
    window.keep(0)
    assert window.cards[0]["keep"].configure.call_args.kwargs["text"] == "✓ Garder"


# ---- P5-8: C/F/B markers in labeled slack bands + legend + beat grid (D17, AC-UI-5) ----

def test_transition_markers_in_slack_bands_legend_and_beat_grid(tmp_path):
    cuts = [0.0, 2.0, 5.0, 8.0, 11.0]
    shots = [(0, 0.0), (1, 1.0), (0, 2.0), (1, 3.0)]
    transitions = [(0.0, None), (0.2, None), (0.3, "linear_x.pgm")]  # C, F, B
    window, _, _ = make_window(tmp_path, cuts=cuts, shots=shots, transitions=transitions)
    scale = (preview_ui.TIMELINE_WIDTH - 2) / cuts[-1]
    markers = [(c.args[0], c.kwargs["text"]) for c in window.timeline.create_text.call_args_list
               if c.kwargs.get("text") in ("C", "F", "B")]
    assert [m[1] for m in markers] == ["C", "F", "B"]  # one marker per transition
    for (x, _), cut in zip(markers, cuts[1:-1]):
        assert abs(x - cut * scale) < 1e-9  # each marker sits on its cut line
    bands = [c.args for c in window.timeline.create_rectangle.call_args_list
             if c.kwargs.get("outline") == preview_ui.SLACK_COLOR]
    assert len(bands) == 3
    # slack band of the B transition (0.3 s at cut 8.0): ± 0.15 s, clamped to adjacent shots
    assert abs(bands[2][0] - (8.0 - 0.15) * scale) < 1e-9
    assert abs(bands[2][2] - (8.0 + 0.15) * scale) < 1e-9
    # shot rectangles stay exactly on the beat grid (D10 intact)
    rects = [c.args for c in window.timeline.create_rectangle.call_args_list
             if c.kwargs.get("fill") == "#9ecbff"]
    assert [r[0] for r in rects] == [c * scale for c in cuts[:-1]]
    # the kept/excluded markers are text too (D16/AC-UI-4)
    shot_labels = [c.kwargs["text"] for c in window.timeline.create_text.call_args_list
                   if c.kwargs.get("text", "")[:1].isdigit()]
    assert shot_labels == ["1✓", "2✓", "3✓", "4✓"]
    # legend widget with the exact D17 wording (AC-UI-5)
    assert any(c.kwargs.get("text") == preview_ui.TRANSITION_LEGEND
               for c in window.mock_tk.Label.call_args_list)
    assert preview_ui.TRANSITION_LEGEND == (
        "C = coupe sèche · F = fondu (court 0,2 s / long 0,6 s) · B = balayage (0,3 s). "
        "Chaque transition peut glisser dans sa bande de slack (± la moitié de sa durée) "
        "autour de la coupe : le timing entre transitions n'est pas strict.")


def test_transitions_default_to_hard_cut_markers(tmp_path):
    window, _, _ = make_window(tmp_path)
    markers = [c.kwargs["text"] for c in window.timeline.create_text.call_args_list
               if c.kwargs.get("text") in ("C", "F", "B")]
    assert markers == ["C"]  # one hard cut between the two shots


# ---- P5-9: B-1 regression — whitelist immediately before every -i, all five sites ----

def test_regression_B1_whitelist_immediately_before_every_i_at_all_five_sites(tmp_path):
    for name in ("cv2", "librosa", "numpy"):  # heavy deps stubbed when absent
        try:
            importlib.import_module(name)
        except ImportError:
            sys.modules[name] = mock.MagicMock()
    import auto_beat

    def check(cmd):
        sites = [i for i, token in enumerate(cmd) if token == "-i"]
        assert sites, f"no -i in {cmd}"
        for i in sites:
            assert cmd[i - 2:i] == ["-protocol_whitelist", "file,pipe"], cmd

    out = str(tmp_path / "o.png")
    with mock.patch.object(preview_ui.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0)) as run:
        preview_ui.extract_thumbnail("ffmpeg", "v.mp4", 1.0, out)
        check(run.call_args.args[0])
    with mock.patch.object(preview_ui.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0)) as run:
        preview_ui.write_excerpt("ffmpeg", "v.mp4", 0.0, 1.0, out)
        check(run.call_args.args[0])
    check(preview_ui.playback_command("ffplay", "v.mp4", 0.0, 1.0))
    with mock.patch.object(auto_beat.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0, stdout=b"", stderr=b"")) as run:
        auto_beat.read_keyframes("v.mp4", gpu=False)
        check(run.call_args.args[0])
    with mock.patch.object(auto_beat.subprocess, "run",
                           return_value=subprocess.CompletedProcess([], 0, stderr=b"")) as run:
        auto_beat.creation_date("v.mp4")
        check(run.call_args.args[0])


# ---- P5-10: card census — both Garder/Exclure buttons on every card (AC-UI-1) ----

def test_every_card_keeps_both_garder_and_exclure_buttons(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    assert len(window.cards) == 3
    for card in window.cards:
        assert card["keep"] is not None and card["exclude"] is not None
    texts = [c.kwargs.get("text") for c in window.mock_ttk.Button.call_args_list]
    assert texts.count("Garder") == 3 and texts.count("Exclure") == 3


# ---- P5-11: UI thread never blocks; teardown cancels timers + futures ----

def test_close_cancels_pending_confirm_timer_and_pool_with_cancel_futures(tmp_path):
    window, root, pool = make_window(tmp_path)
    window.regenerate_all()  # arms the 5 s confirm revert timer
    assert window._confirm_after is not None
    window.close()
    root.after_cancel.assert_any_call(window._confirm_after)
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    root.destroy.assert_called_once()


# ---- P2-preview-direction: Avant/Après selector (D18/D19, F10, AC-28..31, AC-UI-9..14) ----

def test_direction_selector_default_apres_with_text_markers(tmp_path):
    window, _, _ = make_window(tmp_path)
    assert window.directions == [preview_ui.DIRECTION_AFTER, preview_ui.DIRECTION_AFTER]
    for card in window.cards:
        assert card["after"].configure.call_args.kwargs["text"] == preview_ui.AFTER_ACTIVE
        assert card["before"].configure.call_args.kwargs["text"] == preview_ui.BEFORE
    # the selector sits after « + » in the authored tab order (9 stops, AC-UI-11)
    assert window.tab_order[7] is window.cards[0]["before"]
    assert window.tab_order[8] is window.cards[0]["after"]


def test_set_direction_avant_marks_active_option_by_text(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    assert window.directions[0] == preview_ui.DIRECTION_BEFORE
    assert window.cards[0]["before"].configure.call_args.kwargs["text"] == preview_ui.BEFORE_ACTIVE
    assert window.cards[0]["after"].configure.call_args.kwargs["text"] == preview_ui.AFTER
    window.set_direction(0, preview_ui.DIRECTION_AFTER)
    assert window.cards[0]["after"].configure.call_args.kwargs["text"] == preview_ui.AFTER_ACTIVE


def test_direction_selector_disabled_with_text_on_excluded_shot(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.exclude(0)  # the default fill stub fills nothing: the slot stays excluded
    for button in (window.cards[0]["before"], window.cards[0]["after"]):
        assert mock.call(["disabled"]) in button.state.call_args_list  # AC-UI-12
    text = window.cards[0]["duration"].configure.call_args.kwargs["text"]
    assert "(exclu)" in text  # the excluded state is conveyed by text, not color alone
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)  # no-op on an excluded shot
    assert window.directions[0] == preview_ui.DIRECTION_AFTER


def test_lengthen_apres_keeps_start_and_grows_duration(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.exclude(1)  # shot 0 may then fill both slots: slot_max = 5.0 s
    window.lengthen(0)
    assert window.shots[0] == (0, 2.0)  # début fixe
    assert window.durations[0] == 2.5   # durée +0,5 s


def test_lengthen_avant_keeps_end_and_moves_start_back(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.exclude(1)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)
    assert window.shots[0] == (0, 1.5)   # début −0,5 s
    assert window.durations[0] == 2.5   # durée +0,5 s, fin fixe à 4.0 s
    assert abs(window.shots[0][1] + window.durations[0] - 4.0) < 1e-9


def test_lengthen_avant_clamps_at_zero_absorbing_partial_step_and_marks_debut(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 0.3), (1, 2.0)])
    window.exclude(1)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)
    assert window.shots[0] == (0, 0.0)               # clamp à début == 0
    assert abs(window.durations[0] - 2.3) < 1e-9     # pas partiel absorbé dans la durée
    text = window.cards[0]["duration"].configure.call_args.kwargs["text"]
    assert preview_ui.START_MARKER in text  # AC-UI-10: marqueur (début)
    assert mock.call(["disabled"]) in window.cards[0]["plus"].state.call_args_list  # cap atteint
    window.lengthen(0)
    assert window.shots[0] == (0, 0.0) and abs(window.durations[0] - 2.3) < 1e-9


def test_minus_always_trims_the_end_even_in_avant_mode(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.shrink(0)
    assert window.shots[0] == (0, 2.0)  # le début ne bouge pas
    assert window.durations[0] == 1.5     # « − » rogne toujours la fin (D19)


def test_avant_cap_is_min_slot_max_and_headroom_no_kept_overlap(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 1.0), (1, 2.0)])
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)  # slot_max = 2.0 (shot 1 kept): no room, no overlap of a kept shot
    assert window.shots[0] == (0, 1.0) and window.durations[0] == 2.0
    window.exclude(1)  # slot_max = 5.0; headroom durée + début = 3.0
    window.lengthen(0)
    assert window.shots[0] == (0, 0.5) and window.durations[0] == 2.5
    window.lengthen(0)
    assert window.shots[0] == (0, 0.0) and window.durations[0] == 3.0  # headroom cap, fin fixe
    window.lengthen(0)  # cap atteint: aucun changement
    assert window.shots[0] == (0, 0.0) and window.durations[0] == 3.0
    # invariant début + durée ≤ durée source − 0,5 s (AC-30)
    assert window.shots[0][1] + window.durations[0] <= CATALOG[0]["duration"] - 0.5 + 1e-9


def test_confirm_emits_shifted_triplet_after_avant_extension(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.exclude(1)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)
    window.confirm()
    assert window.result == [(0, 1.5, 2.5), None]  # D4: triplet déplacé (AC-31)


def test_direction_and_drawn_start_reset_on_keep_replace_regenerate(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.exclude(1)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)
    assert window.shots[0] == (0, 1.5)
    window.exclude(0)
    window.keep(0)  # « Garder » après « Exclure »
    assert window.directions[0] == preview_ui.DIRECTION_AFTER
    assert window.shots[0] == (0, 2.0)  # début tiré restauré (AC-31)
    assert window.durations[0] == 2.0
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.replace(0)  # the reroll stub returns (1, 3.0)
    assert window.directions[0] == preview_ui.DIRECTION_AFTER
    assert window.shots[0] == (1, 3.0)
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.regenerate_all()  # confirm mode: first click arms, second executes
    window.regenerate_all()
    assert window.directions == [preview_ui.DIRECTION_AFTER] * 2
    assert window.shots == [(0, 0.0), (1, 2.0)]


def test_resumed_preview_opens_in_apres_direction(tmp_path):
    window, _, _ = make_window(tmp_path, shots=list(RESUMED), cuts=CUTS3)
    assert window.directions == [preview_ui.DIRECTION_AFTER] * 3  # reprise : toujours Après (D19)


def test_thumbnail_reloaded_with_new_start_after_avant_extension(tmp_path):
    window, _, pool = make_window(tmp_path, shots=[(0, 2.0), (1, 2.0)])
    window.exclude(1)
    pool.submit.reset_mock()
    window.set_direction(0, preview_ui.DIRECTION_BEFORE)
    window.lengthen(0)
    assert pool.submit.call_count == 1  # one new thumbnail job for the moved start
    args = pool.submit.call_args.args
    assert args[0] is preview_ui.extract_thumbnail
    assert args[3] == 1.5  # -ss = nouveau début (AC-UI-13)
    pool.submit.reset_mock()
    window.set_direction(0, preview_ui.DIRECTION_AFTER)
    window.lengthen(0)  # Après keeps the start: no reload
    pool.submit.assert_not_called()


def test_direction_buttons_have_explicit_tooltip_text(tmp_path):
    with mock.patch.object(preview_ui, "ToolTip") as tooltip:
        make_window(tmp_path)
    texts = [call.args[1] for call in tooltip.call_args_list]
    assert any("avant" in text.lower() for text in texts)   # AC-UI-14
    assert any("après" in text.lower() for text in texts)


# ---- P2-about-gui: « À propos » in the preview action bar (MD-25) ----------

def test_action_bar_has_about_button_appended_after_annuler(tmp_path):
    window, _, _ = make_window(tmp_path)
    texts = [c.kwargs.get("text") for c in window.mock_ttk.Button.call_args_list]
    assert texts.count(preview_ui.ABOUT) == 1
    assert texts.count("Annuler") == 1  # unchanged
    assert preview_ui.ABOUT == "À propos"
    # appended last in the authored tab order, after « Annuler »
    assert window.tab_order[-1] is window.about_button


def test_about_shows_version_dialog_once_with_exact_title_and_body(tmp_path):
    window, root, _ = make_window(tmp_path)
    fake_auto_beat = mock.MagicMock()
    fake_auto_beat.read_version.return_value = "v9.9.9"
    with mock.patch.dict(sys.modules, {"auto_beat": fake_auto_beat}), \
         mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        window.about()
    messagebox_mock.showinfo.assert_called_once_with(
        preview_ui.ABOUT_TITLE, "montage_beat\nVersion : v9.9.9", parent=root)
    assert preview_ui.ABOUT_TITLE == "À propos de montage_beat"


def test_about_body_contains_the_version_file_string(tmp_path):
    window, root, _ = make_window(tmp_path)
    version_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                 "VERSION")
    with open(version_path, encoding="utf-8") as handle:
        version = handle.read().strip()
    fake_auto_beat = mock.MagicMock()
    fake_auto_beat.read_version.return_value = version
    with mock.patch.dict(sys.modules, {"auto_beat": fake_auto_beat}), \
         mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        window.about()
    messagebox_mock.showinfo.assert_called_once_with(
        preview_ui.ABOUT_TITLE, f"montage_beat\nVersion : {version}", parent=root)


def test_about_click_stops_playback(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.players[0] = running_process()
    window.playing = 0
    with mock.patch.dict(sys.modules, {"auto_beat": mock.MagicMock()}), \
         mock.patch.object(preview_ui, "messagebox"):
        window.about()
    assert window.playing is None
    assert window.players == {}


# ---- P3-no-absorb-reset: 3 successive exclusions no longer absorb/reset (MD-26, AC-38/D24 amended) ----

def test_absorb_constants_and_exclusion_counter_are_gone(tmp_path):
    assert not hasattr(preview_ui, "MAX_EXCLUSIONS")
    assert not hasattr(preview_ui, "ABSORBED")
    window, _, _ = make_window(tmp_path)
    assert not hasattr(window, "exclusions")


def test_exclude_same_slot_three_and_four_times_never_absorbs(tmp_path):
    window, _, _ = make_window(tmp_path)  # default fill stub fills nothing: the slot stays excluded
    with mock.patch.object(window, "absorb") as absorb_mock:
        for _ in range(4):  # 3rd and 4th exclusion of the same slot
            window.exclude(0)
        absorb_mock.assert_not_called()  # the 3rd exclusion no longer drops the slot
    assert window.kept[0] is False  # still excluded after 3 (and 4) exclusions
    # fill_excluded ran on every exclusion
    assert [c["mode"] for c in window.regenerate_calls] == ["fill"] * 4
    texts = [c.kwargs.get("text") for c in window.fill_status.configure.call_args_list]
    assert not any(t and "Retiré" in t for t in texts)  # ABSORBED is never shown
    assert window.durations[1] == 3.0  # the previous shot was never lengthened over the slot
    window.keep(0)
    assert window.kept[0] is True
    assert not hasattr(window, "exclusions")  # the counter is not recreated by keep()


def test_reexclude_refilled_slot_repeatedly_never_absorbs(tmp_path):
    """Rewritten for v1.5.1: a refilled slot is excluded again and the exclusions
    accumulate in `rejected[0]`, so the fill must draw a new excerpt each time
    (the former stub re-drew the same one, which is now refused)."""
    draws = iter([(0, 0.5), (0, 0.6), (0, 0.7), (0, 0.8)])

    def regen(current=None, mode="all", rejected=None):
        if mode == "fill":
            return [next(draws), (1, 2.0)]
        return [(0, 0.0), (1, 2.0)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    with mock.patch.object(window, "absorb") as absorb_mock:
        for _ in range(4):
            window.exclude(0)
        absorb_mock.assert_not_called()
    assert window.kept == [True, True]
    assert window.shots[0] == (0, 0.8)
    assert len(window.rejected[0]) == 4  # the original plus the first three re-draws; the last one is kept
    assert [c["mode"] for c in window.regenerate_calls] == ["fill"] * 4
    texts = [c.kwargs.get("text") for c in window.fill_status.configure.call_args_list]
    assert not any(t and "Retiré" in t for t in texts)


def test_reexclude_when_the_only_alternative_is_rejected_leaves_the_slot_excluded(tmp_path):
    def regen(current=None, mode="all", rejected=None):
        if mode != "fill":
            return [(0, 0.0), (1, 2.0)]
        return [slot if slot is not None or (0, 0.5) in rejected[i] else (0, 0.5)
                for i, slot in enumerate(current)]

    window, _, _ = make_window(tmp_path, regenerate=regen)
    window.rejected[0].add((0, 0.0))
    window.exclude(0)
    assert window.shots[0] == (0, 0.5) and window.kept[0] is True
    window.exclude(0)  # the only alternative is now rejected too
    assert window.kept[0] is False


# ---- P4-no-gap-reallocation: MD-27 « Confirmer » 2-choice dialog, no holes written ----

def holed_window(tmp_path):
    """A window with a remaining hole: slot 0 shortened to 1.0 s (coverage 4.0 < 5.0)."""
    return make_window(tmp_path, shots=[(0, 0.0, 1.0), (1, 2.0)])


def test_p4_holes_question_is_two_choices_without_write_with_holes():
    assert "écrire avec les trous" not in preview_ui.HOLES_QUESTION
    assert "combler puis écrire" in preview_ui.HOLES_QUESTION
    assert preview_ui.IMPOSSIBLE_COVERAGE.startswith(
        "Couverture impossible : {hole:.1f} s restent sans plan")


def test_p4_ask_confirm_annuler_default_blocks_without_writing(tmp_path):
    window, root, _ = holed_window(tmp_path)
    hole = 5.0 - window.kept_coverage()
    assert hole > preview_ui.HOLE_TOLERANCE
    with mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        messagebox_mock.askokcancel.return_value = False  # Annuler (the default choice)
        window.ask_confirm()
        messagebox_mock.askokcancel.assert_called_once_with(
            "Trous dans le montage", preview_ui.HOLES_QUESTION.format(hole=hole),
            default="cancel", parent=root)
        messagebox_mock.askyesnocancel.assert_not_called()  # the 3-choice dialog is gone
        messagebox_mock.showwarning.assert_not_called()
    assert window.result is None and window._closed is False  # Confirmer blocked


def test_p4_ask_confirm_combler_puis_ecrire_fills_then_writes(tmp_path):
    window, root, _ = holed_window(tmp_path)
    with mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        messagebox_mock.askokcancel.return_value = True  # OK: combler puis écrire
        window.ask_confirm()
        messagebox_mock.askokcancel.assert_called_once()
        messagebox_mock.showwarning.assert_not_called()  # coverage reached the song
    assert window.kept_coverage() >= 5.0 - 1e-9
    assert window.result == [(0, 0.0, 2.0), (1, 2.0, 3.0)]  # holes filled, then written
    assert window._closed is True


def test_p4_ask_confirm_impossible_coverage_blocks_confirmer(tmp_path):
    window, root, _ = holed_window(tmp_path)
    window.catalog = [dict(item, duration=1.0) for item in CATALOG]  # footage too short
    with mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        messagebox_mock.askokcancel.return_value = True
        window.ask_confirm()
        hole = 5.0 - window.kept_coverage()
        assert hole > preview_ui.HOLE_TOLERANCE  # the fill could not cover the song
        messagebox_mock.showwarning.assert_called_once_with(
            "Couverture impossible", preview_ui.IMPOSSIBLE_COVERAGE.format(hole=hole),
            parent=root)
    assert window.result is None and window._closed is False  # Confirmer blocked


def test_p4_ask_confirm_without_hole_writes_directly_no_dialog(tmp_path):
    window, _, _ = make_window(tmp_path)  # coverage == song: no hole
    with mock.patch.object(preview_ui, "messagebox") as messagebox_mock:
        window.ask_confirm()
        messagebox_mock.askokcancel.assert_not_called()
        messagebox_mock.showwarning.assert_not_called()
    assert window.result == [(0, 0.0, 2.0), (1, 2.0, 3.0)]
    assert window._closed is True


# ---- D41: an excluded shot is replaced even without an action moment ----------

def test_excluded_shot_is_replaced_by_images_it_did_not_show(tmp_path):
    window, _, _ = make_window(tmp_path, redraw=True)  # the fill mode finds nothing
    for _ in range(3):
        refused = window.shots[0]
        window.exclude(0)
        assert window.kept[0] is True
        video, start = window.shots[0]
        assert video != refused[0] or abs(start - refused[1]) >= 2.0  # no overlap
        assert video == 0 or start + 2.0 <= 2.0  # stays before the next shot (1, 2.0)


def test_excluded_shot_stays_excluded_when_no_other_footage_fits(tmp_path):
    window, _, _ = make_window(tmp_path, shots=[(0, 0.0), (0, 2.5)], redraw=True)
    window.exclude(0)  # only 0..2.5 s precede the next shot, all overlapping the refused one
    assert window.kept == [False, True] and window.shots[0] == (0, 0.0)


def test_excluding_a_shot_leaves_the_earlier_exclusions_excluded(tmp_path):
    window, _, _ = make_window(
        tmp_path, shots=[(0, 0.0), (0, 2.5)],
        regenerate=lambda current, mode, rejected: [(0, 6.0), (1, 5.0)])
    window.kept[0] = False
    window.exclude(1)
    assert window.kept == [False, True] and window.shots[1] == (1, 5.0)


def test_action_moment_overlapping_a_refused_excerpt_is_not_drawn():
    import auto_beat
    catalog = [{"path": "a.MP4", "duration": 60.0, "action": [10.0, 11.0]}]
    assert auto_beat.fill_shots(catalog, [4.0], [None], 4.0, rejected=[{(0, 10.0)}]) == [None]
