"""Conform frame-accurate game copies from the signed-off chapter reels and hull inserts."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import wave


def encode(root, ffmpeg, code, hull, shots, hull_root=None):
    source = root / "SolMotion"
    hull_dir = hull_root or (root / "HullShots" if (root / "HullShots").is_dir() else root / "FlightCut" / "HullShots")
    target = root / "Playback" / "Theater" / hull / (code + ".ogv")
    target.parent.mkdir(exist_ok=True, parents=True)
    temp = target.with_suffix(".partial.ogv")
    edition = source if (code in ("C1", "C2") and (source / "Masters").is_dir()) else root
    master, = (edition / "Masters").glob(f"??_{code}_*.mp4")
    soundtrack = root / "Sound" / (code + ".wav")
    with wave.open(str(soundtrack), "rb") as wav:
        frames, remainder = divmod(wav.getnframes() * 24, wav.getframerate())
        assert not remainder and wav.getnchannels() == 2
    pieces, filters = [], []
    args = [ffmpeg, "-v", "error", "-xerror", "-y", "-threads", "2", "-i", str(master),
            "-i", str(soundtrack)]

    def part(stream, start, end):
        label = f"[v{len(pieces)}]"
        filters.append(f"[{stream}:v]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS{label}")
        pieces.append(label)

    cursor = 0
    for i, shot in enumerate(sorted(shots, key=lambda s: s["start_frame"]), 2):
        start, end = shot["start_frame"], shot["end_frame"]
        assert cursor <= start < end <= frames and end - start == shot["frame_count"]
        if code in ("C1", "C2"):
            a, b = (48, 144) if code == "C1" else (264, 336)
            assert end <= a or start >= b, "Hull insert would overwrite Sol"
        clip = hull_dir / shot["file"]
        if hashlib.sha256(clip.read_bytes()).hexdigest() != shot["sha256"]:
            raise ValueError(f"Wrong shot: {clip}")
        args += ["-threads", "1", "-i", str(clip)]
        if cursor < start:
            part(0, cursor, start)
        part(i, 0, end - start)
        cursor = end
    if cursor < frames:
        part(0, cursor, frames)
    filters.append("".join(pieces)+f"concat=n={len(pieces)}:v=1:a=0,scale=1280:720:flags=lanczos[out]")
    args += ["-filter_complex_threads", "2", "-filter_complex", ";".join(filters),
             "-map", "[out]", "-map", "1:a:0", "-c:v", "libtheora", "-q:v", "7",
             "-c:a", "libvorbis", "-q:a", "6", "-ar", "48000", str(temp)]
    subprocess.run(args, check=True)
    check = subprocess.run([ffmpeg, "-v", "error", "-xerror", "-progress", "pipe:1",
                            "-i", str(temp), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
                           check=True, text=True, capture_output=True)
    counts = [int(line.split("=")[1]) for line in check.stdout.splitlines() if line.startswith("frame=")]
    if counts[-1] != frames:
        raise ValueError((temp, counts[-1], frames))
    temp.replace(target)
    print(code, hull, frames, "frames;", len(shots), "inserts", flush=True)
    return target


def build(root, codes):
    hull_dir = root / "HullShots" if (root / "HullShots").is_dir() else root / "FlightCut" / "HullShots"
    manifest = json.loads((hull_dir / "manifest.json").read_text("utf8"))
    assert (manifest["fps"], manifest["width"], manifest["height"]) == (24, 1920, 1080)
    ffmpeg = os.environ["SUNDAY_FFMPEG"]
    for code in codes:
        if code in ("A1", "A2", "B1"):
            encode(root, ffmpeg, code, "", [], hull_dir)
            continue
        encode(root, ffmpeg, code, "rook", [], hull_dir)
        copies = {}
        for hull, variants in manifest["variants"].items():
            shots = [s for s in manifest["shared"] + variants if s["sequence"] == code]
            if not shots:
                raise ValueError((hull, code))
            key = tuple(s["sha256"] for s in shots)
            if key not in copies:
                copies[key] = encode(root, ffmpeg, code, hull, shots, hull_dir)
            else:
                target = copies[key].parent.parent / hull / (code + ".ogv")
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(copies[key], target)
                print(code, hull, "same pilot records", flush=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), sys.argv[2:] or ["A1", "A2", "B1", "B2", "C1", "C2", "D1", "D2"])
