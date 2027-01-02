"""Tests of launcher_ui.py that need no display (pure helpers, mocked tkinter)."""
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
    sys.modules["tkinter.filedialog"] = _tk.filedialog

import launcher_ui  # noqa: E402


class FakeVar:
    """Minimal stand-in for tk.StringVar/BooleanVar in behavior tests."""

    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


def make_window(defaults=None):
    """Builds a LauncherWindow with tkinter/ttk/filedialog and the pool mocked out."""
    ttk_mock = mock.MagicMock()
    ttk_mock.Button.side_effect = lambda *a, **k: mock.MagicMock(name=f"button:{k.get('text')}")
    ttk_mock.Entry.side_effect = lambda *a, **k: mock.MagicMock(name="entry")
    ttk_mock.Radiobutton.side_effect = lambda *a, **k: mock.MagicMock(name=f"radio:{k.get('text')}")
    ttk_mock.Checkbutton.side_effect = lambda *a, **k: mock.MagicMock(name="check")
    ttk_mock.Label.side_effect = lambda *a, **k: mock.MagicMock(name="label")
    ttk_mock.LabelFrame.side_effect = lambda *a, **k: mock.MagicMock(name=f"group:{k.get('text')}")
    ttk_mock.Frame.side_effect = lambda *a, **k: mock.MagicMock(name="frame")
    tk_mock = mock.MagicMock()
    tk_mock.StringVar.side_effect = lambda value="": FakeVar(value)
    tk_mock.BooleanVar.side_effect = lambda value=False: FakeVar(value)
    root = mock.MagicMock()
    root.after.side_effect = lambda ms, cb: f"after:{ms}"
    pool = mock.MagicMock()
    filedialog_mock = mock.MagicMock()
    with mock.patch.object(launcher_ui, "tk", tk_mock), \
         mock.patch.object(launcher_ui, "ttk", ttk_mock), \
         mock.patch.object(launcher_ui, "filedialog", filedialog_mock), \
         mock.patch.object(launcher_ui, "ThreadPoolExecutor", return_value=pool):
        window = launcher_ui.LauncherWindow(root, defaults)
    window.pool = pool
    window.root = root
    window.tk_mock = tk_mock
    window.mock_ttk = ttk_mock
    window.filedialog_mock = filedialog_mock
    return window, root, pool


def set_fields(window, folder="", music="", resume="",
               seed_mode=launcher_ui.RANDOM_MODE, seed="", preview=True):
    window.folder_var = FakeVar(folder)
    window.music_var = FakeVar(music)
    window.resume_var = FakeVar(resume)
    window.seed_mode_var = FakeVar(seed_mode)
    window.seed_var = FakeVar(seed)
    window.preview_var = FakeVar(preview)


def footage(tmp_path):
    """A folder with one video and one music file; returns (folder, music name)."""
    (tmp_path / "clip_a.MP4").write_bytes(b"video")
    (tmp_path / "song.mp3").write_bytes(b"audio")
    return str(tmp_path), "song.mp3"


def make_project(tmp_path, name="montage_v01"):
    """A minimal valid .kdenlive project (document 1.1) over the folder's media.

    Returns (project path, video path, music path); the folder of the videos
    is tmp_path itself, so project_io.default_folder derives it.
    """
    folder, _ = footage(tmp_path)
    video = str(tmp_path / "clip_a.MP4")
    music = str(tmp_path / "song.mp3")
    xml = (
        '<mlt>'
        '<playlist id="main_bin">'
        '<property name="kdenlive:docproperties.version">1.1</property>'
        '</playlist>'
        f'<chain id="chain0"><property name="resource">{video}</property>'
        '<property name="kdenlive:id">0</property></chain>'
        f'<chain id="chain_music"><property name="resource">{music}</property>'
        '<property name="kdenlive:id">1</property></chain>'
        '<playlist id="playlist0"><entry producer="chain0" in="0" out="24"/></playlist>'
        '<tractor id="tractor1"><track producer="playlist0"/></tractor>'
        '</mlt>'
    )
    path = tmp_path / f"{name}.kdenlive"
    path.write_text(xml, encoding="utf-8")
    return str(path), video, music


