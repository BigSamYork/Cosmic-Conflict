"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #38 Master Elion.

Team 1 — Atelier Solaris (Elena Vance)
"Elion's chart includes the ports that paid maps leave out."

Blends all 4 genuine Nano Banana Pro seamless PBR swatches:
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png
plus raised gold star-chart embroidery normals (Tile 1), aged vellum constellation parchment (Tile 8),
luminous cosmic periwinkle-sapphire star-orb crystal & optical magnifying glass (Tile 9),
photorealistic open & blinked/speaking portraits of Master Elion registered to outrider_eyes.gdshader
(Tiles 3 & 11), OpenGL tangent-space normal maps, physically calibrated ORM (AO/Roughness/Metallic),
and a GIMP 3.2 GEGL tactile look-dev pass!

Generates:
    tools/sunday/textures/v38_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v38_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v38_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender UV V=1..0):
    Row 0 (top):    tiles  8 (aged vellum star-chart parchment), 9 (cosmic sapphire orb & loupe glass), 10 (void-indigo starry lining), 11 (Master Elion blinked+speaking face)
    Row 1 (middle): tiles  4 (icy-cyan starlight glow),          5 (blued-obsidian brushed titanium),    6 (silver-champagne scholar hair), 7 (chestnut saddle leather)
    Row 2 (bottom): tiles  0 (starry midnight-violet wool),      1 (gold star-chart embroidered brocade), 2 (hammered antique brass),      3 (Master Elion open portrait)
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
TEX_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = TEX_DIR / "nano_banana"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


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


def _periodic_blur(arr, sigma):
    """Wrap-around Gaussian blur in frequency domain so tile edges stay 100% seamless."""
    h, w = arr.shape[:2]
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (pi ** 2) * (sigma ** 2) * (fx * fx + fy * fy))
    if arr.ndim == 2:
        return np.fft.ifft2(np.fft.fft2(arr) * kernel).real
    out = np.empty_like(arr)
    for c in range(arr.shape[2]):
        out[..., c] = np.fft.ifft2(np.fft.fft2(arr[..., c]) * kernel).real
    return out


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_swatch(name, flatten_strength=0.82, tile_repeat=1, crop_margin=8):
    """Load Nano Banana Pro seamless PBR swatch, flatten lighting gradients, and extract relief."""
    path = NANO_DIR / name
    im = Image.open(path).convert("RGB")
    if crop_margin > 0:
        w0, h0 = im.size
        im = im.crop((crop_margin, crop_margin, w0 - crop_margin, h0 - crop_margin))
    if tile_repeat > 1:
        sub = TILE // tile_repeat
        im = im.resize((sub, sub), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float64) / 255.0
        arr = np.tile(arr, (tile_repeat, tile_repeat, 1))
        if arr.shape[0] != TILE or arr.shape[1] != TILE:
            arr_im = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8))
            arr = np.asarray(arr_im.resize((TILE, TILE), Image.Resampling.LANCZOS), dtype=np.float64) / 255.0
    else:
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float64) / 255.0

    lum = _luma(arr)
    lum_macro = _periodic_blur(lum, sigma=48.0)
    lum_mean = float(np.mean(lum))
    gain = lum_mean / np.maximum(lum_macro, 0.08)
    gain = 1.0 + flatten_strength * (gain - 1.0)
    flat_rgb = np.clip(arr * gain[..., None], 0.0, 1.0)

    flat_lum = _luma(flat_rgb)
    detail_med = flat_lum - _periodic_blur(flat_lum, sigma=16.0)
    detail_fine = flat_lum - _periodic_blur(flat_lum, sigma=3.5)
    detail_norm = (flat_lum - float(np.mean(flat_lum))) / (float(np.std(flat_lum)) + 1e-6)
    return flat_rgb, detail_norm, detail_med, detail_fine


def _draw_stars(rng, n, count, min_r=0.65, max_r=1.8, intensity=0.55, tint=(0.86, 0.88, 1.0)):
    """Subtle tasteful pinpoint stardust & delicate 4-point celestial sparkles."""
    layer = np.zeros((n, n), dtype=np.float64)
    y, x = np.mgrid[0:n, 0:n]
    for _ in range(count):
        sx = rng.uniform(6, n - 6)
        sy = rng.uniform(6, n - 6)
        sr = rng.uniform(min_r, max_r)
        br = rng.uniform(0.30, 1.0) * intensity
        dx = x - sx
        dy = y - sy
        r2 = dx * dx + dy * dy
        spot = np.exp(-r2 / (2.0 * sr * sr))
        if sr > 1.32:
            cross = (
                np.exp(-(dx * dx) / (sr * sr * 4.8) - (dy * dy) / 0.45)
                + np.exp(-(dy * dy) / (sr * sr * 4.8) - (dx * dx) / 0.45)
            ) * 0.44
            spot = np.maximum(spot, cross)
        layer += spot * br
    layer = np.clip(layer, 0.0, 1.0)
    return layer[..., None] * np.array(tint, dtype=np.float64)[None, None, :], layer


