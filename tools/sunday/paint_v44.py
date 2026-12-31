"""Generate high-resolution (2048x1536, 512px/tile) photorealistic PBR atlas for Voyager #44 Chitin-Master Xylos.

Team 3 — Studio Vespera:
Produces:
  tools/sunday/textures/v44_albedo.png  (sRGB base color with micro-AO, GIMP 3.2 GEGL look-dev polished)
  tools/sunday/textures/v44_normal.png  (OpenGL tangent-space normal map — true hexagonal compound-eye ommatidia!)
  tools/sunday/textures/v44_orm.png     (R=AO, G=Roughness, B=Metallic)

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Weathered parchment-ivory scholar mantle & tabard linen
    1 = Hero iridescent emerald-jade / verdigris chitin armor plates (subtle plum/bronze shift)
    2 = Aged scholar brass / antique bronze trim, clasps & scroll fittings
    3 = Sculpted dark violet-plum & bronze-iridescent secondary chitin exoskeleton
  Row 1 (middle of PNG):
    4 = Luminous turquoise-cyan optical catchlight / scroll glyph accent (emissive slot)
    5 = Warm olive-sage & bronze segmented carapace chevron / clypeus plates
    6 = Deep charcoal-obsidian striated insectoid under-cuticle & articulated joints
    7 = Woven dusky plum-burgundy scholar mantle lining & braided sash cloth
  Row 2 (top of PNG):
    8 = Striated pale ivory-bone curved mandible & serrated claw chitin
    9 = Multi-faceted iridescent cerulean-cyan compound eye dome (hexagonal ommatidia normal map!)
   10 = Smoky bronze-slate segmented tarsus, antennae & scholar claw chitin
   11 = Aged vellum-gold embroidered hem border & rolled scholar parchment scrolls
"""
from math import cos, pi, sin, sqrt
import os
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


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


def _scratches(rng, n, count=34, len_range=(0.03, 0.14), w_range=(0.45, 0.90)):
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
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.25, 0.80)
    return np.clip(acc, 0.0, 1.0)


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _hex_ommatidia_field(u, v, cols=34):
    """Build a crisp, tileable hexagonal ommatidia dome heightfield for insectoid compound eyes.

    Uses exact periodic offset hexagonal cell centers so the tile wraps seamlessly
    with zero seams across spherical dome UVs and gives razor-sharp hexagonal micro-facet normals!
    """
    best_d2 = np.full_like(u, 1e9)
    cell_hash = np.zeros_like(u)

    # Exact rectangular-tileable hex grid:
    # Each cell pair repeats with period (1.0, 1.0) in (gx, gy) where gx = u * cols, gy = v * half_rows
    # and physical aspect ratio is dy / dx = sqrt(3) -> half_rows ≈ cols / sqrt(3)
    half_rows = max(4, int(round(cols / sqrt(3.0))))
    gx = u * cols
    gy = v * half_rows
    aspect = (cols / float(half_rows)) / sqrt(3.0)  # ~1.0

    for ox, oy, seed_off in ((0.0, 0.0, 0.0), (0.5, 0.5, 13.7)):
        fx = gx - ox
        fy = gy - oy
        ix = np.floor(fx + 0.5)
        iy = np.floor(fy + 0.5)
        dx = fx - ix
        dy = (fy - iy) * sqrt(3.0) * aspect
        d2 = dx * dx + dy * dy
        mask = d2 < best_d2
        best_d2 = np.where(mask, d2, best_d2)
        hval = np.sin((ix % cols) * 12.9898 + (iy % half_rows) * 78.233 + seed_off) * 43758.5453
        cell_hash = np.where(mask, hval - np.floor(hval), cell_hash)

    # Hex inscribed radius is 0.5, circumradius is 1/sqrt(3) ≈ 0.577
    dist = np.sqrt(best_d2)
    r_norm = np.clip(dist / 0.52, 0.0, 1.0)
    # Convex glossy ommatidium micro-lens dome + dark narrow inter-facet groove
    dome = np.sqrt(np.clip(1.0 - (r_norm ** 2.15), 0.0, 1.0))
    groove = np.clip((r_norm - 0.80) / 0.20, 0.0, 1.0) ** 1.4
    return dome, groove, cell_hash


