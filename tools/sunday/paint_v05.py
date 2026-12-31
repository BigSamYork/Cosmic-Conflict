"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #05 Zephyr Vance.

Team 1 — Atelier Solaris (Elena Vance)
Generates GIMP 3.2-enhanced PBR atlases:
    tools/sunday/textures/v05_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v05_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v05_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Optional Nano Banana portrait drop-in:
    tools/sunday/textures/nano_banana/v05_face.png (automatically loaded & harmonized into Tiles 3 & 11 if present)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top):    tiles  8 (ivory stitch/embroidery), 9 (sapphire visor glass), 10 (olive-taupe trousers / lining), 11 (portrait blinked+speaking)
    Row 1 (middle): tiles  4 (celestial cyan signal),   5 (weathered slate steel), 6 (charcoal tactical seal),         7 (distressed saddle leather)
    Row 2 (bottom): tiles  0 (golden-ochre desert cloth), 1 (sand-khaki jacket),   2 (antique astrolabe brass),        3 (portrait open eyes)

Exact outrider_eyes.gdshader registration (Tiles 3 & 11, arborist=true, cartographer=true):
    p = (UV - vec2(0.875, 0.833333)) * vec2(4.0, 3.0)  -> p in [-0.5, 0.5]^2 (px right, py down)
    Eyes center:  |px| = 0.1394, py = -0.0212
    Lid crease:   d.y  = -0.041 + 2.85 * d.x^2
    Mouth center: px = 0.0, py = +0.260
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
NANO_FACE = OUT_DIR / "nano_banana" / "v05_face.png"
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


