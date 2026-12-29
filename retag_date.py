"""Sets the recording date stored in MP4 videos to the current date and time.

Only the date fields are rewritten, in place: no re-encoding, the GoPro data is kept.
The original values are saved in retag_backup.json, so they can be restored.

    python retag_date.py video.mp4              preview, nothing is modified
    python retag_date.py video.mp4 --apply      write the new date
    python retag_date.py video.mp4 --restore    put the original date back

    python retag_date.py video.mp4 -o new.mp4   write the date in a copy

With -o the original is not modified. A name without folder goes next to the video.
Without a file, all the videos of the working folder (or --dir) are processed.
"""
import argparse
import datetime
import glob
import json
import os
import shutil
import struct

WORKING_FOLDER = r"C:\202612_ski"
BACKUP_NAME = "retag_backup.json"
EPOCH = datetime.datetime(1904, 1, 1)          # Origin of MP4 dates
CONTAINERS = {b"moov", b"trak", b"mdia"}       # Boxes that contain the dated ones
DATED = {b"mvhd", b"tkhd", b"mdhd"}            # Movie, track and media headers

def date_fields(f, start, end):
    """Yields (offset, size) of every creation and modification date."""
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        size, kind = struct.unpack(">I4s", f.read(8))
        header = 8
        if size == 1:                          # 64-bit box size
            size, header = struct.unpack(">Q", f.read(8))[0], 16
        elif size == 0:                        # Box running to the end of the file
            size = end - pos
        if size < header:
            raise ValueError("invalid MP4 structure")
        if kind in CONTAINERS:
            yield from date_fields(f, pos + header, pos + size)
        elif kind in DATED:
            f.seek(pos + header)
            width = 8 if f.read(1) == b"\x01" else 4
            first = pos + header + 4           # After version and flags
            yield first, width                 # Creation date
            yield first + width, width         # Modification date
        pos += size

def save_backup(path, backup):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(backup, f, indent=1)
    os.replace(path + ".tmp", path)

def retag(folder, apply, only=None):
    backup_path = os.path.join(folder, BACKUP_NAME)
    backup = {}
    if os.path.exists(backup_path):
        with open(backup_path, encoding="utf-8") as f:
            backup = json.load(f)

    # GoPro cameras store the local time, so do the same
    now = datetime.datetime.now().replace(microsecond=0)
    seconds = int((now - EPOCH).total_seconds())

    # set(): on Windows, *.MP4 and *.mp4 match the same files
    videos = sorted(set(glob.glob(os.path.join(folder, "*.mp4")) +
                        glob.glob(os.path.join(folder, "*.MP4"))))
    if only:
        videos = [os.path.join(folder, only)]
    for video in videos:
        name = os.path.basename(video)
        with open(video, "rb") as f:
            fields = list(date_fields(f, 0, os.path.getsize(video)))
            originals = []
            for offset, width in fields:
                f.seek(offset)
                originals.append([offset, f.read(width).hex()])
        if not fields:
            print(f"{name}: no date found, skipped")
            continue

        before = EPOCH + datetime.timedelta(seconds=int(originals[0][1], 16))
        print(f"{name}: {before} -> {now}")
        if apply:
            backup.setdefault(name, originals)  # Keeps the very first values
            save_backup(backup_path, backup)    # Saved before the video is modified
            with open(video, "r+b") as f:
                for offset, width in fields:
                    f.seek(offset)
                    f.write(seconds.to_bytes(width, "big"))

    if not apply:
        print("\nPreview only. Run again with --apply to write these dates.")

def retag_copy(video, output):
    """Copies the video under another name and sets the date of the copy only."""
    folder = os.path.dirname(os.path.abspath(video))
    if not os.path.splitext(output)[1]:
        output += os.path.splitext(video)[1]
    output = os.path.join(folder, output)  # A full path is kept as is
    if os.path.exists(output):
        print(f"'{output}' already exists, nothing done")
        return

    now = datetime.datetime.now().replace(microsecond=0)
    seconds = int((now - EPOCH).total_seconds())
    with open(video, "rb") as f:
        fields = list(date_fields(f, 0, os.path.getsize(video)))
    if not fields:
        print(f"{os.path.basename(video)}: no date found, nothing done")
        return
    shutil.copyfile(video, output)
    with open(output, "r+b") as f:
        for offset, width in fields:
            f.seek(offset)
            f.write(seconds.to_bytes(width, "big"))
    print(f"{output}: created with date {now}")

def restore(folder, only=None):
    backup_path = os.path.join(folder, BACKUP_NAME)
    if not os.path.exists(backup_path):
        print(f"No backup found: '{backup_path}'")
        return
    with open(backup_path, encoding="utf-8") as f:
        backup = json.load(f)
    if only and only not in backup:
        print(f"{only}: nothing to restore")
        return
    for name, originals in backup.items():
        if only and name != only:
            continue
        video = os.path.join(folder, name)
        if not os.path.exists(video):
            print(f"{name}: not found, skipped")
            continue
        with open(video, "r+b") as f:
            for offset, value in originals:
                f.seek(offset)
                f.write(bytes.fromhex(value))
        print(f"{name}: original dates restored")

def main():
    parser = argparse.ArgumentParser(description="Set the recording date of MP4 videos to now.")
    parser.add_argument("file", nargs="?", help="a single MP4 video to process")
    parser.add_argument("-d", "--dir", default=WORKING_FOLDER,
                        help="folder containing the videos (default: %(default)s)")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("-o", "--output", help="name of the dated copy (needs a video file)")
    action.add_argument("--apply", action="store_true", help="write the new date")
    action.add_argument("--restore", action="store_true", help="put the original dates back")
    args = parser.parse_args()
    if args.output and not args.file:
        parser.error("--output needs a video file")
    folder, only = args.dir, None
    if args.file:
        if not os.path.isfile(args.file):
            print(f"File '{args.file}' not found!")
            return
        folder, only = os.path.split(os.path.abspath(args.file))
        # Same spelling as on disk, to find it again in the backup
        only = next(n for n in os.listdir(folder) if n.lower() == only.lower())
    if not os.path.isdir(folder):
        print(f"Folder '{folder}' not found!")
    elif args.output:
        retag_copy(args.file, args.output)
    elif args.restore:
        restore(folder, only)
    else:
        retag(folder, args.apply, only)

if __name__ == "__main__":
    main()