def _chitin_ridges(u, v, macro, med, fine, freq_u=16.0, freq_v=42.0):
    """Organic insectoid exoskeleton micro-ridges, growth lamellae & subtle cuticle pores."""
    lamellae = (
        0.55 * np.sin(2.0 * pi * (v * freq_v + 0.28 * macro + 0.09 * med))
        + 0.28 * np.sin(2.0 * pi * (v * (freq_v * 2.0) - 0.20 * med))
        + 0.17 * np.cos(2.0 * pi * (u * freq_u + 0.35 * macro))
    )
    # Subtle micro-pore dimpling like real scarab / stag-beetle elytra
    pores = np.clip(np.sin(2.0 * pi * (u * 58.0 + 0.4 * med)) * np.cos(2.0 * pi * (v * 58.0 - 0.4 * med)) - 0.55, 0.0, 1.0)
    seam_v = np.exp(-((np.sin(2.0 * pi * (v * 3.0 + 0.04 * macro))) / 0.032) ** 2)
    height = 0.54 + 0.09 * lamellae + 0.08 * macro - 0.09 * pores - 0.11 * seam_v + 0.015 * fine
    ao = np.clip(0.96 - 0.14 * seam_v - 0.06 * pores + 0.04 * macro, 0.72, 1.0)
    return height, ao, lamellae, pores, seam_v


