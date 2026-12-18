"""Rebuild the boss death calls entirely offline.

Run effects with the game's MOSS environment, then render with Chatterbox
Turbo and praat-parselmouth 0.4.7. Verify needs only Python's standard library.
The actor supplies the word. A separate raw vocal effect supplies the strain.
Praat varies unvoiced samples during resynthesis, so render always refreshes
the manifest. Keep the newly generated WAVs and manifest together.
"""
import argparse
from array import array
import io
import json
import os
from pathlib import Path
import sys
from typing import NamedTuple
import wave

from build_cantina_voice import MODEL, REVISION, VOICE, RATE, digest


LINE = "Nooooo!!!!!"
INDEX = "generated-deaths.json"
TOOLS = Path(__file__).resolve().parents[1] / ".tools"


class Take(NamedTuple):
    seed: int
    direction: str
    temperature: float
    repetition: float
    start_ms: int
    end_ms: int
    sustain: float
    pitch: tuple  # semitones at even intervals across the vowel
    vibrato: float
    effect_seed: int
    effect_seconds: float
    effect_start_ms: int
    effect_end_ms: int
    level: float
    prompt: str


# Each direction was auditioned as a full performance. Keep just the single
# outcry between the marked points, discarding any lead-in or trailing sounds.
CAST = {
    "ignis_ground": Take(
        3449487917, '[fear] NOOOOOOOOOOOOO!!!!!', 0.96, 1.04, 827, 2127, 1.72,
        (0, 1.4, 0.4, 0.7, 1.4, 1.1, -2.2), 0.36,
        8033, 3.1, 300, 2120, 1.35,
        'A furious adult male voice actor desperately screams "NOOOOOOOO!" at the top of his lungs '
        'in a long gut-wrenching roar, his voice cracks with anguish, isolated dry studio take, '
        'close microphone, silence after the one word.'),
    "ignis_orbit": Take(
        3217810338, '[groan] NOOOOOOOOOOOOOOO!!!!!', 0.9, 1.08, 868, 2270, 1.66,
        (0, 1.3, 1.8, 1.7, 1.0, 0.2, -1.1), 0.48,
        1336, 2.8, 440, 2230, 1.42,
        'Female actor screams "NOOOO!" as loudly and desperately as she can. Primal desperate '
        'emotional shout as if falling away. One powerful word in English held with a sustained '
        'roaring O vowel. Dry studio recording.'),
    "cryo_ground": Take(
        648077796, '[dramatic] NOOOOOOOOOOO!!!!!', 0.91, 1.0, 1086, 2162, 1.37,
        (0.1, 1.4, 0.5, 0.6, 0.25, -0.4, -2.1), 0.49,
        9525, 3.6, 620, 2020, 1.15,
        'An adult man screams the English word "NO!" Drawing out the O loudly for two seconds. Very '
        'loud and gritty film death scream. A powerful burst of emotion. Clear isolated studio '
        'quality, just a single human voice.'),
    "cryo_orbit": Take(
        2963280114, '[fear] NOOOOOOOOOOOOO!!!!!', 1.02, 1.04, 1155, 2118, 1.53,
        (0, 0.9, 2.8, 1.1, 2.0, -0.3, -2.1), 0.57,
        2228, 2.7, 320, 1870, 1.35,
        'A furious adult female voice actor desperately screams "NOOOOOOOO!" at the top of her lungs '
        'in a long gut-wrenching roar, her voice cracks with anguish, isolated dry studio take, '
        'close microphone, silence after the one word.'),
    "vespera_ground": Take(
        4278480657, '[fear] Nooooo!!!!!', 1, 1.02, 0, 839, 1.4,
        (0, 0.8, 0.2, 0.6, 1.6, -1.3, -3.6), 0.37,
        4193, 3.2, 1130, 2550, 1.02,
        'A single long anguished scream of a man, full voiced round OH vowel, throat-tearing '
        'desperate howl, pitch rising to a strained piercing roar then breaking off. Clean source '
        'recording of only the dry voice.'),
    "vespera_orbit": Take(
        3004518106, '[angry] NOOOO!!! NOOOOOOOOO!!!!!', 0.91, 1.02, 1840, 3150, 1.62,
        (0, 2.0, 1.6, 0.9, 1.9, 0.4, -1.4), 0.31,
        4742, 3.5, 1200, 3070, 0.86,
        'An adult female action movie villain lets out a single ferocious cry of "NOOOO!" at full '
        'volume, agonized voice, one long falling vowel and then silence. Close up, dry and '
        'isolated.'),
    "xylo_ground": Take(
        2721126656, '[angry] NOOOOOOO!!!!! [groan]', 0.9, 1.04, 0, 1010, 1.64,
        (-0.3, 1.8, 1.5, 0.6, 1.0, 0.45, -3.3), 0.55,
        4399, 3, 320, 2200, 1.27,
        'A single male human vocalization of agony. Raw hoarse screaming with a raspy, gravelly '
        'tone, starting at a high pitch and descending to a deep groan. Pure, clean, close up and '
        'dry foley.'),
    "xylo_orbit": Take(
        2256630732, '[fear] No! NOOOO!!!', 0.9, 1.04, 775, 1679, 1.55,
        (0, 0.4, 1.6, 2.2, 1.7, 2.3, -1.7), 0.66,
        6203, 3, 720, 2290, 1.28,
        'A single long but clear word "Nooooo!" screamed out in agony by a mature woman, her gruff '
        'voice cracks and fades away. Close mic dry studio recording.'),
    "thalassa_ground": Take(
        1672731607, '[fear] NOOOOOOOOOOOOO!!!!!', 0.87, 1.04, 1660, 2850, 1.52,
        (0, 1.7, 2.3, 1.5, 2.2, 2.1, -1.4), 0.41,
        9196, 2.7, 490, 2090, 1.35,
        'Male actor screams "NOOOO!" as loudly and desperately as he can. Primal desperate emotional '
        'shout as if falling away. One powerful word in English held with a sustained roaring O '
        'vowel. Dry studio recording.'),
    "thalassa_orbit": Take(
        4275509072, '[dramatic] NOOOOOOOOOOO!!!!!', 0.91, 1.0, 0, 1197, 1.56,
        (0, 1.2, 1.4, 1.8, 0.7, 0.1, -1.0), 0.42,
        1605, 3.1, 380, 2130, 1.5,
        'Solo adult woman letting out one long strained death scream. Her desperate powerful voice '
        'breaks into a raspy growl and fades. Dry, close isolated foley sound recording.'),
    "kharon_ground": Take(
        982771655, '[fear] NOOOOOOOOOOOOO!!!!!', 0.94, 1.04, 1190, 2390, 1.78,
        (0, 1.5, 2.7, 1.6, 2.3, 1.6, -1.8), 0.45,
        3571, 2.9, 340, 2450, 1.16,
        'One furious woman yells NOOOOOOO! Strong N sound at the start of the word, then a long '
        'descending NOOOOOO scream of rage. Single isolated human voice, dry closeup recording.'),
    "kharon_orbit": Take(
        3621023136, '[fear] NOOOOOOOOOOOOO!!!!!', 0.9, 1.04, 1812, 3150, 1.62,
        (0.0, 1.0, 1.6, 2.3, 1.7, 0.7, -1.2), 0.42,
        8400, 2.8, 310, 2070, 1.22,
        'A furious adult male voice actor desperately screams "NOOOOOOOO!" at the top of his lungs '
        'in a long gut-wrenching roar, his voice cracks with anguish, isolated dry studio take, '
        'close microphone, silence after the one word.'),
}


