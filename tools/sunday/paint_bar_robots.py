"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR texture atlas generator
for the Three Art-Deco / Sci-Fi Cantina Hospitality Bar Robots.

Credit: Atelier Solaris — Marcus Korr (Team 1)

Blends all 4 Nano Banana Pro seamless PBR swatches:
  - pbr_hammered_brass.png
  - pbr_brushed_titanium.png
  - pbr_saddle_leather.png
  - pbr_wool_twill.png
plus bespoke Art-Deco culinary/hospitality enamel, velvet, filigree, cocktail-gauge,
and telemetry-dial micro-relief, finished with a GIMP 3.2 native Python-Fu GEGL pass.

Generates (under tools/sunday/textures/):
  - bar_bot_galley_{albedo,normal,orm}.png
  - bar_bot_bar_{albedo,normal,orm}.png
  - bar_bot_hatch_{albedo,normal,orm}.png

12-tile 4x3 Atlas Layout (PNG top-to-bottom -> Blender V=1..0):
  Row 0 (top):    tiles  8 (warm amber glow), 9 (Art-Deco crest/dial plate), 10 (knurled brass/copper), 11 (pearl specular glint)
  Row 1 (middle): tiles  4 (primary cyan/mint glow), 5 (apron linen/crimson velvet/teal splash), 6 (saddle leather/gasket), 7 (smoked lens glass)
  Row 2 (bottom): tiles  0 (primary chassis enamel/porcelain), 1 (brushed titanium/chrome), 2 (hammered brass/copper-gold), 3 (dark fluted gunmetal)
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

_SWATCH_CACHE = {}


def _hex(code: str) -> np.ndarray:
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


def _height_to_normal(height, strength=2.4):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_swatch(name, flatten_strength=0.82, crop_margin=6, repeat=1):
    key = (name, flatten_strength, crop_margin, repeat)
    if key in _SWATCH_CACHE:
        return _SWATCH_CACHE[key]
    path = NANO_DIR / name
    im = Image.open(path).convert("RGB")
    if crop_margin > 0:
        w0, h0 = im.size
        im = im.crop((crop_margin, crop_margin, w0 - crop_margin, h0 - crop_margin))
    if repeat > 1:
        sub = TILE // repeat
        im_s = im.resize((sub, sub), Image.Resampling.LANCZOS)
        tiled = Image.new("RGB", (TILE, TILE))
        for ry in range(repeat):
            for rx in range(repeat):
                tiled.paste(im_s, (rx * sub, ry * sub))
        im = tiled
    else:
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
    res = (flat_rgb, detail_norm, detail_med, detail_fine)
    _SWATCH_CACHE[key] = res
    return res


def _tint_swatch(sw_rgb, target_hex):
    base = _hex(target_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    return np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)


