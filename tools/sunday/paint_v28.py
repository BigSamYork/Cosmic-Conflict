"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #28 Vance-6 ("The Cyber-Courier").

Team 2 — Forge Meridian (Devon Briggs)
Blends Nano Banana Pro `v28_face.png` + all 4 seamless Nano Banana PBR tiles (`pbr_wool_twill.png`,
`pbr_saddle_leather.png`, `pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + GIMP 3.2 look-dev
polish into:
    tools/sunday/textures/v28_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v28_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v28_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11  (11 = blinked + articulated speaking jaw/mouth)
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3  ( 3 = neutral open face from v28_face.png)

Tile map for #28 Vance-6 ("The Cyber-Courier"):
    0  : Deep navy-slate tailored tactical courier suit & flowing wind-cape/panels (pbr_wool_twill.png)
    1  : Brushed dark-slate titanium courier armor plates, breastplate case & half-helmet (pbr_brushed_titanium.png)
    2  : Warm hammered gold/copper-brass visor trim, medical-case latches & piping (pbr_hammered_brass.png)
    3  : Vance-6 neutral photorealistic portrait from Nano Banana Pro v28_face.png (exact outrider_eyes.gdshader UV)
    4  : Emissive sky-cyan HUD optic strip, cryogenic-med status bar, wrist telemetry & heel accent
    5  : Bright satin machined titanium helmet crest, hinges, belt buckle & antenna mast (pbr_brushed_titanium.png)
    6  : Matte obsidian-navy ribbed ballistic undersuit, joint bellows, boot soles & swept-back dark tactical hair
    7  : Deep charcoal-espresso tactical saddle leather harness straps, case bumpers, belt & pouches (pbr_saddle_leather.png)
    8  : Calibrated warm skin for subtle throat/neck transition matching v28_face.png
    9  : Glossy curved midnight-glass cybernetic half-visor & med-case viewport glass
    10 : Deep midnight-teal matte inner cape/panel lining & gold-chevron tactical hem border (pbr_wool_twill.png)
    11 : Vance-6 blinked + clearly articulated speaking mouth/jaw from v28_face.png (outrider_eyes.gdshader Tile 11)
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
NANO_FACE = NANO_DIR / "v28_face.png"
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG top-down -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _scratches(rng, n, count=44):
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
        length = rng.uniform(n * 0.04, n * 0.18)
        width = rng.uniform(0.65, 1.35)
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.30, 0.85)
    return np.clip(acc, 0.0, 1.1)


def _make_courier_suit_tile(seed, base_hex="243344", alt_hex="34485c", rough_base=0.78, seam_lines=True):
    """Tailored deep-navy & slate-teal tactical courier suit fabric blended with pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Fine diagonal technical courier twill + subtle hexagonal ballistic micro-weave
    twill = np.sin(2.0 * pi * (u * 92.0 + v * 30.0)) * 0.55 + np.sin(2.0 * pi * (v * 92.0 - u * 30.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 124.0) * np.cos(2.0 * pi * v * 124.0)
    drape = 0.58 * macro + 0.28 * med

    seam = np.zeros((n, n), dtype=np.float64)
    if seam_lines:
        for pos in (0.25, 0.75):
            seam = np.maximum(seam, 0.55 * np.exp(-((np.abs(u - pos) / 0.0045) ** 2)))
        for pos in (0.50,):
            seam = np.maximum(seam, 0.42 * np.exp(-((np.abs(v - pos) / 0.0045) ** 2)))

    height = 0.5 + 0.10 * twill + 0.07 * warp + 0.06 * drape - 0.14 * seam + 0.022 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.022 * twill - 0.20 * seam, 0.72, 1.0)
    tone = 1.00 + 0.06 * drape + 0.032 * twill + 0.02 * med + 0.015 * fine - 0.16 * seam

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.32 * (drape + 0.42), 0.0, 0.42)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.05 * sheen_m + 0.045 * med - 0.02 * twill + 0.08 * seam, 0.62, 0.94)
    metal = np.full((n, n), 0.03, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.58 + 0.42 * twill_lum, 0.68, 1.32)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.85 + 0.15 * twill_lum, 0.74, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.025 * twill_hp, 0.60, 0.94)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.17 * twill_hp + 0.10 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_lining_border_tile(seed, base_hex="162230"):
    """Deep midnight-teal inner lining & gold-accented courier trim weave (pbr_wool_twill.png)."""
    albedo, orm, _ = _make_courier_suit_tile(seed, base_hex=base_hex, alt_hex="213347", rough_base=0.84, seam_lines=False)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Subtle matte weave with fine diagonal stealth stripes for inner cape/coat panels
    stripe = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 14.0 + v * 14.0))
    albedo = np.clip(albedo * (0.94 + 0.09 * stripe)[..., None], 0.0, 1.0)
    weave = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    height = 0.5 + 0.09 * weave + 0.04 * stripe
    return albedo, orm, _height_to_normal(height, strength=2.6)


def _make_titanium_armor_tile(seed, base_hex="6e7c8c", rough_base=0.30, metal_base=0.78,
                              panel_lines=True, wear_amt=0.12):
    """Brushed slate-titanium aerospace courier armor blended with pbr_brushed_titanium.png + crisp bevels."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    scr = _scratches(rng, n, count=42)

    brush = np.sin(2.0 * pi * (v * 148.0 + 0.04 * macro)) * 0.13 + np.sin(2.0 * pi * (u * 16.0 + v * 76.0)) * 0.04

    seam = np.zeros((n, n), dtype=np.float64)
    bevel_hi = np.zeros((n, n), dtype=np.float64)
    if panel_lines:
        for pos in (0.16, 0.50, 0.84):
            d_v = np.abs(v - pos)
            seam = np.maximum(seam, np.exp(-((d_v / 0.0040) ** 2)))
            bevel_hi = np.maximum(bevel_hi, np.exp(-(((v - (pos + 0.0068)) / 0.0052) ** 2)))
        for pos in (0.25, 0.75):
            d_u = np.abs(u - pos)
            seam = np.maximum(seam, 0.75 * np.exp(-((d_u / 0.0038) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.68 * np.exp(-(((u - (pos + 0.0058)) / 0.0048) ** 2)))
        for rx_p in (0.28, 0.72):
            for ry_p in (0.19, 0.47, 0.53, 0.81):
                r_d = np.sqrt((u - rx_p) ** 2 + (v - ry_p) ** 2)
                seam = np.maximum(seam, 0.80 * np.exp(-(((r_d - 0.010) / 0.0026) ** 2)))
                bevel_hi = np.maximum(bevel_hi, 0.60 * np.exp(-((r_d / 0.0065) ** 2)))

    patina = np.clip(-macro * 0.30 + 0.14 * med, 0.0, 0.48)
    base = _hex(base_hex)
    edge_steel = np.clip(base * 1.44 + 0.08, 0.0, 1.0)

    ao = np.clip(0.95 - 0.09 * patina - 0.30 * seam - 0.05 * scr, 0.54, 1.0)
    tone = 1.00 + 0.055 * macro + 0.03 * brush + 0.014 * fine - 0.22 * seam
    albedo = base * tone[..., None] * ao[..., None]
    edge_mix = np.clip(wear_amt * scr + 0.26 * bevel_hi, 0.0, 0.60)
    albedo = np.clip(albedo * (1.0 - edge_mix[..., None]) + edge_steel * edge_mix[..., None], 0.0, 1.0)

    rough = np.clip(rough_base + 0.11 * patina - 0.09 * scr - 0.06 * bevel_hi + 0.14 * seam + 0.02 * fine, 0.15, 0.68)
    metal = np.clip(metal_base - 0.12 * patina + 0.10 * scr + 0.08 * bevel_hi - 0.22 * seam, 0.38, 0.96)
    height = 0.52 + 0.05 * macro + 0.04 * brush - 0.24 * seam + 0.08 * bevel_hi - 0.09 * scr + 0.014 * fine

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        ti_mod = np.clip(0.58 + 0.42 * ti_lum, 0.68, 1.32)
        albedo = np.clip(albedo * ti_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * ti_lum, 0.72, 1.02), 0.52, 1.0)
        rough = np.clip(rough + 0.055 * np.clip(1.0 - ti_lum, -0.35, 0.45) - 0.024 * ti_hp, 0.14, 0.68)
        height = 0.46 * height + 0.54 * np.clip(0.5 + 0.17 * ti_hp + 0.10 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_gold_brass_tile(seed, base_hex="cda162"):
    """Warm hammered gold/copper-brass trim, visor bezel & medical-case latches (pbr_hammered_brass.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 116.0 + 0.05 * macro)) * 0.14
    patina = np.clip(-macro * 0.32 + 0.16 * med, 0.0, 0.48)

    base = _hex(base_hex)
    ao = np.clip(0.95 - 0.09 * patina, 0.74, 1.0)
    albedo = np.clip(
        base * (0.99 + 0.055 * macro + 0.035 * brush)[..., None] * ao[..., None]
        + patina[..., None] * np.array([-0.045, -0.026, -0.016]),
        0.0, 1.0,
    )
    rough = np.clip(0.25 + 0.13 * patina + 0.02 * brush, 0.14, 0.52)
    metal = np.clip(0.90 - 0.09 * patina, 0.68, 0.97)
    height = 0.52 + 0.06 * macro + 0.05 * brush

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.56 + 0.44 * brass_lum, 0.64, 1.36)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        b_mean = np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)
        albedo = np.clip(0.70 * albedo + 0.30 * np.clip(brass_rgb * (base / b_mean), 0.0, 1.0), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * brass_lum, 0.72, 1.04), 0.72, 1.0)
        rough = np.clip(rough + 0.055 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.13, 0.54)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.16 * brass_hp + 0.14 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_tactical_leather_tile(seed, base_hex="322c2c"):
    """Deep charcoal-espresso tactical saddle leather for chest harness, bumpers, belt & pouches (pbr_saddle_leather.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.70 * tinted + 0.30 * (base * np.clip(0.55 + 0.45 * l_lum, 0.55, 1.38)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.38, 0.0, 0.28)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.042, 0.036, 0.032]), 0.0, 1.0)
        ao = np.clip(0.84 + 0.16 * l_lum, 0.62, 1.0)
        rough = np.clip(0.56 - 0.14 * burnish + 0.12 * np.clip(1.0 - l_lum, 0.0, 0.6) - 0.024 * l_hp, 0.32, 0.84)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        height = np.clip(0.52 + 0.18 * l_hp + 0.16 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)
    macro = _tile_noise(rng, n, (2, 4, 8))
    return (
        np.clip(base * (0.98 + 0.07 * macro)[..., None], 0.0, 1.0),
        np.dstack((np.full((n, n), 0.90), np.full((n, n), 0.58), np.full((n, n), 0.04))),
        _height_to_normal(0.5 + 0.08 * macro, strength=2.6),
    )


def _make_ballistic_hair_tile(seed, base_hex="1b2029"):
    """Matte obsidian-navy ribbed ballistic undersuit, boot soles & sleek swept-back dark tactical hair."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    ribs = np.sin(2.0 * pi * v * 28.0) * 0.45 + np.sin(2.0 * pi * u * 144.0) * 0.22
    mesh = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0) * 0.22

    base = _hex(base_hex)
    ao = np.clip(0.91 + 0.06 * ribs + 0.03 * macro, 0.70, 1.0)
    albedo = np.clip(base * (1.0 + 0.08 * ribs + 0.04 * mesh + 0.02 * fine)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.64 - 0.06 * ribs + 0.04 * macro + 0.02 * fine, 0.46, 0.84)
    metal = np.full((n, n), 0.09, dtype=np.float64)
    height = 0.5 + 0.14 * ribs + 0.06 * mesh + 0.02 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_midnight_visor_glass_tile(seed, base_hex="09192a"):
    """Glossy curved midnight-glass cybernetic half-visor with subtle dark cyan HUD sheen."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    scan = np.sin(2.0 * pi * v * 52.0) * 0.035
    horizon = np.exp(-((v + 0.04) / 0.18) ** 2)
    base = _hex(base_hex)
    cyan_sheen = _hex("1a5272")
    albedo = np.clip(
        base + (cyan_sheen - base) * (0.32 * horizon + 0.18 * np.exp(-(r / 0.42) ** 2))[..., None] + scan[..., None] * 0.04,
        0.0, 1.0,
    )
    orm = np.dstack((np.full((n, n), 0.96), np.full((n, n), 0.10), np.full((n, n), 0.42)))
    return albedo, orm, _height_to_normal(0.5 + 0.025 * scan, strength=0.9)


def _make_cyan_hud_tile(seed, base_hex="4ce6ff"):
    """Luminous electric sky-cyan HUD visor strip, cryogenic-med status bar & telemetry readout."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.28) ** 2)
    falloff = 1.0 - _smoothstep(0.16, 0.52, r)
    base = _hex(base_hex)
    hot = _hex("c4fbff")
    rim = _hex("168eb4")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (hot - col) * (0.48 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.08)))
    return albedo, orm, _height_to_normal(0.5 + 0.05 * core, strength=0.9)


def _make_clean_skin_tile(seed, base_hex="b48567"):
    """Clean smooth warm skin for subtle throat/neck transition calibrated to v28_face.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 16.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    base = _hex(base_hex)
    albedo = np.clip(
        base * (1.0 + 0.012 * mottle + 0.008 * pores)[..., None]
        + (0.005 * mottle)[..., None] * np.array([0.7, -0.2, -0.25]),
        0.0, 1.0,
    )
    ao = np.clip(0.97 + 0.02 * mottle, 0.90, 1.0)
    rough = np.clip(0.50 + 0.04 * pores + 0.02 * mottle, 0.38, 0.64)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.032 * pores + 0.016 * mottle
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.1)


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v28_face.png onto 512x512 Tile 3/11.

    Measured landmarks in v28_face.png (1024x1024):
      - Left iris center:   (362.84, 449.50) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (658.02, 449.50) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (512.00, 776.00) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0

    src_pts = np.float32([
        [362.84, 449.50],
        [658.02, 449.50],
        [512.00, 776.00],
    ])
    dst_pts = np.float32([
        [(0.5 - 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [(0.5 + 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [0.5 * TILE,            (0.5 + 0.2600) * TILE],
    ])
    M = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        src, M, (TILE, TILE),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.clip(warped.astype(np.float64), 0.0, 1.0)


def _sample_vance_skin(warped):
    """Sample warm sunlit olive-tan skin RGB directly from warped v28_face.png."""
    patch_forehead = warped[140:182, 212:300]
    patch_cheek_l = warped[275:335, 165:205]
    patch_cheek_r = warped[275:335, 307:347]
    patch_chin = warped[414:446, 226:286]
    return (
        0.28 * patch_forehead.mean(axis=(0, 1))
        + 0.26 * patch_cheek_l.mean(axis=(0, 1))
        + 0.26 * patch_cheek_r.mean(axis=(0, 1))
        + 0.20 * patch_chin.mean(axis=(0, 1))
    )


def _paint_vance_portrait(blinked=False):
    """Composite Nano Banana Pro photorealistic portrait of #28 Vance-6 into 512x512 Tile 3 & Tile 11.

    Sub-pixel registered to outrider_eyes.gdshader (`arborist=true`):
      - Tile 3 (blinked=False): Open sharp grey-green eyes, warm skin, crisp titanium jaw micro-seams, closed lips.
      - Tile 11 (blinked=True): Blinked closed eyelids + CLEARLY ARTICULATED OPEN SPEAKING MOUTH/JAW!
    """
    n = TILE
    rng = np.random.default_rng(282026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()
    base_skin = _sample_vance_skin(warped)

    # --- 1. Seamless warm skin perimeter backdrop sampled directly from v28_face.png ---
    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 18.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 5.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.72).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    backdrop = np.broadcast_to(base_skin, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.005 * mottle_coarse + 0.005 * mottle_med + 0.007 * pores)[..., None]
    oval_bg = np.sqrt((px / 0.38) ** 2 + ((py - 0.04) / 0.45) ** 2)
    backdrop *= (1.0 - 0.035 * _smoothstep(0.68, 1.12, oval_bg) * (1.0 - _smoothstep(1.16, 1.48, oval_bg)))[..., None]

    # --- 2. Clean anatomical oval face mask that KEEPS eyes, brows, AND titanium jaw micro-seams 100% crisp! ---
    # Width profile intentionally covers full cheekbones & jawline seams (up to |px|≈0.32 at cheeks, 0.24 at jaw)
    w_curve = np.where(
        py < -0.02,
        0.320 - 0.18 * np.clip(-0.02 - py, 0.0, 0.30) ** 1.35,
        0.320 - 0.20 * np.clip(py + 0.02, 0.0, 0.44) ** 1.35,
    )
    w_curve = np.maximum(w_curve, 0.180)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.265, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.425, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.84, 0.99, face_r)

    # Suppress ONLY upper scalp dark hair (py < -0.16), NEVER eyebrows/eyes (py ≈ -0.08..0.02) or jaw seams (py > 0.0)!
    lum = 0.299 * warped[..., 0] + 0.587 * warped[..., 1] + 0.114 * warped[..., 2]
    upper_hair_zone = 1.0 - _smoothstep(-0.24, -0.15, py)
    dark_scalp = (1.0 - _smoothstep(0.18, 0.36, lum)) * upper_hair_zone
    dark_scalp = cv2.GaussianBlur(dark_scalp.astype(np.float32), (11, 11), 2.6).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_scalp * 1.4, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (9, 9), 2.2).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # --- 3. Tile 11: Photo-Matched Blinked Eyelids + Clearly Articulated Speaking Mouth/Jaw ---
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        # A. Natural closed eyelids sampled directly from upper-eyelid skin texture
        lid_patch = np.roll(img, shift=15, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (9, 9), 2.2).astype(np.float64)
        lid_tex = 0.65 * lid_patch + 0.35 * lid_smooth

        u_eye = np.clip(ex / 0.074, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.84, 1.06, np.abs(ex) / 0.074)
        lid_up = -0.029 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.68) - 0.004 * u_eye
        lid_lo = +0.024 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) - 0.004 * u_eye
        cover = in_x * _smoothstep(lid_up - 0.008, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.005, lid_lo + 0.008, ey))
        cover = cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.6).astype(np.float64)
        lid_dome = in_x * np.exp(-((ey + 0.009) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.022 * lid_dome[..., None] * np.array([1.0, 0.94, 0.90]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0095 - 0.0075 * u_eye * u_eye - 0.003 * u_eye
        lash_w = 0.0040 * (0.78 + 0.45 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([22.0, 18.0, 20.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.86 * closed_lash[..., None]) + lash_col * (0.86 * closed_lash[..., None])

        # B. CLEARLY ARTICULATED SPEAKING MOUTH/JAW warped from her own real photo lips!
        # Deliberate, unmistakable conversational vowel aperture + subtle upper teeth glint + chin drop!
        mouth_w = np.exp(-((px / 0.112) ** 2))
        upper_zone = _smoothstep(0.200, 0.240, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.355, 0.405, py)) * mouth_w
        dy_shift = (+6.5 * upper_zone - 14.5 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(
            img.astype(np.float32), map_x, map_y,
            interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE,
        ).astype(np.float64)

        u_lip = np.clip(px / 0.102, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.72, 0.98, np.abs(u_lip))
        up_inner = 0.244 + 0.013 * (u_lip ** 2)
        lo_inner = 0.292 - 0.029 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)

        cavity_col = np.array([46.0, 22.0, 24.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.258, 0.268, py)) * (1.0 - _smoothstep(0.46, 0.72, np.abs(u_lip)))
        teeth_shade = 0.78 + 0.20 * _smoothstep(0.244, 0.258, py)
        teeth_col = (np.array([224.0, 218.0, 210.0]) / 255.0) * teeth_shade[..., None]

        # Subtle warm lower-lip rim shadow & chin articulation shading
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = parted * (1.0 - 0.78 * teeth_m[..., None]) + teeth_col * (0.78 * teeth_m[..., None])

        mouth_blend = np.exp(-((px / 0.155) ** 2) - (((py - 0.275) / 0.105) ** 2))
        mouth_blend = _smoothstep(0.08, 0.52, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # --- 4. Calibrated warm skin in bottom-left UV corner for pole caps / hidden rear vertices ---
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    neck_skin = np.clip(base_skin * np.array([0.86, 0.84, 0.82]), 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + neck_skin * corner_m[..., None]

    # --- 5. Photo-Derived Skin Micro-Relief + Titanium Jaw Micro-Seam Normal & ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.2, -0.18, 0.18)

    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    lip_sheen = np.exp(-(px / 0.088) ** 2 - ((py - 0.264) / 0.032) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    # Detect dark metallic titanium jaw micro-seams on cheeks/jaw so they get crisp specular metallic sheen!
    jaw_zone = _smoothstep(0.11, 0.18, ax) * _smoothstep(-0.04, 0.08, py) * (1.0 - _smoothstep(0.36, 0.44, py))
    seam_detect = np.clip((0.36 - img_lum) * 3.8, 0.0, 1.0) * jaw_zone

    skin_height = 0.5 + 0.060 * highpass + 0.018 * pores - 0.12 * seam_detect
    skin_ao = np.clip(0.97 - 0.04 * socket - 0.04 * nose_under - 0.12 * seam_detect, 0.80, 1.0)
    skin_rough = np.clip(
        0.46 + 0.04 * pores - 0.06 * (hi_forehead + nose_tip_hi) - 0.09 * lip_sheen - 0.20 * seam_detect,
        0.24, 0.62,
    )
    skin_metal = np.clip(0.01 + 0.65 * seam_detect, 0.01, 0.72)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.45)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (CPU GEGL, OpenCL disabled + pixel sanity guard)."""
    if not GIMP_CONSOLE.is_file():
        return False
    import os
    before = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.float32) / 255.0
    tmp_out = path_albedo.with_name("v28_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.006 0.020) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    env = os.environ.copy()
    env["GEGL_USE_OPENCL"] = "no"
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=150, env=env,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out).convert("RGB")
            ok = False
            if im.size == (TILE * 4, TILE * 3):
                after = np.asarray(im, dtype=np.float32) / 255.0
                max_diff = float(np.max(np.abs(after - before)))
                ok = max_diff < 0.14  # Reject any GEGL tile-stripe glitch automatically!
            im.close()
            if ok:
                shutil.move(str(tmp_out), str(path_albedo))
                return True
            tmp_out.unlink(missing_ok=True)
    except Exception:
        tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Calibrate neck skin directly from Nano Banana Pro v28_face.png (matched to outrider_eyes * 0.79 shading!)
    warped_ref = _load_warped_nano_face()
    neck_rgb = np.clip(_sample_vance_skin(warped_ref) * np.array([0.72, 0.69, 0.67]), 0.0, 1.0)
    neck_hex = "{:02x}{:02x}{:02x}".format(*(int(round(c * 255.0)) for c in neck_rgb))

    # Row 2 (bottom, tiles 0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_courier_suit_tile(2800, "243344", "344a60", rough_base=0.78, seam_lines=True)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_titanium_armor_tile(2801, "6c7b8c", rough_base=0.31, metal_base=0.70, panel_lines=True, wear_amt=0.14)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_gold_brass_tile(2802, "cfa263")
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_vance_portrait(blinked=False)

    # Row 1 (middle, tiles 4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_hud_tile(2804, "4ce6ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_armor_tile(2805, "a8b6c6", rough_base=0.25, metal_base=0.80, panel_lines=False, wear_amt=0.09)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_ballistic_hair_tile(2806, "1b2029")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_tactical_leather_tile(2807, "332d2d")

    # Row 0 (top, tiles 8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_clean_skin_tile(2808, neck_hex)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_midnight_visor_glass_tile(2809, "09192a")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_lining_border_tile(2810, "162230")
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_vance_portrait(blinked=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v28_albedo.png")
    p_normal = _save(tiles_n, "v28_normal.png")
    p_orm = _save(tiles_o, "v28_orm.png")

    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"Wrote {p_albedo} (GIMP 3.2 look-dev: {gimp_ok})")
    print(f"Wrote {p_normal}")
    print(f"Wrote {p_orm}")


if __name__ == "__main__":
    build_atlas()
