"""Tests of project_io.py: read-only resume of a .kdenlive project (spec v1.2.0)."""
import importlib
import os
import subprocess
import sys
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
import project_io  # noqa: E402


def make_catalog(tmp_path, *names, duration=20.0):
    catalog = []
    for name in names:
        path = tmp_path / name
        path.write_text("")
        catalog.append({"path": str(path), "duration": duration, "action": [1.0]})
    return catalog


def write_sample(tmp_path, shots, cuts=(0.0, 2.0, 5.0), audio=5.0, transitions=None,
                 catalog=None, name="proj"):
    """Writes a project with auto_beat.write_project and returns (path, catalog, music)."""
    catalog = catalog if catalog is not None else make_catalog(tmp_path, "a.MP4", "b.MP4")
    music = str(tmp_path / "m.mp3")
    (tmp_path / "m.mp3").write_text("")
    if transitions is None:
        transitions = [(0, None)] * (len(cuts) - 1)
    out = str(tmp_path / f"{name}.kdenlive")
    auto_beat.write_project(out, music, catalog, list(cuts), audio, transitions, shots)
    return out, catalog, music


def load_shots(path, catalog, cuts, fps=auto_beat.FPS):
    project = project_io.load_project(path)
    return project, project_io.shots_from_project(project, catalog, list(cuts), fps)


def close(actual, expected, tol=0.02):
    """Float comparison without pytest.approx (numpy is stubbed in this env).

    One frame at 59.94 fps is ~16.7 ms, so the tolerance is one frame.
    """
    assert abs(actual - expected) < tol, f"{actual} != {expected}"
    return True


# ---- Round-trip: write_project -> load_project -> identical entries --------

def test_round_trip_legacy_2tuples(tmp_path):
    out, catalog, music = write_sample(tmp_path, [(0, 1.0), (1, 2.0)])
    before = open(out, "rb").read()
    project, shots = load_shots(out, catalog, [0.0, 2.0, 5.0])
    assert shots[0][0] == 0 and close(shots[0][1], 1.0)
    assert len(shots[0]) == 2  # slot length: legacy 2-tuple, no override
    assert shots[1][0] == 1 and close(shots[1][1], 2.0)
    assert project.music_path == music
    assert project.videos == [item["path"] for item in catalog]
    assert open(out, "rb").read() == before  # read-only: source byte-identical


def test_round_trip_excluded_slot_and_duration_override(tmp_path):
    cuts = [0.0, 2.0, 5.0, 8.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), None, (1, 1.0, 1.5)], cuts=cuts, audio=8.0)
    project, shots = load_shots(out, catalog, cuts)
    assert len(shots) == 3
    # MD-27: shot 0 was extended over the excluded slot at write time, so the
    # resume sees its full span as a 3-tuple override (AC-42)
    assert shots[0][0] == 0 and close(shots[0][1], 0.0) and len(shots[0]) == 3
    close(shots[0][2], 5.0)  # covers slots 0 and 1: [0, 5 s)
    assert shots[1] is None  # excluded slot round-trips as None
    assert shots[2][0] == 1 and close(shots[2][1], 1.0)
    close(shots[2][2], 1.5)  # entry length != slot: 3-tuple override
    assert len(project.entries) == 2  # N-1 clips for N slots with one excluded


def test_round_trip_override_filling_excluded_slot(tmp_path):
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0, 3.5), None], cuts=cuts, audio=5.0)
    _, shots = load_shots(out, catalog, cuts)
    close(shots[0][2], 5.0)  # MD-27: lengthened over the whole excluded slot
    assert shots[1] is None


def test_round_trip_with_dissolve_mixes(tmp_path):
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), (0, 1.0)], cuts=cuts,
                                   transitions=[(12, None), (12, None)])
    _, shots = load_shots(out, catalog, cuts)
    # mixes are derived, not parsed back: the entries align with the slots again
    assert shots[0][0] == 0 and close(shots[0][1], 0.0) and len(shots[0]) == 2
    assert shots[1][0] == 0 and close(shots[1][1], 1.0) and len(shots[1]) == 2


# ---- P4-resume-roundtrip: BEFORE-extended 3-tuples survive resume (AC-31/AC-33, MD-20) ----

