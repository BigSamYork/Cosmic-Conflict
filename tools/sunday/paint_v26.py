"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #26 Dr. Mira Vance.

Generates:
    tools/sunday/textures/v26_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v26_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v26_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles 8, 9, 10, 11  (11 = blinked + speaking face for outrider_eyes.gdshader)
    Row 1 (middle, V=1/3..2/3): tiles 4, 5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles 0, 1,  2,  3  ( 3 = open face for outrider_eyes.gdshader)

Exact outrider_eyes.gdshader registration (tile 3 & tile 11):
    p = (UV - vec2(0.875, 0.833333)) * vec2(4.0, 3.0)  -> p in [-0.5, 0.5]^2 (px right, py down)
    Eyes center:  |px| = 0.1394, py = -0.0212  -> pixels (184.6, 245.1) and (327.4, 245.1)
    Lid crease:   d.y  = -0.041 + 2.85 * d.x^2
    Iris radius:  0.020..0.031 (10.2..15.9 px)
    Mouth center: px = 0.0, py = +0.260         -> pixel (256.0, 389.1)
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
NANO_FACE = OUT_DIR / "nano_banana" / "v26_face.png"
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
    ny = dy  # OpenGL +Y up (PNG row 0 is top, so dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_twill_tile(seed, base_hex, weave_freq=104.0, rough_base=0.80, dust_tint=0.0):
    """Crisp tailored frontier wool-twill (seamless, zero blotches or artificial tile stripes)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    diag1 = np.sin(2.0 * pi * (u * weave_freq + v * weave_freq * 0.5))
    diag2 = np.sin(2.0 * pi * (u * weave_freq * 0.5 - v * weave_freq))
    warp = np.sin(2.0 * pi * u * weave_freq * 1.1)
    weft = np.cos(2.0 * pi * v * weave_freq * 1.1)
    twill = 0.52 * diag1 + 0.24 * diag2 + 0.24 * (warp * weft)
    slub = np.sin(2.0 * pi * (v * 38.0 + 0.06 * macro)) * 0.12
    drape = 0.60 * macro + 0.22 * med

    height = 0.5 + 0.11 * twill + 0.035 * slub + 0.06 * drape + 0.022 * fine
    ao = np.clip(0.955 + 0.035 * drape + 0.025 * twill, 0.86, 1.0)
    tone = 0.995 + 0.038 * drape + 0.036 * twill + 0.016 * med + 0.012 * fine

    base = _hex(base_hex)
    albedo = np.clip(
        base * tone[..., None] * ao[..., None]
        + dust_tint * np.clip(-drape, 0.0, 0.35)[..., None] * np.array([0.045, 0.04, 0.035]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base + 0.04 * med - 0.025 * twill + 0.018 * fine, 0.68, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_metal_tile(seed, base_hex, metallic_val=0.86, rough_base=0.30, is_brass=False):
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    # Anisotropic directional brushing
    streak = rng.normal(0.0, 1.0, (n, 1)) * np.ones((1, n))
    streak = cv2.GaussianBlur(streak.astype(np.float32), (1, 5), 0.8).astype(np.float64)
    brush = 0.55 * streak * 0.25 + 0.45 * np.sin(2.0 * pi * (v * 120.0 + 0.06 * macro)) * 0.25

    scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(28):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-0.35, 0.35) if is_brass else rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        scratches += np.exp(-(along / rng.uniform(35, 110)) ** 2 - (across / rng.uniform(0.7, 1.3)) ** 2) * rng.uniform(0.25, 0.65)
    scratches = np.clip(scratches, 0.0, 0.9)

    patina = np.clip(-macro * 0.35 + 0.18 * med, 0.0, 0.6)
    height = 0.52 + 0.05 * macro + 0.08 * brush - 0.12 * scratches
    ao = np.clip(0.96 - 0.08 * patina - 0.06 * scratches, 0.78, 1.0)
    tone = 0.98 + 0.05 * macro + 0.04 * brush + 0.09 * scratches
    base = _hex(base_hex)
    if is_brass:
        albedo = np.clip(base * tone[..., None] * ao[..., None] + patina[..., None] * np.array([-0.04, -0.01, -0.02]), 0.0, 1.0)
    else:
        albedo = np.clip(base * tone[..., None] * ao[..., None] + scratches[..., None] * 0.06, 0.0, 1.0)
    rough = np.clip(rough_base + 0.11 * patina - 0.07 * scratches + 0.025 * brush, 0.16, 0.58)
    metal = np.clip(metallic_val - 0.12 * patina + 0.06 * scratches, 0.55, 0.96)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_leather_tile(seed, base_hex):
    """Authentic full-grain burnished saddle leather (organic pebble cells, zero zebra stripes)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    hi = _tile_noise(rng, n, (32, 56, 84))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    wu = u + 0.018 * med
    wv = v + 0.018 * macro
    pebble = (
        np.abs(np.sin(2.0 * pi * wu * 46.0 + 1.4 * hi) * np.cos(2.0 * pi * wv * 46.0 - 1.2 * med))
        + 0.45 * np.abs(np.sin(2.0 * pi * (wu * 68.0 + wv * 34.0)) * np.cos(2.0 * pi * (wv * 68.0 - wu * 34.0)))
    )
    pebble = (pebble - np.mean(pebble)) / (np.std(pebble) + 1e-6)
    crease = np.clip(-med * 0.55 - macro * 0.35, 0.0, 1.0) ** 1.8

    height = 0.54 + 0.09 * pebble - 0.11 * crease + 0.07 * macro + 0.025 * fine
    ao = np.clip(0.95 - 0.14 * crease + 0.04 * pebble, 0.74, 1.0)
    burnish = np.clip(macro * 0.35 + 0.18, 0.0, 0.36)
    tone = 0.98 + 0.075 * macro + 0.035 * pebble - 0.08 * crease
    base = _hex(base_hex)
    albedo = np.clip(base * tone[..., None] * ao[..., None] + burnish[..., None] * np.array([0.06, 0.036, 0.016]), 0.0, 1.0)
    rough = np.clip(0.55 - 0.13 * burnish + 0.12 * crease + 0.035 * fine, 0.35, 0.80)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_hair_tile(seed, base_hex="271c17"):
    """Silky, sleek swept-back dark espresso human hair with ultra-fine natural strands."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    wave = 0.0045 * np.sin(2.0 * pi * v * 2.0 + 0.7 * np.sin(2.0 * pi * u * 3.0))
    us = (u + wave) % 1.0

    col_fine = rng.normal(0.0, 1.0, (1, n))
    col_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (5, 1), 1.1).astype(np.float64)
    col_clump = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (13, 1), 3.0).astype(np.float64)
    col_med /= (np.std(col_med) + 1e-6)
    col_clump /= (np.std(col_clump) + 1e-6)

    idx = np.clip((us * n).astype(np.int32), 0, n - 1)
    s_fine = col_fine[0, idx]
    s_med = col_med[0, idx]
    s_clump = col_clump[0, idx]

    strands = (
        0.38 * np.sin(2.0 * pi * us * 210.0 + 0.6 * s_clump)
        + 0.30 * s_med
        + 0.20 * s_clump
        + 0.12 * s_fine
    )
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 1.0 + 0.04 * s_clump))
    height = 0.5 + 0.14 * strands + 0.08 * s_clump
    ao = np.clip(0.92 + 0.06 * s_clump + 0.04 * s_med, 0.76, 1.0)

    base = _hex(base_hex)
    warm_hi = _hex("483429")
    mix_hi = np.clip(0.18 * s_clump + 0.16 * np.clip(strands, 0.0, 1.5) + 0.14 * sheen, 0.0, 0.52)
    albedo = np.clip((base * (1.0 - mix_hi[..., None]) + warm_hi * mix_hi[..., None]) * ao[..., None], 0.0, 1.0)
    # Soft natural silky hair roughness (no harsh plastic white glare!)
    rough = np.clip(0.64 - 0.10 * sheen + 0.07 * np.abs(s_med), 0.50, 0.78)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_signal_tile(seed, base_hex="56e6ff"):
    """Glowing bio-arborist diagnostic cyan with subtle holographic waveform/grid micro-detail."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    grid = (np.exp(-((np.sin(pi * u * 16.0)) / 0.08) ** 2) + np.exp(-((np.sin(pi * v * 16.0)) / 0.08) ** 2)) * 0.18
    scan = 0.06 * np.sin(2.0 * pi * v * 64.0)
    pulse = 0.12 * np.exp(-((v - (0.5 + 0.12 * np.sin(2.0 * pi * u * 3.0))) / 0.045) ** 2)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.94 + scan)[..., None] + (grid + pulse)[..., None] * np.array([0.22, 0.32, 0.35]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.16), np.zeros((n, n))))
    normal = _height_to_normal(0.5 + 0.03 * grid, strength=1.0)
    return albedo, orm, normal


