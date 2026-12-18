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
# Keep the same tender pilot on departure and return, even across a reload.
TENDER = ("deck", -0.7, 1.11)
CONTROL = ("crew", -2.6, 1.04)
CUSTOMS = ("crew", -1.2, 1.03)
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
    "escort_0": ("Tender on your wing. Cover us.", *TENDER),
    "escort_1": ("We're in formation. Watch our six.", *TENDER),
    "escort_2": ("We're with you. Keep us covered.", *TENDER),
    "escorted_0": ("Thanks, escort. Breaking for port.", *TENDER),
    "escorted_1": ("Turning for home. Thanks, pilot.", *TENDER),
    "escorted_2": ("Heading in. Thanks for the cover.", *TENDER),
    "lost_0": ("Tender lost. You're clear to return.", *CONTROL),
    "lost_1": ("We lost the tender. Come home.", *CONTROL),
    "lost_2": ("Tender destroyed. Return to port.", *CONTROL),
    "patrol_0": ("Patrol, clear the approach of raiders.", "crew", 0.4, 1.13),
    "patrol_1": ("Get those raiders off the station.", "crew", 0.4, 1.06),
    "patrol_2": ("Raiders inbound. Clear the approach.", "crew", 0.4, 1.06),
    "arrest_0": ("Pilot, you're under arrest.", *CUSTOMS),
    "arrest_1": ("Customs violation. Take them in.", *CUSTOMS),
    "arrest_2": ("Got you. You're coming with us.", *CUSTOMS),
    "warrant_0": ("Warrant confirmed. Take them down!", "crew", -1.9, 1.065),
    "warrant_1": ("Patrol, that's our fugitive!", "deck", -2.35, 1.04),
    "warrant_2": ("All units, box that ship in!", "vale", -0.3, 1.06),
    "blockade_0": ("All flights, close the net!", "lark", -2.2, 1.08),
    "blockade_1": ("Guns free! Cut off their escape!", "deck", -0.4, 1.075),
    "blockade_2": ("Fleet command. Engage the intruder.", "vale", -2.5, 1.055),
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
    # Retain the selected command takes without including stage directions in captions.
    urgent = {"warrant_0": 1, "warrant_1": 0, "blockade_0": 0, "blockade_1": 0}
    voice.RETAKES.update({key: (take, "[angry] ") for key, take in urgent.items()})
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
