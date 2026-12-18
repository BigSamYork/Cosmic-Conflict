"""Render original modular instrumental sets for The Last Orbit.

Run with Python 3.11+, NumPy, SciPy and ffmpeg. No external samples,
model weights or recording libraries. The game only needs the Ogg files.
Each chart uses ten eight-bar phrases. The rhythm section and two competing
soloists share one tempo map, so the band can trade phrases in real time.
"""
import argparse
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import random
import subprocess

import numpy as np
from scipy import signal


OUT = Path(__file__).resolve().parents[1] / "current_dev/assets/music/cantina"
RATE = 32000
TAU = np.pi * 2
# Intervals from the named root, including the colours used for the top voice.
CHORDS = {
    "m9": (0, 3, 7, 10, 14), "m6": (0, 3, 7, 9, 14),
    "M": (0, 4, 7, 11, 14), "6": (0, 4, 7, 9, 14),
    "7": (0, 4, 7, 10, 14), "13": (0, 4, 7, 10, 21),
    "alt": (0, 4, 8, 10, 13), "sus": (0, 5, 7, 10, 14),
    "ø": (0, 3, 6, 10, 13), "o": (0, 3, 6, 9, 12),
    "m": (0, 3, 7, 10, 12), "L": (0, 4, 7, 11, 18),
}
NOTES = "C Db D Eb E F Gb G Ab A Bb B".split()


@dataclass(frozen=True)
class Chart:
    name: str
    bpm: int
    lilt: float
    style: str
    instruments: str
    a: str
    b: str
    c: str
    # Two four-bar melodic contours in chord degrees. Punctuation in the
    # rhythm parts leaves the soloist room to breathe between statements.
    hook: str
    answer: str
    beats: int = 4


SCORES = [
    Chart("Three Moons Late", 138, .635, "swing", "piano reed vibes",
          "Dm6 Dm9 Gm9 Aalt Dm6 Bb13 Eø A7", "F6 F6 Gm9 C13 AM BbM Eø Aalt",
          "Gm9 C7 FM BbM EbL Aalt Dm6 A7",
          "01231 210 3242 103", "4243 132 01242 31"),
    Chart("Freight Elevator", 106, .545, "funk", "clav slide brass",
          "F7 F13 EbM F7 Ab6 Bb13 F7 Calt", "Bb7 Bb7 C7 Db13 Cm9 F13 Bb7 C7",
          "Dm9 G13 Cm9 F7 Bbm9 Eb7 AbL Gø",
          "0121 0032 310 202", "213 0203 3432 12"),
    Chart("Two Tickets to Caph", 113, .50, "bossa", "nylon flute piano",
          "CM CM Bø Ealt Am9 D13 Dm9 G13", "Em9 A7 Dm9 G7 CM Am9 Dm9 Gsus",
          "FM Fm6 Em9 Aalt Dm9 Db7 CM G7",
          "423 13 43210 13", "212 34 3101 20"),
    Chart("Nine Knives Draws", 176, .62, "hot", "nylon brass reed",
          "Am6 Am6 Bø E7 Am6 Am6 Dm9 Ealt", "Dm6 G13 C6 FM Bø Ealt Am6 A7",
          "Dm6 Dm6 Am6 Am6 F7 Ealt Am6 E7",
          "01234 214 3210 2", "32310 13 4123 10"),
    Chart("The Long Eclipse", 78, .555, "dub", "organ bell slide",
          "Gm9 Gm9 EbM EbM Cm9 Cm9 Dsus D7", "EbL F6 Gm9 Gm9 Cm9 EbM Dm9 Dm9",
          "BbM F6 EbM EbM Aø D7 Gm9 Dsus",
          "021 3 21 032", "412 1 312 30"),
    Chart("Sixth Ring Waltz", 144, .55, "waltz", "piano vibes flute",
          "EbM Fm9 Gm9 AbM Fm9 Bb13 Eb6 Bb7", "Cm9 F7 BbM Eb13 AbM Dø Galt G7",
          "Cm9 Gm9 AbL EbM F7 Fm9 Bb7 Bbalt",
          "210 323 410 2", "012 43 121 31", 3),
    Chart("Blue Shift Shuffle", 118, .648, "shuffle", "organ guitar brass",
          "Bb7 Eb7 Bb7 Bb13 Eb7 Eo Bb7 G7", "Cm9 F13 Bb13 F7 Bb7 Eb13 Bb7 Bb13",
          "Eb7 Eo Bb7 G7 Cm9 F7 Bb7 Falt",
          "2012 32 101 321", "312 03 2232 1"),
    Chart("Red Line Express", 158, .50, "break", "piano bell reed",
          "Em9 Em9 Am9 Bm9 CM Em9 G6 Dsus", "Am9 D13 GM CM Gbø B7 Em9 B7",
          "CM Am9 Em9 Em9 FM CM Bsus Balt",
          "143 2431 014 31", "1231 43 2210 12"),
    Chart("Soft Landing", 89, .57, "soul", "piano slide nylon",
          "AbM AbM Bbm9 Eb13 Cm9 Falt Bbm9 Eb7", "DbM Cm9 Bbm9 Eb7 AbM Fm9 Bbm9 Eb13",
          "Fm9 Fm9 Gø Calt Fm9 Eb13 DbM Dbm6",
          "432 1 231 102", "1232 01 23 41"),
    Chart("Signal on Seven", 126, .50, "disco", "clav organ slide",
          "Bm9 Bm9 E13 E13 GM A6 Bm9 Gb7", "D6 Dbø Gb7 Bm9 G6 EM Em9 Gb7",
          "GM A13 Gb7 Bm9 GM Gm6 Gb7 Gbalt",
          "0021 3 0143 21", "3241 31 2310 2"),
    Chart("Sunward Ferry", 128, .515, "rumba", "nylon reed bell",
          "Cm6 Dø G7 Cm6 Fm9 Bb7 EbM Galt", "Fm9 G7 Cm9 C7 Fm9 Dø G7 Galt",
          "AbM Bb13 Gm9 Cm9 F7 Fm9 Dø Galt",
          "031 234 3421 13", "432 102 121 210"),
    Chart("Night Watch", 81, .51, "drift", "piano flute vibes",
          "DM DM AM AM GM GM Bm9 Asus", "Em9 A13 Gbø B7 Em9 Gm6 DM A7",
          "Bm9 Gbø GM D6 Em9 Em9 A7 A7",
          "21 432 10 31", "014 31 2 13"),
]


