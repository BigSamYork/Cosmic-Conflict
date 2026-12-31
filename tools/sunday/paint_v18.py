"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #18 Xylar ("The Chitinous Void-Stalker").

Team 1 — Atelier Solaris (Marcus Korr)
Combines custom high-resolution iridescent violet-obsidian & aquamarine-emerald exoskeleton
chitin PBR, warm dark-bronze fibrous under-cuticle, striated bone-ivory fangs, hexagonal
faceted optical surround, and Nano Banana Pro seamless swatches (pbr_wool_twill,
pbr_saddle_leather, pbr_hammered_brass), finished with a GIMP 3.2 native GEGL look-dev pass.

Generates:
    tools/sunday/textures/v18_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v18_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v18_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender V=1..0):
    Row 0 (top):    tiles  8 (ivory fang/claw),  9 (faceted dark eye bezel), 10 (indigo-teal cloth lining), 11 (hammered brass)
    Row 1 (middle): tiles  4 (emissive cyan eye), 5 (void-obsidian chitin),   6 (deep-plum woven cloth),     7 (saddle leather)
    Row 2 (bottom): tiles  0 (violet chitin),     1 (iridescent teal chitin), 2 (sage chevron chitin),       3 (bronze fibrous sinew)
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
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _periodic_blur(arr, sigma):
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


def _load_nano_swatch(name, flatten_strength=0.78, crop_margin=0):
    path = NANO_DIR / name
    im = Image.open(path).convert("RGB")
    if crop_margin > 0:
        w0, h0 = im.size
        im = im.crop((crop_margin, crop_margin, w0 - crop_margin, h0 - crop_margin))
    im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0

    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    lum_macro = _periodic_blur(lum, sigma=48.0)
    lum_mean = float(np.mean(lum))
    gain = lum_mean / np.maximum(lum_macro, 0.08)
    gain = 1.0 + flatten_strength * (gain - 1.0)
    flat_rgb = np.clip(arr * gain[..., None], 0.0, 1.0)

    flat_lum = 0.299 * flat_rgb[..., 0] + 0.587 * flat_rgb[..., 1] + 0.114 * flat_rgb[..., 2]
    detail_med = flat_lum - _periodic_blur(flat_lum, sigma=18.0)
    detail_fine = flat_lum - _periodic_blur(flat_lum, sigma=3.5)
    detail_norm = (flat_lum - float(np.mean(flat_lum))) / (float(np.std(flat_lum)) + 1e-6)
    return flat_rgb, detail_norm, detail_med, detail_fine


