"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #33 Prophet Alcyone ("The Orbit-Seer").

Team 1 — Atelier Solaris (Marcus Korr)
"Her three rings predict the rare alignment of the outer ports."

Blends Nano Banana Pro seamless PBR swatches (`pbr_wool_twill.png`, `pbr_hammered_brass.png`,
`pbr_saddle_leather.png`) + bespoke celestial constellation gold embroidery, cosmic sapphire
nebula planetary glass, subtle starfield void-velvet lining, and a GIMP 3.2 GEGL look-dev pass.

Generates:
    tools/sunday/textures/v33_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v33_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v33_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender V=1..0):
    Row 0 (top):    tiles  8 (pale periwinkle hand skin), 9 (cosmic sapphire orb glass), 10 (starfield void lining), 11 (moonlit pearl silver)
    Row 1 (middle): tiles  4 (emissive sapphire glow),    5 (satin deep-violet alloy),    6 (deep plum-indigo cloth),  7 (midnight saddle leather)
    Row 2 (bottom): tiles  0 (starry midnight wool-velvet), 1 (gold constellation brocade), 2 (burnished antique gold), 3 (matte indigo seer mask)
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


def _height_to_normal(height, strength=2.8):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_swatch(name, flatten_strength=0.78, crop_margin=0, repeat=1):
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
    return flat_rgb, detail_norm, detail_med, detail_fine


def _draw_stars(rng, n, count, min_r=0.7, max_r=2.1, intensity=0.65, tint=(0.78, 0.86, 1.0)):
    """Subtle tasteful pinpoint stardust & faint micro-constellation sparkles."""
    layer = np.zeros((n, n), dtype=np.float64)
    y, x = np.mgrid[0:n, 0:n]
    for _ in range(count):
        sx = rng.uniform(4, n - 4)
        sy = rng.uniform(4, n - 4)
        sr = rng.uniform(min_r, max_r)
        br = rng.uniform(0.30, 1.0) * intensity
        dx = x - sx
        dy = y - sy
        r2 = dx * dx + dy * dy
        spot = np.exp(-r2 / (2.0 * sr * sr))
        if sr > 1.35:
            # Tiny delicate 4-point celestial cross twinkle on hero stars
            cross = (
                np.exp(-(dx * dx) / (sr * sr * 4.5) - (dy * dy) / 0.45)
                + np.exp(-(dy * dy) / (sr * sr * 4.5) - (dx * dx) / 0.45)
            ) * 0.42
            spot = np.maximum(spot, cross)
        layer += spot * br
    layer = np.clip(layer, 0.0, 1.0)
    return layer[..., None] * np.array(tint, dtype=np.float64)[None, None, :], layer


