"""Offline direction and mastering for flight, cinematic, evacuation, and command boss dialogue."""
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
from voice_pronunciation import (
    clause_has_sibilant_end,
    clean_kokoro_clause_tail,
    enforce_true_peak,
    expand_text_guards,
    high_shelf_sos,
    kokoro_phonemes,
    kokoro_studio_eq,
    peaking_eq_sos,
)


MODEL = "hexgrad/Kokoro-82M"
REVISION = "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"
PACK = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"

CAST = {
    "lark": {"bf_lily": .52, "bf_emma": .31, "af_heart": .17},
    "vale": {"am_michael": .62, "am_fenrir": .38},
    "kharon_orbit": {"am_onyx": .7, "bm_george": .3},
    "ignis_ground": {"am_fenrir": .68, "am_michael": .32},
    # Locked Wave 2 10-role bespoke evacuation & boarding ensemble
    "attendant": {"bm_lewis": .64, "am_liam": .36},
    "forewoman": {"af_kore": .65, "af_alloy": .35},
    "apprentice": {"am_puck": .62, "am_eric": .38},
    "nurse": {"bf_alice": .58, "af_sarah": .42},
    "keeper": {"bm_daniel": .60, "bm_fable": .40},
    "sister": {"af_bella": .60, "af_jessica": .40},
    "director": {"af_nova": .58, "af_aoede": .42},
    "one": {"am_onyx": .58, "am_santa": .42},
    "two": {"bf_isabella": .66, "af_sky": .34},
    "three": {"am_echo": .64, "am_liam": .36},
}

PACE = {
    "lark": 1.01,
    "vale": .98,
    "ignis_ground": .96,
    "kharon_orbit": .94,
    "attendant": .99,
    "forewoman": .96,
    "apprentice": 1.04,
    "nurse": .97,
    "keeper": .95,
    "sister": .98,
    "director": 1.01,
    "one": .97,
    "two": 1.00,
    "three": 1.02,
}

COLONY_ROLES = {
    "attendant", "forewoman", "apprentice", "nurse", "keeper",
    "sister", "director", "one", "two", "three",
}

TWO_GEAR_ALERTS = {
    "damage_01", "damage_04", "damage_06", "damage_07",
    "weapons_01", "weapons_02", "weapons_03", "weapons_04", "weapons_09",
    "recovery_01", "recovery_07", "hazards_04", "hazards_06", "hazards_11",
}

