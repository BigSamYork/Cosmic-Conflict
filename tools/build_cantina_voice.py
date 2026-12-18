"""Record the Last Orbit cast locally or verify the bundled speech without ML packages."""

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1] / "current_dev"
BANK = ROOT / "audio/cantina"
VOICE = ROOT / "assets/voice"
BOOK = VOICE / "cantina.json"
RECEIPT = VOICE / "generated-cantina.json"
MODEL = "ResembleAI/chatterbox-turbo"
REVISION = "749d1c1a46eb10492095d68fbcf55691ccf137cd"
RATE = 24000
FLOOR = {"bump", "again", "stew", "ale", "both", "broken"}

# All source voices are synthetic. Pitch in semitones, tempo and EQ are
# baked into the takes. The second regular and the engineer wear a vocoder.
REGULARS = [
    ("lark", -1.55, 1.035, "equalizer=f=270:t=o:w=1:g=2.2"),
    ("vale", -2.75, 0.965, "highpass=f=165,lowpass=f=4900,equalizer=f=980:t=o:w=1:g=3,aecho=0.92:0.94:23:0.17"),
    ("vale", -1.30, 0.927, "equalizer=f=205:t=o:w=1:g=2.5,equalizer=f=3200:t=o:w=1:g=2.5"),
    ("stock", 0.10, 0.974, "equalizer=f=360:t=o:w=1:g=-1.8"),
]
WALKERS = [
    ("deck", -0.55, 1.05, "equalizer=f=180:t=o:w=1:g=3"),
    ("crew", 1.15, 1.08, "equalizer=f=1400:t=o:w=1:g=2"),
    ("deck", 1.05, 0.98, "highpass=f=225,lowpass=f=4600,tremolo=f=39:d=0.28,aecho=0.94:0.92:17:0.25"),
    ("crew", -1.95, 0.975, "equalizer=f=280:t=o:w=1:g=3"),
    ("crew", 0.0, 1.02, "highpass=f=150,lowpass=f=6800"),
    ("deck", -2.10, 1.04, "equalizer=f=440:t=o:w=1:g=3"),
    ("deck", -3.85, 0.96, "equalizer=f=260:t=o:w=1:g=2,aecho=0.90:0.95:36:0.11"),
]

