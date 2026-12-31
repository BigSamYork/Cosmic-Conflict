"""Reproducible 2048x1536 (512x512 per tile) photorealistic tactical PBR atlas generator for #30 Sector Warden Ronin.

Team 2 — Forge Meridian (Devon Briggs)
Blends all 4 Nano Banana Pro seamless PBR swatches (`pbr_wool_twill.png`, `pbr_saddle_leather.png`,
`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + crisp hard-surface armor panel bevels &
micro-scratches + GIMP 3.2 look-dev polish into:
    tools/sunday/textures/v30_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v30_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v30_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #30 Sector Warden Ronin ("The Cybernetic Enforcer"):
    0  : Weathered dark-slate rim-patrol wool twill mantle & kusazuri cloth (pbr_wool_twill.png)
    1  : Primary brushed dark-slate titanium exo-armor plates with micro-bevels & edge wear (pbr_brushed_titanium.png)
    2  : Burnished hammered copper-bronze tactical trim, latches, ear-rings & accents (pbr_hammered_brass.png)
    3  : Continuous sculpted dark brushed-titanium & obsidian tactical faceplate alloy (pbr_brushed_titanium.png)
    4  : Luminous cyan-ice emissive recessed optical visor & telemetry bars
    5  : Machined satin gunmetal-steel hardware, belt buckle, hinge hubs & bevels (pbr_brushed_titanium.png)
    6  : Ribbed matte obsidian-charcoal ballistic undersuit, joint bellows & boot soles
    7  : Weathered charcoal-umber tactical saddle leather pouches, belt & baton holster (pbr_saddle_leather.png)
    8  : Burnt-copper-trimmed weathered armored-cloth rim-patrol border weave (pbr_wool_twill.png + geometric border)
    9  : Glossy dark obsidian-cyan recessed optical visor housing
    10 : Deep void-slate matte inner cloth lining (inner mantle & kusazuri backing, pbr_wool_twill.png)
    11 : Dark anodized gunmetal-obsidian secondary armor lames & dorsal pack casing (pbr_brushed_titanium.png)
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG top-down -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _scratches(rng, n, count=52):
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
        length = rng.uniform(n * 0.05, n * 0.22)
        width = rng.uniform(0.65, 1.45)
        acc += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.35, 0.95)
    return np.clip(acc, 0.0, 1.2)


def _make_titanium_armor_tile(seed, base_hex="636e7b", rough_base=0.34, metal_base=0.80,
                              panel_lines=True, wear_amt=0.14):
    """Brushed dark-slate titanium tactical exo-armor blended with pbr_brushed_titanium.png + crisp bevels."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    scr = _scratches(rng, n, count=54)

    # Fine directional brushed metal grain
    brush = np.sin(2.0 * pi * (v * 140.0 + 0.04 * macro)) * 0.14 + np.sin(2.0 * pi * (u * 18.0 + v * 72.0)) * 0.05

    seam = np.zeros((n, n), dtype=np.float64)
    bevel_hi = np.zeros((n, n), dtype=np.float64)
    if panel_lines:
        # Crisp machined aerospace armor panel seams & chamfered highlight rims
        for pos in (0.14, 0.50, 0.86):
            d_v = np.abs(v - pos)
            seam = np.maximum(seam, np.exp(-((d_v / 0.0042) ** 2)))
            bevel_hi = np.maximum(bevel_hi, np.exp(-(((v - (pos + 0.007)) / 0.0055) ** 2)))
        for pos in (0.25, 0.75):
            d_u = np.abs(u - pos)
            seam = np.maximum(seam, 0.78 * np.exp(-((d_u / 0.0040) ** 2)))
            bevel_hi = np.maximum(bevel_hi, 0.70 * np.exp(-(((u - (pos + 0.006)) / 0.0050) ** 2)))
        # Subtle recessed hex-bolt rivets near panel corners
        for rx_p in (0.28, 0.72):
            for ry_p in (0.17, 0.47, 0.53, 0.83):
                r_d = np.sqrt((u - rx_p) ** 2 + (v - ry_p) ** 2)
                seam = np.maximum(seam, 0.85 * np.exp(-(((r_d - 0.011) / 0.0028) ** 2)))
                bevel_hi = np.maximum(bevel_hi, 0.65 * np.exp(-((r_d / 0.007) ** 2)))

    patina = np.clip(-macro * 0.34 + 0.16 * med, 0.0, 0.55)
    base = _hex(base_hex)
    edge_steel = np.clip(base * 1.48 + 0.08, 0.0, 1.0)

    ao = np.clip(0.95 - 0.10 * patina - 0.32 * seam - 0.06 * scr, 0.52, 1.0)
    tone = 0.99 + 0.06 * macro + 0.03 * brush + 0.015 * fine - 0.24 * seam
    albedo = base * tone[..., None] * ao[..., None]
    edge_mix = np.clip(wear_amt * scr + 0.28 * bevel_hi, 0.0, 0.65)
    albedo = np.clip(albedo * (1.0 - edge_mix[..., None]) + edge_steel * edge_mix[..., None], 0.0, 1.0)

    rough = np.clip(rough_base + 0.12 * patina - 0.10 * scr - 0.06 * bevel_hi + 0.16 * seam + 0.02 * fine, 0.16, 0.72)
    metal = np.clip(metal_base - 0.14 * patina + 0.10 * scr + 0.08 * bevel_hi - 0.25 * seam, 0.35, 0.96)
    height = 0.52 + 0.05 * macro + 0.04 * brush - 0.26 * seam + 0.09 * bevel_hi - 0.10 * scr + 0.015 * fine

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        ti_mod = np.clip(0.58 + 0.42 * ti_lum, 0.68, 1.32)
        albedo = np.clip(albedo * ti_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * ti_lum, 0.72, 1.02), 0.50, 1.0)
        rough = np.clip(rough + 0.06 * np.clip(1.0 - ti_lum, -0.35, 0.45) - 0.025 * ti_hp, 0.16, 0.72)
        height = 0.48 * height + 0.52 * np.clip(0.5 + 0.18 * ti_hp + 0.10 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_faceplate_tile(seed, base_hex="4a535f"):
    """Continuous dark brushed-titanium & obsidian tactical faceplate alloy (NO noisy seams, sleek satin sheen!)."""
    albedo, orm, _ = _make_titanium_armor_tile(
        seed, base_hex=base_hex, rough_base=0.28, metal_base=0.84, panel_lines=False, wear_amt=0.09
    )
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Ultra-fine vertical brushed micro-grain for clean sculpted specular roll across helmet dome & cheeks
    grain = np.sin(2.0 * pi * (u * 164.0 + 0.15 * np.sin(2.0 * pi * v * 4.0))) * 0.025
    albedo = np.clip(albedo * (1.0 + grain)[..., None], 0.0, 1.0)
    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    height = 0.5 + 0.06 * grain
    if ti_hp is not None:
        height = 0.45 * height + 0.55 * np.clip(0.5 + 0.12 * ti_hp + 0.08 * (ti_lum - 1.0), 0.0, 1.0)
    return albedo, orm, _height_to_normal(height, strength=2.2)


def _make_copper_bronze_tile(seed, base_hex="b9744a"):
    """Burnished hammered copper-bronze trim, temple inlays, clavicle clasps & latches (pbr_hammered_brass.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 116.0 + 0.05 * macro)) * 0.15
    patina = np.clip(-macro * 0.36 + 0.18 * med, 0.0, 0.55)

    base = _hex(base_hex)
    ao = np.clip(0.95 - 0.10 * patina, 0.72, 1.0)
    albedo = np.clip(
        base * (0.98 + 0.06 * macro + 0.04 * brush)[..., None] * ao[..., None]
        + patina[..., None] * np.array([-0.055, -0.028, -0.018]),
        0.0, 1.0,
    )
    rough = np.clip(0.27 + 0.14 * patina + 0.02 * brush, 0.15, 0.54)
    metal = np.clip(0.89 - 0.10 * patina, 0.65, 0.96)
    height = 0.52 + 0.06 * macro + 0.06 * brush

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.55 + 0.45 * brass_lum, 0.62, 1.38)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        b_mean = np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)
        albedo = np.clip(0.72 * albedo + 0.28 * np.clip(brass_rgb * (base / b_mean), 0.0, 1.0), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * brass_lum, 0.72, 1.04), 0.70, 1.0)
        rough = np.clip(rough + 0.06 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.14, 0.56)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.16 * brass_hp + 0.14 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_patrol_wool_tile(seed, base_hex="282e38", alt_hex="38404e", rough_base=0.86, dust_amt=0.14):
    """Weathered dark-slate rim-patrol heavy twill wool blended with Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 88.0 + v * 28.0)) * 0.55 + np.sin(2.0 * pi * (v * 88.0 - u * 28.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    drape = 0.58 * macro + 0.30 * med

    height = 0.5 + 0.11 * twill + 0.08 * warp + 0.07 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.048 * drape + 0.025 * twill - 0.05 * np.clip(-macro, 0.0, 1.0), 0.76, 1.0)
    tone = 0.99 + 0.06 * drape + 0.035 * twill + 0.02 * med + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.32 * (drape + 0.40), 0.0, 0.44)
    # Subtle rim-patrol asteroid grit weathering near bottom fold creases
    dust = np.clip(-drape * 0.44 + 0.20 * med, 0.0, 0.38) * dust_amt
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.14, 0.12, 0.11]), 0.0, 1.0)
    rough = np.clip(rough_base - 0.05 * sheen_m + 0.05 * med - 0.02 * twill + 0.02 * fine, 0.70, 0.96)
    metal = np.full((n, n), 0.015, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.56 + 0.44 * twill_lum, 0.66, 1.34)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * twill_lum, 0.72, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.70, 0.96)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.18 * twill_hp + 0.10 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


