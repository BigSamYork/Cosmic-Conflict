"""Regenerate cockpit damage with "python tools/build_cabin_damage.py".

Requires NumPy and Pillow. The two outputs are linear data maps. Keep alpha
border correction off on import, since transparent pixels still carry data.

cabin_smoke_fire.png tiles in both directions. RG contain rolling smoke density
and fine folds, B carries sheared flame tongues and A isolated incandescent ash.
canopy_damage_detail.png packs four impact sites. R is fractured edge glint,
G the recessed ply's shadow, B granular chip damage and A thin abrasion.
"""

from math import atan2, cos, pi, sin, tau
from pathlib import Path
from random import Random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


OUTPUT = Path(__file__).resolve().parents[1] / "current_dev/assets/textures"
TILE = 512


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def turbulence(rng, x, y, width, height):
    """Sample a periodic lattice, including outside the first turn of a vortex."""
    knots = rng.uniform(-1.0, 1.0, (height, width))
    u, v = (x * width) % width, (y * height) % height
    a, b = u.astype(int), v.astype(int)
    i, j = (a + 1) % width, (b + 1) % height
    s, t = ramp(u - a), ramp(v - b)
    low = knots[b, a] * (1 - s) + knots[b, i] * s
    high = knots[j, a] * (1 - s) + knots[j, i] * s
    return low * (1 - t) + high * t


def periodic_delta(x, center):
    return (x - center + 0.5) % 1.0 - 0.5


def billows(rng, x, y):
    # Advect both fields around the same eddies. The finer whorls turn
    # faster and the large rolls remain distinct even in the coarser mips.
    u, v = x.copy(), y.copy()
    for radius, count in [(0.122, 9), (0.055, 18), (0.024, 30)]:
        for _ in range(count):
            dx = periodic_delta(u, rng.random())
            dy = periodic_delta(v, rng.random())
            scale = radius * rng.uniform(0.7, 1.22)
            turn = rng.uniform(1.6, 3.3) * rng.choice((-1, 1))
            angle = turn * np.exp(-(dx * dx + dy * dy) / (scale * scale))
            c = np.cos(angle) - 1.0
            s = np.sin(angle)
            u += c * dx - s * dy
            v += c * dy + s * dx
    u += 0.008 * turbulence(rng, u, v, 31, 41)
    v += 0.008 * turbulence(rng, u, v, 37, 28)
    gas = turbulence(rng, u, v, 6, 6)
    folds = turbulence(rng, u, v, 14, 18)
    wisps = turbulence(rng, u, v, 38, 30)
    fine = turbulence(rng, u, v, 88, 61)
    density = 0.48 + 0.39 * gas + 0.20 * folds + 0.084 * wisps + 0.036 * fine
    streaks = 0.50 + 0.22 * folds + 0.27 * wisps + 0.16 * fine
    return density, streaks


def flame_and_ash(rng, x, y):
    # Rounded roots narrow and curl as a hot filament burns out. Reuse
    # cross-flow across adjacent filaments to preserve connected tongues.
    shear = 0.023 * turbulence(rng, x, y, 6, 9) + 0.009 * turbulence(rng, x, y, 14, 23)
    heat = np.zeros_like(x)
    for _ in range(100):
        width = rng.uniform(0.012, 0.045)
        height = rng.uniform(0.13, 0.37)
        t = (rng.random() - y) % 1.0 / height
        u = periodic_delta(x + shear, rng.random())
        tilt = rng.uniform(-0.065, 0.065)
        phase = rng.uniform(0.0, tau)
        u += t * (tilt + 0.017 * np.sin(6.0 * t + phase))
        contour = np.sqrt(np.clip(1.0 - t * t, 0, 1)) * (1.0 - t * 0.61)
        profile = ramp(1.0 - np.abs(u) / np.maximum(contour * width, 0.0001))
        heat = np.maximum(heat, profile * ramp(t / 0.22) * ramp((1.0 - t) / 0.18) * rng.uniform(0.33, 0.9))
    heat += 0.23 + 0.14 * turbulence(rng, x + shear, y, 29, 12)
    ash = Image.new("L", (TILE, TILE))
    draw = ImageDraw.Draw(ash)
    for _ in range(141):
        px, py = rng.integers(6, TILE - 6, 2)
        top = int(rng.integers(1, 5))
        draw.line((px, py, px + int(rng.integers(-1, 2)), py - top),
                  fill=int(rng.integers(145, 256)), width=1 + int(rng.random() < 0.27))
    return heat, np.asarray(ash.filter(ImageFilter.GaussianBlur(0.47))) / 255.0


def combustion():
    rng = np.random.default_rng(37529)
    axis = (np.arange(TILE) + 0.5) / TILE
    x, y = np.meshgrid(axis, axis)
    smoke, curl = billows(rng, x, y)
    fire, ash = flame_and_ash(rng, x, y)
    packed = np.stack((smoke, curl, fire, ash), axis=2)
    return Image.fromarray(np.clip(255.0 * packed + 0.5, 0, 255).astype(np.uint8))