def chord(token):
    index = 2 if token[1] == "b" else 1
    return NOTES.index(token[:index]), CHORDS[token[index:]]


def pitch(degree, change, base):
    root, notes = change
    return base + (root - base + 6) % 12 - 6 + notes[int(degree)]


def t_axis(seconds):
    return np.arange(round(RATE * seconds)) / RATE


def low(samples, hz):
    return signal.sosfilt(signal.butter(2, hz, fs=RATE, output="sos"), samples)


def high(samples, hz):
    return signal.sosfilt(signal.butter(2, hz, fs=RATE, btype="highpass", output="sos"), samples)


def res(samples, hz, q):
    return signal.lfilter(*signal.iirpeak(hz, q, fs=RATE), samples)


@lru_cache(maxsize=256)
def tone(voice, key, variant):
    """One strike with its own attack, pitch drift and resonance."""
    hz = 440. * 2. ** ((key - 69.) / 12.)
    rng = np.random.default_rng(8201 + key * 9 + variant)
    t = t_axis(3.5)
    noise = rng.normal(0, 1, len(t))
    vib = np.sin((5.1 + 0.23 * variant) * TAU * t + variant)
    reed = voice in ("reed", "slide", "brass", "flute")
    depth = (0.0026 if reed else 0.00045) * (1 - np.exp(-t * 7))
    bend = .055 if reed else -.001
    phase = hz * TAU * np.cumsum((1. + depth * vib - bend * np.exp(-t * 40)) / RATE)
    sin, exp = np.sin, np.exp
    bright = exp(-t * (2.5 + variant * .7))
    attack = .003
    if voice == "orbit":
        attack = .095
        # Filtered, slightly unstable octave glissando. A second oscillator
        # catches up just before the note dissolves into the delay.
        glide = .5 * phase + hz * np.pi * (.48 + .11 * variant) * (1 - exp(-t * 1.7))
        x = sin(glide + 1.1 * sin(2.001 * glide) * bright) + .34 * sin(1.007 * glide)
        x *= exp(-t * 2)
    elif voice == "piano":
        # Hammer hitting the tine, then the slower beating fundamental.
        x = sin(phase + (.27 + bright * 1.4) * sin(phase * 2.002))
        x += .24 * sin(phase * 1.003) + .17 * sin(phase * 4.01) * bright
        x += .10 * res(noise, 1100, 1.) * exp(-65 * t)
        x *= exp(-t * 1.65)
    elif voice in ("bell", "vibes"):
        ratio = 3.997 if voice == "vibes" else 2.74
        x = sin(phase + .28 * bright * sin(phase * ratio))
        x += .28 * sin(phase * ratio) * exp(-2 * t) + .14 * sin(phase * 1.006)
        x *= (.87 + .13 * sin(4.7 * TAU * t)) * exp(-1.62 * t)
    elif voice in ("bass", "pluck", "nylon", "clav", "guitar"):
        # A plucked string has a comb at its pick point. High partials
        # disappear faster. A low resonator gives the bass a woody attack.
        bass = voice in ("bass", "pluck")
        shape = .18 + .03 * variant if bass else .245 if voice == "nylon" else .11
        decay = {"pluck": 3., "bass": 1.8, "nylon": 2.35, "clav": 5., "guitar": 2.45}[voice]
        x = np.zeros_like(t)
        for h in range(1, min(13, int(12500 / hz))):
            gain = sin(h * np.pi * shape) / h ** (1.06 if bass else 1.19)
            x += gain * sin(phase * (h + .00007 * h**3)) * exp(-decay * (1 + .085 * h*h) * t)
        x += (.28 if bass else .18) * res(noise, 380 if bass else 1900, .7) * exp(-t * 70)
        if bass:
            x += .42 * sin(phase) * exp(-1.8 * t)
        if voice in ("guitar", "clav"):
            x = np.tanh(x * (2.9 if voice == "clav" else 1.9))
    elif voice == "organ":
        attack = .009
        x = sin(phase) + .32 * sin(phase * 1.5) + .51 * sin(phase * 2) + .16 * sin(phase * 4.002)
        x = np.tanh(x + .28 * sin(phase * 3) * bright) * (.85 + .08 * vib)
    elif voice == "pad":
        attack = .32
        x = (.50 * sin(phase) + .26 * sin(phase * 1.004) + .30 * sin(phase * .994)
             + .16 * sin(phase * 2) + .07 * sin(phase * 3.01)) * (1 + .18 * sin(t * 4.1))
    elif voice == "flute":
        attack = .035
        air = res(noise, min(2.45 * hz, 4800), 2)
        x = (sin(phase) + .135 * sin(2 * phase) + .047 * sin(3 * phase)) * (1 + vib * .056)
        x += air * (.11 + .65 * exp(-t * 23))
    elif voice == "reed":
        attack = .017
        air = .23 * res(noise, 1700, 2.4) * (.4 + exp(-34 * t))
        x = np.tanh((1.7 + .45 * vib) * sin(phase + .19 * sin(phase)) + air)
        x += (.15 + .18 * bright) * sin(phase * 2 + .23) + .09 * sin(4 * phase) * bright
        x *= 1 + .06 * vib
    elif voice == "brass":
        attack = .022
        x = sin(phase + (.46 + .18 * vib + .38 * bright) * sin(phase))
        x += .14 * sin(phase * 3) + .14 * sin(phase * 4) * bright
        x += .07 * res(noise, 2350, 1.3) * exp(-12 * t)
        x = np.tanh(x * 1.65)
    elif voice == "slide":
        attack = .021
        x = sin(phase + .66 * sin(phase + vib * .32)) + .39 * sin(phase * 1.006)
        x = np.tanh(x * 1.44)
    else:
        raise ValueError(voice)
    x = high(x * (1. - exp(-t * 3 / attack)), 28 if voice in ("bass", "pluck") else 95)
    return (x / np.max(np.abs(x))).astype("float32")

