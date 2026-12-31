"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #04 Commander Rix Halen.

Team 1 — Atelier Solaris (Elena Vance)
Blends genuine Nano Banana Pro seamless PBR swatches:
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png
plus procedural asteroid-regolith micro-weathering, OpenGL tangent-space normal maps,
physically calibrated ORM (AO / Roughness / Metallic) maps, and a GIMP 3.2 GEGL look-dev pass.

Generates:
    tools/sunday/textures/v04_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v04_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v04_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender UV V=1..0):
    Row 0 (top):    tiles  8 (warm ochre-tan boot leather), 9 (obsidian HUD visor glass), 10 (umber-olive coat lining), 11 (dark satin gunmetal)
    Row 1 (middle): tiles  4 (emissive cyan HUD/lamp),      5 (brushed raw titanium),      6 (charcoal ballistic rubber), 7 (distressed saddle leather)
    Row 2 (bottom): tiles  0 (olive-taupe heavy canvas),    1 (warm bone-khaki suit),      2 (aged copper-brass trim),    3 (ceramic-titanium armor)
"""
from math import cos, pi, sin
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
    """Wrap-around Gaussian blur in frequency domain so tile boundaries stay 100% seamless."""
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


def _load_nano_swatch(name, flatten_strength=0.80, tile_repeat=1, crop_margin=0):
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
        arr = cv2.resize(arr, (TILE, TILE), interpolation=cv2.INTER_CUBIC)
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


def _make_canvas_twill_tile(
    seed,
    base_hex,
    shadow_hex,
    rough_base=0.86,
    dust_strength=0.14,
    norm_strength=2.3,
    contrast=0.72,
    tile_repeat=2,
):
    """Heavy weathered asteroid-mining twill/canvas grounded in Nano Banana pbr_wool_twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_wool_twill.png", flatten_strength=0.82, tile_repeat=tile_repeat, crop_margin=8
    )

    macro_syn = _tile_noise(rng, n, (2, 4, 6))
    med_syn = _tile_noise(rng, n, (8, 16, 26))

    c_base = _hex(base_hex)
    c_sh = _hex(shadow_hex)
    blend = np.clip(0.52 + 0.18 * (sw_med / (np.std(sw_med) + 1e-6)) * 0.45 + 0.24 * macro_syn, 0.0, 1.0)
    mixed = c_sh * (1.0 - blend[..., None]) + c_base * blend[..., None]

    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    weave_tone = 1.0 + 0.075 * contrast * fine_z + 0.050 * macro_syn
    # Regolith mineral dust settled into fabric creases
    dust = np.clip(-0.36 * macro_syn + 0.16 * np.clip(-fine_z, 0.0, 2.0) + 0.12 * med_syn, 0.0, 0.45) * dust_strength
    ao = np.clip(0.95 + 0.032 * np.clip(sw_norm, -2.0, 2.0) + 0.030 * macro_syn, 0.78, 1.0)

    albedo = np.clip(
        mixed * weave_tone[..., None] * ao[..., None]
        + dust[..., None] * np.array([0.15, 0.135, 0.110]),
        0.0, 1.0,
    )
    height = 0.50 + 0.090 * fine_z + 0.045 * np.clip(sw_norm, -2.0, 2.0) + 0.040 * macro_syn
    rough = np.clip(rough_base - 0.035 * fine_z + 0.040 * macro_syn + 0.025 * med_syn, 0.74, 0.96)
    metal = np.full((n, n), 0.012, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


def _make_leather_tile(seed, tint_hex, rough_base=0.56, burnish_warm=(0.060, 0.038, 0.016)):
    """Distressed mining harness / ochre boot leather grounded in Nano Banana pbr_saddle_leather."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_saddle_leather.png", flatten_strength=0.80, tile_repeat=1, crop_margin=6
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20))

    tint = _hex(tint_hex)
    src_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.06)
    ratio = tint / src_mean
    recolored = np.clip(sw_rgb * ratio[None, None, :], 0.0, 1.0)

    med_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)
    burnish = np.clip(0.24 + 0.22 * med_z * 0.45 + 0.18 * macro, 0.0, 0.55)
    crease = np.clip(-med_z * 0.35 - fine_z * 0.20, 0.0, 1.0)
    scuffs = np.clip(med * 0.55 - macro * 0.25, 0.0, 0.55) ** 1.7

    ao = np.clip(0.96 - 0.20 * crease + 0.03 * np.clip(sw_norm, -1.5, 1.5), 0.66, 1.0)
    albedo = np.clip(
        recolored * (0.95 + 0.055 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array(burnish_warm)
        + scuffs[..., None] * np.array([0.075, 0.058, 0.038]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.14 * burnish + 0.15 * crease + 0.08 * scuffs - 0.025 * fine_z, 0.34, 0.86)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.12 * fine_z + 0.10 * med_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


def _make_titanium_tile(
    seed,
    tint_hex,
    metallic_val=0.80,
    rough_base=0.38,
    ceramic_mode=False,
    dark_mode=False,
):
    """Weathered brushed titanium, painted ceramic-titanium armor, or dark gunmetal from Nano Banana."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_brushed_titanium.png", flatten_strength=0.86, tile_repeat=1, crop_margin=18
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 22))
    scratches = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 3.0)
    m_z = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.0, 2.0)

    # Extra crisp directional asteroid-grit micro-scratches on armor edges
    y, x = np.mgrid[0:n, 0:n]
    edge_scratches = np.zeros((n, n), dtype=np.float64)
    for _ in range(36):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        edge_scratches += np.exp(-(along / rng.uniform(24.0, 110.0)) ** 2 - (across / rng.uniform(0.7, 1.5)) ** 2) * rng.uniform(0.35, 0.95)
    edge_scratches = np.clip(edge_scratches, 0.0, 1.0)

    tint = _hex(tint_hex)
    grime = np.clip(-m_z * 0.35 - macro * 0.35 + 0.18 * med, 0.0, 0.55)
    bright_chip = np.clip(scratches - 0.85, 0.0, 2.0) * (0.045 if dark_mode else 0.070) + edge_scratches * (0.055 if dark_mode else 0.095)

    ao = np.clip(0.96 - 0.10 * grime - 0.04 * np.clip(-scratches, 0.0, 2.0), 0.76, 1.0)
    tone = 1.0 + (0.08 if ceramic_mode else 0.12) * scratches + 0.055 * m_z + 0.04 * macro
    dust_col = np.array([0.16, 0.14, 0.11]) if ceramic_mode else np.array([0.12, 0.105, 0.085])

    albedo = np.clip(
        tint * tone[..., None] * ao[..., None]
        + bright_chip[..., None] * np.array([0.84, 0.87, 0.90])
        + (grime * (0.09 if ceramic_mode else 0.05))[..., None] * dust_col,
        0.0, 1.0,
    )
    rough = np.clip(
        rough_base - 0.08 * np.clip(scratches, -1.5, 2.5) - 0.10 * edge_scratches + 0.12 * grime + 0.03 * macro,
        0.18, 0.68,
    )
    if ceramic_mode:
        # Matte-satin painted ceramic-titanium with bare metallic glint inside scratches!
        metal = np.clip(metallic_val + 0.42 * edge_scratches + 0.14 * np.clip(scratches - 0.4, 0.0, 2.0) - 0.10 * grime, 0.16, 0.88)
    else:
        metal = np.clip(metallic_val + 0.08 * edge_scratches + 0.06 * np.clip(scratches, -1.5, 2.0) - 0.18 * grime, 0.48, 0.94)

    height = 0.50 + 0.10 * scratches + 0.05 * m_z - 0.08 * edge_scratches
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6 if ceramic_mode else 2.9)


