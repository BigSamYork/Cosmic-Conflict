"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #08 Tavi Korr.

Team 1 — Atelier Solaris (Elena Vance)
"Tavi never calls a crossing safe until she's left a line for the pilot behind her."

Blends all 4 genuine Nano Banana Pro seamless PBR swatches:
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png
plus procedural frontier-crossing micro-weathering, braided climbing-rope relief,
OpenGL tangent-space normal maps, physically calibrated ORM (AO / Roughness / Metallic) maps,
and a GIMP 3.2 GEGL look-dev pass.

Generates:
    tools/sunday/textures/v08_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v08_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v08_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender UV V=1..0):
    Row 0 (top):    tiles  8 (ivory braided lifeline rope), 9 (midnight-blue optical visor), 10 (desert-taupe wool scarf/cape), 11 (weathered anodized copper winch)
    Row 1 (middle): tiles  4 (emissive cyan nav-slate),     5 (warm-slate brushed titanium),  6 (charcoal vulcanized rubber),   7 (distressed espresso saddle leather)
    Row 2 (bottom): tiles  0 (warm umber crossing twill),   1 (cream-ivory pressure suit),    2 (hammered antique brass),       3 (weathered ivory aerospace helmet shell)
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
    rough_base=0.86,
    dust_strength=0.12,
    norm_strength=2.3,
    contrast=0.72,
    tile_repeat=2,
):
    """Weathered frontier wool-twill / crossing canvas grounded in Nano Banana pbr_wool_twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.82, tile_repeat=tile_repeat, crop_margin=8
    )

    macro_syn = _tile_noise(rng, n, (2, 4, 6))
    med_syn = _tile_noise(rng, n, (8, 16, 26))

    c_base = _hex(base_hex)
    c_sh = _hex(shadow_hex)
    blend = np.clip(0.52 + 0.16 * (sw_med / (np.std(sw_med) + 1e-6)) * 0.45 + 0.22 * macro_syn, 0.0, 1.0)
    mixed = c_sh * (1.0 - blend[..., None]) + c_base * blend[..., None]

    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    weave_tone = 1.0 + 0.072 * contrast * fine_z + 0.044 * macro_syn
    dust = np.clip(-0.34 * macro_syn + 0.15 * np.clip(-fine_z, 0.0, 2.0) + 0.12 * med_syn, 0.0, 0.42) * dust_strength
    ao = np.clip(0.95 + 0.030 * np.clip(sw_norm, -2.0, 2.0) + 0.028 * macro_syn, 0.78, 1.0)

    albedo = np.clip(
        mixed * weave_tone[..., None] * ao[..., None]
        + dust[..., None] * np.array([0.14, 0.13, 0.11]),
        0.0, 1.0,
    )
    height = 0.50 + 0.088 * fine_z + 0.042 * np.clip(sw_norm, -2.0, 2.0) + 0.038 * macro_syn
    rough = np.clip(rough_base - 0.035 * fine_z + 0.038 * macro_syn + 0.022 * med_syn, 0.75, 0.96)
    metal = np.full((n, n), 0.010, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


def _make_leather_tile(seed, tint_hex, rough_base=0.56, burnish_warm=(0.055, 0.036, 0.015)):
    """Distressed espresso saddle-leather climbing harness & boots from Nano Banana pbr_saddle_leather."""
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

    ao = np.clip(0.96 - 0.20 * crease + 0.03 * np.clip(sw_norm, -1.5, 1.5), 0.66, 1.0)
    albedo = np.clip(
        recolored * (0.95 + 0.052 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array(burnish_warm)
        + scuffs[..., None] * np.array([0.070, 0.054, 0.036]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.14 * burnish + 0.15 * crease + 0.07 * scuffs - 0.025 * fine_z, 0.34, 0.86)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.12 * fine_z + 0.10 * med_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_titanium_tile(
    seed,
    tint_hex,
    metallic_val=0.76,
    rough_base=0.38,
    ceramic_mode=False,
    dark_mode=False,
):
    """Weathered matte-ivory aerospace composite helmet or warm-slate brushed titanium armor."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.88, tile_repeat=1, crop_margin=36
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 22))
    scratches = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 3.0)
    m_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.0, 2.0)

    # Subtle directional orbital-crossing micro-scuffing
    y, x = np.mgrid[0:n, 0:n]
    edge_scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(32):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        edge_scratches += np.exp(
            -(along / rng.uniform(22.0, 96.0)) ** 2 - (across / rng.uniform(0.7, 1.4)) ** 2
        ) * rng.uniform(0.30, 0.85)
    edge_scratches = np.clip(edge_scratches, 0.0, 1.0)

    tint = _hex(tint_hex)
    grime = np.clip(-m_z * 0.30 - macro * 0.30 + 0.16 * med, 0.0, 0.48)
    bright_chip = (
        np.clip(scratches - 0.90, 0.0, 2.0) * (0.038 if ceramic_mode else 0.068)
        + edge_scratches * (0.045 if ceramic_mode else 0.090)
    )

    ao = np.clip(0.96 - 0.08 * grime - 0.025 * np.clip(-scratches, 0.0, 2.0), 0.80, 1.0)
    tone = 1.0 + (0.030 if ceramic_mode else 0.095) * scratches + (0.022 if ceramic_mode else 0.045) * m_z + 0.025 * macro
    dust_col = np.array([0.14, 0.125, 0.105]) if ceramic_mode else np.array([0.11, 0.10, 0.088])

    albedo = np.clip(
        tint * tone[..., None] * ao[..., None]
        + bright_chip[..., None] * np.array([0.85, 0.88, 0.90])
        + (grime * (0.06 if ceramic_mode else 0.045))[..., None] * dust_col,
        0.0, 1.0,
    )
    rough = np.clip(
        rough_base - 0.05 * np.clip(scratches, -1.5, 2.5) - 0.08 * edge_scratches + 0.10 * grime + 0.025 * macro,
        0.20, 0.68,
    )
    if ceramic_mode:
        # Matte-satin aerospace composite enamel with subtle bare-alloy glints in micro-scuffs
        metal = np.clip(metallic_val + 0.34 * edge_scratches + 0.08 * np.clip(scratches - 0.7, 0.0, 2.0) - 0.08 * grime, 0.08, 0.76)
    else:
        metal = np.clip(metallic_val + 0.08 * edge_scratches + 0.06 * np.clip(scratches, -1.5, 2.0) - 0.16 * grime, 0.45, 0.92)

    height = 0.50 + (0.036 if ceramic_mode else 0.090) * scratches + (0.024 if ceramic_mode else 0.040) * m_z - (0.045 if ceramic_mode else 0.065) * edge_scratches
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.5 if ceramic_mode else 2.6)


