"""Render the two original stereo cockpit effects for local encounters."""
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal

OUT = Path(__file__).resolve().parents[1] / 'current_dev/assets/sfx'
RATE = 48000
rng = np.random.default_rng(90116)


def noise(t, lo, hi):
    band = signal.butter(3, (lo, hi), fs=RATE, btype="bandpass", output="sos")
    samples = signal.sosfilt(band, rng.standard_normal(len(t)))
    return samples / samples.std()


def smooth(t, a, b):
    p = np.clip((t - a) / (b - a), 0.0, 1.0)
    return p * p * (3 - 2 * p)


def write(name, audio):
    # Soft-limit the three passes as a group to preserve the stereo image.
    data = 0.82 * np.tanh(audio / np.std(audio) * 0.19)
    print(f"{name}  {len(data) / RATE:.2f} s")
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
        "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", "7", OUT / f"{name}.ogg"
    ], input=data.astype("<f4").tobytes(), check=True)


def wing():
    # Three hulls, timed to the closest approaches of EncounterTransit.sweep.
    # Model the relative speed in the pitch and stereo pan of the receiver.
    t = np.arange(int(3.75 * RATE)) / RATE
    y = np.zeros((len(t), 2))
    for closest, side, freq, speed in [(2.10, 1, 145, 0.184), (2.4, -1, 185, 0.205), (2.63, 1, 84, 0.145)]:
        u = (t - closest) / speed
        distance = np.sqrt(1.0 + u * u)
        radial = u / distance
        phase = 2 * np.pi * freq * (t - 0.37 * speed * distance) + noise(t, 10, 51) * 0.10
        rotor = (0.47 * np.sin(phase) + 0.3 * np.sin(2.028 * phase) +
                 0.21 * np.sin(3.98 * phase + 0.36 * np.sin(phase * 0.096)) + 0.082 * np.sin(8.06 * phase))
        roar = noise(t, 41, 188) * 0.39 + noise(t, 178, 790) * 0.15 + noise(t, 1250, 4250) * 0.039
        air = noise(t, 400, 2120) * (0.081 + 0.16 / distance)
        pressure = np.sin(phase * 0.456) * 0.31 + noise(t, 34, 90) * 0.18
        body = (roar + rotor + air) / distance ** 1.51 + pressure / distance ** 2.2
        pan = np.clip(side * (u + 0.59) * 0.88, -0.93, 0.93)
        y += body[:, None] * np.sqrt(0.5 + np.outer(pan, [-0.5, 0.5]))
    y *= (smooth(t, 0.0, 0.94) * (1 - smooth(t, 3.06, 3.74)))[:, None]
    write("formation_pass", y)


def drive():
    t = np.arange(int(3.55 * RATE)) / RATE
    spool = smooth(t, 0.02, 1.8)
    ease = smooth(t, 1.81, 3.5)
    load = smooth(t, 0, 0.67) * (1 - smooth(t, 1.3, 3.52))
    phase = 2 * np.pi * np.cumsum(40 + 40 * spool - 31 * ease + 1.6 * np.sin(t * 4)) / RATE
    hum = 0.38 * np.sin(phase) + 0.22 * np.sin(phase * 2.047) + 0.12 * np.sin(phase * 4.96)
    bearing = np.sin(phase * 9.97 + 0.07 * np.sin(phase * 0.43)) * 0.055
    wash = noise(t, 30, 131) * 0.42 + noise(t, 109, 450) * 0.22
    rumble = hum + wash + bearing
    out = []
    for i in range(2):
        hiss = noise(t, 711, 3410) * 0.054 + noise(t, 285, 1190) * 0.095
        pump = 0.75 + 0.3 * np.sin(phase * 0.25 + i * 0.62)
        out.append((rumble + hiss * pump + 0.085 * noise(t, 108, 580)) * load)
    write("transfer_burn", np.column_stack(out))


if __name__ == "__main__":
    wing()
    drive()