# ---- display_available ---------------------------------------------------

def test_display_available_false_on_tclerror():
    with mock.patch.object(launcher_ui.tk, "Tk", side_effect=launcher_ui.tk.TclError("no display")):
        assert launcher_ui.display_available() is False


def test_display_available_true_and_destroys_root():
    root = mock.MagicMock()
    with mock.patch.object(launcher_ui.tk, "Tk", return_value=root):
        assert launcher_ui.display_available() is True
    root.destroy.assert_called_once()


# ---- pure helpers --------------------------------------------------------

def test_check_folder_classifies(tmp_path):
    assert launcher_ui.check_folder("") == "missing"
    assert launcher_ui.check_folder(str(tmp_path / "nope")) == "missing"
    empty = tmp_path / "empty"
    empty.mkdir()
    assert launcher_ui.check_folder(str(empty)) == "empty"
    folder, _ = footage(tmp_path)
    assert launcher_ui.check_folder(folder) == "ok"


def test_music_exists_full_path_or_name_in_folder(tmp_path):
    folder, music = footage(tmp_path)
    assert launcher_ui.music_exists(folder, os.path.join(folder, music)) is True
    assert launcher_ui.music_exists(folder, music) is True
    assert launcher_ui.music_exists(folder, "other.mp3") is False


@pytest.mark.parametrize("text, expected", [
    ("42", 42), (" 7 ", 7), ("-3", -3), ("", None), ("abc", None), ("4.2", None), (None, None),
])
def test_parse_seed(text, expected):
    assert launcher_ui.parse_seed(text) == expected


