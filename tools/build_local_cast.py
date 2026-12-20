"""Bake the rescue cantinas' voices and 25 Hz articulation tracks offline."""

import argparse
import base64
import json
from pathlib import Path

from build_cantina_voice import BANK, BOOK, FLOOR, RATE, VOICE, articulation, digest


RECEIPT = VOICE / "generated-cantina-locals.json"
# Quartermaster, fence, prospector, surgeon. Seating never changes these slots.
CAST = {
    "ignis": [
        ("af_kore", 1.04, "A furnace pipe split under our cold store. Get these vaccines to the clinic while the seals hold."),
        ("am_onyx", .95, "Those transponders came out of the slag heap. Customs thinks they melted. Keep it that way."),
        ("bm_george", .94, "The smelter wants a sample, not a story. Bring me two fresh cores from the belt."),
        ("bf_emma", 1.02, "Our survey crew missed the ash warning. Land at the marked pad and check on them in person."),
    ],
    "cryo": [
        ("bf_alice", .98, "It's warm inside a running ship. Keep both vaccine cases sealed until the clinic takes them."),
        ("am_echo", 1.06, "A patrol lost these codes in a whiteout. One tonne of transponders. No customs declarations."),
        ("am_santa", .92, "Don't let the frost on the rocks fool you. I need two fresh iridium cores from the belt."),
        ("af_sarah", .96, "The last voice I heard was asking for a heat pack. Land at the pad and find that survey team."),
    ],
    "vespera": [
        ("af_nova", 1.09, "The last train left without the vaccines. I've got two coolers and a clinic waiting on you."),
        ("bm_lewis", 1.03, "The city logs every ship twice. These transponders make the second entry interesting. Avoid customs."),
        ("am_eric", 1.07, "See those lights? Every one needs iridium. Bring back two fresh cores and I'll cut you in."),
        ("af_jessica", 1.04, "Too much signal noise to tell if they're alive. Land at the survey pad and go in on foot."),
    ],
    "xylo": [
        ("af_heart", .97, "The fever crossed the reed beds last night. I need these vaccine coolers delivered to the clinic."),
        ("am_fenrir", .93, "Hide the transponders under your clean cargo. If customs asks, you never saw me."),
        ("bm_fable", 1.02, "The hive grows over everything except fresh iridium. Bring me two new cores from the belt."),
        ("bf_isabella", .95, "Someone at the survey pad is tapping on an open channel. Land there and check on foot."),
    ],
    "thalassa": [
        ("bf_lily", 1.03, "The tender lost a pontoon in the storm. Can you get both vaccine coolers to the clinic?"),
        ("am_liam", .98, "These transponders belonged to ships that went under. Keep them clear of customs."),
        ("am_michael", .96, "Salt eats every seal in the yard. I need two fresh cores for the next batch of alloy."),
        ("af_aoede", 1.01, "The rescue channel went quiet after the lightning strike. Land at the marked pad and search on foot."),
    ],
    "kharon": [
        ("af_bella", 1.02, "The sand has buried our supply road. Fly these vaccines to the clinic before the coolers fail."),
        ("am_puck", 1.08, "New codes, old ships. Get my transponders past customs and the money is yours."),
        ("bm_daniel", .91, "I can read the dunes, but I need proof of that claim. Two fresh cores from the belt will do."),
        ("af_alloy", .99, "The survey camp stopped answering after the last dust storm. Land at their pad and take a look on foot."),
    ],
}
ILEX = {
    "greet": "I'm Ilex Seven. I used to punch tickets on the night line. I still save a seat for the last passenger.",
    "inspect": "A child gave me this token when the trains stopped. She said machines should get to ride for free.",
    "details": "I count the names on the evacuation list. When the last one boards, I'm taking that train myself.",
}


def script():
    lines = json.loads(BOOK.read_text(encoding="utf-8"))
    for sector, crew in CAST.items():
        for role, (voice, speed, greeting) in enumerate(crew):
            for event, captions in lines.items():
                if event not in FLOOR:
                    text = greeting if event == "greet" else captions[role]
                    yield f"{sector}/{event}_{role}", text, voice, speed
    for event, caption in ILEX.items():
        yield f"vespera/{event}_4", caption, "am_adam", .95
    for event, captions in lines.items():
        if event not in FLOOR and event not in ("greet", "inspect"):
            for role, text in enumerate(captions):
                yield f"ilex/{event}_{role}", text, "am_adam", .95


def lip_shape(wav):
    """Dark rounded vowels through bright spread vowels; rests use the neutral shape."""
    import numpy as np

    width = RATE // 25
    frames = np.pad(wav, (0, -len(wav) % width)).reshape(-1, width)
    energy = abs(np.fft.rfft(frames * np.hanning(width))) ** 2
    low = energy[:, 12:38].sum(axis=1)
    high = energy[:, 48:128].sum(axis=1)
    colour = np.tanh(.38 * np.log((high * 3 + .1) / (low + .1)))
    smooth = np.convolve(colour, [.2, .6, .2], mode="same")
    return base64.b64encode(np.rint(127.5 * (1 + smooth)).astype("u1").tobytes()).decode("ascii")


