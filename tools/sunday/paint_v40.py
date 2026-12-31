"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #40 Pilgrim Corvus.

Team 1 — Atelier Solaris (Elena Vance)
"Corvus takes the slow boat to hear the stories of those working the crossing."

Blends all 4 genuine Nano Banana Pro seamless PBR swatches:
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png
plus engraved patinated hammered-bronze pilgrim mask relief (Tile 3),
celestial astral-rune embroidered midnight-indigo weave (Tile 11),
subdued non-glare smoked amber-gold optical eyewear glazing (Tile 9),
OpenGL tangent-space normal maps, physically calibrated ORM (AO / Roughness / Metallic) maps,
and a GIMP 3.2 GEGL look-dev pass.

Generates:
    tools/sunday/textures/v40_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v40_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v40_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender UV V=1..0):
    Row 0 (top):    tiles  8 (weathered oatmeal linen),   9 (dimmed amber optical glass), 10 (void-midnight lining),    11 (celestial rune-embroidered indigo)
    Row 1 (middle): tiles  4 (subdued warm ember glint),  5 (oxidized silver-pewter),      6 (charcoal-umber cloth/sole), 7 (distressed saddle leather)
    Row 2 (bottom): tiles  0 (midnight-indigo wool),      1 (dusty-plum expedition coat),  2 (hammered antique brass),    3 (patinated engraved bronze mask)
