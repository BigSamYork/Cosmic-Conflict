"""Rebuild the Last Orbit's stereo crowd locally, or verify it without ML packages."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
from pathlib import Path
import tempfile
import threading

import generate_sfx as moss


RECIPE = Path(__file__).with_name("cantina_crowd.json")
OUTPUT = moss.ROOT / "current_dev/audio/crowd"
RATE = moss.RATE


def verify(book):
    names = {path.stem for path in OUTPUT.glob("*.ogg")}
    if names != book.keys():
        raise ValueError(f"Missing or obsolete crowd recordings: {names ^ book.keys()}")
    for name, cue in book.items():
        data = (OUTPUT / f"{name}.ogg").read_bytes()
        if not data.startswith(b"OggS") or sha256(data).hexdigest() != cue["sha256"]:
            raise ValueError(f"Changed crowd recording: {name}")
        if not -1 < cue["pan"] < 1 or cue["kind"] not in ("room", "laugh", "detail"):
            raise ValueError(f"Invalid mixing instructions for {name}")
    print(f"Verified {len(names)} stereo cantina crowd recordings")


def stereo(clip, seed, pan, bed):
    """Place each table on its own side of the room with diffuse reflections."""
    import numpy as np
    from scipy.signal import butter, fftconvolve, sosfilt

    rng = np.random.default_rng(seed)
    length = round(RATE * 0.47)
    # A short, bright early return from the walls, with a darker decay
    # from the timber and occupied tables. Different paths feed each ear.
    tail = np.arange(length) / RATE
    source = np.pad(clip, (length, 0), mode="wrap") if bed else np.pad(clip, (0, length))
    distant = sosfilt(butter(2, 3900, "lowpass", fs=RATE, output="sos"), source)
    channels = []
    for ear in (-1, 1):
        ir = rng.normal(size=length) * np.exp(-tail * 14.2)
        ir[:round(RATE * 0.029)] = 0
        ir *= 0.26 / np.linalg.norm(ir)
        for at, gain in [(0.011, 0.19), (0.019, 0.15), (0.035, 0.11), (0.046, 0.08)]:
            ir[round(RATE * (at + rng.uniform(-0.003, 0.003)))] += gain
        wet = fftconvolve(distant, ir)[:len(source)]
        # First arrivals of narrow, pitched laughs stay phase-coherent
        # on mono phone speakers. Delay only the diffuse crowd beds.
        delay = round(max(0, -ear * pan) * RATE * 0.00061) if bed else 0
        direct = np.roll(source, delay) * math.sqrt(1 + ear * pan)
        mixed = direct + wet * (1.32 if bed else 1.0)
        channels.append(mixed[length:] if bed else mixed)
    return np.column_stack(channels)


def master(wave, seed, cue):
    import numpy as np
    from scipy.signal import butter, sosfilt

    bed = cue["kind"] == "room"
    start, end = (round(t * RATE) for t in cue["trim"])
    clip = wave[start:end]
    if len(clip) != end - start or not np.isfinite(clip).all() or np.max(np.abs(clip)) < 0.001:
        raise ValueError("Missing or invalid crowd take")
    low, high = {"room": (90, 6700), "laugh": (115, 5400), "detail": (68, 10800)}[cue["kind"]]
    clip = sosfilt(butter(2, [low, high], "bandpass", fs=RATE, output="sos"), clip)
    if bed:
        # Wrap a second of room tone into itself at constant power. The
        # finished loop can be entered at any point, even mid-crossfade.
        angle = np.linspace(0, np.pi / 2, RATE)
        clip[-RATE:] = clip[-RATE:] * np.cos(angle) + clip[:RATE] * np.sin(angle)
        clip = clip[RATE:]
    else:
        clip[:480] *= np.linspace(0, 1, 480)
        fade = round(RATE * (0.30 if cue["kind"] == "laugh" else 0.036))
        clip[-fade:] *= np.linspace(1, 0, fade)
    mix = stereo(clip, seed, cue["pan"], bed)
    if not bed:
        mix[-2400:] *= np.linspace(1, 0, 2400)[:, None]
    # Keep individual glasses out of the foreground and leave headroom
    # for overlaps, especially on downmix to a single phone speaker.
    if cue["kind"] == "detail":
        mix *= min(0.68 / np.max(np.abs(mix)), 0.062 / np.sqrt(np.mean(mix ** 2)))
    else:
        mix *= (0.129 if bed else 0.153) / np.sqrt(np.mean(mix ** 2))
    return np.tanh(mix / 0.73) * 0.73


def render(book, model_dir, takes, only):
    import soundfile as sf

    if only and not set(only) <= book.keys():
        raise ValueError(f"Unknown cuts: {sorted(set(only) - book.keys())}")
    pipe = None
    if not takes:
        import torch

        torch.set_num_threads(5)
        pipe = moss.load_model(model_dir)
    OUTPUT.mkdir(exist_ok=True)
    alternate_cuts = {cue["source"] for cue in book.values() if "source" in cue}
    retained = {}
    with tempfile.TemporaryDirectory(dir=OUTPUT, prefix=".record-") as temp:
        for name, cue in book.items():
            if only and name not in only:
                continue
            key = cue.get("source", name)
            source = book[key]
            if key in retained:
                raw = retained[key]
            elif takes:
                raw, rate = sf.read(takes / f"{key}.wav")
                if rate != RATE or raw.ndim != 1:
                    raise ValueError(f"Expected mono 48 kHz source for {key}")
            else:
                audio = pipe(prompt=source["prompt"], seconds=source["seconds"], seed=source["seed"],
                             num_inference_steps=moss.STEPS, progress_bar_cmd=iter)
                raw = audio[0, 0].float().cpu().numpy()
            if key in alternate_cuts:
                retained[key] = raw
            edited = master(raw, source["seed"], cue)
            path = Path(temp) / f"{name}.ogg"
            sf.write(path, edited, RATE, format="OGG", subtype="VORBIS", compression_level=0.63)
            cue["sha256"] = sha256(path.read_bytes()).hexdigest()
            print(f"{name}: {len(edited) / RATE:.2f}s", flush=True)
        for path in Path(temp).glob("*.ogg"):
            path.replace(OUTPUT / path.name)
    RECIPE.write_text(json.dumps(book, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["render", "verify"])
    parser.add_argument("--model-dir", type=Path, help="Local MOSS-SoundEffect-v2.0 weights")
    parser.add_argument("--takes", type=Path, help="Remaster previously auditioned raw WAV takes")
    parser.add_argument("--only", nargs="+", help="Render only the named cuts")
    args = parser.parse_args()
    recipe = json.loads(RECIPE.read_text(encoding="utf-8"), object_pairs_hook=moss.unique_keys)
    if args.action == "render":
        # Offloaded PyTorch inference needs a larger native stack on Windows.
        threading.stack_size(32 * 1024 * 1024)
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(render, recipe, args.model_dir, args.takes, args.only).result()
    verify(recipe)