def _make_brass_tile(seed, tint_hex="c48e48"):
    """Hammered copper-brass visor trim, collar bolts, and rank insignia from Nano Banana."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(
        "pbr_hammered_brass.png", flatten_strength=0.84, tile_repeat=1, crop_margin=6
    )

    macro = _tile_noise(rng, n, (2, 4, 8))
    dimples = np.clip(sw_med / (np.std(sw_med) + 1e-6), -2.5, 2.5)
    fine_z = np.clip(sw_fine / (np.std(sw_fine) + 1e-6), -2.5, 2.5)

    tint = _hex(tint_hex)
    src_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (0.82 * (tint / src_mean) + 0.18)[None, None, :], 0.0, 1.0)

    patina = np.clip(-dimples * 0.30 - macro * 0.32, 0.0, 0.65)
    high = np.clip(dimples * 0.35 + 0.12, 0.0, 0.55)
    ao = np.clip(0.96 - 0.14 * patina, 0.72, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.075, 0.052, 0.022])
        - patina[..., None] * np.array([0.045, 0.025, 0.015]),
        0.0, 1.0,
    )
    rough = np.clip(0.28 + 0.20 * patina - 0.08 * high, 0.15, 0.58)
    metal = np.clip(0.89 - 0.18 * patina + 0.05 * high, 0.56, 0.96)
    height = 0.50 + 0.13 * dimples + 0.06 * fine_z
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_rubber_tile(seed, base_hex="2a2d31"):
    """Vulcanized charcoal ballistic rubber for pressure seals, hoses, gloves, and cleated soles."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)

    rib = 0.55 * np.sin(2.0 * pi * v * 44.0) + 0.28 * np.cos(2.0 * pi * u * 44.0) + 0.17 * np.sin(2.0 * pi * (u + v) * 60.0)
    height = 0.50 + 0.11 * rib + 0.04 * macro + 0.025 * fine
    ao = np.clip(0.94 + 0.05 * rib + 0.03 * macro, 0.78, 1.0)
    base = _hex(base_hex)
    dust = np.clip(-macro * 0.35 + 0.20 * med, 0.0, 0.35)
    albedo = np.clip(
        base * (0.98 + 0.05 * macro + 0.03 * rib)[..., None] * ao[..., None]
        + dust[..., None] * np.array([0.065, 0.060, 0.050]),
        0.0, 1.0,
    )
    rough = np.clip(0.66 + 0.08 * med - 0.05 * rib + 0.02 * fine, 0.48, 0.86)
    metal = np.full((n, n), 0.045, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_obsidian_visor_tile(seed):
    """Deep recessed curved obsidian optical visor glass with silky cool horizon sheen & subtle HUD micro-glints."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4))
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    fresnel = np.clip((r / 0.50) ** 1.6, 0.0, 1.0)

    # Silky curved optical upper-brow reflection sheen (matches 04.jpg curved dome highlight!)
    horizon_sheen = np.exp(-((v - 0.30) / 0.16) ** 2) * np.exp(-((u - 0.46) / 0.32) ** 2) * 0.46
    secondary_glint = np.exp(-((v - 0.22) / 0.06) ** 2) * np.exp(-((u - 0.42) / 0.18) ** 2) * 0.30
    # Subtle internal cyan & amber HUD micro-reflection (soft, atmospheric, zero banding)
    cyan_glow = np.exp(-((u - 0.72) ** 2 + (v - 0.56) ** 2) / (0.095 ** 2)) * 0.10
    amber_glow = np.exp(-((u - 0.28) ** 2 + (v - 0.58) ** 2) / (0.085 ** 2)) * 0.09

    base = _hex("0c141d")
    irid_edge = np.array([0.10, 0.19, 0.26], dtype=np.float64)
    sky_sheen = np.array([0.56, 0.68, 0.78], dtype=np.float64)
    cyan_col = np.array([0.24, 0.82, 0.96], dtype=np.float64)
    amber_col = np.array([0.94, 0.62, 0.24], dtype=np.float64)

    albedo = np.clip(
        base * (0.85 + 0.15 * (1.0 - fresnel))[..., None]
        + irid_edge * (0.24 * fresnel + 0.03 * macro)[..., None]
        + sky_sheen * (0.30 * horizon_sheen + 0.22 * secondary_glint)[..., None]
        + cyan_col * cyan_glow[..., None]
        + amber_col * amber_glow[..., None],
        0.0, 1.0,
    )
    orm = np.dstack((
        np.ones((n, n)),
        np.clip(0.060 + 0.018 * np.abs(macro), 0.045, 0.10),
        np.full((n, n), 0.32),
    ))
    normal = _height_to_normal(0.5 + 0.008 * macro, strength=0.30)
    return albedo, orm, normal


def _make_cyan_signal_tile(base_hex="58e6ff"):
    """Smooth luminous tactical cyan optical lamp / wrist-slate / HUD status emissive tile."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.42) ** 2)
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


def _tile_lookdev_clarity(albedo, sharp_amt=0.22, contrast=1.04):
    """Deterministic, artifact-free per-tile unsharp-mask & micro-contrast look-dev pass (zero tile bleeding!)."""
    blurred = _periodic_blur(albedo, sigma=1.25)
    sharpened = albedo + sharp_amt * (albedo - blurred)
    mean_v = float(np.mean(sharpened))
    out = mean_v + contrast * (sharpened - mean_v)
    return np.clip(out, 0.0, 1.0)


def build_atlases():
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    tiles = [None] * 12
    # Row 2 (bottom): 0=olive-taupe heavy canvas/trousers/coat, 1=warm bone-khaki quilted pressure suit,
    #                 2=hammered copper-brass trim, 3=weathered ceramic-titanium armor plates
    tiles[0] = _make_canvas_twill_tile(400, "827864", "5b5243", rough_base=0.87, dust_strength=0.14, norm_strength=2.3, contrast=0.74, tile_repeat=2)
    tiles[1] = _make_canvas_twill_tile(401, "c8bca4", "9e927b", rough_base=0.85, dust_strength=0.13, norm_strength=2.1, contrast=0.68, tile_repeat=2)
    tiles[2] = _make_brass_tile(402, "c48c46")
    tiles[3] = _make_titanium_tile(403, "b0a998", metallic_val=0.34, rough_base=0.41, ceramic_mode=True, dark_mode=False)

    # Row 1 (middle): 4=emissive cyan lamps/HUD/wrist-slate, 5=brushed raw titanium,
    #                 6=charcoal vulcanized rubber, 7=distressed espresso-saddle harness leather
    tiles[4] = _make_cyan_signal_tile("58e6ff")
    tiles[5] = _make_titanium_tile(405, "92979b", metallic_val=0.82, rough_base=0.36, ceramic_mode=False, dark_mode=False)
    tiles[6] = _make_rubber_tile(406, "292c30")
    tiles[7] = _make_leather_tile(407, "5d3d27", rough_base=0.55, burnish_warm=(0.055, 0.036, 0.016))

    # Row 0 (top): 8=warm ochre-tan heavy boot leather & insignia, 9=deep obsidian optical visor glass,
    #              10=deep umber-olive coat lining, 11=dark satin gunmetal respirator/housing
    tiles[8] = _make_leather_tile(408, "b87c3c", rough_base=0.56, burnish_warm=(0.075, 0.050, 0.020))
    tiles[9] = _make_obsidian_visor_tile(409)
    tiles[10] = _make_canvas_twill_tile(410, "564c3e", "3b3328", rough_base=0.89, dust_strength=0.10, norm_strength=2.2, contrast=0.68, tile_repeat=2)
    tiles[11] = _make_titanium_tile(411, "3b4046", metallic_val=0.82, rough_base=0.34, ceramic_mode=False, dark_mode=True)

    # Apply deterministic per-tile clarity & micro-contrast (skip optical glass & emissive tiles)
    for idx in (0, 1, 2, 3, 5, 6, 7, 8, 10, 11):
        alb, orm_t, nrm = tiles[idx]
        tiles[idx] = (_tile_lookdev_clarity(alb, sharp_amt=0.22, contrast=1.04), orm_t, nrm)

    albedo_rows, orm_rows, norm_rows = [], [], []
    for row_start in (8, 4, 0):
        albedo_rows.append(np.hstack([tiles[j][0] for j in range(row_start, row_start + 4)]))
        orm_rows.append(np.hstack([tiles[j][1] for j in range(row_start, row_start + 4)]))
        norm_rows.append(np.hstack([tiles[j][2] for j in range(row_start, row_start + 4)]))

    albedo = np.vstack(albedo_rows)
    orm = np.vstack(orm_rows)
    normal = np.vstack(norm_rows)

    for suffix, arr in (("albedo", albedo), ("orm", orm), ("normal", normal)):
        out = TEX_DIR / f"v04_{suffix}.png"
        Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(out, optimize=True)
        print(f"SAVED {out} ({arr.shape[1]}x{arr.shape[0]})")


if __name__ == "__main__":
    build_atlases()
