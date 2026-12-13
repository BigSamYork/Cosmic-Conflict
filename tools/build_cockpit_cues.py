"""Rebuild the two stereo cockpit cues with numpy, scipy and soundfile."""

from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[1] / "current_dev"
RATE = 44100
RNG = np.random.default_rng(4831)


def add(track, at, samples, pan):
    start = round(at * RATE)
    n = min(len(samples), len(track) - start)
    gains = np.sqrt([0.5 - pan / 2, 0.5 + pan / 2])
    track[start:start + n] += samples[:n, None] * gains


def save(name, track):
    track *= np.linspace(1, 0, len(track))[:, None].clip(0, .05) * 20
    track *= .78 / np.max(abs(track))
    sf.write(ROOT / "assets" / "sfx" / (name + ".wav"), track, RATE, subtype="PCM_16")


def scrape(t, band):
    noise = RNG.normal(size=len(t))
    return sosfilt(butter(2, band, fs=RATE, btype="bandpass", output="sos"), noise)


def hull():
    # Three taps crossing the cockpit. The third lands against the glass.
    track = np.zeros((round(2.4 * RATE), 2))
    knock, rate = sf.read(ROOT / "audio/generated_sfx/bulkhead_knock.ogg", always_2d=True)
    tap = resample_poly(knock.mean(axis=1), RATE, rate)
    tap = tap / np.max(abs(tap))
    for i, pan in enumerate([-.74, -.08, .64]):
        add(track, .12 + .34 * i, tap, pan)
    t = np.arange(round(RATE * 1.6)) / RATE
    slam = np.sin(2 * np.pi * (48 * t - 3.1 * np.exp(-36 * t))) * np.exp(-9 * t)
    drag = scrape(t, [310, 1800]) * np.exp(-4 * t) * (.55 + .45 * np.sin(87 * t + 10 * t**2))
    add(track, .8, (slam + drag) * np.minimum(t * 600, 1), .54)
    save("inside_knock", track)


def iris():
    # A motor winds backwards, cuts out, then a shutter locks to port.
    track = np.zeros((round(1.55 * RATE), 2))
    t = np.arange(round(.52 * RATE)) / RATE
    reverse = (.21 * np.sin(2 * np.pi * (162 * t + 270 * t**2)) + scrape(t, [580, 1600]))
    add(track, 0, reverse * np.exp((t - .52) * 5) * np.minimum(1, (.52 - t) * 160), .48)
    t = np.arange(RATE) / RATE
    lock = scrape(t, [200, 4700]) * np.exp(-42 * t)
    for freq, decay, gain in [(78, 6, .78), (181, 10, .35), (423, 11, .21), (1190, 18, .12)]:
        lock += gain * np.sin(2 * np.pi * freq * t) * np.exp(-t * decay)
    lock *= np.minimum(1, t * 1400)
    add(track, .61, lock, -.62)
    add(track, .69, lock[::2] * .27, -.26)
    save("shutter_lock", track)


if __name__ == "__main__":
    hull()
    iris()
