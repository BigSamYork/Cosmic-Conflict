"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #32 Scholar Thaddeus.

Team 2 — Forge Meridian (Priya Nair)
Generates GIMP 3.2-polished PBR atlases:
    tools/sunday/textures/v32_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v32_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v32_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11 (11 = blinked + speaking face for outrider_eyes.gdshader)
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3 ( 3 = open face for outrider_eyes.gdshader)

Tile map for #32 Scholar Thaddeus ("The Chrono-Archivist"):
    0  : Deep twilight slate-indigo woven wool/velvet scholar cloth (hood, cowl, robes, cape, sleeves)
    1  : Astronomical-clock embroidered indigo-plum scholar brocade with raised gold filigree threads
    2  : Burnished antique horological bronze-gold brass (goggles, clasps, buckles, pocket-clock, trim)
    3  : Scholar Thaddeus open-eye weathered older scholar portrait (auto-uses nano_banana/v32_face.png if present)
    4  : Luminous ice-cyan temporal optical lens & chronometer dial (emissive Pilot light)
    5  : Deep plum-charcoal satin lining & dark scholar trousers (inner hood, cape, sleeves, robe lining)
    6  : Salt-and-pepper silver-charcoal scholar hair (peeking hair framing forehead & temples)
    7  : Distressed chestnut-umber full-grain archival leather (belt, baldric, satchel, scroll straps, boots)
    8  : Warm weathered realistic scholar hand/throat skin (calibrated to Orbital luminance)
    9  : Oil-rubbed dark antique bronze & recessed optical lens housing (goggle barrels, boot soles, hardware)
    10 : Aged cream-ivory vellum parchment with faded sepia celestial-clock diagrams (hip scroll canisters)
    11 : Scholar Thaddeus blinked + speaking portrait (exact outrider_eyes.gdshader registration)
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
NANO_FACE = NANO_DIR / "v32_face.png"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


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
    blur = cv2.GaussianBlur(lum.astype(np.float32), (21, 21), 5.0).astype(np.float64)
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