def _make_starry_wool_tile(seed, base_hex="24224f", highlight_hex="38356e", star_count=125, star_intensity=0.52, rough_base=0.84, normal_strength=1.85):
    """Fine luxury royal midnight-indigo & twilight-plum woven wool-velvet grounded in 2x2-tiled Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, crop_margin=10, repeat=2)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    nebula = np.clip(0.5 + 0.5 * _tile_noise(rng, n, (2, 3, 5)), 0.0, 1.0) ** 1.65

    base = _hex(base_hex)
    hi = _hex(highlight_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    # Fine plush velvet twilight sheen across broad folds + subtle stardust
    sheen = np.clip(0.30 * nebula + 0.14 * (macro + 0.5), 0.0, 0.44)
    albedo = tinted * (1.0 - sheen[..., None]) + hi[None, None, :] * sheen[..., None]
    albedo *= (0.97 + 0.05 * macro[..., None] + 0.025 * sw_norm[..., None] * 0.30)

    star_rgb, star_mask = _draw_stars(rng, n, star_count, 0.60, 1.65, star_intensity, tint=(0.82, 0.89, 1.0))
    albedo = np.clip(albedo + star_rgb * 0.62, 0.0, 1.0)

    ao = np.clip(0.96 + 0.032 * sw_norm * 0.35 - 0.06 * np.clip(-macro, 0.0, 1.0), 0.78, 1.0)
    albedo = np.clip(albedo * (0.30 + 0.70 * ao[..., None]), 0.0, 1.0)
    rough = np.clip(rough_base - 0.06 * sheen - 0.16 * star_mask + 0.035 * med - 0.02 * sw_norm * 0.30, 0.56, 0.94)
    metal = np.clip(0.015 + 0.20 * star_mask, 0.01, 0.26)
    height = 0.50 + 0.09 * sw_norm * 0.32 + 0.55 * sw_fine + 0.04 * macro + 0.03 * star_mask
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=normal_strength)


def _make_gold_constellation_brocade_tile(seed, base_hex="2a2554"):
    """Bespoke star-woven midnight-indigo cloth with crisp antique-gold constellation embroidery & astrolabe motifs.

    Designed specifically for Prophet Alcyone's front ceremonial `Sash`, V-neck lapels, and gown/mantle borders:
      - Twin antique-gold geometric edge rails at u=0.07..0.11 & u=0.89..0.93
      - Centerline celestial alignment motif (u=0.50): upper diamond star (v=0.22), central triple-orbit
        astrolabe compass (v=0.50), lower elongated star-spear & constellation lines (v=0.78),
        mirroring SourceCrops/33.jpg!
    """
    albedo, orm, _ = _make_starry_wool_tile(seed, base_hex=base_hex, highlight_hex="443b7c", star_count=110, star_intensity=0.45, rough_base=0.82)
    n = TILE
    gold_mask = np.zeros((n, n), dtype=np.float32)

    def _line(p0, p1, thick=2):
        cv2.line(gold_mask, (int(p0[0] * n), int(p0[1] * n)), (int(p1[0] * n), int(p1[1] * n)), 1.0, thick, cv2.LINE_AA)

    def _circle(c, r, thick=2):
        cv2.circle(gold_mask, (int(c[0] * n), int(c[1] * n)), int(r * n), 1.0, thick, cv2.LINE_AA)

    def _ellipse(c, axes, angle, thick=2):
        cv2.ellipse(gold_mask, (int(c[0] * n), int(c[1] * n)), (int(axes[0] * n), int(axes[1] * n)), angle, 0, 360, 1.0, thick, cv2.LINE_AA)

    def _star(cx, cy, r_maj, r_min):
        _line((cx, cy - r_maj), (cx, cy + r_maj), 3)
        _line((cx - r_maj * 0.65, cy), (cx + r_maj * 0.65, cy), 2)
        _line((cx - r_min, cy - r_min), (cx + r_min, cy + r_min), 1)
        _line((cx + r_min, cy - r_min), (cx - r_min, cy + r_min), 1)
        cv2.circle(gold_mask, (int(cx * n), int(cy * n)), max(2, int(r_min * 0.45 * n)), 1.0, -1, cv2.LINE_AA)

    # Twin vertical gold brocade border rails (frame Sash, lapels & robe edges cleanly!)
    for ux in (0.065, 0.098, 0.902, 0.935):
        _line((ux, 0.0), (ux, 1.0), 3 if ux in (0.065, 0.935) else 2)
    # Delicate zig-zag celestial chevron lace inside outer border band
    for j in range(16):
        y0, y1 = j / 16.0, (j + 0.5) / 16.0
        y2 = (j + 1.0) / 16.0
        _line((0.065, y0), (0.098, y1), 1)
        _line((0.098, y1), (0.065, y2), 1)
        _line((0.935, y0), (0.902, y1), 1)
        _line((0.902, y1), (0.935, y2), 1)

    # Fine central vertical meridian thread & paired framing constellation arcs
    _line((0.50, 0.03), (0.50, 0.97), 2)
    for sx in (-1.0, 1.0):
        _line((0.50 + sx * 0.24, 0.04), (0.50 + sx * 0.16, 0.34), 2)
        _line((0.50 + sx * 0.16, 0.34), (0.50 + sx * 0.26, 0.66), 2)
        _line((0.50 + sx * 0.26, 0.66), (0.50 + sx * 0.04, 0.95), 2)
        # Diagonal fine celestial sightlines
        _line((0.50, 0.16), (0.50 + sx * 0.30, 0.28), 1)
        _line((0.50, 0.50), (0.50 + sx * 0.32, 0.38), 1)
        _line((0.50, 0.50), (0.50 + sx * 0.32, 0.64), 1)
        _line((0.50, 0.78), (0.50 + sx * 0.28, 0.86), 1)

    # Upper ceremonial diamond-arch star (near belt)
    _line((0.50, 0.08), (0.64, 0.20), 2)
    _line((0.64, 0.20), (0.50, 0.32), 2)
    _line((0.50, 0.32), (0.36, 0.20), 2)
    _line((0.36, 0.20), (0.50, 0.08), 2)
    _star(0.50, 0.20, 0.068, 0.026)

    # Hero Center Triple-Orbit Astrolabe Motif (Alcyone's three rings!)
    _circle((0.50, 0.50), 0.135, 2)
    _ellipse((0.50, 0.50), (0.21, 0.075), 24.0, 2)
    _ellipse((0.50, 0.50), (0.21, 0.075), -24.0, 2)
    _star(0.50, 0.50, 0.090, 0.036)

    # Lower ceremonial pointed star-spire diamond (matches bottom of Alcyone's stole in 33.jpg!)
    _line((0.50, 0.65), (0.68, 0.79), 2)
    _line((0.68, 0.79), (0.50, 0.94), 3)
    _line((0.50, 0.94), (0.32, 0.79), 3)
    _line((0.32, 0.79), (0.50, 0.65), 2)
    _star(0.50, 0.79, 0.082, 0.032)

    # Constellation dot nodes along intersections
    for px, py in ((0.28, 0.18), (0.72, 0.18), (0.22, 0.42), (0.78, 0.42), (0.24, 0.68), (0.76, 0.68), (0.34, 0.88), (0.66, 0.88)):
        cv2.circle(gold_mask, (int(px * n), int(py * n)), 4, 1.0, -1, cv2.LINE_AA)

    # Soften embroidery threads slightly for realistic stitched satin gold relief
    gold_soft = cv2.GaussianBlur(gold_mask, (3, 3), 0.75).astype(np.float64)
    gold_col = _hex("d7b670")
    gold_hi = _hex("eed493")
    y, x = np.mgrid[0:n, 0:n]
    stitch = 0.88 + 0.12 * np.sin(2.0 * pi * (x * 0.16 + y * 0.16))
    thread_rgb = (gold_col * 0.72 + gold_hi * 0.28)[None, None, :] * stitch[..., None]

    albedo = np.clip(albedo * (1.0 - gold_soft[..., None]) + thread_rgb * gold_soft[..., None], 0.0, 1.0)
    ao = np.clip(orm[..., 0] * (1.0 - 0.10 * cv2.GaussianBlur(gold_mask, (7, 7), 1.8) + 0.12 * gold_soft), 0.72, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - gold_soft) + 0.34 * gold_soft, 0.28, 0.94)
    metal = np.clip(orm[..., 2] * (1.0 - gold_soft) + 0.74 * gold_soft, 0.01, 0.82)

    _, sw_norm, _, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, crop_margin=10, repeat=2)
    height = 0.48 + 0.09 * sw_norm * 0.30 + 0.45 * sw_fine + 0.22 * gold_soft
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_burnished_gold_tile(seed, base_hex="c9a45f"):
    """Warm burnished antique celestial gold grounded in Nano Banana pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.84)

    macro = _tile_noise(rng, n, (2, 4, 8))
    patina = np.clip(-sw_med * 2.2 - macro * 0.24, 0.0, 0.55)
    high = np.clip(sw_med * 2.6 + 0.18, 0.0, 0.58)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.96 - 0.10 * patina + 0.04 * sw_norm * 0.35, 0.78, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.08, 0.065, 0.032])
        - patina[..., None] * np.array([0.04, 0.03, 0.025]),
        0.0,
        1.0,
    )
    rough = np.clip(0.26 + 0.15 * patina - 0.08 * high, 0.16, 0.48)
    metal = np.clip(0.90 - 0.12 * patina + 0.05 * high, 0.68, 0.96)
    height = 0.52 + 0.14 * sw_norm * 0.42 + 0.65 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_seer_mask_tile(seed, base_hex="211f42", sheen_hex="342e66"):
    """Sculpted matte dark-indigo/obsidian ceremonial seer veil/mask with fine diagonal weave & soft violet sheen."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    _, sw_norm, _, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.88, crop_margin=16)
    macro = _tile_noise(rng, n, (2, 4, 7))
    med = _tile_noise(rng, n, (10, 18, 30))

    # Subtle vertical shadow gradient: deeper obsidian shadow across upper brow (v < 0.42),
    # rich sculpted midnight-indigo veil on lower face mask (v > 0.48)
    brow_shadow = np.clip((0.46 - v) / 0.30, 0.0, 1.0)
    brow_shadow = brow_shadow * brow_shadow * (3.0 - 2.0 * brow_shadow)

    base = _hex(base_hex)
    sheen = _hex(sheen_hex)
    deep = _hex("100f24")

    # Fine ceremonial chevron micro-fluting on the lower indigo mask
    chevron = 0.5 + 0.5 * np.sin(2.0 * pi * (np.abs(u - 0.5) * 18.0 + v * 10.0))
    col = base[None, None, :] * (1.0 - 0.28 * chevron[..., None]) + sheen[None, None, :] * (0.28 * chevron[..., None])
    col = col * (1.0 - 0.62 * brow_shadow[..., None]) + deep[None, None, :] * (0.62 * brow_shadow[..., None])
    col = np.clip(col * (0.97 + 0.04 * macro[..., None] + 0.03 * sw_norm[..., None] * 0.35), 0.0, 1.0)

    ao = np.clip(0.96 - 0.14 * brow_shadow + 0.03 * sw_norm * 0.3, 0.76, 1.0)
    rough = np.clip(0.56 + 0.18 * brow_shadow + 0.04 * med - 0.05 * chevron, 0.42, 0.84)
    metal = np.clip(0.14 * (1.0 - brow_shadow) + 0.04 * chevron, 0.02, 0.22)
    height = 0.50 + 0.06 * sw_norm * 0.30 + 0.45 * sw_fine + 0.03 * chevron
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_sapphire_glow_tile(seed, base_hex="78b2ff"):
    """Dignified luminous sapphire-violet starlight emission map (Gaze eyes, belt star core, tiny orrery glints)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.36) ** 2)
    base = _hex(base_hex)
    hot = np.array([0.86, 0.94, 1.0], dtype=np.float64)
    col = np.clip(base * (0.82 + 0.20 * core)[..., None] * (1.0 - 0.32 * core[..., None]) + hot * (0.32 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.16), np.full((n, n), 0.08)))
    return col, orm, _height_to_normal(0.5 + 0.03 * core, strength=0.6)