def _make_glass_tile(seed, base_hex="132632"):
    """Recessed optical instrument glass with subtle dark diagnostic scanline sheen."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    sheen = 0.08 * np.exp(-((u + v - 0.85) / 0.25) ** 2)
    grid = 0.03 * (np.sin(2.0 * pi * u * 24.0) * np.sin(2.0 * pi * v * 24.0))
    base = _hex(base_hex)
    albedo = np.clip(base + sheen[..., None] * np.array([0.14, 0.28, 0.32]) + grid[..., None] * np.array([0.04, 0.08, 0.10]), 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.98), np.full((n, n), 0.12), np.full((n, n), 0.12)))
    normal = _height_to_normal(np.full((n, n), 0.5), strength=0.5)
    return albedo, orm, normal


def _load_warped_nano_face():
    """Load and affine-register Nano Banana Pro v26_face.png onto Tile 3 (512x512).

    Measured landmarks in v26_face.png (1024x1024):
      - Left iris center:   (363.50, 484.50) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (658.50, 484.50) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (511.00, 812.00) -> Tile 3 (256.000, 389.120)  [px= 0.0000, py=+0.2600]
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0

    src_pts = np.float32([
        [363.50, 484.50],
        [658.50, 484.50],
        [511.00, 812.00],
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


def _paint_mira_portrait(blinked=False):
    """Composite Nano Banana Pro photorealistic portrait of #26 Dr. Mira Vance into 512x512 Tile 3 & Tile 11.

    Registered with sub-pixel accuracy to outrider_eyes.gdshader:
      - Open neutral face (blinked=False): Tile 3 (bottom-right)
      - Blinked closed eyelids + naturally parted speaking mouth (blinked=True): Tile 11 (top-right)
    """
    n = TILE
    rng = np.random.default_rng(262026)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_nano_face()

    # --- 1. Seamless warm skin perimeter backdrop sampled directly from v26_face.png perimeter ---
    patch_forehead = warped[135:175, 210:302]
    patch_cheek_l = warped[260:345, 130:178]
    patch_cheek_r = warped[260:345, 334:382]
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

    # --- 2. Clean anatomical face mask excluding photo hair, photo ears, and outer neck shadow ---
    w_curve = np.where(
        py < -0.04,
        0.284 - 0.23 * np.clip(-0.04 - py, 0.0, 0.30) ** 1.35,
        0.284 - 0.25 * np.clip(py + 0.04, 0.0, 0.42) ** 1.55,
    )
    w_curve = np.maximum(w_curve, 0.145)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.275, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.385, 0.0, 2.0)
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
    dark_hair = _smoothstep(0.42, 0.26, lum) * (1.0 - protect_features) * _smoothstep(-0.10, -0.22, py - 0.18 * ax)
    dark_hair = cv2.GaussianBlur(dark_hair.astype(np.float32), (11, 11), 2.8).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_hair * 1.4, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # --- 3. Subtle Sleek Cyber-Arborist Temple Dermal Accents (harmonized with photo skin!) ---
    filigree = np.zeros((n, n), dtype=np.float64)
    filigree_groove = np.zeros((n, n), dtype=np.float64)
    filigree_hi = np.zeros((n, n), dtype=np.float64)
    for sign in (-1.0, 1.0):
        def _pt(u_p, v_p):
            return (round((0.5 + sign * u_p) * n), round((0.5 + v_p) * n))

        poly_cheek = np.array([
            _pt(0.256, -0.122), _pt(0.286, -0.102), _pt(0.294, -0.020),
            _pt(0.274,  0.046), _pt(0.222,  0.070), _pt(0.216,  0.058),
            _pt(0.260,  0.034), _pt(0.274, -0.020), _pt(0.268, -0.090),
        ], dtype=np.int32)
        cv2.fillPoly(filigree, [poly_cheek], 0.70, lineType=cv2.LINE_AA)
        cv2.polylines(filigree_groove, [poly_cheek], True, 0.85, thickness=2, lineType=cv2.LINE_AA)
        for j_pts in ([(0.270, -0.058), (0.290, -0.054)], [(0.264, 0.016), (0.282, 0.025)]):
            cv2.polylines(filigree_groove, [np.array([_pt(*q) for q in j_pts], dtype=np.int32)], False, 0.85, thickness=1, lineType=cv2.LINE_AA)
        bevel = np.array([
            _pt(0.260, -0.112), _pt(0.271, -0.086), _pt(0.276, -0.018),
            _pt(0.258,  0.036), _pt(0.224,  0.060),
        ], dtype=np.int32)
        cv2.polylines(filigree_hi, [bevel], False, 0.72, thickness=1, lineType=cv2.LINE_AA)
        cv2.circle(filigree_hi, _pt(0.280, -0.076), 2, 1.0, -1, lineType=cv2.LINE_AA)

    filigree = cv2.GaussianBlur(filigree.astype(np.float32), (5, 5), 1.0).astype(np.float64)
    filigree_groove = cv2.GaussianBlur(filigree_groove.astype(np.float32), (5, 5), 1.0).astype(np.float64)
    filigree_hi = cv2.GaussianBlur(filigree_hi.astype(np.float32), (3, 3), 0.7).astype(np.float64)
    img *= 1.0 - (0.10 * filigree_groove)[..., None]
    metal_ink = np.array([96.0, 102.0, 108.0]) / 255.0
    metal_glint = np.array([158.0, 186.0, 198.0]) / 255.0
    f_mask = np.clip(filigree * 0.30, 0.0, 0.32)
    img = img * (1.0 - f_mask[..., None]) + metal_ink * f_mask[..., None]
    img += (filigree_hi * 0.13)[..., None] * (metal_glint - img)

    # --- 4. Tile 11: Synthesize Photo-Matched Blinked Eyelids + Parted Speaking Mouth ---
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        # A. Natural closed eyelids synthesized directly from her own upper-eyelid skin texture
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

        # B. Naturally parted speaking mouth warped smoothly from her own real photo lips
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

    # --- 5. Calibrated warm skin in bottom-left UV corner (px < -0.36, py > 0.36) for non-emissive neck/ears/fingers ---
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    neck_skin = np.clip(base_skin * np.array([0.84, 0.81, 0.78]), 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + neck_skin * corner_m[..., None]

    # --- 6. Photo-Derived Skin Micro-Relief Normal Map & Physically Balanced Skin ORM ---
    img_lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.2, -0.18, 0.18)

    hi_forehead = np.exp(-(px / 0.135) ** 2 - ((py + 0.185) / 0.080) ** 2)
    nose_tip_hi = np.exp(-(px / 0.028) ** 2 - ((py - 0.120) / 0.024) ** 2)
    lip_sheen = np.exp(-(px / 0.085) ** 2 - ((py - 0.264) / 0.030) ** 2)
    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    nose_under = np.exp(-(px / 0.052) ** 2 - ((py - 0.155) / 0.018) ** 2)

    skin_height = 0.5 + 0.065 * highpass + 0.022 * pores + 0.040 * filigree - 0.030 * filigree_groove
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under - 0.06 * filigree_groove, 0.84, 1.0)
    skin_rough = np.clip(0.49 + 0.045 * pores - 0.06 * (hi_forehead + nose_tip_hi) - 0.08 * lip_sheen, 0.34, 0.64)
    skin_metal = np.clip(0.01 + 0.52 * filigree, 0.01, 0.62)

    albedo = np.clip(img, 0.0, 1.0)
    orm = np.dstack((skin_ao, skin_rough, skin_metal))
    normal = _height_to_normal(skin_height, strength=1.55)
    return albedo, orm, normal


