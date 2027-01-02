"""Unit tests of the pure logic of auto_beat.py (no media, no display needed)."""
import concurrent.futures
import importlib
import os
import random
import shutil
import subprocess
import sys
import threading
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

REAL_LOAD_PROGRESS = auto_beat.load_progress


@pytest.fixture(autouse=True)
def no_progress_window():
    """AC-26: no test ever opens a real progress window; tests that need one patch it again."""
    with mock.patch.object(auto_beat, "load_progress", return_value=None):
        yield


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


# ---- P3-random-capture: D20 / MD-21, AC-32 / AC-33 ----

def test_p3_ac32_fallback_is_uniform_draw_in_bounds_on_covering_video():
    catalog = make_catalog(20, 20, action=())  # no action moment anywhere: always fallback
    starts, total = auto_beat.catalog_layout(catalog)
    drawn = set()
    for seed in range(200):
        random.seed(seed)
        idx, t = auto_beat.pick_shot(catalog, starts, total, 1, 2, 3.0, 0.0)
        assert idx == 1                       # ramené sur la vidéo couvrant la tranche
        assert 0 <= t                         # borné à la source : début >= 0
        assert t + 3.0 <= catalog[idx]["duration"] + 1e-9  # début + durée <= durée source
        drawn.add(round(t, 6))
    assert len(drawn) > 1                      # tirage réellement aléatoire, pas un point fixe


def test_p3_ac32_compute_shots_fallbacks_stay_in_bounds_across_seeds():
    catalog = make_catalog(12, 9, 15, action=())
    durations = [2.0] * 6
    for seed in range(50):
        random.seed(seed)
        shots = auto_beat.compute_shots(catalog, durations)
        for (idx, t), d in zip(shots, durations):
            assert 0 <= idx < len(catalog)
            assert 0 <= t
            assert t + d <= catalog[idx]["duration"] + 1e-9


def test_p3_ac33_same_seed_reproduces_fallback_draws():
    catalog = make_catalog(20, 20, action=())
    starts, total = auto_beat.catalog_layout(catalog)

    def draws(seed):
        random.seed(seed)
        return [auto_beat.pick_shot(catalog, starts, total, 1, 2, 3.0, 0.0)
                for _ in range(10)]

    assert draws(42) == draws(42)   # même graine -> mêmes débuts de repli
    assert draws(43) != draws(42)  # graine différente -> tirage différent


def test_p3_ac33_fill_mode_fallback_path_unchanged_returns_none():
    catalog = make_catalog(20, 20, action=())
    starts, total = auto_beat.catalog_layout(catalog)
    random.seed(1)
    assert auto_beat.pick_shot(catalog, starts, total, 1, 2, 3.0, 0.0,
                               allow_fallback=False) is None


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
    ui = types.SimpleNamespace(show_preview=lambda catalog, cuts, bt, mp, shots, **k: [
        (shots[0][0], shots[0][1], 3.0), None])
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
        kept, excluded = write.call_args.args[-1]
        assert len(kept) == 3 and kept[2] == 3.0  # D4: (idx, start, duration)
        assert excluded is None


def make_video_folder(tmp_path, names=("a.MP4", "b.MP4")):
    for name in names:
        (tmp_path / name).write_text("")
    (tmp_path / "m.mp3").write_text("")


def analysis_patches(find_return=(20.0, [2.0, 5.0, 9.0]), find_side_effect=None):
    return (mock.patch.object(auto_beat, "creation_date", return_value=""),
            mock.patch.object(auto_beat, "analyze_beats",
                              return_value=([0.0, 3.0, 6.0], 6.0, [0.0, 1.0])),
            mock.patch.object(auto_beat, "find_action_moments",
                              return_value=find_return, side_effect=find_side_effect),
            mock.patch.object(auto_beat, "choose_transitions", return_value=[(0, None)]))


def test_resolve_binary_rejects_relative_results():
    with mock.patch.object(auto_beat.shutil, "which", return_value="ffplay"):
        assert auto_beat.resolve_binary("ffplay", "FALLBACK") == "FALLBACK"
    with mock.patch.object(auto_beat.shutil, "which", return_value="/usr/bin/ffplay"):
        assert auto_beat.resolve_binary("ffplay", "FALLBACK") == "/usr/bin/ffplay"
    with mock.patch.object(auto_beat.shutil, "which", return_value=None):
        assert auto_beat.resolve_binary("ffplay", "FALLBACK") == "FALLBACK"


def test_generate_interrupt_returns_130_cancels_pool_and_writes_nothing(tmp_path, capsys):
    make_video_folder(tmp_path)
    shutdown_calls = []
    real_pool_cls = auto_beat.ThreadPoolExecutor

    class SpyPool(real_pool_cls):
        def shutdown(self, *args, **kwargs):
            shutdown_calls.append((args, kwargs))
            return super().shutdown(*args, **kwargs)

    patches = analysis_patches(find_side_effect=KeyboardInterrupt())
    with patches[0], patches[1], patches[2], patches[3], \
         mock.patch.object(auto_beat, "ThreadPoolExecutor", SpyPool), \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", seed=1) == 130
    write.assert_not_called()
    assert shutdown_calls == [((), {"wait": False, "cancel_futures": True})]
    assert not list(tmp_path.glob("*.kdenlive"))
    assert "no project written" in capsys.readouterr().out


def test_generate_normal_path_exit0_write_once_ordered_log_seed(tmp_path, capsys):
    make_video_folder(tmp_path)
    patches = analysis_patches()
    with patches[0], patches[1], patches[2], patches[3], \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", output="one", seed=7) == 0
        shots_first = write.call_args.args[-1]
        write.reset_mock()
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", output="one", seed=7) == 0
        shots_second = write.call_args.args[-1]
    assert write.call_count == 1
    assert shots_first == shots_second  # same seed, same shots
    out = capsys.readouterr().out
    assert "Seed: 7" in out
    assert out.index("Action analyzed (1/2): a.MP4") < out.index("Action analyzed (2/2): b.MP4")