def _make_violet_alloy_tile(seed, base_hex="352e5c"):
    """Subdued satin deep-violet / blued-obsidian alloy (secondary orbit ring & obsidian staff shaft)."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.88)
    macro = _tile_noise(rng, n, (2, 4, 8))

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.95 + 0.04 * sw_norm * 0.35, 0.80, 1.0)
    albedo = np.clip(tinted * (0.96 + 0.06 * macro[..., None]) * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.36 - 0.06 * sw_med + 0.04 * macro, 0.24, 0.52)
    metal = np.clip(0.62 + 0.08 * sw_med, 0.45, 0.78)
    height = 0.50 + 0.10 * sw_norm * 0.35 + 0.45 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _make_saddle_leather_tile(seed, base_hex="2a253f"):
    """Dark indigo-charcoal embossed saddle leather grounded in Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.76)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 26))

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    crease = np.clip(-sw_med * 3.0 - macro * 0.22, 0.0, 0.62)
    burnish = np.clip(sw_med * 2.2 + macro * 0.24 + 0.10, 0.0, 0.34)
    ao = np.clip(0.95 - 0.15 * crease + 0.05 * sw_norm * 0.35, 0.72, 1.0)

    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + burnish[..., None] * np.array([0.04, 0.04, 0.07]),
        0.0,
        1.0,
    )
    rough = np.clip(0.52 - 0.12 * burnish + 0.14 * crease + 0.03 * med, 0.34, 0.80)
    metal = np.full((n, n), 0.03, dtype=np.float64)
    height = 0.52 + 0.14 * sw_norm * 0.44 + 0.85 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.3)


