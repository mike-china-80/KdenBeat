"""Read-only loading of an existing .kdenlive project (document version 1.1).

Pure standard library: importing this module never pulls tkinter or any
third-party package. This is the resume channel of spec v1.2.0 (D12, F8):
the source project is parsed and never modified (MD-1), and the security
rules of §2.14 (SEC-1..SEC-5) are enforced here, fail-closed.
"""

import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

MAX_PROJECT_BYTES = 10 * 1024 * 1024  # SEC-1: size cap on the file read
DOCUMENT_VERSION = "1.1"              # the only document version accepted
MEDIA_EXTENSIONS = {".mp4", ".m4v", ".mov", ".avi", ".mkv", ".webm", ".mp3",
                    ".m4a", ".wav", ".flac", ".ogg", ".aac", ".opus"}

# SEC-1: a DOCTYPE or an ENTITY declaration is rejected before any parsing.
_FORBIDDEN_DECL = re.compile(r"<!\s*(?:DOCTYPE|ENTITY)", re.IGNORECASE)
# A URL scheme ("file:", "http:", ...); a single letter followed by a slash
# is a Windows drive letter, not a scheme.
_SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*):")


class ProjectLoadError(ValueError):
    """The project cannot be resumed: unreadable or invalid (E9)."""


@dataclass
class Entry:
    """One V1 clip: its timeline position and its span inside the source video."""

    position: int  # timeline frame where the clip starts
    video: int     # index into ProjectState.videos
    start: int     # "in" frame inside the source video
    end: int       # "out" frame inside the source video


@dataclass
class ProjectState:
    """The resumed state of a .kdenlive project (document 1.1)."""

    path: str        # absolute path of the parsed project
    name: str        # display name, reduced to its basename (SEC-4)
    music_path: str  # resource of chain_music, validated (SEC-2)
    videos: list     # resource of each video chain, in kdenlive:id order
    entries: list    # V1 clips (Entry), sorted by timeline position
    shot_length: float | None = None  # average shot length the cuts were made with


def xml_basename(value):
    """SEC-4: any name derived from the XML is reduced to its basename."""
    return os.path.basename(str(value).replace("\\", "/"))


def _properties(element):
    """Attribute-based view of an element: its <property name=...> children."""
    return {p.get("name"): (p.text or "") for p in element.findall("property")}


def _int(value, path):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")


def _validate_resource(resource, path):
    """SEC-2: absolute, existing, media extension, no scheme (never decoded)."""
    if not resource:
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    match = _SCHEME.match(resource)
    if match and not (len(match.group(1)) == 1 and resource[2:3] in ("/", "\\")):
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    if not os.path.isabs(resource):
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    if os.path.splitext(resource)[1].lower() not in MEDIA_EXTENSIONS:
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    if not os.path.isfile(resource):
        raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    return resource


def _shot_length(text):
    """The saved average shot length in seconds, or None when absent or out of range."""
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    return value if 0.8 <= value <= 30.0 else None


def load_project(path):
    """Parses a .kdenlive project (document 1.1) read-only.

    Returns a ProjectState. Raises ProjectLoadError (E9) when the file is
    missing, unreadable, too large, not XML, carries a DOCTYPE/ENTITY, is
    not an "mlt" document of version "1.1", or references an invalid resource.
    The source file is never modified.
    """
    path = os.path.abspath(path)
    error = ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")
    try:
        if os.path.getsize(path) > MAX_PROJECT_BYTES:
            raise error
        with open(path, "rb") as handle:
            raw = handle.read(MAX_PROJECT_BYTES + 1)
    except OSError:
        raise error
    if len(raw) > MAX_PROJECT_BYTES:
        raise error
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise error
    if _FORBIDDEN_DECL.search(text):  # SEC-1: fail-closed, before parsing
        raise error
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        raise error
    if root.tag != "mlt":
        raise error

    version = shot_length = None
    for playlist in root.findall("playlist"):
        if playlist.get("id") == "main_bin":
            version = _properties(playlist).get("kdenlive:docproperties.version")
            shot_length = _shot_length(
                _properties(playlist).get("kdenlive:docproperties.montage_beat_shot_length"))
    if version != DOCUMENT_VERSION:
        raise error

    # One <chain> per source file ("chain_music" for the music); the
    # black_track <producer> is not a chain and is never validated as media.
    chains = {}
    for chain in root.findall("chain"):
        props = _properties(chain)
        resource = _validate_resource(props.get("resource", ""), path)
        chains[chain.get("id")] = (resource, props.get("kdenlive:id"))
    music = chains.get("chain_music")
    if music is None:
        raise error

    def chain_order(item):
        chain_id, (_, kdenlive_id) = item
        number = _int(kdenlive_id, path)
        if chain_id == "chain_music":
            return (1, number)  # the music chain sorts after the videos
        return (0, number)

    ordered = sorted(chains.items(), key=chain_order)
    videos = [resource for chain_id, (resource, _) in ordered if chain_id != "chain_music"]
    video_index = {chain_id: i for i, (chain_id, _) in enumerate(ordered) if chain_id != "chain_music"}

    tractor = None
    for candidate in root.findall("tractor"):
        if candidate.get("id") == "tractor1":
            tractor = candidate
    if tractor is None:
        raise error
    playlists = {pl.get("id"): pl for pl in root.findall("playlist")}

    # V1 clips, with their timeline position: blanks advance the position,
    # each entry starts where the previous element ended (per playlist).
    entries = []
    for track in tractor.findall("track"):
        playlist = playlists.get(track.get("producer"))
        if playlist is None:
            raise error
        position = 0
        for child in playlist:
            if child.tag == "blank":
                position += _int(child.get("length"), path)
            elif child.tag == "entry":
                chain_id = child.get("producer")
                if chain_id not in video_index:
                    raise error
                start, end = _int(child.get("in"), path), _int(child.get("out"), path)
                entries.append(Entry(position=position, video=video_index[chain_id],
                                     start=start, end=end))
                position += end - start + 1
    entries.sort(key=lambda entry: entry.position)

    # MD-4: mixes are derived, never parsed back. A mix shifts the incoming
    # clip earlier and the outgoing clip later by `half` frames; undo that so
    # the entries align again with the recomputed cut slots.
    for transition in tractor.findall("transition"):
        half = _int(_properties(transition).get("kdenlive:mixcut", "0"), path)
        if half <= 0:
            continue
        mix_in, mix_out = _int(transition.get("in"), path), _int(transition.get("out"), path)
        for entry in entries:
            if entry.position == mix_in:
                entry.position += half
                entry.start += half
            if entry.end == mix_out:
                entry.end -= half
    entries.sort(key=lambda entry: entry.position)

    name = ""
    for candidate in root.findall("tractor"):
        clipname = _properties(candidate).get("kdenlive:clipname")
        if clipname:
            name = xml_basename(clipname)  # SEC-4
            break
    if not name:
        name = xml_basename(os.path.splitext(os.path.basename(path))[0])

    return ProjectState(path=path, name=name, music_path=music[0],
                        videos=videos, entries=entries, shot_length=shot_length)