def test_write_project_interrupt_leaves_no_kdenlive(tmp_path):
    catalog = make_catalog(20.0)
    with mock.patch.object(auto_beat.os, "replace", side_effect=KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            auto_beat.write_project(str(tmp_path / "out.kdenlive"), "m.mp3", catalog,
                                    [0.0, 2.0, 4.0], 4.0, [(0, None)])
    assert list(tmp_path.glob("*.kdenlive")) == []
    assert list(tmp_path.glob("*.tmp")) == []


def test_write_project_atomic_write_succeeds(tmp_path):
    catalog = make_catalog(20.0)
    out = str(tmp_path / "out.kdenlive")
    auto_beat.write_project(out, "m.mp3", catalog, [0.0, 2.0, 4.0], 4.0, [(0, None)])
    assert os.path.isfile(out)
    assert list(tmp_path.glob("*.tmp")) == []


def test_main_exit_130_flushes_then_hard_exits():
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py", "-d", "x"]), \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=130), \
         mock.patch.object(auto_beat.sys, "stdout") as stdout, \
         mock.patch.object(auto_beat.sys, "stderr") as stderr, \
         mock.patch.object(auto_beat.os, "_exit") as hard_exit, \
         mock.patch.object(auto_beat.sys, "exit") as soft_exit:
        hard_exit.side_effect = SystemExit(130)
        with pytest.raises(SystemExit):
            auto_beat.main()
    stdout.flush.assert_called_once()
    stderr.flush.assert_called_once()
    hard_exit.assert_called_once_with(130)
    soft_exit.assert_not_called()


def test_main_normal_code_uses_sys_exit():
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py", "-d", "x"]), \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=0), \
         mock.patch.object(auto_beat.os, "_exit") as hard_exit, \
         mock.patch.object(auto_beat.sys, "exit") as soft_exit:
        auto_beat.main()
    soft_exit.assert_called_once_with(0)
    hard_exit.assert_not_called()


# ---- AC-P3-2 / AC-P3-3: duration overrides in the written XML ---------

def parse_project(tmp_path, shots, cuts=(0.0, 2.0, 5.0), audio=5.0, catalog=None, name="out"):
    """Writes a project with hard cuts and returns the parsed XML root."""
    import xml.etree.ElementTree as ET
    catalog = catalog if catalog is not None else make_catalog(20.0)
    out = str(tmp_path / f"{name}.kdenlive")
    auto_beat.write_project(out, "m.mp3", catalog, list(cuts), audio,
                           [(0, None)] * (len(cuts) - 1), shots)
    return ET.parse(out).getroot()


def video_entries(root):
    """The <entry> clips of track V1 (playlists 2 and 3 of tractor1)."""
    entries = []
    for playlist in root.findall(".//playlist"):
        if playlist.get("id") in ("playlist2", "playlist3"):
            entries.extend(playlist.findall("entry"))
    return entries


def video_blanks(root):
    blanks = []
    for playlist in root.findall(".//playlist"):
        if playlist.get("id") in ("playlist2", "playlist3"):
            blanks.extend(playlist.findall("blank"))
    return blanks


def test_write_project_excluded_shot_writes_n_minus_1_clips(tmp_path):
    root = parse_project(tmp_path, [(0, 0.0), None])  # 2 shots, one excluded
    assert len(video_entries(root)) == 1
    # MD-27: the excluded slot is covered by the previous clip — zero <blank>,
    # and the single entry spans the whole song (AC-44/AC-47: contiguous, no hole)
    assert video_blanks(root) == []
    (entry,) = video_entries(root)
    assert int(entry.get("out")) - int(entry.get("in")) + 1 == auto_beat.sec_to_frames(5.0)


def test_write_project_override_frames_match_duration(tmp_path):
    root = parse_project(tmp_path, [(0, 1.0, 1.5), (0, 3.0, 2.0)])
    entries = video_entries(root)
    assert len(entries) == 2
    for entry, expected in zip(entries, (1.5, 2.0)):
        frames = int(entry.get("out")) - int(entry.get("in")) + 1
        assert frames == auto_beat.sec_to_frames(expected)


def test_write_project_shortened_shot_leaves_correct_blank(tmp_path):
    root = parse_project(tmp_path, [(0, 0.0, 1.0), (0, 3.0, 2.0)])
    # the gap left by the shortened first shot, up to the next cut — MD-27 covers
    # only excluded (None) slots, a deliberate shortening of a kept shot keeps its <blank>
    assert [int(b.get("length")) for b in video_blanks(root)] == [
        auto_beat.sec_to_frames(2.0) - auto_beat.sec_to_frames(1.0)]
    assert len(video_entries(root)) == 2


def test_write_project_lengthened_into_excluded_slot(tmp_path):
    root = parse_project(tmp_path, [(0, 0.0, 3.5), None])  # shot 1 excluded: shot 0 covers it
    (entry,) = video_entries(root)
    # MD-27: the covering pass extends over the whole excluded run, not only the override
    assert int(entry.get("out")) - int(entry.get("in")) + 1 == auto_beat.sec_to_frames(5.0)
    assert video_blanks(root) == []


def test_write_project_lengthened_past_kept_neighbour_clamped_no_overlap(tmp_path):
    root = parse_project(tmp_path, [(0, 0.0, 4.5), (0, 3.0, 2.0)])
    first, second = video_entries(root)
    # clamped to its own slot: it ends at the next cut, so no overlap with the kept shot
    assert int(first.get("out")) - int(first.get("in")) + 1 == auto_beat.sec_to_frames(2.0)
    assert int(first.get("out")) == auto_beat.sec_to_frames(2.0) - 1
    assert int(second.get("in")) >= 0


def test_write_project_clamps_clip_length_to_source(tmp_path):
    root = parse_project(tmp_path, [(0, 0.0, 30.0)], cuts=(0.0, 10.0), audio=10.0,
                         catalog=make_catalog(2.0))
    (entry,) = video_entries(root)
    frames = auto_beat.sec_to_frames(2.0)
    assert int(entry.get("in")) == 0
    assert int(entry.get("out")) == frames - 1  # clamped to the source, not beyond


def test_write_project_legacy_2tuple_matches_override_at_slot_duration(tmp_path):
    legacy = parse_project(tmp_path, [(0, 1.0), (0, 3.0)], name="legacy")
    explicit = parse_project(tmp_path, [(0, 1.0, 2.0), (0, 3.0, 3.0)], name="explicit")
    attrs = lambda root: [(e.get("producer"), e.get("in"), e.get("out"))
                         for e in video_entries(root)]
    assert attrs(legacy) == attrs(explicit)  # 2-tuples behave exactly as v1.1.0


def test_p3_ac33_write_project_before_extended_triplet_clamps_in_at_zero(tmp_path):
    # D19/D20: a BEFORE-extended triplet may carry a negative start; write_project
    # keeps its max(0, ...) as second line of defense (ITSO R-1): in >= 0, no overlap.
    root = parse_project(tmp_path, [(0, -1.0, 3.0), (0, 4.0, 2.0)])
    first, second = video_entries(root)
    assert int(first.get("in")) == 0
    assert int(first.get("out")) == auto_beat.sec_to_frames(2.0) - 1  # own slot only
    assert int(second.get("in")) >= 0


# ---- P4-no-gap-reallocation: MD-27 covering pass, zero <blank> on V1 --------

def test_p4_middle_excluded_slot_covered_contiguous_zero_blank(tmp_path):
    cuts = (0.0, 2.0, 5.0, 8.0)
    root = parse_project(tmp_path, [(0, 0.0), None, (1, 1.0)], cuts=cuts, audio=8.0,
                         catalog=make_catalog(20.0, 20.0))
    assert video_blanks(root) == []  # the middle excluded slot is covered (AC-44/AC-47)
    entries = video_entries(root)
    assert len(entries) == 2
    # frame-level contiguity: the kept coverage equals the whole song duration
    total = auto_beat.sec_to_frames(8.0)
    assert sum(int(e.get("out")) - int(e.get("in")) + 1 for e in entries) == total


def test_p4_leading_excluded_slot_stretches_first_kept_clip_to_zero(tmp_path):
    root = parse_project(tmp_path, [None, (1, 2.0)], catalog=make_catalog(20.0, 20.0))
    assert video_blanks(root) == []
    (entry,) = video_entries(root)
    assert int(entry.get("out")) - int(entry.get("in")) + 1 == auto_beat.sec_to_frames(5.0)


def test_p4_trailing_excluded_run_extends_last_kept_clip_to_song_end(tmp_path):
    cuts = (0.0, 2.0, 5.0, 8.0)
    root = parse_project(tmp_path, [(0, 0.0), (1, 1.0), None], cuts=cuts, audio=8.0,
                         catalog=make_catalog(20.0, 20.0))
    assert video_blanks(root) == []
    entries = video_entries(root)
    assert len(entries) == 2
    assert sum(int(e.get("out")) - int(e.get("in")) + 1 for e in entries) == auto_beat.sec_to_frames(8.0)


def test_p4_covering_clamped_to_source_frames_never_writes_past_the_source(tmp_path):
    # footage shorter than the song: the extension clamps at the source frames
    # (the UI blocks this case with « Couverture impossible » before writing)
    root = parse_project(tmp_path, [(0, 0.0), None], catalog=make_catalog(2.0))
    (entry,) = video_entries(root)
    assert int(entry.get("out")) - int(entry.get("in")) + 1 == auto_beat.sec_to_frames(2.0)
    assert int(entry.get("in")) == 0
    assert video_blanks(root) == []


def test_p4_same_shots_twice_byte_identical_project(tmp_path):
    # the covering pass is a pure function of the shots: same seed, same bytes
    shots = [(0, 0.0), None, (1, 1.0)]
    cuts = [0.0, 2.0, 5.0, 8.0]
    with mock.patch.object(auto_beat.uuid, "uuid4",
                           return_value=types.SimpleNamespace(hex="fixedhex")), \
         mock.patch.object(auto_beat.time, "time", return_value=1234567.0):
        first = str(tmp_path / "first.kdenlive")
        second = str(tmp_path / "second.kdenlive")
        auto_beat.write_project(first, "m.mp3", make_catalog(20.0, 20.0), cuts, 8.0,
                                [(0, None)] * 3, shots)
        auto_beat.write_project(second, "m.mp3", make_catalog(20.0, 20.0), cuts, 8.0,
                                [(0, None)] * 3, shots)
    assert open(first, "rb").read() == open(second, "rb").read()


# ---- P5-auto-beat-wiring: D11 dispatch, MD-6 -r/--resume, E10, SEC-3 ----

def test_ffmpeg_i_always_carries_protocol_whitelist():
    with mock.patch.object(auto_beat.subprocess, "run") as run:
        run.return_value = types.SimpleNamespace(returncode=0, stderr=b"", stdout=b"")
        auto_beat.read_keyframes("v.MP4", gpu=False)
        cmd = run.call_args.args[0]
        assert cmd[cmd.index("-i") - 2:cmd.index("-i")] == ["-protocol_whitelist", "file,pipe"]
        run.reset_mock()
        auto_beat.creation_date("v.MP4")
        cmd = run.call_args.args[0]
        assert cmd[cmd.index("-i") - 2:cmd.index("-i")] == ["-protocol_whitelist", "file,pipe"]


def test_load_launcher_none_without_display():
    fake = types.ModuleType("launcher_ui")
    fake.display_available = lambda: False
    with mock.patch.dict(sys.modules, {"launcher_ui": fake}):
        assert auto_beat.load_launcher() is None


def test_load_launcher_returns_module_with_display():
    fake = types.ModuleType("launcher_ui")
    fake.display_available = lambda: True
    with mock.patch.dict(sys.modules, {"launcher_ui": fake}):
        assert auto_beat.load_launcher() is fake


def test_main_no_args_opens_launcher_and_runs_chosen_config():
    config = types.SimpleNamespace(folder="F", music="M", resume="p.kdenlive",
                                   seed=5, preview=True)
    launcher = types.SimpleNamespace(show_launcher=lambda: config)
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py"]), \
         mock.patch.object(auto_beat, "load_launcher", return_value=launcher), \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=0) as gen, \
         mock.patch.object(auto_beat.sys, "exit") as soft_exit:
        auto_beat.main()
    gen.assert_called_once_with("F", "M", None, 5, True, resume="p.kdenlive")
    soft_exit.assert_called_once_with(0)


def test_main_no_args_cancel_exits_0_and_writes_nothing():
    launcher = types.SimpleNamespace(show_launcher=lambda: None)
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py"]), \
         mock.patch.object(auto_beat, "load_launcher", return_value=launcher), \
         mock.patch.object(auto_beat, "generate_kdenlive") as gen, \
         mock.patch.object(auto_beat.sys, "exit") as soft_exit:
        auto_beat.main()
    gen.assert_not_called()
    soft_exit.assert_called_once_with(0)


def test_main_with_args_never_opens_launcher():
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py", "-d", "x"]), \
         mock.patch.object(auto_beat, "load_launcher") as load, \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=0), \
         mock.patch.object(auto_beat.sys, "exit"):
        auto_beat.main()
    load.assert_not_called()


def test_main_no_args_headless_falls_back_to_default_cli_run(capsys):
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py"]), \
         mock.patch.object(auto_beat, "load_launcher", return_value=None), \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=0) as gen, \
         mock.patch.object(auto_beat.sys, "exit") as soft_exit:
        auto_beat.main()
    gen.assert_called_once_with(auto_beat.WORKING_FOLDER, auto_beat.MUSIC_FILE)
    assert "No display available: falling back to the default CLI run." in capsys.readouterr().out
    soft_exit.assert_called_once_with(0)


def make_stub_dir(tmp_path):
    """Stub modules for cv2/librosa/numpy, so a subprocess can import auto_beat."""
    for name in ("cv2", "librosa", "numpy"):
        (tmp_path / f"{name}.py").write_text("")
    return str(tmp_path)


def run_cli_script(tmp_path, *argv, code=None):
    """Runs auto_beat.py (or a -c snippet) in a subprocess with stubbed heavy deps."""
    env = dict(os.environ, PYTHONPATH=make_stub_dir(tmp_path))
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if code is not None:
        cmd = [sys.executable, "-c", code]
    else:
        cmd = [sys.executable, os.path.join(project_root, "auto_beat.py"), *argv]
    return subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=project_root)


