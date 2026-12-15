"""Bake repeatable scalar fields for clouds, ion flow and the orbital weather layer."""

from pathlib import Path

import numpy as np
from PIL import Image


def normalized(field):
    return (field - field.mean()) / max(field.std(), 1e-7)


def periodic_sample(source, u, v):
    """Bilinear lookup on a torus. The distorted coordinates can cross either edge."""
    h, w = source.shape
    x = u * w
    y = v * h
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    a, b = x - i, y - j
    lo, hi = i % w, (i + 1) % w
    row, nxt = j % h, (j + 1) % h
    return ((1 - a) * source[row, lo] + a * source[row, hi]) * (1 - b) + (
        (1 - a) * source[nxt, lo] + a * source[nxt, hi]
    ) * b


def cumulus(u, v, cells, rng):
    """Top envelope of rounded lobes with periodic neighbours."""
    px, py = u * 2 * cells, v * cells
    ix, iy = np.floor(px).astype(np.int32), np.floor(py).astype(np.int32)
    px, py = px - ix, py - iy
    centers = rng.uniform(0.12, 0.88, (cells, 2 * cells, 3)).astype(np.float32)
    peaks = np.zeros_like(u) - 1.0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            p = centers[(iy + dy) % cells, (ix + dx) % (2 * cells)]
            distance = (px - dx - p[:, :, 0]) ** 2 + (py - dy - p[:, :, 1]) ** 2
            dome = 0.42 * p[:, :, 2] - np.sqrt(0.046 + distance)
            np.maximum(peaks, dome, out=peaks)
    return normalized(peaks)


def build():
    w, h = 2048, 1024
    y, x = np.mgrid[:h, :w].astype(np.float32)
    x, y = x / w, y / h
    rng = np.random.default_rng(745103)
    kx = np.fft.rfftfreq(w)[None, :] * h
    ky = np.fft.fftfreq(h)[:, None] * h

    def field(scale, slope, stretch=1.0):
        # Spectral synthesis avoids the lattice visible on prolonged orbital passes.
        r2 = kx * kx + ky * ky * stretch * stretch
        spectrum = (r2 + scale**2) ** (-0.5 * slope)
        noise = np.fft.rfft2(rng.standard_normal((h, w)))
        return normalized(np.fft.irfft2(noise * spectrum)).astype(np.float32)

    # Advect the cloud layer in a slowly curling velocity field, with smaller
    # scale eddies on top. All displacements repeat over the full atlas.
    stream = field(2.6, 3.17)
    dx = normalized(np.roll(stream, 9, axis=0) - np.roll(stream, -9, axis=0))
    dy = normalized(np.roll(stream, -9, axis=1) - np.roll(stream, 9, axis=1))
    u = x + 0.019 * dx + 0.0032 * field(16, 2.04)
    v = y + 0.037 * dy + 0.0064 * field(16, 2.04)
    fine = field(68, 1.38)
    banks = periodic_sample(field(3.5, 1.68), u, v)
    density = 0.5 + 0.178 * normalized(banks + 0.135 * fine)
    # Independent signed turbulence feeds the thin fronts, dust and plasma.
    flow = periodic_sample(field(8, 1.49, 0.52), u + banks * 0.014, v)
    filaments = np.exp(-1.35 * np.abs(flow))
    # Aurora curtains keep long vertical streaks while preserving variation
    # along the field. This channel also supplies high frequency cloud detail.
    folds = periodic_sample(field(25, 1.48, 5), x + 0.012 * banks, y)
    curtains = 0.5 + 0.155 * normalized(folds + 0.38 * fine)
    # Rounded lobes are independent of the curled orbital gas. Project their
    # height field at two different altitudes in the ground sky shader.
    u = x + 0.010 * field(3.48, 2.27) + 0.0012 * field(42, 1.67)
    v = y + 0.020 * field(3.48, 2.27) + 0.0024 * field(42, 1.67)
    vapour = field(4, 1.75) + 0.37 * field(32, 1.46) + 0.089 * fine
    for cells, weight in [(12, 0.39), (29, 0.24), (81, 0.11)]:
        vapour += cumulus(u, v, cells, rng) * weight
    cumuli = np.clip(0.5 + 0.159 * normalized(vapour), 0.008, 1.0)
    pixels = np.stack((density, filaments, curtains, cumuli), axis=-1)
    out = Path(__file__).resolve().parents[1] / "current_dev/assets/ground/sector_sky.png"
    Image.fromarray(np.uint8(np.clip(pixels, 0, 1) * 255)).save(out)


if __name__ == "__main__":
    build()