# ==============================================================================
# TILE 0 & TILE 10: STARRY MIDNIGHT-VIOLET SCHOLAR WOOL & VOID-INDIGO LINING
# ==============================================================================
def _make_starry_wool_tile(
    seed,
    base_hex="31294e",
    hi_hex="463a6e",
    star_count=115,
    star_intensity=0.48,
    rough_base=0.86,
    norm_strength=2.3,
    constellation_lines=True,
):
    """Deep midnight-violet & plum starry void-scholar wool grounded in Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.85, tile_repeat=2, crop_margin=10
    )

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 26))
    nebula = np.clip(0.5 + 0.5 * _tile_noise(rng, n, (2, 3, 5)), 0.0, 1.0) ** 1.6

    base = _hex(base_hex)
    hi = _hex(hi_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    sheen = np.clip(0.32 * nebula + 0.14 * (macro + 0.5), 0.0, 0.46)
    albedo = tinted * (1.0 - sheen[..., None]) + hi[None, None, :] * sheen[..., None]
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    albedo *= (0.98 + 0.048 * macro + 0.036 * fine_z)[..., None]

    # Delicate subtle stardust & faint pale-gold micro-constellation threads (echoing 38.jpg!)
    star_rgb, star_mask = _draw_stars(rng, n, star_count, 0.58, 1.55, star_intensity, tint=(0.90, 0.86, 0.98))
    albedo = np.clip(albedo + star_rgb * 0.52, 0.0, 1.0)

    const_mask = np.zeros((n, n), dtype=np.float64)
    if constellation_lines:
        pts = [(int(rng.integers(32, n - 32)), int(rng.integers(32, n - 32))) for _ in range(18)]
        for i in range(0, len(pts) - 1, 2):
            p, q = pts[i], pts[i + 1]
            if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < 160 ** 2:
                cv2.line(const_mask, p, q, 0.30, 1, lineType=cv2.LINE_AA)
                cv2.circle(const_mask, p, 2, 0.55, -1, lineType=cv2.LINE_AA)
                cv2.circle(const_mask, q, 2, 0.55, -1, lineType=cv2.LINE_AA)
        const_mask = cv2.GaussianBlur(const_mask.astype(np.float32), (3, 3), 0.6).astype(np.float64)
        gold_tint = _hex("c5a874")
        albedo = np.clip(albedo * (1.0 - 0.32 * const_mask[..., None]) + gold_tint * (0.32 * const_mask[..., None]), 0.0, 1.0)

    ao = np.clip(0.95 + 0.032 * np.clip(sw_norm, -2.0, 2.0) + 0.03 * macro, 0.78, 1.0)
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.034 * fine_z + 0.035 * macro + 0.022 * med - 0.14 * star_mask, 0.68, 0.96)
    metal = np.clip(0.012 + 0.18 * const_mask + 0.08 * star_mask, 0.01, 0.25)
    height = 0.50 + 0.088 * fine_z + 0.044 * np.clip(sw_norm, -2.0, 2.0) + 0.035 * macro + 0.05 * const_mask
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


# ==============================================================================
# TILE 1: GOLD-EMBROIDERED STAR-CHART BROCADE (RAISED GOLD EMBROIDERY NORMALS!)
# ==============================================================================
def _make_starchart_brocade_tile(seed, base_hex="362d5a", hi_hex="4a3e76", gold_hex="cca662"):
    """Rich midnight-violet star-chart brocade with raised burnished-gold astrolabe scrolls & compass stars!"""
    albedo, orm, _ = _make_starry_wool_tile(
        seed, base_hex=base_hex, hi_hex=hi_hex, star_count=90, star_intensity=0.45,
        rough_base=0.84, norm_strength=2.2, constellation_lines=False
    )
    n = TILE
    _, sw_norm, _, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.85, tile_repeat=2, crop_margin=10
    )
    brass_rgb, brass_norm, _, _ = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.80, tile_repeat=1, crop_margin=8
    )
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)

    # Paint crisp isotropic 2D celestial star-chart scrollwork, astrolabe rings & compass stars!
    # Isotropic in U & V so circular shoulder mantle, vertical Sash, and curved Flap/Cape borders all read crisply!
    emb = np.zeros((n, n), dtype=np.float64)
    # 1. Balanced 2D grid of celestial astrolabe medallions & 4-point compass stars (matching SourceCrops/38.jpg!)
    medallions = (
        (n // 2, n // 2, 74),
        (0, 0, 62), (n, 0, 62), (0, n, 62), (n, n, 62),
        (n // 2, 0, 44), (n // 2, n, 44), (0, n // 2, 44), (n, n // 2, 44),
        (n // 4, n // 4, 38), ((3 * n) // 4, n // 4, 38),
        (n // 4, (3 * n) // 4, 38), ((3 * n) // 4, (3 * n) // 4, 38),
    )
    for cx, cy, rad in medallions:
        cv2.circle(emb, (cx, cy), rad, 0.72, 2, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), int(rad * 0.68), 0.44, 1, lineType=cv2.LINE_AA)
        star_r = int(rad * 0.56)
        cv2.line(emb, (cx - star_r, cy), (cx + star_r, cy), 0.88, 2, lineType=cv2.LINE_AA)
        cv2.line(emb, (cx, cy - star_r), (cx, cy + star_r), 0.88, 2, lineType=cv2.LINE_AA)
        d_r = int(rad * 0.28)
        cv2.line(emb, (cx - d_r, cy - d_r), (cx + d_r, cy + d_r), 0.56, 1, lineType=cv2.LINE_AA)
        cv2.line(emb, (cx - d_r, cy + d_r), (cx + d_r, cy - d_r), 0.56, 1, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, cy), 3, 0.95, -1, lineType=cv2.LINE_AA)

    # 2. Flowing delicate baroque cartographer vine scrollwork (diagonal & orbital arcs, tileable in U and V!)
    for sign_s in (-1, 1):
        for off_k in (0.0, 0.5):
            pts = []
            for k in range(0, n + 4, 4):
                t = k / float(n)
                xx_s = int((t * n) % n)
                yy_s = int(((off_k + sign_s * t + 0.08 * sin(4.0 * pi * t)) * n) % n)
                pts.append((xx_s, yy_s))
            for p, q in zip(pts[:-1], pts[1:]):
                if abs(p[0] - q[0]) < 32 and abs(p[1] - q[1]) < 32:
                    cv2.line(emb, p, q, 0.58, 2, lineType=cv2.LINE_AA)

    # 3. Delicate pinpoint gold stardust & rhumb constellation dots across the field
    rng_emb = np.random.default_rng(seed + 77)
    for _ in range(95):
        sx = int(rng_emb.integers(8, n - 8))
        sy = int(rng_emb.integers(8, n - 8))
        cv2.circle(emb, (sx, sy), int(rng_emb.integers(1, 3)), float(rng_emb.uniform(0.55, 0.90)), -1, lineType=cv2.LINE_AA)

    emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.55).astype(np.float64)
    emb = np.clip(emb, 0.0, 1.0)

    # Stitch micro-texture inside raised gold bullion embroidery threads
    y, x = np.mgrid[0:n, 0:n] / float(n)
    stitch = 0.86 + 0.14 * np.sin(2.0 * pi * (x * 160.0 + y * 160.0))
    gold_base = _hex(gold_hex)
    br_mean = np.maximum(np.mean(brass_rgb, axis=(0, 1)), 0.08)
    gold_tex = np.clip(brass_rgb * (gold_base / br_mean)[None, None, :] * stitch[..., None], 0.0, 1.0)

    albedo = np.clip(albedo * (1.0 - 0.86 * emb[..., None]) + gold_tex * (0.86 * emb[..., None]), 0.0, 1.0)
    ao = np.clip(orm[..., 0] + 0.03 * emb - 0.06 * np.clip(cv2.GaussianBlur(emb.astype(np.float32), (7, 7), 1.6) - emb, 0.0, 1.0), 0.70, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.60 * emb) + 0.30 * emb, 0.24, 0.94)
    metal = np.clip(orm[..., 2] * (1.0 - emb) + 0.76 * emb, 0.01, 0.84)

    height = 0.50 + 0.085 * fine_z + 0.040 * np.clip(sw_norm, -2.0, 2.0) + 0.24 * emb + 0.03 * emb * np.clip(brass_norm, -1.5, 1.5)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


# ==============================================================================
# TILE 2: HAMMERED ANTIQUE CARTOGRAPHER BRASS (pbr_hammered_brass.png)
# ==============================================================================
def _make_brass_tile(seed, base_hex="cca866"):
    """Hand-hammered burnished antique cartographer brass grounded in Nano Banana pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.80, tile_repeat=1, crop_margin=8
    )
    macro = _tile_noise(rng, n, (2, 4, 8))
    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    dimple = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.2, 2.2)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.2, 2.2)
    patina = np.clip(-0.35 * dimple - 0.25 * macro, 0.0, 0.52)
    patina_col = _hex("5e4b30")

    albedo = np.clip(tinted * (0.98 + 0.05 * macro + 0.04 * dimple)[..., None], 0.0, 1.0)
    albedo = np.clip(albedo * (1.0 - 0.32 * patina[..., None]) + patina_col * (0.32 * patina[..., None]), 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * np.clip(sw_norm, -2.0, 2.0) - 0.10 * patina, 0.72, 1.0)
    rough = np.clip(0.28 + 0.14 * patina - 0.03 * dimple + 0.02 * fine_z, 0.16, 0.52)
    metal = np.clip(0.88 - 0.12 * patina, 0.68, 0.96)
    height = 0.52 + 0.085 * dimple + 0.042 * fine_z + 0.03 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