def test_help_census_lists_exactly_the_nine_pinned_options(tmp_path):
    res = run_cli_script(tmp_path, "--help")
    assert res.returncode == 0
    flat = " ".join(res.stdout.split())  # the usage line may wrap at the terminal width
    assert ("usage: auto_beat.py [-h] [-d DIR] [-m MUSIC] [-o OUTPUT] "
            "[--seed SEED] [-p] [-r PROJECT] [-l SECONDS] [-v]") in flat
    assert len(auto_beat.build_parser()._actions) == 9  # -h plus 8 options (-l since v1.6.0)


def test_seed_not_an_int_and_unknown_option_exit_2(tmp_path):
    assert run_cli_script(tmp_path, "--seed", "abc").returncode == 2
    assert run_cli_script(tmp_path, "--nope").returncode == 2


def expected_version_line():
    """The single stdout line -v must print: "montage_beat " + stripped VERSION."""
    with open(auto_beat.VERSION_PATH, encoding="utf-8") as handle:
        return "montage_beat " + handle.read().strip() + "\n"


def test_version_flags_print_one_line_exit_0_empty_stderr(tmp_path):
    for flag in ("-v", "--version"):
        res = run_cli_script(tmp_path, flag)
        assert res.returncode == 0
        assert res.stdout == expected_version_line()  # exactly one line
        assert res.stderr == ""


