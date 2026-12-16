"""Periodic fields shared by the terrain swatches and packed material maps."""

import numpy as np


def grid(size):
    return (np.mgrid[:size, :size].astype(np.float32) + 0.5) / size


def smooth(lo, hi, values):
    t = np.clip((values - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(first, second, weight):
    return first + (second - first) * weight


def lattice(rng, x, y, nx, ny):
    """Signed, smoothly interpolated value noise. Both axes wrap after warping."""
    table = rng.uniform(-1, 1, (ny, nx)).astype(np.float32)
    s, t = (x * nx) % nx, (y * ny) % ny
    i, j = s.astype(np.int32), t.astype(np.int32)
    a, b = smooth(0, 1, s - i.astype(np.float32)), smooth(0, 1, t - j.astype(np.float32))
    return mix(
        mix(table[j % ny, i % nx], table[j % ny, (i + 1) % nx], a),
        mix(table[(j + 1) % ny, i % nx], table[(j + 1) % ny, (i + 1) % nx], a),
        b,
    )


def cells(rng, x, y, nx, ny):
    """Distances to the nearest nucleus, separation at a joint and per-cell grain."""
    sites = rng.uniform(0.08, 0.92, (ny, nx, 3)).astype(np.float32)
    s, t = (x * nx) % nx, (y * ny) % ny
    i, j = s.astype(np.int32), t.astype(np.int32)
    dx, dy = s - i.astype(np.float32), t - j.astype(np.float32)
    best = np.full_like(x, 8)
    second = best.copy()
    grain = np.zeros_like(x)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            site = sites[(j + b) % ny, (i + a) % nx]
            radius = np.hypot(a + site[:, :, 0] - dx, b + site[:, :, 1] - dy)
            grain = np.where(radius < best, site[:, :, 2], grain)
            second = np.minimum(second, np.maximum(best, radius))
            best = np.minimum(best, radius)
    return best, second - best, grain
