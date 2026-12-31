"""Reproducible 2048x1536 (512x512 per tile) photorealistic industrial PBR atlas generator for #27 Ironclad Vance ("The Heavy Exo-Breaker").

Team 2 — Forge Meridian (Devon Briggs)
Blends ALL 4 seamless Nano Banana Pro PBR swatches (`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`,
`pbr_saddle_leather.png`, `pbr_wool_twill.png`) + chipped industrial paint, recessed machined panel
bevels & hex-bolt normals, hazard stencil stripes, and GIMP 3.2 GEGL look-dev polish into:
    tools/sunday/textures/v27_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v27_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v27_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #27 Ironclad Vance ("The Heavy Exo-Breaker"):
    0  : Weathered oil-stained heavy salvage canvas tarp & industrial hip apron (pbr_wool_twill.png)
    1  : Broad weathered olive-graphite industrial steel armor plates w/ chipped paint & bolts (pbr_brushed_titanium.png)
    2  : Weathered hammered industrial bronze/copper-brass latches, brow bumper & pivot rings (pbr_hammered_brass.png)
    3  : Continuous brushed olive-titanium helmet dome & welded faceplate alloy (pbr_brushed_titanium.png)
    4  : Cool ice-cyan emissive optics (helmet Gaze slit/lenses, brow beacon & right-forearm readout — ZERO on chest!)
    5  : Bright machined satin bare steel hydraulic piston rods, buckles, knuckles & antenna (pbr_brushed_titanium.png)
    6  : Ribbed matte charcoal-graphite hydraulic undersuit, joint bellows & lugged mag-boot soles
    7  : Heavy oiled dark olive-umber industrial saddle leather belt, pouches & apron straps (pbr_saddle_leather.png)
    8  : Weathered industrial salvage armor/canvas hazard warning chevron stencil trim (pbr_brushed_titanium.png)
    9  : Deep glossy smoked-graphite recessed optical visor cavity & forearm screen glass
    10 : Dark oil-weathered charcoal-olive matte inner tarp & hip-apron canvas lining (pbr_wool_twill.png)
    11 : Heavy dark weathered graphite-iron secondary plates (ab lames, collar, chin-guard, dorsal pack; pbr_brushed_titanium.png)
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
        width = rng.uniform(0.70, 1.55)
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.35, 0.95)
    return np.clip(acc, 0.0, 1.2)


def _make_industrial_plate_tile(seed, base_hex="7f837b", rough_base=0.50, metal_base=0.56,
                                panel_lines=True, wear_amt=0.18, chip_amt=0.18):
    """Weathered olive-graphite industrial salvage armor plate blended with pbr_brushed_titanium.png,
    chipped industrial paint edges, recessed panel seams, and recessed hex-bolt normal pockets.
    Tuned matte-satin roughness (0.48-0.58) so overhead cantina lights NEVER flash on chest recoil!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    scr = _scratches(rng, n, count=64)

    # Industrial brushed & mill-rolled grain
    brush = np.sin(2.0 * pi * (v * 132.0 + 0.05 * macro)) * 0.12 + np.sin(2.0 * pi * (u * 22.0 + v * 64.0)) * 0.05

    seam = np.zeros((n, n), dtype=np.float64)
    bevel_hi = np.zeros((n, n), dtype=np.float64)
    bolt_recess = np.zeros((n, n), dtype=np.float64)
    bolt_head = np.zeros((n, n), dtype=np.float64)
    if panel_lines:
        # Broad heavy industrial armor weld seam & subtle recessed corner bolts (no busy small grid!)
        for pos in (0.12, 0.88):
            d_v = np.abs(v - pos)
            seam = np.maximum(seam, 0.78 * np.exp(-((d_v / 0.0046) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.72 * np.exp(-(((v - (pos + 0.008)) / 0.0065) ** 2)))
        for pos in (0.08, 0.92):
            d_u = np.abs(u - pos)
            seam = np.maximum(seam, 0.62 * np.exp(-((d_u / 0.0044) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.58 * np.exp(-(((u - (pos + 0.007)) / 0.0060) ** 2)))
        # Subtle recessed hex-bolt pockets near outer corners of the broad plate
        for rx_p in (0.16, 0.84):
            for ry_p in (0.18, 0.82):
                du_b = u - rx_p
                dv_b = v - ry_p
                r_d = np.sqrt(du_b * du_b + dv_b * dv_b)
                bolt_recess = np.maximum(bolt_recess, 0.85 * np.exp(-(((r_d - 0.013) / 0.0032) ** 2)))
                bolt_head = np.maximum(bolt_head, 0.80 * np.exp(-((r_d / 0.0085) ** 2)))

    # Chipped industrial paint exposing raw satin steel along panel bevels & heavy scratches
    chip_noise = _tile_noise(rng, n, (8, 16, 32))
    chips = _smoothstep(0.30, 0.56, bevel_hi * 0.78 + scr * 0.45 + 0.34 * chip_noise) * chip_amt

    # Oil grime & rust-dust patina concentrated in panel recesses and macro pockets
    grime = np.clip(-macro * 0.36 + 0.18 * med + 0.42 * seam + 0.38 * bolt_recess, 0.0, 0.75)

    base = _hex(base_hex)
    bare_steel = np.clip(base * 1.42 + np.array([0.07, 0.075, 0.08]), 0.0, 1.0)
    grime_col = np.array([0.16, 0.15, 0.13])

    ao = np.clip(0.95 - 0.14 * grime - 0.34 * seam - 0.30 * bolt_recess - 0.05 * scr, 0.46, 1.0)
    tone = 0.99 + 0.055 * macro + 0.028 * brush + 0.015 * fine - 0.22 * seam
    albedo = base * tone[..., None] * ao[..., None]
    albedo = albedo * (1.0 - 0.28 * grime[..., None]) + grime_col * (0.28 * grime[..., None])
    edge_mix = np.clip(wear_amt * scr + 0.22 * bevel_hi + chips + 0.30 * bolt_head, 0.0, 0.70)
    albedo = np.clip(albedo * (1.0 - edge_mix[..., None]) + bare_steel * edge_mix[..., None], 0.0, 1.0)

    # Matte-satin painted industrial armor with bare steel specular only on chipped edges & bolts
    rough = np.clip(
        rough_base + 0.14 * grime - 0.14 * chips - 0.09 * scr - 0.06 * bevel_hi
        + 0.18 * seam + 0.16 * bolt_recess - 0.10 * bolt_head + 0.02 * fine,
        0.24, 0.80,
    )
    metal = np.clip(
        metal_base - 0.18 * grime + 0.26 * chips + 0.12 * scr + 0.10 * bolt_head - 0.28 * seam,
        0.25, 0.92,
    )
    height = (
        0.52 + 0.045 * macro + 0.035 * brush - 0.28 * seam - 0.26 * bolt_recess
        + 0.14 * bolt_head + 0.08 * bevel_hi - 0.09 * scr - 0.05 * chips + 0.015 * fine
    )

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        ti_mod = np.clip(0.58 + 0.42 * ti_lum, 0.68, 1.32)
        albedo = np.clip(albedo * ti_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * ti_lum, 0.72, 1.02), 0.46, 1.0)
        rough = np.clip(rough + 0.05 * np.clip(1.0 - ti_lum, -0.30, 0.40) - 0.02 * ti_hp, 0.24, 0.80)
        height = 0.48 * height + 0.52 * np.clip(0.5 + 0.18 * ti_hp + 0.10 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_helmet_alloy_tile(seed, base_hex="878b83"):
    """Continuous brushed olive-titanium helmet dome & welded faceplate alloy (clean satin finish)."""
    albedo, orm, _ = _make_industrial_plate_tile(
        seed, base_hex=base_hex, rough_base=0.44, metal_base=0.62, panel_lines=False, wear_amt=0.12, chip_amt=0.12
    )
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    grain = np.sin(2.0 * pi * (u * 148.0 + 0.12 * np.sin(2.0 * pi * v * 4.0))) * 0.022
    albedo = np.clip(albedo * (1.0 + grain)[..., None], 0.0, 1.0)
    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    height = 0.5 + 0.05 * grain
    if ti_hp is not None:
        height = 0.46 * height + 0.54 * np.clip(0.5 + 0.13 * ti_hp + 0.08 * (ti_lum - 1.0), 0.0, 1.0)
    return albedo, orm, _height_to_normal(height, strength=2.4)


def _make_industrial_bronze_tile(seed, base_hex="9e7c5d"):
    """Weathered industrial hammered bronze/brass clasps, chest latch, brow bumper & pivot rings (pbr_hammered_brass.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 112.0 + 0.05 * macro)) * 0.14
    patina = np.clip(-macro * 0.38 + 0.20 * med, 0.0, 0.58)

    base = _hex(base_hex)
    ao = np.clip(0.94 - 0.12 * patina, 0.70, 1.0)
    albedo = np.clip(
        base * (0.98 + 0.06 * macro + 0.035 * brush)[..., None] * ao[..., None]
        + patina[..., None] * np.array([-0.06, -0.04, -0.025]),
        0.0, 1.0,
    )
    rough = np.clip(0.36 + 0.16 * patina + 0.02 * brush, 0.22, 0.62)
    metal = np.clip(0.84 - 0.12 * patina, 0.58, 0.94)
    height = 0.52 + 0.06 * macro + 0.05 * brush

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.56 + 0.44 * brass_lum, 0.64, 1.36)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        b_mean = np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)
        albedo = np.clip(0.70 * albedo + 0.30 * np.clip(brass_rgb * (base / b_mean), 0.0, 1.0), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * brass_lum, 0.72, 1.04), 0.68, 1.0)
        rough = np.clip(rough + 0.06 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.22, 0.64)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.17 * brass_hp + 0.14 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_salvage_canvas_tile(seed, base_hex="3e433d", alt_hex="50564d", rough_base=0.88, oil_amt=0.22):
    """Weathered oil-stained heavy salvage tarp / industrial canvas blended with pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Heavy duck-canvas cross-weave + reinforced stitched rib seams
    twill = np.sin(2.0 * pi * (u * 80.0 + v * 24.0)) * 0.50 + np.sin(2.0 * pi * (v * 80.0 - u * 24.0)) * 0.50
    warp = np.sin(2.0 * pi * u * 108.0) * np.cos(2.0 * pi * v * 108.0)
    drape = 0.58 * macro + 0.30 * med

    seam = np.zeros((n, n), dtype=np.float64)
    for pos in (0.25, 0.75):
        seam = np.maximum(seam, 0.50 * np.exp(-((np.abs(u - pos) / 0.0045) ** 2)))

    # Oil-stain & salvage soot patches on weathered canvas
    oil = np.clip(-macro * 0.55 + 0.28 * med, 0.0, 0.65) * oil_amt
    dust = np.clip(macro * 0.35 + 0.22 * med, 0.0, 0.40) * 0.14

    height = 0.5 + 0.11 * twill + 0.09 * warp + 0.07 * drape - 0.12 * seam + 0.025 * fine
    ao = np.clip(0.94 + 0.045 * drape + 0.025 * twill - 0.16 * seam - 0.12 * oil, 0.68, 1.0)
    tone = 0.99 + 0.055 * drape + 0.032 * twill + 0.02 * med + 0.015 * fine - 0.14 * seam

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.30 * (drape + 0.42), 0.0, 0.42)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = mixed * tone[..., None] * ao[..., None]
    # Darken oil stains slightly & add subtle dusty grit
    albedo = albedo * (1.0 - 0.42 * oil[..., None]) + dust[..., None] * np.array([0.16, 0.15, 0.12])
    albedo = np.clip(albedo, 0.0, 1.0)

    # Oil stains slightly lower canvas roughness (greasy matte sheen)
    rough = np.clip(rough_base - 0.18 * oil - 0.04 * sheen_m + 0.05 * med - 0.02 * twill + 0.08 * seam, 0.64, 0.96)
    metal = np.full((n, n), 0.02, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.55 + 0.45 * twill_lum, 0.65, 1.35)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * twill_lum, 0.72, 1.02), 0.66, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.64, 0.96)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.19 * twill_hp + 0.11 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_hazard_stencil_tile(seed, base_hex="6e726a"):
    """Weathered industrial salvage armor/trim with amber-ochre & charcoal hazard warning stencil stripes."""
    albedo, orm, _ = _make_industrial_plate_tile(
        seed, base_hex=base_hex, rough_base=0.56, metal_base=0.42, panel_lines=False, wear_amt=0.22, chip_amt=0.24
    )
    rng = np.random.default_rng(seed + 77)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Diagonal industrial salvage hazard warning chevrons + horizontal stencil frame bands
    diag = np.sin(2.0 * pi * (u * 8.0 + v * 8.0))
    band_mask = _smoothstep(0.18, 0.24, v) * (1.0 - _smoothstep(0.76, 0.82, v))
    amber_mask = _smoothstep(-0.08, 0.08, diag) * band_mask
    charcoal_mask = (1.0 - _smoothstep(-0.08, 0.08, diag)) * band_mask

    # Crisp dark-red/rust salvage stencil border bars along top & bottom edges
    rust_bar = (
        (_smoothstep(0.08, 0.12, v) * (1.0 - _smoothstep(0.15, 0.18, v)))
        + (_smoothstep(0.82, 0.85, v) * (1.0 - _smoothstep(0.88, 0.92, v)))
    )

    # Realistic chipped paint wear breaking up the painted hazard stencil
    wear_n = _tile_noise(rng, n, (6, 14, 28))
    paint_keep = _smoothstep(-0.36, 0.05, wear_n + 0.18)

    amber_col = _hex("c4842d")   # Weathered industrial safety ochre (never neon!)
    dark_col = _hex("232629")
    rust_col = _hex("96422c")

    a_m = (amber_mask * paint_keep * 0.84)[..., None]
    d_m = (charcoal_mask * paint_keep * 0.82)[..., None]
    r_m = (rust_bar * paint_keep * 0.82)[..., None]

    albedo = albedo * (1.0 - a_m) + amber_col * a_m
    albedo = albedo * (1.0 - d_m) + dark_col * d_m
    albedo = np.clip(albedo * (1.0 - r_m) + rust_col * r_m, 0.0, 1.0)

    paint_total = np.clip((amber_mask + charcoal_mask + rust_bar) * paint_keep, 0.0, 1.0)
    ao = orm[:, :, 0]
    rough = np.clip(orm[:, :, 1] + 0.14 * paint_total, 0.34, 0.86)
    metal = np.clip(orm[:, :, 2] * (1.0 - 0.72 * paint_total), 0.08, 0.65)
    height = 0.5 + 0.07 * paint_total + 0.03 * wear_n
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_industrial_leather_tile(seed, base_hex="4a4339"):
    """Heavy oiled dark olive-umber industrial saddle leather for utility belt, pouches & apron trim (pbr_saddle_leather.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.70 * tinted + 0.30 * (base * np.clip(0.55 + 0.45 * l_lum, 0.55, 1.38)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.38, 0.0, 0.28)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.05, 0.042, 0.030]), 0.0, 1.0)
        ao = np.clip(0.84 + 0.16 * l_lum, 0.62, 1.0)
        rough = np.clip(0.62 - 0.12 * burnish + 0.12 * np.clip(1.0 - l_lum, 0.0, 0.6) - 0.025 * l_hp, 0.38, 0.88)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        height = np.clip(0.52 + 0.19 * l_hp + 0.16 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)
    macro = _tile_noise(rng, n, (2, 4, 8))
    return (
        np.clip(base * (0.98 + 0.07 * macro)[..., None], 0.0, 1.0),
        np.dstack((np.full((n, n), 0.90), np.full((n, n), 0.64), np.full((n, n), 0.04))),
        _height_to_normal(0.5 + 0.08 * macro, strength=2.6),
    )


def _make_hydraulic_undersuit_tile(seed, base_hex="24272b"):
    """Ribbed matte charcoal-graphite hydraulic undersuit, armored joint bellows & lugged mag-boot rubber."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    ribs = np.sin(2.0 * pi * v * 28.0) * 0.58 + np.sin(2.0 * pi * v * 56.0) * 0.18
    mesh = np.sin(2.0 * pi * u * 92.0) * np.cos(2.0 * pi * v * 92.0) * 0.24

    base = _hex(base_hex)
    ao = np.clip(0.89 + 0.09 * ribs + 0.03 * macro, 0.64, 1.0)
    albedo = np.clip(base * (1.0 + 0.10 * ribs + 0.04 * mesh + 0.02 * fine)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.75 - 0.05 * ribs + 0.05 * macro + 0.02 * fine, 0.56, 0.92)
    metal = np.full((n, n), 0.10, dtype=np.float64)
    height = 0.5 + 0.19 * ribs + 0.07 * mesh + 0.02 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.7)


