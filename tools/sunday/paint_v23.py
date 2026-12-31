"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #23 Unit 09-Vesper.

Team 2 — Forge Meridian (Priya Nair)
Generates photorealistic PBR atlases:
    tools/sunday/textures/v23_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v23_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v23_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11 (11 = smooth porcelain blink + articulated mouth + brow inflection)
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3 ( 3 = open serene cyan-glass eyes & porcelain face)

Tile map for #23 Unit 09-Vesper ("The Synthetic Scholar"):
    0  : Slate-blue/teal woven scholar wool-silk cloth (Nano Banana pbr_wool_twill micro-weave for Cape & Flaps)
    1  : Satin-glaze ivory porcelain shell (low roughness ceramic glaze + subtle panel micro-bevel seam lines)
    2  : Champagne-gold / burnished precision brass (Nano Banana pbr_hammered_brass for seams, hydraulic fittings, trim)
    3  : Unit 09-Vesper open-eye ivory-porcelain android portrait (Nano Banana Pro v23_face.png -> outrider_eyes.gdshader)
    4  : Luminous electric-cyan optical telemetry (emissive Pilot light: core strip, rib vents, shoulder/hip/ear pips)
    5  : Brushed dark titanium-gunmetal alloy (Nano Banana pbr_brushed_titanium for exposed mechanical abdomen & joints)
    6  : Deep anodized carbon-obsidian mechanical chassis & ribbed waist bellows (matte dark inner core contrast)
    7  : Ivory porcelain with precision recessed champagne-gold scholarly panel seams & micro-bevel normals
    8  : Smooth unseamed satin ivory porcelain (calibrated directly to v23_face.png for hands, cuirass, smooth plates)
    9  : Woven slate-teal scholar cloth with champagne-gold geometric/circuit hem border pattern
    10 : Deep midnight slate-teal satin cloth lining (inner face of double-sided Cape & Flap panels)
    11 : Unit 09-Vesper blinked + articulated speaking mouth + subtle brow inflection (outrider_eyes.gdshader)
