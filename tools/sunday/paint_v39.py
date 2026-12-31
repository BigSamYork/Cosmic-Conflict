"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #39 Lady Celestia.

Generates:
    tools/sunday/textures/v39_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v39_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v39_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles 8, 9, 10, 11  (11 = blinked + speaking face for outrider_eyes.gdshader)
    Row 1 (middle, V=1/3..2/3): tiles 4, 5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles 0, 1,  2,  3  ( 3 = open face for outrider_eyes.gdshader)

Tile map for #39 Lady Celestia ("The Gravity Weaver"):
    0  : Deep midnight obsidian-indigo celestial silk-twill (Nano Banana pbr_wool_twill micro-weave + subtle cosmic violet sheen & stardust)
    1  : Royal plum-indigo astrolabe brocade silk (gold filigree embroidery + celestial constellations for bodice, mantles & hip sashes)
    2  : Burnished antique celestial hammered gold (Nano Banana pbr_hammered_brass relief for diadem, astrolabe rings, chains & trim)
    3  : Lady Celestia open-eye ethereal portrait (Nano Banana Pro v39_face.png cleanly de-implanted, symmetrically restored, pearl-lavender graded & registered to outrider_eyes.gdshader)
    4  : Luminous starlight pearl-violet gravity energy (Material Slot 1 EMISSIVE for curved orbital ribbons, gem cores & suspended halo nodes)
    5  : Celestial brushed silver-platinum metallic (astrolabe ring arcs, fine orbital filigree & diadem highlights)
    6  : Sleek midnight-ebony / deep violet-black silk hair & dark inner slippers (anisotropic swept strands)
    7  : Luminous royal amethyst-violet satin silk lining (inner collar, inner bell sleeves, trailing sleeve ribbons & inner cape/gown lining)
    8  : Smooth luminous cool pearl-lavender skin (bare slender hands, throat & ears — calibrated to Orbital luminance)
    9  : Faceted deep royal amethyst gravity crystal (glossy non-emissive chest gem, waist medallion & diadem crystal)
    10 : Deep obsidian-violet embroidered velvet tabard brocade (woven gold-silver gravity astrolabe lattice for center tabard & waist corset)
    11 : Lady Celestia blinked + softly parted speaking portrait (exact outrider_eyes.gdshader registration)