@pytest.mark.parametrize("kwargs, expected", [
    (dict(folder="", folder_status="unchecked", music="", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R1),
    (dict(folder="/f", folder_status="checking", music="m.mp3", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R8),
    (dict(folder="/f", folder_status="missing", music="m.mp3", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R2),
    (dict(folder="/f", folder_status="empty", music="m.mp3", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R3),
    (dict(folder="/f", folder_status="ok", music="", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R4),
    (dict(folder="/f", folder_status="ok", music="gone.mp3", resume="",
           seed_mode=launcher_ui.RANDOM_MODE, seed_text=""), launcher_ui.C_R5),
])
def test_launch_blocker_reasons(kwargs, expected):
    assert launcher_ui.launch_blocker(**kwargs) == expected


def test_launch_blocker_resume_and_seed_reasons(tmp_path):
    folder, music = footage(tmp_path)
    assert launcher_ui.launch_blocker(
        folder, "ok", music, "/nope.kdenlive",
        launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R6
    invalid = tmp_path / "broken.kdenlive"
    invalid.write_bytes(b"<mlt/>")  # present but not a readable project: C-R6 too
    assert launcher_ui.launch_blocker(
        folder, "ok", music, str(invalid),
        launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R6
    assert launcher_ui.launch_blocker(
        folder, "ok", music, "",
        launcher_ui.SEED_MODE, "abc") == launcher_ui.C_R7


def test_launch_blocker_none_when_all_valid(tmp_path):
    folder, music = footage(tmp_path)
    project, _, _ = make_project(tmp_path)
    assert launcher_ui.launch_blocker(folder, "ok", music, project,
                                       launcher_ui.SEED_MODE, "42") is None
    assert launcher_ui.launch_blocker(folder, "ok", music, "",
                                       launcher_ui.RANDOM_MODE, "") is None


# ---- P4: resume without paths (MD-11) -------------------------------------

def test_P4_1_resume_only_is_launchable_without_folder_or_music(tmp_path):
    project, _, _ = make_project(tmp_path)
    # Acceptance: no C-R1/C-R4 when only a valid resume file is present.
    for status in ("ok", "unchecked"):
        assert launcher_ui.launch_blocker(
            "", status, "", project,
            launcher_ui.RANDOM_MODE, "") is None
    assert launcher_ui.launch_blocker(
        "", "ok", "", project, launcher_ui.SEED_MODE, "42") is None


def test_P4_2_clearing_the_resume_reengages_C_R1_and_C_R4(tmp_path):
    project, _, _ = make_project(tmp_path)
    assert launcher_ui.launch_blocker(
        "", "unchecked", "", "", launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R1
    assert launcher_ui.launch_blocker(
        "/f", "ok", "", "", launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R4
    # the same inputs become launchable once a valid resume is present
    assert launcher_ui.launch_blocker(
        "", "ok", "", project, launcher_ui.RANDOM_MODE, "") is None
    assert launcher_ui.launch_blocker(
        "/f", "ok", "", project, launcher_ui.RANDOM_MODE, "") is None


def test_P4_2_derived_folder_problems_block_in_resume_mode(tmp_path):
    project, _, _ = make_project(tmp_path)
    assert launcher_ui.launch_blocker(
        "", "checking", "", project, launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R8
    assert launcher_ui.launch_blocker(
        "", "missing", "", project, launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R2
    assert launcher_ui.launch_blocker(
        "", "empty", "", project, launcher_ui.RANDOM_MODE, "") == launcher_ui.C_R3


def test_state_for_resume_mode_maps_derived_folder_triggers(tmp_path):
    project, _, _ = make_project(tmp_path)
    assert launcher_ui.state_for(launcher_ui.C_R2, resume=True) == launcher_ui.L11
    assert launcher_ui.state_for(launcher_ui.C_R3, resume=True) == launcher_ui.L12
    assert launcher_ui.state_for(None, resume=True) == launcher_ui.L7
    assert launcher_ui.state_for(launcher_ui.C_R6, resume=True) == launcher_ui.L5
    # without a resume the classic wordings are unchanged
    assert launcher_ui.state_for(launcher_ui.C_R2) == launcher_ui.L2
    assert launcher_ui.state_for(launcher_ui.C_R3) == launcher_ui.L3


def test_load_resume_validates_the_project(tmp_path):
    project, _, _ = make_project(tmp_path)
    assert launcher_ui.load_resume("") is None
    assert launcher_ui.load_resume("/nope.kdenlive") is None
    broken = tmp_path / "broken.kdenlive"
    broken.write_bytes(b"<mlt/>")
    assert launcher_ui.load_resume(str(broken)) is None
    state = launcher_ui.load_resume(project)
    assert state is not None and state.path == os.path.abspath(project)


def test_catalog_note_L13_only_without_any_matching_video(tmp_path):
    project, video, _ = make_project(tmp_path)
    state = launcher_ui.load_resume(project)
    assert launcher_ui.catalog_note(os.path.dirname(video), state) == ""
    empty = tmp_path / "empty"
    empty.mkdir()
    assert launcher_ui.catalog_note(str(empty), state) == launcher_ui.L13
    assert launcher_ui.catalog_note(str(empty), None) == ""


def test_P4_3_valid_resume_prefills_folder_and_music_readonly(tmp_path):
    project, video, music = make_project(tmp_path)
    window, _, _ = make_window()
    set_fields(window, resume=project)
    window.apply_resume()
    assert window.folder_var.get() == os.path.realpath(os.path.dirname(video))
    assert window.music_var.get() == music
    window.folder_entry.state.assert_called_with(["readonly"])
    window.music_entry.state.assert_called_with(["readonly"])
    folder_captions = [c.kwargs.get("text") for c in window.folder_group.configure.call_args_list]
    music_captions = [c.kwargs.get("text") for c in window.music_group.configure.call_args_list]
    assert f"{launcher_ui.FOLDER_GROUP} — {launcher_ui.RESUME_NOTE}" in folder_captions
    assert f"{launcher_ui.MUSIC_GROUP} — {launcher_ui.RESUME_NOTE}" in music_captions
    # clearing the resume restores editable entries and the plain captions
    set_fields(window, resume="")
    window.apply_resume()
    window.folder_entry.state.assert_called_with(["!readonly"])
    window.music_entry.state.assert_called_with(["!readonly"])
    assert launcher_ui.FOLDER_GROUP in [
        c.kwargs.get("text") for c in window.folder_group.configure.call_args_list]
    assert launcher_ui.MUSIC_GROUP in [
        c.kwargs.get("text") for c in window.music_group.configure.call_args_list]


def test_P4_7_resume_flow_needs_zero_mandatory_fields(tmp_path):
    project, _, _ = make_project(tmp_path)
    window, root, pool = make_window()
    set_fields(window, resume=project, seed_mode=launcher_ui.SEED_MODE, seed="42")
    window.apply_resume()
    window.folder_status = "ok"  # the derived folder checked out
    window.refresh()
    assert window.status.configure.call_args.kwargs["text"] == launcher_ui.L7
    window.launch()
    assert window.result == launcher_ui.LauncherConfig(
        folder=None, music=None, resume=project, seed=42, preview=True)
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    root.destroy.assert_called_once()


@pytest.mark.parametrize("blocker, expected", [
    (None, launcher_ui.L7),
    (launcher_ui.C_R1, launcher_ui.L10),
    (launcher_ui.C_R2, launcher_ui.L2),
    (launcher_ui.C_R3, launcher_ui.L3),
    (launcher_ui.C_R4, launcher_ui.L4),
    (launcher_ui.C_R5, launcher_ui.L4),
    (launcher_ui.C_R6, launcher_ui.L5),
    (launcher_ui.C_R7, launcher_ui.L6),
    (launcher_ui.C_R8, launcher_ui.L1),
])
def test_state_for_wordings(blocker, expected):
    assert launcher_ui.state_for(blocker) == expected
    assert launcher_ui.state_for(blocker, launching=True) == launcher_ui.L8


def test_P4_5_states_census_is_fourteen_and_reasons_eight_distinct_french_texts():
    assert len(launcher_ui.STATES) == 14 and len(set(launcher_ui.STATES)) == 14
    assert (launcher_ui.L11, launcher_ui.L12, launcher_ui.L13) == launcher_ui.STATES[-3:]
    assert len(launcher_ui.DISABLED_REASONS) == 8 and len(set(launcher_ui.DISABLED_REASONS)) == 8
    for text in launcher_ui.STATES + launcher_ui.DISABLED_REASONS:
        assert isinstance(text, str) and text.strip()


# ---- window construction: census, tab order, defaults --------------------

def test_control_census_five_groups_plus_launch_cancel_about():
    window, _, _ = make_window()
    group_texts = [c.kwargs.get("text") for c in window.mock_ttk.LabelFrame.call_args_list]
    assert group_texts == [launcher_ui.FOLDER_GROUP, launcher_ui.MUSIC_GROUP,
                           launcher_ui.RESUME_GROUP, launcher_ui.DRAW_GROUP,
                           launcher_ui.LENGTH_GROUP, launcher_ui.PREVIEW_GROUP]
    button_texts = [c.kwargs.get("text") for c in window.mock_ttk.Button.call_args_list]
    assert button_texts == [launcher_ui.BROWSE, launcher_ui.BROWSE, launcher_ui.BROWSE,
                             launcher_ui.LAUNCH, launcher_ui.CANCEL, launcher_ui.ABOUT]
    assert launcher_ui.census_ok(window)


def test_authored_tab_order_has_fourteen_slots():
    window, _, _ = make_window()
    assert window.tab_order == [window.folder_entry, window.folder_browse,
                                window.music_entry, window.music_browse,
                                window.resume_entry, window.resume_browse,
                                window.random_radio, window.seed_radio, window.seed_entry,
                                window.length_box, window.preview_check,
                                window.launch_button, window.cancel_button, window.about_button]
    assert len(window.tab_order) == launcher_ui.TAB_SLOTS == 14


# ---- P2-about-gui: « À propos » (MD-25) ------------------------------------

def test_about_button_shows_version_dialog_once_with_exact_title_and_body():
    window, root, _ = make_window()
    fake_auto_beat = mock.MagicMock()
    fake_auto_beat.read_version.return_value = "v9.9.9"
    with mock.patch.dict(sys.modules, {"auto_beat": fake_auto_beat}), \
         mock.patch.object(launcher_ui, "messagebox") as messagebox_mock:
        window.about()
    messagebox_mock.showinfo.assert_called_once_with(
        launcher_ui.ABOUT_TITLE, "montage_beat\nVersion : v9.9.9", parent=root)
    assert launcher_ui.ABOUT == "À propos"
    assert launcher_ui.ABOUT_TITLE == "À propos de montage_beat"


def test_about_body_contains_the_version_file_string():
    window, root, _ = make_window()
    version_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                 "VERSION")
    with open(version_path, encoding="utf-8") as handle:
        version = handle.read().strip()
    fake_auto_beat = mock.MagicMock()
    fake_auto_beat.read_version.return_value = version
    with mock.patch.dict(sys.modules, {"auto_beat": fake_auto_beat}), \
         mock.patch.object(launcher_ui, "messagebox") as messagebox_mock:
        window.about()
    messagebox_mock.showinfo.assert_called_once_with(
        launcher_ui.ABOUT_TITLE, f"montage_beat\nVersion : {version}", parent=root)


def test_census_turns_red_on_a_planted_dead_control():
    window, _, _ = make_window()
    assert launcher_ui.census_ok(window)
    window.tab_order[5] = None  # planted dead control
    assert not launcher_ui.census_ok(window)


def test_window_title_escape_and_close_protocol():
    window, root, _ = make_window()
    root.title.assert_called_once_with(launcher_ui.WINDOW_TITLE)
    assert launcher_ui.WINDOW_TITLE == "Lancer un montage"
    root.protocol.assert_called_once_with("WM_DELETE_WINDOW", window.cancel)
    escape_binds = [c for c in root.bind.call_args_list if c.args[0] == "<Escape>"]
    assert len(escape_binds) == 1


def test_preview_checkbox_checked_by_default():
    window, _, _ = make_window()
    window.tk_mock.BooleanVar.assert_called_once_with(value=True)
    window2, _, _ = make_window(launcher_ui.LauncherConfig(
        folder="/f", music="m.mp3", resume=None, seed=42, preview=False))
    window2.tk_mock.StringVar.assert_any_call(value="42")
    window2.tk_mock.BooleanVar.assert_called_once_with(value=False)


def test_defaults_prefill_the_fields():
    defaults = launcher_ui.LauncherConfig(folder="/f", music="m.mp3",
                                          resume="/p.kdenlive", seed=42, preview=False)
    window, _, _ = make_window(defaults)
    values = [c.kwargs.get("value") for c in window.tk_mock.StringVar.call_args_list]
    assert values == ["/f", "m.mp3", "/p.kdenlive", launcher_ui.SEED_MODE, "42", ""]
    mode_values = [c.kwargs.get("value") for c in window.tk_mock.StringVar.call_args_list]
    assert launcher_ui.SEED_MODE in mode_values


# ---- browse handlers -----------------------------------------------------

def test_browse_folder_sets_field_and_schedules_async_check():
    window, root, pool = make_window()
    set_fields(window)
    window.filedialog_mock.askdirectory.return_value = "/footage"
    with mock.patch.object(launcher_ui, "filedialog", window.filedialog_mock):
        window.browse_folder()
    assert window.folder_var.get() == "/footage"
    pool.submit.assert_called_once_with(launcher_ui.check_folder, "/footage")
    root.after.assert_called_with(launcher_ui.POLL_MS, window.poll_check)
    assert window.folder_status == "checking"


def test_browse_folder_cancelled_dialog_changes_nothing():
    window, _, pool = make_window()
    set_fields(window, folder="/keep")
    window.filedialog_mock.askdirectory.return_value = ""
    with mock.patch.object(launcher_ui, "filedialog", window.filedialog_mock):
        window.browse_folder()
    assert window.folder_var.get() == "/keep"
    pool.submit.assert_not_called()


def test_browse_music_sets_field():
    window, _, _ = make_window()
    set_fields(window)
    window.filedialog_mock.askopenfilename.return_value = "/music/song.mp3"
    with mock.patch.object(launcher_ui, "filedialog", window.filedialog_mock):
        window.browse_music()
    assert window.music_var.get() == "/music/song.mp3"
    filetypes = window.filedialog_mock.askopenfilename.call_args.kwargs["filetypes"]
    assert any("*.mp3" in pattern for _, pattern in filetypes)


def test_browse_resume_sets_field_and_filters_kdenlive():
    window, _, _ = make_window()
    set_fields(window)
    window.filedialog_mock.askopenfilename.return_value = "/p/montage_v01.kdenlive"
    with mock.patch.object(launcher_ui, "filedialog", window.filedialog_mock):
        window.browse_resume()
    assert window.resume_var.get() == "/p/montage_v01.kdenlive"
    filetypes = window.filedialog_mock.askopenfilename.call_args.kwargs["filetypes"]
    assert ("Projet Kdenlive", "*.kdenlive") in filetypes


# ---- non-blocking folder check -------------------------------------------

def test_poll_check_waits_without_blocking_then_applies_result():
    window, root, pool = make_window()
    set_fields(window, folder="/footage")
    future = mock.MagicMock()
    future.done.return_value = False
    pool.submit.return_value = future
    window.schedule_check()
    future.result.assert_not_called()  # no synchronous .result() on the UI thread
    assert window.folder_status == "checking"
    window.poll_check()  # not done yet: reschedules, still no .result()
    assert root.after.call_count >= 2  # initial schedule + reschedule
    future.result.assert_not_called()
    future.done.return_value = True
    future.result.return_value = "ok"
    window.poll_check()
    assert window.folder_status == "ok"
    future.result.assert_called_once()


# ---- refresh: states, disabled reasons, control states ------------------

def test_refresh_shows_reason_text_and_disables_launch(tmp_path):
    window, _, _ = make_window()
    set_fields(window, folder="/f", music="", seed_mode=launcher_ui.RANDOM_MODE)
    window.folder_status = "ok"
    window.refresh()
    assert window.status.configure.call_args.kwargs["text"] == launcher_ui.L4
    assert window.reason.configure.call_args.kwargs["text"] == launcher_ui.C_R4
    window.launch_button.state.assert_called_with(["disabled"])


def test_refresh_ready_enables_launch_and_clears_reason(tmp_path):
    window, _, _ = make_window()
    folder, music = footage(tmp_path)
    set_fields(window, folder=folder, music=music)
    window.folder_status = "ok"
    window.refresh()
    assert window.status.configure.call_args.kwargs["text"] == launcher_ui.L7
    assert window.reason.configure.call_args.kwargs["text"] == ""
    window.launch_button.state.assert_called_with(["!disabled"])


def test_seed_entry_disabled_in_random_mode_enabled_in_seed_mode(tmp_path):
    window, _, _ = make_window()
    folder, music = footage(tmp_path)
    set_fields(window, folder=folder, music=music, seed_mode=launcher_ui.RANDOM_MODE)
    window.folder_status = "ok"
    window.refresh()
    window.seed_entry.state.assert_called_with(["disabled"])
    set_fields(window, folder=folder, music=music, seed_mode=launcher_ui.SEED_MODE, seed="42")
    window.refresh()
    window.seed_entry.state.assert_called_with(["!disabled"])


# ---- Lancer / Annuler -----------------------------------------------------

def test_launch_returns_config_with_entered_params(tmp_path):
    window, root, pool = make_window()
    folder, music = footage(tmp_path)
    set_fields(window, folder=folder, music=music,
               seed_mode=launcher_ui.SEED_MODE, seed="42", preview=True)
    window.folder_status = "ok"
    window.launch()
    assert window.result == launcher_ui.LauncherConfig(
        folder=folder, music=music, resume=None, seed=42, preview=True)
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    root.destroy.assert_called_once()


def test_launch_with_valid_resume_passes_folder_and_music_as_none(tmp_path):
    project, _, _ = make_project(tmp_path)
    window, root, pool = make_window()
    set_fields(window, resume=project, seed_mode=launcher_ui.SEED_MODE, seed="42")
    window.folder_status = "ok"
    window.launch()
    assert window.result.resume == project
    assert window.result.folder is None  # derived by the resume-first prologue
    assert window.result.music is None   # restored from chain_music
    root.destroy.assert_called_once()


def test_launch_random_draw_returns_seed_none(tmp_path):
    window, _, _ = make_window()
    folder, music = footage(tmp_path)
    set_fields(window, folder=folder, music=music, seed_mode=launcher_ui.RANDOM_MODE, preview=False)
    window.folder_status = "ok"
    window.launch()
    assert window.result.seed is None
    assert window.result.resume is None
    assert window.result.preview is False


def test_launch_blocked_does_nothing(tmp_path):
    window, root, pool = make_window()
    set_fields(window, folder="", music="")
    window.launch()
    assert window.result is None
    root.destroy.assert_not_called()
    pool.shutdown.assert_not_called()


def test_cancel_returns_none_and_tears_down():
    window, root, pool = make_window()
    window.cancel()
    assert window.result is None
    assert window.status.configure.call_args.kwargs["text"] == launcher_ui.L9
    pool.shutdown.assert_called_once_with(wait=False, cancel_futures=True)
    root.destroy.assert_called_once()
    window.close()  # idempotent
    root.destroy.assert_called_once()
    pool.shutdown.assert_called_once()


def test_escape_binding_cancels():
    window, root, _ = make_window()
    escape_callback = next(c for c in root.bind.call_args_list
                           if c.args[0] == "<Escape>").args[1]
    escape_callback(None)
    assert window.result is None
    root.destroy.assert_called_once()


def test_no_pipeline_action_before_launch():
    assert not hasattr(launcher_ui, "subprocess")  # the launcher runs no pipeline at all


# ---- show_launcher --------------------------------------------------------

def test_show_launcher_returns_config_and_closes():
    window = mock.MagicMock(result=launcher_ui.LauncherConfig(
        folder="/f", music="m.mp3", resume=None, seed=None, preview=True))
    root = mock.MagicMock()
    with mock.patch.object(launcher_ui.tk, "Tk", return_value=root), \
         mock.patch.object(launcher_ui, "LauncherWindow", return_value=window) as cls:
        result = launcher_ui.show_launcher()
    assert result == window.result
    cls.assert_called_once_with(root, None)
    root.mainloop.assert_called_once()
    window.close.assert_called_once()


def test_show_launcher_cancel_returns_none_and_closes():
    window = mock.MagicMock(result=None)
    root = mock.MagicMock()
    with mock.patch.object(launcher_ui.tk, "Tk", return_value=root), \
         mock.patch.object(launcher_ui, "LauncherWindow", return_value=window):
        assert launcher_ui.show_launcher() is None
    window.close.assert_called_once()


def test_show_launcher_closes_on_ctrl_c():
    window = mock.MagicMock()
    root = mock.MagicMock()
    root.mainloop.side_effect = KeyboardInterrupt
    with mock.patch.object(launcher_ui.tk, "Tk", return_value=root), \
         mock.patch.object(launcher_ui, "LauncherWindow", return_value=window):
        with pytest.raises(KeyboardInterrupt):
            launcher_ui.show_launcher()
    window.close.assert_called_once()  # teardown on every exit path