# Explicit (bank, id) -> [(clause_text, speed, post_pause_ms), ...]
DIRECTED_CLAUSES = {
    # lines.json comedic & tactical beats
    ("lines", "damage_03"): [
        ("Minor hull damage.", 1.01, 260),
        ("We just finished paying off the last weld, you know.", 0.96, 0),
    ],
    ("lines", "reactor_04"): [
        ("Shield reinforcement active.", 1.01, 280),
        ("Cowardice setting:", 0.98, 200),
        ("Optimized.", 0.95, 0),
    ],
    ("lines", "reactor_07"): [
        ("Reactor balanced.", 1.01, 280),
        ("Disappointing all subsystems equally.", 0.96, 0),
    ],
    ("lines", "reactor_09"): [
        ("Shifting power grids.", 1.01, 240),
        ("Warning, cockpit cup holder heater now offline.", 0.97, 0),
    ],
    ("lines", "weapons_01"): [
        ("Primary lockout active", 1.05, 280),
        ("I hope you practiced your evasive side-dash.", 0.97, 0),
    ],
    ("lines", "weapons_03"): [
        ("Weapon systems thermal limit reached!", 1.07, 280),
        ("Two seconds of meditative silence initiated.", 0.94, 0),
    ],
    ("lines", "weapons_05"): [
        ("Weapons cooled.", 1.00, 220),
        ("Try to fire in bursts, or don't.", 0.98, 320),
        ("I enjoy the quiet time during lockouts.", 0.95, 0),
    ],
    ("lines", "weapons_07"): [
        ("Quad Plasma Repeaters selected.", 1.01, 240),
        ("Remember to lead your targets;", 0.99, 240),
        ("they do not wish to be hit.", 0.96, 0),
    ],
    ("lines", "streaks_02"): [
        ("Hull damage detected. Streak broken.", 1.03, 300),
        ("There goes my commission.", 0.95, 0),
    ],
    ("lines", "streaks_07"): [
        ("Streak terminated.", 1.02, 280),
        ("The accounting department would like a word.", 0.96, 0),
    ],
    ("lines", "hazards_01"): [
        ("Ignis Prime volcanic activity detected.", 1.02, 260),
        ("Lava is hot.", 0.97, 260),
        ("Just in case your eyes were offline.", 0.95, 0),
    ],
    ("lines", "hazards_09"): [
        ("Approaching Xylo-Mire.", 0.98, 240),
        ("Corrosive geysers active.", 0.98, 260),
        ("Do not roll down the cockpit windows.", 0.95, 0),
    ],
    ("lines", "hazards_10"): [
        ("Spore density rising. Radar visibility degraded.", 0.99, 240),
        ("The green glow is normal.", 0.96, 380),
        ("Mostly.", 0.93, 0),
    ],
    ("lines", "recovery_02"): [
        ("Ejection successful.", 1.01, 180),
        ("Pilot recovered.", 1.01, 180),
        ("Upgrades vaporized.", 1.00, 320),
        ("Wallet remains intact, thankfully.", 0.95, 0),
    ],
    ("lines", "recovery_09"): [
        ("Docking complete.", 1.00, 260),
        ("My judgment, as always, is complimentary.", 0.96, 0),
    ],
    # opening.json ("Two Knocks Home")
    ("opening", "knock"): [
        ("Three carrier-wave pings on the maintenance hull.", 0.94, 280),
        ("My sister used to tap that exact cadence on the bulkhead pipes when the station power tripped.", 0.94, 0),
    ],
    ("opening", "awake"): [
        ("Good.", 0.93, 240),
        ("Means the auxiliary batteries are still holding life support.", 0.96, 0),
    ],
    ("opening", "beacon"): [
        ("Astra Control.", 0.93, 220),
        ("Civilian evacuation corridors are clear.", 0.93, 220),
        ("Proceed to jump-coordinates.", 0.93, 0),
    ],
    ("opening", "clearance"): [
        ("They’re spoofing my voice-print on the emergency rescue frequency.", 1.04, 220),
        ("Look at the vector—that cruiser has its railguns trained directly on the exit corridor.", 1.04, 0),
    ],
    ("opening", "dawn"): [
        ("Six outer-rim colonies received that false clearance.", 0.98, 240),
        ("At 0600, their evacuation transports will burn straight into a kill-box.", 0.98, 320),
        ("The Aegis-4 launched ahead of schedule.", 0.93, 240),
        ("She took a kinetic round to her main reactor before she could warn the others.", 0.93, 0),
    ],
    ("opening", "confession"): [
        ("Tomas.", 0.91, 400),
        ("The acoustic signature on that spoofed beacon—it wasn't generated from scratch.", 0.92, 260),
        ("They spliced it from the personal clearance I transmitted to your sister’s ship yesterday.", 0.92, 320),
        ("I cleared her to launch.", 0.90, 0),
    ],
    ("opening", "order"): [
        ("They used your credentials, Lark,", 0.94, 250),
        ("not your intent.", 0.94, 320),
        ("Stay sharp.", 1.00, 220),
        ("We breach the orbital perimeter, scramble their targeting array, and punch a hole through that blockade.", 1.00, 260),
        ("Then we escort those transports out,", 0.98, 300),
        ("one world at a time.", 0.95, 0),
    ],
    ("opening", "answer"): [
        ("We have a brief tight-beam window with the Aegis-4 before we hit plasma blackout.", 1.01, 220),
        ("What should I transmit?", 1.01, 0),
    ],
    ("opening", "home"): [
        ("Two carrier-wave pings.", 0.96, 260),
        ("Short and sharp.", 0.96, 260),
        ("She knows that means I'm inbound.", 0.95, 0),
    ],
    # arrival.json
    ("arrival", "day_vale"): [
        ("Oh, nice!", 1.03, 200),
        ("Looks like we got here in the middle of the day.", 1.02, 220),
        ("This should be easy!", 1.04, 0),
    ],
    ("arrival", "day_lark"): [
        ("Beautiful visibility.", 0.99, 260),
        ("I'm sure the gun crews appreciate it just as much as you do.", 0.96, 0),
    ],
    ("arrival", "midnight_vale"): [
        ("Uh-oh.", 0.96, 240),
        ("It's pitch black outside!", 1.02, 220),
        ("How are we supposed to see anything?", 1.00, 0),
    ],
    ("arrival", "midnight_fitted"): [
        ("Headlight's on, Captain.", 1.00, 220),
        ("That bright patch ahead?", 0.97, 240),
        ("That's where I'd fly.", 0.95, 0),
    ],
    # completion.json ("Dawn Over Astra")
    ("completion", "convoy_lock"): [
        ("All six convoys are inside Astra's harbour ring, Captain.", 0.96, 280),
        ("We brought every transport home.", 0.94, 0),
    ],
    ("completion", "open_sky"): [
        ("Open the fleet channel, Lark.", 0.97, 250),
        ("Let every deck hear the all clear.", 0.96, 0),
    ],
    ("completion", "honor_pass"): [
        ("Ignis, Cryo and Vespera.", 0.95, 300),
        ("Xylo, Thalassa and Kharon.", 0.95, 300),
        ("Six green lights.", 0.95, 260),
        ("Even the greenhouses have power again.", 0.94, 0),
    ],
    ("completion", "reunion_bay"): [
        ("No transponder this time, Tomas.", 0.94, 280),
        ("Look down the ladder.", 0.94, 280),
        ("Your sister's waiting for you.", 0.92, 0),
    ],
    ("completion", "dawn_home"): [
        ("Two knocks.", 0.94, 340),
        ("And this time, I can answer in person.", 0.95, 280),
        ("Welcome home, everyone.", 0.93, 0),
    ],
    # boarding.json (Vespera Terminal)
    ("boarding", "refusal"): [
        ("Captain, nobody's moving.", 0.98, 240),
        ("They heard that voice yesterday.", 0.95, 0),
    ],
    ("boarding", "crossing"): [
        ("It's me, from the ticket window.", 1.00, 220),
        ("Back row first.", 0.99, 220),
        ("Follow my flare.", 0.99, 0),
    ],
    ("boarding", "divert"): [
        ("Stop there.", 1.05, 240),
        ("Under the awning, everyone.", 1.01, 220),
        ("We'll take the covered ramp.", 0.99, 0),
    ],
    ("boarding", "last_car"): [
        ("Last car empty, Captain.", 0.97, 260),
        ("You can bring us home.", 0.94, 0),
    ],
    # rescues.json (6 Colony Evacuations)
    ("rescues", "ignis_orbit"): [
        ("Still red at the edges.", 1.00, 200),
        ("Keep that cruiser away from the tug.", 1.02, 0),
    ],
    ("rescues", "ignis_mold"): [
        ("There's another mold across the cut.", 1.02, 220),
        ("Clear that battery and I'll fetch it.", 0.98, 0),
    ],
    ("rescues", "ignis_clear"): [
        ("Battery's out.", 1.05, 200),
        ("I've got the mold.", 1.05, 200),
        ("Start the pour.", 1.04, 0),
    ],
    ("rescues", "ignis_cooled"): [
        ("Plate's cool enough.", 1.03, 200),
        ("My call.", 1.02, 200),
        ("Mount it.", 1.04, 0),
    ],
    ("rescues", "cryo_socket"): [
        ("Warm isn't power.", 0.97, 240),
        ("Not one incubator plugs into that ship.", 0.97, 0),
    ],
    ("rescues", "cryo_quiet"): [
        ("Leave them the channel, Tomas.", 0.93, 0),
    ],
    ("rescues", "cryo_manifest"): [
        ("Astra, change that last line on the manifest.", 0.91, 380),
        ("One more passenger.", 0.90, 0),
    ],
    ("rescues", "xylo_reeds"): [
        ("Sir, those are their lungs.", 0.94, 250),
        ("The reeds ride with the patients.", 0.95, 0),
    ],
    ("rescues", "xylo_loaded"): [
        ("Reeds aboard; hear them?", 1.00, 280),
        ("My patients can breathe.", 0.92, 0),
    ],
    ("rescues", "xylo_landmark"): [
        ("Red egg ahead.", 0.99, 240),
        ("The guardians are tending the marked brood.", 0.97, 240),
        ("Spare the eggs;", 0.96, 240),
        ("the raiders aren't ours.", 0.96, 0),
    ],
    ("rescues", "thalassa_tug"): [
        ("Tug crew; bring the whole tow cradle.", 0.97, 230),
        ("That maintenance section stays attached.", 0.97, 0),
    ],
    ("rescues", "thalassa_empty"): [
        ("The tug says that compartment's empty.", 1.00, 220),
        ("Cut it loose.", 1.02, 240),
        ("I want you home.", 0.95, 0),
    ],
    ("rescues", "thalassa_listen"): [
        ("It's feeding them air.", 0.95, 240),
        ("Stop talking a second, Tomas.", 0.93, 400),
        ("Listen.", 0.90, 0),
    ],
    ("rescues", "kharon_fork"): [
        ("Left, cover the pad courier.", 1.03, 220),
        ("Right, stop the walker before it reaches my relay.", 1.03, 0),
    ],
    ("rescues", "kharon_stay"): [
        ("Not one of us jumps while you're still on that cable.", 0.96, 0),
    ],
    ("rescues", "kharon_one"): [
        ("One reads back: six point four.", 0.97, 220),
        ("Cable aboard.", 0.98, 0),
    ],
    ("rescues", "kharon_two"): [
        ("Two confirms: six point four.", 1.00, 220),
        ("Director aboard.", 1.01, 0),
    ],
    ("rescues", "kharon_three"): [
        ("Three confirms: six point four.", 1.02, 220),
        ("Jumping together.", 1.04, 0),
    ],
    ("rescues", "home_roll"): [
        ("Foundry night shift.", 0.94, 280),
        ("Greenhouse ward.", 0.94, 280),
        ("Terminal families.", 0.94, 280),
        ("Clinic boat.", 0.94, 280),
        ("Aegis crew.", 0.94, 280),
        ("All three relay transports.", 0.94, 360),
        ("Every name, Tomas.", 0.91, 0),
    ],
}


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