def test_version_flag_short_circuits_other_options_and_writes_nothing(tmp_path):
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for name in ("cv2", "librosa", "numpy"):
        (stubs / f"{name}.py").write_text("")
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ, PYTHONPATH=str(stubs))
    res = subprocess.run([sys.executable, os.path.join(project_root, "auto_beat.py"),
                          "-v", "-d", str(workdir), "-m", "song.mp3"],
                         capture_output=True, text=True, env=env, cwd=str(workdir))
    assert res.returncode == 0
    assert res.stdout == expected_version_line()
    assert res.stderr == ""
    assert list(workdir.iterdir()) == []  # nothing written, no launcher fallback line


def test_read_version_validates_content_and_falls_back(tmp_path):
    version_file = tmp_path / "VERSION"
    assert auto_beat.read_version(str(version_file)) == "unknown"  # missing
    version_file.write_text("v1.2.3\n")
    assert auto_beat.read_version(str(version_file)) == "v1.2.3"
    for invalid in ("1.4.1\n", "v1.4\n", "v1.4.1-rc1\n", "garbage\n", ""):
        version_file.write_text(invalid)
        assert auto_beat.read_version(str(version_file)) == "unknown"


def test_version_flag_without_valid_version_file_prints_unknown(tmp_path):
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    for name in ("auto_beat.py", "project_io.py"):
        shutil.copy(os.path.join(project_root, name), sandbox / name)
    env = dict(os.environ, PYTHONPATH=make_stub_dir(tmp_path))
    res = subprocess.run([sys.executable, str(sandbox / "auto_beat.py"), "-v"],
                         capture_output=True, text=True, env=env, cwd=str(sandbox))
    assert res.returncode == 0
    assert res.stdout == "montage_beat unknown\n"  # VERSION missing next to the copy
    assert res.stderr == ""
    (sandbox / "VERSION").write_text("not-a-version\n")
    res = subprocess.run([sys.executable, str(sandbox / "auto_beat.py"), "--version"],
                         capture_output=True, text=True, env=env, cwd=str(sandbox))
    assert res.returncode == 0
    assert res.stdout == "montage_beat unknown\n"  # VERSION invalid
    assert res.stderr == ""


def test_version_string_never_enters_a_subprocess_argv():
    # SEC-8/SEC-9 grep guard: the version is printed, never used in a command context
    with open(auto_beat.__file__, encoding="utf-8") as handle:
        for lineno, line in enumerate(handle, 1):
            if "APP_VERSION" in line or "read_version" in line:
                assert "subprocess" not in line, f"line {lineno}: version near a subprocess call"
                assert "command" not in line, f"line {lineno}: version near a command list"


def test_import_auto_beat_never_imports_tkinter(tmp_path):
    res = run_cli_script(tmp_path, code="import sys, auto_beat; "
                                         "sys.exit(1 if 'tkinter' in sys.modules else 0)")
    assert res.returncode == 0, res.stderr


def make_resumable_project(tmp_path):
    """Writes a real .kdenlive (with real media files) that project_io can load."""
    folder = tmp_path / "footage"
    folder.mkdir()
    (folder / "a.MP4").write_text("")
    (folder / "b.MP4").write_text("")
    (folder / "m.mp3").write_text("")
    catalog = [{"path": str(folder / "a.MP4"), "duration": 20.0, "action": [2.0]},
               {"path": str(folder / "b.MP4"), "duration": 20.0, "action": [5.0]}]
    cuts = [0.0, 3.0, 6.0]
    shots = [(0, 1.0, 2.5), None]  # one duration override, one excluded slot
    project_path = str(folder / f"{auto_beat.OUTPUT_NAME}_v01.kdenlive")
    auto_beat.write_project(project_path, str(folder / "m.mp3"), catalog, cuts, 6.0,
                           [(0, None)] * (len(cuts) - 1), shots)
    return folder, cuts, project_path


