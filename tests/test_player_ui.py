"""Tests of v1.6.0 that need no display: the player's helpers, the average shot length."""
import os
import sys
from unittest import mock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auto_beat  # noqa: E402
import launcher_ui  # noqa: E402
import player_ui  # noqa: E402
from test_preview_ui import make_window  # noqa: E402


def test_selection_is_clamped_to_the_rush_and_to_the_room_in_the_montage():
    selection = player_ui.Selection(start=50.0, duration=8.0, source=20.0, limit=4.0)
    assert (selection.start, selection.duration) == (15.5, 4.0)  # 20 s minus the 0.5 s margin
    selection.move(-3.0)
    assert (selection.start, selection.duration) == (0.0, 4.0)


def test_entry_and_exit_move_one_edge_only():
    selection = player_ui.Selection(start=5.0, duration=3.0, source=60.0, limit=4.0)
    selection.set_in(6.0)
    assert (selection.start, selection.end) == (6.0, 8.0)
    selection.set_in(0.0)  # stops at the longest part allowed
    assert (selection.start, selection.end) == (4.0, 8.0)
    selection.set_out(4.1)  # stops at the shortest
    assert (selection.start, selection.duration) == (4.0, player_ui.MIN_DURATION)


@pytest.mark.parametrize("command", [
    player_ui.frame_command("ffmpeg", "-evil.MP4", 1.0, 320, 180),
    player_ui.frame_command("ffmpeg", "-evil.MP4", 1.0, 320, 180, frames=1, hwaccel=True),
    player_ui.sound_command("ffplay", "-evil.MP4", 1.0, 2.0, speed=0.25),
])
def test_every_input_of_the_player_carries_the_protocol_whitelist(command):
    at = command.index("-i")
    assert command[at - 2:at] == ["-protocol_whitelist", "file,pipe"]
    assert command[at + 1] == "-evil.MP4"


def test_ppm_header_matches_the_frame():
    assert player_ui.ppm(2, 1, b"abcdef") == b"P6 2 1 255\nabcdef"


def test_average_shot_length_sets_the_number_of_excerpts():
    beats = [i * 0.5 for i in range(240)]  # 120 bpm over 120 s
    for length in (2.0, 3.0, 6.0):
        cuts = auto_beat.cut_on_beats(beats, 120.0, length)
        assert len(cuts) - 1 == pytest.approx(120.0 / length, abs=1)
        assert all(cut in beats for cut in cuts[:-1]) and cuts[-1] == 120.0
        assert all(b - a >= 0.8 for a, b in zip(cuts, cuts[1:]))


def test_shot_length_values_of_the_command_line_and_the_launcher():
    assert auto_beat.build_parser().parse_args(["-l", "2,5"]).shot_length == 2.5
    with pytest.raises(SystemExit):
        auto_beat.build_parser().parse_args(["-l", "0.1"])
    assert launcher_ui.parse_shot_length("") is None
    assert launcher_ui.parse_shot_length(" 3,5 ") == 3.5
    assert launcher_ui.parse_shot_length("99") is False


def test_part_chosen_in_the_player_brings_an_excluded_shot_back(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.kept[0] = False
    window.apply_selection(0, 4.0, 1.5)
    assert window.kept[0] is True
    assert (window.shots[0], window.drawn[0], window.durations[0]) == ((0, 4.0), 4.0, 1.5)


def test_lire_opens_the_player_on_the_original_rush(tmp_path):
    window, root, _ = make_window(tmp_path)
    window.player = mock.MagicMock()
    window.watch(0)
    options = window.player.call_args.kwargs
    assert window.player.call_args.args == (root,)
    assert (options["path"], options["start"], options["position"]) == ("/footage/clip_a.MP4", 0.0, 0.0)
    options["on_validate"](3.0, 2.0)
    assert window.shots[0] == (0, 3.0)


def test_average_shot_length_is_saved_in_the_project_and_read_back(tmp_path):
    import project_io
    (tmp_path / "a.MP4").write_bytes(b"x")
    (tmp_path / "m.mp3").write_bytes(b"x")
    catalog = [{"path": str(tmp_path / "a.MP4"), "duration": 20.0, "action": []}]
    out = str(tmp_path / "out.kdenlive")
    auto_beat.write_project(out, str(tmp_path / "m.mp3"), catalog, [0.0, 2.0], 2.0, [],
                            [(0, 1.0)], shot_length=2.5)
    assert project_io.load_project(out).shot_length == 2.5
    auto_beat.write_project(out, str(tmp_path / "m.mp3"), catalog, [0.0, 2.0], 2.0, [], [(0, 1.0)])
    assert project_io.load_project(out).shot_length is None


def test_garder_on_a_kept_shot_keeps_its_adjustments(tmp_path):
    window, _, _ = make_window(tmp_path)
    window.slide(0, 0.5)
    window.keep(0)
    assert window.shots[0] == (0, 0.5)


def test_cancel_asks_before_throwing_adjustments_away(tmp_path):
    window, root, _ = make_window(tmp_path)
    window.slide(0, 0.5)
    with mock.patch("preview_ui.messagebox") as box:
        box.askokcancel.return_value = False
        window.cancel()
    assert box.askokcancel.called and not root.destroy.called
