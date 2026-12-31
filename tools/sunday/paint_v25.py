"""Generate high-resolution (2048x1536, 512px/tile) photorealistic PBR atlas for Voyager #25 Apex-7.

Produces:
  tools/sunday/textures/v25_albedo.png  (sRGB base color with micro-AO)
  tools/sunday/textures/v25_normal.png  (OpenGL tangent-space normal map)
  tools/sunday/textures/v25_orm.png     (R=AO, G=Roughness, B=Metallic)

Atlas layout (Blender bottom-to-top before PNG flip, matching build_voyager_local.py):
  Row 0 (bottom of PNG): 0=Dark carbon-graphite, 1=Hero slate-graphite plate, 2=Brushed titanium, 3=Wet octopus dorsal skin
  Row 1 (middle of PNG): 4=Cyan emissive trim,   5=Machined gunmetal steel,   6=Ribbed ballistic undersuit, 7=Copper-amber accent
  Row 2 (top of PNG):    8=Pale keratin beak,    9=Glossy obsidian glass/beak,10=Wet plum sucker bed,       11=Pale cream sucker cups
"""
from math import cos, pi, sin
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16)):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    tot = 0.0
    for freq in octaves:
        for _ in range(3):
            kx = int(rng.integers(1, max(2, freq)))
            ky = int(rng.integers(0, max(2, freq)))
            if rng.random() < 0.5:
                kx, ky = ky, kx
            if kx == 0 and ky == 0:
                kx = 1
            phase = rng.uniform(-pi, pi)
            acc += amp * np.sin(2.0 * pi * (kx * x + ky * y) + phase)
            tot += amp
        amp *= 0.55
    return acc / max(tot, 1e-6)


def _blur_wrap(arr, sigma):
    pad = max(4, int(sigma * 3.0 + 1))
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _scratches(rng, n, count=42, len_range=(0.03, 0.14), w_range=(0.45, 0.95)):
    y, x = np.mgrid[0:n, 0:n]
    acc = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        length = rng.uniform(n * len_range[0], n * len_range[1])
        width = rng.uniform(w_range[0], w_range[1])
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.25, 0.85)
    return np.clip(acc, 0.0, 1.0)


def _spots(rng, n, count=90, r_range=(4.0, 18.0)):
    y, x = np.mgrid[0:n, 0:n]
    acc = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        su, sv = rng.uniform(0, n, 2)
        rad = rng.uniform(r_range[0], r_range[1])
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        ell = rng.uniform(0.7, 1.4)
        acc += np.exp(-((du / rad) ** 2 + (dv / (rad * ell)) ** 2)) * rng.uniform(0.35, 1.0)
    return np.clip(acc, 0.0, 1.0)