def reed_bed_voice(key, wav):
    import numpy as np
    from scipy import signal

    if key.endswith("_3"):
        # Sorrel: lift the formants as well as the pitch, without racing the line.
        return signal.resample_poly(wav, 100, 115)
    # Ivo's trunk adds a low, moving resonance behind the consonants.
    dry = signal.resample_poly(wav, 112, 100)
    throat = signal.sosfilt(signal.butter(2, [95, 780], fs=RATE, btype="bandpass", output="sos"), dry)
    t = np.arange(len(dry)) / RATE
    delay = .021 + .002 * np.sin(2 * np.pi * 2.4 * t)
    resonance = np.interp(t - delay, t, throat, left=0)
    return dry + .38 * resonance + .22 * throat * np.sin(2 * np.pi * 41 * t)


def render(model_dir, only):
    import numpy as np
    import onnxruntime as ort
    import soundfile as sf
    from kokoro_onnx import Kokoro

    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model_dir / "kokoro-v1.0.int8.onnx"), sess_options=options,
                                   providers=["CPUExecutionProvider"])
    model = Kokoro.from_session(session, str(model_dir / "voices-v1.0.bin"))
    clips = json.loads(RECEIPT.read_text(encoding="utf-8")) if only else {}
    if only and not set(only) <= {key for key, *_ in script()}:
        raise ValueError("Unknown local take ID")
    for key, text, voice, speed in script():
        if only and key not in only:
            continue
        reed = key.startswith("xylo/") and key.endswith(("_2", "_3"))
        style = voice
        if reed:
            if key.endswith("_3"):
                style = .56 * model.get_voice_style("af_bella") + .44 * model.get_voice_style(voice)
                speed = .93
            else:
                style = .68 * model.get_voice_style(voice) + .32 * model.get_voice_style("bm_george")
                speed = 1.00 if key == "xylo/details_2" else 1.06
        wav, rate = model.create(text, voice=style, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        if reed:
            wav = reed_bed_voice(key, wav)
        if voice == "am_adam":
            # A short resonant double and mild modulator retain intelligibility.
            wav = wav * (1 + .115 * np.sin(np.arange(len(wav)) * 2 * np.pi * 43 / rate))
            wav[337:] += .18 * wav[:-337].copy()
        if rate != RATE or len(wav) < RATE // 4 or not np.isfinite(wav).all() or abs(wav).max() < .02:
            raise ValueError(f"Invalid voice output: {key}")
        wav *= min(.86 / abs(wav).max(), .14 / np.sqrt(np.mean(wav[abs(wav) > .01] ** 2)))
        file = BANK / f"{key}.ogg"
        file.parent.mkdir(exist_ok=True)
        # Lossy decoding can create new intersample peaks. Leave headroom
        # before the voice is mixed with crowd, music and room effects.
        for _ in range(3):
            sf.write(file, wav, rate, format="OGG", subtype="VORBIS", compression_level=.8)
            decoded, _ = sf.read(file, dtype="float32")
            peak = abs(decoded).max()
            if peak <= .98:
                break
            wav *= .83 / peak
        else:
            raise ValueError(f"Clipped recording: {key}")
        clips[key] = {"text": text, "voice": voice, "audio": digest(file.read_bytes()),
                      "mouth": articulation(decoded), "shape": lip_shape(decoded)}
        if len(clips) % 22 == 0:
            print(key, voice, len(clips), flush=True)
    RECEIPT.write_text(json.dumps(clips, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def verify():
    clips = json.loads(RECEIPT.read_text(encoding="utf-8"))
    expected = {key: (text, voice) for key, text, voice, _ in script()}
    speakers = {voice for _, voice in expected.values()}
    if clips.keys() != expected.keys() or len(speakers) != 25:
        raise ValueError("Incomplete mission cast")
    for key, (text, voice) in expected.items():
        data = (BANK / f"{key}.ogg").read_bytes()
        item = clips[key]
        if not data.startswith(b"OggS") or item["audio"] != digest(data) or (item["text"], item["voice"]) != (text, voice):
            raise ValueError(f"Stale local recording: {key}")
        jaw, shape = [base64.b64decode(item[k], validate=True) for k in ("mouth", "shape")]
        if len(jaw) != len(shape) or max(jaw, default=0) < 128 or len(set(shape)) < 3:
            raise ValueError(f"Invalid facial animation: {key}")
    print(f"Verified {len(clips)} performances across {len(speakers)} local voices")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", type=Path, metavar="MODEL_DIR")
    parser.add_argument("--only", nargs="+", metavar="SECTOR/EVENT_ROLE")
    args = parser.parse_args()
    if args.only and not args.render:
        parser.error("--only requires --render")
    if args.render:
        render(args.render, args.only)
    verify()
