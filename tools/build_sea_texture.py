"""Bake Thalassa's seamless sea_detail.png using NumPy and Pillow.

The RG gradients and A deposits are shared with other terrain shaders.
Keep their ranges centered when changing the spectrum or the foam field.
"""

from pathlib import Path

import numpy as np
from PIL import Image


def lattice(rng, x, y, width, height):
    table = rng.uniform(-1.0, 1.0, (height, width))
    u, v = (x * width) % width, (y * height) % height
    a, b = np.floor(u).astype(int), np.floor(v).astype(int)
    s, t = u - a, v - b
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    i, j = (a + 1) % width, (b + 1) % height
    low = table[b, a] * (1 - s) + table[b, i] * s
    high = table[j, a] * (1 - s) + table[j, i] * s
    return low * (1 - t) + high * t


def centered(field, scale):
    return (field - field.mean()) * (scale / field.std()) + 0.5


def slopes(rng, x, y):
    # Superpose groups of wind-driven ripples. Integer frequencies and
    # wrapped central differences keep slope and height periodic at the seam.
    tau = 2 * np.pi
    surface = np.zeros_like(x)
    for frequency in (4, 8, 15, 29, 59):
        bending = lattice(rng, x, y, 4, 5)
        for _ in range(9):
            kx = rng.integers(-frequency, frequency + 1)
            ky = rng.integers(frequency, 2 * frequency)
            phase = tau * (kx * x + ky * y + rng.random()) + bending * 1.32
            surface += np.sin(phase) / frequency**1.12
    dx = np.roll(surface, -1, 1) - np.roll(surface, 1, 1)
    dy = np.roll(surface, -1, 0) - np.roll(surface, 1, 0)
    return centered(dx, 0.114), centered(dy, 0.26)


def froth(rng, x, y, drift):
    # Bursting gas leaves clusters of bubbles, interrupted by stretched
    # dark openings in the wash. Avoid a connected Voronoi line network.
    u = x + 0.073 * drift + 0.011 * lattice(rng, x, y, 19, 28)
    v = y + 0.026 * lattice(rng, x, y, 7, 9) + 0.013 * drift
    veil = lattice(rng, u, v, 7, 14)
    trail = lattice(rng, u, v, 19, 38)
    clumps = lattice(rng, u, v, 65, 81)
    bubbles = lattice(rng, x, y, 178, 173)
    spray = lattice(rng, x, y, 364, 337)
    density = 0.47 * veil + 0.32 * trail + 0.21 * clumps
    patches = np.clip(0.41 + 1.66 * density, 0, 1)
    dissolved = 0.61 + 0.29 * clumps + 0.30 * bubbles + 0.26 * spray
    return patches * dissolved


def bake():
    size = 512
    y, x = (np.mgrid[:size, :size] + 0.5) / size
    rng = np.random.default_rng(64351)
    dx, dy = slopes(rng, x, y)
    warp = lattice(rng, x, y, 4, 4)
    drift = lattice(rng, x - warp * 0.062, y + warp * 0.10, 6, 7)
    foam = froth(rng, x, y, drift)
    # This channel carries both broad mineral deposition on land and
    # currents at sea. Let the water shader pick out the thinnest streaks.
    veins = lattice(rng, x + drift * 0.054, y + drift * 0.09, 4, 13)
    film = centered(0.58 * warp + 0.42 * drift + 0.31 * veins, 0.26)
    pixels = np.dstack((dx, dy, foam, film))
    path = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/sea_detail.png"
    Image.fromarray(np.uint8(np.clip(pixels, 0, 1) * 255)).save(path, optimize=True)


if __name__ == "__main__":
    bake()
