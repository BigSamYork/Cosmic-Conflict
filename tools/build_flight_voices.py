"""Offline direction and mastering for flight, cinematic and featured boss dialogue."""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import onnxruntime as ort
import soundfile as sf
from kokoro_onnx import Kokoro
from scipy import signal

from build_cantina_voice import RATE, ROOT, VOICE, digest
from build_approach_voice import BANK, CALLS, MANIFEST


MODEL = "hexgrad/Kokoro-82M"
REVISION = "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"
PACK = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"
CAST = {
    "lark": {"bf_lily": .52, "bf_emma": .31, "af_heart": .17},
    "vale": {"am_michael": .62, "am_fenrir": .38},
    "kharon_orbit": {"am_onyx": .7, "bm_george": .3},
    "ignis_ground": {"am_fenrir": .68, "am_michael": .32},
}
PACE = {"lark": 1.01, "vale": .98, "ignis_ground": .96, "kharon_orbit": .94}
URGENT = {"ejection", "hull_critical", "shields_empty", "overheat", "laser_gate", "xylo_acid"}
MEASURED = {"hazards_09", "hazards_10", "damage_03", "routes_06", "clearance", "honor_pass", "convoy_lock"}


def engine(folder):
    model = folder / "kokoro-v1.0.int8.onnx"
    voices = folder / "voices-v1.0.bin"
    if digest(model.read_bytes()) != REVISION or digest(voices.read_bytes()) != PACK:
        raise ValueError("Expected the Kokoro ONNX v1.0 int8 model and v1.0 voice pack")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model), sess_options=options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(voices))


def pronunciation(tokenizer, text, lark):
    spoken = (text.replace("0600", "oh six hundred").replace("Aegis-4", "Aegis Four")
              .replace("EMP", "E M P").replace("—", ", ").replace("’", "'")
              .replace("jump-coordinates", "jump coordinates").replace("Bore-Mech", "Bore Mech")
              .replace("Xylo-Mire", "Xylo Mire"))
    phones = tokenizer.phonemize(spoken, lang="en-gb" if lark else "en-us")
    phones = (phones.replace("ɪɡniz", "ˈɪɡnɪs").replace("kˈɑːɹɹən", "kˈɑːɹən")
              .replace("tˈakɪən", "tˈækɪɒn").replace("saɪˈan", "sˈaɪən"))
    if lark:
        # Non-rhotic base, then General Australian FACE, PRICE, MOUTH and START.
        phones = (phones.replace("eɪ", "ɛɪ").replace("aɪ", "ɑɪ")
                  .replace("aʊ", "æʊ").replace("ɑː", "aː").replace("təʊmˈaːs", "tˈɒməs"))
        phones = (phones.replace("ɡˈiːzəz", "ɡˈɑɪzəz")
                  .replace("ɹˈɛɪdaː", "ɹˈeɪdɑː").replace("vˈɛspəɹə", "vˈɛspəɹˌə")
                  .replace("kˈaːɹən", "kˈɑːɹɒn").replace("hˈaːbə", "hˈɑːbə"))
        if "complimentary" in text.lower() and "kˌɒmplɪmˈɛntəɹi" not in phones:
            raise ValueError(f"Check the stressed MEN syllable: {phones}")
    else:
        phones = phones.replace("toʊmˈɑːs", "tˈɑːməs")
    if not phones or set(phones) - tokenizer.vocab.keys():
        raise ValueError(f"Unrenderable phonemes for {text}: {phones}")
    return phones


def master(pcm, bass=False):
    if not np.isfinite(pcm).all() or len(pcm) < RATE // 4:
        raise ValueError("Invalid synthesis")
    pcm = signal.sosfilt(signal.butter(2, 58 if bass else 74, fs=RATE, btype="high", output="sos"), pcm)
    active = np.flatnonzero(abs(pcm) > .009)
    if not len(active):
        raise ValueError("Silent take")
    pcm = pcm[max(0, active[0]-960):active[-1]+1681]
    level = np.sqrt(np.mean(pcm[abs(pcm) > .01] ** 2))
    pcm = .91 * np.tanh(pcm * .16 / level)
    ramp = np.linspace(0, 1, 180)
    pcm[:180] *= ramp
    pcm[-180:] *= ramp[::-1]
    return np.pad(pcm, (240, 720)).astype(np.float32)