def _make_copper_trimmed_cloth_tile(seed, base_hex="2f3642"):
    """Burnt-copper & gunmetal tactical chevron border weave for rim-patrol mantle hem & kusazuri panels."""
    albedo, orm, _ = _make_patrol_wool_tile(seed, base_hex=base_hex, alt_hex="404958", rough_base=0.80, dust_amt=0.10)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    copper_pat = np.zeros((n, n), dtype=np.float64)
    steel_pat = np.zeros((n, n), dtype=np.float64)

    # Crisp horizontal burnt-copper patrol trim bands + geometric tactical chevron-lame weave
    for by in (0.14, 0.22, 0.78, 0.86):
        py_b = round(by * n)
        cv2.line(copper_pat, (0, py_b), (n - 1, py_b), 0.90, thickness=5 if by in (0.14, 0.86) else 3, lineType=cv2.LINE_AA)
    for by in (0.28, 0.72):
        py_b = round(by * n)
        cv2.line(steel_pat, (0, py_b), (n - 1, py_b), 0.75, thickness=2, lineType=cv2.LINE_AA)

    # Repeating rim-warden angular chevron / hexagonal patrol insignia along central band
    step = 64
    cy = n // 2
    for cx in range(0, n + step, step):
        pts_c = np.array([
            [cx - 24, cy + 16],
            [cx, cy - 18],
            [cx + 24, cy + 16],
        ], dtype=np.int32)
        cv2.polylines(copper_pat, [pts_c], False, 0.86, thickness=3, lineType=cv2.LINE_AA)
        pts_s = np.array([
            [cx - 14, cy + 28],
            [cx, cy + 8],
            [cx + 14, cy + 28],
        ], dtype=np.int32)
        cv2.polylines(steel_pat, [pts_s], False, 0.72, thickness=2, lineType=cv2.LINE_AA)

    copper_pat = cv2.GaussianBlur(copper_pat.astype(np.float32), (3, 3), 0.5).astype(np.float64)
    steel_pat = cv2.GaussianBlur(steel_pat.astype(np.float32), (3, 3), 0.5).astype(np.float64)

    copper_rgb = _hex("c4784a")
    steel_rgb = _hex("8b96a4")
    albedo = np.clip(
        albedo * (1.0 - 0.86 * copper_pat[..., None]) + copper_rgb * (0.86 * copper_pat[..., None]),
        0.0, 1.0,
    )
    albedo = np.clip(
        albedo * (1.0 - 0.65 * steel_pat[..., None]) + steel_rgb * (0.65 * steel_pat[..., None]),
        0.0, 1.0,
    )
    emb = np.clip(copper_pat + 0.8 * steel_pat, 0.0, 1.0)
    ao = np.clip(orm[:, :, 0] + 0.05 * emb, 0.72, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.44 * emb, 0.28, 0.90)
    metal = np.clip(orm[:, :, 2] + 0.68 * emb, 0.02, 0.78)
    weave = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    height = 0.5 + 0.08 * weave + 0.30 * emb
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_tactical_leather_tile(seed, base_hex="302d30"):
    """Weathered charcoal-umber tactical saddle leather for belt, hip pouches & thigh holster (pbr_saddle_leather.png)."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.72 * tinted + 0.28 * (base * np.clip(0.55 + 0.45 * l_lum, 0.55, 1.38)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.40, 0.0, 0.30)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.045, 0.038, 0.034]), 0.0, 1.0)
        ao = np.clip(0.84 + 0.16 * l_lum, 0.62, 1.0)
        rough = np.clip(0.58 - 0.14 * burnish + 0.12 * np.clip(1.0 - l_lum, 0.0, 0.6) - 0.025 * l_hp, 0.34, 0.86)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        height = np.clip(0.52 + 0.18 * l_hp + 0.16 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.5)
    macro = _tile_noise(rng, n, (2, 4, 8))
    return (
        np.clip(base * (0.98 + 0.07 * macro)[..., None], 0.0, 1.0),
        np.dstack((np.full((n, n), 0.90), np.full((n, n), 0.60), np.full((n, n), 0.04))),
        _height_to_normal(0.5 + 0.08 * macro, strength=2.6),
    )


def _make_ballistic_undersuit_tile(seed, base_hex="21252d"):
    """Ribbed dark obsidian-charcoal ballistic undersuit, joint bellows & tactical rubber soles."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    # Technical horizontal ballistic ribs + micro carbon-weave mesh
    ribs = np.sin(2.0 * pi * v * 26.0) * 0.55 + np.sin(2.0 * pi * v * 52.0) * 0.18
    mesh = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0) * 0.25

    base = _hex(base_hex)
    ao = np.clip(0.90 + 0.08 * ribs + 0.03 * macro, 0.66, 1.0)
    albedo = np.clip(base * (1.0 + 0.10 * ribs + 0.04 * mesh + 0.02 * fine)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.70 - 0.06 * ribs + 0.05 * macro + 0.02 * fine, 0.50, 0.88)
    metal = np.full((n, n), 0.12, dtype=np.float64)
    height = 0.5 + 0.18 * ribs + 0.07 * mesh + 0.02 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)