def _height_to_normal(height, strength=2.4):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_scholar_wool_tile(seed, base_hex="38334e", alt_hex="4a4364", rough_base=0.82):
    """Heavy twilight slate-indigo woven wool-velvet scholar cloth with crisp twill weave & soft patina."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Fine heavy scholar herringbone-twill wool weave
    herring = np.sin(2.0 * pi * (u * 96.0 + 0.5 * np.sign(np.sin(2.0 * pi * v * 24.0)) * v * 96.0))
    warp = np.sin(2.0 * pi * u * 112.0)
    weft = np.cos(2.0 * pi * v * 112.0)
    weave = 0.44 * herring + 0.56 * (warp * weft)
    slub = np.sin(2.0 * pi * (v * 32.0 + 0.09 * macro)) * 0.14
    drape = 0.60 * macro + 0.28 * med

    height = 0.5 + 0.115 * weave + 0.04 * slub + 0.068 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.048 * drape + 0.028 * weave - 0.04 * np.clip(-macro, 0.0, 1.0), 0.80, 1.0)
    tone = 0.99 + 0.06 * drape + 0.036 * weave + 0.02 * med + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.32 * (drape + 0.42), 0.0, 0.42)
    dust = np.clip(-drape * 0.45 + 0.18 * med, 0.0, 0.35) * 0.11
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.11, 0.10, 0.12]), 0.0, 1.0)
    rough = np.clip(rough_base - 0.07 * sheen_m + 0.05 * med - 0.02 * weave + 0.02 * fine, 0.66, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)

    # Blend seamless Nano Banana Pro wool-twill weave albedo micro-detail & normal relief!
    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.62 + 0.38 * twill_lum, 0.72, 1.28)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * twill_lum, 0.76, 1.02), 0.74, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.68, 0.96)
        height = 0.45 * height + 0.55 * np.clip(0.5 + 0.16 * twill_hp + 0.09 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_embroidered_brocade_tile(seed, base_hex="3e3856"):
    """Astronomical-clock embroidered indigo-plum brocade with raised antique-gold filigree motifs."""
    albedo, orm, _ = _make_scholar_wool_tile(seed, base_hex=base_hex, alt_hex="51496e", rough_base=0.76)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Woven damask lattice under-pattern
    d1 = np.exp(-((np.sin(pi * (u * 8.0 + v * 8.0))) / 0.10) ** 2)
    d2 = np.exp(-((np.sin(pi * (u * 8.0 - v * 8.0))) / 0.10) ** 2)
    damask = np.clip((d1 + d2) * 0.24, 0.0, 0.36)

    # Tileable antique-gold astronomical clockwork & botanical-celestial embroidery (matches 32.jpg!)
    emb = np.zeros((n, n), dtype=np.float64)
    centers = [(0.25, 0.25), (0.75, 0.25), (0.50, 0.50), (0.25, 0.75), (0.75, 0.75)]
    for cx_f, cy_f in centers:
        cx, cy = round(cx_f * n), round(cy_f * n)
        cv2.circle(emb, (cx, cy), 44, 0.68, thickness=2, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), 32, 0.45, thickness=1, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), 9, 0.85, thickness=1, lineType=cv2.LINE_AA)
        # 12 delicate astronomical dial tick spokes
        for k in range(12):
            ang = 2.0 * pi * k / 12.0
            r0 = 33 if k % 3 == 0 else 36
            p0 = (round(cx + r0 * cos(ang)), round(cy + r0 * sin(ang)))
            p1 = (round(cx + 44 * cos(ang)), round(cy + 44 * sin(ang)))
            cv2.line(emb, p0, p1, 0.78 if k % 3 == 0 else 0.52, thickness=1, lineType=cv2.LINE_AA)
        # Graceful sweeping filigree scroll arcs connecting dials
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts = []
                for t in np.linspace(0.0, 1.0, 16):
                    px_i = round(cx + sx * (44.0 + 78.0 * t + 14.0 * sin(pi * t)))
                    py_i = round(cy + sy * (44.0 + 78.0 * t - 14.0 * sin(pi * t)))
                    pts.append((px_i % n, py_i % n))
                for p, q in zip(pts[:-1], pts[1:]):
                    if abs(p[0] - q[0]) < n // 2 and abs(p[1] - q[1]) < n // 2:
                        cv2.line(emb, p, q, 0.62, thickness=1, lineType=cv2.LINE_AA)

    # Fine vertical embroidered scroll borders & tiny star dots
    for bx in (0.04, 0.96, 0.50):
        px_b = round(bx * n)
        cv2.line(emb, (px_b, 0), (px_b, n - 1), 0.55, thickness=1, lineType=cv2.LINE_AA)
    for k in range(8):
        cy_d = round(((k + 0.5) / 8.0) * n)
        for bx in (0.09, 0.91):
            cx_d = round(bx * n)
            cv2.circle(emb, (cx_d, cy_d), 3, 0.80, -1, lineType=cv2.LINE_AA)

    emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.55).astype(np.float64)
    gold_thread = _hex("bfa068")
    bronze_thread = _hex("9b7e4c")
    thread_col = 0.70 * gold_thread + 0.30 * bronze_thread

    albedo = np.clip(
        albedo * (1.0 + 0.14 * damask[..., None]) * (1.0 - 0.76 * emb[..., None])
        + thread_col * (0.76 * emb[..., None]),
        0.0, 1.0,
    )
    ao = np.clip(orm[:, :, 0] - 0.04 * damask + 0.04 * emb, 0.76, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.08 * damask - 0.44 * emb, 0.24, 0.90)
    metal = np.clip(orm[:, :, 2] + 0.06 * damask + 0.78 * emb, 0.02, 0.86)

    weave = np.sin(2.0 * pi * u * 120.0) * np.cos(2.0 * pi * v * 120.0)
    height = 0.5 + 0.08 * weave + 0.10 * damask + 0.30 * emb
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_brass_tile(seed, base_hex="b6965e", metallic_val=0.88, rough_base=0.26, aged_dark=False):
    """Burnished antique horological bronze-gold brass (or oil-rubbed dark antique bronze)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.8).astype(np.float64)
    brush = 0.55 * streak * 0.22 + 0.45 * np.sin(2.0 * pi * (v * 132.0 + 0.05 * macro)) * 0.22

    # Fine horological engine-turning / engraving lines
    guilloche = np.sin(2.0 * pi * (u * 28.0 + 0.14 * np.sin(2.0 * pi * v * 14.0))) * 0.055

    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(30):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-0.45, 0.45) if not aged_dark else rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += np.exp(-(along / rng.uniform(35, 115)) ** 2 - (across / rng.uniform(0.7, 1.3)) ** 2) * rng.uniform(0.20, 0.52)
    scratches = np.clip(scratches, 0.0, 0.80)

    patina = np.clip(-macro * 0.38 + 0.18 * med, 0.0, 0.55)
    height = 0.52 + 0.05 * macro + 0.07 * brush + 0.055 * guilloche - 0.12 * scratches
    ao = np.clip(0.96 - 0.09 * patina - 0.05 * scratches, 0.76, 1.0)
    tone = 0.99 + 0.06 * macro + 0.04 * brush + 0.08 * scratches
    base = _hex(base_hex)
    pat_shift = np.array([-0.04, -0.025, -0.035]) if not aged_dark else np.array([-0.02, -0.02, -0.015])
    albedo = np.clip(base * tone[..., None] * ao[..., None] + patina[..., None] * pat_shift, 0.0, 1.0)
    rough = np.clip(rough_base + 0.12 * patina - 0.07 * scratches + 0.02 * brush, 0.14, 0.54)
    metal = np.clip(metallic_val - 0.10 * patina + 0.06 * scratches, 0.58, 0.96)

    # Blend seamless Nano Banana Pro hand-hammered antique brass patina & dimple normal relief!
    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.56 + 0.44 * brass_lum, 0.62, 1.38)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        if not aged_dark:
            albedo = np.clip(0.76 * albedo + 0.24 * brass_rgb * (base / np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * brass_lum, 0.72, 1.04), 0.70, 1.0)
        rough = np.clip(rough + 0.06 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.14, 0.56)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.15 * brass_hp + 0.14 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_chrono_cyan_lens_tile(seed, base_hex="66ddf8"):
    """Luminous ice-cyan temporal optical lens & chronometer dial (Tile 4, emissive Pilot light).

    Painted with crisp concentric astrolabe reticle rings, 12 clock ticks, radial magnifying facets,
    and an intense luminous optical core so Thaddeus's archival goggles & chest timepiece match 32.jpg!
    """
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    # Radial optical magnification facets & soft glowing optical core
    core = np.exp(-(r / 0.24) ** 2)
    halo = np.exp(-((r - 0.29) / 0.10) ** 2) * 0.42
    radial = 0.5 + 0.5 * np.cos(12.0 * ang)
    facets = 0.78 + 0.22 * radial * _smoothstep(0.10, 0.32, r) * (1.0 - _smoothstep(0.42, 0.50, r))

    # Crisp dark-teal concentric horological reticle rings & 12 clock ticks
    ring1 = np.exp(-((r - 0.36) / 0.011) ** 2)
    ring2 = np.exp(-((r - 0.21) / 0.008) ** 2)
    tick_band = _smoothstep(0.32, 0.34, r) * (1.0 - _smoothstep(0.42, 0.44, r))
    ticks = np.exp(-((np.sin(6.0 * ang)) / 0.09) ** 2) * tick_band
    cross = (
        np.exp(-(np.abs(u) / 0.008) ** 2) + np.exp(-(np.abs(v) / 0.008) ** 2)
    ) * _smoothstep(0.14, 0.20, r) * (1.0 - _smoothstep(0.38, 0.44, r))
    reticle = np.clip(0.85 * ring1 + 0.65 * ring2 + 0.75 * ticks + 0.50 * cross, 0.0, 1.0)

    base = _hex(base_hex)
    deep_teal = _hex("164258")
    hot_core = np.array([0.88, 0.98, 1.00])

    col = base * facets[..., None] + (hot_core - base) * (0.68 * core + 0.24 * halo)[..., None]
    # Darken outer vignette slightly so circular lens reads crisply inside brass bezel
    vig = 1.0 - 0.36 * _smoothstep(0.36, 0.50, r)
    col *= vig[..., None]
    col = col * (1.0 - 0.68 * reticle[..., None]) + deep_teal * (0.68 * reticle[..., None])

    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.08)))
    height = 0.5 + 0.08 * core - 0.06 * reticle + 0.03 * radial
    return albedo, orm, _height_to_normal(height, strength=1.5)