@lru_cache(maxsize=64)
def hit(name, variant):
    t = t_axis(1.1)
    rng = np.random.default_rng(1790 + variant)
    white = rng.normal(size=len(t))
    sin, exp = np.sin, np.exp
    if name == "kick":
        x = sin(TAU * (56 * t - .94 * exp(-82 * t))) * exp(-14 * t)
        x += res(white, 1700, .85) * exp(-280 * t) * .44
        x = np.tanh(x * 1.6) * (1 - exp(-700 * t))
    elif name in ("snare", "brush", "stick", "clap"):
        top = res(white, 3800, .78) + .25 * res(white, 8100, 2)
        if name == "clap":
            x = sum(np.roll(res(white, 1270, .64) * exp(-t * 67), at) for at in [0, 259, 557])
            x += top * exp(-t * 17) * .43
        elif name == "stick":
            x = (sin(1460 * TAU * t) + .8 * sin(661 * TAU * t) + top) * exp(-82 * t)
        elif name == "brush":
            x = top * (1 - exp(-44 * t)) * exp(-t * 11) + res(white, 260, 2) * exp(-t * 20)
        else:
            x = sin(TAU * (188 * t - .19 * exp(-29 * t))) * exp(-28 * t)
            x += .38 * sin(343 * TAU * t) * exp(-25 * t)
            x += (top + .8 * res(white, 1500, 1.2)) * (1.5 * exp(-32 * t) + .62 * exp(-14 * t))
    elif name in ("shaker", "hat", "ride", "open"):
        width = {"shaker": 38, "hat": 56, "ride": 6.1, "open": 9}[name]
        x = (high(white, 5850) + res(white, 8290, 3)) * exp(-width * t)
        if name == "shaker":
            x *= 1 - exp(-185 * t)
        elif name == "ride":
            x = x * .45 + .21 * res(white, 3180, 1) * exp(-11 * t)
            for ratio in (1, 1.272, 2.013, 2.616, 3.4, 4.2, 5.12):
                x += .082 * sin(TAU * t * (1960 + variant * 3) * ratio) * exp(-t * 7)
    else:
        hz = {"tom": 133, "conga": 259, "wood": 726, "bongo": 378}[name]
        x = sin(TAU * (hz * t - .44 * exp(-71 * t))) + .32 * sin(hz * 1.54 * TAU * t)
        x = (x + .74 * res(white, hz * 5., .86) * exp(-t * 70)) * exp(-t * (23 if hz < 300 else 45))
    x[:13] *= np.linspace(0, 1, 13)
    return (x / np.max(np.abs(x))).astype("float32")