def effects(folder):
    import soundfile as sf
    import torch
    import generate_sfx

    torch.set_num_threads(5)
    model = generate_sfx.load_model(TOOLS / "sfx-model")
    folder.mkdir(parents=True, exist_ok=True)
    for role, take in CAST.items():
        audio = model(prompt=take.prompt, seconds=take.effect_seconds, seed=take.effect_seed,
                      num_inference_steps=generate_sfx.STEPS, progress_bar_cmd=iter)
        sf.write(folder / f"{role}.wav", audio[0, 0].float().cpu().numpy(), 48000, subtype="FLOAT")
        print(f"Recorded {role} effect", flush=True)


def performance(model, take):
    import numpy as np
    import parselmouth
    from parselmouth.praat import call
    import torch

    torch.manual_seed(take.seed)
    audio = model.generate(take.direction, temperature=take.temperature,
                           repetition_penalty=take.repetition).flatten().numpy()
    active = np.flatnonzero(np.abs(audio) > 0.012)
    if not active.size or not np.isfinite(audio).all():
        raise ValueError("Missing or invalid voice performance")
    trimmed = audio[max(0, active[0] - 480):active[-1] + 1280]
    cry = trimmed[24 * take.start_ms:24 * take.end_ms]
    cry[:160] *= np.linspace(0, 1, 160)
    cry[-640:] *= np.linspace(1, 0, 640)

    sound = parselmouth.Sound(cry, sampling_frequency=RATE)
    duration = sound.duration
    edit = call(sound, "To Manipulation", 0.006, 72, 770)
    original = call(edit, "Extract pitch tier")
    shaped = call("Create PitchTier", "arc", 0, duration)
    for i in range(1, 1 + call(original, "Get number of points")):
        t = call(original, "Get time from index", i)
        frequency = call(original, "Get value at index", i)
        bend = np.interp(t / duration, np.linspace(0, 1, len(take.pitch)), take.pitch)
        tremor = take.vibrato * (np.sin(2 * np.pi * t * 5.4) + 0.4 * np.sin(2 * np.pi * t * 11.1))
        call(shaped, "Add point", t, frequency * 2 ** ((bend + tremor) / 12))
    call([shaped, edit], "Replace pitch tier")

    # Leave both consonant attack and release at their natural speed.
    speed = call("Create DurationTier", "stretch", 0, duration)
    scale = 1 + (take.sustain / duration - 1) / 0.67
    for fraction, value in [(0, 1), (.1, 1), (.22, scale), (.76, scale), (.9, 1), (1, 1)]:
        call(speed, "Add point", fraction * duration, value)
    call([speed, edit], "Replace duration tier")
    return call(edit, "Get resynthesis (overlap-add)").values[0]