BRITISH_ROLES = {"attendant", "nurse", "two", "keeper"}


def pronunciation(tokenizer, text, lark, british=False):
    return kokoro_phonemes(tokenizer, text, lark=lark, british=british)


def trim_clause(pcm, bass=False, sibilant_end=True, extra_cut_ms=0.0):
    if not np.isfinite(pcm).all() or len(pcm) < RATE // 6:
        raise ValueError("Invalid synthesis")
    pcm = signal.sosfilt(signal.butter(2, 58 if bass else 74, fs=RATE, btype="high", output="sos"), pcm)
    active = np.flatnonzero(np.abs(pcm) > .009)
    if not len(active):
        raise ValueError("Silent take")
    return clean_kokoro_clause_tail(
        pcm, sr=RATE, sibilant_end=sibilant_end, pre_s=0.025, post_s=0.040, extra_cut_ms=extra_cut_ms
    )


def master(pcm, bass=False, *, spoofed_beacon=False, colony_radio=False, mud_cut_db=-2.5, presence_db=3.0):
    if not np.isfinite(pcm).all() or len(pcm) < RATE // 5:
        raise ValueError("Invalid synthesis")
    pcm = signal.sosfilt(signal.butter(2, 58 if bass else 74, fs=RATE, btype="high", output="sos"), pcm)
    if spoofed_beacon:
        # Cold, narrow-band spoofed rescue beacon channel (300-3600 Hz)
        pcm = signal.sosfilt(signal.butter(2, [300, 3600], fs=RATE, btype="bandpass", output="sos"), pcm)
        pcm = signal.sosfilt(peaking_eq_sos(1450.0, 2.4, 1.4, RATE), pcm)
    elif colony_radio:
        # Subtle comm-link highpass/presence (115-6800 Hz, +2.5 dB @ 2.8 kHz)
        pcm = kokoro_studio_eq(pcm, RATE, mud_cut_db=-2.2, presence_db=2.2)
        pcm = signal.sosfilt(signal.butter(2, [115, 6800], fs=RATE, btype="bandpass", output="sos"), pcm)
        pcm = signal.sosfilt(peaking_eq_sos(2800.0, 2.5, 1.0, RATE), pcm)
    else:
        pcm = kokoro_studio_eq(pcm, RATE, mud_cut_db=mud_cut_db, presence_db=presence_db)

    active = np.flatnonzero(np.abs(pcm) > .009)
    if not len(active):
        raise ValueError("Silent take")
    pcm = pcm[max(0, active[0] - 840):min(len(pcm), active[-1] + 1440)]
    audible = pcm[np.abs(pcm) > .01]
    level = float(np.sqrt(np.mean(audible ** 2))) if len(audible) else 0.05
    pcm = .87 * np.tanh(pcm * .148 / max(level, 1e-4))
    ramp = np.linspace(0, 1, 192, dtype=np.float32)
    pcm[:192] *= ramp
    pcm[-192:] *= ramp[::-1]
    padded = np.pad(pcm, (240, 720)).astype(np.float32)
    return enforce_true_peak(padded, ceiling_dbtp=-1.08)


