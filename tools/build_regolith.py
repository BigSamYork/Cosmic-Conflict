"""Bake periodic geological fields. R is albedo, G ore concentration, B height."""

from pathlib import Path

import numpy as np
from PIL import Image


SIZE = 1024


def noise(u, v, cells, rng):
    """Periodic value noise, with continuous first and second derivatives."""
    grid = rng.random((cells, cells))
    px, py = u * cells, v * cells
    ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
    fx, fy = px - ix, py - iy
    fx = fx**3 * (fx * (fx * 6 - 15) + 10)
    fy = fy**3 * (fy * (fy * 6 - 15) + 10)
    top = (
        grid[iy % cells, ix % cells] * (1 - fx)
        + grid[iy % cells, (ix + 1) % cells] * fx
    )
    bottom = (
        grid[(iy + 1) % cells, ix % cells] * (1 - fx)
        + grid[(iy + 1) % cells, (ix + 1) % cells] * fx
    )
    return top * (1 - fy) + bottom * fy


def fault_distance(u, v, cells, rng):
    """Difference of the two nearest distances to offset mineral grains."""
    sites = rng.uniform(0.07, 0.93, size=(cells, cells, 2))
    px, py = u * cells, v * cells
    ix, iy = np.floor(px).astype(int), np.floor(py).astype(int)
    first = second = np.full_like(u, 8.0)
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            offset = sites[(iy + j) % cells, (ix + i) % cells]
            dx = ix + i + offset[:, :, 0] - px
            dy = iy + j + offset[:, :, 1] - py
            distance = dx * dx + dy * dy
            second = np.minimum(second, np.maximum(first, distance))
            first = np.minimum(first, distance)
    return np.sqrt(second) - np.sqrt(first)


def impact_field(rng):
    """Local periodic stamps avoid an image-sized distance field per pit."""
    relief = np.zeros((SIZE, SIZE))
    for _ in range(317):
        cx, cy = rng.integers(0, SIZE, size=2)
        radius = 2.1 + 47 * rng.random() ** 4
        extent = int(np.ceil(radius * 1.65))
        y, x = np.mgrid[-extent : extent + 1, -extent : extent + 1]
        angle = np.arctan2(y, x)
        phase = rng.uniform(0, 2 * np.pi)
        arc = np.sin(3 * angle + phase) + 0.62 * np.sin(7 * angle - phase)
        r = np.hypot(x, y) / radius * (1 + 0.059 * arc)
        bowl = -0.31 * np.exp(-((r / 0.72) ** 3))
        crest = np.exp(-np.square((r - 1.0) / 0.18)) * (0.128 + 0.076 * arc)
        relief[(cy + y) % SIZE, (cx + x) % SIZE] += (
            (bowl + crest) * (0.56 + 0.44 * np.minimum(1.0, radius / 22.0))
        )
    return relief


def bake():
    rng = np.random.default_rng(82761)
    y, x = np.mgrid[:SIZE, :SIZE] / SIZE
    warp = noise(x, y, 5, rng)
    grain = noise(x, y, 180, rng)
    grit = rng.normal(0, 0.026, x.shape)
    u = x + 0.047 * warp + 0.004 * grain
    v = y - 0.040 * noise(x, y, 6, rng) + 0.008 * noise(x, y, 49, rng)
    bedding = noise(u, v, 12, rng)
    chips = noise(u, v, 47, rng)
    sediment = np.sin(2 * np.pi * (4 * u + 9 * v + 0.48 * warp + 0.19 * chips))
    # Mineral veins widen at junctions. Only portions of the crack network
    # carry a deposit, with sparse, disconnected weathered inclusions.
    gap = fault_distance(u, v, 9, rng)
    faults = np.exp(-np.square(gap / (0.023 + 0.16 * chips)))
    ore = faults * np.clip(2.8 * bedding - 0.61, 0.0, 1.0)
    nodules = np.clip((chips + 0.43 * grain + 0.36 * warp - 1.16) * 3.4, 0, 1)
    veins = np.maximum(ore, nodules) * (0.72 + 0.28 * grain)
    depth = impact_field(rng)
    breccia = 0.28 * (bedding - 0.5) + 0.22 * (chips - 0.5) + 0.15 * (grain - 0.5)
    height = 0.5 + depth + breccia + grit - 0.17 * faults + 0.043 * sediment
    albedo = 0.52 + 0.75 * depth + breccia + grit + 0.056 * sediment - 0.08 * faults
    data = np.stack((albedo, veins, height), axis=-1)
    output = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/regolith.png"
    Image.fromarray(np.uint8(np.clip(data, 0, 1) * 255)).save(output, optimize=True)


if __name__ == "__main__":
    bake()