def v1_signature(path):
    """The V1 track content of a project: entries and blanks, in timeline order."""
    import xml.etree.ElementTree as ET
    root = ET.parse(path).getroot()
    signature = []
    for playlist in root.findall(".//playlist"):
        if playlist.get("id") in ("playlist2", "playlist3"):
            for child in playlist:
                if child.tag == "entry":
                    signature.append(("entry", child.get("producer"),
                                      child.get("in"), child.get("out")))
                elif child.tag == "blank":
                    signature.append(("blank", child.get("length")))
    return signature


def test_resume_writes_new_version_with_identical_v1_and_source_byte_identical(tmp_path):
    folder, cuts, project_path = make_resumable_project(tmp_path)
    with open(project_path, "rb") as handle:
        before = handle.read()
    patches = analysis_patches()
    with patches[0], patches[1], patches[2], patches[3]:
        code = auto_beat.generate_kdenlive(str(folder), "m.mp3", resume=project_path, seed=3)
    assert code == 0
    with open(project_path, "rb") as handle:
        assert handle.read() == before  # MD-1: the source project is never modified
    written = [p for p in os.listdir(folder) if p.endswith(".kdenlive")]
    assert sorted(written) == [f"{auto_beat.OUTPUT_NAME}_v01.kdenlive",
                               f"{auto_beat.OUTPUT_NAME}_v02.kdenlive"]  # D12: new _vNN
    new_path = str(folder / f"{auto_beat.OUTPUT_NAME}_v02.kdenlive")
    assert v1_signature(new_path) == v1_signature(project_path)  # AC-20: identical V1 entries


def test_resume_invalid_project_is_soft_error_e9(tmp_path, capsys):
    make_video_folder(tmp_path)
    bad = tmp_path / "bad.kdenlive"
    bad.write_text("<not-mlt/>")
    with mock.patch.object(auto_beat, "creation_date", return_value=""):
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", resume=str(bad)) == 0
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", resume=str(bad), preview=True) == 2
    out = capsys.readouterr().out
    assert f"Cannot resume: '{bad}' is not a readable Kdenlive project." in out
    assert "Traceback" not in out
    assert [p.name for p in tmp_path.glob("*.kdenlive")] == ["bad.kdenlive"]  # nothing written


def test_resume_with_preview_opens_prefilled_and_confirm_writes(tmp_path):
    folder, cuts, project_path = make_resumable_project(tmp_path)
    captured = {}

    def fake_show(catalog_, cuts_, beat_times, music_path, shots, **kwargs):
        captured["initial"] = kwargs.get("initial")
        return list(kwargs["initial"])  # Confirm as-is

    ui = types.SimpleNamespace(show_preview=fake_show)
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "analyze_beats",
                           return_value=(cuts, 6.0, [0.0, 1.0])), \
         mock.patch.object(auto_beat, "find_action_moments", return_value=(20.0, [2.0, 5.0])), \
         mock.patch.object(auto_beat, "choose_transitions", return_value=[(0, None)]), \
         mock.patch.object(auto_beat, "write_project") as write:
        code = auto_beat.generate_kdenlive(str(folder), "m.mp3", resume=project_path,
                                            preview=True, seed=1)
    assert code == 0
    initial = captured["initial"]
    assert len(initial) == 2 and initial[1] is None  # excluded slot restored
    assert len(initial[0]) == 3 and initial[0][0] == 0  # (video, start, duration override)
    write.assert_called_once()
    assert write.call_args.args[-1] == initial  # confirmed state goes to write_project


def test_launcher_seed_reproducible_across_no_args_runs(tmp_path):
    make_video_folder(tmp_path)
    config = types.SimpleNamespace(folder=str(tmp_path), music="m.mp3",
                                   resume=None, seed=11, preview=True)
    launcher = types.SimpleNamespace(show_launcher=lambda: config)
    ui = types.SimpleNamespace(show_preview=lambda catalog, cuts, bt, mp, shots, **k: list(shots))
    patches = analysis_patches()
    seen = []
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py"]), \
         mock.patch.object(auto_beat, "load_launcher", return_value=launcher), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat.sys, "exit"), \
         patches[0], patches[1], patches[2], patches[3], \
         mock.patch.object(auto_beat, "write_project") as write:
        auto_beat.main()
        seen.append(write.call_args.args[-1])
        write.reset_mock()
        auto_beat.main()
        seen.append(write.call_args.args[-1])
    assert seen[0] is not None and seen[0] == seen[1]  # same seed, same shots via the GUI path


# ---- P3-auto-beat-wiring: AC-22 sentinel, resume-first prologue, fill mode,
# ---- transition slack, SEC-5/B-2 containment ----

def test_p3_ac22_dir_sentinel_none_with_explicit_help_and_metavar():
    import argparse
    parser = auto_beat.build_parser()
    assert parser.get_default("dir") is None  # AC-22: None sentinel
    action = next(a for a in parser._actions if "--dir" in a.option_strings)
    assert action.metavar == "DIR"  # unchanged
    assert action.help and action.help != argparse.SUPPRESS
    assert "%(default)s" not in action.help  # explicit string, never the default placeholder
    assert "folder containing the videos" in action.help


def test_p3_main_passes_none_dir_through_to_generate():
    with mock.patch.object(auto_beat.sys, "argv", ["auto_beat.py", "-r", "p.kdenlive"]), \
         mock.patch.object(auto_beat, "generate_kdenlive", return_value=0) as gen, \
         mock.patch.object(auto_beat.sys, "exit"):
        auto_beat.main()
    gen.assert_called_once_with(None, auto_beat.MUSIC_FILE, None, None, False, resume="p.kdenlive")


def test_p3_dir_none_without_resume_falls_back_to_working_folder(tmp_path, capsys):
    with mock.patch.object(auto_beat, "WORKING_FOLDER", str(tmp_path)):
        assert auto_beat.generate_kdenlive(None, "m.mp3") == 0  # E10 path preserved
    assert "No .MP4 video found in the folder!" in capsys.readouterr().out