# Step numbers are sixteenths. Each line is kick, backbeat, bass entries,
# keys/guitar upstrokes. The recording itself breathes around the grid.
GROOVES = {
    "swing": ([0, 8], [4, 12], [0, 4, 8, 12], [0, 6, 12]),
    "hot": ([0, 4, 8, 12], [4, 12], [0, 4, 8, 12], [0, 4, 8, 12]),
    "funk": ([0, 3, 7, 10], [4, 12], [0, 3, 6, 8, 10, 14], [2, 5, 10, 15]),
    "bossa": ([0, 6, 8, 14], [4, 10], [0, 6, 8, 14], [0, 3, 6, 10, 13]),
    "dub": ([8], [8], [0, 1, 6, 10, 11], [2, 6, 10, 14]),
    "waltz": ([0], [4, 9], [0, 8], [0, 4, 8]),
    "shuffle": ([0, 6, 8, 14], [4, 12], [0, 4, 6, 8, 12], [0, 4, 6, 10, 12]),
    "break": ([0, 7, 10], [4, 12], [0, 7, 10], [0, 7]),
    "soul": ([0, 7, 9], [4, 12], [0, 6, 9, 12], [0, 6, 11]),
    "disco": ([0, 4, 8, 12], [4, 12], [0, 2, 3, 6, 8, 10, 14], [2, 6, 9, 11, 14]),
    "rumba": ([0, 6, 11], [3, 6, 10], [0, 6, 11], [0, 3, 6, 11, 14]),
    "drift": ([0, 9], [8], [0, 6, 9], [0, 9]),
}
LATIN = ("bossa", "rumba")
JAZZ = ("swing", "hot", "waltz", "shuffle")
SPACE = ("soul", "drift", "dub", "break")
# Lead onsets for a bar, in sixteenths. Second voice answers on a pickup.
STARTS = {
    1: ([0], [6]),
    2: ([0, 8], [2, 10]),
    3: ([0, 6, 10], [2, 4, 10]),
    4: ([0, 4, 6, 12], [2, 6, 10, 14]),
    5: ([0, 2, 4, 8, 12], [2, 6, 8, 10, 14]),
}