"""
from math import cos, pi, sin
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
NANO_FACE = NANO_DIR / "v23_face.png"


def _load_nano_pbr(filename):
    """Load a 512x512 seamless Nano Banana PBR texture, returning (rgb, norm_lum, highpass)."""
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
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_scholar_cloth_tile(seed, base_hex="2a3a48", sheen_hex="3e5669", rough_base=0.80):
    """Refined deep slate-blue/teal woven scholar wool-silk cloth blended with Nano Banana pbr_wool_twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 96.0 + v * 48.0))
    warp = np.sin(2.0 * pi * u * 116.0)
    weft = np.cos(2.0 * pi * v * 116.0)
    weave = 0.48 * twill + 0.52 * (warp * weft)
    drape = 0.60 * macro + 0.28 * med

    height = 0.5 + 0.10 * weave + 0.06 * drape + 0.022 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.025 * weave, 0.80, 1.0)
    tone = 1.00 + 0.065 * drape + 0.032 * weave + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(sheen_hex)
    sheen_m = np.clip(0.34 * (drape + 0.40), 0.0, 0.44)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.08 * sheen_m + 0.045 * med - 0.02 * weave + 0.02 * fine, 0.60, 0.92)
    metal = np.full((n, n), 0.02, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.64 + 0.36 * twill_lum, 0.74, 1.26)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * twill_lum, 0.76, 1.02), 0.74, 1.0)
        rough = np.clip(rough - 0.028 * twill_hp, 0.58, 0.94)
        height = 0.42 * height + 0.58 * np.clip(0.5 + 0.15 * twill_hp + 0.09 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_scholar_circuit_trim_tile(seed, base_hex="354958"):
    """Woven slate-teal scholar cloth with champagne-gold geometric/circuit border embroidery (matches 23.jpg cape!)."""
    albedo, orm, _ = _make_scholar_cloth_tile(seed, base_hex=base_hex, sheen_hex="4a6578", rough_base=0.72)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    emb = np.zeros((n, n), dtype=np.float64)
    # Crisp horizontal geometric-circuit scholar trim rails & angular stepped data traces
    for vy in (0.10, 0.16, 0.84, 0.90):
        py_i = round(vy * n)
        cv2.line(emb, (0, py_i), (n - 1, py_i), 0.82 if vy in (0.10, 0.90) else 0.55, thickness=2, lineType=cv2.LINE_AA)

    # Repeating angular geometric-scholar circuit fretwork across the center band
    for rep in range(4):
        ox = rep * (n // 4)
        pts = [
            (ox + 8, round(0.50 * n)),
            (ox + 28, round(0.50 * n)),
            (ox + 44, round(0.30 * n)),
            (ox + 84, round(0.30 * n)),
            (ox + 100, round(0.50 * n)),
            (ox + 120, round(0.50 * n)),
        ]
        for p, q in zip(pts[:-1], pts[1:]):
            cv2.line(emb, p, q, 0.78, thickness=2, lineType=cv2.LINE_AA)
        pts_lo = [
            (ox + 20, round(0.70 * n)),
            (ox + 44, round(0.70 * n)),
            (ox + 60, round(0.50 * n)),
            (ox + 92, round(0.50 * n)),
            (ox + 108, round(0.70 * n)),
            (ox + 124, round(0.70 * n)),
        ]
        for p, q in zip(pts_lo[:-1], pts_lo[1:]):
            cv2.line(emb, p, q, 0.58, thickness=1, lineType=cv2.LINE_AA)
        # Small geometric diamond nodes
        for nx_o, ny_o in ((ox + 64, round(0.30 * n)), (ox + 64, round(0.70 * n)), (ox + 14, round(0.50 * n))):
            cv2.circle(emb, (nx_o, ny_o), 4, 0.92, -1, lineType=cv2.LINE_AA)

    emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.5).astype(np.float64)
    gold_col = _hex("d8c394")
    cyan_hint = _hex("7ccce0")
    thread_col = 0.85 * gold_col + 0.15 * cyan_hint

    albedo = np.clip(albedo * (1.0 - 0.78 * emb[..., None]) + thread_col * (0.78 * emb[..., None]), 0.0, 1.0)
    ao = np.clip(orm[:, :, 0] + 0.04 * emb, 0.76, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.44 * emb, 0.22, 0.90)
    metal = np.clip(orm[:, :, 2] + 0.76 * emb, 0.02, 0.84)

    weave = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    height = 0.5 + 0.07 * weave + 0.28 * emb
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_porcelain_tile(seed, base_rgb, with_seams=True, seam_density=1.0):
    """Satin-glaze ivory porcelain ceramic shell with low roughness, ceramic luster, and micro-bevel seams."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Ultra-subtle ceramic glaze undulation (kiln-fired fine porcelain luster — silky, NEVER noisy!)
    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16))
    micro = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.8).astype(np.float64)
    micro /= (np.std(micro) + 1e-6)

    # Subtle glossy ivory ceramic sheen variation
    albedo = np.broadcast_to(base_rgb, (n, n, 3)).copy()
    albedo *= (1.0 + 0.018 * macro + 0.008 * med + 0.004 * micro)[..., None]
    # Warm ivory glaze undertone in gentle hollows
    albedo += (0.009 * np.clip(-macro, 0.0, 1.0))[..., None] * np.array([0.04, -0.02, -0.08])

    height = 0.56 + 0.025 * macro + 0.010 * med + 0.004 * micro
    ao = np.clip(0.97 + 0.025 * macro, 0.88, 1.0)
    # Satin-glaze ivory porcelain: crisp low roughness (0.18..0.27) so studio specular glides across curves!
    rough = np.clip(0.22 + 0.032 * med + 0.012 * micro, 0.16, 0.32)
    metal = np.full((n, n), 0.04, dtype=np.float64)

    if with_seams:
        # Precision recessed champagne-gold & dark-taupe micro-bevel synthetic shell panel seams
        seam_groove = np.zeros((n, n), dtype=np.float64)
        gold_inlay = np.zeros((n, n), dtype=np.float64)

        # Clean tileable architectural panel lines (horizontal & vertical + chamfered corners)
        for pos in (0.0, 0.5):
            px_i = int(round(pos * n)) % n
            cv2.line(seam_groove, (px_i, 0), (px_i, n - 1), 0.90, thickness=3, lineType=cv2.LINE_AA)
            cv2.line(gold_inlay, (px_i, 0), (px_i, n - 1), 0.75, thickness=1, lineType=cv2.LINE_AA)
        if seam_density > 0.7:
            for pos in (0.25, 0.75):
                py_i = int(round(pos * n)) % n
                cv2.line(seam_groove, (0, py_i), (n - 1, py_i), 0.80, thickness=2, lineType=cv2.LINE_AA)
                cv2.line(gold_inlay, (0, py_i), (n - 1, py_i), 0.65, thickness=1, lineType=cv2.LINE_AA)
            # Subtle chamfered micro-fastener dots near seam intersections
            for ix in (0, n // 2):
                for iy in (n // 4, 3 * n // 4):
                    for ox, oy in ((14, 14), (-14, 14), (14, -14), (-14, -14)):
                        cv2.circle(seam_groove, ((ix + ox) % n, (iy + oy) % n), 3, 0.70, -1, lineType=cv2.LINE_AA)
                        cv2.circle(gold_inlay, ((ix + ox) % n, (iy + oy) % n), 2, 0.85, -1, lineType=cv2.LINE_AA)

        # Wrap-aware Gaussian blur for crisp micro-bevel transitions
        pad = 12
        sg_pad = np.pad(seam_groove.astype(np.float32), pad, mode="wrap")
        bevel = cv2.GaussianBlur(sg_pad, (7, 7), 1.35)[pad:-pad, pad:-pad].astype(np.float64)
        seam_groove = cv2.GaussianBlur(sg_pad, (3, 3), 0.6)[pad:-pad, pad:-pad].astype(np.float64)
        gi_pad = np.pad(gold_inlay.astype(np.float32), pad, mode="wrap")
        gold_inlay = cv2.GaussianBlur(gi_pad, (3, 3), 0.55)[pad:-pad, pad:-pad].astype(np.float64)

        seam_dark = _hex("585046")
        champagne_gold = _hex("cdb482")

        albedo = albedo * (1.0 - 0.52 * seam_groove[..., None]) + seam_dark * (0.52 * seam_groove[..., None])
        albedo = albedo * (1.0 - 0.65 * gold_inlay[..., None]) + champagne_gold * (0.65 * gold_inlay[..., None])
        ao = np.clip(ao - 0.24 * bevel, 0.62, 1.0)
        rough = np.clip(rough + 0.14 * seam_groove - 0.08 * gold_inlay, 0.16, 0.55)
        metal = np.clip(metal + 0.78 * gold_inlay, 0.04, 0.86)
        height = np.clip(height - 0.24 * bevel - 0.12 * seam_groove, 0.0, 1.0)

    return np.clip(albedo, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_brass_tile(seed, base_hex="ccb27d"):
    """Champagne-gold / burnished precision brass blended with Nano Banana pbr_hammered_brass."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 124.0 + 0.05 * macro)) * 0.16

    base = _hex(base_hex)
    patina = np.clip(-macro * 0.30 + 0.14 * med, 0.0, 0.45)
    height = 0.52 + 0.04 * macro + 0.06 * brush
    ao = np.clip(0.96 - 0.07 * patina, 0.78, 1.0)
    albedo = np.clip(base * (1.0 + 0.05 * macro + 0.03 * brush)[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.22 + 0.10 * patina + 0.02 * brush, 0.14, 0.44)
    metal = np.clip(0.90 - 0.06 * patina, 0.74, 0.96)

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.66 + 0.34 * brass_lum, 0.70, 1.30)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        albedo = np.clip(0.80 * albedo + 0.20 * brass_rgb * (base / np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * brass_lum, 0.76, 1.04), 0.74, 1.0)
        rough = np.clip(rough + 0.05 * np.clip(1.0 - brass_lum, -0.30, 0.40) - 0.02 * brass_hp, 0.14, 0.48)
        height = 0.45 * height + 0.55 * np.clip(0.5 + 0.12 * brass_hp + 0.10 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


def _make_titanium_tile(seed, base_hex="3b424b", dark_chassis=False):
    """Brushed dark titanium-gunmetal alloy (or ribbed carbon-obsidian mechanical chassis) from Nano Banana pbr_brushed_titanium."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24))
    base = _hex(base_hex)

    ti_rgb, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_rgb is not None:
        ti_mean = np.maximum(ti_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(ti_rgb * (base / ti_mean), 0.0, 1.0)
        albedo = np.clip(0.76 * tinted + 0.24 * (base * np.clip(0.62 + 0.38 * ti_lum, 0.60, 1.38)[..., None]), 0.0, 1.0)
        ao = np.clip(0.86 + 0.14 * ti_lum, 0.68, 1.0)
        height = np.clip(0.52 + 0.16 * ti_hp + 0.12 * (ti_lum - 1.0), 0.0, 1.0)
    else:
        brush = np.sin(2.0 * pi * v * 140.0) * 0.18
        albedo = np.clip(base * (0.98 + 0.06 * macro + 0.03 * brush)[..., None], 0.0, 1.0)
        ao = np.clip(0.94 + 0.04 * macro, 0.78, 1.0)
        height = np.clip(0.5 + 0.06 * brush + 0.04 * med, 0.0, 1.0)

    if dark_chassis:
        # Subtle ribbed synthetic-muscle / hydraulic bellows grooves for dark inner mechanical abdomen & neck!
        ribs = 0.5 + 0.5 * np.sin(2.0 * pi * v * 18.0)
        cross = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 36.0 + v * 6.0))
        rib_depth = 0.68 * ribs + 0.32 * cross
        albedo = np.clip(albedo * (0.76 + 0.34 * rib_depth)[..., None], 0.0, 1.0)
        ao = np.clip(ao * (0.72 + 0.28 * rib_depth), 0.56, 1.0)
        rough = np.clip(0.56 - 0.14 * ribs + 0.05 * med, 0.34, 0.74)
        metal = np.clip(0.42 + 0.18 * ribs, 0.28, 0.68)
        height = np.clip(0.48 * height + 0.52 * rib_depth, 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)

    rough = np.clip(0.28 + 0.08 * np.clip(1.0 - (ti_lum if ti_lum is not None else 1.0), -0.35, 0.45) + 0.03 * med, 0.18, 0.46)
    metal = np.clip(0.86 + 0.06 * macro, 0.72, 0.96)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_cyan_telemetry_tile(seed, base_hex="66ecff"):
    """Luminous electric-cyan synthetic optical telemetry (Tile 4, emissive Pilot light)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.30) ** 2)
    scan = 0.92 + 0.08 * np.sin(2.0 * pi * v * 28.0)
    ring = np.exp(-((r - 0.34) / 0.025) ** 2) * 0.45

    base = _hex(base_hex)
    hot = np.array([0.90, 0.99, 1.00])
    col = base * scan[..., None] + (hot - base) * np.clip(0.65 * core + ring, 0.0, 1.0)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.08)))
    height = 0.5 + 0.06 * core + 0.03 * ring
    return albedo, orm, _height_to_normal(height, strength=1.4)