def _make_lining_tile(seed, base_hex="211d30"):
    """Deep plum-charcoal matte-satin cloth lining & dark scholar trousers."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    weave = np.sin(2.0 * pi * (u * 136.0 + 0.10 * macro)) * 0.45 + np.cos(2.0 * pi * v * 96.0) * 0.35
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 2.0 + 0.12 * macro))
    base = _hex(base_hex)
    hi = _hex("362f4f")
    albedo = np.clip((base * (1.0 - 0.24 * sheen[..., None]) + hi * (0.24 * sheen[..., None])) * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.84, 1.0)
    rough = np.clip(0.64 - 0.08 * sheen + 0.03 * weave, 0.50, 0.78)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.06 * weave + 0.04 * macro, strength=2.0)


def _make_salt_pepper_hair_tile(seed, base_hex="5d5c66"):
    """Sculpted salt-and-pepper silver-charcoal scholar hair with crisp directional hair strands."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    col_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (5, 1), 1.0).astype(np.float64)
    col_med /= (np.std(col_med) + 1e-6)
    col_silver = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (3, 1), 0.6).astype(np.float64)
    col_silver /= (np.std(col_silver) + 1e-6)
    idx = np.clip((u * n).astype(np.int32), 0, n - 1)

    strands = 0.52 * np.sin(2.0 * pi * u * 185.0) + 0.48 * col_med[0, idx]
    silver_streak = np.clip((col_silver[0, idx] - 0.15) * 0.75, 0.0, 1.0)
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * v * 1.6)

    dark_hair = _hex("32313a")
    base_hair = _hex(base_hex)
    silver_hair = _hex("c6c4cc")

    albedo = base_hair * (0.85 + 0.15 * sheen[..., None])
    albedo = albedo * (1.0 - 0.42 * np.clip(-strands, 0.0, 1.0)[..., None]) + dark_hair * (0.42 * np.clip(-strands, 0.0, 1.0)[..., None])
    albedo = albedo * (1.0 - 0.62 * silver_streak[..., None]) + silver_hair * (0.62 * silver_streak[..., None])
    albedo = np.clip(albedo, 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.93), np.clip(0.58 - 0.10 * sheen, 0.44, 0.72), np.full((n, n), 0.03)))
    return albedo, orm, _height_to_normal(0.5 + 0.15 * strands, strength=2.6)