def test_round_trip_before_extended_triplet(tmp_path):
    # Mirror of the preview confirm() after a BEFORE extension: (0, 1.5, 2.5), end fixed at 4.0 s
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 1.5, 2.5), None], cuts=cuts, audio=5.0)
    before = open(out, "rb").read()
    _, shots = load_shots(out, catalog, cuts)
    assert len(shots) == 2
    assert shots[0][0] == 0
    assert len(shots[0]) == 3  # still a D4 3-tuple override, not a legacy 2-tuple
    close(shots[0][1], 1.5)  # start moved back, within one frame
    close(shots[0][2], 5.0)  # MD-27: extended over the excluded slot to the song end
    assert shots[1] is None  # the excluded slot stays empty
    assert open(out, "rb").read() == before  # read-only: source byte-identical


def test_round_trip_before_extended_clamped_at_zero(tmp_path):
    # BEFORE clamp at début == 0: the partial step is absorbed into the duration
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0, 2.3), None], cuts=cuts, audio=5.0)
    before = open(out, "rb").read()
    _, shots = load_shots(out, catalog, cuts)
    assert shots[0][0] == 0 and close(shots[0][1], 0.0) and len(shots[0]) == 3
    close(shots[0][2], 5.0)  # MD-27: covers the excluded slot too
    assert shots[1] is None
    assert open(out, "rb").read() == before


def test_round_trip_before_triplet_with_negative_start_clamps_to_zero(tmp_path):
    # AC-33: write_project clamps début >= 0 for a BEFORE-extended triplet
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, -0.5, 2.5), None], cuts=cuts, audio=5.0)
    _, shots = load_shots(out, catalog, cuts)
    assert shots[0][0] == 0 and close(shots[0][1], 0.0) and len(shots[0]) == 3
    close(shots[0][2], 5.0)  # MD-27: covers the excluded slot too
    assert shots[1] is None


def test_round_trip_before_extension_never_overlaps_a_kept_slot(tmp_path):
    # AC-33: an override never crosses a kept shot, it is capped at its own slot
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.5, 2.5), (1, 2.0)], cuts=cuts, audio=5.0)
    _, shots = load_shots(out, catalog, cuts)
    assert shots[0][0] == 0 and close(shots[0][1], 0.5)
    assert len(shots[0]) == 2  # capped at the 2.0 s slot: legacy 2-tuple, no overlap
    assert shots[1][0] == 1 and close(shots[1][1], 2.0)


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


def test_p4_round_trip_reallocated_project_is_lossless(tmp_path):
    # AC-42: a project written with a reallocated (covered) excluded slot
    # resumes to the same plan, and re-writing that state reproduces the same V1
    cuts = [0.0, 2.0, 5.0]
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), None], cuts=cuts, audio=5.0)
    before = open(out, "rb").read()
    assert v1_signature(out) == [("entry", "chain0", "0", str(auto_beat.sec_to_frames(5.0) - 1))]
    _, shots = load_shots(out, catalog, cuts)
    assert shots[1] is None                      # the covered slot resumes as excluded
    assert len(shots[0]) == 3 and shots[0][0] == 0
    close(shots[0][1], 0.0)
    close(shots[0][2], 5.0)                      # the extension persisted as an override
    out2, _, _ = write_sample(tmp_path, shots, cuts=cuts, audio=5.0, name="proj2")
    assert v1_signature(out2) == v1_signature(out)  # lossless: identical V1 content
    assert open(out, "rb").read() == before         # read-only: source byte-identical


# ---- Rejections: malformed / foreign / hostile documents (E9, SEC-1..4) ----

def test_missing_file_raises():
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project("/nonexistent/dir/proj.kdenlive")


def test_directory_raises(tmp_path):
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(tmp_path))


def test_not_xml_raises(tmp_path):
    path = tmp_path / "bad.kdenlive"
    path.write_text("this is not XML at all")
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(path))


def test_foreign_root_raises(tmp_path):
    path = tmp_path / "foreign.kdenlive"
    path.write_text("<x><playlist id='main_bin'/></x>")
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(path))