def _make_enamel_tile(seed, base_hex, accent_hex, rough_base=0.18, metal_base=0.08, pinstripe=True, rivets=False):
    """Luxury Art-Deco porcelain / piano-lacquer obsidian / architectural ceramic enamel."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.90)
    macro = _tile_noise(rng, n, (2, 4, 6))
    micro = _tile_noise(rng, n, (12, 24, 40))

    base = _hex(base_hex)
    accent = _hex(accent_hex)
    col = np.broadcast_to(base, (n, n, 3)).copy()
    col *= (0.985 + 0.025 * macro[..., None] + 0.012 * sw_med[..., None])

    seam = np.zeros((n, n), dtype=np.float64)
    inlay = np.zeros((n, n), dtype=np.float64)

    # Subtle Art-Deco panel seam lines
    for pos in (0.04, 0.50, 0.96):
        seam += np.exp(-((v - pos) / 0.0045) ** 2)
    for pos in (0.04, 0.96):
        seam += np.exp(-((u - pos) / 0.0045) ** 2)
    seam = np.clip(seam, 0.0, 1.0)

    if pinstripe:
        # Fine metallic Art-Deco accent pinstripes framing panels
        for pos in (0.068, 0.932):
            inlay += np.exp(-((v - pos) / 0.0042) ** 2)
        for pos in (0.085, 0.915):
            inlay += 0.65 * np.exp(-((v - pos) / 0.0028) ** 2)
        inlay = np.clip(inlay, 0.0, 1.0)

    rivet_h = np.zeros((n, n), dtype=np.float64)
    if rivets:
        for rx in np.linspace(0.08, 0.92, 9):
            for ry in (0.08, 0.46, 0.54, 0.92):
                d2 = ((u - rx) ** 2 + (v - ry) ** 2) / (0.011 ** 2)
                rivet_h = np.maximum(rivet_h, np.clip(1.0 - d2, 0.0, 1.0))

    col = col * (1.0 - 0.32 * seam[..., None])
    col = col * (1.0 - 0.85 * inlay[..., None]) + accent[None, None, :] * (0.85 * inlay[..., None])
    col = col * (1.0 - 0.55 * rivet_h[..., None]) + accent[None, None, :] * (0.55 * rivet_h[..., None])

    ao = np.clip(0.98 - 0.24 * seam + 0.03 * rivet_h - 0.02 * np.abs(macro), 0.68, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)

    rough = np.clip(
        rough_base + 0.025 * np.abs(macro) + 0.015 * micro + 0.16 * seam - 0.05 * inlay - 0.04 * rivet_h,
        0.09, 0.55
    )
    metal = np.clip(metal_base + 0.78 * inlay + 0.65 * rivet_h, 0.02, 0.92)
    height = 0.50 + 0.015 * macro + 0.18 * sw_fine - 0.18 * seam + 0.07 * inlay + 0.22 * rivet_h
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.9)


def _make_brushed_metal_tile(seed, base_hex, rough_base=0.22, metal_base=0.88, dark_anodized=False):
    """Brushed titanium / mirror-satin chrome / dark gunmetal grounded in Nano Banana pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.86)
    macro = _tile_noise(rng, n, (2, 4, 8))

    tinted = _tint_swatch(sw_rgb, base_hex)
    y, x = np.mgrid[0:n, 0:n]
    brush = np.sin(2.0 * pi * (y / float(n) * 96.0 + 0.15 * macro)) * 0.018

    ao = np.clip(0.97 + 0.03 * sw_norm * 0.28 - 0.03 * np.clip(-macro, 0.0, 1.0), 0.80, 1.0)
    col = np.clip(tinted * (0.98 + 0.04 * macro + brush)[..., None] * ao[..., None], 0.0, 1.0)
    if dark_anodized:
        # Subtle fluted machining lines for pedestals & joints
        flute = np.sin(2.0 * pi * (x / float(n)) * 16.0)
        col = np.clip(col * (0.94 + 0.08 * flute[..., None]), 0.0, 1.0)
        height = 0.50 + 0.08 * sw_norm * 0.30 + 0.45 * sw_fine + 0.08 * flute
        strength = 2.4
    else:
        height = 0.50 + 0.08 * sw_norm * 0.30 + 0.48 * sw_fine + 0.02 * brush
        strength = 2.0

    rough = np.clip(rough_base - 0.05 * sw_med + 0.03 * np.abs(macro), 0.12, 0.48)
    metal = np.clip(metal_base + 0.05 * sw_med, 0.55, 0.96)
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=strength)


