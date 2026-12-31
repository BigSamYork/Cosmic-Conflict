"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #46 Elder Sylan.

Team 1 — Atelier Solaris (Elena Vance)
"Sylan's long whiskers feel the vibration of an approaching train."

Blends all 4 genuine Nano Banana Pro seamless PBR swatches:
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png
plus fine organic dusty-lavender/rose-ochre alien sage skin pores & vertical neck sinew micro-relief
(Tiles 3 & 11), raised gold geometric chevron & diamond desert-sage robe embroidery (Tile 8),
luminous glossy sky-aqua vibrational crystal & iris dome (Tile 9), sky-aqua resonance emissive glow
(Tile 4), OpenGL tangent-space normal maps, physically calibrated ORM (AO/Roughness/Metallic),
and a GIMP 3.2 GEGL tactile look-dev pass!

Generates:
    tools/sunday/textures/v46_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v46_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v46_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender UV V=1..0):
    Row 0 (top):    tiles  8 (gold geometric embroidered brocade), 9 (sky-aqua vibrational crystal), 10 (deep espresso-umber lining), 11 (warm mauve-ochre alien ridge/whisker skin)
    Row 1 (middle): tiles  4 (sky-aqua vibrational emissive glow), 5 (patinated dark bronze/pewter),  6 (warm umber inner robe wool),  7 (distressed saddle leather)
    Row 2 (bottom): tiles  0 (cream-parchment desert sage wool),   1 (ochre-sienna mantle wool),      2 (hammered antique sage brass), 3 (dusty lavender-rose alien sage skin)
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