def test_p3_ac23_resume_without_dir_or_music_end_to_end(tmp_path):
    folder, cuts, project_path = make_resumable_project(tmp_path)
    with open(project_path, "rb") as handle:
        before = handle.read()
    patches = analysis_patches()
    with patches[0], patches[1], patches[2], patches[3]:
        # no folder (None sentinel), music ignored: restored from chain_music
        code = auto_beat.generate_kdenlive(None, "whatever.mp3", resume=project_path, seed=3)
    assert code == 0
    with open(project_path, "rb") as handle:
        assert handle.read() == before  # AC-20: source byte-identical
    written = sorted(p.name for p in folder.glob("*.kdenlive"))
    assert written == [f"{auto_beat.OUTPUT_NAME}_v01.kdenlive",
                       f"{auto_beat.OUTPUT_NAME}_v02.kdenlive"]  # new _vNN in the derived folder
    new_path = str(folder / f"{auto_beat.OUTPUT_NAME}_v02.kdenlive")
    assert v1_signature(new_path) == v1_signature(project_path)  # identical V1 entries


def test_p3_resume_first_e9_priority_before_any_folder_error(tmp_path, capsys):
    bad = tmp_path / "bad.kdenlive"
    bad.write_text("<not-mlt/>")
    assert auto_beat.generate_kdenlive(None, "m.mp3", resume=str(bad)) == 0
    assert auto_beat.generate_kdenlive(None, "m.mp3", resume=str(bad), preview=True) == 2
    out = capsys.readouterr().out
    assert f"Cannot resume: '{bad}' is not a readable Kdenlive project." in out  # E9 message
    assert "not found" not in out  # E9 first: never a folder error when -d is omitted
    assert "Traceback" not in out
    assert [p.name for p in tmp_path.glob("*.kdenlive")] == ["bad.kdenlive"]  # nothing written


def test_p3_resume_derivation_failure_is_e9_nothing_written(tmp_path, capsys):
    folder, cuts, project_path = make_resumable_project(tmp_path)
    with mock.patch.object(auto_beat.project_io, "default_folder",
                           side_effect=auto_beat.project_io.ProjectLoadError("derivation failed")):
        assert auto_beat.generate_kdenlive(None, "m.mp3", resume=project_path) == 0
        assert auto_beat.generate_kdenlive(None, "m.mp3", resume=project_path, preview=True) == 2
    out = capsys.readouterr().out
    assert f"Cannot resume: '{project_path}' is not a readable Kdenlive project." in out
    assert "Traceback" not in out
    assert [p.name for p in folder.glob("*.kdenlive")] == [f"{auto_beat.OUTPUT_NAME}_v01.kdenlive"]


def test_p3_exit_code_1_music_too_short_with_preview(tmp_path):
    make_video_folder(tmp_path)
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=types.SimpleNamespace()), \
         mock.patch.object(auto_beat, "analyze_beats", return_value=([0.0], 0.5, [0.0])), \
         mock.patch.object(auto_beat, "find_action_moments", return_value=(20.0, [2.0])), \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True) == 1
    write.assert_not_called()


def test_p3_fill_mode_draws_only_none_slots_and_keeps_overrides():
    catalog = make_catalog(30, 30, action=(2.0, 8.0, 15.0))
    durations = [2.0] * 4
    shots = [(0, 2.0), None, (1, 5.0, 2.5), None]  # kept shot with a duration override
    filled = auto_beat.fill_shots(catalog, durations, shots, song_duration=8.0)
    assert filled[0] == (0, 2.0)          # kept shots untouched
    assert filled[2] == (1, 5.0, 2.5)       # duration overrides untouched (D4)
    assert filled[1] is not None and filled[3] is not None  # only the None slots drawn
    covered = sum(d for d, s in zip(durations, filled) if s is not None)
    assert covered >= 8.0  # stopping rule: kept coverage reached the song length


def test_p3_fill_mode_no_overfill_when_already_covered():
    catalog = make_catalog(30, 30, action=(2.0, 8.0))
    durations = [2.0, 2.0]
    shots = [(0, 1.0), (1, 2.0)]  # everything kept: covers the whole song
    assert auto_beat.fill_shots(catalog, durations, shots, song_duration=4.0) == shots  # 0 draws


def test_p3_fill_mode_deterministic_stop_when_nothing_fits():
    catalog = make_catalog(30, 30, action=())  # no action moment: no valid draw
    shots = [(0, 1.0), None]
    filled = auto_beat.fill_shots(catalog, [2.0, 2.0], shots, song_duration=4.0)
    assert filled == [(0, 1.0), None]  # first full pass filled zero slots: stop (Trou restant)


def test_p3_fill_mode_skips_slots_shorter_than_min_duration():
    catalog = make_catalog(30, 30, action=(2.0, 8.0, 15.0))
    shots = [None, (0, 1.0)]
    filled = auto_beat.fill_shots(catalog, [0.5, 2.0], shots, song_duration=2.5)
    assert filled[0] is None  # 0.5s < MIN_DURATION: never drawn


def test_p3_regenerate_callback_freezes_fill_signature(tmp_path):
    make_video_folder(tmp_path)
    captured = {}

    def fake_show(catalog_, cuts_, beat_times, music_path, shots, **kwargs):
        captured["regenerate"] = kwargs["regenerate"]
        return list(shots)

    ui = types.SimpleNamespace(show_preview=fake_show)
    patches = analysis_patches()
    with patches[0], patches[1], patches[2], patches[3], \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "write_project"):
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=True, seed=1) == 0
    regenerate = captured["regenerate"]
    catalog = make_catalog(30, 30, action=(2.0, 8.0, 15.0))
    durations = [3.0, 3.0]
    current = [(0, 1.0), None]
    assert len(regenerate(current, mode="all", rejected=[{(0, 1.0)}, set()])) == len(durations)
    filled = regenerate(current, mode="fill")  # frozen signature consumed by the preview
    assert filled[0] == (0, 1.0) and filled[1] is not None


