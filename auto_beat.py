import argparse
import hashlib
import os
import glob
import random
import re
import shutil
import time
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
import xml.etree.ElementTree as ET
from xml.dom import minidom
import cv2
import librosa
import numpy as np

import project_io  # pure standard library: never pulls tkinter (spec v1.2.0 §1)

# ================= CONFIGURATION =================
# Default values, can be changed on the command line: --dir and --music
WORKING_FOLDER = r"C:\202612_ski"   # Folder containing your GoPro footage (.MP4)
MUSIC_FILE = "Kaiser Chiefs - Na Na Na Na Naa (Official Video).mp3"  # File in the working folder, or full path
OUTPUT_NAME = "montage_ski_beat"   # Projects are numbered: _v01, _v02...

FPS = 59.94                        # Frame rate of your GoPro footage (59.94 or 29.97)
WIDTH, HEIGHT = 3840, 2160         # 4K UHD resolution (or 1920, 1080)
BEATS_PER_SHOT = 4                 # Musical beats per clip (e.g. 4 = 1 bar)
DISSOLVE_FRAMES = 12               # Short dissolve (12 frames ≈ 0.2s)
TRANSITIONS = True                 # False: hard cuts only
LUMAS = os.path.join(os.path.dirname(shutil.which("kdenlive") or r"C:\Program Files\kdenlive\bin\kdenlive.exe"),
                     "data", "kdenlive", "lumas", "HD")
WIPES = ["linear_x.pgm", "radial.pgm", "clock.pgm", "bi-linear_x.pgm", "linear_y.pgm"]
PARALLEL_ANALYSES = 10             # Number of videos analyzed at the same time
MIN_DURATION = 0.8                 # Seconds: a shot shorter than this is never drawn (same floor as the cut grid)

def resolve_binary(name, fallback):
    """Absolute path of an external binary; a cwd-relative hit is rejected (itso F-2)."""
    found = shutil.which(name)
    return found if found and os.path.isabs(found) else fallback

FFMPEG = resolve_binary("ffmpeg", r"C:\Program Files\kdenlive\bin\ffmpeg.exe")
FFPLAY = resolve_binary("ffplay", r"C:\Program Files\kdenlive\bin\ffplay.exe")
# =========================================================

# ================= VERSION =================
# MD-23: the VERSION file beside this module is the single source of truth.
# SEC-8/SEC-9: the path derives from __file__ (never user-influenced) and the
# version string is only printed to stdout, never passed to a subprocess.
VERSION_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")
_VERSION_RE = re.compile(r"^v\d+\.\d+\.\d+$")


def read_version(path=None):
    """Validated content of the VERSION file, or "unknown" when missing/invalid.

    Args:
        path: VERSION file to read; defaults to VERSION_PATH beside this module.

    Returns:
        The stripped, validated version string (e.g. "v1.4.1"), else "unknown".
    """
    try:
        with open(path or VERSION_PATH, encoding="utf-8") as handle:
            version = handle.read().strip()
    except OSError:
        return "unknown"
    return version if _VERSION_RE.match(version) else "unknown"


APP_VERSION = read_version()


def cut_on_beats(beat_times, total_duration, shot_length):
    """Cuts on the beats, as close as possible to shots of `shot_length` seconds on average."""
    cuts = [0.0]
    target = shot_length
    while target < total_duration:
        candidates = [float(t) for t in beat_times if t - cuts[-1] >= 0.8]
        if not candidates:
            break
        cut = min(candidates, key=lambda t: abs(t - target))
        cuts.append(cut)
        while target <= cut + shot_length / 2:
            target += shot_length
    if total_duration - cuts[-1] > 1.0:
        cuts.append(float(total_duration))
    return cuts

def analyze_beats(audio_path, beats_per_shot, with_beat_times=False, shot_length=None):
    """Detects the cuts of the music.

    Returns (cuts, total duration); with with_beat_times=True, returns
    (cuts, total duration, beat times) for the timeline grid of the preview.
    """
    print(f"Analyzing the rhythm of {audio_path}...")
    y, sr = librosa.load(audio_path, sr=None)
    total_duration = librosa.get_duration(y=y, sr=sr)
    _, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)

    # Group the beats (e.g. every 4 beats for a dynamic pace)
    cuts = [0.0]
    for i in range(beats_per_shot, len(beat_times), beats_per_shot):
        if beat_times[i] - cuts[-1] >= 0.8:  # Avoid shots that are too short (< 0.8s)
            cuts.append(float(beat_times[i]))
    if total_duration - cuts[-1] > 1.0:
        cuts.append(float(total_duration))
    if shot_length is not None:
        cuts = cut_on_beats(beat_times, total_duration, shot_length)
    if with_beat_times:
        return cuts, total_duration, [float(t) for t in beat_times]
    return cuts, total_duration