# ==============================================================================
# TILE 5: BLUED-OBSIDIAN BRUSHED TITANIUM ALLOY (pbr_brushed_titanium.png)
# ==============================================================================
def _make_obsidian_titanium_tile(seed, base_hex="38364a"):
    """Satin blued-obsidian / brushed dark titanium alloy grounded in Nano Banana pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.82, tile_repeat=1, crop_margin=8
    )
    macro = _tile_noise(rng, n, (2, 4, 8))
    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    med_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    albedo = np.clip(tinted * (0.98 + 0.05 * macro + 0.03 * med_z)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.03 * np.clip(sw_norm, -2.0, 2.0), 0.78, 1.0)
    rough = np.clip(0.36 - 0.04 * med_z + 0.03 * fine_z + 0.03 * macro, 0.22, 0.54)
    metal = np.full((n, n), 0.78, dtype=np.float64)
    height = 0.50 + 0.065 * fine_z + 0.045 * med_z + 0.025 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


# ==============================================================================
# TILE 6: SCULPTED SILVER-CHAMPAGNE / ASH-BLOND SCHOLAR HAIR (38.jpg!)
# ==============================================================================
def _make_scholar_hair_tile(seed, base_hex="b4a38a"):
    """Swept light ash-champagne / silver-streaked scholar hair peeking beneath arched hood brow (38.jpg!)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    col_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (5, 1), 1.0).astype(np.float64)
    col_med /= (np.std(col_med) + 1e-6)
    col_hi = cv2.GaussianBlur(rng.normal(0.0, 1.0, (1, n)).astype(np.float32), (3, 1), 0.6).astype(np.float64)
    col_hi /= (np.std(col_hi) + 1e-6)
    idx = np.clip((u * n).astype(np.int32), 0, n - 1)

    strands = 0.54 * np.sin(2.0 * pi * u * 180.0) + 0.46 * col_med[0, idx]
    silver_streak = np.clip((col_hi[0, idx] - 0.10) * 0.68, 0.0, 1.0)
    sheen = 0.5 + 0.5 * np.sin(2.0 * pi * v * 1.5)

    dark_root = _hex("564a3c")
    base_hair = _hex(base_hex)
    silver_hi = _hex("d2c6b4")

    albedo = base_hair * (0.86 + 0.14 * sheen[..., None])
    albedo = albedo * (1.0 - 0.42 * np.clip(-strands, 0.0, 1.0)[..., None]) + dark_root * (0.42 * np.clip(-strands, 0.0, 1.0)[..., None])
    albedo = albedo * (1.0 - 0.36 * silver_streak[..., None]) + silver_hi * (0.36 * silver_streak[..., None])
    albedo = np.clip(albedo, 0.0, 1.0)
    orm = np.dstack((np.full((n, n), 0.94), np.clip(0.54 - 0.10 * sheen, 0.40, 0.68), np.full((n, n), 0.03)))
    return albedo, orm, _height_to_normal(0.5 + 0.15 * strands, strength=2.5)