def test_p3_mix_stays_within_slack_band_and_shot_grid_intact(tmp_path):
    import xml.etree.ElementTree as ET
    cuts = [0.0, 2.0, 4.0, 6.0]
    shots = [(0, 1.0), (1, 2.0), (0, 5.0)]
    transitions = [(12, None), (18, "linear_x.pgm")]
    out = str(tmp_path / "slack.kdenlive")
    auto_beat.write_project(out, "m.mp3", make_catalog(20.0, 20.0), cuts, 6.0,
                            transitions, shots)
    root = ET.parse(out).getroot()
    # rebuild the shots exactly as auto_beat.write_project does, to know each mix
    positions = [auto_beat.sec_to_frames(c) for c in cuts]
    mixes = [t for t in root.findall(".//tractor[@id='tractor1']/transition")]
    assert len(mixes) == 2
    for n, mix in enumerate(mixes):
        half = int(next(p.text for p in mix.findall("property")
                        if p.get("name") == "kdenlive:mixcut"))
        cut = positions[n + 1]  # mix n straddles cut n+1
        mix_in, mix_out = int(mix.get("in")), int(mix.get("out"))
        assert cut - half <= mix_in <= cut + half  # D17: inside the slack band
        assert cut - half <= mix_out <= cut + half
        assert mix_out - mix_in + 1 == 2 * half
    # grid intact: undo the mix shift (same convention as project_io) and the
    # shot positions are exactly the beat-grid cuts (D10)
    entry_positions = []
    for playlist in root.findall(".//playlist"):
        if playlist.get("id") in ("playlist2", "playlist3"):
            position = 0
            for child in playlist:
                if child.tag == "blank":
                    position += int(child.get("length"))
                elif child.tag == "entry":
                    entry_positions.append(position)
                    position += int(child.get("out")) - int(child.get("in")) + 1
    for mix in mixes:
        half = int(next(p.text for p in mix.findall("property")
                        if p.get("name") == "kdenlive:mixcut"))
        mix_in = int(mix.get("in"))
        entry_positions = [p + half if p == mix_in else p for p in entry_positions]
    assert sorted(entry_positions) == positions[:-1]  # shots exactly on the beat grid


def test_regression_B2_relative_output_o_contained(tmp_path):
    # a relative -o escaping the video folder is rejected before any write
    with pytest.raises(ValueError):
        auto_beat.output_path_for(str(tmp_path), "../escape")
    with pytest.raises(ValueError):
        auto_beat.output_path_for(str(tmp_path), "sub/../../escape")
    # a relative -o staying inside is accepted
    assert auto_beat.output_path_for(str(tmp_path), "sub/mine") == \
        str(tmp_path / "sub" / "mine.kdenlive")
    # a full absolute path is kept as is
    outside = str(tmp_path / "elsewhere" / "abs")
    assert auto_beat.output_path_for(str(tmp_path), outside) == outside + ".kdenlive"


def test_p3_generate_rejects_escaping_output_before_any_write(tmp_path, capsys):
    make_video_folder(tmp_path)
    patches = analysis_patches()
    # No real window: without this stub the preview run opens tkinter and waits for a click
    ui = types.SimpleNamespace(show_preview=lambda catalog, cuts, bt, mp, shots, **k: list(shots))
    with patches[0], patches[1], patches[2], patches[3], \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "write_project") as write:
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", output="../escape") == 0
        assert auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", output="../escape",
                                            preview=True) == 2
    write.assert_not_called()
    out = capsys.readouterr().out
    assert "resolves outside the video folder" in out
    assert not (tmp_path.parent / "escape.kdenlive").exists()  # nothing written, no makedirs


def test_regression_exclusion_single_candidate_not_redrawn():
    catalog = make_catalog(30, action=(1.0,))
    assert auto_beat.fill_shots(catalog, [3.0], [None], 3.0, rejected=[{(0, 1.0)}]) == [None]


def test_pick_shot_never_returns_rejected_candidate():
    catalog = make_catalog(60, action=(2.0, 8.0, 15.0))
    starts, total = auto_beat.catalog_layout(catalog)
    for _ in range(200):
        draw = auto_beat.pick_shot(catalog, starts, total, 0, 1, 3.0, 0.0, rejected={(0, 8.0)})
        assert draw in [(0, 2.0), (0, 15.0)]


def test_pick_shot_all_rejected_without_fallback_returns_none():
    catalog = make_catalog(30, action=(2.0,))
    starts, total = auto_beat.catalog_layout(catalog)
    assert auto_beat.pick_shot(catalog, starts, total, 0, 1, 3.0, 0.0,
                               allow_fallback=False, rejected={(0, 2.0)}) is None


def test_pick_shot_all_rejected_with_fallback_still_returns_tuple():
    catalog = make_catalog(30, action=(2.0,))
    starts, total = auto_beat.catalog_layout(catalog)
    assert isinstance(auto_beat.pick_shot(catalog, starts, total, 0, 1, 3.0, 0.0,
                                          rejected={(0, 2.0)}), tuple)


def test_reroll_shot_honours_rejected_and_defaults_unchanged():
    catalog = make_catalog(60, action=(2.0, 8.0))
    shots = [(0, 2.0)]
    for _ in range(50):
        assert auto_beat.reroll_shot(catalog, [3.0], shots, 0, rejected={(0, 2.0)}) == (0, 8.0)
    random.seed(5)
    plain = auto_beat.reroll_shot(catalog, [3.0], shots, 0)
    random.seed(5)
    assert auto_beat.reroll_shot(catalog, [3.0], shots, 0, rejected=None) == plain


def test_fill_shots_same_seed_with_empty_or_none_rejected():
    catalog = make_catalog(30, 30, action=(2.0, 8.0, 15.0))
    results = []
    for rejected in (None, [], [set(), set()]):
        random.seed(3)
        results.append(auto_beat.fill_shots(catalog, [3.0, 3.0], [(0, 1.0), None], 6.0,
                                            rejected=rejected))
    assert results[0] == results[1] == results[2]


class FakeProgress:
    """Progress window double recording every call into a shared event list."""

    def __init__(self, events, cancel_after_pumps=None):
        self.events = events
        self.cancelled = False
        self.pumps = 0
        self.cancel_after_pumps = cancel_after_pumps

    def set_stage(self, label):
        self.events.append(("stage", label))

    def set_progress(self, done, total, detail=""):
        self.events.append(("progress", done, total))

    def pump(self):
        self.pumps += 1
        if self.cancel_after_pumps is not None and self.pumps >= self.cancel_after_pumps:
            self.cancelled = True

    def close(self):
        self.events.append(("close",))