def _gimp_polish(path_albedo):
    """Optional subtle GIMP 3.2 Script-Fu / GEGL micro-polish (non-destructive if unavailable)."""
    if not GIMP_CONSOLE.is_file():
        return False
    # Quick sanity check: we only run GIMP if it executes cleanly and preserves exact 2048x1536 dimensions
    tmp_out = path_albedo.with_name("v26_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (cadr (gimp-image-get-layers img)) 0))) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=45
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
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_twill_tile(2600, "293446", weave_freq=108.0, rough_base=0.80)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_twill_tile(2601, "4a5c73", weave_freq=96.0, rough_base=0.78, dust_tint=0.05)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_metal_tile(2602, "c89a60", metallic_val=0.88, rough_base=0.27, is_brass=True)
    tiles_a[3], tiles_o[3], tiles_n[3] = _paint_mira_portrait(blinked=False)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_signal_tile(2604, "5aeaff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_metal_tile(2605, "707e8d", metallic_val=0.82, rough_base=0.30, is_brass=False)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_hair_tile(2606, "271c17")
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(2607, "603d29")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_twill_tile(2608, "d0beaa", weave_freq=112.0, rough_base=0.72)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_glass_tile(2609, "132735")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_twill_tile(2610, "3f3a36", weave_freq=92.0, rough_base=0.84, dust_tint=0.04)
    tiles_a[11], tiles_o[11], tiles_n[11] = _paint_mira_portrait(blinked=True)

    # Stack rows in PNG top-to-bottom order: top=(8..11), mid=(4..7), bottom=(0..3)
    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v26_albedo.png")
    p_orm = _save(tiles_o, "v26_orm.png")
    p_normal = _save(tiles_n, "v26_normal.png")

    print(f"PAINTED_V26_ATLAS albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