def _make_alien_hand_skin_tile(seed, base_hex="8fa4cf", shadow_hex="6e81b0"):
    """Smooth cool periwinkle-lavender-blue alien skin matching Alcyone's hands in SourceCrops/33.jpg."""
    rng = np.random.default_rng(seed)
    n = TILE
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 22, 36))
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.65).astype(np.float64)

    base = _hex(base_hex)
    shad = _hex(shadow_hex)
    m = np.clip(0.5 + 0.35 * macro + 0.15 * med, 0.0, 1.0)
    albedo = np.clip(shad * (1.0 - m[..., None]) + base * m[..., None] + 0.014 * pores[..., None], 0.0, 1.0)
    ao = np.clip(0.97 + 0.025 * macro, 0.88, 1.0)
    rough = np.clip(0.52 + 0.05 * med + 0.02 * pores, 0.42, 0.66)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.035 * macro + 0.025 * med + 0.018 * pores
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.4)


def _make_cosmic_sapphire_orb_tile(seed):
    """Deep glossy cosmic sapphire-cerulean planetary glass with swirling nebula glow & pinpoint stars (Staff Orb & Belt Gem)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    swirl = _tile_noise(rng, n, (2, 4, 8))
    cloud = _tile_noise(rng, n, (3, 6, 12))
    band = np.sin(2.0 * pi * (v * 2.5 + 0.25 * swirl)) * 0.5 + 0.5

    deep = _hex("163063")
    mid = _hex("3267b5")
    bright = _hex("84c6ff")

    t1 = np.clip(0.45 * band + 0.35 * (cloud * 0.5 + 0.5) + 0.20, 0.0, 1.0)
    albedo = deep * (1.0 - t1[..., None]) + mid * t1[..., None]
    glow_patch = np.clip(0.5 * swirl + 0.5 * cloud, 0.0, 1.0) ** 1.8
    albedo = np.clip(albedo + bright[None, None, :] * glow_patch[..., None] * 0.55, 0.0, 1.0)

    star_rgb, star_mask = _draw_stars(rng, n, 65, 0.7, 2.2, 0.85, tint=(0.90, 0.96, 1.0))
    albedo = np.clip(albedo + star_rgb * 0.85, 0.0, 1.0)

    ao = np.ones((n, n), dtype=np.float64)
    rough = np.clip(0.10 + 0.04 * np.abs(cloud) - 0.03 * star_mask, 0.06, 0.18)
    metal = np.full((n, n), 0.18, dtype=np.float64)
    height = 0.50 + 0.02 * swirl
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=0.6)


def _make_pearl_silver_tile(seed, base_hex="cbd4ec"):
    """Lustrous moonlit antique silver-pearl (Orbiting planetary moon beads & chest V-plastron satin)."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.90)
    macro = _tile_noise(rng, n, (2, 4, 8))

    base = _hex(base_hex)
    albedo = np.clip(base[None, None, :] * (0.95 + 0.05 * macro[..., None] + 0.03 * sw_norm[..., None] * 0.35), 0.0, 1.0)
    ao = np.clip(0.97 + 0.025 * sw_norm * 0.3, 0.88, 1.0)
    rough = np.clip(0.26 + 0.06 * np.abs(macro) - 0.04 * sw_med, 0.16, 0.40)
    metal = np.clip(0.68 + 0.08 * sw_med, 0.52, 0.82)
    height = 0.50 + 0.06 * sw_norm * 0.35 + 0.35 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.5)


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass for crisp celestial weave & antique-gold clarity."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v33_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'celestial-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.15); c1.set_property('scale', 0.28); c1.set_property('threshold', 0.008); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'void-contrast'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.05); c2.set_property('brightness', 0.005); "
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


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles = [None] * 12
    tiles[0] = _make_starry_wool_tile(3300, base_hex="252452", highlight_hex="3b3873", star_count=135, star_intensity=0.50, rough_base=0.84, normal_strength=1.80)
    tiles[1] = _make_gold_constellation_brocade_tile(3301, base_hex="23224c")
    tiles[2] = _make_burnished_gold_tile(3302, base_hex="cfa963")
    tiles[3] = _make_seer_mask_tile(3303, base_hex="1d1d40", sheen_hex="302e64")
    tiles[4] = _make_sapphire_glow_tile(3304, base_hex="78b2ff")
    tiles[5] = _make_violet_alloy_tile(3305, base_hex="2f2b56")
    tiles[6] = _make_starry_wool_tile(3306, base_hex="181734", highlight_hex="24224a", star_count=20, star_intensity=0.14, rough_base=0.88, normal_strength=1.60)
    tiles[7] = _make_saddle_leather_tile(3307, base_hex="24213b")
    tiles[8] = _make_alien_hand_skin_tile(3308, base_hex="90a5d0", shadow_hex="6d80b0")
    tiles[9] = _make_cosmic_sapphire_orb_tile(3309)
    tiles[10] = _make_starry_wool_tile(3310, base_hex="151532", highlight_hex="2b2962", star_count=210, star_intensity=0.72, rough_base=0.88, normal_strength=1.60)
    tiles[11] = _make_pearl_silver_tile(3311, base_hex="ccd6ee")

    # Assemble 4x3 atlas (Row 0 = tiles 8..11 top, Row 1 = 4..7 middle, Row 2 = 0..3 bottom)
    def _assemble(idx):
        rows = []
        for start in (8, 4, 0):
            rows.append(np.hstack([tiles[start + k][idx] for k in range(4)]))
        return np.vstack(rows)

    albedo_arr = np.clip(_assemble(0) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm_arr = np.clip(_assemble(1) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal_arr = np.clip(_assemble(2) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    p_albedo = OUT_DIR / "v33_albedo.png"
    p_orm = OUT_DIR / "v33_orm.png"
    p_normal = OUT_DIR / "v33_normal.png"

    Image.fromarray(albedo_arr, mode="RGB").save(p_albedo, format="PNG", optimize=True)
    Image.fromarray(orm_arr, mode="RGB").save(p_orm, format="PNG", optimize=True)
    Image.fromarray(normal_arr, mode="RGB").save(p_normal, format="PNG", optimize=True)

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"Generated v33 PBR atlas (2048x1536) in {OUT_DIR} | GIMP 3.2 GEGL pass: {gimp_ok}")


if __name__ == "__main__":
    main()