def master(actor, role, take, word, effect):
    import numpy as np
    from scipy import signal
    from scipy.ndimage import gaussian_filter

    def analyse(clip):
        spectrum = signal.stft(clip, nperseg=720, noverlap=600)[2]
        envelope = gaussian_filter(np.abs(spectrum) ** 2, (7.5, 4.5))
        return spectrum, envelope + 1e-9

    fraction = np.linspace(0, 1, len(word))
    vowel = effect[48 * take.effect_start_ms:48 * take.effect_end_ms]
    layer = signal.resample(vowel, len(word))
    layer = signal.sosfilt(signal.butter(2, [180, 6700], btype="bandpass", fs=RATE, output="sos"), layer)
    voice = word / np.std(word)
    if role in ("ignis_ground", "vespera_orbit"):
        # These two performances already match the pitch of the effect.
        arc = np.interp(fraction, [0, .07, .18, .38, .72, .88, .96, 1], [0, 0, .53, .86, 1, .83, .27, 0])
    else:
        # Follow the actor's changing vowel so the listener hears one throat.
        _, spoken = analyse(voice)
        source, scream = analyse(layer / np.std(layer))
        grain = source * np.clip((spoken / scream) ** .42, 0, 4)
        layer = signal.istft(grain, nperseg=720, noverlap=600)[1][:len(word)]
        arc = np.interp(fraction, [0, .09, .24, .41, .66, .81, .92, 1], [0, 0, .54, .9, 1, .66, 0, 0])
    mix = voice + take.level * arc * layer / np.std(layer)
    mix = actor.boss_voice(mix * .124 / np.std(mix), RATE, role)
    mix = .865 * np.tanh(mix * .193 / .865 / np.std(mix))
    mix[:144] *= np.linspace(0, 1, 144)
    mix[-2072:] *= np.linspace(1, 0, 2072)
    return mix