def build_clauses(bank, line, film):
    key = line["id"]
    role = line.get("speaker", "lark")
    text = line["text"]
    if (bank, key) in DIRECTED_CLAUSES:
        return DIRECTED_CLAUSES[(bank, key)]

    base_pace = PACE[role]
    if film:
        base_pace *= .965

    expanded = expand_text_guards(text)
    if bank == "lines":
        if key in TWO_GEAR_ALERTS:
            sents = [s for s in re.split(r"(?<=[.!?])\s+", expanded) if s.strip()]
            if len(sents) >= 2:
                out = [(sents[0], 1.06, 280)]
                for idx, s in enumerate(sents[1:]):
                    out.append((s, 0.97, 240 if idx < len(sents) - 2 else 0))
                return out
            return [(expanded, 1.05, 0)]

        if key.startswith("recon_"):
            sents = [s for s in re.split(r"(?<=[.!?])\s+", expanded) if s.strip()]
            out = []
            for idx, s in enumerate(sents):
                if idx == 0:
                    spd, pause = 0.99, 280
                elif idx == len(sents) - 1:
                    spd, pause = 0.95, 0
                elif idx == len(sents) - 2:
                    spd, pause = 0.96, 300
                else:
                    spd, pause = 0.96, 240
                out.append((s, spd, pause))
            return out

        if key.startswith("routes_"):
            sents = [s for s in re.split(r"(?<=[.!?])\s+", expanded) if s.strip()]
            if len(sents) >= 2:
                out = [(sents[0], 1.01, 260)]
                for idx, s in enumerate(sents[1:]):
                    out.append((s, 0.96, 240 if idx < len(sents) - 2 else 0))
                return out

        # All other shipboard lines: split setup from punchline so Lark never rushes periods/semicolons
        sents = [s for s in re.split(r"(?<=[.!?;])\s+", expanded) if s.strip()]
        if len(sents) >= 2:
            out = []
            for idx, s in enumerate(sents):
                is_last = idx == len(sents) - 1
                is_penult = idx == len(sents) - 2
                spd = 1.01 if idx == 0 else (0.97 if is_last else 0.99)
                pause = 0 if is_last else (260 if is_penult else 220)
                out.append((s, spd, pause))
            return out
        return [(expanded, base_pace, 0)]

    # opening, arrival, completion, boarding, rescues: split multi-sentence thoughts cleanly
    sents = [s for s in re.split(r"(?<=[.!?])\s+", expanded) if s.strip()]
    pause_default = 250 if bank in ("opening", "completion") else 220
    return [(s, base_pace, pause_default if idx < len(sents) - 1 else 0) for idx, s in enumerate(sents)]