def _make_hammered_brass_tile(seed, base_hex, rough_base=0.24, knurled=False):
    """Burnished hammered brass / brushed rose-copper-gold grounded in Nano Banana pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.80)
    macro = _tile_noise(rng, n, (2, 4, 8))

    tinted = _tint_swatch(sw_rgb, base_hex)
    ao = np.clip(0.95 + 0.05 * sw_norm * 0.35 - 0.04 * np.clip(-macro, 0.0, 1.0), 0.74, 1.0)
    col = np.clip(tinted * (0.98 + 0.05 * macro[..., None]) * ao[..., None], 0.0, 1.0)

    if knurled:
        y, x = np.mgrid[0:n, 0:n] / float(n)
        diamond = np.sin(2.0 * pi * (x * 42.0 + y * 42.0)) * np.sin(2.0 * pi * (x * 42.0 - y * 42.0))
        ao = np.clip(ao * (0.90 + 0.12 * diamond), 0.65, 1.0)
        col = np.clip(col * (0.92 + 0.10 * diamond[..., None]), 0.0, 1.0)
        height = 0.50 + 0.09 * sw_norm * 0.30 + 0.35 * sw_fine + 0.16 * diamond
        rough = np.clip(rough_base + 0.05 - 0.05 * diamond - 0.04 * sw_med, 0.16, 0.44)
        strength = 3.0
    else:
        height = 0.50 + 0.12 * sw_norm * 0.38 + 0.55 * sw_fine + 0.03 * macro
        rough = np.clip(rough_base - 0.06 * sw_med + 0.035 * np.abs(macro), 0.14, 0.42)
        strength = 2.6

    metal = np.clip(0.89 + 0.05 * sw_med, 0.76, 0.96)
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=strength)


def _make_fabric_tile(seed, base_hex, mode="linen"):
    """Stitched chef linen / plush crimson velvet / waterproof riveted splash-apron using Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, crop_margin=8, repeat=2)
    macro = _tile_noise(rng, n, (2, 4, 6))
    tinted = _tint_swatch(sw_rgb, base_hex)

    if mode == "linen":
        # Crisp starched culinary linen with subtle double-stitched gold hem borders
        pleat = np.sin(2.0 * pi * u * 16.0) * 0.035
        stitch = np.exp(-((v - 0.08) / 0.004) ** 2) + np.exp(-((v - 0.92) / 0.004) ** 2)
        stitch *= (0.5 + 0.5 * np.sign(np.sin(2.0 * pi * u * 44.0)))
        col = tinted * (0.98 + 0.03 * macro[..., None] + pleat[..., None])
        gold = _hex("d4a459")
        col = np.clip(col * (1.0 - 0.7 * stitch[..., None]) + gold[None, None, :] * (0.7 * stitch[..., None]), 0.0, 1.0)
        ao = np.clip(0.96 + 0.03 * sw_norm * 0.30 + 0.03 * pleat, 0.80, 1.0)
        rough = np.clip(0.80 - 0.03 * pleat + 0.03 * np.abs(macro), 0.68, 0.92)
        metal = np.clip(0.01 + 0.45 * stitch, 0.01, 0.50)
        height = 0.50 + 0.09 * sw_norm * 0.32 + 0.52 * sw_fine + 0.05 * pleat + 0.08 * stitch
        return np.clip(col * ao[..., None], 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.1)

    if mode == "velvet":
        # Rich luxury crimson-ruby velvet with soft directional plush sheen
        plush = np.clip(0.5 + 0.5 * _tile_noise(rng, n, (2, 3, 5)), 0.0, 1.0)
        hi = _hex("cc3246")
        col = tinted * (0.88 + 0.14 * plush[..., None]) + hi[None, None, :] * (0.16 * (plush ** 1.8)[..., None])
        ao = np.clip(0.94 + 0.04 * sw_norm * 0.25 - 0.06 * (1.0 - plush), 0.74, 1.0)
        rough = np.clip(0.72 - 0.10 * plush + 0.03 * np.abs(sw_med), 0.52, 0.86)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        height = 0.50 + 0.07 * sw_norm * 0.28 + 0.40 * sw_fine + 0.05 * plush
        return np.clip(col * ao[..., None], 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.8)

    # mode == "splash_apron": heavy waterproof dark-teal riveted ballistic splash-apron
    rib = np.sin(2.0 * pi * v * 20.0) * 0.05
    rivets = np.zeros((n, n), dtype=np.float64)
    for rx in (0.08, 0.92):
        for ry in np.linspace(0.08, 0.92, 8):
            d2 = ((u - rx) ** 2 + (v - ry) ** 2) / (0.014 ** 2)
            rivets = np.maximum(rivets, np.clip(1.0 - d2, 0.0, 1.0))
    brass = _hex("cf8b4f")
    col = tinted * (0.96 + 0.05 * macro[..., None] + rib[..., None])
    col = col * (1.0 - 0.85 * rivets[..., None]) + brass[None, None, :] * (0.85 * rivets[..., None])
    ao = np.clip(0.95 + 0.04 * rib + 0.03 * sw_norm * 0.25, 0.76, 1.0)
    rough = np.clip(0.46 - 0.06 * rib - 0.22 * rivets + 0.03 * np.abs(macro), 0.20, 0.64)
    metal = np.clip(0.08 + 0.78 * rivets, 0.06, 0.90)
    height = 0.50 + 0.08 * sw_norm * 0.30 + 0.42 * sw_fine + 0.09 * rib + 0.24 * rivets
    return np.clip(col * ao[..., None], 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


def _make_leather_tile(seed, base_hex):
    """Stitched full-grain saddle leather grounded in Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.78)
    macro = _tile_noise(rng, n, (2, 4, 6))
    tinted = _tint_swatch(sw_rgb, base_hex)

    crease = np.clip(-sw_med * 2.8 - macro * 0.20, 0.0, 0.58)
    burnish = np.clip(sw_med * 2.0 + macro * 0.20 + 0.08, 0.0, 0.30)
    ao = np.clip(0.95 - 0.14 * crease + 0.04 * sw_norm * 0.30, 0.72, 1.0)

    col = np.clip(tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None] + burnish[..., None] * np.array([0.05, 0.035, 0.02]), 0.0, 1.0)
    rough = np.clip(0.48 - 0.12 * burnish + 0.14 * crease, 0.30, 0.74)
    metal = np.full((n, n), 0.04, dtype=np.float64)
    height = 0.52 + 0.14 * sw_norm * 0.42 + 0.78 * sw_fine
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_lens_glass_tile(seed, tint_hex="0c1b29"):
    """Deep dark sapphire-obsidian multi-coated optical lens glass."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    rings = np.exp(-((r - 0.34) / 0.015) ** 2) * 0.25 + np.exp(-((r - 0.22) / 0.012) ** 2) * 0.18
    base = _hex(tint_hex)
    coat = np.array([0.14, 0.36, 0.46], dtype=np.float64)
    col = np.clip(base[None, None, :] + coat[None, None, :] * (rings + 0.12 * np.exp(-(r / 0.35) ** 2))[..., None], 0.0, 1.0)
    ao = np.ones((n, n), dtype=np.float64)
    rough = np.full((n, n), 0.06, dtype=np.float64)
    metal = np.full((n, n), 0.28, dtype=np.float64)
    return col, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.02 * rings, strength=0.5)


