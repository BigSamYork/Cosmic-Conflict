"""Bake the Astra supply crate's seamless timber, chipped-paint steel and stencil decal maps.

Outputs (current_dev/assets/textures/):
  supply_crate_wood_albedo.png / _normal.png / _rough.png  - 2048 px = 4 m x 4 m of 0.25 m boards
  supply_crate_steel_albedo.png / _normal.png / _orm.png   - chipped safety-orange paint over steel
  supply_crate_stencil.png                                - RGBA spray-stencilled markings
All tiling maps are periodic so the triplanar crate material shows no seams.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = Path(__file__).resolve().parents[1] / "current_dev" / "assets" / "textures"
SIZE = 2048
BOARD = 128  # px per 0.25 m board
RNG = np.random.default_rng(26)


def lattice(x, y, cells_x, cells_y, seed):
    """Periodic smooth value noise on [0,1)^2 sampled at x, y."""
    table = np.random.default_rng(seed).uniform(-1.0, 1.0, (cells_y, cells_x))
    u, v = (x * cells_x) % cells_x, (y * cells_y) % cells_y
    a, b = np.floor(u).astype(int), np.floor(v).astype(int)
    s, t = u - a, v - b
    s, t = s * s * (3 - 2 * s), t * t * (3 - 2 * t)
    i, j = (a + 1) % cells_x, (b + 1) % cells_y
    low = table[b, a] * (1 - s) + table[b, i] * s
    high = table[j, a] * (1 - s) + table[j, i] * s
    return low * (1 - t) + high * t


def fbm(x, y, base_x, base_y, octaves, seed, gain=0.5):
    total = np.zeros_like(x)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        total += amp * lattice(x, y, base_x << o, base_y << o, seed + o * 17)
        norm += amp
        amp *= gain
    return total / norm


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    n = np.dstack((-dx * strength, dy * strength, np.ones_like(h)))
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return ((n * 0.5 + 0.5) * 255).astype(np.uint8)


def save(arr, name, mode="RGB"):
    Image.fromarray(arr, mode).save(OUT / name, optimize=True)


def bake_wood():
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    u, v = xx / SIZE, yy / SIZE
    board = (yy // BOARD).astype(int)
    local_v = (yy % BOARD) / BOARD
    count = SIZE // BOARD

    # Per-board weathered pine palette, grain phase and butt joints along the board.
    palette = np.array([[176, 132, 86], [158, 116, 74], [189, 147, 98], [143, 106, 70], [168, 128, 88], [150, 118, 84]], float)
    tones = palette[RNG.integers(0, len(palette), count)] * RNG.uniform(0.86, 1.08, (count, 1))
    phase = RNG.uniform(0, 50, count)
    freq = RNG.uniform(16.0, 30.0, count)
    joints = RNG.uniform(0.05, 0.95, count)
    base = tones[board]

    warp = fbm(u, v, 4, 8, 4, 3) * 0.9 + fbm(u, v, 2, 16, 3, 11) * 0.35
    fiber = fbm(u, v, 64, 512, 2, 21)
    # Knots: radial ring distortion with dark heart wood.
    knot_field = np.zeros_like(u)
    knot_dark = np.zeros_like(u)
    for b in range(count):
        for _ in range(RNG.integers(0, 3)):
            ku, kv = RNG.uniform(0, 1), (b + RNG.uniform(0.3, 0.7)) / count
            du = (u - ku + 0.5) % 1.0 - 0.5
            dv = v - kv
            r = np.sqrt((du * 9.0) ** 2 + (dv * 26.0) ** 2) * 1.0
            knot_field += np.exp(-r * 5.0) * 4.0
            knot_dark += np.clip(1.0 - r * 2.6, 0, 1)
    rings = np.sin((local_v * freq[board] + warp * 6.0 + phase[board] + knot_field) * np.pi)
    # Thin dark latewood lines over soft earlywood, plus long fine fibre streaks.
    latewood = (1.0 - np.abs(rings)) ** 7
    fine = fbm(u, v, 128, 1024, 2, 29)
    grain = 0.55 * latewood + 0.15 * (0.5 + 0.5 * rings)
    shade = 1.0 - 0.30 * latewood - 0.05 * rings - 0.09 * fiber - 0.06 * fine - 0.45 * np.clip(knot_dark, 0, 1)

    grime = fbm(u, v, 3, 3, 5, 41) * 0.5 + 0.5
    weather = 0.82 + 0.18 * grime
    grey = 0.35 * np.clip(fbm(u, v, 6, 6, 4, 57) * 0.5 + 0.5, 0, 1) ** 2
    albedo = base * shade[..., None] * weather[..., None]
    albedo = albedo * (1 - grey[..., None]) + np.array([128, 122, 112]) * grey[..., None]

    # Board gaps, end-grain butt joints and nail pairs over the hidden battens.
    groove = np.clip(1.0 - np.minimum(local_v, 1.0 - local_v) * BOARD / 3.2, 0, 1)
    ju = np.abs((u - joints[board] + 0.5) % 1.0 - 0.5) * SIZE
    joint = np.clip(1.0 - ju / 2.2, 0, 1)
    nails = np.zeros_like(u)
    for nu in (0.06, 0.31, 0.56, 0.81):
        for nv in (0.22, 0.78):
            du = ((u - nu + 0.5) % 1.0 - 0.5) * SIZE
            dv = (local_v - nv) * BOARD
            nails = np.maximum(nails, np.clip(1.0 - np.sqrt(du * du + dv * dv) / 5.5, 0, 1))
    cut = np.maximum(groove, joint)
    albedo *= (1.0 - 0.78 * cut)[..., None]
    rust = np.array([92, 70, 54])
    albedo = albedo * (1 - nails[..., None]) + rust * nails[..., None]
    save(np.clip(albedo, 0, 255).astype(np.uint8), "supply_crate_wood_albedo.png")

    height = 0.55 * grain + 0.25 * fiber - 2.4 * cut + 0.8 * nails + 0.4 * knot_field / 4.0
    save(normal_from_height(height, 2.2), "supply_crate_wood_normal.png")
    rough = 0.80 + 0.12 * grime - 0.05 * grain + 0.10 * cut - 0.45 * nails
    save((np.clip(rough, 0, 1) * 255).astype(np.uint8), "supply_crate_wood_rough.png", "L")


def bake_steel():
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float64)
    u, v = xx / n, yy / n
    chip_field = fbm(u, v, 8, 8, 5, 77) + 0.35 * fbm(u, v, 32, 32, 3, 91)
    chips = np.clip((chip_field - 0.34) * 9.0, 0, 1)
    scuff = np.clip(fbm(u, v, 2, 48, 3, 99) * 0.5 + 0.5, 0, 1)
    paint = np.array([196, 128, 40]) * (0.88 + 0.12 * scuff[..., None]) * (0.92 + 0.08 * fbm(u, v, 16, 16, 3, 5)[..., None])
    metal = np.array([118, 122, 124]) * (0.85 + 0.15 * fbm(u, v, 64, 8, 3, 13)[..., None])
    streak = np.clip(fbm(u, v, 24, 2, 3, 31) * 0.5 + 0.5, 0, 1) ** 3 * (1 - chips)
    albedo = paint * (1 - chips[..., None]) + metal * chips[..., None]
    albedo = albedo * (1 - 0.35 * streak[..., None]) + np.array([96, 58, 34]) * 0.35 * streak[..., None]
    save(np.clip(albedo, 0, 255).astype(np.uint8), "supply_crate_steel_albedo.png")
    height = -0.9 * chips + 0.2 * fbm(u, v, 48, 48, 3, 7)
    save(normal_from_height(height, 3.0), "supply_crate_steel_normal.png")
    ao = np.ones_like(u)
    rough = 0.52 + 0.18 * scuff - 0.2 * chips + 0.2 * streak
    metallic = chips * 0.9
    orm = np.dstack((ao, np.clip(rough, 0, 1), metallic))
    save((orm * 255).astype(np.uint8), "supply_crate_steel_orm.png")


def bake_stencil():
    w, h = 2048, 1024
    img = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(r"C:\Windows\Fonts\STENCIL.TTF", 210)
    mid = ImageFont.truetype(r"C:\Windows\Fonts\STENCIL.TTF", 96)
    small = ImageFont.truetype(r"C:\Windows\Fonts\STENCIL.TTF", 66)
    d.text((70, 60), "ASTRA LOGISTICS", font=big, fill=255)
    d.text((80, 330), "ESC-7 HULL KIT  //  REPAIR BAY P-3", font=mid, fill=255)
    d.text((80, 470), "CRANE LIFT ONLY  -  DO NOT STACK", font=small, fill=255)
    d.text((80, 570), "GROSS 41 800 KG    TARE 6 200 KG", font=small, fill=255)
    # "This way up" arrows and a lifting-point chevron band.
    for ax in (1650, 1840):
        d.polygon([(ax, 520), (ax + 70, 640), (ax + 28, 640), (ax + 28, 780), (ax - 28, 780), (ax - 28, 640), (ax - 70, 640)], fill=255)
    for k in range(14):
        x0 = 60 + k * 140
        d.polygon([(x0, 880), (x0 + 70, 880), (x0 + 140, 990), (x0 + 70, 990)], fill=255)
    alpha = np.asarray(img, np.float64) / 255.0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    u, v = xx / w, yy / h
    spray = np.clip(fbm(u, v, 64, 32, 3, 123) * 0.5 + 0.62, 0, 1)
    wear = np.clip((fbm(u, v, 12, 6, 4, 321) + 0.55) * 1.6, 0, 1)
    soft = np.asarray(img.filter(ImageFilter.GaussianBlur(1.6)), np.float64) / 255.0
    a = np.clip(soft * spray * wear, 0, 1) * 0.92
    rgb = np.zeros((h, w, 3))
    rgb[...] = (24, 26, 28)
    band = yy > 860
    rgb[band] = (210, 168, 46)
    out = np.dstack((rgb, a * 255)).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(OUT / "supply_crate_stencil.png", optimize=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    bake_wood()
    bake_steel()
    bake_stencil()
    print("baked supply crate textures into", OUT)