def _make_leather_tile(seed, base_hex="5f412e"):
    """Distressed chestnut-umber full-grain archival leather blended from Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        # Preserve authentic organic pebble grain & hide creases tinted to rich chestnut-umber archival leather!
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.78 * tinted + 0.22 * (base * np.clip(0.55 + 0.45 * l_lum, 0.55, 1.38)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.45, 0.0, 0.35)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.055, 0.032, 0.015]), 0.0, 1.0)
        ao = np.clip(0.84 + 0.16 * l_lum, 0.64, 1.0)
        rough = np.clip(0.58 - 0.16 * burnish + 0.10 * np.clip(1.0 - l_lum, 0.0, 0.6) - 0.025 * l_hp, 0.34, 0.84)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        height = np.clip(0.52 + 0.17 * l_hp + 0.16 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)

    # Procedural fallback if nano texture missing
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 34))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    albedo = np.clip(base * (0.98 + 0.08 * macro + 0.04 * med)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.74, 1.0)
    rough = np.clip(0.58 + 0.08 * med + 0.03 * fine, 0.36, 0.82)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.08 * med + 0.03 * fine, strength=2.6)


def _make_parchment_tile(seed, base_hex="cbbd9e"):
    """Aged cream-ivory vellum parchment with subtle linen paper fiber & sepia celestial-clock script."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 38))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    fiber = 0.45 * np.sin(2.0 * pi * u * 140.0 + 0.2 * macro) + 0.45 * np.cos(2.0 * pi * v * 128.0 - 0.2 * med)

    # Faded sepia archival ink script lines & tiny astrolabe circles
    ink = np.zeros((n, n), dtype=np.float64)
    for row_i in range(14):
        yy_i = round(((row_i + 0.5) / 14.0) * n)
        x_start = 24
        while x_start < n - 36:
            w_seg = int(rng.integers(24, 86))
            x_end = min(n - 24, x_start + w_seg)
            # Wavy calligraphy line
            pts = [(px_i, round(yy_i + 2.2 * sin(px_i * 0.16 + row_i))) for px_i in range(x_start, x_end, 4)]
            for p, q in zip(pts[:-1], pts[1:]):
                cv2.line(ink, p, q, float(rng.uniform(0.28, 0.52)), thickness=1, lineType=cv2.LINE_AA)
            x_start = x_end + int(rng.integers(10, 22))
    # Tiny sepia astrolabe diagram in middle of scroll
    cv2.circle(ink, (n // 2, n // 2), 62, 0.48, thickness=1, lineType=cv2.LINE_AA)
    cv2.circle(ink, (n // 2, n // 2), 44, 0.38, thickness=1, lineType=cv2.LINE_AA)
    for k in range(8):
        ang = pi * k / 4.0
        cv2.line(ink, (n // 2, n // 2), (round(n // 2 + 62 * cos(ang)), round(n // 2 + 62 * sin(ang))), 0.32, thickness=1, lineType=cv2.LINE_AA)
    ink = cv2.GaussianBlur(ink.astype(np.float32), (3, 3), 0.6).astype(np.float64)

    base = _hex(base_hex)
    foxing = np.clip(-macro * 0.45 + 0.15 * med, 0.0, 0.55)
    sepia = _hex("5e4834")
    albedo = base * (0.98 + 0.05 * macro + 0.02 * fiber)[..., None] - foxing[..., None] * np.array([0.04, 0.07, 0.11])
    albedo = np.clip(albedo * (1.0 - 0.55 * ink[..., None]) + sepia * (0.55 * ink[..., None]), 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro - 0.05 * foxing, 0.80, 1.0)
    rough = np.clip(0.86 + 0.05 * med - 0.04 * ink, 0.72, 0.96)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.07 * fiber + 0.05 * macro + 0.025 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_clean_skin_tile(seed, base_hex="c79e85"):
    """Weathered warm realistic scholar skin for articulated bare hands & wrists."""
    rng = np.random.default_rng(seed)
    n = TILE
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 14.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    base = _hex(base_hex)
    albedo = np.clip(base * (1.0 + 0.018 * mottle + 0.012 * pores)[..., None] + (0.008 * mottle)[..., None] * np.array([0.75, -0.22, -0.30]), 0.0, 1.0)
    ao = np.clip(0.96 + 0.03 * mottle, 0.88, 1.0)
    rough = np.clip(0.54 + 0.05 * pores + 0.03 * mottle, 0.40, 0.70)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.045 * pores + 0.022 * mottle
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.4)


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v32_face.png onto Tile 3 (512x512).

    Measured landmarks in v32_face.png (1024x1024):
      - Left iris center:   (379.40, 474.80) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (635.50, 474.80) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (507.45, 754.00) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0

    src_pts = np.float32([
        [379.40, 474.80],
        [635.50, 474.80],
        [507.45, 754.00],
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


def _sample_thaddeus_skin(warped):
    """Sample warm weathered base skin RGB directly from warped v32_face.png forehead & upper cheeks."""
    patch_forehead = warped[140:182, 212:300]
    patch_cheek_l = warped[268:322, 146:194]
    patch_cheek_r = warped[268:322, 318:366]
    return (
        0.40 * patch_forehead.mean(axis=(0, 1))
        + 0.30 * patch_cheek_l.mean(axis=(0, 1))
        + 0.30 * patch_cheek_r.mean(axis=(0, 1))
    )


def _paint_thaddeus_portrait(blinked=False):
    """Composite Nano Banana Pro photorealistic portrait of #32 Scholar Thaddeus into 512x512 Tile 3 & Tile 11.

    Sub-pixel registered to outrider_eyes.gdshader:
      - Open neutral face (blinked=False): Tile 3 (bottom-right)
      - Blinked closed eyelids + naturally parted speaking mouth (blinked=True): Tile 11 (top-right)
    """
    n = TILE
    rng = np.random.default_rng(322026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()
    base_skin = _sample_thaddeus_skin(warped)

    # --- 1. Seamless warm skin perimeter backdrop sampled directly from v32_face.png ---
    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 18.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 5.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    backdrop = np.broadcast_to(base_skin, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.006 * mottle_coarse + 0.006 * mottle_med + 0.009 * pores)[..., None]
    oval_bg = np.sqrt((px / 0.39) ** 2 + ((py - 0.04) / 0.46) ** 2)
    backdrop *= (1.0 - 0.035 * _smoothstep(0.68, 1.12, oval_bg) * (1.0 - _smoothstep(1.16, 1.48, oval_bg)))[..., None]

    # --- 2. Clean anatomical face + full silver-grey beard mask (excludes only photo background & top hair!) ---
    w_curve = np.where(
        py < -0.02,
        0.305 - 0.22 * np.clip(-0.02 - py, 0.0, 0.30) ** 1.35,
        0.305 - 0.16 * np.clip(py + 0.02, 0.0, 0.46) ** 1.45,
    )
    w_curve = np.maximum(w_curve, 0.175)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.265, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.455, 0.0, 2.0)  # Generous lower reach to preserve full scholar beard!
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.80, 1.00, face_r)

    # Mask out only dark photo background & top-edge hair above forehead (NEVER mask beard or brows!)
    lum = 0.299 * warped[..., 0] + 0.587 * warped[..., 1] + 0.114 * warped[..., 2]
    dark_bg = (1.0 - _smoothstep(0.07, 0.16, lum)) * _smoothstep(0.68, 0.92, face_r)
    top_hair = 1.0 - _smoothstep(-0.30, -0.20, py - 0.14 * ax)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_bg * 1.4, 0.0, 1.0)) * (1.0 - 0.85 * top_hair), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # --- 3. Tile 11: Synthesize Photo-Matched Blinked Eyelids + Parted Speaking Mouth ---
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        # A. Natural closed eyelids synthesized directly from Thaddeus's own upper-eyelid skin texture
        lid_patch = np.roll(img, shift=14, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (9, 9), 2.2).astype(np.float64)
        lid_tex = 0.65 * lid_patch + 0.35 * lid_smooth

        u_eye = np.clip(ex / 0.072, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.84, 1.06, np.abs(ex) / 0.072)
        lid_up = -0.027 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.68) - 0.003 * u_eye
        lid_lo = +0.023 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) - 0.003 * u_eye
        cover = in_x * _smoothstep(lid_up - 0.008, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.005, lid_lo + 0.008, ey))
        cover = cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.6).astype(np.float64)
        lid_dome = in_x * np.exp(-((ey + 0.009) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.020 * lid_dome[..., None] * np.array([1.0, 0.90, 0.82]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0085 - 0.0065 * u_eye * u_eye - 0.002 * u_eye
        lash_w = 0.0036 * (0.80 + 0.35 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([42.0, 36.0, 36.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.82 * closed_lash[..., None]) + lash_col * (0.82 * closed_lash[..., None])

        # B. Naturally parted speaking mouth warped smoothly from his own lips (preserves mustache & beard!)
        mouth_w = np.exp(-((px / 0.098) ** 2))
        upper_zone = _smoothstep(0.212, 0.244, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.312, 0.346, py)) * mouth_w
        dy_shift = (+5.0 * upper_zone - 9.5 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(img.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float64)

        u_lip = np.clip(px / 0.094, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.74, 0.98, np.abs(u_lip))
        up_inner = 0.247 + 0.010 * (u_lip ** 2)
        lo_inner = 0.280 - 0.022 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        cavity_col = np.array([50.0, 26.0, 24.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.257, 0.265, py)) * (1.0 - _smoothstep(0.48, 0.72, np.abs(u_lip)))
        teeth_shade = 0.72 + 0.22 * _smoothstep(0.247, 0.258, py)
        teeth_col = (np.array([196.0, 184.0, 170.0]) / 255.0) * teeth_shade[..., None]
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = parted * (1.0 - 0.65 * teeth_m[..., None]) + teeth_col * (0.65 * teeth_m[..., None])

        mouth_blend = np.exp(-((px / 0.135) ** 2) - (((py - 0.265) / 0.082) ** 2))
        mouth_blend = _smoothstep(0.08, 0.55, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # --- 4. Calibrated warm skin in bottom-left UV corner for pole caps/hidden rear vertices ---
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    neck_skin = np.clip(base_skin * np.array([0.85, 0.82, 0.80]), 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + neck_skin * corner_m[..., None]

    # --- 5. Photo-Derived Skin & Beard Micro-Relief Normal Map + Physically Balanced ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.2, -0.18, 0.18)

    beard_zone = _smoothstep(0.20, 0.30, py) * (1.0 - _smoothstep(0.28, 0.38, ax))
    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    skin_height = 0.5 + 0.075 * highpass + 0.022 * pores
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under, 0.84, 1.0)
    skin_rough = np.clip(0.50 + 0.045 * pores + 0.16 * beard_zone - 0.05 * (hi_forehead + nose_tip_hi), 0.36, 0.78)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.55)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (subtle tonal depth & contrast + clean PNG save)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v32_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.006 0.020) '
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

    # Calibrate bare hand/throat skin directly from Nano Banana Pro v32_face.png!
    warped_ref = _load_warped_nano_face()
    hand_rgb = np.clip(_sample_thaddeus_skin(warped_ref) * np.array([0.85, 0.83, 0.81]), 0.0, 1.0)
    hand_hex = "{:02x}{:02x}{:02x}".format(*(int(round(c * 255.0)) for c in hand_rgb))

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_scholar_wool_tile(3200, "38334e", "4b4466", rough_base=0.82)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_embroidered_brocade_tile(3201, "3e3856")
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_brass_tile(3202, "b6965e", metallic_val=0.88, rough_base=0.26, aged_dark=False)
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_thaddeus_portrait(blinked=False)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_chrono_cyan_lens_tile(3204, "66ddf8")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_lining_tile(3205, "211d30")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_salt_pepper_hair_tile(3206, "5d5c66")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(3207, "5f412e")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_clean_skin_tile(3208, hand_hex)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_brass_tile(3209, "2d2831", metallic_val=0.72, rough_base=0.26, aged_dark=True)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_parchment_tile(3210, "cbbd9e")
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_thaddeus_portrait(blinked=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v32_albedo.png")
    p_normal = _save(tiles_n, "v32_normal.png")
    p_orm = _save(tiles_o, "v32_orm.png")
    print(f"V32 NANO BANANA PRO PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, hand_skin=#{hand_hex})")


if __name__ == "__main__":
    build_atlas()