def _make_visor_dark_tile(seed, base_hex="121b22"):
    """Glossy deep smoked-graphite optical visor cavity & forearm diagnostic display glass."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    scan = np.sin(2.0 * pi * v * 48.0) * 0.035
    base = _hex(base_hex)
    tint = _hex("1f3b49")
    albedo = np.clip(base + (tint - base) * (0.26 * np.exp(-(r / 0.36) ** 2))[..., None] + scan[..., None] * 0.04, 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.92), np.full((n, n), 0.16), np.full((n, n), 0.32)))
    return albedo, orm, _height_to_normal(0.5 + 0.035 * scan, strength=1.2)


def _make_cyan_signal_tile(seed, base_hex="5ee6ff"):
    """Cool ice-cyan emissive helmet optics, brow lamp lens & forearm diagnostic readout (NEVER on chest!)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.28) ** 2)
    falloff = 1.0 - _smoothstep(0.14, 0.50, r)
    base = _hex(base_hex)
    hot = _hex("ccf8ff")
    rim = _hex("1d85a6")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (hot - col) * (0.46 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.18), np.full((n, n), 0.08)))
    return albedo, orm, _height_to_normal(0.5 + 0.06 * core, strength=1.0)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev polish (industrial tonal contrast & weathered depth)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v27_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.005 0.028) '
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
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_salvage_canvas_tile(2700, "373c36", "4a5048", rough_base=0.89, oil_amt=0.26)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_industrial_plate_tile(2701, "82867e", rough_base=0.52, metal_base=0.54, panel_lines=True, wear_amt=0.20, chip_amt=0.20)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_industrial_bronze_tile(2702, "a3805e")
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_helmet_alloy_tile(2703, "888c84")

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_signal_tile(2704, "5ee6ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_industrial_plate_tile(2705, "a0a5a8", rough_base=0.32, metal_base=0.76, panel_lines=False, wear_amt=0.12, chip_amt=0.06)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_hydraulic_undersuit_tile(2706, "24272b")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_industrial_leather_tile(2707, "4c443a")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_hazard_stencil_tile(2708, "6e726a")
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_visor_dark_tile(2709, "121b22")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_salvage_canvas_tile(2710, "242823", "30352e", rough_base=0.92, oil_amt=0.10)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_industrial_plate_tile(2711, "494e50", rough_base=0.52, metal_base=0.58, panel_lines=True, wear_amt=0.16, chip_amt=0.14)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v27_albedo.png")
    p_normal = _save(tiles_n, "v27_normal.png")
    p_orm = _save(tiles_o, "v27_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V27 INDUSTRIAL PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