# ==============================================================================
# TILE 7: DISTRESSED CHESTNUT SADDLE LEATHER (pbr_saddle_leather.png)
# ==============================================================================
def _make_leather_tile(seed, base_hex="5d3f2c"):
    """Rich distressed chestnut-umber saddle leather grounded in Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_saddle_leather.png", flatten_strength=0.80, tile_repeat=1, crop_margin=8
    )
    macro = _tile_noise(rng, n, (2, 4, 8))
    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    med_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    burnish = np.clip(0.28 * med_z + 0.22 * macro + 0.14, 0.0, 0.36)

    albedo = np.clip(tinted * (0.98 + 0.05 * macro)[..., None] + burnish[..., None] * np.array([0.055, 0.034, 0.016]), 0.0, 1.0)
    ao = np.clip(0.92 + 0.05 * np.clip(sw_norm, -2.0, 2.0), 0.68, 1.0)
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.58 - 0.14 * burnish - 0.03 * fine_z + 0.05 * macro, 0.34, 0.82)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.52 + 0.11 * fine_z + 0.08 * med_z + 0.03 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


# ==============================================================================
# TILE 8: AGED VELLUM STAR-MAP PARCHMENT (TWIN HANGING HIP SCROLLS, 38.jpg!)
# ==============================================================================
def _make_parchment_tile(seed, base_hex="d2c3a0"):
    """Aged cream-ivory vellum star-map parchment with crisp sepia constellation charts & rhumb lines."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 38))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    fiber = 0.45 * np.sin(2.0 * pi * u * 140.0 + 0.2 * macro) + 0.45 * np.cos(2.0 * pi * v * 128.0 - 0.2 * med)

    ink = np.zeros((n, n), dtype=np.float64)
    # Crisp sepia astrolabe circles & celestial compass rhumb lines
    for cx, cy, r_c in ((n // 2, n // 2, 118), (n // 4, n // 4, 58), ((3 * n) // 4, (3 * n) // 4, 58)):
        cv2.circle(ink, (cx, cy), r_c, 0.52, 1, lineType=cv2.LINE_AA)
        cv2.circle(ink, (cx, cy), int(r_c * 0.72), 0.36, 1, lineType=cv2.LINE_AA)
        for k in range(8):
            ang = k * pi / 4.0
            cv2.line(ink, (cx, cy), (round(cx + r_c * cos(ang)), round(cy + r_c * sin(ang))), 0.34, 1, lineType=cv2.LINE_AA)
    # Subtle star-port ledger script lines
    for row_i in range(12):
        yy_i = round(((row_i + 0.5) / 12.0) * n)
        x_s = 28
        while x_s < n - 40:
            w_seg = int(rng.integers(26, 78))
            x_e = min(n - 28, x_s + w_seg)
            pts = [(px_i, round(yy_i + 2.0 * sin(px_i * 0.16 + row_i))) for px_i in range(x_s, x_e, 4)]
            for p, q in zip(pts[:-1], pts[1:]):
                cv2.line(ink, p, q, float(rng.uniform(0.24, 0.46)), 1, lineType=cv2.LINE_AA)
            x_s = x_e + int(rng.integers(12, 24))
    ink = cv2.GaussianBlur(ink.astype(np.float32), (3, 3), 0.55).astype(np.float64)

    base = _hex(base_hex)
    foxing = np.clip(-macro * 0.45 + 0.15 * med, 0.0, 0.52)
    sepia = _hex("5c4632")
    albedo = base * (0.98 + 0.05 * macro + 0.02 * fiber)[..., None] - foxing[..., None] * np.array([0.04, 0.07, 0.11])
    albedo = np.clip(albedo * (1.0 - 0.55 * ink[..., None]) + sepia * (0.55 * ink[..., None]), 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro - 0.05 * foxing, 0.80, 1.0)
    rough = np.clip(0.86 + 0.05 * med - 0.04 * ink, 0.72, 0.96)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.5 + 0.07 * fiber + 0.05 * macro + 0.025 * fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


# ==============================================================================
# TILE 9 & TILE 4: COSMIC SAPPHIRE-PERIWINKLE ORB CRYSTAL & ICY-CYAN STAR GLOW
# ==============================================================================
def _make_celestial_orb_tile(seed):
    """Luminous glossy cosmic periwinkle-sapphire planetary crystal & magnifying optical lens (Tile 9, 38.jpg!)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    neb = _tile_noise(rng, n, (2, 4, 8))

    # Crisp icy sapphire-silver optical crystal with sharp specular glass slash & subtle astrolabe sheen!
    deep = _hex("2c3b68")
    mid = _hex("6a86c6")
    hi = _hex("daf0ff")
    core = np.exp(-(r / 0.35) ** 2)
    glint = np.exp(-((x - 0.35) / 0.09) ** 2 - ((y - 0.31) / 0.07) ** 2) * 0.78
    slash = np.exp(-(((x - 0.5) * 0.72 + (y - 0.5) * 0.72 + 0.10) / 0.055) ** 2) * np.exp(-(r / 0.38) ** 2) * 0.34
    rim = np.exp(-((r - 0.41) / 0.045) ** 2) * 0.38

    albedo = deep * (1.0 - core[..., None]) + mid * core[..., None]
    albedo += (0.07 * neb)[..., None] * np.array([0.4, 0.6, 1.0])
    albedo += np.clip(glint + slash + rim, 0.0, 0.92)[..., None] * (hi - albedo)
    stars, _ = _draw_stars(rng, n, 44, 0.55, 1.35, 0.52, tint=(0.90, 0.97, 1.0))
    albedo = np.clip(albedo + stars * 0.42, 0.0, 1.0)

    orm = np.dstack((np.full((n, n), 0.98), np.full((n, n), 0.07), np.full((n, n), 0.22)))
    return albedo, orm, _height_to_normal(0.5 + 0.015 * neb, strength=0.35)


def _make_starlight_glow_tile(base_hex="7cc8f4"):
    """Refined pale-cyan starlight emissive glow (Tile 4: staff star nodes & bracer gem pinpoint cores)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    core = np.exp(-(r / 0.36) ** 2)
    base = _hex(base_hex)
    hi = np.array([0.88, 0.97, 1.00])
    albedo = np.clip(base * (0.82 + 0.18 * core)[..., None] + (hi - base) * (0.48 * core)[..., None], 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    normal = np.dstack((np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))))
    return albedo, orm, normal


# ==============================================================================
# TILE 3 & TILE 11: MASTER ELION PHOTOREALISTIC PORTRAIT (outrider_eyes.gdshader!)
# ==============================================================================
def _paint_elion_portrait(blinked=False):
    """Paint a crisp, dignified, photorealistic 512x512 portrait of #38 Master Elion (SourceCrops/38.jpg!).

    Sub-pixel registered to outrider_eyes.gdshader (arborist=true, cartographer=false):
      - Open eyes & composed resolute mouth (blinked=False): Tile 3 (bottom-right)
      - Closed eyelids & naturally parted speaking mouth (blinked=True): Tile 11 (top-right)
    Exact shader landmark coordinates:
      - Eye centers: |px| = 0.1394, py = -0.0212
      - Mouth seam:  px = 0.0000,   py = +0.2600
    """
    n = TILE
    rng = np.random.default_rng(38038)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    # 1. Warm Sculpted Bronze-Scholar Complexion calibrated for outrider_eyes.gdshader
    base_skin = np.array([198.0, 150.0, 118.0], dtype=np.float64) / 255.0
    img = np.broadcast_to(base_skin, (n, n, 3)).copy()

    # Organic dermal pores & subtle living color mottle (clean, natural, zero blotches!)
    mottle_coarse = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 20.0).astype(np.float64)
    mottle_med = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 6.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle_coarse /= (np.std(mottle_coarse) + 1e-6)
    mottle_med /= (np.std(mottle_med) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    img *= (1.0 + 0.012 * mottle_coarse + 0.009 * mottle_med + 0.011 * pores)[..., None]
    img += (0.007 * mottle_med)[..., None] * np.array([0.80, -0.18, -0.32])

    # 2. Classic 3-Zone Mature Male Scholar Facial Color Temperature
    w_forehead = np.exp(-((py + 0.19) / 0.14) ** 2 - (px / 0.28) ** 2)
    img += w_forehead[..., None] * np.array([0.020, 0.012, -0.006])
    w_cheeks = (
        np.exp(-((ax - 0.155) / 0.110) ** 2 - ((py - 0.095) / 0.095) ** 2)
        + 0.48 * np.exp(-(px / 0.055) ** 2 - ((py - 0.112) / 0.055) ** 2)
    )
    img += w_cheeks[..., None] * np.array([0.036, -0.006, -0.014])
    # Subtle cool mature masculine jaw & chin undertone (gives commanding scholarly gravitas like 38.jpg!)
    w_jaw = np.exp(-((py - 0.340) / 0.120) ** 2 - (px / 0.24) ** 2)
    img += w_jaw[..., None] * np.array([-0.028, -0.018, -0.006])

    # 3. Sculptural Rembrandt Portrait Plane Modeling (aligned to 3D Orbital mesh!)
    face_oval = np.sqrt((px / 0.34) ** 2 + ((py - 0.04) / 0.43) ** 2)
    edge_soft = 1.0 - 0.15 * _smoothstep(0.60, 1.04, face_oval) * (1.0 - _smoothstep(1.16, 1.48, face_oval))
    img *= edge_soft[..., None]

    # Subtle hood-brow top shadow gradient grounding the face naturally under the pointed hood!
    hood_cast = _smoothstep(-0.14, -0.34, py) * 0.16
    img *= (1.0 - hood_cast)[..., None]

    hi_forehead = np.exp(-(px / 0.130) ** 2 - ((py + 0.165) / 0.072) ** 2)
    hi_zygoma = np.exp(-((ax - 0.164) / 0.062) ** 2 - ((py - 0.062) / 0.042) ** 2)
    hi_chin = np.exp(-(px / 0.060) ** 2 - ((py - 0.356) / 0.036) ** 2)
    img += (0.046 * hi_forehead + 0.056 * hi_zygoma + 0.050 * hi_chin)[..., None] * np.array([1.0, 0.91, 0.82])

    # Defined orbital hollows, sculpted cheekbones, focused brow furrow & subtle scholarly expression lines
    socket = np.exp(-((ax - 0.138) / 0.086) ** 2 - ((py + 0.024) / 0.054) ** 2)
    sub_cheek = np.exp(-((ax - 0.210) / 0.056) ** 2 - ((py - 0.195) / 0.085) ** 2)
    glabella = np.exp(-((ax - 0.017) / 0.007) ** 2 - ((py + 0.092) / 0.022) ** 2)
    nasolabial = (
        np.exp(-((ax - (0.062 + 0.40 * np.clip(py - 0.135, 0.0, 0.16))) / 0.014) ** 2)
        * _smoothstep(0.130, 0.168, py) * (1.0 - _smoothstep(0.255, 0.305, py))
    )
    img *= 1.0 - (0.155 * socket + 0.125 * sub_cheek + 0.095 * glabella + 0.090 * nasolabial)[..., None] * np.array([0.80, 1.02, 1.15])

    # 4. Sculpted Aquiline Scholar Nose (py = 0.015..0.155)
    nose_bridge_hi = np.exp(-(px / 0.016) ** 2) * _smoothstep(-0.045, 0.012, py) * (1.0 - _smoothstep(0.098, 0.138, py))
    nose_tip_hi = np.exp(-(px / 0.026) ** 2 - ((py - 0.118) / 0.021) ** 2)
    nose_sides = np.exp(-((ax - 0.036) / 0.017) ** 2) * _smoothstep(-0.030, 0.018, py) * (1.0 - _smoothstep(0.118, 0.156, py))
    nose_under = np.exp(-(px / 0.054) ** 2 - ((py - 0.155) / 0.018) ** 2)
    alar_crease = np.exp(-((ax - 0.056) / 0.010) ** 2 - ((py - 0.134) / 0.020) ** 2)
    alar_hi = np.exp(-((ax - 0.046) / 0.013) ** 2 - ((py - 0.128) / 0.014) ** 2)

    img *= 1.0 - (0.125 * nose_sides + 0.175 * nose_under + 0.125 * alar_crease)[..., None] * np.array([0.80, 1.02, 1.15])
    img += (0.062 * nose_bridge_hi + 0.074 * nose_tip_hi + 0.034 * alar_hi)[..., None] * np.array([1.0, 0.92, 0.85])

    nostril_d = np.sqrt(((ax - 0.025) / 0.014) ** 2 + ((py - 0.148 + 0.18 * (ax - 0.025)) / 0.0080) ** 2)
    nostril = 1.0 - _smoothstep(0.42, 1.18, nostril_d)
    nostril_col = np.array([76.0, 48.0, 38.0]) / 255.0
    img = img * (1.0 - 0.78 * nostril[..., None]) + nostril_col * (0.78 * nostril[..., None])

    # Philtrum
    philtrum = np.exp(-(px / 0.013) ** 2 - ((py - 0.194) / 0.024) ** 2)
    phil_ridge = np.exp(-((ax - 0.020) / 0.008) ** 2 - ((py - 0.198) / 0.022) ** 2)
    img *= 1.0 - 0.085 * philtrum[..., None]
    img += 0.028 * phil_ridge[..., None] * np.array([1.0, 0.91, 0.84])

    # 5. Calm, Intelligent Scholar Eyes (EXACT registration: |px| = 0.1394, py = -0.0212)
    ex = ax - 0.1394
    ey = py + 0.0212
    crease_y = -0.041 + 2.85 * ex * ex
    lid_crease = np.exp(-((ey - crease_y) / 0.0050) ** 2) * (1.0 - _smoothstep(0.052, 0.088, np.abs(ex)))
    img *= 1.0 - 0.16 * lid_crease[..., None] * np.array([0.82, 1.02, 1.14])

    if not blinked:
        u_eye = np.clip(ex / 0.068, -1.0, 1.0)
        tilt = -0.0028 * u_eye
        arch_up = -0.0235 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) + tilt
        arch_lo = +0.0195 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.78) + tilt
        in_x = 1.0 - _smoothstep(0.90, 1.04, np.abs(ex) / 0.068)
        eye_mask = in_x * _smoothstep(arch_up - 0.003, arch_up + 0.003, ey) * (1.0 - _smoothstep(arch_lo - 0.003, arch_lo + 0.003, ey))

        sclera = np.broadcast_to(np.array([224.0, 214.0, 206.0]) / 255.0, (n, n, 3)).copy()
        sclera *= (1.0 - 0.28 * _smoothstep(0.35, 1.0, np.abs(u_eye)))[..., None]
        # Subtle upper-lid shadow cast across top of sclera
        sclera *= (1.0 - 0.22 * np.exp(-((ey - arch_up) / 0.009) ** 2))[..., None]

        r_iris = np.sqrt(ex * ex + ey * ey)
        ang_iris = np.arctan2(ey, ex)
        # Calm slate-amber intelligent scholar irises (shader adds warm inner spokes + catchlight!)
        iris_base = np.array([76.0, 72.0, 68.0]) / 255.0
        iris_ring = np.array([34.0, 32.0, 34.0]) / 255.0
        limbal = _smoothstep(0.021, 0.029, r_iris)
        iris_col = iris_base * (1.0 - 0.65 * limbal[..., None]) + iris_ring * (0.65 * limbal[..., None])
        iris_col *= (0.90 + 0.14 * np.cos(24.0 * ang_iris))[..., None]
        pupil = 1.0 - _smoothstep(0.010, 0.014, r_iris)
        iris_col = iris_col * (1.0 - 0.90 * pupil[..., None]) + (np.array([10.0, 10.0, 12.0]) / 255.0) * (0.90 * pupil[..., None])
        iris_mask = 1.0 - _smoothstep(0.0275, 0.0315, r_iris)

        eye_rgb = sclera * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]
        img = img * (1.0 - eye_mask[..., None]) + eye_rgb * eye_mask[..., None]

        upper_lash = in_x * np.exp(-((ey - (arch_up - 0.0012)) / 0.0040) ** 2)
        lower_lash = in_x * np.exp(-((ey - (arch_lo + 0.0014)) / 0.0028) ** 2) * 0.45
        lash_col = np.array([42.0, 35.0, 30.0]) / 255.0
        img = img * (1.0 - 0.80 * upper_lash[..., None]) + lash_col * (0.80 * upper_lash[..., None])
        img = img * (1.0 - 0.45 * lower_lash[..., None]) + lash_col * (0.45 * lower_lash[..., None])
    else:
        # Closed dignified eyelids
        u_eye = np.clip(ex / 0.068, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.90, 1.04, np.abs(ex) / 0.068)
        closed_y = 0.0085 - 0.0060 * u_eye * u_eye
        closed_lash = in_x * np.exp(-((ey - closed_y) / 0.0036) ** 2)
        lid_dome = in_x * np.exp(-((ey + 0.008) / 0.020) ** 2)
        img = np.clip(img + 0.022 * lid_dome[..., None] * np.array([1.0, 0.92, 0.86]), 0.0, 1.0)
        img = img * (1.0 - 0.80 * closed_lash[..., None]) + (np.array([44.0, 36.0, 30.0]) / 255.0) * (0.80 * closed_lash[..., None])

    # 6. Dignified, Bold Focused Scholar Eyebrows (slightly lower & stronger like SourceCrops/38.jpg!)
    brow_mask = np.zeros((n, n), dtype=np.float64)
    br_rng = np.random.default_rng(38088)
    for sign in (-1.0, 1.0):
        for k_h in range(135):
            t_b = k_h / 134.0
            bx0 = sign * (0.048 + 0.162 * t_b)
            # Stern, focused masculine scholar brow sitting cleanly over the spectacle rim!
            by0 = -0.062 - 0.020 * sin(pi * (t_b ** 0.85)) + 0.012 * (t_b ** 2.1) + br_rng.uniform(-0.0055, 0.0055)
            dx_h = sign * br_rng.uniform(0.012, 0.020)
            dy_h = br_rng.uniform(-0.008, 0.004) + 0.008 * t_b
            x0, y0 = round((0.5 + bx0) * n), round((0.5 + by0) * n)
            x1, y1 = round((0.5 + bx0 + dx_h) * n), round((0.5 + by0 + dy_h) * n)
            alpha_h = 0.46 * (0.48 + 0.52 * sin(pi * t_b) ** 0.55)
            cv2.line(brow_mask, (x0, y0), (x1, y1), alpha_h, 2, lineType=cv2.LINE_AA)
    brow_mask = cv2.GaussianBlur(brow_mask.astype(np.float32), (3, 3), 0.7).astype(np.float64)
    brow_mask = np.clip(brow_mask, 0.0, 0.92)
    brow_col = np.array([56.0, 44.0, 34.0]) / 255.0
    img = img * (1.0 - brow_mask[..., None]) + brow_col * brow_mask[..., None]

    # 7. Composed Resolute Scholar Lips (py = +0.2600; naturally parted when blinked=True for speaking!)
    u_lip = np.clip(px / 0.094, -1.0, 1.0)
    in_lip = 1.0 - _smoothstep(0.84, 1.02, np.abs(px) / 0.094)
    cupid = -0.0045 * np.cos(pi * np.clip(ax / 0.036, 0.0, 1.0)) * (1.0 - _smoothstep(0.025, 0.060, ax))
    up_edge = 0.236 + 0.016 * (u_lip ** 2) + cupid
    lo_edge = 0.292 - 0.024 * (u_lip ** 2)
    if blinked:
        up_edge -= 0.008 * (1.0 - u_lip * u_lip)
        lo_edge += 0.014 * (1.0 - u_lip * u_lip)

    lip_mask = in_lip * _smoothstep(up_edge - 0.005, up_edge + 0.005, py) * (1.0 - _smoothstep(lo_edge - 0.006, lo_edge + 0.006, py))
    lip_col_up = np.array([154.0, 102.0, 88.0]) / 255.0
    lip_col_lo = np.array([172.0, 118.0, 102.0]) / 255.0
    lo_w = _smoothstep(0.255, 0.268, py)
    lip_rgb = lip_col_up * (1.0 - lo_w[..., None]) + lip_col_lo * lo_w[..., None]
    # Subtle natural specular highlight on lower lip
    lo_hi = in_lip * np.exp(-((px / 0.048) ** 2 + ((py - (0.278 if not blinked else 0.289)) / 0.010) ** 2))
    lip_rgb = np.clip(lip_rgb + 0.065 * lo_hi[..., None], 0.0, 1.0)
    img = img * (1.0 - 0.78 * lip_mask[..., None]) + lip_rgb * (0.78 * lip_mask[..., None])

    if not blinked:
        seam_y = 0.260 + 0.005 * (u_lip ** 2)
        seam = in_lip * np.exp(-((py - seam_y) / 0.0034) ** 2)
        corner_sh = np.exp(-(((ax - 0.094) / 0.014) ** 2 + ((py - 0.264) / 0.010) ** 2))
        img *= 1.0 - (0.48 * seam + 0.16 * corner_sh)[..., None]
    else:
        # Naturally parted speaking mouth cavity & subtle upper teeth edge
        up_in = 0.246 + 0.011 * (u_lip ** 2)
        lo_in = 0.282 - 0.022 * (u_lip ** 2)
        cav = in_lip * _smoothstep(up_in - 0.003, up_in + 0.003, py) * (1.0 - _smoothstep(lo_in - 0.003, lo_in + 0.003, py))
        cav = cv2.GaussianBlur(cav.astype(np.float32), (5, 5), 0.9).astype(np.float64)
        cav_col = np.array([50.0, 26.0, 24.0]) / 255.0
        teeth = cav * (1.0 - _smoothstep(0.256, 0.265, py)) * (1.0 - _smoothstep(0.48, 0.72, np.abs(u_lip)))
        teeth_col = np.array([196.0, 186.0, 174.0]) / 255.0
        img = img * (1.0 - cav[..., None]) + cav_col * cav[..., None]
        img = img * (1.0 - 0.65 * teeth[..., None]) + teeth_col * (0.65 * teeth[..., None])

    # Chin cleft shadow below lower lip
    mentolabial = np.exp(-(px / 0.056) ** 2 - ((py - 0.318) / 0.015) ** 2)
    img *= 1.0 - 0.11 * mentolabial[..., None]

    # Calibrated warm shadow skin in bottom-left UV corner for pole caps / hidden rear vertices
    corner_m = (1.0 - _smoothstep(-0.37, -0.31, px)) * _smoothstep(0.31, 0.37, py)
    neck_skin = np.clip(base_skin * np.array([0.84, 0.80, 0.78]), 0.0, 1.0)
    img = img * (1.0 - corner_m[..., None]) + neck_skin * corner_m[..., None]

    # Skin micro-relief normal & ORM
    img_lum = _luma(img)
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.0, -0.16, 0.16)
    lip_sheen = np.exp(-(px / 0.085) ** 2 - ((py - 0.264) / 0.030) ** 2)
    skin_height = 0.5 + 0.058 * highpass + 0.022 * pores
    skin_ao = np.clip(0.97 - 0.05 * socket - 0.05 * nose_under, 0.84, 1.0)
    skin_rough = np.clip(0.52 + 0.045 * pores - 0.05 * (hi_forehead + nose_tip_hi) - 0.08 * lip_sheen, 0.36, 0.68)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)
    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.45)


