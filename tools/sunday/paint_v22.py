"""Reproducible 2048x1536 (512x512 per tile) photorealistic industrial PBR atlas for #22 Foreman Garrick.

Team 2 — Forge Meridian Wave 8 Masterpiece Rebuild (Priya Nair)
"Garrick built the first swing bridge between two moving stations."

Blends all 4 seamless Nano Banana Pro PBR swatches (`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`,
`pbr_saddle_leather.png`, `pbr_wool_twill.png`) + chipped safety-copper paint, riveted weld-bead normal
relief, dark polarized welding-glass visor with subtle warm-cyan HUD telemetry reflection (ZERO cartoon
eyes!), corrugated braided coolant hoses, and GIMP 3.2 GEGL look-dev polish into:
    tools/sunday/textures/v22_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v22_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v22_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #22 Foreman Garrick ("The Orbital Constructor"):
    0  : Weathered oil-stained heavy waxed welder's canvas & leather hem trim (pbr_wool_twill + pbr_saddle_leather)
    1  : Warm weathered brushed titanium-tan heavy orbital armor plates + weld seams & rivets (pbr_brushed_titanium)
    2  : Burnished weathered safety-copper / hammered bronze hydraulics, cuffs & bolts (pbr_hammered_brass)
    3  : Refined brushed titanium & weathered copper-bronze sealed EVA helmet shell (pbr_brushed_titanium + brass)
    4  : Luminous ice-cyan telemetry core, status nodes, wrist diagnostic & work-lamp lens (Pilot light)
    5  : Heavy forged satin gunmetal steel roll-cage, knuckles, ab plates & spanners (pbr_brushed_titanium)
    6  : Ribbed dark charcoal-slate pressurized EVA thermal undersuit & cleated boot soles (pbr_wool_twill)
    7  : Rich weathered oil-stained saddle-brown work leather harness, belt, pouches & gauntlets (pbr_saddle_leather)
    8  : High-relief corrugated rust-copper braided flexible coolant/breathing hoses (pbr_wool_twill + brass)
    9  : Dark polarized curved welding-glass visor w/ cool specular sweep & subtle warm-cyan HUD telemetry (ZERO eyes!)
    10 : Oiled soot-charcoal heavy canvas inner welder's apron & shoulder tarp lining (pbr_wool_twill)
    11 : Chipped industrial safety-copper over dark steel (crest stripe, shin bumpers, fins — titanium + brass)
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
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _load_nano_pbr(filename):
    """Load a 512x512 seamless Nano Banana Pro PBR swatch -> (rgb, norm_lum, highpass)."""
    p = NANO_DIR / filename
    if not p.is_file():
        return None, None, None
    im = Image.open(p).convert("RGB")
    if im.size != (TILE, TILE):
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
    rgb = np.asarray(im, dtype=np.float64) / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mean_l = max(float(lum.mean()), 1e-4)
    norm_lum = lum / mean_l
    pad = 48
    padded = np.pad(lum.astype(np.float32), pad, mode="wrap")
    blur = cv2.GaussianBlur(padded, (21, 21), 5.0)[pad:-pad, pad:-pad].astype(np.float64)
    hp = (lum - blur) / (float(np.std(lum - blur)) + 1e-6)
    return rgb, norm_lum, hp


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


def _height_to_normal(height, strength=2.8):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_canvas_apron_tile(seed, base_hex="4a443c", oil_hex="241f1b", lining=False):
    """Weathered oil-stained heavy waxed welder's canvas (Tile 0 & Tile 10) blended with
    pbr_wool_twill.png + pbr_saddle_leather.png scuff patina, weld-spark scorches, and stitched seams.
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 82.0 + v * 26.0)) * 0.55 + np.sin(2.0 * pi * (v * 82.0 - u * 26.0)) * 0.45
    canvas_grid = np.sin(2.0 * pi * u * 104.0) * np.cos(2.0 * pi * v * 104.0)
    drape = 0.55 * macro + 0.30 * med

    c_base = _hex(base_hex)
    c_oil = _hex(oil_hex)
    c_warm = _hex("685540")
    c_scorch = _hex("1d1815")

    # Oil stains & lower-hem work grime concentrated organically across the tarp/apron
    oil_mask = _smoothstep(0.10, 0.78, -0.52 * macro + 0.34 * med + (0.28 * v if not lining else 0.12 * v))
    warm_wear = _smoothstep(0.12, 0.65, 0.55 * macro + 0.25 * med) * (0.28 if not lining else 0.12)

    albedo = c_base * (1.0 - 0.55 * oil_mask[..., None]) + c_oil * (0.55 * oil_mask[..., None])
    albedo = albedo * (1.0 - warm_wear[..., None]) + c_warm * warm_wear[..., None]

    # Subtle weld-spatter & spark scorch speckles on outer welder's apron/tarp
    scorch = np.zeros((n, n), dtype=np.float64)
    if not lining:
        for _ in range(28):
            sx, sy = rng.uniform(24, n - 24, 2)
            sr = rng.uniform(3.5, 13.0)
            scorch += np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2.0 * sr * sr)) * rng.uniform(0.22, 0.55)
        scorch = np.clip(scorch, 0.0, 0.75)
        albedo = albedo * (1.0 - 0.58 * scorch[..., None]) + c_scorch * (0.58 * scorch[..., None])

    albedo = np.clip(albedo * (0.98 + 0.06 * drape + 0.025 * twill + 0.015 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.12 * oil_mask + 0.04 * drape + 0.02 * twill, 0.70, 1.0)
    rough = np.clip((0.86 if lining else 0.80) - 0.14 * oil_mask + 0.05 * med + 0.02 * fine, 0.54, 0.96)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.5 + 0.08 * twill + 0.06 * canvas_grid + 0.06 * drape + 0.02 * fine

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        t_mod = np.clip(0.62 + 0.38 * twill_lum, 0.70, 1.28)
        albedo = np.clip(albedo * t_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * twill_lum, 0.74, 1.02), 0.68, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.52, 0.96)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.16 * twill_hp + 0.09 * (twill_lum - 1.0), 0.0, 1.0)

    # Reinforced saddle-leather stitched hem border & copper rivets along lower edge on outer Tile 0!
    if not lining:
        _, lth_lum, lth_hp = _load_nano_pbr("pbr_saddle_leather.png")
        hem = _smoothstep(0.85, 0.875, v)
        c_lth = _hex("68442b")
        if lth_lum is not None:
            lth_col = np.clip(c_lth * np.clip(0.65 + 0.35 * lth_lum, 0.72, 1.25)[..., None], 0.0, 1.0)
        else:
            lth_col = np.broadcast_to(c_lth, (n, n, 3)).copy()
        albedo = albedo * (1.0 - hem[..., None]) + lth_col * hem[..., None]
        rough = rough * (1.0 - hem) + 0.56 * hem
        height = height + 0.14 * hem + (0.07 * lth_hp * hem if lth_hp is not None else 0.0)

        # Heavy copper-thread double saddle-stitching & brass hem rivets
        stitch = np.zeros((n, n), dtype=np.float64)
        for yi in (round(0.875 * n), round(0.955 * n)):
            for k in range(0, n, 14):
                cv2.line(stitch, (k + 2, yi), (min(n - 1, k + 9), yi), 0.90, thickness=2, lineType=cv2.LINE_AA)
        for rx_i in range(32, n, 64):
            cv2.circle(stitch, (rx_i, round(0.915 * n)), 6, 1.0, thickness=-1, lineType=cv2.LINE_AA)
        c_cop = _hex("b87a48")
        albedo = np.clip(albedo * (1.0 - 0.82 * stitch[..., None]) + c_cop * (0.82 * stitch[..., None]), 0.0, 1.0)
        rough = np.clip(rough * (1.0 - 0.55 * stitch) + 0.32 * stitch, 0.24, 0.96)
        metal = np.clip(metal + 0.72 * stitch, 0.02, 0.82)
        height = height + 0.22 * stitch

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_titanium_armor_tile(seed, base_hex="a59c8b", refined=False):
    """Warm weathered brushed titanium-tan heavy orbital construction armor plate (Tile 1 & Tile 3).

    Blended with Nano Banana pbr_brushed_titanium.png + pbr_hammered_brass.png micro-copper flecks,
    panel weld seams, corner rivet bosses, chipped safety-copper primer peeks, and oil streaks!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    brush = np.sin(2.0 * pi * (v * 88.0 + 0.03 * macro)) * 0.24 + np.sin(2.0 * pi * v * 172.0) * 0.10

    c_base = _hex(base_hex)
    c_grime = _hex("5e5548")
    c_steel = _hex("c5c9cc")
    c_copper = _hex("a8633b")

    # Directional scratches exposing brighter bare machined titanium underneath
    scratches = np.zeros((n, n), dtype=np.float64)
    n_sc = 28 if refined else 46
    for _ in range(n_sc):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        length = rng.uniform(n * 0.05, n * (0.16 if refined else 0.24))
        width = rng.uniform(0.6, 1.3)
        scratches += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.28, 0.72)
    scratches = np.clip(scratches, 0.0, 1.0)

    # Subtle grime & subtle chipped safety-copper primer peeks along panel wear zones
    patina = np.clip(-0.42 * macro + 0.26 * med, 0.0, 0.42 if not refined else 0.24)
    chip_mask = _smoothstep(0.68, 0.84, 0.52 * macro + 0.48 * med) * (0.22 if refined else 0.48)

    albedo = c_base * (1.0 - 0.55 * patina[..., None]) + c_grime * (0.55 * patina[..., None])
    albedo = albedo * (1.0 - 0.55 * chip_mask[..., None]) + c_copper * (0.55 * chip_mask[..., None])
    albedo = albedo * (0.98 + 0.05 * macro + 0.025 * med + 0.018 * brush + 0.01 * fine)[..., None]
    albedo = np.clip(albedo + scratches[..., None] * (c_steel - albedo) * 0.42, 0.0, 1.0)

    ao = np.clip(0.96 - 0.14 * patina - 0.08 * scratches, 0.72, 1.0)
    rough = np.clip((0.33 if refined else 0.37) + 0.12 * patina - 0.11 * scratches + 0.025 * med, 0.18, 0.60)
    metal = np.clip((0.78 if refined else 0.74) - 0.16 * patina + 0.14 * scratches + 0.08 * chip_mask, 0.45, 0.94)
    # Silky machined brushed aerospace titanium relief (eliminates rough orange-peel specular in close-ups!)
    height = 0.50 + (0.014 if refined else 0.024) * macro + (0.018 if refined else 0.024) * brush - 0.09 * scratches + 0.008 * fine

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        wt = 0.20 if refined else 0.28
        t_mod = np.clip((1.0 - wt) + wt * ti_lum, 0.80, 1.20)
        albedo = np.clip(albedo * t_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.91 + 0.09 * ti_lum, 0.80, 1.02), 0.72, 1.0)
        rough = np.clip(rough - 0.026 * ti_hp, 0.16, 0.62)
        hp_w = 0.18 if refined else 0.34
        height = (1.0 - hp_w) * height + hp_w * np.clip(0.5 + (0.055 if refined else 0.095) * ti_hp + 0.03 * (ti_lum - 1.0), 0.0, 1.0)

    # Riveted panel seams & subtle weld-bead normal relief on heavy plate armor (Tile 1)
    if not refined:
        seam = np.zeros((n, n), dtype=np.float64)
        rivet = np.zeros((n, n), dtype=np.float64)
        # Clean seamless recessed armor panel joints at edges and mid-span
        for pos in (4, n // 2, n - 5):
            cv2.line(seam, (0, pos), (n - 1, pos), 0.85, thickness=2, lineType=cv2.LINE_AA)
            cv2.line(seam, (pos, 0), (pos, n - 1), 0.75, thickness=2, lineType=cv2.LINE_AA)
        # Raised weld-beads & industrial rivets flanking the armor seams
        for py in (22, n // 2 - 18, n // 2 + 18, n - 23):
            for px in range(28, n, 64):
                cv2.circle(rivet, (px, py), 4, 0.92, thickness=-1, lineType=cv2.LINE_AA)
        seam_blur = cv2.GaussianBlur(seam.astype(np.float32), (5, 5), 1.1).astype(np.float64)
        riv_blur = cv2.GaussianBlur(rivet.astype(np.float32), (5, 5), 1.0).astype(np.float64)
        albedo = np.clip(albedo * (1.0 - 0.34 * seam_blur[..., None]) + 0.08 * riv_blur[..., None], 0.0, 1.0)
        ao = np.clip(ao * (1.0 - 0.32 * seam_blur) + 0.04 * riv_blur, 0.52, 1.0)
        rough = np.clip(rough + 0.14 * seam_blur - 0.08 * riv_blur, 0.18, 0.72)
        height = height - 0.24 * seam_blur + 0.20 * riv_blur
    else:
        # Subtle fine machined bevel sheen for the helmet shell (Tile 3) + micro brass warmth
        _, br_lum, _ = _load_nano_pbr("pbr_hammered_brass.png")
        if br_lum is not None:
            albedo = np.clip(albedo * np.clip(0.95 + 0.05 * br_lum, 0.93, 1.07)[..., None], 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.25 if refined else 1.85)


def _make_copper_bronze_tile(seed, base_hex="bc7847", patina_hex="4a3222", rough_base=0.31, metal_val=0.88):
    """Burnished weathered safety-copper / hammered bronze (Tile 2) blended with pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 36))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    brush = np.sin(2.0 * pi * (v * 64.0 + 0.05 * macro)) * 0.20 + np.cos(2.0 * pi * u * 32.0) * 0.08

    c_base = _hex(base_hex)
    c_pat = _hex(patina_hex)
    patina = np.clip(-0.42 * macro + 0.24 * med, 0.0, 0.36)
    albedo = c_base * (1.0 - patina[..., None]) + c_pat * patina[..., None]
    albedo = np.clip(albedo * (1.0 + 0.06 * macro + 0.03 * med + 0.015 * fine + 0.02 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.14 * patina + 0.03 * macro, 0.70, 1.0)
    rough = np.clip(rough_base + 0.16 * patina + 0.04 * med + 0.02 * fine, 0.20, 0.60)
    metal = np.clip(metal_val - 0.22 * patina, 0.50, 0.95)
    height = 0.5 + 0.05 * macro + 0.04 * med + 0.025 * brush + 0.015 * fine

    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        b_mod = np.clip(0.68 + 0.32 * brass_lum, 0.75, 1.25)
        albedo = np.clip(albedo * b_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * brass_lum, 0.76, 1.02), 0.68, 1.0)
        rough = np.clip(rough - 0.034 * brass_hp, 0.18, 0.62)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.15 * brass_hp + 0.08 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_chipped_safety_copper_tile(seed):
    """Chipped industrial safety-copper paint over dark forged steel with riveted weld beads (Tile 11).

    Blends pbr_hammered_brass.png + pbr_brushed_titanium.png for authentic orbital construction wear!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 22, 36))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)

    c_paint = _hex("a3683f")
    c_paint_hi = _hex("c48454")
    c_steel = _hex("687079")
    c_soot = _hex("362d26")

    # Sharp paint-chip edge mask exposing raw brushed titanium-steel underneath
    chip_field = 0.58 * macro + 0.42 * med + 0.08 * fine
    bare_steel = _smoothstep(0.24, 0.34, chip_field)
    chip_lip = _smoothstep(0.20, 0.28, chip_field) * (1.0 - _smoothstep(0.28, 0.36, chip_field))
    soot = np.clip(-0.55 * macro + 0.25 * med, 0.0, 0.38)

    paint_col = c_paint * (1.0 - 0.35 * np.clip(med, 0.0, 1.0)[..., None]) + c_paint_hi * (0.35 * np.clip(med, 0.0, 1.0)[..., None])
    paint_col = paint_col * (1.0 - 0.55 * soot[..., None]) + c_soot * (0.55 * soot[..., None])

    albedo = paint_col * (1.0 - bare_steel[..., None]) + c_steel * bare_steel[..., None]
    albedo = np.clip(albedo + 0.09 * chip_lip[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.16 * soot - 0.12 * chip_lip, 0.68, 1.0)
    rough = np.clip(0.48 * (1.0 - bare_steel) + 0.26 * bare_steel + 0.12 * soot, 0.20, 0.70)
    metal = np.clip(0.42 * (1.0 - bare_steel) + 0.86 * bare_steel - 0.14 * soot, 0.24, 0.94)
    height = 0.54 - 0.16 * bare_steel + 0.06 * chip_lip + 0.04 * med

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    _, br_lum, br_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if ti_lum is not None and br_lum is not None:
        mix_lum = br_lum * (1.0 - bare_steel) + ti_lum * bare_steel
        mix_hp = br_hp * (1.0 - bare_steel) + ti_hp * bare_steel
        albedo = np.clip(albedo * np.clip(0.70 + 0.30 * mix_lum, 0.76, 1.24)[..., None], 0.0, 1.0)
        height = 0.45 * height + 0.55 * np.clip(0.5 + 0.15 * mix_hp, 0.0, 1.0)

    # Diagonal weld-seam line + bead ripples
    weld = np.zeros((n, n), dtype=np.float64)
    for k in range(0, n, 12):
        cv2.circle(weld, (k, round(0.14 * n + 2.5 * sin(k * 0.15))), 4, 0.85, thickness=-1, lineType=cv2.LINE_AA)
        cv2.circle(weld, (k, round(0.86 * n + 2.5 * cos(k * 0.15))), 4, 0.85, thickness=-1, lineType=cv2.LINE_AA)
    weld = cv2.GaussianBlur(weld.astype(np.float32), (5, 5), 1.0).astype(np.float64)
    height = height + 0.20 * weld
    albedo = np.clip(albedo * (1.0 - 0.15 * weld[..., None]) + c_steel * (0.22 * weld[..., None]), 0.0, 1.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_gunmetal_steel_tile(seed, base_hex="58606a"):
    """Heavy forged dark satin gunmetal steel (Tile 5) blended with pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    brush = np.sin(2.0 * pi * (v * 94.0 + 0.04 * macro)) * 0.28 + np.sin(2.0 * pi * v * 180.0) * 0.12

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.98 + 0.07 * macro + 0.03 * med + 0.022 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.76, 1.0)
    rough = np.clip(0.35 + 0.07 * med - 0.03 * brush, 0.20, 0.56)
    metal = np.full((n, n), 0.84, dtype=np.float64)
    height = 0.5 + 0.05 * macro + 0.03 * brush + 0.03 * med

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        albedo = np.clip(albedo * np.clip(0.68 + 0.32 * ti_lum, 0.74, 1.24)[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * ti_lum, 0.76, 1.02), 0.72, 1.0)
        rough = np.clip(rough - 0.036 * ti_hp, 0.18, 0.58)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.15 * ti_hp + 0.08 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.7)