def choose_transitions(audio_path, cuts):
    """One transition per cut, based on the energy of the music at that point.

    Returns a list of (duration in frames, wipe pattern or None);
    duration 0 = hard cut.
    """
    y, sr = librosa.load(audio_path, sr=None)
    energies = np.array([np.sqrt(np.mean(y[int(a * sr):int(b * sr)] ** 2))
                         for a, b in zip(cuts, cuts[1:])])
    quiet, loud = np.percentile(energies, [33, 66])

    transitions, wipe_count = [], 0
    for before, after in zip(energies, energies[1:]):
        if after > before * 1.25:       # The music suddenly rises: quick wipe
            transitions.append((18, WIPES[wipe_count % len(WIPES)]))
            wipe_count += 1
        elif after >= loud:             # Intense part: hard cut on the beat
            transitions.append((0, None))
        elif after <= quiet:            # Quiet part: long dissolve
            transitions.append((36, None))
        else:                           # In between: short dissolve
            transitions.append((DISSOLVE_FRAMES, None))
    return transitions

def read_keyframes(video_path, gpu):
    """Decodes only the keyframes (1 per second on GoPro) as 160x90 grayscale."""
    command = [FFMPEG, "-hide_banner", "-nostats"]
    if gpu:
        command += ["-hwaccel", "cuda"]  # NVIDIA decoding (NVDEC)
    # SEC-3: every ffmpeg -i is whitelisted to local files/pipes only
    command += ["-skip_frame", "nokey", "-protocol_whitelist", "file,pipe",
                "-i", video_path, "-an", "-sn", "-dn",
                "-vf", "scale=160:90,format=gray,showinfo",
                "-fps_mode", "passthrough", "-f", "rawvideo", "-"]
    res = subprocess.run(command, capture_output=True)
    times = [float(t) for t in re.findall(rb"pts_time:\s*([\d.]+)", res.stderr)]
    images = np.frombuffer(res.stdout, dtype=np.uint8)
    images = images[:images.size // (160 * 90) * (160 * 90)].reshape(-1, 90, 160)
    return res.returncode, times, images

def find_action_moments(video_path):
    """Finds the segments with the most movement (fast descent vs waiting)"""
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    duration = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / fps
    cap.release()

    code, times, images = read_keyframes(video_path, gpu=True)
    if code != 0 or len(images) == 0:
        print(f"GPU unavailable for {os.path.basename(video_path)}, decoding on CPU...")
        code, times, images = read_keyframes(video_path, gpu=False)
    if code != 0 or len(images) == 0:
        raise RuntimeError(f"ffmpeg could not read {video_path}")

    scores = [(t, np.mean(cv2.absdiff(image, previous)))
              for t, previous, image in zip(times[1:], images, images[1:])]

    # Keep the top 50% most dynamic moments
    scores.sort(key=lambda x: x[1], reverse=True)
    best_times = [t for t, _ in scores[:max(1, len(scores) // 2)]]
    return duration, best_times

def sec_to_frames(sec):
    return int(round(sec * FPS))

def gopro_sort_key(path):
    """Chronological sort key: GXccnnnn = chapter cc of recording nnnn.

    Resulting order: GX010720, GX020720, GX030720, then GX010721.
    The J_ prefix (shots filmed by Juliette) does not change the order.
    """
    name = os.path.basename(path).upper()
    m = re.search(r"G[HX](\d{2})(\d{4})\.MP4$", name)
    if not m:
        return (1, 0, 0, name)  # Other files: after the GoPro ones, by name
    chapter, number = m.groups()
    return (0, int(number), int(chapter), name)

def creation_date(path):
    """Recording date written in the video by the camera (empty if there is none).

    The Windows "date created" is not used: it is the date of the copy.
    """
    res = subprocess.run([FFMPEG, "-hide_banner", "-protocol_whitelist", "file,pipe",
                          "-i", path], capture_output=True)
    m = re.search(rb"creation_time\s*:\s*(\S+)", res.stderr)
    return m.group(1).decode() if m else ""

def chronological_key(path):
    """Sorts by recording date, then by GoPro number; undated videos come last."""
    date = creation_date(path)
    return (not date, date, gopro_sort_key(path))

def pick_shot(catalog, starts, total, slice_index, slice_count, shot_duration, previous_end,
              allow_fallback=True, rejected=None):
    """Picks the (video index, start in seconds) of one shot inside its slice.

    The shot is drawn among the action moments of the slice (random.choice).
    With no usable action moment, the fallback draws the start with
    random.uniform in the feasible slice window (D20), mapped onto the
    covering video and clamped to the source bounds. With
    allow_fallback=False, returns None when no action moment fits: the
    fill mode (D15) leaves the slot excluded instead of forcing a shot.
    `rejected` is a set of (video index, start) excerpts the user excluded:
    neither they nor a moment overlapping them is drawn as an action moment; with none left and
    allow_fallback=False the result is None. The fallback branch ignores it.
    """
    slice_length = total / slice_count
    a, b = slice_index * slice_length, (slice_index + 1) * slice_length
    candidates = [
        (idx, t)
        for idx, item in enumerate(catalog)
        for t in item["action"]
        if max(a, previous_end) <= starts[idx] + t < b
        and t + shot_duration < item["duration"] - 0.5
        and not any(idx == video and abs(t - refused) < shot_duration
                    for video, refused in rejected or ())
    ]
    if candidates:
        return random.choice(candidates)
    if not allow_fallback:
        return None
    # D20: no usable action moment — random draw in the feasible slice window
    # (slice start, capped by the end of the previous shot, up to the slice end
    # minus MIN_DURATION), mapped onto the covering video and clamped to the
    # source bounds. A draw through the random module only: reproducible with
    # --seed (D3); the allow_fallback=False path above is unchanged (D15).
    low = max(a, previous_end)
    high = max(low, b - MIN_DURATION)
    position = random.uniform(low, high)
    idx = max(k for k, d in enumerate(starts) if d <= min(position, total))
    limit = max(0.0, catalog[idx]["duration"] - shot_duration - 0.5)
    return idx, min(max(0.0, position - starts[idx]), limit)

def catalog_layout(catalog):
    """Returns (start of each video on the end-to-end footage, total length)."""
    starts, total = [], 0.0
    for item in catalog:
        starts.append(total)
        total += item["duration"]
    return starts, total

def compute_shots(catalog, shot_durations):
    """Spreads the shots across all the footage, in chronological order.

    The videos are laid end to end, then split into as many slices as there
    are shots; each shot comes from an action moment within its slice.
    Returns a list of (video index, start in seconds).
    """
    starts, total = catalog_layout(catalog)
    shots, previous_end = [], 0.0
    for i, shot_duration in enumerate(shot_durations):
        idx, t = pick_shot(catalog, starts, total, i, len(shot_durations), shot_duration, previous_end)
        shots.append((idx, t))
        previous_end = starts[idx] + t + shot_duration
    return shots

def reroll_shot(catalog, shot_durations, shots, index, rejected=None):
    """Draws a new (video index, start in seconds) for shot `index`, in its own slice.

    `rejected` is the set of excluded (video index, start) excerpts, see pick_shot.
    """
    starts, total = catalog_layout(catalog)
    previous_end = 0.0
    if index > 0:
        idx, t = shots[index - 1]
        previous_end = starts[idx] + t + shot_durations[index - 1]
    return pick_shot(catalog, starts, total, index, len(shot_durations),
                     shot_durations[index], previous_end, rejected=rejected)

def fill_shots(catalog, shot_durations, shots, song_duration, rejected=None):
    """D15 / F9 fill mode: draws only the excluded (None) slots.

    Kept shots and duration overrides are left untouched (D4 unchanged).
    Passes repeat, one draw per remaining None slot in slot order; each draw
    respects the slot length (slot_max), the source length (source_max) and
    MIN_DURATION. Deterministic stopping rule: stop when the kept coverage
    reaches the song length, otherwise after the first full pass that fills
    no slot. Best-effort: filling is never guaranteed.
    `rejected` is a per-slot list of sets of excluded (video index, start)
    excerpts; None or a list shorter than the shots means no exclusion.
    """
    starts, total = catalog_layout(catalog)
    shots = list(shots)
    rejected = rejected or []
    while True:
        covered = sum(duration for duration, shot in zip(shot_durations, shots)
                      if shot is not None)
        if covered >= song_duration - 1e-9:
            return shots  # Complété: the kept selection covers the whole song
        filled = 0
        for index, shot in enumerate(shots):
            if shot is not None or shot_durations[index] < MIN_DURATION:
                continue
            previous_end = 0.0
            for j in range(index - 1, -1, -1):
                if shots[j] is not None:
                    previous_end = starts[shots[j][0]] + shots[j][1] + shot_durations[j]
                    break
            draw = pick_shot(catalog, starts, total, index, len(shot_durations),
                             shot_durations[index], previous_end, allow_fallback=False,
                             rejected=rejected[index] if index < len(rejected) else None)
            if draw is not None:
                shots[index] = draw
                filled += 1
        if filled == 0:
            return shots  # Trou restant: no draw filled any slot in a full pass

def add_properties(element, values):
    for name, value in values.items():
        ET.SubElement(element, "property", name=name).text = str(value)

def next_output_path(folder, name=OUTPUT_NAME):
    """First free version number, so that no previous montage is overwritten."""
    pattern = re.compile(rf"{re.escape(name)}_v(\d+)\.", re.IGNORECASE)
    versions = [int(m.group(1)) for f in os.listdir(folder) if (m := pattern.match(f))]
    return os.path.join(folder, f"{name}_v{max(versions, default=0) + 1:02d}.kdenlive")

def output_path_for(folder, output):
    """Path of the new project: the requested one, or a numbered one.

    SEC-5 (amended, fix B-2): a relative `output` must resolve inside the
    chosen or derived video folder; a relative path escaping it (e.g. with
    "..") raises ValueError before any write, before any makedirs. A full
    absolute path is kept as is.
    """
    if not output:
        return next_output_path(folder)
    path = os.path.abspath(os.path.join(folder, output))  # A full path is kept as is
    if not os.path.isabs(output):
        base = os.path.realpath(folder)
        try:
            contained = os.path.commonpath([base, os.path.realpath(path)]) == base
        except ValueError:  # mixed roots: not contained
            contained = False
        if not contained:
            raise ValueError(f"Output '{output}' resolves outside the video folder '{folder}'.")
    if not path.lower().endswith(".kdenlive"):
        path += ".kdenlive"
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):  # Never overwrite: add a version number
        return next_output_path(os.path.dirname(path), os.path.splitext(os.path.basename(path))[0])
    return path

def transition_slack(duration, outgoing, incoming):
    """D17: the slack band of one transition — ± half its duration, clamped to
    the adjacent shots (frames available on both sides, and shot lengths).

    The shot positions stay on the beat grid (D10); only the transition may
    sit anywhere inside this band around the cut.
    """
    return min(duration // 2, incoming["start"], outgoing["frames"] - 1 - outgoing["end"],
               (outgoing["end"] - outgoing["start"]) // 3,
               (incoming["end"] - incoming["start"]) // 3)

def write_project(output_path, music_path, catalog, cuts, audio_duration, transitions, shots=None,
                  shot_length=None):
    """Writes a project in Kdenlive format (document 1.1): 1 video track, 1 music track.

    shots: one entry per cut interval, as returned by compute_shots when None.
    An entry is (video index, start in seconds) — legacy 2-tuple — or
    (video index, start in seconds, duration override) as returned by the
    preview (D4). An entry that is None is an excluded shot: the covering
    pass below extends the previous placed clip over its interval (a leading
    excluded run stretches the first kept clip back to position 0), so track
    V1 carries no <blank> whenever at least one shot is kept and the sources
    are long enough. An override is honored up to the following excluded
    slots (never across a kept shot); a shortened kept shot still leaves a
    <blank>, and the clip length itself is clamped to the source video.
    """
    total = sec_to_frames(audio_duration)
    sequence = "{%s}" % uuid.uuid4()
    mlt = ET.Element("mlt", LC_NUMERIC="C", producer="main_bin", version="7.28.0")
    ET.SubElement(mlt, "profile", description="4K UHD 59.94 fps", width=str(WIDTH),
                  height=str(HEIGHT), progressive="1", sample_aspect_num="1",
                  sample_aspect_den="1", display_aspect_num="16", display_aspect_den="9",
                  frame_rate_num="60000", frame_rate_den="1001", colorspace="709")

    black = ET.SubElement(mlt, "producer", {"id": "black_track", "in": "0", "out": str(total - 1)})
    add_properties(black, {"length": total, "eof": "continue", "resource": "black",
                           "mlt_service": "color", "kdenlive:playlistid": "black_track",
                           "set.test_audio": 0})

    # One <chain> element per source file; kdenlive:id 3 is reserved for the sequence
    def source(identifier, path, frames, number):
        chain = ET.SubElement(mlt, "chain", id=identifier, out=str(frames - 1))
        add_properties(chain, {"length": frames, "eof": "pause",
                               "resource": path.replace("\\", "/"),
                               "mlt_service": "avformat-novalidate", "kdenlive:id": number,
                               "kdenlive:folderid": -1,
                               "kdenlive:control_uuid": "{%s}" % uuid.uuid4()})
        return identifier, frames, number

    videos = [source(f"chain{i}", item["path"], sec_to_frames(item["duration"]), i + 4)
              for i, item in enumerate(catalog)]
    music = source("chain_music", os.path.abspath(music_path), total, len(catalog) + 4)

    def playlist(identifier, values):
        element = ET.SubElement(mlt, "playlist", id=identifier)
        add_properties(element, values)
        return element

    def clip(target, chain, start, end, number):
        entry = ET.SubElement(target, "entry", {"producer": chain, "in": str(start), "out": str(end)})
        add_properties(entry, {"kdenlive:id": number})

    def track(identifier, playlists, hidden, values):
        tractor = ET.SubElement(mlt, "tractor", {"id": identifier, "in": "0", "out": str(total - 1)})
        add_properties(tractor, values)
        for name in playlists:
            ET.SubElement(tractor, "track", hide=hidden, producer=name)
        return tractor

    audio = {"kdenlive:audio_track": 1}
    # Track A1: the music
    a1 = playlist("playlist0", audio)
    playlist("playlist1", audio)
    clip(a1, music[0], 0, total - 1, music[2])
    track("tractor0", ["playlist0", "playlist1"], "video", audio)

    # Track V1: the shots, aligned on the cuts (GoPro sound muted)
    positions = [sec_to_frames(c) for c in cuts]
    durations = [(end - start) / FPS for start, end in zip(positions, positions[1:])]
    if shots is None:
        shots = compute_shots(catalog, durations)
    placed = []
    for slot, (slot_duration, shot) in enumerate(zip(durations, shots)):
        if shot is None:
            placed.append(None)
            continue
        # D4: 3-tuples carry a duration override, legacy 2-tuples use the cut interval
        if len(shot) == 3:
            idx, start_sec, override = shot
        else:
            idx, start_sec, override = shot[0], shot[1], None
        chain, frames, number = videos[idx]
        # D2: an override may fill the following excluded slots, never a kept one
        allowed = slot_duration
        following = slot + 1
        while following < len(shots) and shots[following] is None:
            allowed += durations[following]
            following += 1
        length_sec = slot_duration if override is None else min(override, allowed)
        # End frame minus start frame: rounding the duration alone leaves 1-frame gaps
        length = sec_to_frames(cuts[slot] + length_sec) - positions[slot]
        length = min(length, frames)  # clamp the length, not only start
        start = max(0, min(sec_to_frames(start_sec), frames - length))
        placed.append({"chain": chain, "number": number, "frames": frames,
                       "start": start, "end": start + length - 1,
                       "position": positions[slot]})
    shots = placed

    # MD-27 covering pass: never a gap — each excluded slot's interval is
    # covered by extending the previous placed clip over it, and a leading
    # excluded run stretches the first kept clip back to position 0. The
    # extension is clamped to the source frames (pulling the start back when
    # needed), so V1 carries no <blank> whenever at least one shot is kept
    # and the sources are long enough. Frame math on the sec_to_frames
    # positions keeps the clips contiguous: pos[i+1] == pos[i] + len[i].
    kept_slots = [i for i, shot in enumerate(shots) if shot is not None]
    for order, slot in enumerate(kept_slots):
        shot = shots[slot]
        position, start = shot["position"], shot["start"]
        length = shot["end"] - start + 1
        if order == 0 and slot > 0:
            position, length = 0, position + length  # leading run: stretch back to 0
        following = slot + 1
        while following < len(shots) and shots[following] is None:
            following += 1
        if following > slot + 1:  # an excluded run follows: cover it entirely
            run_end = total if following == len(shots) else positions[following]
            length = max(length, run_end - position)
        length = min(length, shot["frames"])  # clamp the length to the source frames
        start = max(0, min(start, shot["frames"] - length))
        shot["start"], shot["end"], shot["position"] = start, start + length - 1, position

    # A mix = the two shots overlap, straddling the cut
    mixes = []
    for i, (duration, pattern) in enumerate(transitions[:len(shots) - 1]):
        outgoing, incoming = shots[i], shots[i + 1]
        if outgoing is None or incoming is None:
            continue
        # D17: the mix is placed inside the slack band around the cut
        # (cut - half .. cut + half); the shot positions stay on the beat grid.
        half = transition_slack(duration, outgoing, incoming)
        if half < 2:
            continue
        cut = incoming["position"]
        outgoing["end"] += half
        incoming["start"] -= half
        incoming["position"] -= half
        mixes.append((i + 1, cut - half, 2 * half, half, pattern))

    video_playlists = [playlist("playlist2", {}), playlist("playlist3", {})]
    filled = [0, 0]                         # Length already used in each playlist
    with_mix = {m[0] for m in mixes}
    active, shot_playlist = 0, []
    for i, shot in enumerate(shots):
        if shot is None:
            shot_playlist.append(0)
            continue
        # The second playlist is only for mixes: after a hard cut, go back to the first
        active = 1 - active if i in with_mix else 0
        if shot["position"] > filled[active]:
            ET.SubElement(video_playlists[active], "blank",
                          length=str(shot["position"] - filled[active]))
        clip(video_playlists[active], shot["chain"], shot["start"], shot["end"], shot["number"])
        filled[active] = shot["position"] + shot["end"] - shot["start"] + 1
        shot_playlist.append(active)

    v1 = track("tractor1", ["playlist2", "playlist3"], "audio", {})
    for n, (i, start, duration, half, pattern) in enumerate(mixes):
        mix = ET.SubElement(v1, "transition", {"id": f"mix{n}", "in": str(start),
                                               "out": str(start + duration - 1)})
        values = {"a_track": 0, "b_track": 1, "mlt_service": "luma",
                  "kdenlive_id": "luma" if pattern else "dissolve",
                  "kdenlive:mixcut": half, "reverse": int(shot_playlist[i] == 0)}
        if pattern:
            values["resource"] = os.path.join(LUMAS, pattern).replace("\\", "/")
            values["softness"] = 0.1
        add_properties(mix, values)

    # The sequence (timeline): black background + A1 + V1
    timeline = ET.SubElement(mlt, "tractor", {"id": sequence, "in": "0", "out": str(total - 1)})
    add_properties(timeline, {
        "kdenlive:uuid": sequence, "kdenlive:control_uuid": sequence,
        "kdenlive:clipname": "Ski montage", "kdenlive:id": 3, "kdenlive:folderid": 2,
        "kdenlive:producer_type": 17, "kdenlive:clip_type": 0,
        "kdenlive:sequenceproperties.hasAudio": 1,
        "kdenlive:sequenceproperties.hasVideo": 1,
        "kdenlive:sequenceproperties.tracksCount": 2,
        "kdenlive:sequenceproperties.documentuuid": sequence})
    for name in ("black_track", "tractor0", "tractor1"):
        ET.SubElement(timeline, "track", producer=name)
    audio_mix = ET.SubElement(timeline, "transition", id="transition0")
    add_properties(audio_mix, {"a_track": 0, "b_track": 1, "mlt_service": "mix",
                               "always_active": 1, "sum": 1, "internal_added": 237})
    composition = ET.SubElement(timeline, "transition", id="transition1")
    add_properties(composition, {"a_track": 0, "b_track": 2, "mlt_service": "qtblend",
                                 "always_active": 1, "internal_added": 237})

    # Project bin: this is where Kdenlive reads the document version
    doc = "kdenlive:docproperties."
    saved = {} if shot_length is None else {doc + "montage_beat_shot_length": f"{shot_length:.3f}"}
    project_bin = playlist("main_bin", {**saved,
        "kdenlive:folder.-1.2": "Sequences", "kdenlive:sequenceFolder": 2,
        doc + "version": "1.1", doc + "uuid": sequence,
        doc + "documentid": int(time.time() * 1000), doc + "profile": "uhd_2160p_5994",
        doc + "activetimeline": sequence, doc + "opensequences": sequence,
        "xml_retain": 1})
    for chain, frames, _ in [(sequence, total, 3)] + videos + [music]:
        ET.SubElement(project_bin, "entry", {"producer": chain, "in": "0", "out": str(frames - 1)})

    project = ET.SubElement(mlt, "tractor", {"id": "project", "in": "0", "out": str(total - 1)})
    add_properties(project, {"kdenlive:projectTractor": 1})
    ET.SubElement(project, "track", {"producer": sequence, "in": "0", "out": str(total - 1)})

    xml_str = minidom.parseString(ET.tostring(mlt)).toprettyxml(indent="  ")
    # Atomic write: temp file in the same directory, then rename, so an interrupt
    # or an error never leaves a half-written project behind.
    tmp_path = os.path.join(os.path.dirname(output_path) or ".",
                            f".{os.path.basename(output_path)}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp_path, "x", encoding="utf-8") as f:  # "x": never overwrite
            f.write(xml_str)
        os.replace(tmp_path, output_path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise

def combine_music(paths, folder):
    """Returns one audio file playing the songs one after the other.

    A single song is returned as is. Several songs are joined into
    mix_<id>.flac in the video folder (reused when it already exists), so that
    the beat detection, the project and the resume all see one music file.
    Returns None when ffmpeg fails.
    """
    if len(paths) == 1:
        return paths[0]
    identity = "|".join(f"{os.path.abspath(p)}:{os.path.getsize(p)}" for p in paths)
    mix = os.path.join(folder, f"mix_{hashlib.sha1(identity.encode()).hexdigest()[:10]}.flac")
    if os.path.exists(mix):
        return mix
    command = [FFMPEG, "-hide_banner", "-v", "error", "-n"]
    for path in paths:
        command += ["-protocol_whitelist", "file,pipe", "-i", path]
    inputs = "".join(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}];"
                     for i in range(len(paths)))
    labels = "".join(f"[a{i}]" for i in range(len(paths)))
    command += ["-filter_complex", f"{inputs}{labels}concat=n={len(paths)}:v=0:a=1[out]",
                "-map", "[out]", mix]
    print(f"Joining {len(paths)} songs...")
    if subprocess.run(command, capture_output=True).returncode != 0:
        if os.path.exists(mix):
            os.remove(mix)  # never keep a partial file
        return None
    return mix

def load_preview():
    """Imports the preview window lazily, so that tkinter is only needed with --preview.

    Returns the preview_ui module, or None when it or tkinter is unavailable.
    """
    try:
        import preview_ui
    except ImportError:
        return None
    return preview_ui if preview_ui.display_available() else None

def load_progress():
    """Opens the preparation window lazily, so that tkinter is only needed with --preview.

    Returns a progress_ui.ProgressWindow, or None when the module, tkinter or a display is unavailable.
    """
    try:
        import progress_ui
    except ImportError:
        return None
    return progress_ui.open_progress()

def _collect(futures, videos, progress=None):
    """Gathers the video analyses in submission order, logging each one.

    Without `progress` it blocks on each result as before. With it, the window is
    pumped every 0.05 s while waiting, and its counter follows the analyses.

    Returns the list of analyses. Raises KeyboardInterrupt when the user cancels in
    the window, so that the caller's interruption path handles both kinds of stop.
    """
    analyses = []
    for v, future in zip(videos, futures):
        while True:
            if progress is None:
                result = future.result()
                break
            try:
                result = future.result(timeout=0.05)
                break
            except FutureTimeoutError:
                progress.pump()
                if progress.cancelled:
                    raise KeyboardInterrupt
        analyses.append(result)
        print(f"Action analyzed ({len(analyses)}/{len(videos)}): {os.path.basename(v)}"
              f"  [{creation_date(v)[:19] or 'no date'}]")
        if progress is not None:
            progress.set_progress(len(analyses), len(videos), os.path.basename(v))
            if progress.cancelled:
                raise KeyboardInterrupt
    return analyses

def load_launcher():
    """Imports the launcher window lazily, so that tkinter is only needed with no argument.

    Returns the launcher_ui module, or None when it or tkinter is unavailable.
    """
    try:
        import launcher_ui
    except ImportError:
        return None
    return launcher_ui if launcher_ui.display_available() else None

def generate_kdenlive(folder, music, output=None, seed=None, preview=False, resume=None,
                     shot_length=None):
    """Builds the montage; returns the process exit code.

    Soft input errors exit with 0 as in v1.0.0, or 2 with preview.
    With resume, an existing .kdenlive project is loaded read-only (D12/F8):
    its shots and music are restored, cuts and transitions are recomputed,
    and a new versioned project is written — the source is never modified.
    folder=None with resume triggers the resume-first prologue (MD-11): the
    project is loaded and the folder derived (D14/SEC-6) before any folder
    check; folder=None without resume falls back to WORKING_FOLDER.
    """
    soft_error = 2 if preview else 0
    project_state = None
    if folder is None:
        if resume is not None:
            # Resume-first prologue (MD-11, spec §2.1): load_project runs
            # BEFORE any folder check — E9 has priority over folder errors.
            try:
                project_state = project_io.load_project(resume)
            except project_io.ProjectLoadError:
                print(f"Cannot resume: '{resume}' is not a readable Kdenlive project.")
                return soft_error
            try:
                folder = project_io.default_folder(project_state)  # D14 / SEC-6
            except project_io.ProjectLoadError:
                print(f"Cannot resume: '{resume}' is not a readable Kdenlive project.")
                return soft_error
        else:
            folder = WORKING_FOLDER  # -d omitted without -r: v1.1.0 default (E10 path)
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        print(f"Folder '{folder}' not found!")
        return soft_error
    # set(): on Windows, *.MP4 and *.mp4 match the same files
    videos = sorted(set(glob.glob(os.path.join(folder, "*.MP4")) +
                        glob.glob(os.path.join(folder, "*.mp4"))),
                    key=chronological_key)
    if not videos:
        print("No .MP4 video found in the folder!")
        return soft_error
    if resume is not None:
        if project_state is None:
            # D12 (MD-1, MD-7): read-only resume; an unreadable project is a soft
            # input error (E9), never a traceback, and nothing is written.
            try:
                project_state = project_io.load_project(resume)
            except project_io.ProjectLoadError:
                print(f"Cannot resume: '{resume}' is not a readable Kdenlive project.")
                return soft_error
        music_path = project_state.music_path  # MD-4: the music is restored from chain_music
    else:
        names = [music] if isinstance(music, str) else list(music)
        songs = [os.path.join(folder, name) for name in names]  # A full path is kept as is
        for song in songs:
            if not os.path.exists(song):
                print(f"Music file '{song}' not found!")
                return soft_error
        music_path = combine_music(songs, folder)
        if music_path is None:
            print("ffmpeg could not join the songs.")
            return soft_error
    if shot_length is None and project_state is not None:
        shot_length = getattr(project_state, "shot_length", None)  # same cuts as the saved project
    preview_ui = None
    if preview:
        if not shutil.which(FFMPEG):
            print("ffmpeg not found: install it or add it to the PATH.")
            return 2
        preview_ui = load_preview()
        if preview_ui is None:
            print("Preview unavailable: no display or tkinter.")
            return 3

    if seed is not None:
        random.seed(seed)
        print(f"Seed: {seed}")

    progress = load_progress() if preview else None
    try:
        if progress:
            progress.set_stage("Analyse de la musique")
        cuts, audio_duration, beat_times = analyze_beats(
            music_path, BEATS_PER_SHOT, with_beat_times=True, shot_length=shot_length)
        if progress:
            progress.set_stage("Détection des temps")
        if preview and len(cuts) < 2:
            print("No shot detected: the music is too short.")
            return 1
        print(f"{len(cuts)-1} rhythmic shots detected over {audio_duration:.1f}s.")

        catalog = []
        print(f"Analyzing the action in {len(videos)} videos...")
        pool = ThreadPoolExecutor(max_workers=PARALLEL_ANALYSES)
        if progress:
            progress.set_stage("Analyse des vidéos")
        futures = [pool.submit(find_action_moments, v) for v in videos]
        try:
            analyses = _collect(futures, videos, progress)
        except KeyboardInterrupt:
            for future in futures:
                future.cancel()  # belt-and-braces for Python < 3.9 (no cancel_futures)
            print("Analysis interrupted: no project written.")
            return 130
        finally:
            # Never wait here: on Ctrl+C a worker can stay blocked in a native decode,
            # and shutdown(wait=True) would hang until every worker finishes.
            pool.shutdown(wait=False, cancel_futures=True)
        for v, (duration, action_times) in zip(videos, analyses):
            if duration > 3.0:
                catalog.append({"path": os.path.abspath(v), "duration": duration, "action": action_times})
        if preview and not catalog:
            print("No usable video: every video is 3.0s or shorter.")
            return 1

        if progress:
            progress.set_stage("Choix des transitions")
        transitions = choose_transitions(music_path, cuts) if TRANSITIONS else []
        # MD-4: a resumed project restores its shots (kept/excluded, duration
        # overrides); the cuts and transitions above are recomputed, never parsed.
        resumed_shots = None
        if resume is not None:
            try:
                resumed_shots = project_io.shots_from_project(project_state, catalog, cuts, FPS)
            except project_io.ProjectLoadError:
                print(f"Cannot resume: '{resume}' is not a readable Kdenlive project.")
                return soft_error
    finally:
        # Closed before show_preview creates its own tk.Tk (one root at a time).
        if progress:
            progress.close()
    shots = resumed_shots
    if preview:
        durations = [(sec_to_frames(b) - sec_to_frames(a)) / FPS for a, b in zip(cuts, cuts[1:])]

        def regenerate(current=None, mode="all", rejected=None):
            """D15: mode="all" recomputes every shot; mode="fill" (F9) draws
            only the excluded (None) slots of `current`, kept shots untouched and
            the per-slot `rejected` excerpts never drawn again."""
            if mode == "fill":
                base = current if current is not None else compute_shots(catalog, durations)
                return fill_shots(catalog, durations, base, audio_duration, rejected=rejected)
            return compute_shots(catalog, durations)

        while True:
            shots = preview_ui.show_preview(
                catalog, cuts, beat_times, music_path, compute_shots(catalog, durations),
                reroll=lambda current, i: reroll_shot(catalog, durations, current, i),
                regenerate=regenerate,
                ffmpeg=FFMPEG, ffplay=FFPLAY,
                initial=resumed_shots,  # D12/F8: a resumed project opens pre-filled
                transitions=[(frames / FPS, wipe) for frames, wipe in transitions],
                add_music=True,
                shot_length=shot_length or audio_duration / max(1, len(cuts) - 1))
            if isinstance(shots, float):  # preview_ui.ShotLength
                shot_length, resumed_shots = float(shots), None
            elif isinstance(shots, str):
                joined = combine_music([music_path, shots], folder)
                if joined is None:
                    print("ffmpeg could not join the songs.")
                    return soft_error
                music_path, resumed_shots = joined, None
            else:
                break
            progress = load_progress()
            try:
                if progress:
                    progress.set_stage("Analyse de la musique")
                cuts, audio_duration, beat_times = analyze_beats(
                    music_path, BEATS_PER_SHOT, with_beat_times=True, shot_length=shot_length)
                if progress:
                    progress.set_stage("Choix des transitions")
                transitions = choose_transitions(music_path, cuts) if TRANSITIONS else []
            finally:
                if progress:
                    progress.close()
            durations = [(sec_to_frames(b) - sec_to_frames(a)) / FPS
                         for a, b in zip(cuts, cuts[1:])]
        if shots is None:  # Cancelled: nothing is written
            return 0
    try:
        output_path = output_path_for(folder, output)  # SEC-5: rejected before any write
    except ValueError as exc:
        print(str(exc))
        return soft_error
    saved = {} if shot_length is None else {"shot_length": shot_length}
    write_project(output_path, music_path, catalog, cuts, audio_duration, transitions, shots, **saved)
    print(f"\nDone! Open '{output_path}' in Kdenlive.")
    return 0

class Songs(argparse.Action):
    """-m once stores the name; repeated, it stores the list of songs in order."""

    def __call__(self, parser, namespace, value, option_string=None):
        current = getattr(namespace, self.dest)
        if current is not self.default:
            value = (current if isinstance(current, list) else [current]) + [value]
        setattr(namespace, self.dest, value)

def shot_length_arg(text):
    """-l value: a number of seconds between 0.8 and 30."""
    try:
        value = float(text.replace(",", "."))
    except ValueError:
        value = 0.0
    if not 0.8 <= value <= 30.0:
        raise argparse.ArgumentTypeError("expected a number of seconds between 0.8 and 30")
    return value

def build_parser():
    parser = argparse.ArgumentParser(description="GoPro montage cut on the beat, for Kdenlive.")
    # AC-22 (MD-11): -d defaults to a None sentinel — the folder is derived
    # from the resumed project (SEC-6), or WORKING_FOLDER without -r. The help
    # text is an explicit string: never %(default)s, never SUPPRESS, so the
    # eight-option census (AC-13/AC-18) stays explicit.
    parser.add_argument("-d", "--dir", default=None, metavar="DIR",
                        help="folder containing the videos (default: derived from the "
                             "resumed project with -r, else the built-in working folder)")
    parser.add_argument("-m", "--music", default=MUSIC_FILE, action=Songs,
                        help="MP3 name in that folder, or full path; repeat -m to play several "
                             f"songs in order (default: {MUSIC_FILE})")
    parser.add_argument("-o", "--output",
                        help="project name or full path (default: numbered in the video folder)")
    parser.add_argument("--seed", type=int,
                        help="random seed, to reproduce the shot selection")
    parser.add_argument("-p", "--preview", action="store_true",
                        help="open the preview window to review the selected shots before writing the project")
    parser.add_argument("-r", "--resume", metavar="PROJECT",
                        help="resume from an existing Kdenlive project (read-only), "
                             "then write a new versioned project")
    parser.add_argument("-l", "--shot-length", type=shot_length_arg, metavar="SECONDS",
                        help="average shot length, 0.8 to 30 seconds: shorter shots make more "
                             f"excerpts (default: {BEATS_PER_SHOT} beats per shot)")
    # MD-24: -v/--version prints one line and exits 0 before anything else runs
    parser.add_argument("-v", "--version", action="version",
                        version=f"montage_beat {APP_VERSION}",
                        help="print the version and exit")
    return parser

def run_from_launcher():
    """D11/D13/F7: the no-argument run opens the launcher window; returns the exit code."""
    launcher = load_launcher()
    if launcher is None:
        # E10 (MD-3): no display or no tkinter — fall back to the v1.1.1 default CLI run
        print("No display available: falling back to the default CLI run.")
        return generate_kdenlive(WORKING_FOLDER, MUSIC_FILE)
    config = launcher.show_launcher()
    if config is None:  # Annuler, Escape or window close: nothing is written
        return 0
    length = getattr(config, "shot_length", None)
    options = {} if length is None else {"shot_length": length}
    return generate_kdenlive(config.folder, config.music, None, config.seed, config.preview,
                             resume=config.resume, **options)

def main():
    if len(sys.argv) == 1:
        # D11 (MD-2): only a bare `python auto_beat.py` opens the launcher GUI
        code = run_from_launcher()
    else:
        # Any explicit argument keeps the v1.1.1 CLI behavior; the launcher never opens
        args = build_parser().parse_args()
        length = getattr(args, "shot_length", None)
        options = {} if length is None else {"shot_length": length}
        code = generate_kdenlive(args.dir, args.music, args.output, args.seed, args.preview,
                                 resume=args.resume, **options)
    if code == 130:
        # Flush everything, then exit at once: a worker thread still blocked in a
        # native decode would otherwise delay a plain sys.exit.
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(130)
    sys.exit(code)

if __name__ == "__main__":
    main()
