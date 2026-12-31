"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #35 High Inquisitor Malakor.

Team 2 — Forge Meridian Wave 6 Rebuild (Priya Nair)
Blends all 4 seamless Nano Banana Pro PBR swatches (`pbr_wool_twill.png`, `pbr_saddle_leather.png`,
`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + chased bronze owl-mask & broad-collar filigree
normal relief + celestial star-forge brocade embroidery + GIMP 3.2 look-dev polish into:
    tools/sunday/textures/v35_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v35_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v35_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #35 High Inquisitor Malakor ("The Star-Forge Warden"):
    0  : Deep midnight slate-indigo woven inquisitor wool-velvet (pbr_wool_twill.png)
    1  : Seamless celestial constellation & starlight brocade (Flap panels, stoles, shoulder mantles, cape border)
    2  : Chased burnished antique Star-Forge bronze/gold (pbr_hammered_brass.png)
    3  : Planar-projected engraved burnished-bronze ceremonial owl visage mask (heart-disc feather relief & fluted chin)
    4  : Luminous amethyst-sapphire optical star-glow (emissive Pilot light for recessed owl Gaze slits)
    5  : Dedicated bespoke heraldic front Sash banner (vertical spire, celestial eclipse ring & nested diamond sigil)
    6  : Deep matte obsidian-charcoal under-layer (recessed eye sockets, throat seal, under-trousers, soles)
    7  : Oiled plum-espresso forge-warden saddle leather (pbr_saddle_leather.png — belt backing, straps)
    8  : Chased concentric Star-Forge ceremonial broad-collar filigree (pbr_hammered_brass.png + arched scalloped lappets)
    9  : Faceted pale-sapphire / amethyst-blue Star-Forge crystal gem (forehead, collar, chest, belt, wrists)
    10 : Deep midnight void-indigo starry cape/robe inner lining (pbr_wool_twill.png + subtle cosmic starlight dust)
    11 : Smoked burnished bronze-titanium armor plate (pbr_hammered_brass.png + pbr_brushed_titanium.png — gauntlets, knees & boots)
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_indigo_wool_tile(seed, base_hex="2a2544", sheen_hex="3d3661", rough_base=0.83, stars=False):
    """Deep midnight plum-indigo woven inquisitor velvet-wool blended with Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 92.0 + v * 32.0)) * 0.55 + np.sin(2.0 * pi * (v * 92.0 - u * 32.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 120.0) * np.cos(2.0 * pi * v * 120.0)
    drape = 0.58 * macro + 0.30 * med

    height = 0.5 + 0.10 * twill + 0.07 * warp + 0.06 * drape + 0.022 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.022 * twill - 0.04 * np.clip(-macro, 0.0, 1.0), 0.78, 1.0)
    tone = 0.99 + 0.06 * drape + 0.03 * twill + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(sheen_hex)
    sheen_m = np.clip(0.32 * (drape + 0.40), 0.0, 0.44)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.07 * sheen_m + 0.045 * med - 0.02 * twill + 0.02 * fine, 0.66, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.60 + 0.40 * twill_lum, 0.70, 1.30)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.85 + 0.15 * twill_lum, 0.75, 1.02), 0.74, 1.0)
        rough = np.clip(rough - 0.028 * twill_hp, 0.66, 0.95)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.16 * twill_hp + 0.09 * (twill_lum - 1.0), 0.0, 1.0)

    if stars:
        # Subtle cosmic starlight dust on the dark midnight inner cape lining (faithful to SourceCrops/35.jpg!)
        star_col = _hex("cfc6f2")
        gold_dust = _hex("d4ba88")
        for k in range(160):
            sx = int(rng.integers(10, n - 10))
            sy = int(rng.integers(10, n - 10))
            sr = float(rng.uniform(0.7, 1.7))
            bright = float(rng.uniform(0.28, 0.85))
            d2 = (x - sx) ** 2 + (y - sy) ** 2
            spot = np.exp(-d2 / (2.0 * sr * sr)) * bright
            col = gold_dust if (k % 3 == 0) else star_col
            albedo = np.clip(albedo * (1.0 - 0.65 * spot[..., None]) + col * (0.85 * spot[..., None]), 0.0, 1.0)
            rough = np.clip(rough - 0.25 * spot, 0.35, 0.95)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_celestial_brocade_tile(seed, base_hex="262544"):
    """Seamless deep midnight slate-indigo Star-Forge constellation brocade (Tile 1) for Flap0/1,
    twin hanging stoles, shoulder mantles, and cape border — delicate gold geometric star-charts
    and cosmic speckles WITHOUT repeated large circles! (Exact match to SourceCrops/35.jpg!)
    """
    albedo, orm, _ = _make_indigo_wool_tile(seed, base_hex=base_hex, sheen_hex="383760", rough_base=0.79, stars=True)
    n = TILE
    rng = np.random.default_rng(seed + 77)
    emb = np.zeros((n, n), dtype=np.float64)

    # Seamless tileable geometric celestial constellation network & slender astrolabe arcs
    nodes = [
        (0.10, 0.12), (0.26, 0.08), (0.42, 0.18), (0.60, 0.10), (0.82, 0.16), (0.94, 0.09),
        (0.16, 0.34), (0.34, 0.30), (0.52, 0.38), (0.72, 0.32), (0.88, 0.40),
        (0.08, 0.56), (0.28, 0.54), (0.48, 0.60), (0.68, 0.52), (0.86, 0.62),
        (0.18, 0.78), (0.38, 0.84), (0.56, 0.76), (0.76, 0.86), (0.92, 0.78),
        (0.10, 0.94), (0.46, 0.95), (0.82, 0.94),
    ]
    edges = [
        (0, 1), (1, 2), (2, 3), (3, 4), (4, 5),
        (0, 6), (2, 7), (2, 8), (3, 9), (4, 10),
        (6, 7), (7, 8), (8, 9), (9, 10),
        (6, 11), (6, 12), (7, 12), (8, 13), (9, 14), (10, 15),
        (11, 12), (12, 13), (13, 14), (14, 15),
        (11, 16), (12, 16), (12, 17), (13, 18), (14, 18), (14, 19), (15, 20),
        (16, 17), (17, 18), (18, 19), (19, 20),
        (16, 21), (17, 22), (18, 22), (19, 23), (20, 23),
    ]
    pts = [(round(px * n), round(py * n)) for px, py in nodes]
    for a, b in edges:
        cv2.line(emb, pts[a], pts[b], 0.52, thickness=2, lineType=cv2.LINE_AA)
    for pt in pts:
        cv2.circle(emb, pt, 3, 0.86, thickness=-1, lineType=cv2.LINE_AA)
    # Subtle delicate small astrolabe arcs & tiny diamond stars scattered across the brocade
    for cx_f, cy_f, r_f in ((0.24, 0.24, 0.065), (0.72, 0.68, 0.070), (0.48, 0.48, 0.055)):
        cv2.circle(emb, (round(cx_f * n), round(cy_f * n)), round(r_f * n), 0.44, thickness=1, lineType=cv2.LINE_AA)
    for cx_f, cy_f, s_f in ((0.64, 0.22, 0.036), (0.22, 0.68, 0.038), (0.82, 0.48, 0.032)):
        cx_i, cy_i, sr = round(cx_f * n), round(cy_f * n), round(s_f * n)
        d_pts = np.array([[cx_i, cy_i - sr], [cx_i + sr // 2, cy_i], [cx_i, cy_i + sr], [cx_i - sr // 2, cy_i]], dtype=np.int32)
        cv2.polylines(emb, [d_pts], True, 0.62, thickness=2, lineType=cv2.LINE_AA)
    # Fine gold starlight pinpricks
    for _ in range(90):
        sx = int(rng.integers(8, n - 8))
        sy = int(rng.integers(8, n - 8))
        cv2.circle(emb, (sx, sy), 1, float(rng.uniform(0.35, 0.72)), thickness=-1, lineType=cv2.LINE_AA)

    emb = np.clip(emb, 0.0, 1.0)
    emb_soft = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.65).astype(np.float64)

    gold_thread = _hex("bfa478")
    gold_hi = _hex("dec69a")
    thread_col = gold_thread * (1.0 - 0.35 * emb_soft[..., None]) + gold_hi * (0.35 * emb_soft[..., None])

    halo = np.clip(cv2.GaussianBlur(emb.astype(np.float32), (9, 9), 2.2).astype(np.float64) - emb_soft, 0.0, 1.0)
    albedo = albedo * (1.0 - 0.20 * halo[..., None])
    albedo = np.clip(albedo * (1.0 - 0.80 * emb_soft[..., None]) + thread_col * (0.80 * emb_soft[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.12 * halo + 0.06 * emb_soft), 0.70, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.52 * emb_soft) + 0.34 * emb_soft, 0.28, 0.94)
    metal = np.clip(orm[..., 2] + 0.68 * emb_soft, 0.015, 0.74)

    _, _, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    base_h = 0.5 + (0.14 * twill_hp if twill_hp is not None else 0.0)
    height = base_h + 0.24 * emb_soft - 0.04 * halo
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_sash_banner_tile(seed, base_hex="272646"):
    """Dedicated bespoke heraldic front Sash banner (Tile 5 — EXACT match to SourceCrops/35.jpg!).

    Features crisp antique-bronze side rails, central golden vertical spire line, radiant sun/star rays,
    iconic celestial eclipse ring, and lower nested diamond geometric sigil above the pointed chevron hem!
    """
    albedo, orm, _ = _make_indigo_wool_tile(seed, base_hex=base_hex, sheen_hex="3b3a66", rough_base=0.77, stars=True)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    grad = 0.92 + 0.14 * np.sin(pi * v) * (0.65 + 0.35 * np.sin(pi * u))
    albedo = np.clip(albedo * grad[..., None], 0.0, 1.0)

    emb = np.zeros((n, n), dtype=np.float64)

    # Double antique-bronze framing rails along left & right edges of Sash
    for bx in (0.055, 0.088, 0.912, 0.945):
        px_i = round(bx * n)
        cv2.line(emb, (px_i, 0), (px_i, n - 1), 0.92 if bx in (0.055, 0.945) else 0.58, thickness=3, lineType=cv2.LINE_AA)

    # Central vertical Star-Forge meridian spire line + upward radiant rays from eclipse ring
    cx = n // 2
    cv2.line(emb, (cx, round(0.05 * n)), (cx, round(0.40 * n)), 0.92, thickness=3, lineType=cv2.LINE_AA)
    cv2.line(emb, (cx, round(0.58 * n)), (cx, round(0.93 * n)), 0.72, thickness=2, lineType=cv2.LINE_AA)

    ring_cy = round(0.49 * n)
    ring_r = round(0.118 * n)
    for ang_deg in (-58, -36, -18, 18, 36, 58):
        rad = ang_deg * pi / 180.0
        x0 = round(cx + ring_r * 0.98 * sin(rad))
        y0 = round(ring_cy - ring_r * 0.98 * cos(rad))
        x1 = round(cx + ring_r * 2.20 * sin(rad))
        y1 = round(ring_cy - ring_r * 2.20 * cos(rad))
        cv2.line(emb, (x0, y0), (x1, y1), 0.64, thickness=2, lineType=cv2.LINE_AA)

    # Iconic Celestial Eclipse Ring
    cv2.circle(emb, (cx, ring_cy), ring_r, 0.98, thickness=5, lineType=cv2.LINE_AA)
    cv2.circle(emb, (cx, ring_cy), round(ring_r * 0.85), 0.45, thickness=2, lineType=cv2.LINE_AA)
    cv2.ellipse(emb, (cx, ring_cy), (ring_r, ring_r), 0, 220, 320, 1.0, thickness=8, lineType=cv2.LINE_AA)

    # Lower Nested Diamond Celestial Sigil
    d_cy = round(0.755 * n)
    for sc, th, val in ((1.0, 4, 0.95), (0.64, 3, 0.78), (0.30, 2, 0.62)):
        rx = round(0.20 * n * sc)
        ry = round(0.14 * n * sc)
        pts = np.array([[cx, d_cy - ry], [cx + rx, d_cy], [cx, d_cy + ry], [cx - rx, d_cy]], dtype=np.int32)
        cv2.polylines(emb, [pts], isClosed=True, color=val, thickness=th, lineType=cv2.LINE_AA)

    # Delicate side framing geometry connecting eclipse ring to lower diamond
    for sgn in (-1, 1):
        p0 = (round(cx + sgn * 0.10 * n), round(ring_cy + 0.08 * n))
        p1 = (round(cx + sgn * 0.27 * n), round(0.68 * n))
        p2 = (round(cx + sgn * 0.18 * n), round(0.87 * n))
        cv2.line(emb, p0, p1, 0.66, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(emb, p1, p2, 0.60, thickness=2, lineType=cv2.LINE_AA)

    emb = np.clip(emb, 0.0, 1.0)
    emb_soft = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.65).astype(np.float64)

    gold_thread = _hex("c5a776")
    gold_hi = _hex("e3ca99")
    thread_col = gold_thread * (1.0 - 0.35 * emb_soft[..., None]) + gold_hi * (0.35 * emb_soft[..., None])

    halo = np.clip(cv2.GaussianBlur(emb.astype(np.float32), (9, 9), 2.4).astype(np.float64) - emb_soft, 0.0, 1.0)
    albedo = albedo * (1.0 - 0.24 * halo[..., None])
    albedo = np.clip(albedo * (1.0 - 0.86 * emb_soft[..., None]) + thread_col * (0.86 * emb_soft[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.14 * halo + 0.08 * emb_soft), 0.68, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.56 * emb_soft) + 0.32 * emb_soft, 0.26, 0.94)
    metal = np.clip(orm[..., 2] + 0.72 * emb_soft, 0.015, 0.78)

    _, _, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    base_h = 0.5 + (0.14 * twill_hp if twill_hp is not None else 0.0)
    height = base_h + 0.28 * emb_soft - 0.05 * halo
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_chased_bronze_tile(seed, base_hex="b39666", patina_hex="4a3d2d", rough_base=0.35, metal_val=0.86):
    """Burnished antique Star-Forge bronze blended with Nano Banana pbr_hammered_brass.png + fine chased relief."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 36))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)

    # Subtle hand-chased burnishing brush lines + ornamental micro-fluting
    brush = np.sin(2.0 * pi * (v * 64.0 + 0.05 * macro)) * 0.25 + np.cos(2.0 * pi * u * 32.0) * 0.12
    c_base = _hex(base_hex)
    c_pat = _hex(patina_hex)

    patina = np.clip(-0.45 * macro + 0.25 * med, 0.0, 0.36)
    albedo = c_base * (1.0 - patina[..., None]) + c_pat * patina[..., None]
    albedo = np.clip(albedo * (1.0 + 0.06 * macro + 0.03 * med + 0.015 * fine + 0.02 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.14 * patina + 0.03 * macro, 0.72, 1.0)
    rough = np.clip(rough_base + 0.18 * patina + 0.04 * med + 0.02 * fine, 0.22, 0.62)
    metal = np.clip(metal_val - 0.26 * patina, 0.45, 0.94)
    height = 0.5 + 0.05 * macro + 0.04 * med + 0.025 * brush + 0.015 * fine

    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        b_mod = np.clip(0.72 + 0.28 * brass_lum, 0.78, 1.24)
        albedo = np.clip(albedo * b_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * brass_lum, 0.78, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.03 * brass_hp, 0.20, 0.64)
        height = 0.42 * height + 0.58 * np.clip(0.5 + 0.14 * brass_hp + 0.08 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_collar_filigree_tile(seed):
    """Dedicated chased concentric Star-Forge ceremonial broad-collar filigree (Tile 8).

    Matches SourceCrops/35.jpg's iconic wide Egyptian/Byzantine radial-scalloped & concentrically engraved
    bronze broad-collar! Uses pbr_hammered_brass.png + crisp raised radial petal ribs & chased glyph bands!
    """
    albedo, orm, _ = _make_chased_bronze_tile(seed, base_hex="b59868", patina_hex="3b3024", rough_base=0.34, metal_val=0.88)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)  # v=0 top (PNG row 0 = neck edge), v=1 bottom (PNG row 511 = outer scalloped rim)

    # Radial scalloped petal flutes along the lower half (v = 0.46..0.94) + fine concentric chased grooves above!
    flute_mask = _smoothstep(0.42, 0.50, v) * (1.0 - _smoothstep(0.92, 0.98, v))
    n_petals = 18.0
    petal_phase = np.abs(np.sin(pi * u * n_petals))
    # Deep oxidized groove between each radial scalloped lappet petal!
    petal_groove = (1.0 - _smoothstep(0.0, 0.18, petal_phase)) * flute_mask
    petal_dome = (petal_phase ** 0.55) * flute_mask

    # Fine concentric chased bands & ancient geometric tick-engravings on the upper collar tiers (v = 0.06..0.44)
    upper_mask = _smoothstep(0.04, 0.08, v) * (1.0 - _smoothstep(0.40, 0.46, v))
    conc_grooves = (
        np.exp(-((v - 0.10) / 0.012) ** 2)
        + np.exp(-((v - 0.22) / 0.012) ** 2)
        + np.exp(-((v - 0.34) / 0.012) ** 2)
        + np.exp(-((v - 0.44) / 0.014) ** 2)
        + np.exp(-((v - 0.94) / 0.014) ** 2)
    )
    tick_band1 = (0.5 + 0.5 * np.cos(2.0 * pi * u * 72.0)) * _smoothstep(0.11, 0.14, v) * (1.0 - _smoothstep(0.19, 0.21, v))
    tick_band2 = (0.5 + 0.5 * np.cos(2.0 * pi * u * 54.0 + pi * np.sin(2.0 * pi * v * 16.0))) * _smoothstep(0.24, 0.26, v) * (1.0 - _smoothstep(0.32, 0.34, v))
    beads = np.exp(-((v - 0.39) / 0.016) ** 2) * (0.5 + 0.5 * np.cos(2.0 * pi * u * 36.0)) ** 2

    # Dark oxidized recessed grooves & bright burnished high-relief petal crests
    dark_groove = np.clip(0.88 * petal_groove + 0.78 * conc_grooves + 0.32 * (1.0 - tick_band1) * upper_mask * 0.4, 0.0, 0.92)
    ridge_hi = np.clip(0.24 * petal_dome + 0.26 * beads + 0.16 * tick_band1 + 0.18 * tick_band2, 0.0, 0.48)

    c_dark = _hex("241e18")
    c_gold_hi = _hex("e0c694")
    albedo = albedo * (1.0 - 0.74 * dark_groove[..., None]) + c_dark * (0.74 * dark_groove[..., None])
    albedo = np.clip(albedo * (1.0 - 0.35 * ridge_hi[..., None]) + c_gold_hi * (0.35 * ridge_hi[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.52 * dark_groove + 0.06 * ridge_hi), 0.34, 1.0)
    rough = np.clip(orm[..., 1] + 0.32 * dark_groove - 0.10 * ridge_hi, 0.18, 0.78)
    metal = np.clip(orm[..., 2] - 0.38 * dark_groove + 0.06 * ridge_hi, 0.35, 0.95)

    _, _, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    h_base = 0.5 + (0.06 * brass_hp if brass_hp is not None else 0.0)
    height = h_base + 0.26 * petal_dome + 0.18 * beads + 0.09 * tick_band1 + 0.09 * tick_band2 - 0.30 * dark_groove
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)


def _make_owl_mask_face_tile(seed):
    """Planar-projected engraved burnished-bronze ceremonial owl visage mask (Tile 3)!

    Aligned directly to voyager_c35.py's frontal planar UV projection (px=-0.5..+0.5, py=-0.5 top..+0.5 chin):
      - Swept burnished-bronze owl-plume brow arches curving sharply inward to the central beak-bridge
      - Deep dark-obsidian recessed almond owl eye-socket cavities angled fiercely inward (ZERO eyeballs!)
      - Sculpted metallic vertical beak-bridge with crisp burnished ridge highlight
      - Concentric chased celestial scrollwork on the cheekbones & temples
      - Vertical fluted/grooved antique-bronze ceremonial grillwork over the lower cheeks & chin (EXACT 35.jpg!)
    """
    albedo, orm, _ = _make_chased_bronze_tile(seed, base_hex="a98e62", patina_hex="3d3328", rough_base=0.34, metal_val=0.86)
    n = TILE
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5  # -0.5..+0.5 left-to-right
    py = (yy + 0.5) / float(n) - 0.5  # -0.5 (crown/forehead) .. +0.5 (chin)
    ax = np.abs(px)

    obsidian = _hex("0c0a14")
    patina_dark = _hex("28211b")
    gold_hi = _hex("dfc592")

    # 1. Deeply Recessed Angled Almond Owl Eye-Socket Cavities (py ~ -0.02, ax ~ 0.165, tilted sharply inward!)
    # Rotate local eye coordinates by 22 deg so inner corners dip menacingly toward the owl beak!
    ca, sa = cos(0.38), sin(0.38)
    ex = ax - 0.160
    ey = py + 0.022
    rx_e = ex * ca + ey * sa
    ry_e = -ex * sa + ey * ca
    # Sharp almond lens shape
    eye_dist = np.sqrt((rx_e / 0.105) ** 2 + (ry_e / 0.048) ** 2)
    eye_socket = 1.0 - _smoothstep(0.68, 1.05, eye_dist)
    # Raised gleaming bronze orbital bezel rim encircling each recessed eye socket!
    eye_rim = np.exp(-((eye_dist - 1.08) / 0.14) ** 2)

    # 2. Swept Owl-Plume Brow Arches & Forehead V-Chevron Engraving
    brow_y = -0.095 - 0.42 * np.clip(ax - 0.02, 0.0, 0.34)
    brow_ridge = np.exp(-((py - brow_y) / 0.024) ** 2) * _smoothstep(0.01, 0.06, ax) * (1.0 - _smoothstep(0.32, 0.42, ax))
    brow_groove = np.exp(-((py - (brow_y - 0.026)) / 0.012) ** 2) * _smoothstep(0.02, 0.06, ax) * (1.0 - _smoothstep(0.32, 0.40, ax))
    # Secondary concentric feathered plume arc sweeping above brow
    plume2_y = brow_y - 0.054
    plume2 = np.exp(-((py - plume2_y) / 0.016) ** 2) * _smoothstep(0.04, 0.10, ax) * (1.0 - _smoothstep(0.30, 0.40, ax))

    # 3. Sculpted Central Metallic Owl Beak-Bridge (px ~ 0, py = -0.10..+0.26)
    beak_w = 0.026 + 0.018 * np.clip((0.12 - py) / 0.22, 0.0, 1.0)
    beak_ridge = np.exp(-(px / beak_w) ** 2) * _smoothstep(-0.14, -0.06, py) * (1.0 - _smoothstep(0.18, 0.30, py))
    beak_flank = (
        np.exp(-((ax - (beak_w + 0.016)) / 0.012) ** 2)
        * _smoothstep(-0.10, -0.02, py) * (1.0 - _smoothstep(0.18, 0.28, py))
    )

    # 4. Graceful Curved Owl-Plume Cheek Filigree & Tapered Chin Fluting (NO harsh straight comb stripes!)
    # Sweeps naturally inward along the heart-shaped owl facial disc from cheekbones to tapered chin!
    lower_mask = _smoothstep(0.06, 0.14, py) * (1.0 - _smoothstep(0.39, 0.46, py)) * (1.0 - _smoothstep(0.22, 0.34, ax))
    taper_denom = np.maximum(0.56 - 0.46 * np.clip(py - 0.06, 0.0, 0.38), 0.26)
    flute_u = px / taper_denom
    # Softly sculpted chased bronze feather-flutes (shallower, refined antique patina — not black stripes!)
    flute_wave = np.cos(2.0 * pi * flute_u * 8.5)
    flute_groove = _smoothstep(0.30, 0.85, -flute_wave) * lower_mask * (1.0 - 0.82 * beak_ridge) * 0.58
    flute_rib = _smoothstep(0.15, 0.80, flute_wave) * lower_mask * 0.65

    # Heart-shaped owl facial-disc border arc framing cheekbones and outer temples (EXACT 35.jpg!)
    cheek_arc_x = 0.265 - 0.30 * np.clip(py + 0.02, 0.0, 0.40) ** 1.15
    cheek_groove = np.exp(-((ax - cheek_arc_x) / 0.014) ** 2) * _smoothstep(-0.08, 0.02, py) * (1.0 - _smoothstep(0.34, 0.42, py))
    cheek_rib = np.exp(-((ax - (cheek_arc_x + 0.018)) / 0.013) ** 2) * _smoothstep(-0.08, 0.02, py) * (1.0 - _smoothstep(0.34, 0.42, py))
    # Subtle arched chased filigree scrolls under each eye socket (museum-grade metalwork detail!)
    sub_eye = np.exp(-(((ax - 0.155) / 0.075) ** 2)) * np.exp(-(((py - (0.078 - 0.14 * ax)) / 0.010) ** 2))

    # Combine chased dark patina grooves & gleaming burnished bronze relief!
    grooves = np.clip(0.75 * flute_groove + 0.72 * brow_groove + 0.68 * beak_flank + 0.70 * cheek_groove + 0.50 * sub_eye, 0.0, 0.86)
    highs = np.clip(0.58 * eye_rim + 0.56 * brow_ridge + 0.54 * beak_ridge + 0.32 * flute_rib + 0.34 * plume2 + 0.34 * cheek_rib, 0.0, 0.88)

    albedo = albedo * (1.0 - 0.66 * grooves[..., None]) + patina_dark * (0.66 * grooves[..., None])
    albedo = albedo * (1.0 - 0.44 * highs[..., None]) + gold_hi * (0.44 * highs[..., None])
    # Deep matte obsidian inside the recessed almond owl eye sockets!
    albedo = np.clip(albedo * (1.0 - 0.96 * eye_socket[..., None]) + obsidian * (0.96 * eye_socket[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.50 * grooves - 0.80 * eye_socket + 0.08 * highs), 0.16, 1.0)
    rough = np.clip(orm[..., 1] + 0.26 * grooves + 0.58 * eye_socket - 0.12 * highs, 0.16, 0.95)
    metal = np.clip(orm[..., 2] - 0.30 * grooves - 0.82 * eye_socket + 0.06 * highs, 0.02, 0.95)

    _, _, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    h_base = 0.5 + (0.05 * brass_hp if brass_hp is not None else 0.0)
    height = h_base + 0.30 * highs - 0.22 * grooves - 0.48 * eye_socket
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)


def _make_star_glow_tile(seed, base_hex="9daeff"):
    """Luminous pale sapphire-amethyst optical glow (Tile 4, emissive Pilot light) for recessed owl Gaze slits."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt((u * 0.85) ** 2 + (v * 1.35) ** 2)

    core = np.exp(-(r / 0.22) ** 2)
    falloff = 1.0 - _smoothstep(0.10, 0.52, r)
    rim = _hex("5048a8")
    base = _hex(base_hex)
    white_ice = _hex("eef2ff")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (white_ice - col) * (0.62 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.16), np.full((n, n), 0.05)))
    return albedo, orm, _height_to_normal(0.5 + 0.08 * core, strength=1.2)


def _make_dark_titanium_tile(seed, base_hex="504b5e"):
    """Forged dark gunmetal-pewter Star-Forge alloy blended with Nano Banana pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    brush = np.sin(2.0 * pi * (v * 96.0 + 0.04 * macro)) * 0.35 + np.sin(2.0 * pi * v * 180.0) * 0.15

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.98 + 0.07 * macro + 0.03 * med + 0.025 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.78, 1.0)
    rough = np.clip(0.36 + 0.06 * med - 0.03 * brush, 0.22, 0.56)
    metal = np.full((n, n), 0.82, dtype=np.float64)
    height = 0.5 + 0.06 * macro + 0.03 * brush + 0.03 * med

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        t_mod = np.clip(0.70 + 0.30 * ti_lum, 0.76, 1.24)
        albedo = np.clip(albedo * t_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * ti_lum, 0.78, 1.02), 0.74, 1.0)
        rough = np.clip(rough - 0.035 * ti_hp, 0.20, 0.58)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.14 * ti_hp + 0.08 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


def _make_smoked_bronze_armor_tile(seed, base_hex="7d6b56"):
    """Smoked burnished bronze-pewter armor plate blending pbr_hammered_brass.png + pbr_brushed_titanium.png."""
    a_b, o_b, _ = _make_chased_bronze_tile(seed, base_hex=base_hex, patina_hex="352c25", rough_base=0.40, metal_val=0.80)
    a_t, o_t, _ = _make_dark_titanium_tile(seed + 19, base_hex="64584e")
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    rib = 0.5 + 0.5 * np.cos(2.0 * pi * v * 12.0)
    albedo = np.clip(0.68 * a_b + 0.32 * a_t, 0.0, 1.0) * (0.94 + 0.09 * rib)[..., None]
    orm = 0.68 * o_b + 0.32 * o_t
    _, _, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    _, _, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    h = 0.5 + 0.06 * rib + (0.08 * brass_hp if brass_hp is not None else 0.0) + (0.05 * ti_hp if ti_hp is not None else 0.0)
    return np.clip(albedo, 0.0, 1.0), orm, _height_to_normal(h, strength=2.4)


def _make_leather_tile(seed, base_hex="3c2f3b"):
    """Oiled dark plum-espresso forge-warden leather blended with Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.98 + 0.08 * macro + 0.04 * med + 0.02 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.94 + 0.05 * macro, 0.76, 1.0)
    rough = np.clip(0.56 + 0.08 * med + 0.03 * fine, 0.38, 0.76)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.5 + 0.06 * macro + 0.04 * med + 0.02 * fine

    _, lth_lum, lth_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if lth_lum is not None:
        l_mod = np.clip(0.62 + 0.38 * lth_lum, 0.70, 1.28)
        albedo = np.clip(albedo * l_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * lth_lum, 0.76, 1.02), 0.72, 1.0)
        rough = np.clip(rough - 0.04 * lth_hp, 0.34, 0.78)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.16 * lth_hp + 0.10 * (lth_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_sapphire_gem_tile(seed, base_hex="6e86d6"):
    """Faceted luminous pale-sapphire / amethyst-blue Star-Forge crystal gem (Tile 9 — forehead, collar, belt)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    facet = 0.5 + 0.5 * np.cos(8.0 * ang + 0.35) * (1.0 - _smoothstep(0.05, 0.48, r) * 0.35)
    core = np.exp(-(r / 0.25) ** 2)
    star_cross = np.exp(-((np.abs(u) / 0.032) ** 2 + (r / 0.30) ** 2)) + np.exp(-((np.abs(v) / 0.032) ** 2 + (r / 0.30) ** 2))
    deep = _hex("2c3876")
    base = _hex(base_hex)
    hi = _hex("dce8ff")

    col = deep * (1.0 - 0.78 * facet[..., None]) + base * (0.78 * facet[..., None])
    col = col + (hi - col) * np.clip(0.58 * core + 0.22 * facet * (1.0 - r * 1.3).clip(0.0, 1.0) + 0.30 * star_cross, 0.0, 0.92)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    ao = np.clip(0.90 + 0.10 * core, 0.82, 1.0)
    rough = np.clip(0.11 + 0.06 * (1.0 - facet), 0.06, 0.22)
    metal = np.full((n, n), 0.24, dtype=np.float64)
    height = 0.5 + 0.24 * core + 0.16 * facet
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (refined contrast & crisp chased metallic micro-pop)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v35_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.008 0.026) '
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

    # Bottom row (0..3) — deeper aristocratic midnight slate-indigo & antique Star-Forge bronze!
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_indigo_wool_tile(3500, "212038", "333256", rough_base=0.83, stars=False)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_celestial_brocade_tile(3501, "262544")
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_chased_bronze_tile(3502, "b3986c", "423629", rough_base=0.33, metal_val=0.87)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_owl_mask_face_tile(3503)

    # Middle row (4..7) — Tile 5 is now the dedicated bespoke heraldic Sash banner!
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_star_glow_tile(3504, "a8b8ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_sash_banner_tile(3505, "272646")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_indigo_wool_tile(3506, "141320", "1e1c30", rough_base=0.90, stars=False)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(3507, "352c38")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_collar_filigree_tile(3508)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_sapphire_gem_tile(3509, "7a94e4")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_indigo_wool_tile(3510, "15142a", "211f3f", rough_base=0.86, stars=True)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_smoked_bronze_armor_tile(3511, "786856")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v35_albedo.png")
    p_normal = _save(tiles_n, "v35_normal.png")
    p_orm = _save(tiles_o, "v35_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V35 MALAKOR PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