def test_wrong_document_version_raises(tmp_path):
    out, _, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    text = open(out, encoding="utf-8").read()
    path = tmp_path / "v99.kdenlive"
    path.write_text(text.replace(
        '<property name="kdenlive:docproperties.version">1.1</property>',
        '<property name="kdenlive:docproperties.version">9.9</property>'))
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(path))


def test_doctype_rejected_fail_closed(tmp_path):
    path = tmp_path / "doctype.kdenlive"
    path.write_text('<?xml version="1.0"?><!DOCTYPE mlt [<!ENTITY a "b">]>'
                    "<mlt><playlist id='main_bin'>"
                    '<property name="kdenlive:docproperties.version">1.1</property>'
                    "</playlist></mlt>")
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(path))


def test_billion_laughs_and_external_entity_rejected(tmp_path):
    path = tmp_path / "laughs.kdenlive"
    path.write_text(
        '<?xml version="1.0"?><!DOCTYPE mlt [\n'
        '<!ENTITY a "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa">\n'
        '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">\n'
        '<!ENTITY xxe SYSTEM "file:///etc/passwd">\n'
        ']>\n<mlt><playlist id="main_bin">'
        '<property name="kdenlive:docproperties.version">1.1</property>'
        '<property name="xxe">&xxe;</property></playlist></mlt>')
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(str(path))


def test_size_cap_rejected(tmp_path):
    out, _, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    with mock.patch.object(project_io, "MAX_PROJECT_BYTES", 10):
        with pytest.raises(project_io.ProjectLoadError):
            project_io.load_project(out)


def _rewrite_resource(tmp_path, out, old, new, name="patched"):
    text = open(out, encoding="utf-8").read()
    assert old in text
    path = tmp_path / f"{name}.kdenlive"
    path.write_text(text.replace(old, new))
    return str(path)


def test_scheme_resource_never_decoded(tmp_path):
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    patched = _rewrite_resource(tmp_path, out, catalog[0]["path"].replace("\\", "/"),
                                "file:///etc/passwd.mp4")
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(patched)


def test_relative_resource_rejected(tmp_path):
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    patched = _rewrite_resource(tmp_path, out, catalog[0]["path"].replace("\\", "/"), "a.MP4")
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(patched)


def test_dead_resource_path_rejected(tmp_path):
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    dead = str(tmp_path / "gone.MP4")
    patched = _rewrite_resource(tmp_path, out, catalog[0]["path"].replace("\\", "/"), dead)
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(patched)


def test_non_media_resource_rejected(tmp_path):
    out, catalog, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    patched = _rewrite_resource(tmp_path, out, catalog[0]["path"].replace("\\", "/"),
                                str(tmp_path / "notes.txt"))
    with pytest.raises(project_io.ProjectLoadError):
        project_io.load_project(patched)


def test_traversal_clipname_reduced_to_basename(tmp_path):
    out, _, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    patched = _rewrite_resource(tmp_path, out, "Ski montage", "../../../../etc/evil")
    project = project_io.load_project(patched)
    assert project.name == "evil"  # SEC-4: XML-derived names are basename-only


def test_xml_basename():
    assert project_io.xml_basename("../../x/y.MP4") == "y.MP4"
    assert project_io.xml_basename("C:\\videos\\a.MP4") == "a.MP4"
    assert project_io.xml_basename("plain") == "plain"


# ---- shots_from_project: catalog mapping -----------------------------------

def test_shots_from_project_unknown_video_raises(tmp_path):
    out, _, _ = write_sample(tmp_path, [(0, 0.0), (1, 1.0)])
    other = make_catalog(tmp_path, "z.MP4")
    project = project_io.load_project(out)
    with pytest.raises(project_io.ProjectLoadError):
        project_io.shots_from_project(project, other, [0.0, 2.0, 5.0], auto_beat.FPS)


def test_shots_from_project_basename_fallback_warns(tmp_path, capsys):
    out, catalog, _ = write_sample(tmp_path, [(0, 1.0), (1, 2.0)])
    os.makedirs(tmp_path / "elsewhere", exist_ok=True)
    moved = make_catalog(tmp_path / "elsewhere", "a.MP4", "b.MP4")
    project = project_io.load_project(out)
    shots = project_io.shots_from_project(project, moved, [0.0, 2.0, 5.0], auto_beat.FPS)
    assert [s[0] for s in shots] == [0, 1]
    assert "by file name only" in capsys.readouterr().out