def _height_to_normal(height, strength=2.4):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_desert_linen_tile(seed, base_hex, alt_hex, weave_freq=92.0, rough_base=0.84, dust_strength=0.14):
    """Woven desert-expedition linen-twill with organic slubs, sun-faded warp-weft, and soft sand dust."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Rich cross-woven desert cloth with subtle diagonal twill & natural yarn slubs
    warp = np.sin(2.0 * pi * (u * weave_freq + 0.03 * med))
    weft = np.cos(2.0 * pi * (v * weave_freq - 0.03 * macro))
    diag = np.sin(2.0 * pi * (u * weave_freq * 0.75 + v * weave_freq * 0.375))
    weave = 0.44 * (warp * weft) + 0.36 * diag + 0.12 * warp + 0.08 * weft
    slub = (
        np.sin(2.0 * pi * (v * 31.0 + 0.09 * macro)) * 0.14
        + np.sin(2.0 * pi * (u * 27.0 - 0.08 * med)) * 0.11
    )
    drape = 0.60 * macro + 0.25 * med

    mottle = np.clip(0.5 + 0.46 * macro + 0.22 * med, 0.0, 1.0)
    height = 0.5 + 0.13 * weave + 0.048 * slub + 0.070 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.042 * drape + 0.032 * weave - 0.04 * np.clip(-macro, 0.0, 1.0), 0.80, 1.0)
    tone = 0.985 + 0.052 * drape + 0.044 * weave + 0.020 * med + 0.014 * fine

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    mixed = c0 * (1.0 - 0.32 * mottle[..., None]) + c1 * (0.32 * mottle[..., None])
    dust = np.clip(-drape * 0.50 + 0.22 * med, 0.0, 0.42) * dust_strength
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.11, 0.095, 0.072]), 0.0, 1.0)

    rough = np.clip(rough_base + 0.055 * med - 0.028 * weave + 0.022 * fine, 0.70, 0.96)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


def _make_ripstop_tile(seed, base_hex, alt_hex="5d4e3c", rough_base=0.84):
    """Earthy olive-taupe tactical ripstop cargo cloth (trousers & hood shadow lining)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    grid_u = np.exp(-((np.sin(pi * u * 38.0)) / 0.13) ** 2)
    grid_v = np.exp(-((np.sin(pi * v * 38.0)) / 0.13) ** 2)
    ripstop = 0.52 * (grid_u + grid_v) + 0.48 * np.sin(2.0 * pi * u * 106.0) * np.cos(2.0 * pi * v * 106.0)
    mottle = np.clip(0.5 + 0.45 * macro + 0.22 * med, 0.0, 1.0)

    height = 0.50 + 0.088 * ripstop + 0.060 * macro + 0.022 * fine
    ao = np.clip(0.95 + 0.042 * macro - 0.035 * np.clip(-med, 0.0, 1.0), 0.80, 1.0)
    tone = 0.985 + 0.055 * macro + 0.032 * ripstop + 0.020 * med

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    mixed = c0 * (1.0 - 0.28 * mottle[..., None]) + c1 * (0.28 * mottle[..., None])
    dust = np.clip(-macro * 0.40 + 0.18 * med, 0.0, 0.35) * 0.10
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.09, 0.08, 0.06]), 0.0, 1.0)
    rough = np.clip(rough_base + 0.05 * med - 0.03 * ripstop + 0.02 * fine, 0.72, 0.96)
    metal = np.full((n, n), 0.015, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_metal_tile(seed, base_hex, metallic_val=0.82, rough_base=0.32, is_brass=False, scratch_count=40):
    """Weathered brushed steel-slate armor or antique celestial astrolabe brass."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 34))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.85).astype(np.float64)
    brush = 0.56 * streak * 0.22 + 0.44 * np.sin(2.0 * pi * (v * 124.0 + 0.05 * macro)) * 0.22

    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(scratch_count):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-0.4, 0.4) if is_brass else rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += (
            np.exp(-(along / rng.uniform(24.0, 96.0)) ** 2 - (across / rng.uniform(0.65, 1.35)) ** 2)
            * rng.uniform(0.28, 0.72)
        )
    scratches = np.clip(scratches, 0.0, 0.95)

    patina = np.clip(-macro * 0.40 + 0.22 * med, 0.0, 0.65)
    height = 0.52 + 0.055 * macro + 0.072 * brush - 0.135 * scratches + 0.015 * fine
    ao = np.clip(0.96 - 0.09 * patina - 0.06 * scratches, 0.76, 1.0)
    tone = 0.98 + 0.06 * macro + 0.045 * brush + 0.12 * scratches

    base = _hex(base_hex)
    if is_brass:
        albedo = np.clip(
            base * tone[..., None] * ao[..., None]
            + patina[..., None] * np.array([-0.05, -0.015, -0.025])
            + scratches[..., None] * np.array([0.09, 0.075, 0.045]),
            0.0, 1.0,
        )
    else:
        albedo = np.clip(
            base * tone[..., None] * ao[..., None]
            + scratches[..., None] * np.array([0.085, 0.090, 0.095]),
            0.0, 1.0,
        )
    rough = np.clip(rough_base + 0.12 * patina - 0.09 * scratches + 0.028 * brush + 0.018 * fine, 0.16, 0.62)
    metal = np.clip(metallic_val - 0.14 * patina + 0.08 * scratches, 0.42, 0.96)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_leather_tile(seed, base_hex="67442a"):
    """Distressed full-grain expedition saddle leather with organic pebble grain, creases, and warm burnish."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    hi = _tile_noise(rng, n, (32, 56, 84))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    wu = u + 0.019 * med
    wv = v + 0.019 * macro
    pebble = (
        np.abs(np.sin(2.0 * pi * wu * 46.0 + 1.4 * hi) * np.cos(2.0 * pi * wv * 46.0 - 1.2 * med))
        + 0.45 * np.abs(np.sin(2.0 * pi * (wu * 70.0 + wv * 35.0)) * np.cos(2.0 * pi * (wv * 70.0 - wu * 35.0)))
    )
    pebble = (pebble - np.mean(pebble)) / (np.std(pebble) + 1e-6)
    crease = np.clip(-med * 0.56 - macro * 0.36, 0.0, 1.0) ** 1.75

    scuffs = np.zeros((n, n), dtype=np.float64)
    for _ in range(20):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        scuffs += np.exp(-((du * ca + dv * sa) / rng.uniform(14.0, 50.0)) ** 2 - ((-du * sa + dv * ca) / rng.uniform(1.0, 2.2)) ** 2) * 0.34
    scuffs = np.clip(scuffs, 0.0, 0.52)

    height = 0.54 + 0.092 * pebble - 0.115 * crease + 0.070 * macro + 0.025 * fine - 0.045 * scuffs
    ao = np.clip(0.95 - 0.15 * crease + 0.04 * pebble, 0.72, 1.0)
    burnish = np.clip(macro * 0.36 + 0.18, 0.0, 0.38)
    tone = 0.975 + 0.08 * macro + 0.036 * pebble - 0.085 * crease + 0.075 * scuffs

    base = _hex(base_hex)
    albedo = np.clip(
        base * tone[..., None] * ao[..., None]
        + burnish[..., None] * np.array([0.070, 0.046, 0.022])
        + scuffs[..., None] * np.array([0.055, 0.040, 0.024]),
        0.0, 1.0,
    )
    rough = np.clip(0.56 - 0.14 * burnish + 0.14 * crease + 0.08 * scuffs + 0.035 * fine, 0.34, 0.84)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_charcoal_seal_tile(seed, base_hex="2a2725"):
    """Matte charcoal rubberized tactical seal (visor bezel, neck gaiter, glove tips, boot lug soles)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)
    micro = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0)

    height = 0.50 + 0.06 * micro + 0.05 * macro + 0.03 * fine
    ao = np.clip(0.95 + 0.04 * macro, 0.84, 1.0)
    tone = 0.98 + 0.055 * macro + 0.025 * micro + 0.02 * med
    albedo = np.clip(_hex(base_hex) * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.72 + 0.06 * med - 0.03 * micro + 0.025 * fine, 0.56, 0.88)
    metal = np.full((n, n), 0.04, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_visor_glass_tile(seed, base_hex="216988"):
    """Curved celestial-cartographer sapphire-cyan optical visor lens with horizon specular gradient."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Smooth optical sky-to-horizon gradient (brighter icy-cyan top sheen, deep sapphire-teal lower depth)
    top_band = np.exp(-((v - 0.24) / 0.22) ** 2)
    diag_glint = np.exp(-((u * 0.65 + v * 0.95 - 0.62) / 0.16) ** 2) * 0.35
    fine_reticle = (
        np.exp(-((np.sin(pi * u * 24.0)) / 0.07) ** 2)
        + np.exp(-((np.sin(pi * v * 18.0)) / 0.07) ** 2)
    ) * 0.025

    deep = _hex("113c52")
    mid = _hex(base_hex)
    glint_col = _hex("7ee4ff")

    grad = np.clip(0.32 + 0.68 * (1.0 - v), 0.0, 1.0)
    albedo = deep * (1.0 - grad[..., None]) + mid * grad[..., None]
    albedo += (0.24 * top_band + 0.22 * diag_glint)[..., None] * (glint_col - albedo)
    albedo = np.clip(albedo + fine_reticle[..., None] * np.array([0.22, 0.60, 0.72]), 0.0, 1.0)

    orm = np.dstack((np.full((n, n), 0.98), np.full((n, n), 0.10), np.full((n, n), 0.22)))
    normal = _height_to_normal(0.5 + 0.015 * fine_reticle, strength=0.4)
    return albedo, orm, normal


def _make_cyan_signal_tile(seed, base_hex="46ebff"):
    """Radiant celestial-cyan HUD glow for visor light-guides, wrist-pad screen, and chart emitter."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.44) ** 2)
    grid = (
        np.exp(-((np.sin(pi * u * 16.0)) / 0.08) ** 2)
        + np.exp(-((np.sin(pi * v * 16.0)) / 0.08) ** 2)
    ) * 0.14
    scan = 0.05 * np.sin(2.0 * pi * v * 56.0)
    base = _hex(base_hex)
    albedo = np.clip(
        base * (0.88 + 0.18 * core + scan)[..., None]
        + (0.14 * core + grid)[..., None] * np.array([0.45, 0.78, 0.85]),
        0.0, 1.0,
    )
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.15), np.full((n, n), 0.04)))
    normal = _height_to_normal(0.5 + 0.025 * grid, strength=0.7)
    return albedo, orm, normal


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v05_face.png (1024x1024) onto Tile 3 (512x512).

    Measured exact landmarks in v05_face.png (1024x1024):
      - Left pupil center:  (387.0, 489.0) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right pupil center: (637.0, 488.0) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (511.0, 755.0) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0
    h_s, w_s = src.shape[:2]
    sx, sy = w_s / 1024.0, h_s / 1024.0

    src_pts = np.float32([
        [387.0 * sx, 489.0 * sy],
        [637.0 * sx, 488.0 * sy],
        [511.0 * sx, 755.0 * sy],
    ])
    dst_pts = np.float32([
        [(0.5 - 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [(0.5 + 0.1394) * TILE, (0.5 - 0.0212) * TILE],
        [0.5 * TILE,            (0.5 + 0.2600) * TILE],
    ])
    mat = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        src, mat, (TILE, TILE),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.clip(warped.astype(np.float64), 0.0, 1.0)


def _load_nano_banana_face(blinked=False):
    """Composite Nano Banana Pro v05_face.png into Tile 3 (open) and synthesized Tile 11 (blinked+speaking)."""
    if not NANO_FACE.is_file():
        return None
    n = TILE
    rng = np.random.default_rng(5050)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()

    # --- 1. Seamless warm skin perimeter backdrop sampled directly from v05_face.png ---
    patch_forehead = warped[130:170, 210:302]
    patch_cheek_l = warped[265:345, 134:180]
    patch_cheek_r = warped[265:345, 332:378]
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
    backdrop *= (1.0 + 0.006 * mottle_coarse + 0.006 * mottle_med + 0.009 * pores)[..., None]
    oval_bg = np.sqrt((px / 0.38) ** 2 + ((py - 0.04) / 0.45) ** 2)
    backdrop *= (1.0 - 0.035 * _smoothstep(0.68, 1.12, oval_bg) * (1.0 - _smoothstep(1.16, 1.48, oval_bg)))[..., None]

    # --- 2. Clean anatomical face mask excluding photo hair, ears, and background ---
    w_curve = np.where(
        py < -0.04,
        0.286 - 0.22 * np.clip(-0.04 - py, 0.0, 0.30) ** 1.35,
        0.286 - 0.24 * np.clip(py + 0.04, 0.0, 0.42) ** 1.55,
    )
    w_curve = np.maximum(w_curve, 0.148)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.280, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.390, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.78, 0.99, face_r)

    lum = 0.299 * warped[..., 0] + 0.587 * warped[..., 1] + 0.114 * warped[..., 2]
    protect_features = (
        (1.0 - _smoothstep(0.08, 0.14, np.sqrt((ax - 0.1394) ** 2 + (py + 0.035) ** 2)))
        + (1.0 - _smoothstep(0.11, 0.17, np.sqrt(px ** 2 + ((py - 0.255) / 0.65) ** 2)))
        + (1.0 - _smoothstep(0.05, 0.09, np.sqrt(px ** 2 + ((py - 0.145) / 0.7) ** 2)))
    )
    protect_features = np.clip(protect_features, 0.0, 1.0)
    dark_hair = _smoothstep(0.40, 0.24, lum) * (1.0 - protect_features) * _smoothstep(-0.10, -0.22, py - 0.18 * ax)
    dark_hair = cv2.GaussianBlur(dark_hair.astype(np.float32), (11, 11), 2.8).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_hair * 1.4, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # Gentle warm lift so under-hood complexion reads luminous after outrider_eyes.gdshader's 0.79 factor
    img = np.clip(img * np.array([1.05, 1.03, 1.00]), 0.0, 1.0)

    # --- 3. Tile 11: Photo-Matched Blinked Eyelids + Naturally Parted Speaking Mouth ---
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        # A. Closed eyelids synthesized directly from Zephyr's own upper-lid skin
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
        lid_tex = np.clip(lid_tex + 0.024 * lid_dome[..., None] * np.array([1.0, 0.90, 0.82]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0095 - 0.0075 * u_eye * u_eye - 0.003 * u_eye
        lash_w = 0.0038 * (0.78 + 0.42 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([34.0, 22.0, 18.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.84 * closed_lash[..., None]) + lash_col * (0.84 * closed_lash[..., None])

        # B. Naturally parted speaking mouth warped smoothly from Zephyr's own photo lips
        mouth_w = np.exp(-((px / 0.105) ** 2))
        upper_zone = _smoothstep(0.205, 0.242, py) * (1.0 - _smoothstep(0.256, 0.264, py)) * mouth_w
        lower_zone = _smoothstep(0.256, 0.264, py) * (1.0 - _smoothstep(0.320, 0.355, py)) * mouth_w
        dy_shift = (+5.5 * upper_zone - 10.5 * lower_zone).astype(np.float32)
        map_x = xx.astype(np.float32)
        map_y = np.clip(yy.astype(np.float32) + dy_shift, 0.0, float(n - 1))
        parted = cv2.remap(img.astype(np.float32), map_x, map_y, interpolation=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float64)

        u_lip = np.clip(px / 0.098, -1.0, 1.0)
        in_lip_x = 1.0 - _smoothstep(0.74, 0.98, np.abs(u_lip))
        up_inner = 0.247 + 0.011 * (u_lip ** 2)
        lo_inner = 0.281 - 0.023 * (u_lip ** 2)
        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py))
        cavity_m = cv2.GaussianBlur(cavity_m.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        cavity_col = np.array([54.0, 26.0, 24.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.257, 0.265, py)) * (1.0 - _smoothstep(0.48, 0.72, np.abs(u_lip)))
        teeth_shade = 0.72 + 0.22 * _smoothstep(0.247, 0.258, py)
        teeth_col = (np.array([196.0, 180.0, 165.0]) / 255.0) * teeth_shade[..., None]
        parted = parted * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        parted = parted * (1.0 - 0.68 * teeth_m[..., None]) + teeth_col * (0.68 * teeth_m[..., None])

        mouth_blend = np.exp(-((px / 0.145) ** 2) - (((py - 0.266) / 0.088) ** 2))
        mouth_blend = _smoothstep(0.08, 0.55, mouth_blend)
        img = img * (1.0 - mouth_blend[..., None]) + parted * mouth_blend[..., None]

    # --- 4. Photo-Derived Skin Micro-Relief Normal Map & Physically Balanced Skin ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.1, -0.18, 0.18)

    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    lip_sheen = np.exp(-(px / 0.085) ** 2 - ((py - 0.264) / 0.030) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    skin_height = 0.5 + 0.060 * highpass + 0.022 * pores
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under, 0.85, 1.0)
    skin_rough = np.clip(0.51 + 0.045 * pores - 0.055 * (hi_forehead + nose_tip_hi) - 0.08 * lip_sheen, 0.36, 0.66)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.50)


def _paint_zephyr_portrait(blinked=False):
    """Paint a clean, natural, sun-weathered 512x512 portrait for #05 Zephyr Vance.

    Sub-pixel registered to outrider_eyes.gdshader (arborist=true, cartographer=true):
      - Open face (blinked=False): Tile 3 (bottom-right)
      - Blinked + naturally parted speaking mouth (blinked=True): Tile 11 (top-right)
    Note: outrider_eyes.gdshader already applies patron_wear(..., 5., false) (light freckles + desert dust)
    and multiplies by 0.79; keeping the base complexion warm, clean, and sculpted eliminates Refit6's harsh blotches!
    """
    dropin = _load_nano_banana_face(blinked=blinked)
    if dropin is not None:
        return dropin

    n = TILE
    rng = np.random.default_rng(5005)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    # --- 1. Warm Sun-Bronzed Desert-Explorer Skin Foundation (clean, natural, zero blotches!) ---
    base_skin = np.array([208.0, 148.0, 112.0], dtype=np.float64) / 255.0
    img = np.broadcast_to(base_skin, (n, n, 3)).copy()

    # Subtle realistic micro-skin pores & gentle organic warmth
    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 20.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 6.5).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    img *= (1.0 + 0.015 * mottle_coarse + 0.010 * mottle_med + 0.012 * pores)[..., None]
    img += (0.008 * mottle_med)[..., None] * np.array([0.85, -0.20, -0.35])

    # --- 2. Natural 3-Zone Sun-Weathered Facial Color Temperature ---
    # Forehead: warm golden-tan (mostly shaded under hood & visor)
    w_forehead = np.exp(-((py + 0.20) / 0.14) ** 2 - (px / 0.28) ** 2)
    img += w_forehead[..., None] * np.array([0.020, 0.012, -0.010])

    # Cheeks & nose bridge: healthy sun-touched terracotta warmth
    w_cheeks = (
        np.exp(-((ax - 0.155) / 0.110) ** 2 - ((py - 0.100) / 0.095) ** 2)
        + 0.55 * np.exp(-(px / 0.060) ** 2 - ((py - 0.115) / 0.055) ** 2)
    )
    img += w_cheeks[..., None] * np.array([0.044, -0.004, -0.014])

    # Chin & jawline: slightly deeper sun-tanned olive-bronze
    w_jaw = np.exp(-((py - 0.345) / 0.125) ** 2 - (px / 0.24) ** 2)
    img += w_jaw[..., None] * np.array([-0.008, 0.002, 0.006])

    # --- 3. Sculptural Portrait Modeling (aligned to Orbital 3D face!) ---
    face_oval = np.sqrt((px / 0.35) ** 2 + ((py - 0.05) / 0.43) ** 2)
    edge_soft = 1.0 - 0.08 * _smoothstep(0.65, 1.05, face_oval) * (1.0 - _smoothstep(1.16, 1.46, face_oval))
    img *= edge_soft[..., None]

    # Soft sunlit highlights on cheekbone arches, nose tip, and determined chin
    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    hi_zygoma = np.exp(-((ax - 0.168) / 0.066) ** 2 - ((py - 0.068) / 0.044) ** 2)
    hi_chin = np.exp(-(px / 0.068) ** 2 - ((py - 0.356) / 0.040) ** 2)
    img += (0.042 * hi_forehead + 0.054 * hi_zygoma + 0.048 * hi_chin)[..., None] * np.array([1.0, 0.90, 0.80])

    # Gentle weathered orbital socket & cheek-hollow modeling (warm umber, never muddy grey!)
    socket = np.exp(-((ax - 0.135) / 0.088) ** 2 - ((py + 0.026) / 0.056) ** 2)
    sub_cheek = np.exp(-((ax - 0.214) / 0.060) ** 2 - ((py - 0.195) / 0.085) ** 2)
    # Subtle, natural sun-squint & nasolabial expression lines (authentic character without harsh cracks!)
    nasolabial = (
        np.exp(-((ax - (0.064 + 0.42 * np.clip(py - 0.135, 0.0, 0.16))) / 0.015) ** 2)
        * _smoothstep(0.130, 0.168, py) * (1.0 - _smoothstep(0.252, 0.300, py))
    )
    img *= 1.0 - (0.11 * socket + 0.080 * sub_cheek + 0.072 * nasolabial)[..., None] * np.array([0.82, 1.02, 1.12])

    # --- 4. Sculpted Nose (aligned to Orbital 3D nose at py = 0.067..0.145) ---
    nose_bridge_hi = np.exp(-(px / 0.018) ** 2) * _smoothstep(-0.040, 0.015, py) * (1.0 - _smoothstep(0.098, 0.138, py))
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.022) ** 2)
    nose_sides = np.exp(-((ax - 0.038) / 0.018) ** 2) * _smoothstep(-0.030, 0.018, py) * (1.0 - _smoothstep(0.120, 0.156, py))
    nose_under = np.exp(-(px / 0.056) ** 2 - ((py - 0.156) / 0.019) ** 2)
    alar_crease = np.exp(-((ax - 0.059) / 0.011) ** 2 - ((py - 0.136) / 0.022) ** 2)
    alar_hi = np.exp(-((ax - 0.048) / 0.014) ** 2 - ((py - 0.130) / 0.015) ** 2)

    img *= 1.0 - (0.115 * nose_sides + 0.165 * nose_under + 0.125 * alar_crease)[..., None] * np.array([0.82, 1.02, 1.14])
    img += (0.066 * nose_bridge_hi + 0.082 * nose_tip_hi + 0.038 * alar_hi)[..., None] * np.array([1.0, 0.91, 0.82])

    # Soft realistic nostrils
    nostril_d = np.sqrt(((ax - 0.027) / 0.015) ** 2 + ((py - 0.150 + 0.18 * (ax - 0.027)) / 0.0084) ** 2)
    nostril = 1.0 - _smoothstep(0.42, 1.18, nostril_d)
    nostril_col = np.array([78.0, 44.0, 32.0]) / 255.0
    img = img * (1.0 - 0.80 * nostril[..., None]) + nostril_col * (0.80 * nostril[..., None])

    # Philtrum & subtle desert-wind warmth
    philtrum = np.exp(-(px / 0.014) ** 2 - ((py - 0.194) / 0.024) ** 2)
    phil_ridge = np.exp(-((ax - 0.021) / 0.0085) ** 2 - ((py - 0.198) / 0.022) ** 2)
    img *= 1.0 - 0.085 * philtrum[..., None]
    img += 0.030 * phil_ridge[..., None] * np.array([1.0, 0.90, 0.82])

    # Very delicate natural sun-kissed freckles (subtle! patron_wear adds its own micro-freckles too)
    fr_rng = np.random.default_rng(5044)
    freckles = np.zeros((n, n), dtype=np.float64)
    for _ in range(36):
        fu = fr_rng.uniform(-0.19, 0.19)
        fv = fr_rng.normal(0.105, 0.032) + 0.12 * abs(fu)
        fr = fr_rng.uniform(0.9, 1.7)
        fa = fr_rng.uniform(0.05, 0.12)
        cv2.circle(freckles, (round((0.5 + fu) * n), round((0.5 + fv) * n)), max(1, round(fr)), fa, -1, lineType=cv2.LINE_AA)
    freckles = cv2.GaussianBlur(freckles.astype(np.float32), (3, 3), 0.75).astype(np.float64)
    img *= 1.0 - freckles[..., None] * np.array([0.36, 0.58, 0.72])

    # Subtle weathered cheek scar/dust streak on left lower cheek (subtle nod to 05.jpg!)
    scar_line = np.zeros((n, n), dtype=np.float64)
    cv2.line(scar_line, (round(0.67 * n), round(0.61 * n)), (round(0.73 * n), round(0.65 * n)), 0.18, 2, lineType=cv2.LINE_AA)
    scar_line = cv2.GaussianBlur(scar_line.astype(np.float32), (5, 5), 1.0).astype(np.float64)
    img *= 1.0 - scar_line[..., None] * np.array([0.45, 0.58, 0.68])

    # --- 5. Eyes (EXACT registration to outrider_eyes.gdshader: |px| = 0.1394, py = -0.0212) ---
    ex = ax - 0.1394
    ey = py + 0.0212
    crease_y = -0.041 + 2.85 * ex * ex
    lid_crease = np.exp(-((ey - crease_y) / 0.0052) ** 2) * (1.0 - _smoothstep(0.052, 0.088, np.abs(ex)))
    img *= 1.0 - 0.14 * lid_crease[..., None] * np.array([0.82, 1.02, 1.12])

    if not blinked:
        u_eye = np.clip(ex / 0.070, -1.0, 1.0)
        tilt = -0.0040 * u_eye
        arch_up = -0.0245 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.70) + tilt
        arch_lo = +0.0205 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.76) + tilt
        in_x = 1.0 - _smoothstep(0.90, 1.04, np.abs(ex) / 0.070)
        eye_mask = in_x * _smoothstep(arch_up - 0.003, arch_up + 0.003, ey) * (1.0 - _smoothstep(arch_lo - 0.003, arch_lo + 0.003, ey))

        sclera = np.broadcast_to(np.array([220.0, 208.0, 198.0]) / 255.0, (n, n, 3)).copy()
        sclera *= (1.0 - 0.28 * _smoothstep(0.35, 1.0, np.abs(u_eye)))[..., None]
        r_iris = np.sqrt(ex * ex + ey * ey)
        iris_col = np.broadcast_to(np.array([56.0, 38.0, 22.0]) / 255.0, (n, n, 3)).copy()
        pupil = 1.0 - _smoothstep(0.010, 0.014, r_iris)
        iris_col = iris_col * (1.0 - 0.88 * pupil[..., None]) + (np.array([12.0, 9.0, 8.0]) / 255.0) * (0.88 * pupil[..., None])
        iris_mask = 1.0 - _smoothstep(0.0285, 0.0325, r_iris)
        eye_rgb = sclera * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]
        img = img * (1.0 - eye_mask[..., None]) + eye_rgb * eye_mask[..., None]

        upper_lash = in_x * np.exp(-((ey - (arch_up - 0.0012)) / 0.0042) ** 2)
        lash_col = np.array([34.0, 24.0, 19.0]) / 255.0
        img = img * (1.0 - 0.82 * upper_lash[..., None]) + lash_col * (0.82 * upper_lash[..., None])
    else:
        u_eye = np.clip(ex / 0.068, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.92, 1.04, np.abs(ex) / 0.068)
        closed_y = 0.009 - 0.006 * u_eye * u_eye
        closed_lash = in_x * np.exp(-((ey - closed_y) / 0.0038) ** 2)
        img = img * (1.0 - 0.80 * closed_lash[..., None]) + (np.array([36.0, 25.0, 20.0]) / 255.0) * (0.80 * closed_lash[..., None])

    # Natural confident desert-explorer eyebrows
    brow_mask = np.zeros((n, n), dtype=np.float64)
    br_rng = np.random.default_rng(5088)
    for sign in (-1.0, 1.0):
        for s_idx in range(260):
            t = s_idx / 259.0
            bu = 0.054 + t * 0.184
            bv = -0.084 - 0.020 * np.sin(pi * np.power(t, 0.82)) + 0.008 * t * t
            thick = 0.015 * (0.78 + 0.32 * np.sin(pi * np.power(t, 0.65))) * (1.0 - 0.72 * np.power(t, 2.2))
            angle = -0.82 * (1.0 - t) ** 1.4 - 0.10 * t + 0.22 * t * t
            ju = br_rng.uniform(-0.0025, 0.0025)
            jv = br_rng.uniform(-thick * 0.68, thick * 0.68)
            hlen = br_rng.uniform(0.010, 0.016) * (1.0 - 0.30 * t)
            x0 = round((0.5 + sign * (bu + ju)) * n)
            y0 = round((0.5 + bv + jv) * n)
            x1 = round((0.5 + sign * (bu + ju + hlen * cos(angle))) * n)
            y1 = round((0.5 + bv + jv + hlen * sin(angle)) * n)
            cv2.line(brow_mask, (x0, y0), (x1, y1), float(br_rng.uniform(0.45, 0.82)), 1, lineType=cv2.LINE_AA)
    brow_tot = np.clip(
        0.40 * cv2.GaussianBlur(brow_mask.astype(np.float32), (11, 11), 2.4).astype(np.float64)
        + 0.76 * cv2.GaussianBlur(brow_mask.astype(np.float32), (3, 3), 0.6).astype(np.float64),
        0.0, 0.90,
    )
    img = img * (1.0 - brow_tot[..., None]) + (np.array([48.0, 34.0, 26.0]) / 255.0) * brow_tot[..., None]

    # --- 6. Determined Weathered Lips (EXACT registration to shader mouth py = +0.260!) ---
    u_lip = np.clip(px / 0.110, -1.0, 1.0)
    in_lip_x = 1.0 - _smoothstep(0.92, 1.04, np.abs(px) / 0.110)
    bow = np.exp(-((np.abs(u_lip) - 0.26) / 0.24) ** 2)
    center_dip = np.exp(-(u_lip / 0.16) ** 2)

    if not blinked:
        # Composed, determined closed lips (matching 05.jpg!)
        part_y = 0.258 + 0.0022 * np.cos(pi * u_lip * 1.4) - 0.0025 * (u_lip ** 2)
        up_y = part_y - (0.027 * np.power(np.maximum(0.0, 1.0 - u_lip * u_lip), 0.72) + 0.0045 * bow - 0.005 * center_dip)
        lo_y = part_y + 0.035 * np.power(np.maximum(0.0, 1.0 - u_lip * u_lip), 0.65)

        upper_m = in_lip_x * _smoothstep(up_y - 0.007, up_y + 0.006, py) * (1.0 - _smoothstep(part_y - 0.002, part_y + 0.003, py))
        lower_m = in_lip_x * _smoothstep(part_y - 0.002, part_y + 0.003, py) * (1.0 - _smoothstep(lo_y - 0.007, lo_y + 0.008, py))

        lip_lines = 0.013 * np.sin(2.0 * pi * px * 118.0 + 1.3 * mottle_med)
        up_col = np.array([144.0, 82.0, 68.0]) / 255.0 + lip_lines[..., None]
        lo_col = np.array([170.0, 102.0, 86.0]) / 255.0 + lip_lines[..., None]
        lo_hi = np.exp(-(px / 0.046) ** 2 - ((py - (part_y + 0.016)) / 0.012) ** 2)
        lo_col = np.clip(lo_col + 0.095 * lo_hi[..., None] * np.array([1.0, 0.88, 0.80]), 0.0, 1.0)

        bow_rim = in_lip_x * np.exp(-((py - (up_y - 0.004)) / 0.0045) ** 2) * (1.0 - _smoothstep(0.45, 0.85, np.abs(u_lip)))
        img += 0.030 * bow_rim[..., None] * np.array([1.0, 0.90, 0.82])

        img = img * (1.0 - 0.84 * upper_m[..., None]) + up_col * (0.84 * upper_m[..., None])
        img = img * (1.0 - 0.84 * lower_m[..., None]) + lo_col * (0.84 * lower_m[..., None])

        seam = in_lip_x * np.exp(-((py - part_y) / 0.0030) ** 2)
        corner_sh = np.exp(-((ax - 0.108) / 0.014) ** 2 - ((py - part_y) / 0.011) ** 2)
        img = img * (1.0 - 0.72 * seam[..., None]) + (np.array([80.0, 44.0, 34.0]) / 255.0) * (0.72 * seam[..., None])
        img *= 1.0 - 0.13 * corner_sh[..., None]
    else:
        # Naturally parted speaking mouth (Tile 11, blended by shader when voice > 0!)
        up_inner = 0.245 + 0.009 * (u_lip ** 2)
        lo_inner = 0.283 - 0.028 * (u_lip ** 2)
        up_y = up_inner - (0.025 * np.power(np.maximum(0.0, 1.0 - u_lip * u_lip), 0.72) + 0.004 * bow - 0.0045 * center_dip)
        lo_y = lo_inner + 0.031 * np.power(np.maximum(0.0, 1.0 - u_lip * u_lip), 0.65)

        cavity_m = in_lip_x * _smoothstep(up_inner - 0.0025, up_inner + 0.0025, py) * (1.0 - _smoothstep(lo_inner - 0.0025, lo_inner + 0.0025, py)) * (1.0 - _smoothstep(0.76, 0.96, np.abs(u_lip)))
        upper_m = in_lip_x * _smoothstep(up_y - 0.0045, up_y + 0.0045, py) * (1.0 - _smoothstep(up_inner - 0.002, up_inner + 0.003, py))
        lower_m = in_lip_x * _smoothstep(lo_inner - 0.002, lo_inner + 0.003, py) * (1.0 - _smoothstep(lo_y - 0.0055, lo_y + 0.0055, py))

        cavity_col = np.array([56.0, 29.0, 24.0]) / 255.0
        teeth_m = cavity_m * (1.0 - _smoothstep(0.256, 0.264, py)) * (1.0 - _smoothstep(0.55, 0.76, np.abs(u_lip)))
        teeth_col = (np.array([204.0, 192.0, 176.0]) / 255.0) * (0.78 + 0.22 * _smoothstep(0.245, 0.256, py))[..., None]
        up_col = np.array([144.0, 82.0, 68.0]) / 255.0
        lo_col = np.array([170.0, 102.0, 86.0]) / 255.0
        lo_hi = np.exp(-(px / 0.044) ** 2 - ((py - (lo_inner + 0.015)) / 0.010) ** 2)
        lo_col = np.clip(lo_col + 0.09 * lo_hi[..., None] * np.array([1.0, 0.88, 0.80]), 0.0, 1.0)

        img = img * (1.0 - cavity_m[..., None]) + cavity_col * cavity_m[..., None]
        img = img * (1.0 - 0.78 * teeth_m[..., None]) + teeth_col * (0.78 * teeth_m[..., None])
        img = img * (1.0 - 0.84 * upper_m[..., None]) + up_col * (0.84 * upper_m[..., None])
        img = img * (1.0 - 0.84 * lower_m[..., None]) + lo_col * (0.84 * lower_m[..., None])

    # Soft mentolabial shadow below lower lip + warm chin dimple
    under_lip = np.exp(-(px / 0.062) ** 2 - ((py - 0.318) / 0.016) ** 2)
    img *= 1.0 - 0.10 * under_lip[..., None]

    skin_height = 0.5 + 0.036 * pores + 0.024 * mottle_med
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under, 0.85, 1.0)
    skin_rough = np.clip(0.54 + 0.05 * pores - 0.05 * (hi_zygoma + nose_tip_hi), 0.40, 0.68)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)

    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.35)


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass (tactile weave clarity + warm desert contrast)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v05_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'tactile'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.20); c1.set_property('scale', 0.16); c1.set_property('threshold', 0.015); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'expedition'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.03); c2.set_property('brightness', 0.002); "
        "drw.merge_filter(f2); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}')); "
        "img.delete()"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-splash", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            capture_output=True, text=True, timeout=45,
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


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3): Golden-ochre hood/cowl/cape linen, sand-khaki field jacket, antique brass, portrait open
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_desert_linen_tile(500, "cc8639", "ab6925", weave_freq=92.0, rough_base=0.84, dust_strength=0.14)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_desert_linen_tile(501, "b5a58b", "9a896e", weave_freq=104.0, rough_base=0.83, dust_strength=0.12)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_metal_tile(502, "cca054", metallic_val=0.88, rough_base=0.27, is_brass=True, scratch_count=36)
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_zephyr_portrait(blinked=False)

    # Middle row (4..7): Celestial cyan signal, weathered brushed steel-slate, matte charcoal seal, distressed saddle leather
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_signal_tile(504, "46ebff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_metal_tile(505, "636a71", metallic_val=0.80, rough_base=0.33, is_brass=False, scratch_count=46)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_charcoal_seal_tile(506, "2a2725")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(507, "67442a")

    # Top row (8..11): Ivory constellation thread/stitch, sapphire visor glass, olive-taupe trousers/lining, portrait blinked+speaking
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_desert_linen_tile(508, "dfd3b8", "c8ba9b", weave_freq=116.0, rough_base=0.78, dust_strength=0.04)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_visor_glass_tile(509, "216988")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_ripstop_tile(510, "74624b", "5e4e3b", rough_base=0.85)
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_zephyr_portrait(blinked=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v05_albedo.png")
    p_orm = _save(tiles_o, "v05_orm.png")
    p_normal = _save(tiles_n, "v05_normal.png")

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"PAINTED_V05_ATLAS gimp={gimp_ok} dropin={NANO_FACE.is_file()} albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
