"""Render local approach calls with the cantina renderer, or verify without ML packages."""
import argparse
import json
import os
from pathlib import Path
import subprocess

import build_cantina_voice as voice


BANK = voice.ROOT / "audio/approach"
MANIFEST = voice.VOICE / "approach.json"
MODEL = voice.ROOT.parent / ".tools/turbo-model"
RADIO = "highpass=f=185,lowpass=f=5150,equalizer=f=2050:t=o:w=1.5:g=2.6"
# Only the project's existing synthetic cockpit and station profiles.
# Caption, source, pitch in semitones, tempo.
CALLS = {
    "ambush_0": ("Unknown contacts closing fast!", "lark", 0, 1.03),
    "ambush_1": ("New contacts, coming right at us.", "vale", 0, 1.05),
    "ambush_2": ("That wing's closing on us.", "lark", 0, 1.02),
    "mining_0": ("You're clear for the belt.", "deck", -1.4, 1.00),
    "mining_1": ("Outbound clearance granted.", "crew", 0.3, 1.00),
    "mining_2": ("Outbound to the belt, you're clear.", "deck", 1.2, 1.02),
    "berth_0": ("Dock control. Cleared to approach.", "crew", -1.2, 1.11),
    "berth_1": ("You're clear to come in.", "deck", -0.6, 1.00),
    "berth_2": ("Berth assigned. Approach approved.", "crew", 0.4, 1.05),
}


def verify():
    clips = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if clips.keys() != CALLS.keys() or {p.stem for p in BANK.glob("*.ogg")} != CALLS.keys():
        raise ValueError("Missing or obsolete approach recordings")
    for key, (text, *_) in CALLS.items():
        audio = (BANK / f"{key}.ogg").read_bytes()
        if not audio.startswith(b"OggS") or clips[key] != {"text": text, "audio": voice.digest(audio)}:
            raise ValueError(f"Recording out of sync: {key}")
    print(f"Verified {len(clips)} approach calls")


def encode(samples):
    # A random Ogg stream serial would alter the checksum on each build.
    return subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(voice.RATE), "-ac", "1", "-i", "pipe:0",
         "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "8", "-f", "ogg", "pipe:1"],
        input=samples.astype("<f4").tobytes(), stdout=subprocess.PIPE, check=True).stdout


def render(model_dir):
    import torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS

    torch.set_num_threads(min(4, os.cpu_count() or 1))
    model = ChatterboxTurboTTS.from_local(str(model_dir), "cpu", nano=False)
    assert model.sr == voice.RATE
    profiles, recordings = {}, {}
    for key, (text, source, shift, speed) in CALLS.items():
        if source not in profiles:
            reference = voice.VOICE / f"profiles/{source}.wav"
            if source in ("deck", "crew"):
                reference = Path(__file__).parent / f"cantina_cast/{source}.flac"
            model.prepare_conditionals(str(reference))
            profiles[source] = model.conds
        model.conds = profiles[source]
        speech = voice.perform(model, key, "radio", text)
        samples = voice.master(speech, (source, shift, speed, RADIO))
        seconds = len(samples) / voice.RATE
        if seconds > 2.35:
            raise ValueError(f"{key} exceeds the radio window at {seconds:.2f}s")
        recordings[key] = encode(samples)
        print(f"{key} {seconds:.2f}s", flush=True)
    BANK.mkdir(parents=True, exist_ok=True)
    clips = {}
    for key, audio in recordings.items():
        (BANK / f"{key}.ogg").write_bytes(audio)
        clips[key] = {"text": CALLS[key][0], "audio": voice.digest(audio)}
    MANIFEST.write_text(json.dumps(clips, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["render", "verify"])
    parser.add_argument("--model-dir", type=Path, default=MODEL)
    args = parser.parse_args()
    if args.action == "render":
        render(args.model_dir)
    verify()