"""
from math import cos, pi, sin
import os
from pathlib import Path
import shutil
import subprocess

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


def _load_nano_swatch(name, flatten_strength=0.82, tile_repeat=1, crop_margin=0):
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


def _make_twill_tile(
    seed,
    base_hex,
    shadow_hex,
    rough_base=0.88,
    dust_strength=0.14,
    norm_strength=2.5,
    contrast=0.76,
    tile_repeat=2,
    dust_tint=(0.14, 0.125, 0.105),
    quilt_grid=False,
):
    """Weathered frontier pilgrim wool-twill / quilted expedition cloth grounded in Nano Banana pbr_wool_twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.84, tile_repeat=tile_repeat, crop_margin=8
    )

    macro_syn = _tile_noise(rng, n, (2, 4, 6))
    med_syn = _tile_noise(rng, n, (8, 16, 26))

    c_base = _hex(base_hex)
    c_sh = _hex(shadow_hex)
    blend = np.clip(0.52 + 0.16 * (sw_med / (np.std(sw_med) + 1e-6)) * 0.45 + 0.22 * macro_syn, 0.0, 1.0)
    mixed = c_sh * (1.0 - blend[..., None]) + c_base * blend[..., None]

    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    weave_tone = 1.0 + 0.075 * contrast * fine_z + 0.048 * macro_syn
    dust = np.clip(-0.34 * macro_syn + 0.15 * np.clip(-fine_z, 0.0, 2.0) + 0.12 * med_syn, 0.0, 0.44) * dust_strength
    ao = np.clip(0.95 + 0.032 * np.clip(sw_norm, -2.0, 2.0) + 0.028 * macro_syn, 0.76, 1.0)

    height = 0.50 + 0.090 * fine_z + 0.044 * np.clip(sw_norm, -2.0, 2.0) + 0.038 * macro_syn
    if quilt_grid:
        y, x = np.mgrid[0:n, 0:n] / float(n)
        seam_a = np.exp(-((np.sin(2.0 * pi * (x * 6.0 + y * 6.0))) / 0.085) ** 2)
        seam_b = np.exp(-((np.sin(2.0 * pi * (x * 6.0 - y * 6.0))) / 0.085) ** 2)
        q_seam = np.clip(seam_a + seam_b, 0.0, 1.0)
        q_puff = np.abs(np.sin(2.0 * pi * (x * 3.0 + y * 3.0))) * np.abs(np.sin(2.0 * pi * (x * 3.0 - y * 3.0)))
        height += 0.055 * q_puff - 0.085 * q_seam
        ao = np.clip(ao - 0.11 * q_seam, 0.65, 1.0)
        weave_tone *= (1.0 - 0.06 * q_seam + 0.03 * q_puff)

    albedo = np.clip(
        mixed * weave_tone[..., None] * ao[..., None]
        + dust[..., None] * np.array(dust_tint),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.036 * fine_z + 0.038 * macro_syn + 0.024 * med_syn, 0.76, 0.97)
    metal = np.full((n, n), 0.010, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


def _make_celestial_embroidered_tile(seed, base_hex="24344e", shadow_hex="162032", thread_hex="8ba4c2"):
    """Deep midnight-indigo pilgrim wool embroidered with delicate silver-blue astral runes & filigree (40.jpg!)."""
    albedo, orm, _ = _make_twill_tile(
        seed, base_hex, shadow_hex, rough_base=0.89, dust_strength=0.11, norm_strength=2.5, contrast=0.72, tile_repeat=2
    )
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    _, sw_norm, _, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.84, tile_repeat=2, crop_margin=8
    )
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    height = 0.50 + 0.085 * fine_z + 0.038 * np.clip(sw_norm, -2.0, 2.0)

    # Delicate hand-stitched pilgrim celestial filigree (subtle fine silver-blue thread, NO chunky stripes!):
    # 1. Fine sinuous vine/scroll border waves + delicate double-stitch edges
    scroll_u = (
        0.55 * np.exp(-((np.sin(2.0 * pi * (x * 1.0 - 0.07)) / 0.018) ** 2))
        + 0.55 * np.exp(-((np.sin(2.0 * pi * (x * 1.0 - 0.93)) / 0.018) ** 2))
    )
    # 2. Flowing delicate diagonal filigree vine lattice (very thin hand-embroidered thread)
    wave_a = np.exp(-((np.sin(2.0 * pi * (x * 3.0 + y * 3.0 + 0.08 * np.sin(2.0 * pi * y * 6.0))) / 0.042) ** 2))
    wave_b = np.exp(-((np.sin(2.0 * pi * (x * 3.0 - y * 3.0 - 0.08 * np.sin(2.0 * pi * x * 6.0))) / 0.042) ** 2))
    lattice = np.clip(0.42 * (wave_a + wave_b), 0.0, 0.85)

    # 3. Slender 4-pointed astral stars & tiny orbital dots tiled delicately on (3x3) grid
    sx = ((x * 3.0) % 1.0) - 0.5
    sy = ((y * 3.0) % 1.0) - 0.5
    r = np.sqrt(sx * sx + sy * sy)
    # Sharp slender cross-star rays (thin and mystical like 40.jpg!)
    star_v = np.exp(-((sx / 0.016) ** 2 + (sy / 0.145) ** 2))
    star_h = np.exp(-((sx / 0.145) ** 2 + (sy / 0.016) ** 2))
    star_d1 = np.exp(-(((sx + sy) / 0.018) ** 2 + ((sx - sy) / 0.085) ** 2))
    star_d2 = np.exp(-(((sx - sy) / 0.018) ** 2 + ((sx + sy) / 0.085) ** 2))
    star = np.clip(np.maximum.reduce([star_v, star_h, 0.65 * star_d1, 0.65 * star_d2]), 0.0, 1.0)
    # Tiny delicate lunar crescent arc beside each star
    cr_r = np.sqrt((sx - 0.22) ** 2 + (sy - 0.18) ** 2)
    cr_cut = np.sqrt((sx - 0.245) ** 2 + (sy - 0.195) ** 2)
    crescent = np.clip(np.exp(-((cr_r - 0.055) / 0.012) ** 2) * (cr_cut > 0.042), 0.0, 0.75)

    rng = np.random.default_rng(seed + 77)
    wear = np.clip(0.72 + 0.36 * _tile_noise(rng, n, (3, 7, 15)), 0.32, 1.0)
    emb = np.clip((0.55 * scroll_u + 0.42 * lattice + 0.85 * star + 0.65 * crescent) * wear, 0.0, 0.92)

    thread_col = _hex(thread_hex)
    gold_fleck = _hex("c5a062")
    center_gold = np.exp(-(r / 0.028) ** 2) * wear * 0.55
    albedo_out = np.clip(
        albedo * (1.0 - 0.62 * emb[..., None])
        + thread_col * (0.62 * emb[..., None])
        + gold_fleck * (0.30 * center_gold[..., None]),
        0.0, 1.0,
    )
    height += 0.10 * emb
    ao = np.clip(orm[..., 0] + 0.03 * emb, 0.74, 1.0)
    rough = np.clip(orm[..., 1] - 0.16 * emb, 0.56, 0.96)
    metal = np.clip(orm[..., 2] + 0.18 * emb + 0.22 * center_gold, 0.01, 0.50)
    return albedo_out, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_leather_tile(seed, tint_hex="523828", rough_base=0.56, burnish_warm=(0.060, 0.038, 0.018)):
    """Distressed weathered saddle leather grounded in Nano Banana pbr_saddle_leather."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_saddle_leather.png", flatten_strength=0.80, tile_repeat=1, crop_margin=6
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20))

    tint = _hex(tint_hex)
    src_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.06)
    recolored = np.clip(sw_rgb * (tint / src_mean)[None, None, :], 0.0, 1.0)

    med_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    burnish = np.clip(0.24 + 0.22 * med_z * 0.45 + 0.16 * macro, 0.0, 0.52)
    crease = np.clip(-med_z * 0.35 - fine_z * 0.20, 0.0, 1.0)
    scuffs = np.clip(med * 0.55 - macro * 0.25, 0.0, 0.55) ** 1.7

    ao = np.clip(0.96 - 0.22 * crease + 0.03 * np.clip(sw_norm, -1.5, 1.5), 0.64, 1.0)
    albedo = np.clip(
        recolored * (0.94 + 0.055 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array(burnish_warm)
        + scuffs[..., None] * np.array([0.075, 0.056, 0.038]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.14 * burnish + 0.16 * crease + 0.08 * scuffs - 0.025 * fine_z, 0.34, 0.88)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.12 * fine_z + 0.11 * med_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


def _make_titanium_tile(seed, tint_hex="8b96a8", metallic_val=0.78, rough_base=0.38):
    """Oxidized celestial silver-pewter / brushed frontier titanium grounded in Nano Banana pbr_brushed_titanium."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, _, sw_med, sw_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.88, tile_repeat=1, crop_margin=36
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 22))
    scratches = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 3.0)
    m_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.0, 2.0)

    tint = _hex(tint_hex)
    grime = np.clip(-m_z * 0.30 - macro * 0.30 + 0.16 * med, 0.0, 0.48)
    bright_chip = np.clip(scratches - 0.85, 0.0, 2.0) * 0.072

    ao = np.clip(0.96 - 0.09 * grime - 0.025 * np.clip(-scratches, 0.0, 2.0), 0.78, 1.0)
    tone = 1.0 + 0.090 * scratches + 0.042 * m_z + 0.028 * macro
    albedo = np.clip(
        tint * tone[..., None] * ao[..., None]
        + bright_chip[..., None] * np.array([0.88, 0.91, 0.95])
        + (grime * 0.045)[..., None] * np.array([0.09, 0.10, 0.11]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.06 * np.clip(scratches, -1.5, 2.5) + 0.11 * grime + 0.025 * macro, 0.20, 0.66)
    metal = np.clip(metallic_val + 0.06 * np.clip(scratches, -1.5, 2.0) - 0.16 * grime, 0.48, 0.94)
    height = 0.50 + 0.088 * scratches + 0.040 * m_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_brass_tile(seed, tint_hex="c59c56", rough_base=0.28, metal_base=0.89):
    """Hammered antique pilgrim brass (star pendant, brooches, medallion, buckles) from Nano Banana."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, _, sw_med, sw_fine = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.84, tile_repeat=1, crop_margin=6
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    dimples = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)

    tint = _hex(tint_hex)
    src_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (0.84 * (tint / src_mean) + 0.16)[None, None, :], 0.0, 1.0)

    patina = np.clip(-dimples * 0.32 - macro * 0.34, 0.0, 0.68)
    high = np.clip(dimples * 0.36 + 0.12, 0.0, 0.56)
    ao = np.clip(0.96 - 0.15 * patina, 0.70, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.075, 0.052, 0.022])
        - patina[..., None] * np.array([0.048, 0.028, 0.016]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base + 0.21 * patina - 0.08 * high, 0.16, 0.62)
    metal = np.clip(metal_base - 0.18 * patina + 0.05 * high, 0.52, 0.96)
    height = 0.50 + 0.13 * dimples + 0.06 * fine_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_engraved_bronze_mask_tile(seed):
    """Patinated Engraved Hammered-Bronze Pilgrim Mask (Tile 3 — frontal planar UV aligned!).

    Grounded in Nano Banana pbr_hammered_brass + pbr_brushed_titanium, sculpted specifically for
    Pilgrim Corvus (SourceCrops/40.jpg):
      - Dark antique patinated umber-bronze base (`#4a3e33`) that sits hauntingly in hood shadow
      - Subtle warm burnished bronze forehead diamond / nasal-bridge highlight (echoing 40.jpg!)
      - Deeply shadowed orbital eye recesses so dimmed warm amber-gold optical eyewear reads cleanly
      - Fine engraved pilgrim filigree grooves along temples, cheekbones, and chin contour
      - Subtle verdigris-patina micro-aging in recessed hammer dimples
    """
    rng = np.random.default_rng(seed)
    n = TILE
    # Note: PNG row 0 is top -> v_uv = 1.0 (forehead/top of mask); row n-1 -> v_uv = 0.0 (chin)
    y_px, x_px = np.mgrid[0:n, 0:n]
    u = x_px / float(n)          # 0..1 left-to-right (0.5 = nose center)
    v_uv = 1.0 - y_px / float(n) # 0..1 chin-to-crown (0.5 = bridge z=1.658)

    sw_br, _, br_med, br_fine = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.84, tile_repeat=1, crop_margin=6
    )
    _, _, _, ti_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.88, tile_repeat=1, crop_margin=36
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    dimples = np.clip(br_med / (np.std(br_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(0.65 * br_fine / (np.std(br_fine) + 1e-6) + 0.35 * ti_fine / (np.std(ti_fine) + 1e-6), -2.5, 2.5)

    du = u - 0.5
    dv = v_uv - 0.5  # 0.0 at eye/bridge height, +0.18 forehead, -0.30 chin

    # Dark antique hammered-bronze base color
    bronze_dark = _hex("3b3129")
    bronze_mid = _hex("5c4b3b")
    bronze_burnish = _hex("9b7c54")
    patina_tint = _hex("333d38")

    # Forehead & brow diamond/corvid ridge burnish (exact iconic light-catching plane from 40.jpg!)
    brow_diamond = np.exp(-((np.abs(du) / 0.085) ** 1.4 + (np.abs(dv - 0.095) / 0.080) ** 1.4))
    nose_ridge = np.exp(-((du / 0.028) ** 2 + ((dv + 0.020) / 0.135) ** 2))
    cheek_plane = (
        np.exp(-(((abs(du) - 0.175) / 0.075) ** 2 + ((dv + 0.055) / 0.070) ** 2))
    )
    chin_burnish = np.exp(-((du / 0.070) ** 2 + ((dv + 0.285) / 0.055) ** 2))

    burnish_mask = np.clip(
        0.72 * brow_diamond + 0.55 * nose_ridge + 0.38 * cheek_plane + 0.36 * chin_burnish,
        0.0, 1.0,
    )

    # Deeply shadowed orbital hollows + temple/hood-perimeter shadow gradient
    eye_shadow = np.exp(-(((abs(du) - 0.135) / 0.082) ** 2 + ((dv - 0.022) / 0.044) ** 2))
    upper_hood_shadow = np.clip((dv - 0.16) / 0.26, 0.0, 1.0) ** 1.35
    edge_shadow = np.clip((np.sqrt(du * du * 1.1 + dv * dv * 0.85) - 0.28) / 0.24, 0.0, 1.0) ** 1.4
    mouth_groove = np.exp(-((du / 0.078) ** 2 + ((dv + 0.205) / 0.011) ** 2))

    # Fine hand-chiseled pilgrim engraving lines (delicate subtle bronze chasing, NOT dark black stripes!)
    chev_d = np.abs((dv - 0.165) + 0.52 * np.abs(du))
    eng_brow = np.exp(-(chev_d / 0.0038) ** 2) * np.exp(-((du / 0.18) ** 4))
    # Subtle curved malar cheek contour chase lines following the cheekbones organically
    cheek_curve = np.abs((np.abs(du) - 0.195) + 0.22 * (dv + 0.05) ** 2)
    eng_cheek = np.exp(-(cheek_curve / 0.0035) ** 2) * np.exp(-(((dv + 0.08) / 0.11) ** 4))
    eng_center = np.exp(-((du / 0.0028) ** 2)) * np.exp(-(((dv - 0.19) / 0.055) ** 4))
    engraving = np.clip(0.55 * eng_brow + 0.38 * eng_cheek + 0.40 * eng_center, 0.0, 0.80)

    # Combine patinated bronze tones (hand-planished sculpted antique bronze!)
    patina = np.clip(-dimples * 0.25 - macro * 0.28, 0.0, 0.58)
    base_col = bronze_dark * (1.0 - 0.55 * (0.5 + 0.5 * macro)[..., None]) + bronze_mid * (0.55 * (0.5 + 0.5 * macro)[..., None])
    sw_luma = _luma(sw_br)
    sw_mod = 0.92 + 0.16 * (sw_luma / max(float(np.mean(sw_luma)), 0.1))

    ao = np.clip(
        0.96 - 0.54 * eye_shadow - 0.40 * upper_hood_shadow - 0.24 * edge_shadow
        - 0.34 * mouth_groove - 0.18 * engraving - 0.10 * patina,
        0.26, 1.0,
    )
    albedo = (
        base_col * sw_mod[..., None] * (1.0 - 0.65 * burnish_mask[..., None])
        + bronze_burnish * (0.65 * burnish_mask[..., None])
        + patina_tint * (0.09 * patina * (1.0 - burnish_mask))[..., None]
    )
    albedo = np.clip(albedo * ao[..., None], 0.0, 1.0)

    rough = np.clip(
        0.40 - 0.14 * burnish_mask + 0.16 * patina + 0.12 * engraving + 0.12 * eye_shadow - 0.02 * dimples,
        0.22, 0.74,
    )
    metal = np.clip(
        0.74 + 0.15 * burnish_mask - 0.20 * patina - 0.16 * eye_shadow - 0.10 * engraving,
        0.34, 0.92,
    )
    height = (
        0.52 + 0.048 * dimples + 0.028 * fine_z
        + 0.075 * burnish_mask - 0.12 * engraving - 0.12 * mouth_groove
    )
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.1)


def _make_dimmed_amber_optic_tile(seed):
    """Subdued, non-glare smoked warm amber-gold optical eyewear glazing (Tile 9 — NO white blowout!).

    Designed specifically to resolve Cast_review.csv:
    "Dim the eyewear so head direction reads in shadow."
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    macro = _tile_noise(rng, n, (2, 4))

    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    center = np.exp(-(r / 0.30) ** 2)
    rim = np.clip((r - 0.26) / 0.24, 0.0, 1.0)

    # Subtle curved glass highlight + subdued warm honey-amber interior (never washed white!)
    glint = np.exp(-((x - 0.42) / 0.14) ** 2 - ((y - 0.34) / 0.08) ** 2) * 0.32
    smoked_edge = _hex("281c0e")
    amber_mid = _hex("8c682c")
    amber_core = _hex("cfa24d")

    albedo = np.clip(
        smoked_edge * rim[..., None]
        + amber_mid * (1.0 - rim[..., None]) * (0.76 + 0.24 * (1.0 - center[..., None]))
        + amber_core * (0.58 * center[..., None] + glint[..., None])
        + 0.015 * macro[..., None],
        0.0, 1.0,
    )
    orm = np.dstack((
        np.clip(0.95 - 0.18 * rim, 0.72, 1.0),
        np.clip(0.11 + 0.04 * rim + 0.015 * np.abs(macro), 0.08, 0.20),
        np.full((n, n), 0.32),
    ))
    normal = _height_to_normal(0.5 + 0.008 * macro, strength=0.30)
    return albedo, orm, normal


def _make_subdued_ember_tile(base_hex="5c3f18"):
    """Very softly dimmed warm amber-ember inner pinpoint glint (Tile 4).

    Calibrated to voyager_pbr.py's `(rgb ** 2.2) * 2.7`:
    `#5c3f18` -> linear emission ~(0.29, 0.12, 0.015) — warm candlelit ember in shadow, NEVER white-hot!
    """
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    core = np.exp(-(r / 0.42) ** 2)
    base = _hex(base_hex)
    warm = _hex("b88338")
    albedo = np.clip(base * (0.75 + 0.25 * core)[..., None] + warm * (0.35 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.22), np.full((n, n), 0.08)))
    normal = np.dstack((np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))))
    return albedo, orm, normal