def run_preview(tmp_path, progress, show, find=None, preview=True):
    (tmp_path / "a.MP4").write_text("")
    (tmp_path / "m.mp3").write_text("")
    ui = types.SimpleNamespace(show_preview=show)
    with mock.patch.object(auto_beat, "creation_date", return_value=""), \
         mock.patch.object(auto_beat.shutil, "which", return_value="ffmpeg"), \
         mock.patch.object(auto_beat, "load_preview", return_value=ui), \
         mock.patch.object(auto_beat, "load_progress", return_value=progress) as loader, \
         mock.patch.object(auto_beat, "analyze_beats",
                           return_value=([0.0, 3.0, 6.0], 6.0, [0.0, 1.0])), \
         mock.patch.object(auto_beat, "find_action_moments",
                           side_effect=find or (lambda v: (20.0, [2.0, 5.0]))), \
         mock.patch.object(auto_beat, "choose_transitions", return_value=[(0, None)]), \
         mock.patch.object(auto_beat, "write_project") as write:
        code = auto_beat.generate_kdenlive(str(tmp_path), "m.mp3", preview=preview, seed=1)
    return code, write, loader


def test_ac21_import_does_not_pull_progress_ui_or_tkinter():
    code = ("import sys, importlib\n"
            "from unittest import mock\n"
            "for n in ('cv2', 'librosa', 'numpy'):\n"
            "    try:\n"
            "        importlib.import_module(n)\n"
            "    except ImportError:\n"
            "        sys.modules[n] = mock.MagicMock()\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import auto_beat\n"
            "sys.exit(1 if 'progress_ui' in sys.modules or 'tkinter' in sys.modules else 0)\n")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    result = subprocess.run([sys.executable, "-c", code, root], capture_output=True)
    assert result.returncode == 0, result.stderr.decode()


def real_load_progress():
    """Calls the real loader, bypassing the autouse patch."""
    return REAL_LOAD_PROGRESS()


def test_load_progress_returns_window_or_none():
    fake = types.ModuleType("progress_ui")
    window = object()
    fake.open_progress = lambda: window
    with mock.patch.dict(sys.modules, {"progress_ui": fake}):
        assert real_load_progress() is window
    fake.open_progress = lambda: None
    with mock.patch.dict(sys.modules, {"progress_ui": fake}):
        assert real_load_progress() is None
    with mock.patch.dict(sys.modules, {"progress_ui": None}):  # ImportError on import
        assert real_load_progress() is None


@pytest.mark.parametrize("preview,window", [(True, True), (True, False), (False, True), (False, False)])
def test_ac22_preview_and_display_matrix(tmp_path, preview, window):
    events = []
    progress = FakeProgress(events) if window else None
    code, write, loader = run_preview(
        tmp_path, progress, lambda catalog, cuts, bt, mp, shots, **k: list(shots), preview=preview)
    assert code == 0
    if preview:
        loader.assert_called_once()
    else:
        loader.assert_not_called()  # never opened without --preview
    assert bool(events) == (preview and window)
    write.assert_called_once()


def test_ac23_cancel_returns_130_and_writes_nothing(tmp_path, capsys):
    events = []
    progress = FakeProgress(events, cancel_after_pumps=1)
    release = threading.Event()

    def slow(video):
        release.wait(5)
        return (20.0, [2.0, 5.0])

    shown = []
    with mock.patch.object(auto_beat, "ThreadPoolExecutor") as pool_cls:
        pool = pool_cls.return_value
        pool.submit.side_effect = lambda fn, v: concurrent.futures.Future()  # never completes
        code, write, _ = run_preview(tmp_path, progress, lambda *a, **k: shown.append(1), find=slow)
    release.set()
    assert code == 130
    write.assert_not_called()
    assert not shown
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    assert "Analysis interrupted: no project written." in capsys.readouterr().out
    assert events[-1] == ("close",)


def test_ac24_pump_called_on_timeouts_and_result_matches(tmp_path, capsys):
    futures = [concurrent.futures.Future() for _ in range(2)]
    timeouts = []

    def fake_result(timeout=None):
        timeouts.append(timeout)
        if len(timeouts) < 3:
            raise concurrent.futures.TimeoutError
        return (9.0, [1.0])

    futures[0].result = fake_result
    futures[1].set_result((8.0, [2.0]))
    progress = FakeProgress([])
    videos = ["a.MP4", "b.MP4"]
    with mock.patch.object(auto_beat, "creation_date", return_value=""):
        with_window = auto_beat._collect(futures, videos, progress)
        log_with = capsys.readouterr().out
        plain = [concurrent.futures.Future() for _ in range(2)]
        plain[0].set_result((9.0, [1.0]))
        plain[1].set_result((8.0, [2.0]))
        without = auto_beat._collect(plain, videos)
        log_without = capsys.readouterr().out
    assert progress.pumps == 2
    assert with_window == without == [(9.0, [1.0]), (8.0, [2.0])]
    assert log_with == log_without
    assert ("progress", 2, 2) in progress.events


@pytest.mark.parametrize("path", ["normal", "cancel", "exception"])
def test_ac25_close_happens_before_show_preview(tmp_path, path):
    events = []
    progress = FakeProgress(events)

    def show(catalog, cuts, bt, mp, shots, **k):
        events.append(("show",))
        return list(shots)

    if path == "normal":
        code, _, _ = run_preview(tmp_path, progress, show)
        assert code == 0
        assert events.index(("close",)) < events.index(("show",))
    elif path == "cancel":
        progress.cancelled = True
        with mock.patch.object(auto_beat, "_collect", side_effect=KeyboardInterrupt):
            code, _, _ = run_preview(tmp_path, progress, show)
        assert code == 130
        assert events.count(("close",)) == 1 and ("show",) not in events
    else:
        with mock.patch.object(auto_beat, "_collect", side_effect=RuntimeError("boom")):
            with pytest.raises(RuntimeError):
                run_preview(tmp_path, progress, show)
        assert events.count(("close",)) == 1 and ("show",) not in events


def test_stages_are_announced_in_order(tmp_path):
    events = []
    run_preview(tmp_path, FakeProgress(events), lambda catalog, cuts, bt, mp, shots, **k: list(shots))
    stages = [e[1] for e in events if e[0] == "stage"]
    assert stages == ["Analyse de la musique", "Détection des temps",
                      "Analyse des vidéos", "Choix des transitions"]


def test_ac26_load_progress_is_patched_for_every_test():
    assert auto_beat.load_progress() is None  # the autouse fixture is active