# Explicit alternate takes keep an auditioned performance reproducible.
RETAKES = {
    "greet_1": (1, ""), "inspect_0": (1, ""), "details_2": (1, ""),
    "declined_2": (1, ""), "busy_0": (1, ""), "busy_2": (1, ""),
    "late_2": (1, ""), "request_1": (1, ""),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def script():
    lines = {}
    for event, captions in json.loads(BOOK.read_text(encoding="utf-8")).items():
        cast = WALKERS if event in FLOOR else REGULARS
        if not event.isalpha() or len(captions) != len(cast) or not all(captions):
            raise ValueError(f"Incomplete cast for {event}")
        for role, (text, profile) in enumerate(zip(captions, cast)):
            lines[f"{event}_{role}"] = (event, text, profile)
    return lines


def verify(lines):
    receipt = json.loads(RECEIPT.read_text(encoding="utf-8"))
    clips = receipt["clips"]
    if receipt["model"] != MODEL or receipt["revision"] != REVISION or lines.keys() != clips.keys():
        raise ValueError("Cantina script, cast or voice renderer changed")
    if {path.stem for path in BANK.glob("*.ogg")} != lines.keys():
        raise ValueError("Missing or obsolete cantina recordings")
    for key, (_, caption, _) in lines.items():
        item = clips[key]
        clip = (BANK / f"{key}.ogg").read_bytes()
        if (not clip.startswith(b"OggS") or digest(clip) != item["audio"]
                or digest(caption.encode()) != item["text"]):
            raise ValueError(f"Recording out of sync with caption: {key}")
        if max(base64.b64decode(item["mouth"], validate=True), default=0) < 128:
            raise ValueError(f"No lip movement recorded for {key}")
    print(f"Verified {len(clips)} cantina voice lines")


def perform(model, key, event, text):
    import numpy as np
    import torch

    shout = event in FLOOR - {"bump"} or event == "scratch"
    direction = "[angry] " if shout or event == "bump" else ""
    take, direction = RETAKES.get(key, (0, direction))
    seed = int(digest(f"{key}/{take}/{text}".encode())[:8], 16)
    torch.manual_seed(seed)
    delivery = direction + text.replace("’", "'")
    wav = model.generate(delivery, temperature=0.84 if shout else 0.70).flatten().numpy()
    active = np.flatnonzero(np.abs(wav) > 0.009)
    if not len(active) or not np.isfinite(wav).all():
        raise ValueError(f"Invalid speech for {key}")
    return wav[max(0, active[0] - RATE // 32):active[-1] + RATE // 16]


def master(wav, profile):
    import numpy as np

    _, shift, speed, eq = profile
    ratio = 2 ** (shift / 12)
    effects = (f"asetrate={round(RATE * ratio)},aresample={RATE},atempo={speed / ratio:.6f},"
               f"highpass=f=78,{eq},acompressor=threshold=0.11:ratio=2.5:attack=5:release=70,"
               "apad=pad_dur=0.02,aecho=0.96:0.94:29|51:0.062|0.037")
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "pipe:0",
         "-af", effects, "-f", "f32le", "-ar", str(RATE), "-ac", "1", "pipe:1"],
        input=wav.astype("<f4").tobytes(), stdout=subprocess.PIPE, check=True)
    out = np.frombuffer(result.stdout, dtype="<f4").copy()
    if len(out) < RATE // 4 or not np.isfinite(out).all() or np.max(np.abs(out)) < 0.025:
        raise ValueError("Missing or invalid mastered audio")
    audible = out[np.abs(out) > 0.012]
    out *= min(0.81 / np.max(np.abs(out)), 0.149 / np.sqrt(np.mean(audible ** 2)))
    fade = np.linspace(0, 1, 144)
    out[:len(fade)] *= fade
    out[-len(fade):] *= fade[::-1]
    return out


def articulation(wav):
    # One byte per 40 ms of actual speech. Retain the rests between phrases.
    import numpy as np

    width = RATE // 25
    frames = np.pad(wav, (0, -len(wav) % width)).reshape(-1, width)
    power = np.sqrt(np.mean(frames ** 2, axis=1))
    extent = np.percentile(power, 92)
    opening = np.clip((power - 0.009) / max(0.025, extent - 0.009), 0, 1) ** 0.67
    return base64.b64encode(np.rint(opening * 255).astype("u1").tobytes()).decode("ascii")


def render(lines, model_path, only):
    import soundfile as sf
    import torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS

    if only and not set(only) <= lines.keys():
        raise ValueError(f"Unknown IDs: {sorted(set(only) - lines.keys())}")
    torch.set_num_threads(min(6, os.cpu_count() or 1))
    device = os.getenv("COSMIC_TTS_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
    if not model_path:
        from huggingface_hub import snapshot_download
        model_path = snapshot_download(
            MODEL, revision=REVISION, allow_patterns=["*.json", "*.txt", "conds.pt",
                "t3_turbo_v1.safetensors", "s3gen_meanflow.safetensors", "ve.safetensors"])
    model = ChatterboxTurboTTS.from_local(str(model_path), device, nano=False)
    assert model.sr == RATE
    profiles = {"stock": model.conds}
    clips = json.loads(RECEIPT.read_text(encoding="utf-8"))["clips"] if only and RECEIPT.exists() else {}
    BANK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BANK, prefix=".record-") as tmp:
        for key, (event, text, profile) in lines.items():
            if only and key not in only:
                continue
            source = profile[0]
            if source not in profiles:
                reference = VOICE / f"profiles/{source}.wav"
                if source in ("deck", "crew"):
                    reference = Path(__file__).parent / f"cantina_cast/{source}.flac"
                model.prepare_conditionals(str(reference))
                profiles[source] = model.conds
            model.conds = profiles[source]
            wav = master(perform(model, key, event, text), profile)
            path = Path(tmp) / f"{key}.ogg"
            sf.write(path, wav, RATE, format="OGG", subtype="VORBIS", compression_level=0.8)
            clips[key] = {"text": digest(text.encode()), "audio": digest(path.read_bytes())}
            clips[key]["mouth"] = articulation(wav)
            print(f"{key} {len(wav) / RATE:.2f}s", flush=True)
        if lines != script():
            raise RuntimeError("Dialogue changed while recording")
        for take in Path(tmp).glob("*.ogg"):
            take.replace(BANK / take.name)
    receipt = {"model": MODEL, "revision": REVISION, "clips": dict(sorted(clips.items()))}
    RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["render", "verify"])
    local = ROOT.parent / ".tools/turbo-model"
    parser.add_argument("--model-dir", type=Path,
                        default=os.getenv("COSMIC_TTS_MODEL") or (local if local.is_dir() else None))
    parser.add_argument("--only", nargs="+", help="Re-record just these IDs after a script edit")
    args = parser.parse_args()
    if args.action == "render":
        render(script(), args.model_dir, args.only)
    verify(script())