def _make_iridescent_chitin_tile(
    seed,
    base_hex,
    shift_hex,
    trough_hex,
    rough_lo=0.18,
    rough_hi=0.36,
    metal_lo=0.34,
    metal_hi=0.62,
    ridge_freq=6.0,
    rib_freq=22.0,
    normal_strength=2.2,
):
    """Photorealistic beetle/mantis iridescent chitin: broad pearlescent depth, ultra-fine micro-pores,
    delicate organic growth striations (ZERO synthetic zebra waves!), and crisp battle micro-scuffs."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Blend subtle organic micro-grain from real Nano Banana leather/titanium detail for authentic micro-scale
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.90, crop_margin=24)

    macro = _tile_noise(rng, n, (2, 3, 5))
    cloud = _tile_noise(rng, n, (3, 6, 11))
    med = _tile_noise(rng, n, (10, 18, 30))
    pores = _tile_noise(rng, n, (28, 52, 80))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Very subtle organic shell growth curves (low albedo contrast, rich specular/normal depth!)
    growth = np.sin(2.0 * pi * (v * (ridge_freq * 0.45) + 0.16 * macro + 0.06 * cloud))
    hairline = np.sin(2.0 * pi * (v * rib_freq + 0.18 * med + 0.08 * macro))

    # Fine combat scuffs / carapace wear scratches
    scuffs = np.zeros((n, n), dtype=np.float64)
    for _ in range(32):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        scuffs += np.exp(-((du * ca + dv * sa) / rng.uniform(14.0, 62.0)) ** 2 - ((-du * sa + dv * ca) / rng.uniform(0.65, 1.4)) ** 2) * rng.uniform(0.18, 0.48)
    scuffs = np.clip(scuffs, 0.0, 0.65)

    # Broad, smooth, organic beetle-carapace iridescence driven by macro cloud + gentle growth contours
    irid = np.clip(0.50 + 0.36 * macro + 0.20 * cloud + 0.08 * growth + 0.05 * med, 0.0, 1.0)
    trough = np.clip(0.48 - 0.32 * macro - 0.18 * cloud - 0.07 * growth, 0.0, 1.0) ** 1.45

    base = _hex(base_hex)
    shift = _hex(shift_hex)
    deep = _hex(trough_hex)

    col = base[None, None, :] * (1.0 - irid[..., None]) + shift[None, None, :] * irid[..., None]
    col = col * (1.0 - 0.30 * trough[..., None]) + deep[None, None, :] * (0.30 * trough[..., None])
    col = np.clip(
        col * (0.98 + 0.025 * growth[..., None] + 0.018 * hairline[..., None] + 0.022 * pores[..., None] + 0.04 * sw_fine[..., None])
        + scuffs[..., None] * (shift * 0.20 + np.array([0.05, 0.07, 0.075])),
        0.0,
        1.0,
    )

    ao = np.clip(0.96 - 0.12 * trough + 0.03 * pores - 0.05 * scuffs, 0.78, 1.0)
    col = np.clip(col * (0.35 + 0.65 * ao[..., None]), 0.0, 1.0)

    rough = np.clip(
        rough_hi - (rough_hi - rough_lo) * irid + 0.14 * scuffs + 0.03 * pores + 0.02 * sw_norm * 0.25 + 0.015 * fine,
        0.10,
        0.65,
    )
    metal = np.clip(
        metal_lo + (metal_hi - metal_lo) * (irid ** 1.05) - 0.10 * scuffs + 0.03 * cloud,
        0.05,
        0.82,
    )
    height = (
        0.50
        + 0.07 * macro
        + 0.045 * growth
        + 0.026 * hairline
        + 0.032 * pores
        + 0.28 * sw_fine
        - 0.09 * scuffs
        + 0.012 * fine
    )
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=normal_strength)


def _make_bronze_sinew_tile(seed, base_hex="5a3f36", groove_hex="231715"):
    """Photorealistic warm dark-umber / oxidized-bronze organic fibrous sub-cuticle (fine anatomical muscle fibers, NO leather pebbles!)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 28))
    pores = _tile_noise(rng, n, (28, 56, 88))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Fine sinuous organic tendon bundles + subtle articulated transverse joint creases
    warp_u = u + 0.055 * macro + 0.020 * med
    warp_v = v + 0.045 * macro
    fiber = 0.55 * np.sin(2.0 * pi * (warp_u * 14.0 + 0.35 * np.sin(2.0 * pi * warp_v * 3.0))) + 0.30 * np.sin(2.0 * pi * (warp_u * 28.0 - 0.12 * med)) + 0.15 * med
    transverse = 0.5 + 0.5 * np.cos(2.0 * pi * (warp_v * 8.0 + 0.12 * macro))
    ridge = np.clip(0.50 + 0.24 * fiber + 0.12 * (transverse - 0.5) + 0.16 * macro, 0.0, 1.0)

    base = _hex(base_hex)
    groove = _hex(groove_hex)
    ao = np.clip(0.76 + 0.24 * ridge - 0.05 * np.maximum(0.0, -pores), 0.60, 1.0)
    col = groove[None, None, :] * (1.0 - ridge[..., None]) + base[None, None, :] * ridge[..., None]
    col = np.clip(
        col * (0.94 + 0.08 * macro[..., None] + 0.03 * pores[..., None]) * (0.40 + 0.60 * ao[..., None]),
        0.0,
        1.0,
    )

    rough = np.clip(0.58 - 0.14 * ridge + 0.05 * pores + 0.02 * fine, 0.36, 0.78)
    metal = np.clip(0.08 + 0.08 * ridge, 0.04, 0.20)
    height = 0.50 + 0.11 * fiber + 0.045 * (transverse - 0.5) + 0.03 * pores + 0.015 * fine
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_ivory_fang_tile(seed, base_hex="cdc5ce", root_hex="7c718a"):
    """Smooth organically mottled bone-ivory / pale-lavender predatory fang & talon enamel."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 36))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)
    striation = 0.5 * np.sin(2.0 * pi * (u * 18.0 + 0.22 * macro)) + 0.5 * med
    band = np.clip(0.52 + 0.32 * macro + 0.12 * np.sin(2.0 * pi * (v * 2.0 + 0.15 * macro)), 0.0, 1.0)

    base = _hex(base_hex)
    root = _hex(root_hex)
    col = root[None, None, :] * (0.28 * (1.0 - band[..., None])) + base[None, None, :] * (0.72 + 0.28 * band[..., None])
    col = np.clip(col * (0.98 + 0.025 * striation[..., None] + 0.035 * macro[..., None]), 0.0, 1.0)

    ao = np.clip(0.95 + 0.04 * striation, 0.82, 1.0)
    rough = np.clip(0.28 - 0.08 * band + 0.04 * med + 0.015 * fine, 0.16, 0.44)
    metal = np.full((n, n), 0.14, dtype=np.float64)
    height = 0.50 + 0.045 * striation + 0.04 * macro + 0.02 * fine
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.8)


def _make_faceted_eye_bezel_tile(seed, base_hex="163544"):
    """Glossy deep obsidian-teal hexagonal ommatidia optical surround."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Seamless hexagonal ommatidia grid
    freq = 28.0
    gx = u * freq
    gy = v * freq
    row_id = np.floor(gy)
    fx = (gx + 0.5 * (row_id % 2)) % 1.0 - 0.5
    fy = (gy % 1.0) - 0.5
    cell = np.clip(1.0 - 2.6 * (fx * fx + fy * fy), 0.0, 1.0)
    macro = _tile_noise(rng, n, (2, 4))

    base = _hex(base_hex)
    teal = np.array([0.16, 0.56, 0.64], dtype=np.float64)
    col = np.clip(base[None, None, :] * (0.78 + 0.34 * cell[..., None]) + teal * (0.16 * cell[..., None] + 0.05 * macro[..., None]), 0.0, 1.0)
    ao = np.clip(0.82 + 0.18 * cell, 0.68, 1.0)
    rough = np.clip(0.14 - 0.05 * cell + 0.02 * np.abs(macro), 0.07, 0.24)
    metal = np.full((n, n), 0.34, dtype=np.float64)
    height = 0.42 + 0.38 * cell + 0.03 * macro
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_cyan_eye_glow_tile(seed, base_hex="96f8ff"):
    """Luminous icy turquoise-cyan alien eye emission map with delicate crystalline facet core."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.38) ** 2)
    facet = 0.04 * np.sin(2.0 * pi * u * 24.0) * np.cos(2.0 * pi * v * 24.0)
    base = _hex(base_hex)
    hot = np.array([0.94, 1.0, 1.0], dtype=np.float64)
    col = np.clip(base * (0.85 + 0.18 * core + facet)[..., None] * (1.0 - 0.35 * core[..., None]) + hot * (0.35 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.12), np.full((n, n), 0.05)))
    return col, orm, _height_to_normal(0.5 + 0.04 * facet, strength=0.8)


def _make_void_cloth_tile(seed, base_hex, dust_hex="574b68", rough_base=0.84):
    """Weathered deep-plum or indigo-teal expedition woven twill grounded in Nano Banana pbr_wool_twill."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.80, crop_margin=10)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    shade = np.clip(-macro * 0.45 + 0.20 * med, 0.0, 0.85) ** 1.35
    dust = np.clip(macro * 0.42 - 0.14 * med, 0.0, 0.38)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    albedo = tinted * (1.0 - 0.15 * shade[..., None]) * (0.98 + 0.05 * macro[..., None])
    albedo = np.clip(albedo + dust[..., None] * _hex(dust_hex) * 0.22, 0.0, 1.0)

    height = 0.50 + 0.16 * sw_norm * 0.38 + 0.95 * sw_fine + 0.05 * macro
    ao = np.clip(0.95 + 0.045 * sw_norm * 0.4 - 0.08 * shade, 0.76, 1.0)
    rough = np.clip(rough_base - 0.06 * shade + 0.05 * med - 0.03 * sw_norm * 0.35, 0.68, 0.96)
    metal = np.full((n, n), 0.015, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_saddle_leather_tile(seed, base_hex="5b3e2c"):
    """Oil-weathered dark espresso saddle leather grounded in Nano Banana pbr_saddle_leather."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.72)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 26))

    scuffs = np.zeros((n, n), dtype=np.float64)
    for _ in range(20):
        su, sv = rng.uniform(0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        scuffs += np.exp(-((du * ca + dv * sa) / rng.uniform(14.0, 48.0)) ** 2 - ((-du * sa + dv * ca) / rng.uniform(1.0, 2.3)) ** 2) * 0.32
    scuffs = np.clip(scuffs, 0.0, 0.50)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    crease = np.clip(-sw_med * 3.2 - macro * 0.25, 0.0, 0.65)
    burnish = np.clip(sw_med * 2.4 + macro * 0.28 + 0.10, 0.0, 0.36)
    ao = np.clip(0.95 - 0.16 * crease + 0.05 * sw_norm * 0.35, 0.72, 1.0)

    albedo = np.clip(
        tinted * (0.98 + 0.06 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array([0.05, 0.032, 0.016])
        + scuffs[..., None] * np.array([0.06, 0.044, 0.028]),
        0.0,
        1.0,
    )
    rough = np.clip(0.54 - 0.14 * burnish + 0.14 * crease + 0.08 * scuffs + 0.03 * med, 0.34, 0.84)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.52 + 0.14 * sw_norm * 0.45 + 0.90 * sw_fine - 0.06 * scuffs
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_hammered_brass_tile(seed, base_hex="b99153"):
    """Aged hammered brass hardware grounded in Nano Banana pbr_hammered_brass."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.82)

    macro = _tile_noise(rng, n, (2, 4, 8))
    patina = np.clip(-sw_med * 2.4 - macro * 0.28, 0.0, 0.60)
    high = np.clip(sw_med * 2.8 + 0.15, 0.0, 0.55)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.95 - 0.12 * patina + 0.04 * sw_norm * 0.35, 0.74, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.06 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.07, 0.055, 0.025])
        - patina[..., None] * np.array([0.05, 0.03, 0.02]),
        0.0,
        1.0,
    )
    rough = np.clip(0.29 + 0.18 * patina - 0.09 * high, 0.16, 0.56)
    metal = np.clip(0.88 - 0.16 * patina + 0.06 * high, 0.58, 0.96)
    height = 0.52 + 0.16 * sw_norm * 0.45 + 0.75 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass for razor-sharp chitin & cloth micro-clarity."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v18_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'chitin-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.20); c1.set_property('scale', 0.30); c1.set_property('threshold', 0.008); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'void-contrast'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.06); c2.set_property('brightness', 0.004); "
        "drw.merge_filter(f2); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}')); "
        "img.delete()"
    )
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            capture_output=True, text=True, timeout=120,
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
        try:
            tmp_out.unlink(missing_ok=True)
        except OSError:
            pass
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3): Iridescent Violet Chitin, Hero Iridescent Teal-Violet Chitin, Celadon-Sage Chevron Chitin, Bronze Fibrous Sinew
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_iridescent_chitin_tile(
        1800, base_hex="4a3e6e", shift_hex="68649a", trough_hex="221c38",
        rough_lo=0.18, rough_hi=0.35, metal_lo=0.40, metal_hi=0.66,
        ridge_freq=6.0, rib_freq=20.0, normal_strength=2.3,
    )
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_iridescent_chitin_tile(
        1801, base_hex="3f7d86", shift_hex="6ec8b8", trough_hex="3d3664",
        rough_lo=0.14, rough_hi=0.30, metal_lo=0.44, metal_hi=0.70,
        ridge_freq=5.0, rib_freq=18.0, normal_strength=2.2,
    )
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_iridescent_chitin_tile(
        1802, base_hex="7c968b", shift_hex="9ebcae", trough_hex="445258",
        rough_lo=0.28, rough_hi=0.44, metal_lo=0.18, metal_hi=0.34,
        ridge_freq=7.0, rib_freq=24.0, normal_strength=2.0,
    )
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_bronze_sinew_tile(1803, base_hex="5d4137", groove_hex="241816")

    # Middle row (4..7): Emissive Cyan Eyes, Deep Void-Obsidian Chitin, Deep-Plum Woven Cloth, Saddle Leather Harness
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_cyan_eye_glow_tile(1804, "96f8ff")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_iridescent_chitin_tile(
        1805, base_hex="353248", shift_hex="4d5a76", trough_hex="1a1826",
        rough_lo=0.24, rough_hi=0.42, metal_lo=0.28, metal_hi=0.48,
        ridge_freq=8.0, rib_freq=26.0, normal_strength=2.7,
    )
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_void_cloth_tile(1806, base_hex="3b2d4a", dust_hex="5e5070", rough_base=0.84)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_saddle_leather_tile(1807, base_hex="5c3e2c")

    # Top row (8..11): Pale Bone-Ivory Fangs/Claws, Faceted Dark Eye Bezel, Indigo-Teal Cloth Lining, Hammered Brass Hardware
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_ivory_fang_tile(1808, base_hex="cfc7d2", root_hex="786e88")
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_faceted_eye_bezel_tile(1809, base_hex="183645")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_void_cloth_tile(1810, base_hex="2a404c", dust_hex="4a6672", rough_base=0.86)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_hammered_brass_tile(1811, base_hex="bc9353")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v18_albedo.png")
    p_orm = _save(tiles_o, "v18_orm.png")
    p_normal = _save(tiles_n, "v18_normal.png")

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"PAINTED_V18_ATLAS gimp={gimp_ok} albedo={p_albedo} orm={p_orm} normal={p_normal}", flush=True)


if __name__ == "__main__":
    build_atlas()