def _tile_lookdev_clarity(albedo, sharp_amt=0.18, contrast=1.04):
    """Per-tile periodic unsharp-mask & micro-contrast pass (zero tile-boundary bleeding!)."""
    blurred = _periodic_blur(albedo, sigma=1.15)
    sharpened = albedo + sharp_amt * (albedo - blurred)
    mean_v = float(np.mean(sharpened))
    out = mean_v + contrast * (sharpened - mean_v)
    return np.clip(out, 0.0, 1.0)


def _gimp_lookdev_pass(path_albedo):
    """GIMP 3.2 GEGL tactile micro-clarity look-dev pass on the assembled albedo atlas."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False
    tmp_out = path_albedo.with_name(path_albedo.stem + "_gimp_tmp.png")
    p_in = str(path_albedo.resolve()).replace("\\", "/")
    p_out = str(tmp_out.resolve()).replace("\\", "/")
    clean_env = os.environ.copy()
    if "PATH" in clean_env:
        clean_env["PATH"] = os.pathsep.join(
            p for p in clean_env["PATH"].split(os.pathsep) if "sunday-render" not in p.lower()
        )
    py_script = (
        "import gi\n"
        "gi.require_version('Gimp', '3.0')\n"
        "from gi.repository import Gimp, Gio\n"
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}'))\n"
        "drw = img.get_layers()[0]\n"
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'tactile')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.10)\n"
        "c1.set_property('scale', 0.16)\n"
        "c1.set_property('threshold', 0.01)\n"
        "drw.merge_filter(f1)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}'))\n"
        "img.delete()\n"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            env=clean_env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=90,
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
                print("GIMP_LOOKDEV_OK gegl:unsharp-mask applied cleanly (2048x1536 RGB)", flush=True)
                return True
        print("GIMP_LOOKDEV fallback:", (res.stderr or res.stdout)[-240:], flush=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV exception fallback: {exc}", flush=True)
    finally:
        tmp_out.unlink(missing_ok=True)
    return False


def main():
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    tiles = {}
    # Row 2 (bottom in PNG -> V=0..1/3 in Blender): tiles 0..3
    tiles[0] = _make_starry_wool_tile(3800, base_hex="31294e", hi_hex="463a6e", star_count=125, star_intensity=0.46, rough_base=0.86, norm_strength=2.3, constellation_lines=True)
    tiles[1] = _make_starchart_brocade_tile(3801, base_hex="372e5c", hi_hex="4c3f78", gold_hex="cca662")
    tiles[2] = _make_brass_tile(3802, base_hex="cca866")
    tiles[3] = _paint_elion_portrait(blinked=False)

    # Row 1 (middle in PNG -> V=1/3..2/3 in Blender): tiles 4..7
    tiles[4] = _make_starlight_glow_tile(base_hex="7cc8f4")
    tiles[5] = _make_obsidian_titanium_tile(3805, base_hex="38364a")
    tiles[6] = _make_scholar_hair_tile(3806, base_hex="9e8c72")
    tiles[7] = _make_leather_tile(3807, base_hex="5d3f2c")

    # Row 0 (top in PNG -> V=2/3..1 in Blender): tiles 8..11
    tiles[8] = _make_parchment_tile(3808, base_hex="d2c3a0")
    tiles[9] = _make_celestial_orb_tile(3809)
    tiles[10] = _make_starry_wool_tile(3810, base_hex="1c1730", hi_hex="2a2246", star_count=110, star_intensity=0.42, rough_base=0.88, norm_strength=2.0, constellation_lines=False)
    tiles[11] = _paint_elion_portrait(blinked=True)

    # Per-tile micro-clarity look-dev on non-portrait fabric/metal/leather tiles (zero seam bleeding!)
    for tid in (0, 1, 2, 5, 6, 7, 8, 10):
        a, o, nrm = tiles[tid]
        tiles[tid] = (_tile_lookdev_clarity(a, sharp_amt=0.16, contrast=1.04), o, nrm)

    atlas_a = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)
    atlas_o = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)
    atlas_n = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)

    for idx in range(12):
        col = idx % 4
        row = 2 - (idx // 4)  # Tile 0..3 -> row 2 (bottom PNG); Tile 8..11 -> row 0 (top PNG)
        r0, r1 = row * TILE, (row + 1) * TILE
        c0, c1 = col * TILE, (col + 1) * TILE
        atlas_a[r0:r1, c0:c1] = tiles[idx][0]
        atlas_o[r0:r1, c0:c1] = tiles[idx][1]
        atlas_n[r0:r1, c0:c1] = tiles[idx][2]

    def _save(arr, path):
        im = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")
        im.save(path, format="PNG", optimize=True)
        print(f"WROTE {path.name} ({im.size[0]}x{im.size[1]})", flush=True)

    p_albedo = TEX_DIR / "v38_albedo.png"
    p_normal = TEX_DIR / "v38_normal.png"
    p_orm = TEX_DIR / "v38_orm.png"

    _save(atlas_a, p_albedo)
    _save(atlas_n, p_normal)
    _save(atlas_o, p_orm)

    _gimp_lookdev_pass(p_albedo)


if __name__ == "__main__":
    main()