# ==============================================================================
# TILES 0, 1, 6, 10: WOVEN DESERT-SAGE ROBE WOOLS (pbr_wool_twill.png)
# ==============================================================================
def _make_sage_wool_tile(
    seed,
    base_hex,
    hi_hex,
    dust_hex="c4a984",
    dust_amt=0.06,
    rough_base=0.86,
    norm_strength=2.5,
    tile_repeat=1,
):
    """Tactile woven desert-sage wool/linen grounded in Nano Banana Pro pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.95, tile_repeat=tile_repeat, crop_margin=10
    )

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    slub = np.sin(2.0 * pi * (np.mgrid[0:n, 0:n][0] / float(n) * 34.0 + 0.15 * macro)) * 0.14

    base = _hex(base_hex)
    hi = _hex(hi_hex)
    dust = _hex(dust_hex)
    # Extract purely fine & medium weave luminance from swatch so zero macro patch tiling occurs on wide capes!
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    med_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    weave_mod = 1.0 + 0.048 * fine_z + 0.022 * med_z

    sheen = np.clip(0.18 * (macro + 0.5) + 0.09 * (med + 0.5), 0.0, 0.30)
    albedo = (base * (1.0 - sheen[..., None]) + hi[None, None, :] * sheen[..., None]) * weave_mod[..., None]
    albedo *= (0.985 + 0.036 * macro + 0.014 * slub)[..., None]

    # Subtle sunlit desert-sand weathering in weave valleys
    wear = np.clip(-0.35 * macro + 0.20 * med, 0.0, 1.0) * dust_amt
    albedo = np.clip(albedo * (1.0 - wear[..., None]) + dust * wear[..., None], 0.0, 1.0)

    ao = np.clip(0.955 + 0.028 * fine_z + 0.022 * macro, 0.78, 1.0)
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.032 * fine_z + 0.036 * macro + 0.020 * med_z, 0.70, 0.96)
    metal = np.full((n, n), 0.012, dtype=np.float64)
    height = 0.50 + 0.105 * fine_z + 0.048 * med_z + 0.032 * macro + 0.018 * slub
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


# ==============================================================================
# TILE 8: EMBROIDERED CREAM-PARCHMENT & GOLD GEOMETRIC SAGE BROCADE (46.jpg!)
# ==============================================================================
def _make_sage_brocade_tile(seed, base_hex="d8c7a0", hi_hex="e4d6b4", gold_hex="b88d48", ochre_hex="8a623a"):
    """Cream-parchment desert-sage woven stole & hem trim with raised gold geometric chevrons & diamonds!"""
    albedo, orm, _ = _make_sage_wool_tile(
        seed, base_hex=base_hex, hi_hex=hi_hex, dust_hex="ccb890",
        dust_amt=0.05, rough_base=0.84, norm_strength=2.3, tile_repeat=2
    )
    n = TILE
    _, sw_norm, _, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.85, tile_repeat=2, crop_margin=10
    )
    brass_rgb, brass_norm, _, _ = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.80, tile_repeat=1, crop_margin=8
    )
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)

    # Geometric chevron, diamond, and harmonic wave-node sage embroidery (EXACT 46.jpg stole & hem motifs!)
    emb_gold = np.zeros((n, n), dtype=np.float64)
    emb_ochre = np.zeros((n, n), dtype=np.float64)

    # 1. Nested V-chevron geometric lattice tiling seamlessly across U & V
    step_y = 64
    for y0 in range(-step_y, n + step_y, step_y):
        pts_a = [(0, y0), (n // 4, y0 + 36), (n // 2, y0), (3 * n // 4, y0 + 36), (n, y0)]
        pts_b = [(0, y0 + 18), (n // 4, y0 + 54), (n // 2, y0 + 18), (3 * n // 4, y0 + 54), (n, y0 + 18)]
        for p, q in zip(pts_a[:-1], pts_a[1:]):
            cv2.line(emb_gold, p, q, 0.88, 3, lineType=cv2.LINE_AA)
        for p, q in zip(pts_b[:-1], pts_b[1:]):
            cv2.line(emb_ochre, p, q, 0.72, 2, lineType=cv2.LINE_AA)

    # 2. Sacred desert-sage diamond medallions & acoustic tuning dots at lattice centers
    centers = [
        (n // 4, n // 4), (3 * n // 4, n // 4),
        (n // 4, 3 * n // 4), (3 * n // 4, 3 * n // 4),
        (n // 2, n // 2), (0, 0), (n, 0), (0, n), (n, n),
        (n // 2, 0), (n // 2, n), (0, n // 2), (n, n // 2),
    ]
    for cx, cy in centers:
        d1 = np.array([[cx, cy - 30], [cx + 24, cy], [cx, cy + 30], [cx - 24, cy]], dtype=np.int32)
        d2 = np.array([[cx, cy - 16], [cx + 13, cy], [cx, cy + 16], [cx - 13, cy]], dtype=np.int32)
        cv2.polylines(emb_gold, [d1], True, 0.92, 2, lineType=cv2.LINE_AA)
        cv2.polylines(emb_ochre, [d2], True, 0.78, 2, lineType=cv2.LINE_AA)
        cv2.circle(emb_gold, (cx, cy), 4, 0.96, -1, lineType=cv2.LINE_AA)

    # 3. Crisp parallel woven gold border rails so stole edges & robe hems read cleanly at distance
    for rx in (18, 32, n - 32, n - 18):
        cv2.line(emb_ochre, (rx, 0), (rx, n), 0.52, 2, lineType=cv2.LINE_AA)
    for ry in (18, 32, n - 32, n - 18):
        cv2.line(emb_gold, (0, ry), (n, ry), 0.56, 2, lineType=cv2.LINE_AA)

    emb_gold = np.clip(cv2.GaussianBlur(emb_gold.astype(np.float32), (3, 3), 0.55).astype(np.float64), 0.0, 1.0)
    emb_ochre = np.clip(cv2.GaussianBlur(emb_ochre.astype(np.float32), (3, 3), 0.55).astype(np.float64), 0.0, 1.0)

    y, x = np.mgrid[0:n, 0:n] / float(n)
    stitch = 0.86 + 0.14 * np.sin(2.0 * pi * (x * 164.0 + y * 164.0))

    gold_base = _hex(gold_hex)
    ochre_base = _hex(ochre_hex)
    br_mean = np.maximum(np.mean(brass_rgb, axis=(0, 1)), 0.08)
    gold_tex = np.clip(brass_rgb * (gold_base / br_mean)[None, None, :] * stitch[..., None], 0.0, 1.0)

    albedo = np.clip(albedo * (1.0 - 0.68 * emb_ochre[..., None]) + ochre_base * (0.68 * emb_ochre[..., None]), 0.0, 1.0)
    albedo = np.clip(albedo * (1.0 - 0.84 * emb_gold[..., None]) + gold_tex * (0.84 * emb_gold[..., None]), 0.0, 1.0)

    emb_all = np.clip(emb_gold + 0.6 * emb_ochre, 0.0, 1.0)
    halo = np.clip(cv2.GaussianBlur(emb_all.astype(np.float32), (7, 7), 1.6) - emb_all, 0.0, 1.0)
    ao = np.clip(orm[..., 0] + 0.02 * emb_gold - 0.07 * halo, 0.70, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.56 * emb_gold) + 0.34 * emb_gold, 0.26, 0.94)
    metal = np.clip(orm[..., 2] * (1.0 - emb_gold) + 0.68 * emb_gold, 0.01, 0.76)

    height = (
        0.50 + 0.085 * fine_z + 0.042 * np.clip(sw_norm, -2.0, 2.0)
        + 0.22 * emb_gold + 0.11 * emb_ochre
        + 0.03 * emb_gold * np.clip(brass_norm, -1.5, 1.5)
    )
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


# ==============================================================================
# TILE 2: HAMMERED ANTIQUE SAGE BRASS (pbr_hammered_brass.png)
# ==============================================================================
def _make_brass_tile(seed, base_hex="cca258"):
    """Hand-hammered burnished antique sage brass grounded in Nano Banana pbr_hammered_brass.png."""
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
    patina = np.clip(-0.34 * dimple - 0.24 * macro, 0.0, 0.50)
    patina_col = _hex("5e482c")

    albedo = np.clip(tinted * (0.98 + 0.05 * macro + 0.04 * dimple)[..., None], 0.0, 1.0)
    albedo = np.clip(albedo * (1.0 - 0.30 * patina[..., None]) + patina_col * (0.30 * patina[..., None]), 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * np.clip(sw_norm, -2.0, 2.0) - 0.10 * patina, 0.72, 1.0)
    rough = np.clip(0.27 + 0.14 * patina - 0.03 * dimple + 0.02 * fine_z, 0.16, 0.50)
    metal = np.clip(0.88 - 0.10 * patina, 0.70, 0.96)
    height = 0.52 + 0.088 * dimple + 0.042 * fine_z + 0.03 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


# ==============================================================================
# TILE 5: CARVED PATINATED BRONZE & ANTIQUE PEWTER (pbr_brushed_titanium + brass)
# ==============================================================================
def _make_patinated_bronze_tile(seed, base_hex="5a4b40"):
    """Carved dark patinated bronze & pewter alloy blending brushed_titanium + hammered_brass."""
    rng = np.random.default_rng(seed)
    n = TILE
    ti_rgb, ti_norm, ti_med, ti_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.82, tile_repeat=1, crop_margin=8
    )
    br_rgb, br_norm, br_med, _ = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.82, tile_repeat=1, crop_margin=8
    )
    macro = _tile_noise(rng, n, (2, 4, 8))
    mix_sw = 0.62 * ti_rgb + 0.38 * br_rgb
    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(mix_sw, axis=(0, 1)), 0.08)
    tinted = np.clip(mix_sw * (base / sw_mean)[None, None, :], 0.0, 1.0)

    med_z = np.clip((0.6 * ti_med + 0.4 * br_med) / (np.std(ti_med) + 1e-6), -2.4, 2.4)
    fine_z = np.clip(ti_fine / (np.std(ti_fine) + 1e-6), -2.4, 2.4)
    verdigris = np.clip(-0.35 * macro - 0.25 * med_z, 0.0, 0.38)
    verd_col = _hex("445c58")

    albedo = np.clip(tinted * (0.98 + 0.05 * macro + 0.03 * med_z)[..., None], 0.0, 1.0)
    albedo = np.clip(albedo * (1.0 - 0.22 * verdigris[..., None]) + verd_col * (0.22 * verdigris[..., None]), 0.0, 1.0)
    ao = np.clip(0.94 + 0.035 * np.clip(0.6 * ti_norm + 0.4 * br_norm, -2.0, 2.0), 0.74, 1.0)
    rough = np.clip(0.36 + 0.14 * verdigris - 0.03 * med_z + 0.02 * fine_z, 0.22, 0.58)
    metal = np.clip(0.80 - 0.22 * verdigris, 0.52, 0.88)
    height = 0.50 + 0.072 * med_z + 0.048 * fine_z + 0.025 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


# ==============================================================================
# TILE 7: DISTRESSED SADDLE-UMBER LEATHER (pbr_saddle_leather.png)
# ==============================================================================
def _make_leather_tile(seed, base_hex="5a3c28"):
    """Distressed saddle-umber leather grounded in Nano Banana Pro pbr_saddle_leather.png."""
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
    burnish = np.clip(0.26 * med_z + 0.22 * macro + 0.14, 0.0, 0.36)

    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] + burnish[..., None] * np.array([0.052, 0.032, 0.016]),
        0.0, 1.0,
    )
    ao = np.clip(0.92 + 0.05 * np.clip(sw_norm, -2.0, 2.0), 0.68, 1.0)
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.58 - 0.14 * burnish - 0.03 * fine_z + 0.05 * macro, 0.34, 0.82)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.52 + 0.11 * fine_z + 0.08 * med_z + 0.03 * macro
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


# ==============================================================================
# TILES 3 & 11: ANCIENT ALIEN SAGE SKIN (DUSTY LAVENDER-ROSE / WARM PARCHMENT!)
# ==============================================================================
def _make_alien_sage_skin_tile(seed, base_hex="b898a2", warm_hex="c8a8a2", shade_hex="8a6b78", ridge_strength=0.6):
    """Organic ancient alien sage skin matching SourceCrops/46.jpg:
    pale dusty lavender-rose shifting gently into warm rose-ochre highlights, with ultra-fine
    dermal pores and soft organic living subsurface mottle (ZERO artificial stripe artifacts!).
    """
    rng = np.random.default_rng(seed)
    n = TILE

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 26))
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.78).astype(np.float64)
    pores /= (np.std(pores) + 1e-6)
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (17, 17), 4.5).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)

    base = _hex(base_hex)
    warm = _hex(warm_hex)
    shade = _hex(shade_hex)

    # Soft organic subsurface tone shift between pale dusty lavender-rose and warm rose-parchment
    warm_w = np.clip(0.30 + 0.16 * macro + 0.10 * mottle, 0.0, 0.54)
    albedo = base * (1.0 - warm_w[..., None]) + warm * warm_w[..., None]
    crevice = np.clip(-0.18 * med - 0.12 * mottle, 0.0, 0.34) * ridge_strength
    albedo = albedo * (1.0 - 0.24 * crevice[..., None]) + shade * (0.24 * crevice[..., None])
    albedo *= (0.99 + 0.022 * macro + 0.014 * med + 0.011 * pores)[..., None]

    ao = np.clip(0.97 - 0.05 * crevice + 0.02 * macro, 0.84, 1.0)
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.48 + 0.05 * pores + 0.03 * crevice - 0.03 * macro, 0.36, 0.64)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.50 + 0.044 * pores + 0.030 * med + 0.020 * mottle
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.55)


# ==============================================================================
# TILE 9 & TILE 4: SKY-AQUA VIBRATIONAL RESONANCE CRYSTAL & LUMINOUS EMISSIVE GLOW
# ==============================================================================
def _make_aqua_crystal_tile(seed):
    """Crisp glossy sky-aqua vibrational crystal orb & serene luminous sage iris dome (Tile 9)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    neb = _tile_noise(rng, n, (2, 4, 8))

    deep = _hex("1a586e")
    mid = _hex("48c4da")
    hi = _hex("e6fdff")

    core = np.exp(-(r / 0.38) ** 2)
    glint = np.exp(-((x - 0.35) / 0.085) ** 2 - ((y - 0.32) / 0.068) ** 2) * 0.82
    slash = np.exp(-(((x - 0.5) * 0.72 + (y - 0.5) * 0.72 + 0.09) / 0.055) ** 2) * np.exp(-(r / 0.38) ** 2) * 0.28
    rim = np.exp(-((r - 0.42) / 0.048) ** 2) * 0.30

    albedo = deep * (1.0 - core[..., None]) + mid * core[..., None]
    albedo += (0.06 * neb)[..., None] * np.array([0.42, 0.88, 1.0])
    albedo += np.clip(glint + slash + rim, 0.0, 0.94)[..., None] * (hi - albedo)
    albedo = np.clip(albedo, 0.0, 1.0)

    orm = np.dstack((np.full((n, n), 0.98), np.full((n, n), 0.07), np.full((n, n), 0.16)))
    return albedo, orm, _height_to_normal(0.5 + 0.015 * neb, strength=0.35)