def _make_lining_tile(seed, base_hex="24333f"):
    """Deep midnight slate-teal satin lining for inner Cape & Flap panels."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    weave = np.sin(2.0 * pi * (u * 132.0 + 0.10 * macro)) * 0.45 + np.cos(2.0 * pi * v * 96.0) * 0.35
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 2.0 + 0.10 * macro))
    base = _hex(base_hex)
    hi = _hex("364d5e")
    albedo = np.clip((base * (1.0 - 0.24 * sheen[..., None]) + hi * (0.24 * sheen[..., None])) * (0.98 + 0.04 * macro)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.84, 1.0)
    rough = np.clip(0.58 - 0.08 * sheen + 0.03 * weave, 0.44, 0.74)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.06 * weave + 0.04 * macro, strength=1.9)


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v23_face.png onto Tile 3 (512x512).

    Measured landmarks in v23_face.png (1024x1024):
      - Left iris center:   (370.45, 495.66) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (652.65, 494.17) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (516.72, 773.00) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0

    src_pts = np.float32([
        [370.45, 495.66],
        [652.65, 494.17],
        [516.72, 773.00],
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


def _sample_vesper_porcelain(warped):
    """Sample satin ivory-porcelain base RGB directly from warped v23_face.png forehead & upper cheeks."""
    patch_forehead = warped[115:165, 210:302]
    patch_cheek_l = warped[285:335, 145:195]
    patch_cheek_r = warped[285:335, 317:367]
    return (
        0.42 * patch_forehead.mean(axis=(0, 1))
        + 0.29 * patch_cheek_l.mean(axis=(0, 1))
        + 0.29 * patch_cheek_r.mean(axis=(0, 1))
    )


def _paint_vesper_portrait(blinked=False):
    """Composite Nano Banana Pro ivory-porcelain synthetic portrait of #23 Unit 09-Vesper into Tile 3 & Tile 11.

    Sub-pixel registered to outrider_eyes.gdshader:
      - Open serene cyan-glass eyes, delicate sculpted brows & porcelain lips (blinked=False): Tile 3
      - Smooth porcelain blink + subtle articulated brow inflection + parted speaking mouth (blinked=True): Tile 11
    """
    n = TILE
    rng = np.random.default_rng(232026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()
    base_porcelain = _sample_vesper_porcelain(warped)

    # --- 1. Seamless luminous ivory-porcelain perimeter backdrop matching v23_face.png ---
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 16.0).astype(np.float64)
    micro = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    micro /= (np.std(micro) + 1e-6)

    backdrop = np.broadcast_to(base_porcelain, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.005 * mottle + 0.003 * micro)[..., None]

    # Generous anatomical oval mask preserving full porcelain face + fine champagne-gold temple/cheek seams!
    w_curve = np.where(
        py < -0.02,
        0.345 - 0.16 * np.clip(-0.02 - py, 0.0, 0.36) ** 1.35,
        0.345 - 0.18 * np.clip(py + 0.02, 0.0, 0.44) ** 1.45,
    )
    w_curve = np.maximum(w_curve, 0.19)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.36, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.43, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.84, 1.02, face_r)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # --- 2. Enhance luminous cyan-glass artificial irises & delicate synthetic brows ---
    ex = ax - 0.1394
    ey = py + 0.0212
    er = np.sqrt(ex * ex + ey * ey)

    # Almond eye aperture window matching v23_face.png eyelids
    u_eye = np.clip(ex / 0.070, -1.0, 1.0)
    in_eye_x = 1.0 - _smoothstep(0.80, 1.04, np.abs(ex) / 0.070)
    lid_up = -0.026 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.70) - 0.002 * u_eye
    lid_lo = +0.022 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.75) - 0.002 * u_eye
    eye_window = in_eye_x * _smoothstep(lid_up - 0.003, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.004, lid_lo + 0.003, ey))

    # Vivid luminous electric-cyan glass iris ring (radius 0.018..0.041 so it shines vividly around outrider_eyes.gdshader's pupil!)
    cyan_ring = eye_window * (1.0 - _smoothstep(0.032, 0.044, er)) * _smoothstep(0.008, 0.016, er)
    cyan_glow = eye_window * np.exp(-((er - 0.027) / 0.016) ** 2)
    iris_col = np.array([0.40, 0.94, 1.00])
    sclera_tint = np.array([0.78, 0.96, 1.00])
    img = img * (1.0 - 0.78 * cyan_ring[..., None]) + iris_col * (0.78 * cyan_ring[..., None])
    img = np.clip(img + 0.16 * cyan_glow[..., None] * sclera_tint, 0.0, 1.0)

    # Crisp dark-champagne upper lash-line rim to give the porcelain eye sockets jewel-like definition
    upper_lash = in_eye_x * np.exp(-((ey - (lid_up - 0.0015)) / 0.0032) ** 2)
    lash_col = np.array([0.26, 0.24, 0.22])
    img = img * (1.0 - 0.52 * upper_lash[..., None]) + lash_col * (0.52 * upper_lash[..., None])

    # Delicate sculpted synthetic porcelain-taupe brow arch (subtle in Tile 3, gently inflected/raised in Tile 11!)
    brow_u = (ax - 0.138) / 0.080
    brow_in = 1.0 - _smoothstep(0.80, 1.04, np.abs(brow_u))
    # Subtle expressive lift when blinking/speaking (blinked=True -> brow inflection!)
    brow_lift = -0.0085 if blinked else 0.0
    brow_arch = -0.094 + brow_lift - 0.015 * (1.0 - brow_u * brow_u) + 0.007 * brow_u
    brow_thick = 0.0056 * (1.0 - 0.40 * np.abs(brow_u))
    brow_m = brow_in * np.exp(-((py - brow_arch) / np.maximum(brow_thick, 0.0018)) ** 2)
    brow_col = np.array([0.42, 0.40, 0.37])  # Refined champagne-graphite synthetic brow inlay
    img = img * (1.0 - 0.48 * brow_m[..., None]) + brow_col * (0.48 * brow_m[..., None])

    # Gently lift porcelain face brightness (+7%) to match satin Head cranium luminance under outrider_eyes.gdshader!
    img = np.clip(img * 1.065 + 0.015, 0.0, 1.0)

    # --- 3. Tile 11: Smooth Satin Porcelain Closed Eyelids + Articulated Parted Speaking Mouth ---
    if blinked:
        # A. 100% closed smooth ivory-porcelain eyelids sampled cleanly from upper orbital porcelain (zero cyan bleed!)
        lid_patch = np.roll(img, shift=28, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (15, 15), 3.6).astype(np.float64)
        lid_tex = 0.35 * lid_patch + 0.45 * lid_smooth + 0.20 * np.clip(base_porcelain * 1.065 + 0.015, 0.0, 1.0)

        cover = in_eye_x * _smoothstep(lid_up - 0.014, lid_up - 0.002, ey) * (1.0 - _smoothstep(lid_lo + 0.002, lid_lo + 0.016, ey))
        cover = np.clip(cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.4).astype(np.float64) * 1.15, 0.0, 1.0)
        lid_dome = in_eye_x * np.exp(-((ey + 0.008) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.022 * lid_dome[..., None], 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        # Crisp closed porcelain eyelid seam with subtle champagne-taupe micro-crease
        closed_y = 0.0085 - 0.0070 * u_eye * u_eye - 0.0018 * u_eye
        closed_seam = in_eye_x * np.exp(-((ey - closed_y) / 0.0028) ** 2)
        seam_sh = in_eye_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0060) ** 2)
        seam_col = np.array([0.34, 0.31, 0.27])
        img *= 1.0 - 0.14 * seam_sh[..., None]
        img = img * (1.0 - 0.78 * closed_seam[..., None]) + seam_col * (0.78 * closed_seam[..., None])

        # B. Refined articulated parted porcelain speaking mouth (graceful synthetic speech aperture!)
        mouth_w = np.exp(-((px / 0.092) ** 2))
        upper_zone = _smoothstep(0.218, 0.246, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.306, 0.340, py)) * mouth_w
        dy_shift = (+4.0 * upper_zone - 7.5 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(img.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float64)

        u_lip = np.clip(px / 0.082, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.70, 0.96, np.abs(u_lip))
        up_inner = 0.250 + 0.009 * (u_lip ** 2)
        lo_inner = 0.276 - 0.019 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        # Sleek sculpted dark titanium-slate acoustic vocal cavity with delicate inner rim
        cavity_col = np.array([0.24, 0.29, 0.34])
        vocal_glow = cavity_m * np.exp(-((px / 0.036) ** 2) - (((py - 0.263) / 0.008) ** 2))
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = np.clip(parted + 0.16 * vocal_glow[..., None] * np.array([0.42, 0.88, 0.96]), 0.0, 1.0)

        mouth_blend = np.exp(-((px / 0.128) ** 2) - (((py - 0.264) / 0.078) ** 2))
        mouth_blend = _smoothstep(0.08, 0.55, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # --- 4. Clean satin ivory-porcelain in bottom-left UV corner for pole caps/hidden rear vertices ---
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    back_porcelain = np.clip(base_porcelain * 1.055 + 0.012, 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + back_porcelain * corner_m[..., None]

    # --- 5. Photo-Derived Porcelain Seam Normal Map + Satin Ceramic Glaze ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (9, 9), 2.0).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.4, -0.18, 0.18)

    socket = np.exp(-((ax - 0.1394) / 0.078) ** 2 - ((py + 0.022) / 0.048) ** 2)
    nose_under = np.exp(-(px / 0.048) ** 2 - ((py - 0.155) / 0.018) ** 2)

    porc_height = 0.5 + 0.085 * highpass + 0.008 * micro
    porc_ao = np.clip(0.98 - 0.04 * socket - 0.04 * nose_under, 0.86, 1.0)
    porc_rough = np.clip(0.24 + 0.03 * micro - 0.06 * eye_window, 0.14, 0.36)
    porc_metal = np.full((n, n), 0.04, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((porc_ao, porc_rough, porc_metal)), _height_to_normal(porc_height, strength=1.5)


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Calibrate ivory porcelain shell directly from Nano Banana Pro v23_face.png (matched to Orbital shader luminance!)
    warped_ref = _load_warped_nano_face()
    face_ivory = _sample_vesper_porcelain(warped_ref)
    shell_ivory = np.clip(face_ivory * np.array([0.935, 0.930, 0.918]), 0.0, 0.92)
    seam_ivory = np.clip(face_ivory * np.array([0.905, 0.900, 0.888]), 0.0, 0.90)
    ivory_hex = "{:02x}{:02x}{:02x}".format(*(int(round(c * 255.0)) for c in shell_ivory))

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_scholar_cloth_tile(2300, "2a3a48", "3e5669", rough_base=0.80)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_porcelain_tile(2301, shell_ivory, with_seams=True, seam_density=0.5)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_brass_tile(2302, "ccb27d")
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_vesper_portrait(blinked=False)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_telemetry_tile(2304, "66ecff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_titanium_tile(2305, "3d454f", dark_chassis=False)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_titanium_tile(2306, "20262e", dark_chassis=True)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_porcelain_tile(2307, seam_ivory, with_seams=True, seam_density=1.0)

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_porcelain_tile(2308, shell_ivory, with_seams=False)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_scholar_circuit_trim_tile(2309, "263644")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_lining_tile(2310, "1b2732")
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_vesper_portrait(blinked=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v23_albedo.png")
    p_normal = _save(tiles_n, "v23_normal.png")
    p_orm = _save(tiles_o, "v23_orm.png")
    print(f"V23 NANO BANANA PRO PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, porcelain=#{ivory_hex})")


if __name__ == "__main__":
    build_atlas()