def _make_brass_tile(seed, tint_hex="c79248", rough_base=0.28, metal_base=0.89):
    """Hammered antique brass (snap carabiner, D-rings, visor bezel trim) from Nano Banana."""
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

    patina = np.clip(-dimples * 0.30 - macro * 0.32, 0.0, 0.65)
    high = np.clip(dimples * 0.35 + 0.12, 0.0, 0.55)
    ao = np.clip(0.96 - 0.14 * patina, 0.72, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.070, 0.048, 0.020])
        - patina[..., None] * np.array([0.045, 0.025, 0.015]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base + 0.20 * patina - 0.08 * high, 0.16, 0.60)
    metal = np.clip(metal_base - 0.18 * patina + 0.05 * high, 0.52, 0.96)
    height = 0.50 + 0.13 * dimples + 0.06 * fine_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_rubber_tile(seed, base_hex="272b30"):
    """Vulcanized charcoal ballistic rubber & matte gunmetal hardware for seals, pads, and boot soles."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = _periodic_blur(rng.normal(0.0, 1.0, (n, n)), sigma=0.65)

    rib = 0.52 * np.sin(2.0 * pi * v * 42.0) + 0.26 * np.cos(2.0 * pi * u * 42.0) + 0.16 * np.sin(2.0 * pi * (u + v) * 58.0)
    height = 0.50 + 0.10 * rib + 0.04 * macro + 0.025 * fine
    ao = np.clip(0.94 + 0.05 * rib + 0.03 * macro, 0.78, 1.0)
    base = _hex(base_hex)
    dust = np.clip(-macro * 0.32 + 0.18 * med, 0.0, 0.32)
    albedo = np.clip(
        base * (0.98 + 0.05 * macro + 0.03 * rib)[..., None] * ao[..., None]
        + dust[..., None] * np.array([0.060, 0.056, 0.048]),
        0.0, 1.0,
    )
    rough = np.clip(0.65 + 0.08 * med - 0.05 * rib + 0.02 * fine, 0.48, 0.85)
    metal = np.full((n, n), 0.05, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.5)


def _make_braided_rope_tile(seed, base_hex="e6dcc6"):
    """Braided ivory climbing lifeline cordage blending Nano Banana wool fiber with helical strand relief."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    _, _, _, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.84, tile_repeat=2, crop_margin=8
    )
    macro = _tile_noise(rng, n, (2, 4, 8))
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)

    # Crisscrossing braided kernmantle climbing rope sheath pattern
    strand_a = np.sin(2.0 * pi * (u * 18.0 + v * 36.0))
    strand_b = np.sin(2.0 * pi * (u * 18.0 - v * 36.0))
    braid = 0.52 * strand_a + 0.48 * strand_b
    # Subtle slate-tan tracer fleck woven into climbing line sheath
    tracer = np.exp(-((np.sin(2.0 * pi * (u * 6.0 + v * 12.0))) / 0.14) ** 2) * 0.22

    base = _hex(base_hex)
    ao = np.clip(0.92 + 0.09 * braid + 0.03 * macro, 0.72, 1.0)
    albedo = np.clip(
        base * (0.98 + 0.06 * braid + 0.035 * fine_z + 0.03 * macro)[..., None] * ao[..., None]
        - tracer[..., None] * np.array([0.16, 0.18, 0.19]),
        0.0, 1.0,
    )
    height = 0.50 + 0.18 * braid + 0.06 * fine_z + 0.03 * macro
    rough = np.clip(0.84 - 0.04 * braid + 0.03 * macro, 0.72, 0.95)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_midnight_visor_tile(seed):
    """Continuous glossy midnight-blue domed optical visor glazing (faithful to 08.jpg!)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4))
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    fresnel = np.clip((r / 0.50) ** 1.55, 0.0, 1.0)

    # Continuous curved optical dome reflection: luminous cool slate-blue horizon sheen at upper brow
    horizon_sheen = np.exp(-((v - 0.28) / 0.17) ** 2) * np.exp(-((u - 0.48) / 0.34) ** 2) * 0.48
    crown_glint = np.exp(-((v - 0.20) / 0.065) ** 2) * np.exp(-((u - 0.43) / 0.19) ** 2) * 0.34
    lower_rim_bounce = np.exp(-((v - 0.76) / 0.14) ** 2) * np.exp(-((u - 0.50) / 0.36) ** 2) * 0.12

    base = _hex("0a1928")
    midnight_edge = np.array([0.09, 0.19, 0.30], dtype=np.float64)
    sky_sheen = np.array([0.52, 0.67, 0.80], dtype=np.float64)
    warm_bounce = np.array([0.24, 0.28, 0.32], dtype=np.float64)

    albedo = np.clip(
        base * (0.86 + 0.14 * (1.0 - fresnel))[..., None]
        + midnight_edge * (0.28 * fresnel + 0.025 * macro)[..., None]
        + sky_sheen * (0.30 * horizon_sheen + 0.24 * crown_glint)[..., None]
        + warm_bounce * lower_rim_bounce[..., None],
        0.0, 1.0,
    )
    orm = np.dstack((
        np.ones((n, n)),
        np.clip(0.055 + 0.015 * np.abs(macro), 0.042, 0.09),
        np.full((n, n), 0.34),
    ))
    normal = _height_to_normal(0.5 + 0.006 * macro, strength=0.25)
    return albedo, orm, normal


def _make_cyan_signal_tile(base_hex="5ae6ff"):
    """Luminous pathfinder cyan wrist nav-slate & beacon emissive tile."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.44) ** 2)
    base = _hex(base_hex)
    hot = np.array([0.90, 0.98, 1.0], dtype=np.float64)
    albedo = np.clip(
        base * (0.86 + 0.18 * core)[..., None] * (1.0 - 0.28 * core[..., None])
        + hot * (0.28 * core[..., None]),
        0.0, 1.0,
    )
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    normal = np.dstack((np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))))
    return albedo, orm, normal


