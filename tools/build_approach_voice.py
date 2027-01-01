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
RADIO = "highpass=f=185,lowpass=f=5400,equalizer=f=2150:t=o:w=1.4:g=2.6"
# Only the project's existing synthetic cockpit and station profiles.
# Keep the same tender pilot on departure and return, even across a reload.
TENDER = ("deck", -0.7, 1.09)
CONTROL = ("crew", -2.2, 0.94)
CUSTOMS = ("crew", -1.2, 1.01)
# Caption, source, pitch in semitones, tempo.
CALLS = {
    "ambush_0": ("Unknown contacts closing fast!", "lark", 0.0, 1.08),
    "ambush_1": ("New contacts, coming right at us.", "vale", 0.0, 1.09),
    "ambush_2": ("That wing's closing on us.", "lark", 0.0, 1.07),
    "mining_0": ("You're clear for the belt.", "deck", -1.4, 1.02),
    "mining_1": ("Outbound clearance granted.", "crew", 0.3, 1.02),
    "mining_2": ("Outbound to the belt, you're clear.", "deck", 1.1, 1.04),
    "berth_0": ("Dock control. Cleared to approach.", "crew", -1.2, 1.10),
    "berth_1": ("You're clear to come in.", "deck", -0.6, 1.02),
    "berth_2": ("Berth assigned. Approach approved.", "crew", 0.4, 1.06),
    "escort_0": ("Tender on your wing. Cover us.", *TENDER),
    "escort_1": ("We're in formation. Watch our six.", *TENDER),
    "escort_2": ("We're with you. Keep us covered.", *TENDER),
    "escorted_0": ("Thanks, escort. Breaking for port.", "deck", -0.7, 1.04),
    "escorted_1": ("Turning for home. Thanks, pilot.", "deck", -0.7, 1.04),
    "escorted_2": ("Heading in. Thanks for the cover.", "deck", -0.7, 1.04),
    "lost_0": ("Tender lost. You're clear to return.", *CONTROL),
    "lost_1": ("We lost the tender. Come home.", *CONTROL),
    "lost_2": ("Tender destroyed. Return to port.", *CONTROL),
    "patrol_0": ("Patrol, clear the approach of raiders.", "crew", 0.4, 1.13),
    "patrol_1": ("Get those raiders off the station.", "crew", 0.4, 1.08),
    "patrol_2": ("Raiders inbound. Clear the approach.", "crew", 0.4, 1.08),
    "arrest_0": ("Pilot, you're under arrest.", *CUSTOMS),
    "arrest_1": ("Customs violation. Take them in.", *CUSTOMS),
    "arrest_2": ("Got you. You're coming with us.", *CUSTOMS),
    "warrant_0": ("Warrant confirmed. Take them down!", "crew", -1.8, 1.08),
    "warrant_1": ("Patrol, that's our fugitive!", "deck", -2.1, 1.06),
    "warrant_2": ("All units, box that ship in!", "vale", -0.3, 1.08),
    "blockade_0": ("All flights, close the net!", "lark", -1.4, 1.09),
    "blockade_1": ("Guns free! Cut off their escape!", "deck", -0.4, 1.09),
    "blockade_2": ("Fleet command. Engage the intruder.", "vale", -1.8, 1.08),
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


def render_call_speech(model, key, text):
    import io
    import re
    import numpy as np

    group = key.rsplit("_", 1)[0]
    urgent_groups = {"ambush", "patrol", "warrant", "blockade"}
    if group == "lost":
        # Somber grief: split sentences with an explicit 260 ms beat pause (at speed=0.93..0.94)
        sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
        parts = []
        for idx, sent in enumerate(sents):
            seg = voice.perform(model, f"{key}_p{idx}", "radio", sent, temperature_override=0.63)
            # Tight clause trim so total stays <= 2.35s with a true ~250ms somber pause
            act = np.flatnonzero(np.abs(seg) > 0.010)
            if len(act):
                seg = seg[max(0, int(act[0]) - int(voice.RATE * 0.04)):min(len(seg), int(act[-1]) + int(voice.RATE * 0.045))]
            parts.append(seg)
            if idx < len(sents) - 1:
                parts.append(np.zeros(int(voice.RATE * 0.19), dtype=np.float32))
        return np.concatenate(parts)

    if key == "arrest_0":
        # Cold authority: 180 ms pause after "Pilot,"
        s1 = voice.perform(model, "arrest_0_a", "radio", "Pilot,", temperature_override=0.64)
        s2 = voice.perform(model, "arrest_0_b", "radio", "you're under arrest.", temperature_override=0.65)
        for arr in (s1, s2):
            act = np.flatnonzero(np.abs(arr) > 0.010)
        a1 = np.flatnonzero(np.abs(s1) > 0.010)
        a2 = np.flatnonzero(np.abs(s2) > 0.010)
        s1 = s1[max(0, int(a1[0]) - int(voice.RATE * 0.05)):min(len(s1), int(a1[-1]) + int(voice.RATE * 0.04))]
        s2 = s2[max(0, int(a2[0]) - int(voice.RATE * 0.04)):min(len(s2), int(a2[-1]) + int(voice.RATE * 0.06))]
        return np.concatenate([s1, np.zeros(int(voice.RATE * 0.11), dtype=np.float32), s2])

    if group in urgent_groups:
        temp = 0.80
    elif group == "arrest":
        temp = 0.65
    elif group == "escort":
        temp = 0.74
    elif group == "escorted":
        temp = 0.68
    else:
        temp = 0.69
    return voice.perform(model, key, "radio", text, temperature_override=temp)


def render(model_dir):
    import io
    import numpy as np
    from scipy import signal
    import soundfile as sf
    import torch
    from chatterbox.tts_turbo import ChatterboxTurboTTS

    torch.set_num_threads(min(3, os.cpu_count() or 1))
    device = os.getenv("COSMIC_TTS_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
    model = ChatterboxTurboTTS.from_local(str(model_dir), device, nano=False)
    assert model.sr == voice.RATE
    # Urgent [angry] direction on all 12 combat/pursuit calls without stage directions in captions.
    urgent = {
        "ambush_0": 0, "ambush_1": 0, "ambush_2": 0,
        "patrol_0": 0, "patrol_1": 0, "patrol_2": 0,
        "warrant_0": 3, "warrant_1": 2, "warrant_2": 0,
        "blockade_0": 0, "blockade_1": 0, "blockade_2": 0,
    }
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
        speech = render_call_speech(model, key, text)
        cur_speed = speed
        for _ in range(6):
            samples = voice.master(speech, (source, shift, cur_speed, RADIO), room_echo=False)
            seconds = len(samples) / voice.RATE
            if seconds <= 2.33:
                break
            cur_speed = round(cur_speed * max(1.06, (seconds / 2.28)), 4)
        if seconds > 2.35:
            raise ValueError(f"{key} exceeds the radio window at {seconds:.2f}s")
        # Guarantee Ogg decoded true peak <= -1.0 dBFS (~0.891)
        for _ in range(4):
            ogg_bytes = encode(samples)
            decoded, _ = sf.read(io.BytesIO(ogg_bytes), dtype="float32")
            tp = float(np.max(np.abs(signal.resample_poly(decoded, 4, 1, window=("kaiser", 9.0)))))
            pk = max(float(np.max(np.abs(decoded))), tp)
            if pk <= 0.885:
                break
            samples = (samples * (0.84 / pk)).astype(np.float32)
        recordings[key] = ogg_bytes
        print(f"{key} {len(decoded) / voice.RATE:.2f}s", flush=True)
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