def _make_tile(tile_id, n=TILE):
    rng = np.random.default_rng(44000 + tile_id * 227 + 31)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.9)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.45)

    streak_1d = _blur_wrap(rng.normal(0.0, 1.0, (n, 8)), 0.8)[:, 0:1]
    brush_h = np.repeat(streak_1d, n, axis=1) * 0.65 + np.sin(2.0 * pi * (v * 135.0 + 0.10 * macro)) * 0.35

    if tile_id == 0:
        # Weathered warm parchment-ivory / sand-beige woven scholar mantle & tabard linen (EXACT 44.jpg!)
        base = _rgb("c8bea3")
        warm_fold = _rgb("a6977b")
        hi_linen = _rgb("ddd4bc")
        twill = 0.52 * np.sin(2.0 * pi * (u * 66.0 + v * 16.0)) + 0.48 * np.sin(2.0 * pi * (v * 66.0 - u * 16.0))
        weave = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0)
        slub = np.sin(2.0 * pi * (u * 26.0 + 0.25 * macro)) * 0.30
        drape = 0.48 * macro + 0.32 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.6 * v)
        # Subtle weathered reed-fog dust patina near hem (low v)
        hem_weather = np.clip((0.26 - v) / 0.26, 0.0, 1.0) * (0.45 + 0.55 * np.clip(med * 0.5 + 0.5, 0.0, 1.0))
        height = 0.52 + 0.12 * twill + 0.06 * weave + 0.04 * slub + 0.15 * drape + 0.02 * fine
        ao = np.clip(0.94 + 0.09 * drape + 0.03 * twill - 0.10 * hem_weather, 0.68, 1.0)
        fold_w = np.clip(-0.34 * drape + 0.22 * hem_weather, 0.0, 0.48)
        hi_w = np.clip(0.24 * drape + 0.10 * twill, 0.0, 0.32)
        color = base * (1.0 - fold_w[..., None]) + warm_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + hi_linen * hi_w[..., None]
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.05 * med - 0.03 * twill + 0.02 * fine, 0.74, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.7

    elif tile_id == 1:
        # HERO Iridescent Emerald-Jade / Verdigris Chitin Armor Plates (with dusky violet-plum & bronze shift!)
        emerald = _rgb("6ca383")
        verdigris_hi = _rgb("98c7a3")
        plum_shift = _rgb("5a465e")
        bronze_edge = _rgb("8d8360")
        height, ao, lamellae, pores, seam_v = _chitin_ridges(u, v, macro, med, fine, freq_u=14.0, freq_v=38.0)
        scr = _scratches(rng, n, 24, (0.025, 0.11), (0.40, 0.80))
        height = height - 0.05 * scr + 0.012 * micro

        # Organic beetle-carapace iridescence: lush emerald center shifting to plum-violet & warm bronze mottling
        plum_w = np.clip(0.22 + 0.32 * np.maximum(0.0, -macro) + 0.16 * seam_v + 0.12 * med, 0.0, 0.56)
        bronze_w = np.clip(0.16 + 0.24 * np.sin(2.0 * pi * (u * 2.0 - v * 1.0 + 0.3 * macro)) * 0.5 + 0.12 * med, 0.0, 0.38)
        hi_w = np.clip(0.24 * np.maximum(0.0, macro) + 0.12 * np.maximum(0.0, lamellae) + 0.18 * scr, 0.0, 0.42)

        color = emerald * (1.0 - plum_w[..., None]) + plum_shift * plum_w[..., None]
        color = color * (1.0 - bronze_w[..., None]) + bronze_edge * bronze_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + verdigris_hi * hi_w[..., None]
        color = np.clip(color * (0.97 + 0.05 * lamellae)[..., None] * ao[..., None], 0.0, 1.0)
        # Glossy-satin iridescent beetle carapace specular contrast
        rough = np.clip(0.28 + 0.10 * pores + 0.09 * seam_v - 0.08 * hi_w + 0.03 * med, 0.16, 0.52)
        metal = np.clip(0.46 + 0.16 * hi_w - 0.12 * seam_v + 0.06 * macro, 0.26, 0.72)
        nstr = 2.6

    elif tile_id == 2:
        # Aged scholar brass / antique bronze trim, filigree clasps, mandibles condyles & scroll fittings
        base = _rgb("b89458")
        patina_col = _rgb("5c6e5e")
        scr = _scratches(rng, n, 36, (0.03, 0.13), (0.45, 0.85))
        patina = np.clip(-macro * 0.48 + 0.24 * med, 0.0, 0.72)
        height = 0.52 + 0.05 * macro + 0.06 * brush_h - 0.11 * scr + 0.015 * fine
        ao = np.clip(0.95 - 0.14 * patina - 0.05 * scr, 0.70, 1.0)
        color = base * (0.97 + 0.07 * macro + 0.05 * brush_h)[..., None]
        color = color * (1.0 - 0.28 * patina[..., None]) + patina_col * (0.28 * patina[..., None])
        color = np.clip(color * ao[..., None] + scr[..., None] * np.array([0.11, 0.09, 0.05]), 0.0, 1.0)
        rough = np.clip(0.27 + 0.18 * patina - 0.10 * scr + 0.02 * fine, 0.15, 0.54)
        metal = np.clip(0.88 - 0.18 * patina + 0.06 * scr, 0.58, 0.96)
        nstr = 2.3

    elif tile_id == 3:
        # Sculpted Dark Violet-Plum & Bronze-Iridescent Secondary Chitin (cranium crown, cowl, rims, back plates)
        plum = _rgb("58425e")
        deep_violet = _rgb("36273d")
        emerald_sheen = _rgb("5a8d7a")
        bronze_tint = _rgb("8a7459")
        height, ao, lamellae, pores, seam_v = _chitin_ridges(u, v, macro, med, fine, freq_u=18.0, freq_v=46.0)
        scr = _scratches(rng, n, 22, (0.02, 0.10), (0.40, 0.75))
        height = height - 0.05 * scr + 0.012 * micro

        deep_w = np.clip(0.26 + 0.28 * np.maximum(0.0, -macro) + 0.18 * seam_v, 0.0, 0.58)
        sheen_w = np.clip(0.24 * np.maximum(0.0, macro) + 0.12 * np.maximum(0.0, lamellae), 0.0, 0.40)
        bronze_w = np.clip(0.14 + 0.18 * np.maximum(0.0, med) + 0.14 * scr, 0.0, 0.34)

        color = plum * (1.0 - deep_w[..., None]) + deep_violet * deep_w[..., None]
        color = color * (1.0 - sheen_w[..., None]) + emerald_sheen * sheen_w[..., None]
        color = color * (1.0 - bronze_w[..., None]) + bronze_tint * bronze_w[..., None]
        color = np.clip(color * (0.97 + 0.05 * lamellae)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.25 + 0.10 * pores + 0.10 * seam_v - 0.08 * sheen_w + 0.03 * med, 0.14, 0.48)
        metal = np.clip(0.52 + 0.16 * sheen_w - 0.12 * seam_v, 0.30, 0.74)
        nstr = 2.7

    elif tile_id == 4:
        # Luminous iridescent cyan-aquamarine optical catchlight / subtle scroll seal accent (emissive slot)
        base = _rgb("5ce4f4")
        hot = _rgb("d8fcff")
        deep = _rgb("1d8ba4")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-(r_c / 0.72) ** 2)
        color = deep * (1.0 - glow[..., None]) + base * glow[..., None]
        color = np.clip(color + 0.30 * (glow ** 2)[..., None] * (hot - base), 0.0, 1.0)
        height = 0.50 + 0.04 * glow
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.14, dtype=np.float64)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 0.6

    elif tile_id == 5:
        # Warm Olive-Sage & Bronze Segmented Carapace Chevron / Clypeus Plates (EXACT 44.jpg snout & sternites!)
        sage = _rgb("928d70")
        emerald_tint = _rgb("6e967b")
        dark_seam = _rgb("4a453c")
        hi_olive = _rgb("b7b190")
        height, ao, lamellae, pores, seam_v = _chitin_ridges(u, v, macro, med, fine, freq_u=16.0, freq_v=40.0)
        em_w = np.clip(0.22 + 0.25 * macro + 0.10 * med, 0.0, 0.48)
        dark_w = np.clip(0.18 * seam_v + 0.18 * np.maximum(0.0, -macro), 0.0, 0.40)
        hi_w = np.clip(0.22 * np.maximum(0.0, lamellae) + 0.14 * np.maximum(0.0, macro), 0.0, 0.34)
        color = sage * (1.0 - em_w[..., None]) + emerald_tint * em_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + dark_seam * dark_w[..., None]
        color = np.clip((color * (1.0 - hi_w[..., None]) + hi_olive * hi_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.32 + 0.09 * pores + 0.10 * seam_v - 0.06 * hi_w + 0.025 * med, 0.20, 0.54)
        metal = np.clip(0.36 + 0.12 * hi_w - 0.08 * seam_v, 0.18, 0.56)
        nstr = 2.5

    elif tile_id == 6:
        # Deep Charcoal-Obsidian Striated Insectoid Under-Cuticle (neck tendons, under-ribs, joint sockets)
        base = _rgb("25242c")
        ridge_col = _rgb("3f3d4a")
        deep_col = _rgb("141319")
        # Fine anatomical vertical sinew / muscle striations + horizontal joint flex rings
        striations = 0.62 * np.sin(2.0 * pi * (u * 38.0 + 0.22 * macro)) + 0.38 * np.sin(2.0 * pi * (u * 76.0 - 0.16 * med))
        flex_rings = 0.45 * np.sin(2.0 * pi * (v * 24.0 + 0.12 * macro))
        height = 0.50 + 0.16 * striations + 0.10 * flex_rings + 0.06 * macro + 0.02 * fine
        ao = np.clip(0.90 + 0.08 * striations + 0.06 * flex_rings, 0.62, 1.0)
        hi_w = np.clip(0.28 + 0.30 * np.maximum(0.0, striations) + 0.14 * np.maximum(0.0, flex_rings), 0.0, 0.58)
        dark_w = np.clip(0.28 * np.maximum(0.0, -striations) + 0.20 * np.maximum(0.0, -flex_rings), 0.0, 0.50)
        color = base * (1.0 - dark_w[..., None]) + deep_col * dark_w[..., None]
        color = np.clip((color * (1.0 - hi_w[..., None]) + ridge_col * hi_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 - 0.08 * striations + 0.08 * np.maximum(0.0, -flex_rings) + 0.03 * fine, 0.30, 0.68)
        metal = np.full((n, n), 0.14, dtype=np.float64)
        nstr = 3.1

    elif tile_id == 7:
        # Rich Woven Dusky Plum-Burgundy Scholar Mantle Lining & Braided Sash Cloth (with subtle gold thread)
        base = _rgb("4c344d")
        deep_plum = _rgb("2d1d2f")
        gold_thread = _rgb("b89658")
        twill = 0.5 * np.sin(2.0 * pi * (u * 56.0 + v * 18.0)) + 0.5 * np.sin(2.0 * pi * (v * 56.0 - u * 18.0))
        drape = 0.45 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.32 * macro) + 0.7 * v)
        # Delicate woven gold-thread scholar border band near tile edges
        gold_band = (
            np.exp(-((v - 0.12) / 0.018) ** 2)
            + np.exp(-((v - 0.17) / 0.010) ** 2) * np.clip(np.sin(2.0 * pi * u * 24.0), 0.0, 1.0)
        )
        height = 0.50 + 0.14 * twill + 0.15 * drape + 0.09 * gold_band + 0.025 * fine
        ao = np.clip(0.92 + 0.10 * drape + 0.05 * twill, 0.64, 1.0)
        dark_w = np.clip(-0.28 * drape + 0.16 * np.maximum(0.0, -twill), 0.0, 0.44)
        color = base * (1.0 - dark_w[..., None]) + deep_plum * dark_w[..., None]
        gb_w = np.clip(gold_band * 0.75, 0.0, 0.78)
        color = np.clip((color * (1.0 - gb_w[..., None]) + gold_thread * gb_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 - 0.38 * gb_w + 0.05 * med - 0.03 * twill + 0.02 * fine, 0.36, 0.95)
        metal = np.clip(0.02 + 0.68 * gb_w, 0.01, 0.75)
        nstr = 2.8

    elif tile_id == 8:
        # Striated Pale Ivory-Bone Curved Mandible & Serrated Fang Chitin (EXACT 44.jpg pale curved mandibles!)
        ivory = _rgb("ddd4be")
        warm_root = _rgb("9c8c70")
        hi_enamel = _rgb("f0eadb")
        fibers = 0.58 * np.sin(2.0 * pi * (u * 52.0 + 0.25 * med)) + 0.42 * np.sin(2.0 * pi * (u * 104.0 - 0.18 * macro))
        growth = np.sin(2.0 * pi * (v * 8.0 + 0.30 * macro)) * 0.35
        root_w = np.clip((0.38 - v) / 0.38, 0.0, 1.0) * 0.42 + np.clip(-macro * 0.18, 0.0, 0.20)
        hi_w = np.clip(0.24 * np.clip((v - 0.45) / 0.55, 0.0, 1.0) + 0.14 * np.maximum(0.0, fibers), 0.0, 0.38)
        height = 0.52 + 0.10 * fibers + 0.06 * growth + 0.05 * macro + 0.015 * micro
        ao = np.clip(0.95 + 0.05 * fibers - 0.06 * np.maximum(0.0, -growth), 0.78, 1.0)
        color = ivory * (1.0 - root_w[..., None]) + warm_root * root_w[..., None]
        color = np.clip((color * (1.0 - hi_w[..., None]) + hi_enamel * hi_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.08 * root_w - 0.05 * hi_w + 0.02 * fine, 0.14, 0.40)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 2.2

    elif tile_id == 9:
        # HERO Multi-Faceted Iridescent Cerulean-Cyan / Emerald-Violet Compound Eye Dome!
        # True hexagonal ommatidia micro-cell normal map + glossy beetle/dragonfly iridescence!
        dome, groove, cell_hash = _hex_ommatidia_field(u, v, cols=36)

        cerulean = _rgb("3fa8c2")       # Signature glossy turquoise-cyan compound eye dome (EXACT 44.jpg!)
        bright_aqua = _rgb("8be8f4")    # Luminous cyan-aquamarine dome highlight
        emerald_irid = _rgb("37968a")   # Emerald-teal iridescent mid-tone shift
        deep_indigo = _rgb("1b3d5c")    # Deep cerulean-violet orbital shadow & inter-facet groove

        # Subtle organic iridescent band + per-ommatidium shimmer variation
        irid_wave = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.0 + v * 1.5 + 0.25 * macro))
        emerald_w = np.clip(0.28 * irid_wave + 0.12 * med, 0.0, 0.42)
        hi_w = np.clip(0.30 * (dome ** 2.4) + 0.12 * cell_hash * dome, 0.0, 0.48)
        dark_w = np.clip(0.68 * groove + 0.18 * (1.0 - dome), 0.0, 0.78)

        color = cerulean * (1.0 - emerald_w[..., None]) + emerald_irid * emerald_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + bright_aqua * hi_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + deep_indigo * dark_w[..., None]

        height = 0.22 + 0.72 * dome - 0.18 * groove + 0.015 * macro
        ao = np.clip(0.98 - 0.34 * groove, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Ultra-glossy individual ommatidium micro-lenses with slightly rougher inter-facet seams!
        rough = np.clip(0.065 + 0.26 * groove + 0.025 * cell_hash, 0.05, 0.38)
        metal = np.clip(0.38 - 0.18 * groove + 0.08 * cell_hash, 0.16, 0.52)
        nstr = 4.2

    elif tile_id == 10:
        # Smoky Bronze-Slate Segmented Tarsus, Phalanges, Antennae & Curved Scholar Claw Chitin
        slate = _rgb("5a515d")
        bronze = _rgb("7e715b")
        dark_tip = _rgb("2d2933")
        height, ao, lamellae, pores, seam_v = _chitin_ridges(u, v, macro, med, fine, freq_u=24.0, freq_v=52.0)
        bronze_w = np.clip(0.28 + 0.26 * macro + 0.14 * lamellae, 0.0, 0.56)
        dark_w = np.clip(0.24 * np.maximum(0.0, -macro) + 0.22 * seam_v, 0.0, 0.48)
        color = slate * (1.0 - bronze_w[..., None]) + bronze * bronze_w[..., None]
        color = np.clip((color * (1.0 - dark_w[..., None]) + dark_tip * dark_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.26 + 0.10 * seam_v + 0.06 * pores + 0.03 * med, 0.16, 0.46)
        metal = np.clip(0.42 + 0.10 * bronze_w - 0.10 * seam_v, 0.22, 0.58)
        nstr = 2.6

    else:  # tile_id == 11
        # Aged Vellum-Gold Embroidered Scholar Hem Border & Rolled Parchment Scrolls
        vellum = _rgb("cdb888")
        gold_emb = _rgb("d4aa54")
        plum_ink = _rgb("4e334d")
        weave = 0.5 * np.sin(2.0 * pi * (u * 58.0 + v * 14.0)) + 0.5 * np.sin(2.0 * pi * (v * 58.0 - u * 14.0))
        # Geometric reed-wave / wingbeat scholar embroidery motif repeating cleanly along U
        wave_motif = np.exp(-((v - (0.50 + 0.14 * np.sin(2.0 * pi * u * 6.0))) / 0.036) ** 2)
        border_lines = np.exp(-((v - 0.18) / 0.022) ** 2) + np.exp(-((v - 0.82) / 0.022) ** 2)
        emb = np.clip(wave_motif + border_lines, 0.0, 1.0)
        plum_trim = np.exp(-((v - 0.08) / 0.025) ** 2) + np.exp(-((v - 0.92) / 0.025) ** 2)

        height = 0.50 + 0.10 * weave + 0.18 * emb + 0.08 * macro + 0.02 * fine
        ao = np.clip(0.94 + 0.06 * macro - 0.08 * plum_trim, 0.72, 1.0)
        color = vellum * (0.96 + 0.06 * macro + 0.03 * weave)[..., None]
        color = color * (1.0 - 0.78 * emb[..., None]) + gold_emb * (0.78 * emb[..., None])
        pt_w = np.clip(plum_trim * 0.85, 0.0, 0.85)
        color = np.clip((color * (1.0 - pt_w[..., None]) + plum_ink * pt_w[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.76 - 0.42 * emb + 0.05 * med + 0.02 * fine, 0.28, 0.90)
        metal = np.clip(0.03 + 0.74 * emb, 0.02, 0.82)
        nstr = 2.9

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass (tactile chitin micro-clarity & polish)."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v44_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")

    clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
    if "PATH" in clean_env:
        clean_env["PATH"] = os.pathsep.join(
            p for p in clean_env["PATH"].split(os.pathsep) if "sunday-render" not in p.lower()
        )
    py_script = (
        "import gi\n"
        "gi.require_version('Gimp', '3.0')\n"
        "from gi.repository import Gimp, Gio\n"
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}'))\n"
        "drw = img.get_layers()[0]\n"
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'chitin-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.25)\n"
        "c1.set_property('scale', 0.26)\n"
        "c1.set_property('threshold', 0.01)\n"
        "drw.merge_filter(f1)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}'))\n"
        "img.delete()\n"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            env=clean_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=50,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            size, mode = im.size, im.mode
            im.close()
            if size == (TILE * 4, TILE * 3):
                if mode != "RGB":
                    Image.open(tmp_out).convert("RGB").save(path_albedo, format="PNG", optimize=True)
                    tmp_out.unlink(missing_ok=True)
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV_OK gegl:unsharp-mask applied cleanly (2048x1536 RGB)", flush=True)
                return True
            tmp_out.unlink(missing_ok=True)
        else:
            print(f"GIMP_LOOKDEV_WARN rc={res.returncode} stderr={res.stderr.strip()[:200]}", flush=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV_ERR {exc}", flush=True)
    if tmp_out.is_file():
        tmp_out.unlink(missing_ok=True)
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a_tiles, o_tiles, n_tiles = [], [], []
    for tid in range(12):
        a, o, nm = _make_tile(tid, TILE)
        a_tiles.append(a)
        o_tiles.append(o)
        n_tiles.append(nm)
    p_alb = OUT_DIR / "v44_albedo.png"
    p_orm = OUT_DIR / "v44_orm.png"
    p_nrm = OUT_DIR / "v44_normal.png"
    _save_atlas(a_tiles, p_alb)
    _save_atlas(o_tiles, p_orm)
    _save_atlas(n_tiles, p_nrm)
    gimp_ok = _gimp_lookdev_pass(p_alb)
    for p in (p_alb, p_orm, p_nrm):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes) gimp={gimp_ok}")


if __name__ == "__main__":
    main()
