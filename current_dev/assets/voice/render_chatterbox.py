"""Render the game's English dialogue with Resemble AI Chatterbox-Turbo."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import textwrap

import numpy as np
from scipy import signal
import soundfile as sf
import torch
from chatterbox.tts_turbo import ChatterboxTurboTTS
from huggingface_hub import snapshot_download

_TOOLS_DIR = Path(__file__).resolve().parents[3] / "tools"
if _TOOLS_DIR.is_dir() and str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
try:
    from voice_pronunciation import enforce_true_peak, expand_text_guards, spoken_form as _shared_spoken_form
except ImportError:
    _shared_spoken_form = None
    enforce_true_peak = None
    expand_text_guards = None


MODEL = "ResembleAI/chatterbox-turbo"
REVISION = "749d1c1a46eb10492095d68fbcf55691ccf137cd"
LARK = "Chatterbox-Turbo / Lark"
VALE = "Chatterbox-Turbo / Captain Tomas Vale"
FLIGHT_CAST = {"lark": "Lark / Australian English", "vale": "Captain Tomas Vale"}

# Synthetic reference, pitch in semitones (capped [-3.2, +1.0]), pace, and intelligible DSP (lowpass >= 5400 Hz).
# Gender-aligned with *_death.wav: vespera_ground -> male ("vale"), kharon_ground -> female ("lark").
# vespera_orbit (Nyx) stays at -0.8 st so Lark's stolen voice is unmistakably recognizable.
BOSS_CAST = {
    "ignis_ground": ("vale", -2.8, 0.98, "lowpass=f=6200,equalizer=f=225:t=o:w=1:g=3,acompressor=threshold=0.12:ratio=3"),
    "ignis_orbit": ("lark", -2.4, 0.95, "lowpass=f=6200,equalizer=f=2200:t=o:w=1:g=2.8,aecho=0.95:0.84:64:0.065"),
    "cryo_ground": ("vale", -1.8, 0.91, "lowpass=f=5600,equalizer=f=470:t=o:w=1:g=2.2,equalizer=f=2800:t=o:w=1:g=2.4"),
    "cryo_orbit": ("lark", -2.9, 0.92, "lowpass=f=5800,chorus=0.92:0.89:23|37:0.12|0.095:0.50|0.67:0.7|0.9,equalizer=f=2900:t=o:w=1:g=2.4"),
    "vespera_ground": ("vale", -1.2, 0.97, "highpass=f=160,lowpass=f=5600,equalizer=f=2600:t=o:w=1:g=2.2,acompressor=threshold=0.12:ratio=2.8"),
    "vespera_orbit": ("lark", -0.8, 0.94, "highpass=f=145,lowpass=f=6800,aecho=0.95:0.86:98|154:0.075|0.035"),
    "xylo_ground": ("vale", -3.0, 0.93, "lowpass=f=5600,tremolo=f=28:d=0.08,equalizer=f=840:t=o:w=0.85:g=2.2,equalizer=f=2900:t=o:w=1:g=2.5"),
    "xylo_orbit": ("lark", -2.2, 0.94, "lowpass=f=5800,chorus=0.92:0.88:29|41:0.13|0.065:1.2|0.32:1.4|0.7,equalizer=f=2800:t=o:w=1:g=2.2"),
    "thalassa_ground": ("vale", -0.8, 0.95, "highpass=f=115,lowpass=f=5600,tremolo=f=11:d=0.055,equalizer=f=2700:t=o:w=1:g=2.4"),
    "thalassa_orbit": ("lark", -3.1, 0.92, "lowpass=f=5800,equalizer=f=320:t=o:w=1.2:g=2.0,equalizer=f=3000:t=o:w=1:g=2.6,aecho=0.94:0.86:116:0.095"),
    "kharon_ground": ("lark", -1.6, 0.91, "lowpass=f=5600,equalizer=f=1850:t=o:w=1:g=2.5,aecho=0.94:0.88:78:0.045"),
    "kharon_orbit": ("vale", -3.0, 0.90, "lowpass=f=6000,equalizer=f=2200:t=o:w=1:g=2.8,aecho=0.94:0.86:53|143:0.10|0.05"),
}


def limit_peak(pcm, ceiling_dbtp=-1.08):
    if enforce_true_peak is not None:
        return enforce_true_peak(pcm, ceiling_dbtp=ceiling_dbtp)
    out = pcm.astype(np.float32, copy=True)
    ceiling = 10.0 ** (ceiling_dbtp / 20.0)
    tp = float(np.max(np.abs(signal.resample_poly(out, 4, 1, window=("kaiser", 9.0)))))
    pk = max(tp, float(np.max(np.abs(out))))
    if pk > ceiling and pk > 1e-9:
        out *= ceiling / pk
    return out


def boss_voice(pcm, sr, speaker, event="", *, semitone_override=None, pace_override=None, rms_target=0.138):
    _, semitones, pace, treatment = BOSS_CAST[speaker]
    if speaker == "vespera_orbit" and event in ("hurt_2", "hurt_3"):
        # Eerie dry close-mic cabin proximity ("I'm on the cabin circuit now." / "Turn around, Captain.")
        semitones = -0.5
        pace = 0.92
        treatment = "highpass=f=110,lowpass=f=7600,equalizer=f=240:t=o:w=1:g=2.2,equalizer=f=3600:t=o:w=1:g=2.8"
    elif event == "hurt_2":
        pace = min(1.03, pace * 1.03)
    elif event == "hurt_3":
        pace = min(1.05, pace * 1.04)

    if semitone_override is not None:
        semitones = semitone_override
    if pace_override is not None:
        pace = pace_override

    pitch = 2 ** (semitones / 12)
    filters = (f"asetrate={round(sr * pitch)},aresample={sr},atempo={pace / pitch:.5f},"
               f"highpass=f=62,{treatment},acompressor=threshold=0.13:ratio=2.4:attack=7:release=95")
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
         "-af", filters, "-f", "f32le", "-ar", str(sr), "-ac", "1", "pipe:1"],
        input=pcm.astype("<f4").tobytes(), stdout=subprocess.PIPE, check=True,
    )
    wave = np.frombuffer(result.stdout, dtype="<f4").copy()
    if len(wave) < sr / 4 or not np.isfinite(wave).all() or np.max(np.abs(wave)) < 0.025:
        raise ValueError(f"Invalid recording for {speaker}")
    audible = wave[np.abs(wave) > 0.012]
    gain = min(0.86 / np.max(np.abs(wave)), rms_target / np.sqrt(np.mean(audible ** 2)))
    mastered = wave * gain
    fade = np.linspace(0, 1, int(sr * 0.008), dtype=np.float32)
    mastered[:len(fade)] *= fade
    mastered[-len(fade):] *= fade[::-1]
    return limit_peak(mastered, ceiling_dbtp=-1.08)


def _align_boss_clause_lead(pcm_clause: np.ndarray, sr: int, target_lead_s: float = 0.024):
    """Trim excess post-DSP lead silence so speech onset sits at ~24ms and return (aligned_pcm, onset_sample)."""
    win, hop = int(sr * 0.015), int(sr * 0.005)
    if len(pcm_clause) <= win:
        return pcm_clause, 0
    n_fr = 1 + (len(pcm_clause) - win) // hop
    idx = np.arange(win)[None, :] + (np.arange(n_fr) * hop)[:, None]
    rms = np.sqrt(np.mean(pcm_clause[idx] ** 2, axis=1) + 1e-12)
    thresh = max(0.010, float(np.percentile(rms, 90)) * 0.08)
    act_fr = np.flatnonzero(rms > thresh)
    if not len(act_fr):
        return pcm_clause, 0
    onset = int(act_fr[0]) * hop
    keep = int(sr * target_lead_s)
    if onset > keep:
        cut = onset - keep
        aligned = pcm_clause[cut:].copy()
        fade = np.linspace(0.0, 1.0, min(int(sr * 0.008), len(aligned) // 4), dtype=np.float32)
        aligned[:len(fade)] *= fade
        onset = keep
    else:
        aligned = pcm_clause
    return aligned, onset


def render_boss(model, text, role, event=""):
    # Split on exact un-respelled bosses.json text so captions match character-for-character!
    raw_sentences = re.split(r"(?<=[.!?])\s+", text)
    temp_map = {"arrival": 0.66, "hurt_1": 0.73, "hurt_2": 0.78, "hurt_3": 0.83}
    temp = temp_map.get(event, 0.70)
    rendered_clauses = []
    for idx, sentence in enumerate(raw_sentences):
        delivery = sentence
        seed_salt = f"{role}/{event}/{idx}"
        clause_temp = temp
        st_ov = None
        pace_ov = None
        rms_tgt = 0.138

        if role == "ignis_orbit" and event == "hurt_3":
            delivery = "Give them my air!"
            seed_salt = f"{role}/{event}/expressive_v2"
        elif role == "vespera_ground" and event == "arrival" and idx == 2:
            seed_salt = "vespera_ground/arrival/2_v9"
        elif role == "kharon_ground" and event == "hurt_1":
            delivery = "The wire is live!"
            seed_salt = "kharon_ground/hurt_1/v2"
        elif role == "xylo_ground" and event == "hurt_1":
            delivery = "[angry] You severed, the nerve."
            clause_temp = 0.74
            seed_salt = "xylo_ground/hurt_1/v2"
        elif role == "cryo_orbit" and event == "hurt_3":
            delivery = "[fear] I can still hear them!"
            clause_temp = 0.86
            seed_salt = "cryo_orbit/hurt_3/esc_v0"
            st_ov = -2.5
            pace_ov = 0.96
            rms_tgt = 0.158
        elif role == "vespera_ground" and event == "hurt_3":
            delivery = "[angry] Which side am I on?!"
            clause_temp = 0.86
            seed_salt = "vespera_ground/hurt_3/esc_v4"
            st_ov = 1.9
            pace_ov = 1.03
            rms_tgt = 0.158
        elif role == "thalassa_ground" and event == "hurt_3":
            delivery = "[fear] Let the minute end!"
            clause_temp = 0.85
            seed_salt = "thalassa_ground/hurt_3/esc_v4"
            st_ov = -0.1
            pace_ov = 0.99
            rms_tgt = 0.158

        pcm_clause = boss_voice(
            render_speech(model, delivery, temperature=clause_temp, seed_key=seed_salt, pre_pad_s=0.028),
            model.sr, role, event=event,
            semitone_override=st_ov, pace_override=pace_ov, rms_target=rms_tgt,
        )
        pcm_clause, onset_idx = _align_boss_clause_lead(pcm_clause, model.sr, target_lead_s=0.024)
        rendered_clauses.append((sentence, pcm_clause, onset_idx))

    pause_s = 0.26 if event == "arrival" else 0.22
    if event == "arrival" and len(rendered_clauses) > 1:
        speech_sum = sum(len(p) for _, p, _ in rendered_clauses) / model.sr
        if speech_sum + pause_s * (len(rendered_clauses) - 1) < 5.25:
            pause_s = max(pause_s, (5.30 - speech_sum) / (len(rendered_clauses) - 1))

    parts, pages = [], []
    for idx, (sentence, pcm_clause, onset_idx) in enumerate(rendered_clauses):
        if idx > 0:
            parts.append(np.zeros(round(model.sr * pause_s), dtype=np.float32))
        cap_start = 0.0 if idx == 0 else round((sum(map(len, parts)) + onset_idx) / model.sr, 3)
        pages.append(dict(start=cap_start, text=sentence))
        parts.append(pcm_clause)

    full = np.concatenate(parts)
    min_dur = 5.05 if event == "arrival" else 0.52
    if len(full) / model.sr <= min_dur:
        pad_needed = int((min_dur + 0.08) * model.sr) - len(full)
        if pad_needed > 0:
            full = np.pad(full, (0, pad_needed)).astype(np.float32)
    return limit_peak(full, ceiling_dbtp=-1.08), pages


def digest(value):
    return hashlib.sha256(value).hexdigest()


def spoken_form(text):
    if _shared_spoken_form is not None:
        return _shared_spoken_form(text)
    s = (text.replace("\u2014", ", ").replace("\u2013", ", ")
         .replace("\u2019", "'").replace("\u2018", "'"))
    s = re.sub(r"\bDr\.\s+", "Doctor ", s)
    s = (s.replace("0600", "oh six hundred")
          .replace("Aegis-4", "Ee-jis Four")
          .replace("Aegis Four", "Ee-jis Four")
          .replace("Bore-Mech", "Bore Mek")
          .replace("Cryo-Vex", "Cry-oh Vex")
          .replace("Cryo-Carrier", "Cry-oh Carrier")
          .replace("Xylo-Mire", "Zy-loh Mire")
          .replace("is free, you know.", "is free. You know?")
          .replace("They used your credentials, Lark, not your intent.",
                   "They used your credentials, Lark. Not your intent."))
    s = re.sub(r"\bUESS\b", "U E S S", s)
    s = re.sub(r"\bUSV\b", "U S V", s)
    s = re.sub(r"\bEMP\b", "E M P", s)
    s = re.sub(r"\bTachyon\b", "Tack-ee-on", s, flags=re.IGNORECASE)
    s = re.sub(r"\bcyan\b", "sigh-an", s, flags=re.IGNORECASE)
    s = re.sub(r"\bIgnis\b", "Igniss", s)
    s = re.sub(r"\bKharon's\b", "Kah-ron's", s)
    s = re.sub(r"\bKharon\b", "Kah-ron", s)
    s = re.sub(r"\bTomas\b", "Tommus", s)
    s = re.sub(r"\bNyx\b", "Niks", s)
    s = re.sub(r"\bVolt Hsu\b", "Volt Shoo", s)
    s = re.sub(r"\btonnes\b", "tons", s, flags=re.IGNORECASE)
    s = re.sub(r"\btonne\b", "ton", s, flags=re.IGNORECASE)
    s = re.sub(r"\bclose the net\b", "cloze the net", s, flags=re.IGNORECASE)
    return s


def passages(text):
    # Keep long briefings below the model's generation window without cutting a sentence.
    block = ""
    for sentence in re.split(r"(?<=[.!?])\s+", spoken_form(text)):
        for phrase in textwrap.wrap(sentence, width=170, break_on_hyphens=False):
            if block and len(block) + 1 + len(phrase) > 170:
                yield block
                block = ""
            block = (block + " " + phrase).strip()
    if block:
        yield block


def render_speech(model, text, temperature=0.68, seed_key="", pre_pad_s=0.075):
    parts = []
    pre_pad = int(model.sr * pre_pad_s)
    post_pad = int(model.sr * 0.090)
    for phrase in passages(text):
        seed_input = f"{seed_key}:{phrase}" if seed_key else phrase
        torch.manual_seed(int(digest(seed_input.encode())[:8], 16))
        audio = model.generate(phrase, temperature=temperature).flatten().numpy()
        active = np.flatnonzero(np.abs(audio) > 0.009)
        if not len(active) or not np.isfinite(audio).all():
            raise ValueError(f"No valid speech for {phrase}")
        if parts:
            parts.append(np.zeros(int(model.sr * 0.12), dtype=np.float32))
        seg = audio[max(0, int(active[0]) - pre_pad):min(len(audio), int(active[-1]) + post_pad + 1)].astype(np.float32, copy=True)
        fade = np.linspace(0, 1, int(model.sr * 0.008), dtype=np.float32)
        seg[:len(fade)] *= fade[:len(seg)]
        seg[-len(fade):] *= fade[:len(seg)][::-1]
        parts.append(seg)
    return limit_peak(np.concatenate(parts), ceiling_dbtp=-1.08)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--profiles", type=Path, default=Path(__file__).parent / "profiles")
    parser.add_argument("--model", default=os.environ.get("COSMIC_TTS_MODEL"))
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--only", nargs="+", metavar="ID", help="Render only the requested new dialogue IDs")
    args = parser.parse_args()
    source = args.catalog.read_bytes()
    data = json.loads(source.decode("utf-8-sig"))
    bosses = args.catalog.stem == "bosses"
    opening = "cues" in data
    if bosses:
        if set(data) != set(BOSS_CAST) or any(set(cues) != {"arrival", "hurt_1", "hurt_2", "hurt_3"} for cues in data.values()):
            raise ValueError("The boss cast requires all twelve hulls and four lines per hull")
        lines = [dict(id=f"{role}_{event}", speaker=role, event=event, text=text)
                 for role, cues in data.items() for event, text in cues.items()]
        cast = BOSS_CAST
    elif opening:
        lines = data["cues"]
        cast = {role: (LARK if role == "lark" else VALE if role == "vale" else "Chatterbox-Turbo / stock") for role in data["cast"]}
        if any(data["cast"][role]["voice"] not in (name, FLIGHT_CAST.get(role, name)) for role, name in cast.items()):
            raise ValueError("Dialogue cast does not match the Turbo profiles")
    else:
        if data["voice"] not in (LARK, FLIGHT_CAST["lark"]):
            raise ValueError("This generator requires the Chatterbox-Turbo Lark voice")
        lines = [line for section in data["sections"] for line in section["lines"]]
    if args.only:
        if args.output.exists() and any(args.output.iterdir()) and not args.overwrite:
            raise ValueError("A partial render requires an empty staging directory or --overwrite")
        selected = set(args.only)
        lines = [line for line in lines if line["id"] in selected]
        if {line["id"] for line in lines} != selected:
            raise ValueError("Unknown dialogue ID in --only")
    ids = set()
    for line in lines:
        key = line["id"]
        if (not re.fullmatch(r"[a-z][a-z0-9_-]*", key) or key in ids
                or not line["text"].strip() or line.get("speaker", "lark") not in (cast if opening or bosses else ("lark",))):
            raise ValueError(f"Invalid or duplicate voice line: {key}")
        if (args.output / f"{key}.wav").exists() and not args.overwrite:
            raise FileExistsError(f"{key}.wav already exists; use --overwrite")
        ids.add(key)
    if not lines:
        raise ValueError("Empty voice catalog")

    device = os.environ.get("COSMIC_TTS_DEVICE") or ("cuda" if torch.cuda.is_available() else "cpu")
    torch.set_num_threads(min(3, os.cpu_count() or 1))
    weights = args.model or snapshot_download(
        MODEL, revision=REVISION, allow_patterns=["*.json", "*.txt", "conds.pt",
            "t3_turbo_v1.safetensors", "s3gen_meanflow.safetensors", "ve.safetensors"])
    model = ChatterboxTurboTTS.from_local(weights, device, nano=False)
    stock_voice = model.conds
    profiles = {}
    references = {}
    for role in sorted({line.get("speaker", "lark") for line in lines}):
        reference = BOSS_CAST[role][0] if bosses else role
        if reference not in ("lark", "vale"):
            if stock_voice is None:
                raise ValueError("Stock attendant voice requires the model's conds.pt")
            profiles[role] = stock_voice
            continue
        if reference not in references:
            model.prepare_conditionals(str(args.profiles / f"{reference}.wav"))
            references[reference] = model.conds
        profiles[role] = references[reference]

    args.output.mkdir(parents=True, exist_ok=True)
    clips = []
    # Godot skips dot directories when the project is open during a render.
    with tempfile.TemporaryDirectory(prefix=".render-", dir=args.output) as temporary:
        stage = Path(temporary)
        for line in lines:
            key, text = line["id"], line["text"]
            role = line.get("speaker", "lark")
            model.conds = profiles[role]
            if bosses:
                pcm, pages = render_boss(model, text, role, event=line.get("event", ""))
            else:
                pcm = render_speech(model, text)
            wav = stage / f"{key}.wav"
            sf.write(wav, pcm, model.sr, subtype="PCM_16")
            clips.append(dict(id=key, speaker=role, event=line.get("event", ""),
                              text_sha256=digest(text.encode()), audio_sha256=digest(wav.read_bytes()),
                              seconds=round(len(pcm) / model.sr, 3), bytes=wav.stat().st_size))
            if bosses:
                clips[-1]["captions"] = pages
            print(f"VOICE_CLIP {key} {len(pcm) / model.sr:.2f}s", flush=True)
        index = f"generated-{args.catalog.stem}.json" if opening or bosses else "generated-voice.json"
        if args.only and args.overwrite and (args.output / index).exists():
            existing_proof = json.loads((args.output / index).read_text(encoding="utf-8"))
            merged_map = {c["id"]: c for c in existing_proof.get("clips", [])}
            for c in clips:
                merged_map[c["id"]] = c
            all_ids = ([f"{r}_{ev}" for r, cues in data.items() for ev in cues] if bosses
                       else [l["id"] for l in (data["cues"] if opening else [x for s in data["sections"] for x in s["lines"]])])
            clips = [merged_map[cid] for cid in all_ids if cid in merged_map]
        proof = dict(model=MODEL, revision=REVISION, voice="Boss cast" if bosses else data.get("voice", "opening cast"),
                     catalog_sha256=digest(source.replace(b"\r\n", b"\n")), rate=model.sr, channels=1, clips=clips)
        (stage / index).write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if args.catalog.read_bytes() != source:
            raise RuntimeError("Dialogue changed during rendering")
        for line in lines:
            name = line["id"] + ".wav"
            (stage / name).replace(args.output / name)
        (stage / index).replace(args.output / index)
    print(f"VOICE_GENERATION_COMPLETE={len(lines)}")


if __name__ == "__main__":
    main()
