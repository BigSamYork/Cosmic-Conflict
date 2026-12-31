"""Reproducible 2048x1536 (512x512 per tile) photorealistic alien tech-surgeon PBR atlas generator
for #48 Dr. Krix ("The Multi-Limbed Tech-Weaver").

Team 2 — Forge Meridian Wave 9 Finale (Devon Briggs)
Blends ALL 4 seamless Nano Banana Pro PBR swatches (`pbr_wool_twill.png`, `pbr_saddle_leather.png`,
`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + subtle rose-taupe alien skin pores & organic
chitin micro-relief + ribbed surgical hose geometry + GIMP 3.2 GEGL look-dev polish into:
    tools/sunday/textures/v48_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v48_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v48_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #48 Dr. Krix ("The Multi-Limbed Tech-Weaver"):
    0  : Weathered parchment-khaki sleeveless tech-weaver vest & split surgeon coat panels (pbr_wool_twill.png)
    1  : Brushed surgical silver-titanium — respirator, chest regulator, dorsal pack, cuffs, greaves (pbr_brushed_titanium.png)
    2  : Aged hammered surgical brass — optical headband, micro-loupe bezels, buckles, micro-tools (pbr_hammered_brass.png)
    3  : Sculpted rose-taupe / mauve alien skin — organic pores, dermal striations & warm subsurface sheen
    4  : Luminous coral-amber diagnostic glow — alien eyes (Gaze), compact chest pulse strip & probe tip
    5  : Weathered dark slate-gunmetal alloy — respirator grilles, pack chassis, optical hinges, greave joints (pbr_brushed_titanium.png)
    6  : Corrugated matte charcoal rubber & dark technical breeches — breathing hoses, harness tubes, breeches
    7  : Oiled dark saddle leather — utility belt, circuit-tester pouches, bandolier straps (pbr_saddle_leather.png)
    8  : Weathered slate-umber tech-surgeon outer half-cape & tailored trim (pbr_wool_twill.png)
    9  : Deep glossy smoked-cyan surgical loupe optics & chest life-support display glass
    10 : Deep muted slate-burgundy matte inner half-cape & split-panel lining (pbr_wool_twill.png)
    11 : Shaded rose-plum / mauve alien chitin ridges — cranial furrows, knuckle creases, claw/nail tips
"""
from math import cos, pi, sin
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
    blur = cv2.GaussianBlur(lum.astype(np.float32), (21, 21), 5.0).astype(np.float64)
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
    ny = dy  # OpenGL +Y up (PNG top-down -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _scratches(rng, n, count=58):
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
        length = rng.uniform(n * 0.04, n * 0.20)
        width = rng.uniform(0.65, 1.40)
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.32, 0.90)
    return np.clip(acc, 0.0, 1.2)