def _tile_lookdev_clarity(albedo, sharp_amt=0.18, contrast=1.04):
    """Per-tile periodic unsharp-mask & micro-contrast pass (zero tile-boundary bleeding!)."""
    blurred = _periodic_blur(albedo, sigma=1.20)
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
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.18)\n"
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
            size = im.size
            mode = im.mode
            im.close()
            if size == (TILE * 4, TILE * 3):
                if mode != "RGB":
                    Image.open(tmp_out).convert("RGB").save(path_albedo, format="PNG", optimize=True)
                    tmp_out.unlink(missing_ok=True)
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV_OK gegl:unsharp-mask applied cleanly (2048x1536 RGB)", flush=True)
                return True
            tmp_out.unlink(missing_ok=True)
        else:
            print(f"GIMP_LOOKDEV_WARN rc={res.returncode} stderr={res.stderr.strip()[:200]}", flush=True)
            tmp_out.unlink(missing_ok=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV_ERR {exc}", flush=True)
        tmp_out.unlink(missing_ok=True)
    return False


def build_atlases():
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    tiles = [None] * 12
    # Row 2 (bottom):
    #   0 = deep weathered midnight-indigo / slate-navy expedition wool (Hood, cowl, shoulder mantle, Cape)
    #   1 = weathered dusty-plum / charcoal-lavender quilted travel coat & outer split robe panels (Flap0/1)
    #   2 = hammered antique pilgrim brass (star pendant, brooches, medallion, compass fob, buckles)
    #   3 = patinated engraved hammered-bronze pilgrim mask (frontal planar UV-mapped!)
    tiles[0] = _make_twill_tile(
        4000, "28364e", "182233", rough_base=0.89, dust_strength=0.14,
        norm_strength=2.6, contrast=0.78, tile_repeat=2, dust_tint=(0.12, 0.12, 0.13),
    )
    tiles[1] = _make_twill_tile(
        4001, "4d3f56", "342a3c", rough_base=0.88, dust_strength=0.16,
        norm_strength=2.5, contrast=0.76, tile_repeat=2, dust_tint=(0.16, 0.14, 0.12), quilt_grid=True,
    )
    tiles[2] = _make_brass_tile(4002, "c59c56", rough_base=0.28, metal_base=0.89)
    tiles[3] = _make_engraved_bronze_mask_tile(4003)

    # Row 1 (middle):
    #   4 = subdued warm amber-ember inner pinpoint glint (non-blinding!)
    #   5 = oxidized celestial silver-pewter / brushed frontier titanium (clasps, filigree trim, compass cage)
    #   6 = deep weathered charcoal-umber expedition under-robe, trousers & rugged boot soles
    #   7 = distressed dark saddle leather (belt, cross-straps, pouches, wrapped forearm/glove bindings, boots)
    tiles[4] = _make_subdued_ember_tile("5c3f18")
    tiles[5] = _make_titanium_tile(4005, "8b96a8", metallic_val=0.76, rough_base=0.38)
    tiles[6] = _make_twill_tile(
        4006, "2e2726", "1c1717", rough_base=0.88, dust_strength=0.15,
        norm_strength=2.5, contrast=0.74, tile_repeat=2, dust_tint=(0.14, 0.12, 0.10),
    )
    tiles[7] = _make_leather_tile(4007, "523828", rough_base=0.56, burnish_warm=(0.062, 0.040, 0.018))

    # Row 0 (top):
    #   8 = weathered oatmeal-taupe expedition linen & canvas (upper sleeves, center tabard drape, rucksack & bedroll)
    #   9 = subdued non-glare smoked warm amber-gold optical eyewear glazing
    #  10 = deep void-midnight shadow wool lining (inner Hood shadow cavity, inner Cape & Flap backing)
    #  11 = celestial astral-rune embroidered midnight-indigo wool (hanging Sash stole, hood/mantle/cape border trim)
    tiles[8] = _make_twill_tile(
        4008, "968a78", "6f6556", rough_base=0.87, dust_strength=0.13,
        norm_strength=2.4, contrast=0.72, tile_repeat=2, dust_tint=(0.15, 0.135, 0.11),
    )
    tiles[9] = _make_dimmed_amber_optic_tile(4009)
    tiles[10] = _make_twill_tile(
        4010, "141b28", "0b1019", rough_base=0.93, dust_strength=0.05,
        norm_strength=2.2, contrast=0.60, tile_repeat=2, dust_tint=(0.06, 0.06, 0.08),
    )
    tiles[11] = _make_celestial_embroidered_tile(4011, "263650", "162133", "a4b8cf")

    # Apply subtle per-tile periodic clarity enhancement (skipping Tile 3 frontal mask & Tile 9 smooth glass)
    for idx in range(12):
        a, o, nm = tiles[idx]
        if idx not in (3, 4, 9):
            a = _tile_lookdev_clarity(a, sharp_amt=0.18, contrast=1.04)
        tiles[idx] = (a, o, nm)

    # Assemble 4x3 atlas rows (PNG top-to-bottom -> UV V=1..0: row0=8..11, row1=4..7, row2=0..3)
    albedo_img = np.vstack([np.hstack([tiles[j + c][0] for c in range(4)]) for j in (8, 4, 0)])
    orm_img = np.vstack([np.hstack([tiles[j + c][1] for c in range(4)]) for j in (8, 4, 0)])
    normal_img = np.vstack([np.hstack([tiles[j + c][2] for c in range(4)]) for j in (8, 4, 0)])

    out_a = TEX_DIR / "v40_albedo.png"
    out_o = TEX_DIR / "v40_orm.png"
    out_n = TEX_DIR / "v40_normal.png"

    Image.fromarray(np.clip(albedo_img * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB").save(out_a, optimize=True)
    Image.fromarray(np.clip(orm_img * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB").save(out_o, optimize=True)
    Image.fromarray(np.clip(normal_img * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB").save(out_n, optimize=True)

    _gimp_lookdev_pass(out_a)
    print(f"V40_ATLASES_WRITTEN {out_a.name} {out_o.name} {out_n.name}", flush=True)


if __name__ == "__main__":
    build_atlases()