def _make_aqua_glow_tile(base_hex="6ce8f4"):
    """Radiant calm sky-aqua vibrational emissive glow (Tile 4: staff core, eye shimmer, chime nodes)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    core = np.exp(-(r / 0.36) ** 2)
    base = _hex(base_hex)
    hi = np.array([0.88, 0.99, 1.00])
    albedo = np.clip(base * (0.82 + 0.18 * core)[..., None] + (hi - base) * (0.50 * core)[..., None], 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    normal = np.dstack((np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))))
    return albedo, orm, normal


def _tile_lookdev_clarity(albedo, sharp_amt=0.16, contrast=1.04):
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
    tiles[0] = _make_sage_wool_tile(4600, base_hex="d8c7a4", hi_hex="e4d6b8", dust_hex="bda680", dust_amt=0.06, rough_base=0.86, norm_strength=2.5)
    tiles[1] = _make_sage_wool_tile(4601, base_hex="9e744a", hi_hex="b4895c", dust_hex="c8ad86", dust_amt=0.08, rough_base=0.86, norm_strength=2.6)
    tiles[2] = _make_brass_tile(4602, base_hex="cca258")
    tiles[3] = _make_alien_sage_skin_tile(4603, base_hex="b898a2", warm_hex="c8a8a2", shade_hex="846470", ridge_strength=0.95)

    # Row 1 (middle in PNG -> V=1/3..2/3 in Blender): tiles 4..7
    tiles[4] = _make_aqua_glow_tile(base_hex="6ce8f4")
    tiles[5] = _make_patinated_bronze_tile(4605, base_hex="5a4b40")
    tiles[6] = _make_sage_wool_tile(4606, base_hex="6c4e38", hi_hex="826046", dust_hex="9e8264", dust_amt=0.06, rough_base=0.88, norm_strength=2.4)
    tiles[7] = _make_leather_tile(4607, base_hex="5a3c28")

    # Row 0 (top in PNG -> V=2/3..1 in Blender): tiles 8..11
    tiles[8] = _make_sage_brocade_tile(4608, base_hex="d8c7a0", hi_hex="e4d6b4", gold_hex="b88d48", ochre_hex="8a623a")
    tiles[9] = _make_aqua_crystal_tile(4609)
    tiles[10] = _make_sage_wool_tile(4610, base_hex="32241c", hi_hex="443228", dust_hex="5a4638", dust_amt=0.04, rough_base=0.90, norm_strength=2.1)
    tiles[11] = _make_alien_sage_skin_tile(4611, base_hex="a07e8a", warm_hex="b4929a", shade_hex="745662", ridge_strength=0.75)

    for tid in (0, 1, 2, 3, 5, 6, 7, 8, 10, 11):
        a, o, nrm = tiles[tid]
        tiles[tid] = (_tile_lookdev_clarity(a, sharp_amt=0.15, contrast=1.04), o, nrm)

    atlas_a = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)
    atlas_o = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)
    atlas_n = np.zeros((TILE * 3, TILE * 4, 3), dtype=np.float64)

    for idx in range(12):
        col = idx % 4
        row = 2 - (idx // 4)
        r0, r1 = row * TILE, (row + 1) * TILE
        c0, c1 = col * TILE, (col + 1) * TILE
        atlas_a[r0:r1, c0:c1] = tiles[idx][0]
        atlas_o[r0:r1, c0:c1] = tiles[idx][1]
        atlas_n[r0:r1, c0:c1] = tiles[idx][2]

    def _save(arr, path):
        im = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")
        im.save(path, format="PNG", optimize=True)
        print(f"WROTE {path.name} ({im.size[0]}x{im.size[1]})", flush=True)

    p_albedo = TEX_DIR / "v46_albedo.png"
    p_normal = TEX_DIR / "v46_normal.png"
    p_orm = TEX_DIR / "v46_orm.png"

    _save(atlas_a, p_albedo)
    _save(atlas_n, p_normal)
    _save(atlas_o, p_orm)

    _gimp_lookdev_pass(p_albedo)


if __name__ == "__main__":
    main()