def test_import_pulls_no_tkinter():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = "import sys, project_io; sys.exit(1 if 'tkinter' in sys.modules else 0)"
    result = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True)
    assert result.returncode == 0, result.stderr.decode()


# ---- default_folder: derived footage folder (D14, SEC-6) -------------------

def test_default_folder_common_parent(tmp_path):
    # P2-1: videos spread under one tree -> their common parent, not the project dir
    rushes = tmp_path / "rushes"
    (rushes / "deep").mkdir(parents=True)
    catalog = make_catalog(rushes, "a.MP4") + make_catalog(rushes / "deep", "b.MP4")
    holder = tmp_path / "holder"
    holder.mkdir()
    out, _, _ = write_sample(holder, [(0, 0.0), (1, 1.0)], catalog=catalog, name="proj")
    project = project_io.load_project(out)
    folder = project_io.default_folder(project)
    assert folder == os.path.realpath(str(rushes))
    assert folder != os.path.realpath(str(holder))  # the fallback is not used


def test_default_folder_single_video(tmp_path):
    # P2-2: one video -> its own folder, even when the project sits elsewhere
    catalog = make_catalog(tmp_path, "only.MP4")
    holder = tmp_path / "holder"
    holder.mkdir()
    out, _, _ = write_sample(holder, [(0, 0.0)], cuts=(0.0, 2.0), audio=2.0,
                             catalog=catalog, name="solo")
    project = project_io.load_project(out)
    assert project_io.default_folder(project) == os.path.realpath(str(tmp_path))


def test_default_folder_mixed_roots_fall_back(tmp_path):
    # P2-3: paths without a common root -> fallback dirname(project.path)
    holder = tmp_path / "holder"
    holder.mkdir()
    state = project_io.ProjectState(path=str(holder / "p.kdenlive"), name="p",
                                    music_path="",
                                    videos=["C:\\rushes\\a.mp4", "D:\\rushes\\b.mp4"],
                                    entries=[])
    assert project_io.default_folder(state) == os.path.realpath(str(holder))


def test_default_folder_dotdot_falls_back(tmp_path):
    # P2-3: a ".." in the derived common path -> fallback dirname(project.path)
    holder = tmp_path / "holder"
    holder.mkdir()
    video = tmp_path / "v.MP4"
    video.write_text("")
    state = project_io.ProjectState(path=str(holder / "p.kdenlive"), name="p",
                                    music_path="",
                                    videos=[str(tmp_path / "sub" / ".." / "v.MP4")],
                                    entries=[])
    assert project_io.default_folder(state) == os.path.realpath(str(holder))


def test_default_folder_empty_videos_fail_closed(tmp_path):
    # P2-4: no video to derive from -> ProjectLoadError (E9), never a guess
    state = project_io.ProjectState(path=str(tmp_path / "p.kdenlive"), name="p",
                                    music_path="", videos=[], entries=[])
    with pytest.raises(project_io.ProjectLoadError):
        project_io.default_folder(state)


def test_default_folder_unchecked_fallback_raises(tmp_path):
    # fail-closed tail: when even the fallback is not a directory -> E9
    state = project_io.ProjectState(path="/nonexistent/dir/p.kdenlive", name="p",
                                    music_path="",
                                    videos=["C:\\a.mp4", "D:\\b.mp4"], entries=[])
    with pytest.raises(project_io.ProjectLoadError):
        project_io.default_folder(state)


def test_default_folder_pure_stdlib_no_tkinter():
    # P2-5: the derivation runs in a fresh interpreter with no tkinter pulled in
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = ("import sys, project_io; "
            "s = project_io.ProjectState(path='/tmp/p.kdenlive', name='p', music_path='', "
            "videos=['/tmp/a.mp4', '/tmp/b.mp4'], entries=[]); "
            "import os; assert os.path.isdir(project_io.default_folder(s)); "
            "sys.exit(1 if 'tkinter' in sys.modules else 0)")
    result = subprocess.run([sys.executable, "-c", code], cwd=root, capture_output=True)
    assert result.returncode == 0, result.stderr.decode()