def _make_glow_tile(base_hex, hot_hex="ffffff"):
    """Luminous optical iris / suction ring / amber decanter glow texture."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    r = np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2)
    core = np.exp(-(r / 0.38) ** 2)
    base = _hex(base_hex)
    hot = _hex(hot_hex)
    col = np.clip(base[None, None, :] * (0.86 + 0.14 * core[..., None]) * (1.0 - 0.36 * core[..., None]) + hot[None, None, :] * (0.36 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.05)))
    return col, orm, _height_to_normal(0.5 + 0.02 * core, strength=0.4)


def _make_artdeco_crest_tile(seed, variant):
    """Bespoke Art-Deco engraved sunburst / culinary emblem / pressure-dial faceplate (Tile 9)."""
    n = TILE
    if variant == "galley":
        base_col, orm, _ = _make_enamel_tile(seed, "efe5d0", "d9a654", rough_base=0.18, metal_base=0.06, pinstripe=False)
        trim_col = _hex("dca856")
    elif variant == "bar":
        base_col, orm, _ = _make_enamel_tile(seed, "191f2a", "d4864e", rough_base=0.15, metal_base=0.18, pinstripe=False)
        trim_col = _hex("da8e54")
    else:
        base_col, orm, _ = _make_brushed_metal_tile(seed, "b8c6cf", rough_base=0.25, metal_base=0.84)
        trim_col = _hex("c77c45")

    mask = np.zeros((n, n), dtype=np.float32)
    cx, cy = n // 2, n // 2

    if variant == "galley":
        # Art-Deco sunburst culinary medallion + fine scalloped rings
        cv2.circle(mask, (cx, cy), int(n * 0.40), 1.0, 6, cv2.LINE_AA)
        cv2.circle(mask, (cx, cy), int(n * 0.34), 1.0, 3, cv2.LINE_AA)
        for k in range(16):
            a = k * 2.0 * pi / 16.0
            r0 = n * (0.14 if k % 2 == 0 else 0.21)
            r1 = n * 0.33
            cv2.line(mask, (int(cx + r0 * cos(a)), int(cy + r0 * sin(a))),
                     (int(cx + r1 * cos(a)), int(cy + r1 * sin(a))), 1.0, 4 if k % 2 == 0 else 2, cv2.LINE_AA)
        # Central 5-point culinary star
        pts = []
        for k in range(10):
            a = -pi / 2.0 + k * pi / 5.0
            rr = n * (0.13 if k % 2 == 0 else 0.055)
            pts.append([int(cx + rr * cos(a)), int(cy + rr * sin(a))])
        cv2.fillPoly(mask, [np.array(pts, dtype=np.int32)], 1.0)
    elif variant == "bar":
        # Luxury Art-Deco stepped fan & chevron tuxedo breastplate filigree
        for step in range(4):
            pad = int(n * (0.06 + step * 0.045))
            cv2.rectangle(mask, (pad, pad), (n - pad, n - pad), 1.0, 4 if step == 0 else 2, cv2.LINE_AA)
        for k in range(-6, 7):
            x1 = int(cx + k * n * 0.065)
            cv2.line(mask, (cx, int(n * 0.86)), (x1, int(n * 0.14)), 1.0, 3, cv2.LINE_AA)
        cv2.circle(mask, (cx, int(n * 0.86)), int(n * 0.12), 1.0, -1, cv2.LINE_AA)
    else:
        # Dish-Hatch precision pressure / sanitation telemetry gauge dial
        cv2.circle(mask, (cx, cy), int(n * 0.42), 1.0, 8, cv2.LINE_AA)
        cv2.circle(mask, (cx, cy), int(n * 0.36), 1.0, 3, cv2.LINE_AA)
        for k in range(24):
            a = -pi * 0.75 + k * (1.5 * pi / 23.0)
            r0 = n * (0.27 if k % 4 == 0 else 0.31)
            r1 = n * 0.36
            cv2.line(mask, (int(cx + r0 * cos(a)), int(cy + r0 * sin(a))),
                     (int(cx + r1 * cos(a)), int(cy + r1 * sin(a))), 1.0, 4 if k % 4 == 0 else 2, cv2.LINE_AA)
        # Dial needle
        cv2.line(mask, (cx, cy), (int(cx + n * 0.25 * cos(-0.55)), int(cy + n * 0.25 * sin(-0.55))), 1.0, 6, cv2.LINE_AA)
        cv2.circle(mask, (cx, cy), int(n * 0.05), 1.0, -1, cv2.LINE_AA)

    emb = cv2.GaussianBlur(mask, (3, 3), 0.75).astype(np.float64)
    col = np.clip(base_col * (1.0 - 0.88 * emb[..., None]) + trim_col[None, None, :] * (0.88 * emb[..., None]), 0.0, 1.0)
    ao = np.clip(orm[..., 0] * (1.0 - 0.08 * emb) + 0.04 * emb, 0.70, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.65 * emb) + 0.20 * emb, 0.12, 0.55)
    metal = np.clip(orm[..., 2] * (1.0 - 0.75 * emb) + 0.90 * emb, 0.06, 0.95)
    height = 0.50 + 0.24 * emb
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _gimp_enhance(path_albedo: Path) -> bool:
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass for crisp metallic & porcelain specular micro-clarity."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name(path_albedo.stem + "_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'artdeco-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.05); c1.set_property('scale', 0.26); c1.set_property('threshold', 0.006); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'hospitality-polish'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.04); c2.set_property('brightness', 0.004); "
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


def _save_atlas(name: str, tiles):
    # Blender V=0..1 maps PNG bottom-to-top: row 2 = tiles 0..3, row 1 = tiles 4..7, row 0 = tiles 8..11
    def _assemble(idx):
        rows = [
            np.hstack([tiles[t][idx] for t in (8, 9, 10, 11)]),
            np.hstack([tiles[t][idx] for t in (4, 5, 6, 7)]),
            np.hstack([tiles[t][idx] for t in (0, 1, 2, 3)]),
        ]
        return np.clip(np.vstack(rows) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    p_albedo = OUT_DIR / f"{name}_albedo.png"
    p_orm = OUT_DIR / f"{name}_orm.png"
    p_normal = OUT_DIR / f"{name}_normal.png"

    Image.fromarray(_assemble(0), mode="RGB").save(p_albedo, format="PNG", optimize=True)
    Image.fromarray(_assemble(1), mode="RGB").save(p_orm, format="PNG", optimize=True)
    Image.fromarray(_assemble(2), mode="RGB").save(p_normal, format="PNG", optimize=True)

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"[PAINT] {name}: saved 2048x1536 Albedo+ORM+Normal (GIMP 3.2 GEGL={'OK' if gimp_ok else 'SKIP'})", flush=True)


def build_all():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. GALLEY CHEF AUTOMATON — Glazed Ivory Porcelain + Hammered Brass + Cream Linen & Cognac Leather
    galley = [None] * 12
    galley[0] = _make_enamel_tile(100, "f3e8d2", "d9a34c", rough_base=0.16, metal_base=0.05, pinstripe=True)
    galley[1] = _make_brushed_metal_tile(101, "d3d8dc", rough_base=0.20, metal_base=0.89)
    galley[2] = _make_hammered_brass_tile(102, "dfa54c", rough_base=0.21, knurled=False)
    galley[3] = _make_brushed_metal_tile(103, "232730", rough_base=0.33, metal_base=0.70, dark_anodized=True)
    galley[4] = _make_glow_tile("20d4ff", "a8f4ff")
    galley[5] = _make_fabric_tile(105, "f5ecd9", mode="linen")
    galley[6] = _make_leather_tile(106, "854826")
    galley[7] = _make_lens_glass_tile(107, "06121e")
    galley[8] = _make_glow_tile("ff9a1f", "ffe09a")
    galley[9] = _make_artdeco_crest_tile(109, "galley")
    galley[10] = _make_hammered_brass_tile(110, "d19642", rough_base=0.23, knurled=True)
    galley[11] = _make_glow_tile("f6fbff", "ffffff")
    _save_atlas("bar_bot_galley", galley)

    # 2. BAR MIXOLOGIST AUTOMATON — Midnight Obsidian Enamel + Brushed Copper-Gold + Crimson Velvet
    bar = [None] * 12
    bar[0] = _make_enamel_tile(200, "202736", "de8c4e", rough_base=0.14, metal_base=0.22, pinstripe=True)
    bar[1] = _make_brushed_metal_tile(201, "dce2ea", rough_base=0.16, metal_base=0.92)
    bar[2] = _make_hammered_brass_tile(202, "dd864a", rough_base=0.20, knurled=False)
    bar[3] = _make_brushed_metal_tile(203, "2a3342", rough_base=0.30, metal_base=0.76, dark_anodized=True)
    bar[4] = _make_glow_tile("22eeae", "a8ffe2")
    bar[5] = _make_fabric_tile(205, "b81d2e", mode="velvet")
    bar[6] = _make_leather_tile(206, "522a1d")
    bar[7] = _make_lens_glass_tile(207, "06131c")
    bar[8] = _make_glow_tile("ff8e16", "ffd98a")
    bar[9] = _make_artdeco_crest_tile(209, "bar")
    bar[10] = _make_hammered_brass_tile(210, "cf783e", rough_base=0.22, knurled=True)
    bar[11] = _make_glow_tile("f6fff9", "ffffff")
    _save_atlas("bar_bot_bar", bar)

    # 3. DISH-HATCH STEWARD AUTOMATON — Brushed Titanium + Seafoam-Teal Enamel + Riveted Splash-Apron
    hatch = [None] * 12
    hatch[0] = _make_enamel_tile(300, "34888b", "d28248", rough_base=0.23, metal_base=0.17, pinstripe=True, rivets=True)
    hatch[1] = _make_brushed_metal_tile(301, "d0dae2", rough_base=0.22, metal_base=0.90)
    hatch[2] = _make_hammered_brass_tile(302, "cf7e45", rough_base=0.24, knurled=False)
    hatch[3] = _make_brushed_metal_tile(303, "25333f", rough_base=0.32, metal_base=0.78, dark_anodized=True)
    hatch[4] = _make_glow_tile("1de4ff", "a8f8ff")
    hatch[5] = _make_fabric_tile(305, "19535c", mode="splash_apron")
    hatch[6] = _make_leather_tile(306, "283a45")
    hatch[7] = _make_lens_glass_tile(307, "051520")
    hatch[8] = _make_glow_tile("ff9e24", "ffe2a0")
    hatch[9] = _make_artdeco_crest_tile(309, "hatch")
    hatch[10] = _make_hammered_brass_tile(310, "c4733d", rough_base=0.25, knurled=True)
    hatch[11] = _make_glow_tile("f0fcff", "ffffff")
    _save_atlas("bar_bot_hatch", hatch)


if __name__ == "__main__":
    build_all()