def _height_to_normal(height, strength=2.6):
    # Axis 0 is bottom-to-top before final PNG flip; matches voyager_pbr._height_to_normal.
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_tile(tile_id, n=TILE):
    rng = np.random.default_rng(25000 + tile_id * 197 + 13)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.9)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.45)

    # Directional brushed metal streaks (tileable horizontally)
    streak_1d = _blur_wrap(rng.normal(0.0, 1.0, (n, 8)), 0.8)[:, 0:1]
    brush_h = np.repeat(streak_1d, n, axis=1) * 0.65 + np.sin(2.0 * pi * (v * 140.0 + 0.12 * macro)) * 0.35

    if tile_id == 0:
        # Dark anodized carbon-graphite sub-armor (balanced satin metallic for rich cantina read)
        base = _rgb("3a4654")
        twill = np.sin(2.0 * pi * (u * 64.0 + v * 64.0)) * np.cos(2.0 * pi * (u * 64.0 - v * 64.0))
        scr = _scratches(rng, n, 36, (0.03, 0.13), (0.45, 0.9))
        patina = np.clip(-macro * 0.45 + 0.22 * med, 0.0, 1.0)
        height = 0.52 + 0.06 * macro + 0.05 * brush_h + 0.055 * twill - 0.11 * scr + 0.018 * fine
        ao = np.clip(0.95 - 0.14 * patina - 0.06 * scr + 0.03 * twill, 0.70, 1.0)
        tone = 0.97 + 0.08 * macro + 0.04 * brush_h + 0.03 * twill
        color = np.clip(base * tone[..., None] * ao[..., None] + scr[..., None] * np.array([0.075, 0.085, 0.10]), 0.0, 1.0)
        rough = np.clip(0.42 + 0.09 * patina - 0.10 * scr + 0.025 * fine, 0.26, 0.58)
        metal = np.clip(0.46 - 0.08 * patina + 0.14 * scr, 0.30, 0.68)
        nstr = 2.5

    elif tile_id == 1:
        # Hero machined slate-graphite exo-armor plates (satin aerospace titanium-graphite matching 25.jpg)
        base = _rgb("677786")
        scr = _scratches(rng, n, 44, (0.03, 0.14), (0.45, 0.95))
        patina = np.clip(-macro * 0.45 + 0.22 * med, 0.0, 1.0)
        height = 0.54 + 0.06 * macro + 0.065 * brush_h - 0.12 * scr + 0.018 * fine
        ao = np.clip(0.96 - 0.11 * patina - 0.05 * scr, 0.74, 1.0)
        tone = 0.98 + 0.08 * macro + 0.055 * brush_h
        color = np.clip(base * tone[..., None] * ao[..., None]
                        + scr[..., None] * np.array([0.095, 0.105, 0.12]), 0.0, 1.0)
        rough = np.clip(0.36 + 0.09 * patina - 0.10 * scr + 0.02 * fine, 0.22, 0.52)
        metal = np.clip(0.54 - 0.08 * patina + 0.14 * scr, 0.38, 0.74)
        nstr = 2.4

    elif tile_id == 2:
        # High-contrast brushed titanium-silver alloy (glove armor, knuckle plates, pivot hubs)
        base = _rgb("b4c5d4")
        scr = _scratches(rng, n, 30, (0.03, 0.12), (0.45, 0.85))
        patina = np.clip(-macro * 0.35 + 0.18 * med, 0.0, 1.0)
        height = 0.52 + 0.04 * macro + 0.065 * brush_h - 0.09 * scr + 0.014 * fine
        ao = np.clip(0.97 - 0.08 * patina - 0.04 * scr, 0.80, 1.0)
        tone = 0.99 + 0.05 * macro + 0.05 * brush_h + 0.04 * scr
        color = np.clip(base * tone[..., None] * ao[..., None] + scr[..., None] * 0.05, 0.0, 1.0)
        rough = np.clip(0.26 + 0.08 * patina - 0.07 * scr + 0.015 * fine, 0.16, 0.40)
        metal = np.clip(0.72 - 0.06 * patina + 0.08 * scr, 0.58, 0.86)
        nstr = 2.1

    elif tile_id == 3:
        # Wet glistening cephalopod dorsal skin: mottled coral-russet + deep violet-slate chromatophore spots + dermal pores
        coral = _rgb("b45242")
        slate = _rgb("422c42")
        hi_coral = _rgb("e28568")
        dark_dots = _spots(rng, n, 110, (5.0, 19.0))
        bright_dots = _spots(rng, n, 85, (3.5, 11.0))
        pores = _tile_noise(rng, n, (24, 48, 76))
        papillae = np.clip(_blur_wrap(np.maximum(0.0, rng.normal(0.0, 1.0, (n, n)) - 1.4), 2.0) * 3.0, 0.0, 1.0)
        slate_w = np.clip(0.45 * dark_dots + 0.35 * np.maximum(0.0, -macro), 0.0, 0.72)
        hi_w = np.clip(0.42 * bright_dots + 0.32 * papillae, 0.0, 0.62)
        color = coral * (1.0 - slate_w[..., None]) + slate * slate_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + hi_coral * hi_w[..., None]
        height = 0.5 + 0.11 * macro + 0.09 * pores + 0.22 * papillae + 0.08 * bright_dots + 0.025 * micro
        ao = np.clip(0.92 + 0.07 * macro - 0.09 * np.maximum(0.0, -pores) + 0.05 * papillae, 0.74, 1.0)
        color = np.clip(color * (0.96 + 0.08 * macro + 0.04 * pores)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.17 + 0.06 * np.abs(pores) - 0.05 * papillae + 0.025 * med, 0.10, 0.29)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.8

    elif tile_id == 4:
        # Luminous cyan optical trim (paired with Pilot light emissive material)
        base = _rgb("6ee6f6")
        height = 0.5 + 0.015 * med
        ao = np.ones((n, n), dtype=np.float64)
        color = np.clip(base * (0.98 + 0.04 * med)[..., None], 0.0, 1.0)
        rough = np.full((n, n), 0.14, dtype=np.float64)
        metal = np.full((n, n), 0.05, dtype=np.float64)
        nstr = 0.4

    elif tile_id == 5:
        # Machined gunmetal steel (helmet bezel, mechanical joints, armor trims)
        base = _rgb("728291")
        scr = _scratches(rng, n, 38, (0.03, 0.13), (0.45, 0.9))
        patina = np.clip(-macro * 0.45 + 0.22 * med, 0.0, 1.0)
        height = 0.52 + 0.05 * macro + 0.065 * brush_h - 0.11 * scr + 0.016 * fine
        ao = np.clip(0.95 - 0.13 * patina - 0.05 * scr, 0.70, 1.0)
        tone = 0.97 + 0.07 * macro + 0.05 * brush_h
        color = np.clip(base * tone[..., None] * ao[..., None] + scr[..., None] * 0.075, 0.0, 1.0)
        rough = np.clip(0.26 + 0.11 * patina - 0.09 * scr + 0.02 * fine, 0.14, 0.46)
        metal = np.clip(0.86 - 0.09 * patina + 0.08 * scr, 0.68, 0.96)
        nstr = 2.4

    elif tile_id == 6:
        # Ribbed dark ballistic undersuit (tactical corrugated ribs + micro hex/diamond ripstop)
        base = _rgb("181d27")
        rib = np.sin(2.0 * pi * v * 28.0)
        rib_sharp = np.sign(rib) * (np.abs(rib) ** 0.72)
        ripstop = np.sin(2.0 * pi * (u * 72.0 + v * 72.0)) * np.sin(2.0 * pi * (u * 72.0 - v * 72.0))
        height = 0.5 + 0.24 * rib_sharp + 0.07 * ripstop + 0.05 * macro + 0.02 * fine
        ao = np.clip(0.84 + 0.16 * rib_sharp + 0.04 * ripstop, 0.54, 1.0)
        tone = 0.96 + 0.14 * rib_sharp + 0.05 * ripstop + 0.05 * macro
        color = np.clip(base * tone[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.78 - 0.08 * rib_sharp + 0.06 * med + 0.02 * fine, 0.62, 0.92)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 3.4

    elif tile_id == 7:
        # Anodized copper-amber tactical accent (collar & sub-knee status nodes from 25.jpg)
        base = _rgb("cf7042")
        scr = _scratches(rng, n, 24, (0.03, 0.10), (0.45, 0.8))
        patina = np.clip(-macro * 0.38 + 0.18 * med, 0.0, 1.0)
        height = 0.52 + 0.04 * macro + 0.05 * brush_h - 0.08 * scr + 0.014 * fine
        ao = np.clip(0.95 - 0.10 * patina, 0.76, 1.0)
        tone = 0.98 + 0.06 * macro + 0.04 * brush_h
        color = np.clip(base * tone[..., None] * ao[..., None] + scr[..., None] * np.array([0.09, 0.06, 0.03]), 0.0, 1.0)
        rough = np.clip(0.28 + 0.09 * patina - 0.07 * scr, 0.15, 0.45)
        metal = np.clip(0.84 - 0.08 * patina + 0.06 * scr, 0.66, 0.94)
        nstr = 1.9

    elif tile_id == 8:
        # Striated pale keratin beak cutting edge (organic layered horn/chitin)
        base = _rgb("ebd3a8")
        amber = _rgb("b3814e")
        growth = np.sin(2.0 * pi * (v * 9.0 + 0.55 * macro + 0.25 * med)) * 0.55
        fiber = np.sin(2.0 * pi * (u * 38.0 + 0.45 * med)) * 0.18
        band = np.clip(0.32 + 0.30 * growth + 0.35 * macro, 0.0, 1.0)
        height = 0.5 + 0.10 * growth + 0.04 * fiber + 0.06 * macro + 0.015 * fine
        ao = np.clip(0.93 + 0.07 * growth, 0.78, 1.0)
        color = base * (1.0 - 0.26 * band[..., None]) + amber * (0.26 * band[..., None])
        color = np.clip(color * (0.97 + 0.05 * growth + 0.025 * fiber)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.25 + 0.07 * np.abs(growth) + 0.025 * fine, 0.15, 0.38)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 1.7

    elif tile_id == 9:
        # Glossy obsidian optical visor glass & hardened dark chitin beak shell
        base = _rgb("0b111d")
        tint = np.array([0.025, 0.055, 0.085])
        sheen = np.clip(macro * 0.5 + 0.5, 0.0, 1.0)
        height = 0.5 + 0.012 * macro + 0.008 * med
        ao = np.ones((n, n), dtype=np.float64)
        color = np.clip(base * (0.95 + 0.08 * macro)[..., None] + sheen[..., None] * tint * 0.5, 0.0, 1.0)
        rough = np.clip(0.065 + 0.025 * np.abs(macro), 0.045, 0.11)
        metal = np.full((n, n), 0.24, dtype=np.float64)
        nstr = 0.35

    elif tile_id == 10:
        # Wet deep plum-burgundy ventral sucker bed (moist organic cephalopod tissue)
        plum = _rgb("6b2640")
        dark_wine = _rgb("3a1224")
        warm_rose = _rgb("9c475f")
        mottle = _spots(rng, n, 70, (8.0, 26.0))
        pores = _tile_noise(rng, n, (20, 40, 68))
        folds = np.sin(2.0 * pi * (v * 11.0 + 0.7 * macro + 0.3 * med)) * 0.35
        w_dark = np.clip(-macro * 0.42 - 0.18 * folds, 0.0, 0.52)
        w_rose = np.clip(0.35 * mottle + 0.22 * macro + 0.14 * folds, 0.0, 0.46)
        color = plum * (1.0 - w_dark[..., None]) + dark_wine * w_dark[..., None]
        color = color * (1.0 - w_rose[..., None]) + warm_rose * w_rose[..., None]
        height = 0.5 + 0.08 * folds + 0.09 * pores + 0.10 * macro + 0.02 * micro
        ao = np.clip(0.90 + 0.07 * folds + 0.05 * macro, 0.72, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.18 + 0.06 * np.abs(pores) + 0.025 * med, 0.11, 0.30)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.4

    else:  # tile_id == 11
        # Wet pale cream-coral sculpted sucker cups (organic fleshy shading: rose inside cup, cream lip)
        cream = _rgb("f6c8a8")
        rose = _rgb("b96254")
        inner_cup = _rgb("7e2e3d")
        pores = _tile_noise(rng, n, (18, 36, 60))
        # Sucker rings map V from base (0.0) -> outer rim (0.45..0.65) -> recessed cup interior (0.85..1.0)
        cup_depth = np.clip((v - 0.72) / 0.28, 0.0, 1.0) ** 1.4
        base_shade = np.clip((0.25 - v) / 0.25, 0.0, 1.0) ** 1.3
        w_rose = np.clip(0.22 + 0.40 * base_shade + 0.16 * macro + 0.08 * med, 0.0, 0.65)
        color = cream * (1.0 - w_rose[..., None]) + rose * w_rose[..., None]
        color = color * (1.0 - 0.68 * cup_depth[..., None]) + inner_cup * (0.68 * cup_depth[..., None])
        height = 0.5 + 0.07 * pores + 0.06 * macro + 0.02 * micro
        ao = np.clip(0.95 - 0.24 * cup_depth - 0.10 * base_shade + 0.04 * pores, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.20 + 0.06 * np.abs(pores) + 0.03 * med, 0.13, 0.32)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 1.9

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    # Stack rows 0..3, 4..7, 8..11 bottom-to-top then flip vertically for PNG (top-to-bottom),
    # matching build_voyager_local._pil_from_float_rgba identically.
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a_tiles, o_tiles, n_tiles = [], [], []
    for tid in range(12):
        a, o, nm = _make_tile(tid, TILE)
        a_tiles.append(a)
        o_tiles.append(o)
        n_tiles.append(nm)
    p_alb = OUT_DIR / "v25_albedo.png"
    p_orm = OUT_DIR / "v25_orm.png"
    p_nrm = OUT_DIR / "v25_normal.png"
    _save_atlas(a_tiles, p_alb)
    _save_atlas(o_tiles, p_orm)
    _save_atlas(n_tiles, p_nrm)
    for p in (p_alb, p_orm, p_nrm):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