def render(folder, output):
    import soundfile as sf
    import torch

    sys.path.insert(0, str(VOICE))
    import render_chatterbox as actor

    if (actor.MODEL, actor.REVISION) != (MODEL, REVISION) or CAST.keys() != actor.BOSS_CAST.keys():
        raise ValueError("The original boss cast or renderer changed")
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    model = actor.ChatterboxTurboTTS.from_local(str(TOOLS / "turbo-model"), "cpu", nano=False)
    voices, recordings = {}, {}
    for role, take in CAST.items():
        profile = actor.BOSS_CAST[role][0]
        if profile not in voices:
            model.prepare_conditionals(str(VOICE / f"profiles/{profile}.wav"))
            voices[profile] = model.conds
        model.conds = voices[profile]
        effect, rate = sf.read(folder / f"{role}.wav")
        if rate != 48000 or effect.ndim != 1 or len(effect) < 48 * take.effect_end_ms:
            raise ValueError(f"Invalid vocal effect for {role}")
        samples = master(actor, role, take, performance(model, take), effect)
        buf = io.BytesIO()
        sf.write(buf, samples, RATE, format="WAV", subtype="PCM_16")
        recordings[role] = buf.getvalue()
        print(f"{role} {len(samples) / RATE:.3f}s", flush=True)
    index = manifest(recordings)
    output.mkdir(parents=True, exist_ok=True)
    for role, data in recordings.items():
        (output / f"{role}_death.wav").write_bytes(data)
    (output / INDEX).write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")


def manifest(recordings):
    clips = []
    for role, data in recordings.items():
        with wave.open(io.BytesIO(data)) as wav:
            if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (RATE, 1, 2):
                raise ValueError(f"Incorrect format for {role}")
            samples = array("h", wav.readframes(wav.getnframes()))
            if sys.byteorder == "big":
                samples.byteswap()
        seconds = len(samples) / RATE
        if not 1.35 <= seconds <= 2.35 or max(map(abs, samples[:int(.12 * RATE)])) < 1300:
            raise ValueError(f"Invalid duration or late attack for {role}")
        if max(map(abs, samples)) >= 32767 or sum(x * x for x in samples) / len(samples) < (0.12 * 32768) ** 2:
            raise ValueError(f"Clipped or quiet performance for {role}")
        clips.append(dict(id=f"{role}_death", speaker=role, event="death",
                          text_sha256=digest(LINE.encode()), audio_sha256=digest(data),
                          seconds=round(seconds, 3), bytes=len(data), captions=[dict(start=0.0, text=LINE)]))
    if len({c["audio_sha256"] for c in clips}) != len(CAST):
        raise ValueError("Missing or repeated death performance")
    script = json.dumps({role: {"death": LINE} for role in CAST}, sort_keys=True, separators=(",", ":"))
    return dict(model=MODEL, revision=REVISION, voice="Boss cast", catalog_sha256=digest(script.encode()),
                rate=RATE, channels=1, clips=clips)


def verify(output):
    recordings = {role: (output / f"{role}_death.wav").read_bytes() for role in CAST}
    if len(list(output.glob("*_death.wav"))) != len(CAST):
        raise ValueError("Unexpected boss death recording")
    if json.loads((output / INDEX).read_text(encoding="utf-8")) != manifest(recordings):
        raise ValueError("Boss death recordings, transcript or manifest are out of sync")
    print(f"Verified {len(CAST)} boss death calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["effects", "render", "verify"])
    parser.add_argument("--layers", type=Path, default=TOOLS / "flightvoice/moss")
    parser.add_argument("--output", type=Path, default=VOICE / "bosses")
    args = parser.parse_args()
    if args.action == "effects":
        # The local MOSS renderer needs a larger worker stack on Windows.
        from concurrent.futures import ThreadPoolExecutor
        import threading

        threading.stack_size(33554432)
        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(effects, args.layers).result()
    else:
        if args.action == "render":
            render(args.layers, args.output)
        verify(args.output)
