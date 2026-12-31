"""Generate high-resolution (2048x1536, 512px/tile) photorealistic PBR atlas for Voyager #45 Captain Peregrine.

Produces:
  tools/sunday/textures/v45_albedo.png  (sRGB base color with micro-AO)
  tools/sunday/textures/v45_normal.png  (OpenGL tangent-space normal map)
  tools/sunday/textures/v45_orm.png     (R=AO, G=Roughness, B=Metallic)

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG): 0=Ivory flight-suit canvas, 1=Cream-ochre falcon plumage, 2=Aged aviator brass,   3=Slate-brown barred falcon feathers
  Row 1 (middle of PNG): 4=Twin-sun cyan optical,    5=Brushed slate-steel armor,  6=Dark charcoal trim,   7=Weathered saddle-brown leather
  Row 2 (top of PNG):    8=Striated keratin beak,    9=Tinted optical glass,       10=Avian tarsus scales, 11=Weathered rust-ochre aviator scarf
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


def _scratches(rng, n, count=38, len_range=(0.03, 0.14), w_range=(0.45, 0.95)):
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
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.28, 0.88)
    return np.clip(acc, 0.0, 1.0)


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _feather_field(u, v, cols, rows, macro, med):
    """Build silky, fine directional falcon plumage barbules with subtle overlapping feather vanes.

    Designed so it reads photorealistically BOTH on broad feathered forms (cranium, neck, shins)
    AND on individual sculpted 3D crest, bracer, and tail feathers (no cobblestone/shingle tiling!).
    """
    u_w = u + 0.018 * macro + 0.008 * med
    v_w = v + 0.022 * macro + 0.010 * med

    # Fine silky longitudinal & diagonal feather barbules (continuous across the tile)
    barb_l = np.sin(2.0 * pi * (u_w * 78.0 - v_w * 14.0 + 0.25 * med))
    barb_r = np.sin(2.0 * pi * (u_w * 78.0 + v_w * 14.0 - 0.25 * med))
    # Gentle V-chevron split along subtle feather shafts
    cell_u = (u_w * cols) % 1.0 - 0.5
    cell_v = (v_w * rows + 0.5 * (np.floor(u_w * cols).astype(np.int32) % 2)) % 1.0
    chevron = np.where(cell_u >= 0.0, barb_l, barb_r)
    fine_strands = (
        0.52 * chevron
        + 0.30 * np.sin(2.0 * pi * (u_w * 148.0 + 0.35 * med) - 2.0 * pi * v_w * 18.0)
        + 0.18 * np.sin(2.0 * pi * (u_w * 42.0 + 0.40 * macro))
    )

    # Soft, elongated overlapping lanceolate feather contours (subtle, NOT bubbly cobblestones!)
    env_w = np.clip(0.50 * (1.0 - 0.65 * (cell_v ** 1.9)), 0.12, 0.52)
    norm_x = np.abs(cell_u) / env_w
    plume = np.clip(1.0 - (norm_x ** 2.2), 0.0, 1.0) * np.clip(np.sin(pi * cell_v) ** 0.45, 0.0, 1.0)
    rachis = np.exp(-((cell_u / 0.045) ** 2)) * plume * (1.0 - 0.5 * cell_v)
    vane_shadow = np.exp(-((norm_x - 0.96) / 0.20) ** 2) * (0.25 + 0.75 * cell_v)

    height = (
        0.48
        + 0.14 * plume
        + 0.08 * rachis
        + 0.13 * fine_strands * (0.55 + 0.45 * plume)
        - 0.06 * vane_shadow
        + 0.07 * macro
    )
    ao = np.clip(0.92 + 0.08 * plume - 0.12 * vane_shadow + 0.05 * fine_strands, 0.68, 1.0)
    # Soft natural tip-darkening & subtle peregrine barring along V
    tip_mask = np.clip((cell_v - 0.55) / 0.45, 0.0, 1.0) * (0.55 + 0.45 * plume)
    barring = 0.55 * np.sin(2.0 * pi * (v * 5.0 + 0.18 * macro)) + 0.45 * np.sin(2.0 * pi * (cell_v * 2.0 + 0.12 * med))
    return height, ao, rachis, fine_strands, tip_mask, barring


def _make_tile(tile_id, n=TILE):
    rng = np.random.default_rng(45000 + tile_id * 211 + 29)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.9)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.45)

    streak_1d = _blur_wrap(rng.normal(0.0, 1.0, (n, 8)), 0.8)[:, 0:1]
    brush_h = np.repeat(streak_1d, n, axis=1) * 0.65 + np.sin(2.0 * pi * (v * 140.0 + 0.12 * macro)) * 0.35

    if tile_id == 0:
        # Tailored warm weathered stone-ivory aerospace flight-suit canvas twill (matches 45.jpg under bright lights!)
        base = _rgb("cbc3b2")
        twill = 0.5 * np.sin(2.0 * pi * (u * 62.0 + v * 18.0)) + 0.5 * np.sin(2.0 * pi * (v * 62.0 - u * 18.0))
        weave = np.sin(2.0 * pi * u * 92.0) * np.cos(2.0 * pi * v * 92.0)
        drape = 0.48 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.34 * macro) + 0.9 * v)
        seam = np.exp(-((np.sin(2.0 * pi * u * 2.0)) / 0.024) ** 2)
        stitch = seam * np.clip(np.sin(2.0 * pi * v * 48.0), 0.0, 1.0)
        height = 0.52 + 0.11 * twill + 0.06 * weave + 0.15 * drape - 0.10 * seam + 0.06 * stitch + 0.02 * fine
        ao = np.clip(0.94 + 0.09 * drape - 0.15 * seam + 0.03 * twill, 0.70, 1.0)
        dust = np.clip(-drape * 0.34 + 0.16 * med, 0.0, 0.22)
        tone = 0.96 + 0.07 * drape + 0.035 * twill + 0.025 * med
        color = np.clip(base * tone[..., None] * ao[..., None] - dust[..., None] * np.array([0.055, 0.06, 0.075]), 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.03 * twill + 0.02 * fine, 0.74, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.6

    elif tile_id == 1:
        # Silky cream-ochre / golden-buff raptor crown, cheek & neck plumage with delicate warm-sienna tips
        cream = _rgb("e2cca0")
        ochre = _rgb("c49e68")
        tip_brown = _rgb("7a5838")
        height, ao, rachis, barb, tip_m, _ = _feather_field(u, v, 5, 6, macro, med)
        height = height + 0.02 * micro
        ochre_w = np.clip(0.30 + 0.34 * macro + 0.14 * med, 0.0, 0.68)
        color = cream * (1.0 - ochre_w[..., None]) + ochre * ochre_w[..., None]
        # Gradual natural darkening toward feather tip (v -> 1) + delicate tip accent
        tip_w = np.clip(0.32 * tip_m + 0.28 * np.clip((v - 0.58) / 0.42, 0.0, 1.0) ** 1.4, 0.0, 0.62)
        color = color * (1.0 - tip_w[..., None]) + tip_brown * tip_w[..., None]
        color = np.clip(color * (0.97 + 0.055 * barb)[..., None] * ao[..., None] + rachis[..., None] * np.array([0.07, 0.06, 0.04]), 0.0, 1.0)
        rough = np.clip(0.70 - 0.08 * rachis + 0.06 * np.abs(barb) + 0.04 * med, 0.52, 0.88)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.9

    elif tile_id == 2:
        # Aged warm aviator brass / antique bronze-copper (goggle rims, bezels, rivets, buckles)
        base = _rgb("bd9150")
        scr = _scratches(rng, n, 36, (0.03, 0.13), (0.45, 0.90))
        patina = np.clip(-macro * 0.45 + 0.25 * med, 0.0, 1.0)
        height = 0.52 + 0.05 * macro + 0.06 * brush_h - 0.11 * scr + 0.015 * fine
        ao = np.clip(0.95 - 0.14 * patina - 0.05 * scr, 0.70, 1.0)
        tone = 0.97 + 0.07 * macro + 0.05 * brush_h
        color = np.clip(base * tone[..., None] * ao[..., None]
                        + scr[..., None] * np.array([0.11, 0.09, 0.05])
                        + patina[..., None] * np.array([-0.08, -0.04, -0.03]), 0.0, 1.0)
        rough = np.clip(0.28 + 0.16 * patina - 0.10 * scr + 0.02 * fine, 0.15, 0.54)
        metal = np.clip(0.88 - 0.14 * patina + 0.06 * scr, 0.62, 0.96)
        nstr = 2.2

    elif tile_id == 3:
        # Rich falcon slate-brown / chestnut-ochre barred flight, bracer & tail feathers
        brown = _rgb("8a6a48")
        dark_bar = _rgb("4a3726")
        buff_edge = _rgb("cdb082")
        height, ao, rachis, barb, tip_m, barring = _feather_field(u, v, 4, 5, macro, med)
        height = height + 0.02 * micro
        bar_w = np.clip(0.24 + 0.28 * np.maximum(0.0, barring) + 0.26 * np.clip((v - 0.52) / 0.48, 0.0, 1.0), 0.0, 0.70)
        edge_w = np.clip((1.0 - tip_m) * 0.22 + 0.18 * rachis, 0.0, 0.40)
        color = brown * (1.0 - bar_w[..., None]) + dark_bar * bar_w[..., None]
        color = color * (1.0 - edge_w[..., None]) + buff_edge * edge_w[..., None]
        color = np.clip(color * (0.96 + 0.065 * barb)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.66 - 0.08 * rachis + 0.07 * np.abs(barb) + 0.04 * med, 0.48, 0.84)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 3.0

    elif tile_id == 4:
        # Luminous twin-sun filtered ice-cyan optical core (goggle filter & wrist nav dial)
        base = _rgb("5ce8ff")
        core = _rgb("c8fbff")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        ring = np.exp(-((r_c - 0.52) / 0.06) ** 2) * 0.45 + np.exp(-((r_c / 0.38) ** 2)) * 0.55
        height = 0.5 + 0.03 * ring + 0.012 * med
        ao = np.ones((n, n), dtype=np.float64)
        color = np.clip(base * (1.0 - 0.45 * ring[..., None]) + core * (0.45 * ring[..., None]), 0.0, 1.0)
        rough = np.full((n, n), 0.12, dtype=np.float64)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 0.5

    elif tile_id == 5:
        # Brushed aerospace slate-titanium steel (pauldrons, knee pads, shin greaves, backpack, buckles)
        base = _rgb("75808b")
        scr = _scratches(rng, n, 44, (0.03, 0.14), (0.45, 0.95))
        patina = np.clip(-macro * 0.42 + 0.22 * med, 0.0, 1.0)
        height = 0.52 + 0.05 * macro + 0.065 * brush_h - 0.12 * scr + 0.016 * fine
        ao = np.clip(0.95 - 0.12 * patina - 0.05 * scr, 0.72, 1.0)
        tone = 0.98 + 0.07 * macro + 0.05 * brush_h
        color = np.clip(base * tone[..., None] * ao[..., None] + scr[..., None] * np.array([0.09, 0.095, 0.105]), 0.0, 1.0)
        rough = np.clip(0.32 + 0.12 * patina - 0.10 * scr + 0.02 * fine, 0.18, 0.52)
        metal = np.clip(0.76 - 0.10 * patina + 0.10 * scr, 0.56, 0.92)
        nstr = 2.4

    elif tile_id == 6:
        # Deep charcoal-slate ribbed flight-suit gussets, dark goggle frame, dark raptor claws & throat interior
        base = _rgb("242830")
        rib = np.sin(2.0 * pi * v * 32.0)
        rib_s = np.sign(rib) * (np.abs(rib) ** 0.78)
        weave = np.sin(2.0 * pi * (u * 64.0 + v * 64.0)) * np.cos(2.0 * pi * (u * 64.0 - v * 64.0))
        height = 0.5 + 0.18 * rib_s + 0.05 * weave + 0.05 * macro + 0.02 * fine
        ao = np.clip(0.86 + 0.14 * rib_s, 0.56, 1.0)
        tone = 0.96 + 0.10 * rib_s + 0.05 * macro
        color = np.clip(base * tone[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 - 0.08 * rib_s + 0.06 * med, 0.38, 0.76)
        metal = np.full((n, n), 0.10, dtype=np.float64)
        nstr = 2.6

    elif tile_id == 7:
        # Rich weathered aviator saddle-brown leather (organic pebble grain + subtle burnished scuffs, no stripes!)
        base = _rgb("68442c")
        burnish_col = _rgb("946642")
        pebble = _tile_noise(rng, n, (22, 44, 72))
        flex_net = np.exp(-((macro * 2.4 + 0.8 * med) / 0.35) ** 2) * 0.45
        scr = _scratches(rng, n, 32, (0.02, 0.10), (0.4, 0.85))
        height = 0.54 + 0.13 * pebble - 0.11 * flex_net - 0.08 * scr + 0.12 * macro + 0.025 * fine
        ao = np.clip(0.95 - 0.16 * flex_net + 0.06 * pebble, 0.64, 1.0)
        burnish = np.clip(macro * 0.40 + 0.18 + 0.28 * scr, 0.0, 0.44)
        color = base * (1.0 - 0.45 * burnish[..., None]) + burnish_col * (0.45 * burnish[..., None])
        color = np.clip(color * (0.97 + 0.05 * pebble - 0.08 * flex_net)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 - 0.15 * burnish + 0.12 * flex_net + 0.03 * fine, 0.34, 0.82)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.8

    elif tile_id == 8:
        # Striated raptor keratin beak (longitudinal horn fibers along V + subtle growth rings along U!)
        horn_mid = _rgb("9c7c4e")
        horn_dark = _rgb("423528")
        horn_light = _rgb("ceb282")
        # Longitudinal keratin fibers run along V (varying across U) + subtle growth rings along V
        fibers = np.sin(2.0 * pi * (u * 48.0 + 0.30 * med)) * 0.55 + np.sin(2.0 * pi * (u * 96.0 - 0.22 * macro)) * 0.25
        growth = np.sin(2.0 * pi * (v * 7.0 + 0.40 * macro)) * 0.42
        # Slightly darker horn toward beak tip (v -> 1)
        tip_dark = np.clip((v - 0.45) / 0.55, 0.0, 1.0) * 0.35
        dark_w = np.clip(0.20 + tip_dark + 0.26 * np.maximum(0.0, -macro) + 0.14 * growth, 0.0, 0.72)
        hi_w = np.clip(0.20 + 0.22 * macro + 0.14 * fibers, 0.0, 0.44)
        color = horn_mid * (1.0 - dark_w[..., None]) + horn_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + horn_light * hi_w[..., None]
        height = 0.52 + 0.11 * fibers + 0.07 * growth + 0.06 * macro + 0.015 * micro
        ao = np.clip(0.94 + 0.06 * fibers - 0.07 * np.maximum(0.0, -growth), 0.76, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.07 * np.abs(growth) - 0.04 * fibers + 0.02 * fine, 0.18, 0.42)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.3

    elif tile_id == 9:
        # Twin-sun tinted dark-teal optical filter glass (reflective coated lens + subtle golden-amber sheen)
        base = _rgb("16485a")
        sheen_col = _rgb("4ab8d4")
        amber_glint = _rgb("d49844")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        caustic = np.clip(0.5 + 0.4 * macro - 0.3 * r_c, 0.0, 1.0)
        amber_w = np.clip(np.exp(-(((u - 0.34) ** 2 + (v - 0.66) ** 2) / 0.06)) * 0.38, 0.0, 0.38)
        height = 0.5 + 0.012 * macro + 0.008 * med
        ao = np.ones((n, n), dtype=np.float64)
        color = base * (1.0 - 0.32 * caustic[..., None]) + sheen_col * (0.32 * caustic[..., None])
        color = np.clip(color * (1.0 - amber_w[..., None]) + amber_glint * amber_w[..., None], 0.0, 1.0)
        rough = np.clip(0.065 + 0.025 * np.abs(macro), 0.045, 0.11)
        metal = np.full((n, n), 0.28, dtype=np.float64)
        nstr = 0.35

    elif tile_id == 10:
        # Scutellate golden-ochre avian tarsus & toe scales (authentic organic raptor foot scutes!)
        base = _rgb("c29858")
        groove = _rgb("7c5c32")
        hi_scale = _rgb("dfc58c")
        # Staggered organic raptor shield-scutes (less uniform horizontal stripes, richer pebble detail)
        v_s = v * 12.0 + 0.28 * macro + 0.10 * med
        row_id = np.floor(v_s).astype(np.int32)
        sc_v = v_s % 1.0
        sc_u = (u * 8.0 + 0.5 * (row_id % 2) + 0.25 * med) % 1.0
        dome_v = np.sin(pi * np.clip(sc_v / 0.92, 0.0, 1.0)) ** 0.52
        dome_u = np.sin(pi * np.clip(sc_u / 0.94, 0.0, 1.0)) ** 0.45
        scute = dome_v * (0.55 + 0.45 * dome_u)
        crevice = np.clip(1.0 - scute * 1.55, 0.0, 1.0)
        pebble = _tile_noise(rng, n, (24, 48, 72))
        height = 0.40 + 0.36 * scute + 0.11 * pebble + 0.06 * macro + 0.015 * micro
        ao = np.clip(0.96 - 0.22 * crevice + 0.04 * scute, 0.68, 1.0)
        color = base * (1.0 - 0.34 * crevice[..., None]) + groove * (0.34 * crevice[..., None])
        hi_w = np.clip((scute - 0.65) * 1.1 + 0.12 * pebble, 0.0, 0.30)
        color = np.clip((color * (1.0 - hi_w[..., None]) + hi_scale * hi_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.48 - 0.09 * scute + 0.12 * crevice + 0.03 * fine, 0.32, 0.72)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.8

    else:  # tile_id == 11
        # Weathered aviator burnt-sienna / rust-ochre woven wool-linen scarf & inner coat lining
        base = _rgb("914d31")
        dark_twill = _rgb("5c2d1b")
        sun_fade = _rgb("bc724c")
        twill = 0.5 * np.sin(2.0 * pi * (u * 50.0 + v * 14.0)) + 0.5 * np.sin(2.0 * pi * (v * 50.0 - u * 14.0))
        slub = np.sin(2.0 * pi * (v * 24.0 + 0.18 * macro)) * 0.25
        drape = 0.45 * macro + 0.32 * np.sin(2.0 * pi * (u * 3.0 + 0.35 * macro) + 0.7 * v)
        height = 0.5 + 0.15 * twill + 0.07 * slub + 0.16 * drape + 0.025 * fine
        ao = np.clip(0.92 + 0.10 * drape + 0.05 * twill, 0.64, 1.0)
        fade_w = np.clip(0.20 + 0.26 * drape, 0.0, 0.42)
        dark_w = np.clip(-0.24 * drape + 0.15 * np.maximum(0.0, -twill), 0.0, 0.36)
        color = base * (1.0 - dark_w[..., None]) + dark_twill * dark_w[..., None]
        color = np.clip((color * (1.0 - fade_w[..., None]) + sun_fade * fade_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.04 * twill + 0.025 * fine, 0.70, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.8

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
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
    p_alb = OUT_DIR / "v45_albedo.png"
    p_orm = OUT_DIR / "v45_orm.png"
    p_nrm = OUT_DIR / "v45_normal.png"
    _save_atlas(a_tiles, p_alb)
    _save_atlas(o_tiles, p_orm)
    _save_atlas(n_tiles, p_nrm)
    for p in (p_alb, p_orm, p_nrm):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