class Laminate:
    # Draw each channel independently so antialiasing does not premultiply
    # the other fields by the abrasion stored in alpha.
    SCALE = 4

    def __init__(self, seed):
        self.random = Random(seed)
        self.planes = [Image.new("L", (TILE * self.SCALE,) * 2) for _ in range(4)]
        self.edge, self.ply, self.chips, self.wear = map(ImageDraw.Draw, self.planes)

    def line(self, draw, start, end, weight, width):
        path = [round((i + TILE / 2) * self.SCALE) for i in (*start, *end)]
        draw.line(path, fill=round(min(255, 255 * weight)), width=max(1, round(self.SCALE * width)))

    def facet(self, start, end, scale):
        """A split in the outer pane and a displaced image inside the laminate."""
        u = self.random.uniform
        dx, dy = end[0] - start[0], end[1] - start[1]
        slope = atan2(dy, dx)
        gleam = 0.35 + 0.65 * abs(sin(slope - 0.83))
        width = scale * u(0.55, 1.3)
        self.line(self.ply, (start[0] + 1.2, start[1] + 1.9), (end[0] + 1.2, end[1] + 1.9),
                  u(0.41, 0.88), width * 1.45)
        self.line(self.edge, start, end, gleam * u(0.42, 0.99), width)
        if self.random.random() < 0.42:
            # Only a few facets reflect the light back at the eye.
            t = u(0.14, 0.83)
            self.line(self.edge, start, (start[0] + dx * t, start[1] + dy * t),
                      u(0.68, 1), width * 0.8)
        if self.random.random() < 0.27:
            offset = u(-2.3, 2.3)
            self.line(self.wear, (start[0] + offset, start[1] + 1.1), end, u(0.32, 0.88), 0.85)

    def split(self, origin, direction, reach, width, fork=True):
        u = self.random.uniform
        path = [origin]
        remaining = reach
        heading = direction
        while remaining > 0:
            step = min(remaining, u(2, 15) if fork else u(2.5, 8))
            heading = 0.76 * heading + 0.24 * direction + u(-0.21, 0.21)
            x, y = path[-1]
            p = (x + step * cos(heading), y + step * sin(heading))
            if max(map(abs, p)) > TILE / 2 - 13:
                break
            taper = 0.28 + 0.72 * (remaining / reach)**0.65
            self.facet(path[-1], p, width * taper)
            if fork and remaining > 15 and self.random.random() < 0.28:
                side = self.random.choice((-1, 1))
                self.split(p, heading + side * u(0.39, 1.09), remaining * u(0.14, 0.56), width * 0.64, False)
            path.append(p)
            remaining -= step
        return path

    def debris(self, x, y, radius):
        u = self.random.uniform
        for _ in range(round(radius * 7)):
            a, r = u(0, tau), radius * self.random.random()**0.73
            cx, cy = x + r * cos(a), y + r * sin(a)
            end = (cx + u(-2.2, 2.6), cy + u(-1.25, 1.4))
            self.line(self.chips, (cx, cy), end, u(0.42, 0.97), u(0.72, 2.7))
            self.line(self.edge, (cx, cy - 0.55), (end[0], end[1] - 0.55), u(0.49, 1), u(0.4, 1.1))
            self.line(self.ply, (cx + 0.74, cy + 1.2), (end[0] + 0.74, end[1] + 1.2), 0.73, 1.2)

    def impact(self, direction, drift, radius, rays):
        u = self.random.uniform
        paths = []
        angles = sorted(u(0, tau) for _ in range(rays))
        for a in angles:
            # Oblique impacts bias length and branch density downrange.
            bias = (1.0 - drift) + drift * (0.5 + 0.5 * cos(a - direction))
            length = u(40, 243) * bias
            paths.append(self.split((0, 0), a, length, u(1.05, 2.6)))
        # Stress opens chords *between* existing splits. Discard long gaps
        # instead of tracing an uninterrupted ring through empty glass.
        for left, right in zip(paths, paths[1:] + paths[:1]):
            for depth in (2, 4, 8):
                if min(len(left), len(right)) <= depth or self.random.random() > 0.6:
                    continue
                a, b = left[depth], right[depth]
                if (a[0] - b[0])**2 + (a[1] - b[1])**2 > 56**2:
                    continue
                mid = ((a[0] + b[0]) * 0.57 + u(-2.7, 2.7),
                       (a[1] + b[1]) * 0.57 + u(-2.7, 2.7))
                self.facet(a, mid, 0.91)
                self.facet(mid, b, 1.1)
        self.debris(0, 0, radius)
        for _ in range(10):
            a = direction + u(-1.1, 1.1)
            r = u(2.3, 16.0) * radius
            x, y = cos(a) * r, sin(a) * r
            self.debris(x, y, u(0.67, 1.85))
            for _ in range(self.random.randrange(1, 6)):
                tail = u(1.4, 11)
                origin = x + u(-1.7, 1.7), y + u(-1.7, 1.7)
                self.line(self.wear, origin, (origin[0] + tail * cos(a), origin[1] + tail * sin(a)),
                          u(0.27, 0.78), u(0.54, 0.95))
        layers = [p.resize((TILE, TILE), Image.Resampling.LANCZOS) for p in self.planes]
        return Image.merge("RGBA", layers)


def fractures():
    atlas = Image.new("RGBA", (2 * TILE,) * 2)
    for i, impact in enumerate(((0.41, 0.26, 8.7, 15), (3.64, 0.64, 5.4, 12),
                                (2.01, 0.77, 9.1, 23), (3.97, 0.44, 3.8, 8))):
        tile = Laminate(8681 + 101 * i).impact(*impact)
        atlas.paste(tile, (i % 2 * TILE, i // 2 * TILE))
    return atlas


if __name__ == "__main__":
    combustion().save(OUTPUT / "cabin_smoke_fire.png")
    fractures().save(OUTPUT / "canopy_damage_detail.png")
