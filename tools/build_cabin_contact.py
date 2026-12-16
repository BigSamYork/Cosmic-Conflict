"""Bake a palm contact field for the cabin glass.

R stores skin depth, G contact pressure and B moisture caught between ridges.
The game moves this field independently of the condensation on the windscreen.
"""

from pathlib import Path

import numpy as np
from PIL import Image


SIZE = 768
RNG = np.random.default_rng(487411)


def noise(size):
    raw = RNG.random((size, size), dtype=np.float32)
    return np.asarray(Image.fromarray(raw).resize((SIZE, SIZE), Image.Resampling.BICUBIC)) - 0.5


def ramp(a, b, t):
    x = np.clip((t - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def blend(a, b, width):
    overlap = np.maximum(width - np.abs(a - b), 0) / width
    return np.maximum(a, b) + overlap**2 * width * 0.25


class Impression:
    def __init__(self):
        q = (np.arange(SIZE, dtype=np.float32) + 0.5) * (2.0 / SIZE) - 1
        x, y = np.meshgrid(q, q)
        self.x = x + 0.009 * noise(24) + 0.003 * noise(70)
        self.y = y + 0.011 * noise(16) + 0.003 * noise(87)
        self.depth = np.full_like(x, -1)
        self.pressure = np.zeros_like(x)
        self.grain = 0.005 * noise(29) + 0.0012 * noise(94)
        self.ridges = np.zeros_like(x)

    def local(self, center, angle):
        u = self.x - center[0]
        v = self.y - center[1]
        return u * np.cos(angle) + v * np.sin(angle), v * np.cos(angle) - u * np.sin(angle)

    def flesh(self, x, y, w, h, tilt):
        u, v = self.local((x, y), tilt)
        d = np.sqrt((u / w) ** 2 + (v / h) ** 2)
        self.depth = blend(self.depth, (1 - d) * min(w, h), 0.023)

    def pad(self, x, y, w, h, tilt, load, spacing=0.0102):
        u, v = self.local((x, y), tilt)
        # A flattened oval with the highest pressure just distal to centre.
        r = np.sqrt((u / w) ** 2 + (v / h) ** 2)
        pressure = load * (1 - ramp(0.32, 1.2, r))
        centre = v + h * 0.18
        loop = np.sqrt((u + 0.12 * centre) ** 2 + (0.81 * centre) ** 2)
        flow = loop + self.grain + w * 0.084 * np.sin((v - 0.41 * u) * 44)
        ridges = np.sin((2 * np.pi / spacing) * flow)
        self.ridges = np.where(pressure > self.pressure, ridges, self.ridges)
        self.pressure = blend(self.pressure, pressure, 0.036)

    def digit(self, joints):
        for i, (a, b) in enumerate(zip(joints, joints[1:])):
            ax, ay, ar = a
            bx, by, br = b
            dx, dy = bx - ax, by - ay
            length = np.hypot(dx, dy)
            t = np.clip(((self.x - ax) * dx + (self.y - ay) * dy) / length**2, 0, 1)
            r = ar + t * (br - ar) + 0.006 - 0.002 * np.sin(np.pi * t)
            distance = r - np.hypot(self.x - ax - t * dx, self.y - ay - t * dy)
            self.depth = blend(self.depth, distance, 0.019)
            distal = i == len(joints) - 2
            fraction = 0.67 if distal else 0.49
            self.pad(ax + fraction * dx, ay + fraction * dy, br * (1.01 if distal else 0.92),
                     length * (0.60 if distal else 0.47), np.arctan2(dx, -dy),
                     0.98 if distal else 0.69 - 0.086 * i, 0.0096 + 0.0004 * i)

    def build(self):
        self.flesh(0.004, 0.064, 0.32, 0.254, 0.03)
        self.flesh(0.018, 0.248, 0.301, 0.281, -0.13)
        self.flesh(0.014, 0.573, 0.217, 0.243, -0.02)
        self.flesh(-0.171, 0.229, 0.157, 0.269, -0.47)
        self.flesh(0.217, 0.173, 0.101, 0.258, 0.21)
        # Base, knuckles and distal pad. Fingertips spread, with a slight
        # inward bend at the last joints rather than a rigid fan.
        self.digit([(-0.244, 0.197, 0.123), (-0.461, 0.096, 0.093), (-0.601, -0.053, 0.079)])
        self.digit([(-0.215, -0.061, 0.087), (-0.276, -0.354, 0.079),
                    (-0.337, -0.549, 0.069), (-0.353, -0.697, 0.064)])
        self.digit([(-0.054, -0.117, 0.086), (-0.066, -0.431, 0.075),
                    (-0.078, -0.664, 0.065), (-0.074, -0.811, 0.059)])
        self.digit([(0.101, -0.091, 0.081), (0.171, -0.383, 0.071),
                    (0.206, -0.587, 0.061), (0.227, -0.743, 0.054)])
        self.digit([(0.241, -0.026, 0.068), (0.356, -0.236, 0.058),
                    (0.438, -0.398, 0.051), (0.469, -0.497, 0.047)])
        # The metacarpal heads, thenar eminence, heel and outer edge carry
        # most of the load. An air pocket remains under the arched palm.
        for x, y, angle, load in [(-0.224, -0.012, -0.26, 0.74), (-0.067, -0.046, -0.11, 0.82),
                                  (0.094, -0.022, 0.28, 0.77), (0.226, 0.034, 0.47, 0.68)]:
            self.pad(x, y, 0.099, 0.123, angle, load)
        self.pad(-0.191, 0.261, 0.122, 0.219, -0.54, 0.88, 0.0118)
        self.pad(0.207, 0.261, 0.09, 0.234, 0.33, 0.69, 0.0123)
        self.pad(0.084, 0.437, 0.167, 0.07, -0.28, 0.70)
        self.pad(0.036, 0.091, 0.228, 0.136, 0.16, 0.51)
        x, y = self.x, self.y
        fold = np.abs(y - 0.145 - 0.26 * x - 0.32 * x * x)
        arch = np.abs(np.hypot((x + 0.314) * 1.06, (y - 0.354) * 0.9) - 0.298)
        arc = np.abs(y - 0.047 + 0.094 * x - x * x * 0.81)
        crease = np.minimum(np.minimum(arch, fold), arc) + 0.008 * noise(60)
        folds = (1 - ramp(0.001, 0.011, crease)) * (1 - ramp(0.222, 0.296, np.hypot(x, y - 0.132)))
        depth = ramp(-0.006, 0.086, self.depth)
        contact = self.pressure * (0.89 + 0.35 * noise(21) + 0.25 * noise(74))
        contact *= ramp(0.003, 0.041, self.depth) * (1 - folds * 0.39)
        moisture = 0.54 + self.ridges * 0.19 + noise(214) * 0.34 + noise(SIZE) * 0.19
        moisture *= 1.0 - 0.25 * folds
        return np.dstack([depth, contact, moisture])


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "current_dev/assets/textures/cabin_contact.png"
    fields = Impression().build()
    pixels = np.rint(np.clip(fields, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(pixels).save(output, optimize=True)