def _make_obsidian_visor_tile(seed, base_hex="0d1822"):
    """Glossy deep obsidian-cyan recessed optical visor housing."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    scan = np.sin(2.0 * pi * v * 44.0) * 0.04
    base = _hex(base_hex)
    tint = _hex("1b3a4b")
    albedo = np.clip(base + (tint - base) * (0.28 * np.exp(-(r / 0.36) ** 2))[..., None] + scan[..., None] * 0.04, 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.92), np.full((n, n), 0.14), np.full((n, n), 0.35)))
    return albedo, orm, _height_to_normal(0.5 + 0.04 * scan, strength=1.2)


def _make_cyan_optic_tile(seed, base_hex="3cdcf8"):
    """Luminous electric cyan-ice recessed optical visor & sternum/wrist telemetry bar glow."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.26) ** 2)
    falloff = 1.0 - _smoothstep(0.14, 0.50, r)
    base = _hex(base_hex)
    hot = _hex("a6f6ff")
    rim = _hex("14789c")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (hot - col) * (0.44 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.16), np.full((n, n), 0.08)))
    return albedo, orm, _height_to_normal(0.5 + 0.06 * core, strength=1.0)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (crisp metallic contrast & deep slate tonal balance)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v30_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.006 0.026) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=150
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
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_patrol_wool_tile(3000, "2d3440", "404a5a", rough_base=0.86, dust_amt=0.15)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_titanium_armor_tile(3001, "828e9c", rough_base=0.35, metal_base=0.64, panel_lines=True, wear_amt=0.16)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_copper_bronze_tile(3002, "cf8050")
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_faceplate_tile(3003, "5e6875")

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_optic_tile(3004, "3cdcf8")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_armor_tile(3005, "9ea9b6", rough_base=0.28, metal_base=0.76, panel_lines=False, wear_amt=0.11)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_ballistic_undersuit_tile(3006, "222730")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_tactical_leather_tile(3007, "383336")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_copper_trimmed_cloth_tile(3008, "343d4b")
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_obsidian_visor_tile(3009, "0a1824")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_patrol_wool_tile(3010, "181d26", "242b37", rough_base=0.90, dust_amt=0.06)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_titanium_armor_tile(3011, "4b5461", rough_base=0.40, metal_base=0.60, panel_lines=True, wear_amt=0.13)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v30_albedo.png")
    p_normal = _save(tiles_n, "v30_normal.png")
    p_orm = _save(tiles_o, "v30_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V30 TACTICAL PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