def default_folder(state):
    """D14 / SEC-6: derives the footage folder from a resumed project.

    Pure standard-library function of the SEC-2-validated ProjectState.videos:
    their common parent (os.path.commonpath), checked with realpath + isdir.
    Empty videos raise ProjectLoadError (fail-closed); mixed roots or a ".."
    in the common path fall back to dirname(state.path). When no candidate is
    a directory, ProjectLoadError (E9) is raised. Nothing is written and no
    XML-derived name is used, so the derivation adds no new attack surface.

    Returns the absolute, symlink-resolved path of the derived folder.
    Raises ProjectLoadError when no valid folder can be derived.
    """
    error = ProjectLoadError(f"'{state.path}' is not a readable Kdenlive project.")
    videos = list(state.videos or [])
    if not videos:
        raise error
    candidates = []
    try:
        common = os.path.commonpath(videos)
    except ValueError:  # mixed roots (e.g. different Windows drives)
        common = ""
    if common and os.path.isabs(common) and ".." not in common.replace("\\", "/").split("/"):
        if common in videos:  # a single video: commonpath is the file itself
            common = os.path.dirname(common)
        candidates.append(common)
    candidates.append(os.path.dirname(os.path.abspath(state.path)))  # fallback
    for candidate in candidates:
        resolved = os.path.realpath(candidate)
        if os.path.isdir(resolved):
            return resolved
    raise error


def _normalize(path):
    return os.path.normpath(path).replace("\\", "/").casefold()


def _catalog_index(project, resource, catalog, path):
    """Maps a chain resource to a catalog index by normalized path."""
    hit = next((i for i, item in enumerate(catalog) if _normalize(item["path"]) == _normalize(resource)), None)
    if hit is not None:
        return hit
    base = os.path.basename(resource.replace("\\", "/")).casefold()
    matches = [i for i, item in enumerate(catalog)
               if os.path.basename(item["path"].replace("\\", "/")).casefold() == base]
    if len(matches) == 1:
        print(f"Warning: '{resource}' matched a catalog video by file name only.")
        return matches[0]
    raise ProjectLoadError(f"'{path}' is not a readable Kdenlive project.")


def shots_from_project(project, catalog, cuts, fps):
    """Rebuilds the D4 shots list of a resumed project (MD-4).

    project: a ProjectState returned by load_project.
    catalog: the video catalog of the chosen folder (dicts with a "path").
    cuts: the recomputed cut times in seconds; they define the slot boundaries.
    fps: the frame rate used to convert frames to seconds.

    Returns one entry per slot: None for an excluded slot, otherwise
    (video index, start in seconds), or (video index, start, duration in
    seconds) when the clip length differs from its slot (duration override).
    """
    positions = [int(round(cut * fps)) for cut in cuts]
    shots = []
    for slot_start, slot_end in zip(positions, positions[1:]):
        entry = next((e for e in project.entries if slot_start <= e.position < slot_end), None)
        if entry is None:
            shots.append(None)  # excluded slot: its interval stays empty
            continue
        video = _catalog_index(project, project.videos[entry.video], catalog, project.path)
        start_sec = entry.start / fps
        length_sec = (entry.end - entry.start + 1) / fps
        if entry.end - entry.start + 1 == slot_end - slot_start:
            shots.append((video, start_sec))
        else:
            shots.append((video, start_sec, length_sec))
    return shots