"""
from math import cos, pi, sin
import os
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
NANO_FACE = NANO_DIR / "v39_face.png"
NANO_TWILL = NANO_DIR / "pbr_wool_twill.png"
NANO_BRASS = NANO_DIR / "pbr_hammered_brass.png"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16)):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    total = 0.0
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
            total += amp
        amp *= 0.55
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.2):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_tile_gray(path):
    """Load a seamless 512x512 Nano Banana PBR tile as zero-mean normalized float height."""
    if not path.is_file():
        return None
    im = Image.open(path).convert("RGB").resize((TILE, TILE), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Seamless high-pass + mid-band via wrap-padded Gaussian blur so tiling has zero seam
    pad = 64
    padded = np.pad(lum.astype(np.float32), pad, mode="wrap")
    low = cv2.GaussianBlur(padded, (0, 0), 22.0)[pad:-pad, pad:-pad].astype(np.float64)
    detail = lum - low
    std = np.std(detail) + 1e-6
    return np.clip(detail / (2.5 * std), -1.0, 1.0)


def _make_celestial_silk_twill(seed, base_hex="1e1a32", sheen_hex="392d5c",
                               rough_base=0.68, stardust=True, twill_detail=None):
    """Deep midnight obsidian-indigo celestial silk-twill incorporating Nano Banana pbr_wool_twill micro-weave."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    warp = np.sin(2.0 * pi * u * 124.0)
    weft = np.cos(2.0 * pi * v * 124.0)
    diag = np.sin(2.0 * pi * (u * 88.0 + v * 44.0))
    weave = 0.45 * diag + 0.55 * (warp * weft)
    if twill_detail is not None:
        weave = 0.45 * weave + 0.55 * twill_detail
    drape = 0.58 * macro + 0.28 * med

    height = 0.5 + 0.095 * weave + 0.055 * drape + 0.022 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.025 * weave, 0.84, 1.0)
    tone = 1.00 + 0.068 * drape + 0.036 * weave + 0.015 * fine

    base = _hex(base_hex)
    sheen = _hex(sheen_hex)
    sheen_m = np.clip(0.30 * (drape + 0.35), 0.0, 0.40)
    albedo = np.clip(
        (base * (1.0 - sheen_m[..., None]) + sheen * sheen_m[..., None]) * tone[..., None] * ao[..., None],
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.08 * sheen_m + 0.04 * med - 0.02 * weave + 0.018 * fine, 0.48, 0.88)
    metal = np.full((n, n), 0.025, dtype=np.float64)

    if stardust:
        dust = np.zeros((n, n), dtype=np.float64)
        for _ in range(180):
            sx = int(rng.integers(4, n - 4))
            sy = int(rng.integers(4, n - 4))
            sr = 1 if rng.random() < 0.82 else 2
            sa = float(rng.uniform(0.18, 0.52))
            cv2.circle(dust, (sx, sy), sr, sa, -1, lineType=cv2.LINE_AA)
        dust = cv2.GaussianBlur(dust.astype(np.float32), (3, 3), 0.55).astype(np.float64)
        star_col = _hex("cbc4ea")
        albedo = np.clip(albedo * (1.0 - 0.55 * dust[..., None]) + star_col * (0.55 * dust[..., None]), 0.0, 1.0)
        height += 0.10 * dust
        rough = np.clip(rough - 0.30 * dust, 0.22, 0.88)
        metal = np.clip(metal + 0.55 * dust, 0.025, 0.72)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_plum_astrolabe_brocade(seed, base_hex="392d5c", twill_detail=None):
    """Royal plum-indigo silk brocade with raised antique-gold & silver orbital astrolabe embroidery."""
    albedo, orm, _ = _make_celestial_silk_twill(
        seed, base_hex=base_hex, sheen_hex="534182", rough_base=0.62, stardust=True, twill_detail=twill_detail
    )
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Seamless interwoven orbital astrolabe arcs & gravity nodes
    emb = np.zeros((n, n), dtype=np.float64)
    for cx_f, cy_f, rad_f in ((0.25, 0.25, 0.19), (0.75, 0.75, 0.19), (0.75, 0.25, 0.13), (0.25, 0.75, 0.13)):
        cx, cy, r = round(cx_f * n), round(cy_f * n), round(rad_f * n)
        cv2.circle(emb, (cx, cy), r, 0.58, thickness=2, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), max(4, round(r * 0.62)), 0.34, thickness=1, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), 3, 0.90, -1, lineType=cv2.LINE_AA)
        for ang in (0.0, pi * 0.5, pi, pi * 1.5):
            px_e = round((cx_f + rad_f * cos(ang)) * n)
            py_e = round((cy_f + rad_f * sin(ang)) * n)
            cv2.circle(emb, (px_e, py_e), 2, 0.85, -1, lineType=cv2.LINE_AA)
    # Fine diagonal gravity thread lattice
    diag_lat = (
        np.exp(-((np.sin(pi * (u * 6.0 + v * 6.0))) / 0.08) ** 2)
        + np.exp(-((np.sin(pi * (u * 6.0 - v * 6.0))) / 0.08) ** 2)
    ) * 0.24
    emb = np.clip(cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.55).astype(np.float64) + diag_lat, 0.0, 1.0)

    gold_thread = _hex("d8bc84")
    silver_thread = _hex("c8c6e6")
    mix_thread = 0.72 * gold_thread + 0.28 * silver_thread

    albedo = np.clip(albedo * (1.0 - 0.58 * emb[..., None]) + mix_thread * (0.58 * emb[..., None]), 0.0, 1.0)
    ao = np.clip(orm[:, :, 0] - 0.04 * diag_lat + 0.04 * emb, 0.78, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.38 * emb, 0.20, 0.82)
    metal = np.clip(orm[:, :, 2] + 0.76 * emb, 0.025, 0.86)
    weave = np.sin(2.0 * pi * u * 124.0) * np.cos(2.0 * pi * v * 124.0)
    height = 0.5 + 0.06 * weave + 0.26 * emb + (0.06 * twill_detail if twill_detail is not None else 0.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_tabard_velvet(seed, base_hex="241d3c", twill_detail=None):
    """Deep obsidian-violet velvet with fine gold-silver vertical gravity embroidery for front tabard & corset."""
    albedo, orm, _ = _make_celestial_silk_twill(
        seed, base_hex=base_hex, sheen_hex="3b2f60", rough_base=0.72, stardust=True, twill_detail=twill_detail
    )
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Fine vertical celestial pinstripe & diamond gravity-well micro-brocade
    stripe = np.exp(-((np.sin(pi * u * 10.0)) / 0.07) ** 2) * 0.36
    d1 = np.abs(((u * 10.0 + v * 10.0) % 1.0) - 0.5)
    d2 = np.abs(((u * 10.0 - v * 10.0) % 1.0) - 0.5)
    diamond = np.exp(-((np.minimum(d1, d2)) / 0.05) ** 2) * 0.42
    motif = np.clip(stripe + diamond, 0.0, 0.85)

    gold = _hex("cfb37d")
    albedo = np.clip(albedo * (1.0 - 0.34 * motif[..., None]) + gold * (0.34 * motif[..., None]), 0.0, 1.0)
    ao = np.clip(orm[:, :, 0] - 0.04 * diamond, 0.80, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.30 * motif, 0.24, 0.86)
    metal = np.clip(orm[:, :, 2] + 0.58 * motif, 0.02, 0.74)
    height = 0.5 + 0.18 * motif + (0.07 * twill_detail if twill_detail is not None else 0.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_hammered_gold(seed, base_hex="cca668", brass_detail=None):
    """Burnished antique celestial gold combining Nano Banana pbr_hammered_brass relief with brushed sheen."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.8).astype(np.float64)
    brush = 0.5 * streak * 0.22 + 0.5 * np.sin(2.0 * pi * (v * 116.0 + 0.05 * macro)) * 0.20

    hammer = brass_detail if brass_detail is not None else (0.5 * macro + 0.5 * med)
    patina = np.clip(-hammer * 0.30 + 0.14 * med, 0.0, 0.45)

    height = 0.52 + 0.12 * hammer + 0.06 * brush + 0.04 * macro
    ao = np.clip(0.96 - 0.09 * patina + 0.04 * hammer, 0.78, 1.0)
    tone = 1.00 + 0.09 * hammer + 0.04 * brush + 0.04 * macro
    base = _hex(base_hex)
    albedo = np.clip(base * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.25 + 0.12 * patina - 0.04 * hammer + 0.02 * brush, 0.14, 0.48)
    metal = np.clip(0.91 - 0.10 * patina, 0.72, 0.97)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_celestial_silver(seed, base_hex="c4cbe0"):
    """Polished brushed celestial silver-platinum for astrolabe rings and starlight filigree."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 36))
    streak = cv2.GaussianBlur((rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))).astype(np.float32), (1, 5), 0.8).astype(np.float64)
    brush = 0.55 * streak * 0.22 + 0.45 * np.sin(2.0 * pi * (v * 130.0 + 0.04 * macro)) * 0.20

    height = 0.52 + 0.05 * macro + 0.08 * brush + 0.03 * med
    ao = np.clip(0.96 + 0.03 * macro, 0.86, 1.0)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.99 + 0.05 * macro + 0.04 * brush)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.21 + 0.05 * np.abs(med) + 0.02 * brush, 0.12, 0.38)
    metal = np.full((n, n), 0.92, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_hair_tile(seed, base_hex="161322"):
    """Sleek midnight-ebony / deep violet-black silk hair with ultra-fine swept strands (zero crown banding)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    wave = 0.003 * np.sin(2.0 * pi * v * 2.0 + 0.5 * np.sin(2.0 * pi * u * 3.0))
    us = (u + wave) % 1.0

    col_fine = rng.normal(0.0, 1.0, (1, n))
    col_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (5, 1), 1.1).astype(np.float64)
    col_clump = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (11, 1), 2.5).astype(np.float64)
    col_med /= (np.std(col_med) + 1e-6)
    col_clump /= (np.std(col_clump) + 1e-6)

    idx = np.clip((us * n).astype(np.int32), 0, n - 1)
    s_fine = col_fine[0, idx]
    s_med = col_med[0, idx]
    s_clump = col_clump[0, idx]

    strands = 0.45 * np.sin(2.0 * pi * us * 240.0 + 0.4 * s_clump) + 0.25 * s_med + 0.16 * s_clump + 0.14 * s_fine
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 1.0 + 0.02 * s_clump))
    height = 0.5 + 0.10 * strands + 0.04 * s_clump
    ao = np.clip(0.95 + 0.03 * s_clump + 0.02 * s_med, 0.86, 1.0)

    base = _hex(base_hex)
    violet_hi = _hex("2d2546")
    mix_hi = np.clip(0.10 * s_clump + 0.12 * np.clip(strands, 0.0, 1.5) + 0.12 * sheen, 0.0, 0.36)
    albedo = np.clip((base * (1.0 - mix_hi[..., None]) + violet_hi * mix_hi[..., None]) * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.52 - 0.10 * sheen + 0.05 * np.abs(s_med), 0.38, 0.68)
    metal = np.full((n, n), 0.03, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


def _make_amethyst_silk_lining(seed, base_hex="4d3978"):
    """Luminous royal amethyst-violet satin silk for inner collar, bell sleeves, sleeve ribbons & cape lining."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    satin = 0.55 * np.sin(2.0 * pi * u * 160.0) + 0.45 * np.cos(2.0 * pi * v * 92.0)
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 2.0 + 0.3 * macro))

    base = _hex(base_hex)
    hi = _hex("7458ab")
    mix_hi = np.clip(0.28 * sheen + 0.12 * macro, 0.0, 0.46)
    albedo = np.clip((base * (1.0 - mix_hi[..., None]) + hi * mix_hi[..., None]) * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.85, 1.0)
    rough = np.clip(0.46 - 0.10 * sheen + 0.04 * med, 0.30, 0.64)
    metal = np.full((n, n), 0.06, dtype=np.float64)
    height = 0.5 + 0.06 * satin + 0.05 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.0)


