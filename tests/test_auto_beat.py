"""Unit tests of the pure logic of auto_beat.py (no media, no display needed)."""
import importlib
import os
import sys
import types
from unittest import mock

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Heavy dependencies are stubbed when absent: the tests exercise only pure logic.
for _name in ("cv2", "librosa", "numpy"):
    try:
        importlib.import_module(_name)
    except ImportError:
        sys.modules[_name] = mock.MagicMock()

import auto_beat  # noqa: E402


def make_catalog(*durations, action=(1.0,)):
    return [{"path": f"v{i}.mp4", "duration": d, "action": list(action)}
            for i, d in enumerate(durations)]


def test_sec_to_frames_rounds():
    assert auto_beat.sec_to_frames(1.0) == round(auto_beat.FPS)
    assert auto_beat.sec_to_frames(0) == 0


def test_gopro_sort_key_orders_chapters_then_recordings():
    names = ["GX010721.MP4", "GX030720.MP4", "GX010720.MP4", "GX020720.MP4"]
    assert sorted(names, key=auto_beat.gopro_sort_key) == [
        "GX010720.MP4", "GX020720.MP4", "GX030720.MP4", "GX010721.MP4"]


def test_gopro_sort_key_other_files_last_and_prefix_ignored():
    names = ["zzz.MP4", "J_GX010720.MP4", "GX010719.MP4"]
    assert sorted(names, key=auto_beat.gopro_sort_key) == [
        "GX010719.MP4", "J_GX010720.MP4", "zzz.MP4"]


def test_chronological_key_undated_last():
    dates = {"a.MP4": "", "b.MP4": "2026-12-02", "c.MP4": "2026-12-01"}
    with mock.patch.object(auto_beat, "creation_date", side_effect=dates.get):
        assert sorted(dates, key=auto_beat.chronological_key) == ["c.MP4", "b.MP4", "a.MP4"]


def test_catalog_layout():
    starts, total = auto_beat.catalog_layout(make_catalog(10, 20, 5))
    assert starts == [0.0, 10, 30]
    assert total == 35


def test_compute_shots_one_per_duration_and_valid_indexes():
    catalog = make_catalog(30, 30, 30, action=(2.0, 8.0, 15.0))
    durations = [2.0] * 9
    shots = auto_beat.compute_shots(catalog, durations)
    assert len(shots) == 9
    for idx, t in shots:
        assert 0 <= idx < len(catalog)
        assert 0 <= t <= catalog[idx]["duration"]


def test_compute_shots_chronological():
    catalog = make_catalog(30, 30, 30, action=(2.0, 8.0, 15.0))
    shots = auto_beat.compute_shots(catalog, [2.0] * 9)
    assert [i for i, _ in shots] == sorted(i for i, _ in shots)


def test_pick_shot_fallback_without_action():
    catalog = make_catalog(20, 20, action=())
    starts, total = auto_beat.catalog_layout(catalog)
    idx, t = auto_beat.pick_shot(catalog, starts, total, 1, 2, 3.0, 0.0)
    assert idx == 1
    assert 0 <= t <= 20 - 3.0 - 0.5


def test_reroll_stays_in_slice():
    catalog = make_catalog(30, 30, action=(2.0, 8.0, 15.0))
    durations = [2.0] * 4
    shots = auto_beat.compute_shots(catalog, durations)
    starts, total = auto_beat.catalog_layout(catalog)
    for index in range(4):
        idx, t = auto_beat.reroll_shot(catalog, durations, shots, index)
        a = index * total / 4
        assert starts[idx] + t >= a - 1e-9


def test_next_output_path_numbers(tmp_path):
    name = auto_beat.OUTPUT_NAME
    assert auto_beat.next_output_path(str(tmp_path)).endswith(f"{name}_v01.kdenlive")
    (tmp_path / f"{name}_v01.kdenlive").write_text("")
    (tmp_path / f"{name}_v07.kdenlive").write_text("")
    assert auto_beat.next_output_path(str(tmp_path)).endswith(f"{name}_v08.kdenlive")


def test_output_path_for_default(tmp_path):
    assert auto_beat.output_path_for(str(tmp_path), None) == auto_beat.next_output_path(str(tmp_path))


def test_output_path_for_adds_extension_and_never_overwrites(tmp_path):
    path = auto_beat.output_path_for(str(tmp_path), "sub/mine")
    assert path == str(tmp_path / "sub" / "mine.kdenlive")
    assert (tmp_path / "sub").is_dir()
    (tmp_path / "sub" / "mine.kdenlive").write_text("")
    again = auto_beat.output_path_for(str(tmp_path), "sub/mine")
    assert again != path
    assert again.endswith("mine_v01.kdenlive")


def test_add_properties():
    import xml.etree.ElementTree as ET
    el = ET.Element("x")
    auto_beat.add_properties(el, {"a": 1, "b": "two"})
    assert [(p.get("name"), p.text) for p in el] == [("a", "1"), ("b", "two")]


def test_load_preview_none_without_display():
    fake = types.ModuleType("preview_ui")
    fake.display_available = lambda: False
    with mock.patch.dict(sys.modules, {"preview_ui": fake}):
        assert auto_beat.load_preview() is None


def test_load_preview_returns_module_with_display():
    fake = types.ModuleType("preview_ui")
    fake.display_available = lambda: True
    with mock.patch.dict(sys.modules, {"preview_ui": fake}):
        assert auto_beat.load_preview() is fake


def test_generate_missing_folder(tmp_path):
    assert auto_beat.generate_kdenlive(str(tmp_path / "nope"), "m.mp3") == 0
    assert auto_beat.generate_kdenlive(str(tmp_path / "nope"), "m.mp3", preview=True) == 2


def test_generate_no_video_and_no_music(tmp_path):
    assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3") == 0
    (tmp_path / "a.MP4").write_text("")
    with mock.patch.object(auto_beat, "creation_date", return_value=""):
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3") == 0
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True) == 2


def test_generate_preview_unavailable_returns_3(tmp_path):
    (tmp_path / "a.MP4").write_text("")
    (tmp_path / "m.mp3").write_text("")
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=None):
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True) == 3


def test_generate_preview_cancel_writes_nothing(tmp_path):
    (tmp_path / "a.MP4").write_text("")
    (tmp_path / "m.mp3").write_text("")
    ui = types.SimpleNamespace(show_preview=lambda *a, **k: None)
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "analyze_beats",
                           return_value=([0.0, 3.0, 6.0], 6.0, [0.0, 1.0])), \
         mock.patch.object(auto_beat, "find_action_moments", return_value=(20.0, [2.0, 5.0])), \
         mock.patch.object(auto_beat, "choose_transitions", return_value=[(0, None)]), \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True, seed=1) == 0
        write.assert_not_called()


def test_generate_preview_confirm_writes_project(tmp_path):
    (tmp_path / "a.MP4").write_text("")
    (tmp_path / "m.mp3").write_text("")
    ui = types.SimpleNamespace(show_preview=lambda catalog, cuts, bt, mp, shots, **k: [shots[0], None])
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "analyze_beats",
                           return_value=([0.0, 3.0, 6.0], 6.0, [0.0, 1.0])), \
         mock.patch.object(auto_beat, "find_action_moments", return_value=(20.0, [2.0, 5.0])), \
         mock.patch.object(auto_beat, "choose_transitions", return_value=[(0, None)]), \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True, seed=1) == 0
        write.assert_called_once()
        assert write.call_args.args[-1][1] is None