class Session:
    def __init__(self, chart, index):
        self.chart = chart
        self.random = random.Random(3217 + index)
        self.beat = 60. / chart.bpm
        self.steps = 4 * chart.beats
        # Two head statements, a bridge, a drop, exchanged choruses, coda.
        form = "aabacbcaba"
        self.changes = [chord(c) for key in form for c in getattr(chart, key).split()]
        self.seconds = len(self.changes) * chart.beats * self.beat
        self.frames = round(self.seconds * RATE)
        self.stems = np.zeros((3, 2, self.frames), dtype="float32")
        self.eq = chart.style
        self.keys, *self.leads = chart.instruments.split()
        self.bar = 0

    def seconds_at(self, step):
        whole, part = divmod(step, 4)
        late = self.chart.lilt
        offbeat = part * late / 2 if part <= 2 else late + (part - 2) * (1. - late) / 2
        return (self.bar * self.chart.beats + whole + offbeat) * self.beat

    def add(self, buf, slot, step, volume, pan, length, spread):
        r = self.random
        at = round(RATE * self.seconds_at(step) + RATE * r.uniform(-spread, spread))
        at = max(at, 0)
        count = min(len(buf), self.frames - at, round(length * RATE))
        if count < 40:
            return
        volume *= r.uniform(.88, 1.08)
        for side in range(2):
            gain = np.sqrt(.5 + (pan if side else -pan) * .5)
            self.stems[slot, side, at:at+count] += buf[:count] * volume * gain

    def drum(self, instrument, at, gain, pan=0.):
        if self.random.random() > .006:
            self.add(hit(instrument, self.random.randrange(4)), 0, at, gain, pan, 1.08, .006)

    def note(self, voice, key, at, beats, gain, pan, slot=0):
        sound = tone(voice, key, self.random.randrange(3))
        seconds = beats * self.beat
        release = .56 if voice in ("pad", "vibes", "bell", "piano", "nylon") else .08
        start = round(seconds * RATE)
        end = min(start + round(RATE * release), len(sound))
        tail = sound[:end].copy()
        if end > start:
            tail[start:] *= np.cos(np.linspace(0, np.pi * .5, end - start)) ** 2
        self.add(tail, slot, at, gain, pan, end / RATE, .007 if slot == 0 else .012)

    def drums(self, phrase, kick, snare):
        r = self.random
        style = self.eq
        jazz = style in JAZZ
        latin = style in LATIN
        down = phrase == 4 or (phrase == 0 and self.bar < 2)
        if phrase == 9 and self.bar % 8 == 7:
            self.drum("kick", 0, .56)
            self.drum("open", 0, .22, -.22)
            return
        for step in kick:
            if not down or step == 0:
                self.drum("kick", step, (.36 if jazz else .54) * (1 if step % 4 == 0 else .74))
        if self.bar % 2 and not down and r.random() < .60:
            self.drum("kick", self.steps - r.choice([1, 2]), .23)
        if jazz and not down:
            for step in range(0, self.steps, 4):
                self.drum("ride", step, .13 if step % 8 == 0 else .195, .43)
                if step % 8 == 4:
                    self.drum("ride", step + 2, .094, .43)
                    self.drum("hat", step, .14, -.50)
        else:
            for step in range(0, self.steps, 2):
                instrument = "shaker" if latin or down or style in ("drift", "dub") else "hat"
                if style == "disco" and step % 4:
                    instrument = "open"
                self.drum(instrument, step, .073 if step % 4 == 0 else .152, -.37)
                if r.random() < .56:
                    self.drum("shaker", step + 1, .065, .48)
        if down:
            return
        for step in snare:
            instrument = "stick" if latin or style in ("dub", "drift") else "brush" if jazz else "snare"
            level = .126 if jazz else .20 if latin else .325
            self.drum(instrument, step, level * r.uniform(.76, 1.0), -.13)
            if style in ("funk", "disco", "break", "soul"):
                self.drum("clap", step + .04, .22, .18)
                if r.random() < .68:
                    self.drum("snare", step - 1, .10, -.18)
        if latin or style in ("funk", "dub", "disco"):
            for step in ([3, 6, 10, 12, 14] if latin else [3, 10, 15]):
                if r.random() < .72:
                    self.drum("conga" if step % 3 else "bongo", step, r.uniform(.072, .15), .51)
        if self.bar % 4 == 3:
            for step in range(self.steps - 4, self.steps):
                if r.random() < .72:
                    self.drum(r.choice(("snare", "tom", "bongo")), step, r.uniform(.086, .18), -.25 + .13 * (step % 4))
        if self.bar % 8 == 0:
            self.drum("open", 0, .22, .44)

    def accompany(self, phrase, bass, accents):
        r = self.random
        jazz = self.eq in JAZZ
        last = self.bar == len(self.changes) - 1
        change = self.changes[0 if last else self.bar]
        next_chord = self.changes[(self.bar + 1) % len(self.changes)]
        if last or (phrase == 4 and self.bar % 2 == 0):
            bass, accents = [0], [0]
        for i, step in enumerate(bass):
            end = (bass + [self.steps])[i+1]
            key = pitch("0", change, 36)
            if step > 0:
                if step + 4 >= self.steps and (r.random() < .66 or jazz):
                    key = pitch("0", next_chord, 36) + r.choice([-2, -1, 1])
                elif self.eq == "disco" and step % 4:
                    key += 12
                elif jazz:
                    key += change[1][r.choice([1, 2, 2, 3])]
                else:
                    key += r.choice([0, 0, 7, 12])
            length = (end-step) * (.226 if jazz or self.eq in SPACE else .185)
            self.note("pluck" if jazz else "bass", key, step, length, .58 if i == 0 else .50, 0.)
        for i, step in enumerate(accents):
            if not last and (r.random() < .16 or (phrase == 6 and self.bar % 2)) and i:
                continue
            # Moving the third and seventh to neighbouring octaves keeps
            # the comping hand close together across a change of root.
            voicing = sorted({pitch(d, change, 57) for d in ("1234" if not jazz else "134")})
            voicing = sorted(k - 12 if k > 73 else k for k in voicing)
            duration = ((accents + [self.steps])[i+1] - step) / 4
            if self.eq in SPACE and self.eq != "dub":
                sustain = .84
            elif self.eq in ("disco", "funk", "hot", "dub"):
                sustain = .26
            else:
                sustain = r.uniform(.44, .72)
            for n, k in enumerate(voicing):
                at = step + n * (.063 if self.keys == "nylon" else .014)
                self.note(self.keys, k, at, max(.11, duration * sustain),
                          .127 if self.keys == "organ" else .172, -.43 + .06*n)
        # A slow pulse through the changes and answering sparks in the high
        # register give even the acoustic charts their orbital colour.
        if phrase in (0, 2, 4, 7, 9) or self.eq in SPACE:
            for n, degree in enumerate("134"):
                key = pitch(degree, change, 52)
                self.note("pad", key, 0, self.chart.beats * .84, .081, -.62 + .62*n)
        if not last and (phrase in (3, 6, 8) or self.eq in ("drift", "disco", "break")):
            for i in range(0, self.steps, 2):
                if r.random() < (.28 if jazz else .58):
                    key = pitch(r.choice("124"), change, 66)
                    self.note("bell", key, i, .16, r.uniform(.033, .083), r.uniform(.24, .8))
        if self.bar % 8 in (3, 7) and not last and self.eq not in SPACE:
            for d in "13":
                self.note("brass", pitch(d, change, 56), self.steps-2, .19, .095, .53)
        if self.bar % 8 == 7 and not last and phrase in (1, 3, 6, 8):
            for tap in range(3):
                self.note("orbit", pitch("0", next_chord, 74), self.steps - 5 + tap*1.5, 1.6,
                          .065 / (1 + tap), .58 * (-1)**tap)

    def solo(self, phrase, part):
        r = self.random
        chart = self.chart
        voice = self.leads[part]
        phrase_bar = self.bar % 8
        change = self.changes[self.bar]
        contour = chart.answer if (phrase_bar >= 4) != bool(part) else chart.hook
        degrees = contour.split()[self.bar % 4]
        if self.bar == len(self.changes)-1:
            self.note(voice, pitch("0" if part == 0 else "1", self.changes[0], 72), 0, 1.3, .29, .18, part+1)
            return
        if phrase in (2, 3, 4, 5, 6, 7):
            # Trade the head for a longer bridge, a sparse breakdown and
            # a double-time solo, with a rest on the handoff.
            if phrase_bar == 0 and phrase in (3, 6):
                return
            if phrase == 4:
                degrees = degrees[:1 + (phrase_bar % 2)]
            elif phrase in (3, 6):
                degrees = r.choice(("0231", "13432", "32102", "1232", "4213", "101"))
            elif phrase in (2, 5):
                degrees = r.choice(("134", "31", "212", "4", "021")) if part else r.choice(("31", "24", "103", "1"))
            elif r.random() < .56:
                degrees = degrees[::-1]
        onsets = STARTS[len(degrees)][int((phrase_bar + part) % 2)]
        if phrase in (2, 5, 6, 7):
            onsets = sorted(r.sample([0, 2, 4, 6, 8, 10, 12, 14], len(degrees)))
        if phrase_bar in (3, 7):
            onsets = STARTS[len(degrees)][0]
        base = 62 if voice in ("brass", "reed", "slide") else 65
        if voice in ("flute", "vibes", "bell"):
            base = 67
        for n, d in enumerate(degrees):
            at = onsets[n] * self.steps / 16
            distance = (onsets + [16])[n+1] - onsets[n]
            gap = distance * self.steps / 64
            end = n == len(degrees)-1
            if end and phrase_bar in (3, 7):
                gap *= .5
            key = pitch(d, change, base)
            if key > 84:
                key -= 12
            if phrase in (3, 6, 7) and n in (1, 2) and distance <= 4:
                key += r.choice([-1, 0, 0, 0, 1])
            weight = .34 if voice in ("vibes", "bell", "piano", "nylon") else .25
            if n == 0 and at >= 2 and r.random() < .32:
                self.note(voice, key - 1, at - .61, .092, weight * .56, .18, part+1)
            if end and phrase in (1, 5, 8, 9) and phrase_bar % 2:
                third = pitch("1" if d in "03" else "3", change, base)
                self.note(voice, third, at, gap * .70, weight * .39, -.47, part+1)
            self.note(voice, key, at, gap * r.uniform(.66, .93), weight * (1 if not n else .89), .19 - part * .3, part+1)

    def perform(self):
        kick, snare, bass, keys = GROOVES[self.eq]
        for i in range(len(self.changes)):
            self.bar = i
            self.drums(i // 8, kick, snare)
            self.accompany(i // 8, bass, keys)
            for part in range(2):
                self.solo(i // 8, part)
        return self.stems


def space(stem, seed, beat, wet):
    """Early wood/metal reflections, a short diffuse tail and a stereo tap."""
    rng = np.random.default_rng(seed)
    t = t_axis(1.48)
    out = stem.copy()
    for side in range(2):
        impulse = rng.normal(size=len(t)) * np.exp(-4.25*t)
        impulse[:600] = 0.
        impulse = high(low(impulse, 5600), 250)
        impulse *= wet / np.sqrt((impulse**2).sum())
        for time, gain in ((.023, .08), (.037, .07), (.063, .06), (.091, .04)):
            impulse[int((time + rng.uniform(-.004, .004)) * RATE)] += gain
        if wet > .18:
            impulse[round(beat * (.75 if side == 0 else 1.5) * RATE)] += wet * (.78 if side == 0 else .49)
        src = stem[1-side]
        out[side] += signal.oaconvolve(src, impulse.astype("float32"))[:len(src)]
    return out


def rms(x):
    return np.sqrt(np.mean(x**2))


def record(index, folder=OUT):
    score = SCORES[index]
    session = Session(score, index)
    assert len(session.changes) == 80
    print(f"{score.name}, {score.bpm} bpm, {session.seconds:.2f}s", flush=True)
    folder.mkdir(exist_ok=True, parents=True)
    for i, stem in enumerate(session.perform()):
        mix = space(stem, index*4 + i, session.beat, (.14 if i == 0 else .32 if session.eq in SPACE else .24))
        mix = high(mix, 35 if i == 0 else 160).astype("float32")
        # Keep the two lead takes matched, with headroom for the room.
        mix *= (.138 if i == 0 else .072) / rms(mix)
        mix = np.tanh(mix * 1.12) * (.82 if i == 0 else .70)
        mix[:, -RATE:] *= np.linspace(1, 0, RATE)
        assert np.isfinite(mix).all()
        name = f"{score.name} {i}.ogg"
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "f32le", "-ar", str(RATE),
                        "-ac", "2", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "2.6" if i == 0 else "1.5",
                        "-metadata", f"title={score.name}", str(folder / name)],
                       input=mix.T.astype("<f4").tobytes(), check=True)
        print(f"  {name}  {20*np.log10(rms(mix)):.1f} dB RMS  peak {np.abs(mix).max():.3f}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracks", type=int, nargs="*", help="Track numbers, starting with 1. All by default.")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    for number in args.tracks or range(1, len(SCORES)+1):
        record(number-1, args.out)