def _make_ribbed_undersuit_tile(seed, base_hex="32373f"):
    """Ribbed dark charcoal-slate pressurized EVA thermal undersuit & boot rubber (Tile 6)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 36))

    # Crisp horizontal pressure-suit accordion ribs + subtle ballistic weave
    ribs = np.sin(2.0 * pi * v * 26.0)
    cross = np.cos(2.0 * pi * u * 52.0) * 0.20
    rib_sharp = np.tanh(1.8 * ribs)

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.96 + 0.09 * rib_sharp + 0.05 * macro + 0.02 * cross)[..., None], 0.0, 1.0)
    ao = np.clip(0.90 + 0.10 * rib_sharp + 0.03 * macro, 0.66, 1.0)
    rough = np.clip(0.68 - 0.06 * rib_sharp + 0.06 * med, 0.48, 0.86)
    metal = np.full((n, n), 0.06, dtype=np.float64)
    height = 0.5 + 0.22 * rib_sharp + 0.04 * cross + 0.04 * macro

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        albedo = np.clip(albedo * np.clip(0.76 + 0.24 * twill_lum, 0.80, 1.18)[..., None], 0.0, 1.0)
        height = 0.65 * height + 0.35 * np.clip(0.5 + 0.14 * twill_hp, 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_saddle_leather_tile(seed, base_hex="6e492f"):
    """Rich weathered oil-stained saddle-brown work leather (Tile 7) blended with pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    c0 = _hex(base_hex)
    c_oil = _hex("3b2618")
    oil = np.clip(-0.48 * macro + 0.28 * med, 0.0, 0.42)
    albedo = c0 * (1.0 - 0.55 * oil[..., None]) + c_oil * (0.55 * oil[..., None])
    albedo = np.clip(albedo * (0.99 + 0.07 * macro + 0.04 * med + 0.02 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.94 - 0.10 * oil + 0.04 * macro, 0.74, 1.0)
    rough = np.clip(0.56 - 0.08 * oil + 0.08 * med + 0.03 * fine, 0.34, 0.76)
    metal = np.full((n, n), 0.025, dtype=np.float64)
    height = 0.5 + 0.06 * macro + 0.04 * med + 0.02 * fine

    _, lth_lum, lth_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if lth_lum is not None:
        albedo = np.clip(albedo * np.clip(0.58 + 0.42 * lth_lum, 0.68, 1.32)[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * lth_lum, 0.72, 1.02), 0.68, 1.0)
        rough = np.clip(rough - 0.045 * lth_hp, 0.30, 0.78)
        height = 0.34 * height + 0.66 * np.clip(0.5 + 0.18 * lth_hp + 0.10 * (lth_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_corrugated_hose_tile(seed):
    """High-relief corrugated rust-copper braided flexible hydraulic/coolant hose (Tile 8).

    Blends pbr_wool_twill.png diagonal metallic overbraid + pbr_hammered_brass.png copper sheen
    with crisp repeating flexible accordion corrugation ridges!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    # Deep corrugated hose ribs along hose length (v direction in Sculpt.line UVs!)
    corrug = np.sin(2.0 * pi * v * 28.0)
    corrug_sharp = np.tanh(2.2 * corrug)
    # Fine metallic braided jacket pattern wrapping diagonally around the hose
    braid = np.sin(2.0 * pi * (u * 24.0 + v * 48.0)) * np.sin(2.0 * pi * (u * 24.0 - v * 48.0))

    c_rust = _hex("8c4433")
    c_hi = _hex("b8674b")
    c_groove = _hex("2c1713")

    crest = np.clip(0.5 + 0.5 * corrug_sharp, 0.0, 1.0)
    albedo = c_groove * (1.0 - crest[..., None]) + (
        c_rust * (1.0 - 0.35 * crest[..., None]) + c_hi * (0.35 * crest[..., None])
    ) * crest[..., None]
    albedo = np.clip(albedo * (0.96 + 0.08 * braid + 0.05 * macro)[..., None], 0.0, 1.0)

    ao = np.clip(0.56 + 0.44 * crest, 0.48, 1.0)
    rough = np.clip(0.58 - 0.16 * crest + 0.06 * braid, 0.30, 0.78)
    metal = np.clip(0.28 + 0.24 * crest + 0.10 * np.abs(braid), 0.14, 0.68)
    height = 0.5 + 0.30 * corrug_sharp + 0.06 * braid

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    _, br_lum, _ = _load_nano_pbr("pbr_hammered_brass.png")
    if twill_lum is not None:
        albedo = np.clip(albedo * np.clip(0.80 + 0.20 * twill_lum, 0.82, 1.18)[..., None], 0.0, 1.0)
        height = 0.72 * height + 0.28 * np.clip(0.5 + 0.14 * twill_hp, 0.0, 1.0)
    if br_lum is not None:
        albedo = np.clip(albedo * np.clip(0.88 + 0.14 * br_lum, 0.86, 1.16)[..., None], 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_polarized_visor_tile(seed):
    """Photorealistic curved dark polarized welding-glass visor with subtle warm-cyan HUD telemetry (Tile 9).

    ZERO cartoon eyes! Mapped onto the recessed curved helmet visor shield:
      - Deep dark obsidian-teal polarized welding glass base
      - Realistic overhead orbital bay specular reflection band sweeping across upper visor curve
      - Ultra-subtle, crisp warm-cyan internal HUD telemetry horizon bar, range ticks & corner readouts
    """
    n = TILE
    yy, xx = np.mgrid[0:n, 0:n]
    u = (xx + 0.5) / float(n) - 0.5  # -0.5 left .. +0.5 right
    v = (yy + 0.5) / float(n) - 0.5  # -0.5 top (brow) .. +0.5 bottom (nose guard)
    r = np.sqrt((u * 1.10) ** 2 + (v * 1.25) ** 2)

    c_deep = _hex("111b24")
    c_mid = _hex("253746")
    c_spec = _hex("9db7c8")
    c_hud_cyan = _hex("48c8de")
    c_hud_warm = _hex("d8a468")

    # Smooth curved polarized glass base darkening cleanly toward edges (Fresnel recess depth)
    dome_grad = 1.0 - _smoothstep(0.18, 0.58, r)
    albedo = c_deep * (1.0 - 0.55 * dome_grad[..., None]) + c_mid * (0.55 * dome_grad[..., None])

    # Crisp curved metallic-glass specular skylight sweep across upper-left visor dome (EXACT 22.jpg!)
    spec_band = np.exp(-(((v + 0.22 - 0.14 * (u ** 2)) / 0.105) ** 2)) * (1.0 - _smoothstep(0.28, 0.46, np.abs(u)))
    spec_glint = np.exp(-(((u + 0.13) / 0.16) ** 2 + ((v + 0.22) / 0.085) ** 2))
    albedo = albedo + (c_spec - albedo) * np.clip(0.46 * spec_band + 0.34 * spec_glint, 0.0, 0.78)[..., None]

    # Subtle internal warm-cyan orbital-welder HUD telemetry reflection (NEVER cartoon eyes!)
    hud_c = np.zeros((n, n), dtype=np.float64)
    hud_w = np.zeros((n, n), dtype=np.float64)
    cx, cy = n // 2, round(0.54 * n)

    # Subtle horizontal pitch horizon & alignment reticle ticks across mid-lower visor
    cv2.line(hud_c, (round(0.18 * n), cy), (round(0.38 * n), cy), 0.72, thickness=2, lineType=cv2.LINE_AA)
    cv2.line(hud_c, (round(0.62 * n), cy), (round(0.82 * n), cy), 0.72, thickness=2, lineType=cv2.LINE_AA)
    # Fine center welding arc-alignment brackets
    for sgn in (-1, 1):
        bx = round(cx + sgn * 0.095 * n)
        cv2.line(hud_c, (bx, cy - 16), (bx, cy + 16), 0.65, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(hud_c, (bx, cy - 16), (bx - sgn * 10, cy - 16), 0.65, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(hud_c, (bx, cy + 16), (bx - sgn * 10, cy + 16), 0.65, thickness=2, lineType=cv2.LINE_AA)
    # Subtle warm-amber weld-temp bar ticks on far side corners
    for k in range(4):
        ty = round(0.40 * n + k * 14)
        cv2.line(hud_w, (round(0.15 * n), ty), (round(0.20 * n), ty), 0.78 - 0.12 * k, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(hud_w, (round(0.80 * n), ty), (round(0.85 * n), ty), 0.78 - 0.12 * k, thickness=2, lineType=cv2.LINE_AA)
    # Ultra-faint horizontal scanline micro-reflection inside glass
    scan = (0.5 + 0.5 * np.sin(2.0 * pi * yy / 6.0)) * 0.08 * dome_grad

    hud_c_soft = cv2.GaussianBlur(hud_c.astype(np.float32), (5, 5), 1.1).astype(np.float64)
    hud_w_soft = cv2.GaussianBlur(hud_w.astype(np.float32), (5, 5), 1.1).astype(np.float64)
    albedo = np.clip(
        albedo
        + c_hud_cyan * (0.28 * hud_c_soft + 0.22 * hud_c + scan)[..., None]
        + c_hud_warm * (0.24 * hud_w_soft + 0.20 * hud_w)[..., None],
        0.0, 1.0
    )

    ao = np.clip(0.90 + 0.10 * dome_grad, 0.82, 1.0)
    rough = np.clip(0.085 - 0.025 * spec_band + 0.015 * (1.0 - dome_grad), 0.055, 0.14)
    metal = np.clip(0.36 + 0.14 * spec_band, 0.28, 0.56)
    height = 0.5 + 0.04 * dome_grad
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=0.6)


def _make_cyan_telemetry_tile(seed):
    """Luminous ice-cyan / cool white-cyan reactor core, status nodes & work-lamp lens (Tile 4, Pilot light)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.28) ** 2)
    falloff = 1.0 - _smoothstep(0.14, 0.52, r)
    c_rim = _hex("38a6d8")
    c_mid = _hex("84ecff")
    c_hot = _hex("f2feff")

    col = c_rim * (1.0 - falloff[..., None]) + c_mid * falloff[..., None]
    col = col + (c_hot - col) * (0.68 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.12), np.full((n, n), 0.05)))
    return albedo, orm, _height_to_normal(0.5 + 0.12 * core, strength=1.2)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev polish (single-threaded CPU GEGL + strict pixel integrity check)."""
    if not GIMP_CONSOLE.is_file():
        return False
    orig = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.int16)
    tmp_out = path_albedo.with_name("v22_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.005 0.020) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    env = os.environ.copy()
    env["GEGL_USE_OPENCL"] = "no"
    env["GEGL_THREADS"] = "1"
    for _attempt in range(2):
        try:
            res = subprocess.run(
                [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
                capture_output=True, text=True, timeout=150, env=env
            )
            if res.returncode == 0 and tmp_out.is_file():
                im = Image.open(tmp_out).convert("RGB")
                if im.size == (TILE * 4, TILE * 3):
                    cand = np.asarray(im, dtype=np.int16)
                    im.close()
                    max_delta = int(np.abs(cand - orig).max())
                    if max_delta <= 48:
                        shutil.move(str(tmp_out), str(path_albedo))
                        return True
                    tmp_out.unlink(missing_ok=True)
                else:
                    im.close()
                    tmp_out.unlink(missing_ok=True)
        except Exception:
            tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3) — Welder's canvas apron, titanium-tan armor, weathered copper-bronze, refined helmet titanium!
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_canvas_apron_tile(2200, "4d463d", "251f1b", lining=False)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_titanium_armor_tile(2201, "a59b8a", refined=False)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_copper_bronze_tile(2202, "bc7847", "4a3222", rough_base=0.31, metal_val=0.88)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_titanium_armor_tile(2203, "a09686", refined=True)

    # Middle row (4..7) — Ice-cyan telemetry, forged gunmetal steel, ribbed charcoal undersuit, oiled saddle leather!
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_telemetry_tile(2204)
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_gunmetal_steel_tile(2205, "59616b")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_ribbed_undersuit_tile(2206, "32373f")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_saddle_leather_tile(2207, "714b30")

    # Top row (8..11) — Corrugated rust-copper hoses, dark polarized welding visor, dark canvas lining, chipped safety copper!
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_corrugated_hose_tile(2208)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_polarized_visor_tile(2209)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_canvas_apron_tile(2210, "2e2b27", "191715", lining=True)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_chipped_safety_copper_tile(2211)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v22_albedo.png")
    p_normal = _save(tiles_n, "v22_normal.png")
    p_orm = _save(tiles_o, "v22_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V22 FOREMAN GARRICK PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