def _make_surgeon_cloth_tile(seed, base_hex="b5a385", alt_hex="c4b396", rough_base=0.86, wear_amt=0.18):
    """Tailored medical-engineer twill weave for parchment tunic, split coat panels & slate-umber half-cape (pbr_wool_twill.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 86.0 + v * 28.0)) * 0.50 + np.sin(2.0 * pi * (v * 86.0 - u * 28.0)) * 0.50
    warp = np.sin(2.0 * pi * u * 114.0) * np.cos(2.0 * pi * v * 114.0)
    drape = 0.54 * macro + 0.30 * med

    # Subtle tailored vertical medical-coat stitch seams
    seam = np.zeros((n, n), dtype=np.float64)
    for pos in (0.25, 0.75):
        seam = np.maximum(seam, 0.46 * np.exp(-((np.abs(u - pos) / 0.0038) ** 2)))

    stain = np.clip(-macro * 0.52 + 0.25 * med, 0.0, 0.62) * wear_amt
    height = 0.5 + 0.11 * twill + 0.08 * warp + 0.07 * drape - 0.11 * seam + 0.022 * fine
    ao = np.clip(0.95 + 0.04 * drape + 0.022 * twill - 0.14 * seam - 0.10 * stain, 0.68, 1.0)
    tone = 0.99 + 0.05 * drape + 0.03 * twill + 0.018 * med + 0.014 * fine - 0.11 * seam

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.30 * (drape + 0.42), 0.0, 0.42)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] * (1.0 - 0.34 * stain[..., None]), 0.0, 1.0)

    rough = np.clip(rough_base - 0.10 * stain - 0.03 * sheen_m + 0.045 * med - 0.02 * twill + 0.07 * seam, 0.64, 0.96)
    metal = np.full((n, n), 0.02, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.74 + 0.26 * twill_lum, 0.78, 1.22)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.90 + 0.10 * twill_lum, 0.80, 1.02), 0.68, 1.0)
        rough = np.clip(rough - 0.022 * twill_hp, 0.66, 0.96)
        height = 0.46 * height + 0.54 * np.clip(0.5 + 0.14 * twill_hp + 0.08 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_titanium_tile(seed, base_hex="a8b0b6", rough_base=0.35, metal_base=0.78,
                        panel_lines=True, wear_amt=0.14, grime_amt=0.18):
    """Brushed surgical silver-titanium or dark slate-gunmetal hardware (pbr_brushed_titanium.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    scr = _scratches(rng, n, count=56)

    brush = np.sin(2.0 * pi * (v * 144.0 + 0.04 * macro)) * 0.12 + np.sin(2.0 * pi * (u * 26.0 + v * 72.0)) * 0.05

    seam = np.zeros((n, n), dtype=np.float64)
    bevel_hi = np.zeros((n, n), dtype=np.float64)
    bolt_recess = np.zeros((n, n), dtype=np.float64)
    bolt_head = np.zeros((n, n), dtype=np.float64)
    if panel_lines:
        for pos in (0.14, 0.86):
            d_v = np.abs(v - pos)
            seam = np.maximum(seam, 0.70 * np.exp(-((d_v / 0.0040) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.62 * np.exp(-(((v - (pos + 0.007)) / 0.0056) ** 2)))
        for pos in (0.10, 0.90):
            d_u = np.abs(u - pos)
            seam = np.maximum(seam, 0.56 * np.exp(-((d_u / 0.0038) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.52 * np.exp(-(((u - (pos + 0.006)) / 0.0052) ** 2)))
        for rx_p in (0.18, 0.82):
            for ry_p in (0.20, 0.80):
                du_b = u - rx_p
                dv_b = v - ry_p
                r_d = np.sqrt(du_b * du_b + dv_b * dv_b)
                bolt_recess = np.maximum(bolt_recess, 0.78 * np.exp(-(((r_d - 0.012) / 0.0030) ** 2)))
                bolt_head = np.maximum(bolt_head, 0.74 * np.exp(-((r_d / 0.0080) ** 2)))

    grime = np.clip(-macro * 0.34 + 0.16 * med + 0.40 * seam + 0.34 * bolt_recess, 0.0, 0.72)
    base = _hex(base_hex)
    bare_hi = np.clip(base * 1.22 + np.array([0.08, 0.085, 0.09]), 0.0, 1.0)
    grime_col = np.array([0.16, 0.15, 0.14])

    ao = np.clip(0.96 - 0.12 * grime - 0.30 * seam - 0.26 * bolt_recess - 0.04 * scr, 0.52, 1.0)
    tone = 0.99 + 0.05 * macro + 0.025 * brush + 0.014 * fine - 0.18 * seam
    albedo = base * tone[..., None] * ao[..., None]
    albedo = albedo * (1.0 - grime_amt * grime[..., None]) + grime_col * (grime_amt * grime[..., None])
    edge_mix = np.clip(wear_amt * scr + 0.18 * bevel_hi + 0.24 * bolt_head, 0.0, 0.62)
    albedo = np.clip(albedo * (1.0 - edge_mix[..., None]) + bare_hi * edge_mix[..., None], 0.0, 1.0)

    rough = np.clip(
        rough_base + 0.12 * grime - 0.08 * scr - 0.05 * bevel_hi
        + 0.16 * seam + 0.14 * bolt_recess - 0.08 * bolt_head + 0.02 * fine,
        0.18, 0.78,
    )
    metal = np.clip(
        metal_base - 0.14 * grime + 0.10 * scr + 0.08 * bolt_head - 0.22 * seam,
        0.24, 0.94,
    )
    height = (
        0.52 + 0.042 * macro + 0.032 * brush - 0.24 * seam - 0.22 * bolt_recess
        + 0.12 * bolt_head + 0.07 * bevel_hi - 0.08 * scr + 0.014 * fine
    )

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        ti_mod = np.clip(0.58 + 0.42 * ti_lum, 0.68, 1.32)
        albedo = np.clip(albedo * ti_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * ti_lum, 0.74, 1.02), 0.50, 1.0)
        rough = np.clip(rough + 0.045 * np.clip(1.0 - ti_lum, -0.30, 0.40) - 0.02 * ti_hp, 0.18, 0.78)
        height = 0.44 * height + 0.56 * np.clip(0.5 + 0.18 * ti_hp + 0.10 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_brass_tile(seed, base_hex="c49a56"):
    """Aged hammered surgical brass for optical headband, micro-loupes, buckles & instruments (pbr_hammered_brass.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 120.0 + 0.05 * macro)) * 0.13
    patina = np.clip(-macro * 0.34 + 0.18 * med, 0.0, 0.50)

    base = _hex(base_hex)
    ao = np.clip(0.95 - 0.11 * patina, 0.72, 1.0)
    albedo = np.clip(
        base * (0.99 + 0.055 * macro + 0.03 * brush)[..., None] * ao[..., None]
        + patina[..., None] * np.array([-0.05, -0.035, -0.02]),
        0.0, 1.0,
    )
    rough = np.clip(0.30 + 0.14 * patina + 0.02 * brush, 0.18, 0.56)
    metal = np.clip(0.88 - 0.10 * patina, 0.64, 0.96)
    height = 0.52 + 0.055 * macro + 0.045 * brush

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.58 + 0.42 * brass_lum, 0.66, 1.34)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        b_mean = np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)
        albedo = np.clip(0.68 * albedo + 0.32 * np.clip(brass_rgb * (base / b_mean), 0.0, 1.0), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.85 + 0.15 * brass_lum, 0.74, 1.04), 0.70, 1.0)
        rough = np.clip(rough + 0.055 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.18, 0.58)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.17 * brass_hp + 0.13 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_saddle_leather_tile(seed, base_hex="5c4330"):
    """Oiled dark saddle leather for utility belt, circuit-tester pouches & bandolier straps (pbr_saddle_leather.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.70 * tinted + 0.30 * (base * np.clip(0.56 + 0.44 * l_lum, 0.58, 1.36)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.38, 0.0, 0.28)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.05, 0.038, 0.025]), 0.0, 1.0)
        ao = np.clip(0.85 + 0.15 * l_lum, 0.64, 1.0)
        rough = np.clip(0.58 - 0.11 * burnish + 0.11 * np.clip(1.0 - l_lum, 0.0, 0.58) - 0.025 * l_hp, 0.36, 0.84)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        height = np.clip(0.52 + 0.19 * l_hp + 0.15 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.5)
    macro = _tile_noise(rng, n, (2, 4, 8))
    return (
        np.clip(base * (0.98 + 0.07 * macro)[..., None], 0.0, 1.0),
        np.dstack((np.full((n, n), 0.90), np.full((n, n), 0.60), np.full((n, n), 0.04))),
        _height_to_normal(0.5 + 0.08 * macro, strength=2.6),
    )


def _make_alien_skin_tile(seed, base_hex="9e7b82", shadow_hex="785963", rough_base=0.52, pore_strength=1.0):
    """Sculpted rose-taupe / mauve-chitin alien skin with realistic micro-pores, dermal striations & organic sheen."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 14, 24))
    hi = _tile_noise(rng, n, (24, 40, 64))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    # Organic dermal pores & subtle alien chitin micro-pebble cells
    pores_raw = (
        np.sin(2.0 * pi * (u * 54.0 + 0.14 * med)) * np.cos(2.0 * pi * (v * 54.0 - 0.14 * med))
        + 0.45 * np.sin(2.0 * pi * (u * 92.0 - v * 48.0 + 0.10 * hi))
    )
    pores = np.clip(-pores_raw, 0.0, 1.2) ** 1.7 * 0.42 * pore_strength
    # Subtle anatomical tendon/dermal flow striations
    striations = np.sin(2.0 * pi * (v * 18.0 + 0.32 * macro + 0.12 * med)) * 0.25
    # Subtle pale-rose organic subsurface highlight mottling (EXACT painterly warmth of SourceCrops/48.jpg!)
    mottle = np.clip(0.5 + 0.42 * macro + 0.24 * med, 0.0, 1.0)
    veins = _smoothstep(0.58, 0.85, np.abs(np.sin(2.0 * pi * (u * 5.0 + 0.65 * macro)) * np.cos(2.0 * pi * (v * 4.0 - 0.55 * med))))

    c_base = _hex(base_hex)
    c_shad = _hex(shadow_hex)
    c_warm = np.clip(c_base * np.array([1.14, 1.08, 1.06]), 0.0, 1.0)
    c_vein = np.clip(c_shad * np.array([0.88, 0.82, 0.94]), 0.0, 1.0)

    col = c_shad * (1.0 - mottle[..., None]) + c_base * mottle[..., None]
    hi_mask = np.clip((mottle - 0.55) * 1.4, 0.0, 0.45)
    col = col * (1.0 - hi_mask[..., None]) + c_warm * hi_mask[..., None]
    col = col * (1.0 - 0.12 * veins[..., None]) + c_vein * (0.12 * veins[..., None])

    ao = np.clip(0.95 + 0.035 * macro - 0.18 * pores + 0.025 * striations, 0.68, 1.0)
    albedo = np.clip(col * (0.99 + 0.035 * striations + 0.015 * fine)[..., None] * ao[..., None], 0.0, 1.0)

    # Organic satin skin roughness: slightly oilier specular sheen on raised dermal ridges, matte inside pores
    rough = np.clip(rough_base - 0.08 * hi_mask + 0.12 * pores - 0.03 * striations + 0.02 * fine, 0.36, 0.76)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.52 + 0.055 * macro + 0.045 * striations - 0.13 * pores + 0.024 * hi + 0.012 * fine

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.1)


def _make_corrugated_rubber_tile(seed, base_hex="272a2f"):
    """Corrugated matte charcoal rubber & dark technical breeches for breathing hoses, harness & shorts."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    ribs = np.sin(2.0 * pi * v * 34.0) * 0.58 + np.sin(2.0 * pi * v * 68.0) * 0.16
    weave = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0) * 0.20

    base = _hex(base_hex)
    ao = np.clip(0.90 + 0.08 * ribs + 0.03 * macro, 0.66, 1.0)
    albedo = np.clip(base * (1.0 + 0.09 * ribs + 0.04 * weave + 0.02 * fine)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.75 - 0.05 * ribs + 0.05 * macro + 0.02 * fine, 0.56, 0.92)
    metal = np.full((n, n), 0.07, dtype=np.float64)
    height = 0.5 + 0.19 * ribs + 0.05 * weave + 0.02 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.7)


def _make_optic_glass_tile(seed, base_hex="1b3c48"):
    """Glossy smoked-cyan surgical loupe optical glass & chest life-support diagnostic display glass."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    rings = np.sin(2.0 * pi * r * 14.0) * 0.035
    base = _hex(base_hex)
    tint = _hex("48b8d0")
    albedo = np.clip(base + (tint - base) * (0.42 * np.exp(-(r / 0.34) ** 2))[..., None] + rings[..., None] * 0.04, 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.94), np.full((n, n), 0.12), np.full((n, n), 0.38)))
    return albedo, orm, _height_to_normal(0.5 + 0.035 * rings, strength=1.2)


def _make_coral_amber_signal_tile(seed, base_hex="ff6f42"):
    """Luminous coral-amber diagnostic alien eyes (Gaze) & compact life-support telemetry indicator."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.25) ** 2)
    falloff = 1.0 - _smoothstep(0.14, 0.50, r)
    base = _hex(base_hex)
    hot = _hex("ffe2a8")
    rim = _hex("a82c18")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (hot - col) * (0.52 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.06)))
    return albedo, orm, _height_to_normal(0.5 + 0.06 * core, strength=1.0)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev polish (organic & surgical-alloy tonal depth)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v48_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.005 0.026) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=150,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            if im.size == (TILE * 4, TILE * 3):
                im.close()
                shutil.move(str(tmp_out), str(path_albedo))
                return True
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

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_surgeon_cloth_tile(4800, "b5a385", "c6b598", rough_base=0.86, wear_amt=0.18)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_titanium_tile(4801, "a8b0b6", rough_base=0.35, metal_base=0.78, panel_lines=True, wear_amt=0.14, grime_amt=0.18)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_brass_tile(4802, "c49a56")
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_alien_skin_tile(4803, "9e7b82", "7c5c65", rough_base=0.52, pore_strength=1.0)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_coral_amber_signal_tile(4804, "ff6f42")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_tile(4805, "4b5158", rough_base=0.44, metal_base=0.68, panel_lines=False, wear_amt=0.12, grime_amt=0.22)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_corrugated_rubber_tile(4806, "272a2f")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_saddle_leather_tile(4807, "5c4330")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_surgeon_cloth_tile(4808, "4e453e", "60554c", rough_base=0.85, wear_amt=0.22)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_optic_glass_tile(4809, "1b3c48")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_surgeon_cloth_tile(4810, "332b2c", "413738", rough_base=0.92, wear_amt=0.10)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_alien_skin_tile(4811, "785961", "5b4149", rough_base=0.46, pore_strength=0.75)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v48_albedo.png")
    p_orm = _save(tiles_o, "v48_orm.png")
    p_normal = _save(tiles_n, "v48_normal.png")

    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"PAINT_V48_OK albedo={p_albedo.stat().st_size} orm={p_orm.stat().st_size} normal={p_normal.stat().st_size} gimp_gegl={gimp_ok}")


if __name__ == "__main__":
    build_atlas()
