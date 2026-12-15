"""Bake a seamless relief, pigment and pocket mask for the marsh serpent."""

from pathlib import Path

import numpy as np
from PIL import Image


def bake():
    rng = np.random.default_rng(8625)
    rows, columns = 10, 13
    size = 512
    v, u = np.mgrid[:size, :size] / size
    # Stagger and warp the scales so the neck has imbricated rows, not a grid.
    x = u * columns + 0.21 * np.sin(2 * np.pi * (u + v * 2))
    y = v * rows + 0.23 * np.sin(2 * np.pi * (3 * u - v))
    x += 0.055 * np.sin(2 * np.pi * (8 * u + 3 * v))
    y += 0.036 * np.sin(2 * np.pi * (7 * v - 4 * u))
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    seeds = rng.uniform(-0.21, 0.21, (rows, columns, 2))
    pigment_table = rng.uniform(0.14, 0.94, (rows, columns))
    first = np.full_like(x, 8.0)
    second = first.copy()
    pigment = np.zeros_like(x)
    along, across = np.zeros_like(x), np.zeros_like(x)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            col, row = (ix + i) % columns, (iy + j) % rows
            sites = seeds[row, col]
            dx = x - (ix + i + 0.28 + (row % 2) * 0.50 + sites[..., 0])
            dy = y - (iy + j + 0.49 + sites[..., 1])
            distance = (dx + 0.12 * dy) ** 2 + dy * dy * 1.12
            closer = distance < first
            pigment = np.where(closer, pigment_table[row, col], pigment)
            along, across = np.where(closer, dy, along), np.where(closer, dx, across)
            second = np.minimum(second, np.maximum(first, distance))
            first = np.minimum(first, distance)
    edge = np.sqrt(second) - np.sqrt(first)
    shoulder = np.clip(edge * 6.7, 0, 1)
    shoulder = shoulder * shoulder * (3 - 2 * shoulder)
    # Each scale rolls down toward its free edge. A low keel, irregular
    # growth striae and pitting survive the close pass over the snout.
    grain = np.zeros_like(x)
    for frequency in (28, 55, 131, 217):
        for _ in range(5):
            a, b = rng.integers(-frequency, frequency + 1, 2)
            grain += np.sin(2 * np.pi * (a * u + b * v + rng.uniform()))
    grain *= 0.026
    ridge = across - 0.085 * np.sin(3.0 * along + pigment * 6.0) + 0.15 * grain
    keel = np.exp(-(ridge**2) * 20) * np.clip(0.6 - along, 0, 1)
    growth = np.cos(np.sqrt(first) * 48 - along * 19 + 3.1 * grain)
    relief = 0.09 + shoulder * (
        0.49 - 0.19 * along + 0.17 * keel + 0.11 * pigment + 0.024 * growth + 0.44 * grain
    )
    pocket = np.exp(-edge * (13 + 4.5 * pigment)) * (0.78 - 0.29 * along)
    pigment = 0.055 + 0.79 * pigment + 0.16 * keel + 0.65 * grain - 0.12 * pocket
    channels = np.clip(np.dstack((relief, pigment, pocket)), 0.0, 1.0)
    output = np.uint8(np.rint(channels * 255))
    path = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/burrow_serpent_scales.png"
    Image.fromarray(output).save(path, optimize=True)


if __name__ == "__main__":
    bake()