def _make_amethyst_crystal(seed, base_hex="4a2596"):
    """Faceted royal amethyst gravity gemstone with deep velvet-indigo depths and luminous violet crystal fire."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n) - 0.5
    v = y / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    macro = _tile_noise(rng, n, (2, 4, 8))
    # Octagonal/diamond jewel cut facets radiating from table facet
    sector = np.cos(8.0 * ang) * 0.5 + 0.5
    crown_ring = np.exp(-(((r - 0.24) / 0.08) ** 2))
    table_glint = np.exp(-(((u + 0.08) ** 2 + (v + 0.10) ** 2) / 0.045))
    inner_fire = np.exp(-((r / 0.34) ** 2))

    deep = _hex("271054")
    base = _hex(base_hex)
    fire = _hex("c5a8ff")
    spec = _hex("f4ecff")

    col = deep * (1.0 - inner_fire[..., None]) + base * inner_fire[..., None]
    col = col * (0.85 + 0.28 * sector[..., None]) + fire * (0.36 * crown_ring + 0.22 * inner_fire * (0.5 + 0.5 * macro))[..., None]
    col = col + spec * (0.48 * table_glint)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    ao = np.clip(0.92 + 0.08 * inner_fire, 0.82, 1.0)
    rough = np.clip(0.09 + 0.04 * np.abs(macro), 0.05, 0.18)
    metal = np.clip(0.20 + 0.18 * sector * crown_ring, 0.12, 0.45)
    height = 0.5 + 0.18 * inner_fire + 0.10 * sector * crown_ring
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_gravity_ribbon_glow(seed, base_hex="8470f2"):
    """Emissive silky luminous royal periwinkle-violet & starlight-lavender orbital ribbon stream (Tile 4).
    Calibrated so Emission Strength = 2.7 renders rich glowing cosmic lavender-violet instead of flat white!"""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    warp_u = u + 0.025 * np.sin(2.0 * pi * v * 2.0 + 0.5 * macro)
    core_ribbon = np.exp(-(((warp_u - 0.5) / 0.28) ** 2))
    stream_a = np.exp(-(((warp_u - 0.50) / 0.065) ** 2))
    stream_b = 0.50 * (
        np.exp(-(((warp_u - 0.34) / 0.045) ** 2))
        + np.exp(-(((warp_u - 0.66) / 0.045) ** 2))
    )
    shimmer = 0.94 + 0.06 * np.sin(2.0 * pi * (v * 2.0 + 0.15 * macro))

    violet_edge = _hex("4832a8")
    base = _hex(base_hex)
    pearl_core = _hex("dcd6ff")

    col = violet_edge * (1.0 - core_ribbon[..., None]) + base * core_ribbon[..., None]
    filaments = np.clip(0.70 * stream_a + 0.38 * stream_b, 0.0, 0.80)
    col = col * shimmer[..., None] + (pearl_core - col) * filaments[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.06)))
    normal = _height_to_normal(0.5 + 0.05 * filaments, strength=1.0)
    return albedo, orm, normal


def _load_clean_symmetrical_celestia_face():
    """Load Nano Banana Pro v39_face.png, remove the wrong right-side cybernetic eye via clean
    feathered midline mirroring of her gorgeous natural left eye/brow, color-grade her complexion
    to Lady Celestia's luminous pale pearl-lavender tone (SourceCrops/39.jpg), and affine-register
    to outrider_eyes.gdshader Tile 3 (512x512).

    Measured landmarks in v39_face.png (1024x1024):
      - Midline x = 512.0
      - Natural viewer-left iris center:  (366.0, 452.0) -> Tile 3 (184.627, 245.146)
      - Mirrored viewer-right iris center:(658.0, 452.0) -> Tile 3 (327.373, 245.146)
      - Mouth seam center:                (512.0, 771.0) -> Tile 3 (256.000, 389.120)
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float64) / 255.0
    h_s, w_s = src.shape[:2]
    yy_s, xx_s = np.mgrid[0:h_s, 0:w_s]

    # 1. Mirror left half across exact midline x = 512.0 to cleanly erase the cybernetic eye on viewer-right
    mirrored = src[:, ::-1, :]
    # Build smooth elliptical mask covering viewer-right eye, brow, temple & socket (cx=658, cy=442)
    # while preserving natural nose, lips, chin, and subtle organic lower-face asymmetry!
    rx_m = (xx_s - 664.0) / 148.0
    ry_m = (yy_s - 446.0) / 118.0
    eye_r = np.sqrt(rx_m * rx_m + ry_m * ry_m)
    # Also softly blend the brow tail & outer socket up to x=835
    replace_m = 1.0 - _smoothstep(0.68, 1.08, eye_r)
    # Guard nose bridge midline (x < 528) strictly so nose lighting stays 100% natural
    replace_m *= _smoothstep(520.0, 558.0, xx_s)
    replace_m = cv2.GaussianBlur(replace_m.astype(np.float32), (31, 31), 7.5).astype(np.float64)

    # Match local skin brightness/color between mirrored patch and viewer-right cheek for invisible blend
    ring_m = (replace_m > 0.05) & (replace_m < 0.45)
    if np.any(ring_m):
        delta = (src[ring_m].mean(axis=0) - mirrored[ring_m].mean(axis=0)) * 0.65
        mirrored_matched = np.clip(mirrored + delta, 0.0, 1.0)
    else:
        mirrored_matched = mirrored

    clean = src * (1.0 - replace_m[..., None]) + mirrored_matched * replace_m[..., None]

    # 2. Ethereal Celestia Pearl-Lavender Color Grading (faithful to SourceCrops/39.jpg!)
    # Shift warm beige-ivory subtly into luminous cool pearl-lavender-alabaster while preserving
    # 100% photorealistic pore/skin shading and natural dark brows/lashes!
    lum = 0.299 * clean[..., 0] + 0.587 * clean[..., 1] + 0.114 * clean[..., 2]
    skin_wt = _smoothstep(0.24, 0.58, lum)
    # Cool pearl-lavender tint matrix (richer cool-violet B, balanced luminous R, slightly subdued warm G)
    cool_skin = np.stack([
        clean[..., 0] * 0.90 + 0.040 * skin_wt,
        clean[..., 1] * 0.85 + 0.025 * skin_wt,
        np.clip(clean[..., 2] * 1.04 + 0.095 * skin_wt, 0.0, 1.0),
    ], axis=-1)
    # Blend 78% toward cool pearl-lavender so she unmistakably matches 39.jpg's ethereal lavender-pearl noble look
    graded = clean * 0.22 + cool_skin * 0.78
    # Subtle luminous silver-violet tint on lips (cool mauve-plum matching 39.jpg)
    lip_mask = np.exp(-(((xx_s - 512.0) / 110.0) ** 2) - (((yy_s - 771.0) / 48.0) ** 2))
    graded = graded * (1.0 - 0.18 * lip_mask[..., None]) + np.array([0.48, 0.42, 0.60]) * (0.18 * lip_mask[..., None])
    graded = np.clip(graded, 0.0, 1.0)

    # 3. Exact 3-point affine registration onto Tile 3 (512x512) for outrider_eyes.gdshader
    src_pts = np.float32([
        [366.0, 452.0],
        [658.0, 452.0],
        [512.0, 771.0],
    ])
    dst_pts = np.float32([
        [(0.5 - 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [(0.5 + 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [0.5 * TILE,            (0.5 + 0.2600) * TILE],
    ])
    M = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        graded.astype(np.float32), M, (TILE, TILE),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.clip(warped.astype(np.float64), 0.0, 1.0)


def _paint_celestia_portrait(warped, blinked=False):
    """Composite ethereal Lady Celestia portrait into 512x512 Tile 3 (open) & Tile 11 (blinked + speaking)."""
    n = TILE
    rng = np.random.default_rng(392026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    # 1. Sample clean luminous pearl-lavender skin perimeter backdrop
    patch_forehead = warped[140:182, 212:300]
    patch_cheek_l = warped[262:340, 134:180]
    patch_cheek_r = warped[262:340, 332:378]
    patch_chin = warped[412:446, 224:288]
    base_skin = (
        0.30 * patch_forehead.mean(axis=(0, 1))
        + 0.25 * patch_cheek_l.mean(axis=(0, 1))
        + 0.25 * patch_cheek_r.mean(axis=(0, 1))
        + 0.20 * patch_chin.mean(axis=(0, 1))
    )

    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 18.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 5.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    backdrop = np.broadcast_to(base_skin, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.006 * mottle_coarse + 0.006 * mottle_med + 0.008 * pores)[..., None]

    # 2. Clean anatomical face mask excluding photo hair & ears (our sculpted 3D hair & ears frame cleanly!)
    w_curve = np.where(
        py < -0.04,
        0.280 - 0.22 * np.clip(-0.04 - py, 0.0, 0.30) ** 1.35,
        0.280 - 0.24 * np.clip(py + 0.04, 0.0, 0.42) ** 1.55,
    )
    w_curve = np.maximum(w_curve, 0.145)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.270, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.385, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.76, 0.98, face_r)

    lum = 0.299 * warped[..., 0] + 0.587 * warped[..., 1] + 0.114 * warped[..., 2]
    protect_features = (
        (1.0 - _smoothstep(0.08, 0.14, np.sqrt((ax - 0.1394) ** 2 + (py + 0.038) ** 2)))
        + (1.0 - _smoothstep(0.11, 0.17, np.sqrt(px ** 2 + ((py - 0.258) / 0.65) ** 2)))
        + (1.0 - _smoothstep(0.05, 0.09, np.sqrt(px ** 2 + ((py - 0.145) / 0.70) ** 2)))
    )
    protect_features = np.clip(protect_features, 0.0, 1.0)
    dark_hair = _smoothstep(0.40, 0.24, lum) * (1.0 - protect_features) * _smoothstep(-0.08, -0.20, py - 0.18 * ax)
    dark_hair = cv2.GaussianBlur(dark_hair.astype(np.float32), (11, 11), 2.8).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_hair * 1.45, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # 3. Luminous Silver-Violet Eye Halo & Subtle Aristocratic Celestial Cheek/Temple Contouring (39.jpg!)
    ex = ax - 0.1394
    ey = py + 0.0212
    # Subtle sculpted violet eyeshadow & cool plum temple/cheek contour lines (matching SourceCrops/39.jpg)
    shadow_m = np.exp(-((ex / 0.088) ** 2) - (((ey + 0.012) / 0.044) ** 2)) * _smoothstep(0.034, 0.058, np.sqrt(ex * ex + ey * ey))
    cheek_mark = np.zeros((n, n), dtype=np.float64)
    for sign in (-1.0, 1.0):
        def _pt(u_p, v_p):
            return (round((0.5 + sign * u_p) * n), round((0.5 + v_p) * n))

        # Delicate silver-violet celestial cheek contour curve under outer cheekbone (39.jpg!)
        arc1 = np.array([
            _pt(0.248, -0.015), _pt(0.236, 0.042), _pt(0.208, 0.095), _pt(0.174, 0.138),
        ], dtype=np.int32)
        arc2 = np.array([
            _pt(0.238, -0.068), _pt(0.254, -0.022), _pt(0.246, 0.036),
        ], dtype=np.int32)
        cv2.polylines(cheek_mark, [arc1], False, 0.55, thickness=2, lineType=cv2.LINE_AA)
        cv2.polylines(cheek_mark, [arc2], False, 0.38, thickness=1, lineType=cv2.LINE_AA)
    cheek_mark = cv2.GaussianBlur(cheek_mark.astype(np.float32), (5, 5), 1.2).astype(np.float64)

    violet_tint = _hex("483872")
    img = img * (1.0 - 0.18 * shadow_m[..., None]) + violet_tint * (0.18 * shadow_m[..., None])
    img = img * (1.0 - 0.22 * cheek_mark[..., None]) + violet_tint * (0.22 * cheek_mark[..., None])

    # Enhance luminous silver-indigo outer iris halo (just outside outrider_eyes's small 0.031 brown core!)
    iris_r = np.sqrt(ex * ex + ey * ey)
    iris_ring = _smoothstep(0.018, 0.030, iris_r) * (1.0 - _smoothstep(0.036, 0.052, iris_r)) * (1.0 - _smoothstep(0.018, 0.030, np.abs(ey)))
    silver_iris = _hex("c4cef4")
    img = img * (1.0 - 0.52 * iris_ring[..., None]) + silver_iris * (0.52 * iris_ring[..., None])

    # 4. Tile 11: Synthesize Photo-Matched Blinked Eyelids + Softly Parted Speaking Mouth
    if blinked:
        lid_patch = np.roll(img, shift=15, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (9, 9), 2.2).astype(np.float64)
        lid_tex = 0.65 * lid_patch + 0.35 * lid_smooth

        u_eye = np.clip(ex / 0.072, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.84, 1.06, np.abs(ex) / 0.072)
        lid_up = -0.029 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.68) - 0.004 * u_eye
        lid_lo = +0.024 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) - 0.004 * u_eye
        cover = in_x * _smoothstep(lid_up - 0.008, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.005, lid_lo + 0.008, ey))
        cover = cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.6).astype(np.float64)
        lid_dome = in_x * np.exp(-((ey + 0.009) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.022 * lid_dome[..., None] * np.array([0.88, 0.85, 1.0]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0095 - 0.0075 * u_eye * u_eye - 0.003 * u_eye
        lash_w = 0.0038 * (0.78 + 0.42 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([22.0, 18.0, 34.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.86 * closed_lash[..., None]) + lash_col * (0.86 * closed_lash[..., None])

        # Softly parted speaking mouth warped from her own real photo lips
        mouth_w = np.exp(-((px / 0.105) ** 2))
        upper_zone = _smoothstep(0.205, 0.242, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.320, 0.355, py)) * mouth_w
        dy_shift = (+5.5 * upper_zone - 10.0 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(img.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float64)

        u_lip = np.clip(px / 0.096, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.74, 0.98, np.abs(u_lip))
        up_inner = 0.248 + 0.011 * (u_lip ** 2)
        lo_inner = 0.280 - 0.022 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        cavity_col = np.array([38.0, 24.0, 48.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.257, 0.265, py)) * (1.0 - _smoothstep(0.48, 0.72, np.abs(u_lip)))
        teeth_shade = 0.74 + 0.22 * _smoothstep(0.248, 0.258, py)
        teeth_col = (np.array([204.0, 200.0, 218.0]) / 255.0) * teeth_shade[..., None]
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = parted * (1.0 - 0.66 * teeth_m[..., None]) + teeth_col * (0.66 * teeth_m[..., None])

        mouth_blend = np.exp(-((px / 0.145) ** 2) - (((py - 0.266) / 0.088) ** 2))
        mouth_blend = _smoothstep(0.08, 0.55, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # 5. Photo-derived skin micro-relief normal & physically balanced ORM
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.1, -0.18, 0.18)

    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    lip_sheen = np.exp(-(px / 0.085) ** 2 - ((py - 0.264) / 0.030) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    skin_height = 0.5 + 0.062 * highpass + 0.020 * pores
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under, 0.85, 1.0)
    skin_rough = np.clip(0.46 + 0.04 * pores - 0.06 * (hi_forehead + nose_tip_hi) - 0.08 * lip_sheen, 0.32, 0.62)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.5), base_skin


def _make_hand_skin_tile(seed, ref_skin):
    """Smooth luminous pearl-lavender skin tile (Tile 8) calibrated to match Orbital's rendered luminance."""
    rng = np.random.default_rng(seed)
    n = TILE
    mottle = _tile_noise(rng, n, (3, 6, 12))
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    pores /= (np.std(pores) + 1e-6)

    # Calibrated to match outrider_eyes.gdshader's rendered luminance (arborist * 0.79 + ALBEDO*0.64 + EMISSION*0.25)
    base = np.clip(ref_skin * np.array([0.84, 0.83, 0.86]), 0.0, 1.0)
    albedo = np.clip(base * (1.0 + 0.018 * mottle + 0.008 * pores)[..., None], 0.0, 1.0)
    ao = np.clip(0.97 + 0.02 * mottle, 0.90, 1.0)
    rough = np.clip(0.48 + 0.04 * pores + 0.02 * mottle, 0.38, 0.60)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.03 * mottle + 0.018 * pores
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.2)


def _gimp_lookdev_pass(path_albedo):
    """Non-destructive GIMP 3.2 Python-Fu GEGL unsharp-mask look-dev pass (2048x1536 RGB)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v39_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'celestia-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.10)\n"
        "c1.set_property('scale', 0.22)\n"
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
            timeout=45,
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
                return True
            tmp_out.unlink(missing_ok=True)
    except Exception:
        tmp_out.unlink(missing_ok=True)
    return False


def _lookdev_clarity_pass(tiles_a):
    """Apply subtle photographic unsharp-mask clarity polish on textile, gold & crystal tiles."""
    for idx in (0, 1, 2, 5, 7, 9, 10):
        arr = tiles_a[idx].astype(np.float32)
        blur = cv2.GaussianBlur(arr, (0, 0), 1.15)
        tiles_a[idx] = np.clip(arr + 0.24 * (arr - blur), 0.0, 1.0).astype(np.float64)


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    twill_detail = _load_tile_gray(NANO_TWILL)
    brass_detail = _load_tile_gray(NANO_BRASS)
    warped_face = _load_clean_symmetrical_celestia_face()

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_celestial_silk_twill(3900, "1e1a32", "372b59", 0.68, True, twill_detail)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_plum_astrolabe_brocade(3901, "3b2f60", twill_detail)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_hammered_gold(3902, "cca668", brass_detail)
    tiles_a[3], tiles_o[3], tiles_n[3], ref_skin = _paint_celestia_portrait(warped_face, blinked=False)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_gravity_ribbon_glow(3904, "8470f2")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_celestial_silver(3905, "c4cbe0")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_hair_tile(3906, "161322")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_amethyst_silk_lining(3907, "4d3978")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_hand_skin_tile(3908, ref_skin)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_amethyst_crystal(3909, "4a2596")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_tabard_velvet(3910, "241d3c", twill_detail)
    tiles_a[11], tiles_o[11], tiles_n[11], _ = _paint_celestia_portrait(warped_face, blinked=True)

    _lookdev_clarity_pass(tiles_a)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v39_albedo.png")
    p_orm = _save(tiles_o, "v39_orm.png")
    p_normal = _save(tiles_n, "v39_normal.png")

    print(
        f"PAINTED_V39_ATLAS albedo={p_albedo} orm={p_orm} normal={p_normal} "
        f"nano_twill={twill_detail is not None} nano_brass={brass_detail is not None} clarity_lookdev=True",
        flush=True,
    )


if __name__ == "__main__":
    build_atlas()