def _tile_lookdev_clarity(albedo, sharp_amt=0.20, contrast=1.04):
    """Per-tile periodic unsharp-mask & micro-contrast pass (zero tile-boundary bleeding!)."""
    blurred = _periodic_blur(albedo, sigma=1.20)
    sharpened = albedo + sharp_amt * (albedo - blurred)
    mean_v = float(np.mean(sharpened))
    out = mean_v + contrast * (sharpened - mean_v)
    return np.clip(out, 0.0, 1.0)


def _gimp_lookdev_pass(path_albedo):
    """Optional GIMP 3.2 GEGL tactile micro-clarity look-dev pass on the assembled albedo atlas."""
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
    #   0 = warm umber-brown frontier crossing trousers & split utility panels
    #   1 = cream-ivory quilted crossing pressure suit jacket & sleeves
    #   2 = hammered antique brass (Snap carabiner, D-rings, visor inner trim, buckles)
    #   3 = matte weathered cream-ivory aerospace composite helmet & pack shell
    tiles[0] = _make_twill_tile(800, "655140", "4a3a2d", rough_base=0.87, dust_strength=0.14, norm_strength=2.3, contrast=0.74, tile_repeat=2)
    tiles[1] = _make_twill_tile(801, "cdc5b3", "a89f8d", rough_base=0.85, dust_strength=0.11, norm_strength=2.0, contrast=0.66, tile_repeat=2)
    tiles[2] = _make_brass_tile(802, "c79248", rough_base=0.27, metal_base=0.90)
    tiles[3] = _make_titanium_tile(803, "d1cabd", metallic_val=0.18, rough_base=0.43, ceramic_mode=True, dark_mode=False)

    # Row 1 (middle):
    #   4 = luminous cyan pathfinder wrist nav-slate & beacon
    #   5 = weathered warm-slate brushed titanium (pauldrons, kneepads, visor outer bezel, buckles)
    #   6 = vulcanized charcoal rubber & dark gunmetal hardware (seals, elbow pads, boot soles, winch shell)
    #   7 = distressed dark espresso saddle leather (climbing harness, belt, pouches, boots, forearm wraps)
    tiles[4] = _make_cyan_signal_tile("5ae6ff")
    tiles[5] = _make_titanium_tile(805, "70757c", metallic_val=0.74, rough_base=0.37, ceramic_mode=False, dark_mode=False)
    tiles[6] = _make_rubber_tile(806, "272b30")
    tiles[7] = _make_leather_tile(807, "5e3e28", rough_base=0.55, burnish_warm=(0.055, 0.036, 0.015))

    # Row 0 (top):
    #   8 = braided ivory climbing lifeline cordage (Lifeline, PaidOut, spooled winch wraps)
    #   9 = continuous glossy midnight-blue optical visor glazing
    #  10 = warm desert-taupe heavy wool-twill (sculpted neck trail-scarf, asymmetric pathfinder wind-cape, flap lining)
    #  11 = weathered anodized frontier copper-terracotta alloy (winch spool drum & safety latch accent)
    tiles[8] = _make_braided_rope_tile(808, "e6dcc6")
    tiles[9] = _make_midnight_visor_tile(809)
    tiles[10] = _make_twill_tile(810, "9f8466", "785f46", rough_base=0.88, dust_strength=0.13, norm_strength=2.4, contrast=0.72, tile_repeat=2)
    tiles[11] = _make_brass_tile(811, "b85c38", rough_base=0.35, metal_base=0.70)

    # Apply deterministic per-tile clarity & micro-contrast (skip glossy visor & emissive cyan)
    for idx in (0, 1, 2, 3, 5, 6, 7, 8, 10, 11):
        alb, orm_t, nrm = tiles[idx]
        tiles[idx] = (_tile_lookdev_clarity(alb, sharp_amt=0.20, contrast=1.04), orm_t, nrm)

    albedo_rows, orm_rows, norm_rows = [], [], []
    for row_start in (8, 4, 0):
        albedo_rows.append(np.hstack([tiles[j][0] for j in range(row_start, row_start + 4)]))
        orm_rows.append(np.hstack([tiles[j][1] for j in range(row_start, row_start + 4)]))
        norm_rows.append(np.hstack([tiles[j][2] for j in range(row_start, row_start + 4)]))

    albedo = np.vstack(albedo_rows)
    orm = np.vstack(orm_rows)
    normal = np.vstack(norm_rows)

    for suffix, arr in (("albedo", albedo), ("orm", orm), ("normal", normal)):
        out = TEX_DIR / f"v08_{suffix}.png"
        Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(out, optimize=True)
        print(f"SAVED {out} ({arr.shape[1]}x{arr.shape[0]})")

    _gimp_lookdev_pass(TEX_DIR / "v08_albedo.png")


if __name__ == "__main__":
    build_atlases()