def perform(model, line, film=False):
    role = line.get("speaker", "lark")
    text = line["text"]
    style = sum(w * model.get_voice_style(actor) for actor, w in CAST[role].items())
    pace = PACE[role]
    if film:
        pace *= .965
    if line["id"] in MEASURED:
        pace = .954
    if line["id"] == "damage_07":
        pace = 1.01
    if line.get("event") in URGENT:
        pace *= 1.055
    boss = role in ("ignis_ground", "kharon_orbit")
    parts, captions = [], []
    for sentence in re.split(r"(?<=[.!?])\s+", text) if boss else [text]:
        if parts:
            parts.append(np.zeros(round(.32 * RATE), dtype=np.float32))
        captions.append({"start": round(sum(map(len, parts))/RATE, 3), "text": sentence})
        phones = pronunciation(model.tokenizer, sentence, role == "lark")
        audio, rate = model.create(phones, voice=style, is_phonemes=True, speed=pace)
        if rate != RATE:
            raise ValueError(f"Unexpected sample rate {rate}")
        if boss:
            # Low, close-miked command vs. a brighter, punchier trailer read.
            audio = signal.resample_poly(audio, 113 if role == "kharon_orbit" else 109, 100)
            bottom = signal.sosfilt(signal.butter(2, 245, fs=RATE, output="sos"), audio)
            audio += bottom * (.32 if role == "kharon_orbit" else .17)
            if role == "ignis_ground":
                audio = np.tanh(audio * 1.65)
                audio[1704:] += .092 * audio[:-1704].copy()
        parts.append(master(audio, boss))
    return np.concatenate(parts), captions


def record(model, name, output, only):
    source = VOICE / f"{name}.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    destination = ROOT / "assets" / output
    index = destination / f"generated-{Path(output).name}.json"
    if name == "lines":
        lines = [line for section in data["sections"] for line in section["lines"]]
    elif name == "bosses":
        lines = [dict(id=f"{role}_{event}", speaker=role, event=event, text=text)
                 for role, cues in data.items() for event, text in cues.items()]
    else:
        lines = data["cues"]
    mixed = name in ("bosses", "boarding", "rescues")
    old = {}
    if mixed or only:
        proof = json.loads(index.read_text(encoding="utf-8"))
        old = {clip["id"]: clip for clip in proof["clips"]}
    else:
        proof = dict(model=MODEL, revision=REVISION, voice=data.get("voice", "opening cast"),
                     rate=RATE, channels=1)
    destination.mkdir(exist_ok=True)
    clips = []
    performed = set()
    for line in lines:
        key, text = line["id"], line["text"]
        role = line.get("speaker", "lark")
        target = destination / f"{key}.wav"
        if role not in CAST or (only and key not in only):
            item = old[key]
            if item["text_sha256"] != digest(text.encode()) or item["audio_sha256"] != digest(target.read_bytes()):
                raise ValueError(f"Stale take: {target}")
            clips.append(item)
            continue
        pcm, pages = perform(model, line, name in ("opening", "completion"))
        sf.write(target, pcm, RATE, subtype="PCM_16")
        item = dict(id=key, speaker=role, event=line.get("event", ""),
                    text_sha256=digest(text.encode()), audio_sha256=digest(target.read_bytes()),
                    seconds=round(len(pcm)/RATE, 3), bytes=target.stat().st_size)
        if mixed:
            item.update(model=MODEL, revision=REVISION)
        if name == "bosses":
            item["captions"] = pages
        clips.append(item)
        performed.add(key)
        print(name, key, item["seconds"], flush=True)
    if not performed:
        return performed
    proof.update(catalog_sha256=digest(source.read_bytes().replace(b"\r\n", b"\n")), clips=clips)
    index.write_text(json.dumps(proof, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return performed


def radio_calls(model):
    clips = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for key in ("ambush_0", "ambush_1", "ambush_2"):
        text, role, *_ = CALLS[key]
        pcm, _ = perform(model, dict(id=key, speaker=role, text=text, event="ejection"))
        if len(pcm) > 2.35 * RATE:
            raise ValueError(f"Long transit call: {key}")
        path = BANK / f"{key}.ogg"
        sf.write(path, pcm, RATE, format="OGG", subtype="VORBIS", compression_level=.8)
        clips[key] = {"text": text, "audio": digest(path.read_bytes())}
    MANIFEST.write_text(json.dumps(clips, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--only", nargs="+", help="Retake IDs in existing banks")
    args = parser.parse_args()
    tts = engine(args.model_dir)
    recorded = set()
    for name, output in [("completion","completion"), ("opening","opening"), ("arrival","arrival"),
                         ("bosses","voice/bosses"), ("boarding","boarding"), ("rescues","rescues"), ("lines","voice")]:
        recorded.update(record(tts, name, output, args.only))
    if args.only and set(args.only) - recorded:
        parser.error(f"Unknown take IDs: {sorted(set(args.only) - recorded)}")
    if not args.only:
        radio_calls(tts)