def perform(model, line, film=False, bank="lines"):
    role = line.get("speaker", "lark")
    text = line["text"]
    style = sum(w * model.get_voice_style(actor) for actor, w in CAST[role].items())
    boss = role in ("ignis_ground", "kharon_orbit")
    spoofed = (bank == "opening" and line.get("id") == "beacon")
    colony = role in COLONY_ROLES

    if boss:
        event = line.get("event", "")
        if role == "ignis_ground":
            pace_map = {"hurt_1": 1.00, "hurt_2": 1.03, "hurt_3": 1.06}
            up_map = {"hurt_1": 108, "hurt_2": 107, "hurt_3": 95}
            pace = pace_map.get(event, PACE[role])
            up_factor = up_map.get(event, 108)
        else:
            pace_map = {"hurt_1": 0.95, "hurt_2": 0.96, "hurt_3": 0.98}
            up_map = {"hurt_1": 107, "hurt_2": 106, "hurt_3": 94}
            pace = pace_map.get(event, PACE[role])
            up_factor = up_map.get(event, 107)

        parts, captions = [], []
        # Split on exact un-respelled text so " ".join(p["text"]) == text in test_computer_voice.gd
        raw_sentences = re.split(r"(?<=[.!?])\s+", text)
        for idx, sentence in enumerate(raw_sentences):
            if parts:
                parts.append(np.zeros(round(.28 * RATE), dtype=np.float32))
            spoken_sent = sentence
            if role == "kharon_orbit" and event == "hurt_3":
                spoken_sent = "Who gave me those orders?!"
            phones = pronunciation(model.tokenizer, spoken_sent, False)
            audio, rate = model.create(phones, voice=style, is_phonemes=True, speed=pace)
            if rate != RATE:
                raise ValueError(f"Unexpected sample rate {rate}")
            audio = trim_clause(audio, bass=True, sibilant_end=clause_has_sibilant_end(sentence))
            audio = signal.resample_poly(audio, up_factor, 100)
            bottom = signal.sosfilt(signal.butter(2, 245, fs=RATE, output="sos"), audio)
            audio += bottom * (.10 if role == "kharon_orbit" else .14)
            if role == "ignis_ground":
                drive = 1.62 if event == "hurt_3" else 1.45
                audio = np.tanh(audio * drive)
                audio[1704:] += .065 * audio[:-1704].copy()
            else:
                shelf_db = 4.6 if event == "hurt_3" else 4.2
                audio = signal.sosfilt(high_shelf_sos(2800.0, shelf_db, 0.7, RATE), audio)
            seg = master(
                audio,
                bass=True,
                mud_cut_db=-2.8 if role == "kharon_orbit" else -2.2,
                presence_db=3.8 if event == "hurt_3" else 3.2,
            )
            if event == "hurt_3":
                seg = enforce_true_peak(seg * 1.12, ceiling_dbtp=-1.08)
            # Align leading silence via 15ms RMS onset detector so all 72 boss pages sit within <= +-30ms
            win_b, hop_b = int(RATE * 0.015), int(RATE * 0.005)
            n_fr_b = max(1, 1 + (len(seg) - win_b) // hop_b)
            idx_b = np.arange(win_b)[None, :] + (np.arange(n_fr_b) * hop_b)[:, None]
            rms_b = np.sqrt(np.mean(seg[np.minimum(idx_b, len(seg) - 1)] ** 2, axis=1) + 1e-12)
            thr_b = max(0.010, float(np.percentile(rms_b, 90)) * 0.08)
            act_fr_b = np.flatnonzero(rms_b > thr_b)
            if len(act_fr_b):
                onset_samp = int(act_fr_b[0]) * hop_b
                keep_lead = int(RATE * 0.024)
                if onset_samp > keep_lead:
                    cut_b = onset_samp - keep_lead
                    seg = seg[cut_b:].copy()
                    ramp = np.linspace(0.0, 1.0, min(192, len(seg) // 4), dtype=np.float32)
                    seg[:len(ramp)] *= ramp
                    onset_samp = keep_lead
                lead_s = onset_samp / RATE
            else:
                lead_s = 0.0
            cap_start = 0.0 if idx == 0 else round(sum(map(len, parts)) / RATE + lead_s, 3)
            captions.append({"start": cap_start, "text": sentence})
            parts.append(seg)
        return np.concatenate(parts), captions

    clauses = build_clauses(bank, line, film)
    raw_parts = []
    for clause_idx, (clause_text, clause_speed, post_pause_ms) in enumerate(clauses):
        spoken_clause = clause_text
        extra_cut = 0.0
        if bank == "lines" and line.get("id") in ("recon_xylo_orbit", "recon_cryo_ground") and clause_idx == 0:
            spoken_clause = re.sub(r"[.]+$", "", clause_text)
        elif bank == "lines" and line.get("id") == "weapons_01" and clause_idx == 0:
            extra_cut = 50.0
        phones = pronunciation(model.tokenizer, spoken_clause, role == "lark", british=(role in BRITISH_ROLES))
        audio, rate = model.create(phones, voice=style, is_phonemes=True, speed=clause_speed)
        if rate != RATE:
            raise ValueError(f"Unexpected sample rate {rate}")
        trimmed = trim_clause(
            audio,
            bass=False,
            sibilant_end=clause_has_sibilant_end(clause_text),
            extra_cut_ms=extra_cut,
        )
        if bank == "lines" and line.get("id") == "weapons_03" and clause_idx == 0:
            # Two-gear urgency lift on Clause 1 ("Weapon systems thermal limit reached!") over Clause 2
            trimmed = signal.resample_poly(trimmed, 100, 108).astype(np.float32)
        raw_parts.append(trimmed)
        if post_pause_ms > 0:
            # trim_clause retains ~65ms total boundary cushion (25ms pre + 40ms post)
            gap_ms = max(45, post_pause_ms - 55)
            raw_parts.append(np.zeros(round(RATE * gap_ms / 1000.0), dtype=np.float32))

    combined = np.concatenate(raw_parts)
    mastered = master(combined, bass=False, spoofed_beacon=spoofed, colony_radio=colony)
    return mastered, []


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
    # bosses remains mixed (2 Kokoro + 10 Chatterbox); boarding & rescues are now 100% Kokoro-82M!
    mixed = name == "bosses"
    per_clip_model = name in ("bosses", "boarding", "rescues")
    old = {}
    if mixed or only:
        proof = json.loads(index.read_text(encoding="utf-8"))
        old = {clip["id"]: clip for clip in proof["clips"]}
    else:
        proof = dict(model=MODEL, revision=REVISION, voice=data.get("voice", "opening cast"),
                     rate=RATE, channels=1)
    destination.mkdir(parents=True, exist_ok=True)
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
        pcm, pages = perform(model, line, name in ("opening", "completion"), bank=name)
        sf.write(target, pcm, RATE, subtype="PCM_16")
        item = dict(id=key, speaker=role, event=line.get("event", ""),
                    text_sha256=digest(text.encode()), audio_sha256=digest(target.read_bytes()),
                    seconds=round(len(pcm) / RATE, 3), bytes=target.stat().st_size)
        if per_clip_model:
            item.update(model=MODEL, revision=REVISION)
        if name == "bosses":
            item["captions"] = pages
        clips.append(item)
        performed.add(key)
        print(name, key, item["seconds"], flush=True)
    if not performed:
        return performed
    proof.update(catalog_sha256=digest(source.read_bytes().replace(b"\r\n", b"\n")), clips=clips)
    index.write_text(json.dumps(proof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return performed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("--only", nargs="+", help="Retake IDs in existing banks")
    parser.add_argument("--banks", nargs="+",
                        choices=["completion", "opening", "arrival", "bosses", "boarding", "rescues", "lines"],
                        help="Optional subset of banks to record")
    args = parser.parse_args()
    tts = engine(args.model_dir)
    recorded = set()
    bank_map = [
        ("completion", "completion"),
        ("opening", "opening"),
        ("arrival", "arrival"),
        ("bosses", "voice/bosses"),
        ("boarding", "boarding"),
        ("rescues", "rescues"),
        ("lines", "voice"),
    ]
    for name, output in bank_map:
        if args.banks and name not in args.banks:
            continue
        recorded.update(record(tts, name, output, args.only))
    if args.only and set(args.only) - recorded:
        parser.error(f"Unknown take IDs: {sorted(set(args.only) - recorded)}")

