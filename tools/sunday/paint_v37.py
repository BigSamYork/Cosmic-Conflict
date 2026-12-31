"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #37 The Unseen One ("The Dark-Matter Oracle").

Team 1 — Atelier Solaris (Marcus Korr)
"Only a shifting outline and two pinlights answer the door."

Blends Nano Banana Pro seamless PBR swatches (`pbr_wool_twill.png`, `pbr_hammered_brass.png`,
`pbr_brushed_titanium.png`, `pbr_saddle_leather.png`) + bespoke dark-matter runic & cosmic-wave
silver-amethyst brocade, obsidian void mask sheen, delicate violet-silver nebular micro-shimmer,
and a GIMP 3.2 native GEGL look-dev pass.

Generates:
    tools/sunday/textures/v37_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v37_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v37_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> Blender V=1..0):
    Row 0 (top):    tiles  8 (twilight-amethyst gauntlets), 9 (cosmic amethyst cabochon), 10 (nebular void-silk lining), 11 (folded dusty-plum shawl wool)
    Row 1 (middle): tiles  4 (violet-white pinlight glow),  5 (burnished silver-amethyst), 6 (deep obsidian void shadow),  7 (dark plum saddle leather)
    Row 2 (bottom): tiles  0 (midnight-violet woven robe),  1 (silver-amethyst runic brocade), 2 (antique brass medallion), 3 (obsidian dark-matter mask)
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_swatch(name, flatten_strength=0.80, crop_margin=0, repeat=1):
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


def _draw_nebular_shimmer(rng, n, count, min_r=0.55, max_r=1.55, intensity=0.38, tint=(0.78, 0.72, 0.98)):
    """Delicate violet-silver dark-matter nebular micro-shimmer motes."""
    layer = np.zeros((n, n), dtype=np.float64)
    y, x = np.mgrid[0:n, 0:n]
    for _ in range(count):
        sx = rng.uniform(4, n - 4)
        sy = rng.uniform(4, n - 4)
        sr = rng.uniform(min_r, max_r)
        br = rng.uniform(0.25, 1.0) * intensity
        dx = x - sx
        dy = y - sy
        spot = np.exp(-(dx * dx + dy * dy) / (2.0 * sr * sr))
        layer += spot * br
    layer = np.clip(layer, 0.0, 1.0)
    return layer[..., None] * np.array(tint, dtype=np.float64)[None, None, :], layer


def _make_void_wool_tile(
    seed,
    base_hex="2a1f42",
    highlight_hex="49366e",
    mote_count=95,
    mote_intensity=0.32,
    rough_base=0.84,
    normal_strength=1.95,
):
    """Rich midnight-violet & obsidian woven wool-silk grounded in 2x2-tiled Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, crop_margin=10, repeat=2)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    nebula = np.clip(0.5 + 0.5 * _tile_noise(rng, n, (2, 3, 5)), 0.0, 1.0) ** 1.55

    base = _hex(base_hex)
    hi = _hex(highlight_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    sheen = np.clip(0.32 * nebula + 0.14 * (macro + 0.5), 0.0, 0.46)
    albedo = tinted * (1.0 - sheen[..., None]) + hi[None, None, :] * sheen[..., None]
    albedo *= (0.97 + 0.05 * macro[..., None] + 0.028 * sw_norm[..., None] * 0.30)

    if mote_count > 0:
        mote_rgb, mote_mask = _draw_nebular_shimmer(rng, n, mote_count, 0.55, 1.45, mote_intensity, tint=(0.82, 0.76, 1.0))
        albedo = np.clip(albedo + mote_rgb * 0.55, 0.0, 1.0)
    else:
        mote_mask = np.zeros((n, n), dtype=np.float64)

    ao = np.clip(0.96 + 0.035 * sw_norm * 0.35 - 0.06 * np.clip(-macro, 0.0, 1.0), 0.78, 1.0)
    albedo = np.clip(albedo * (0.30 + 0.70 * ao[..., None]), 0.0, 1.0)
    rough = np.clip(rough_base - 0.06 * sheen - 0.14 * mote_mask + 0.035 * med - 0.02 * sw_norm * 0.30, 0.56, 0.94)
    metal = np.clip(0.02 + 0.22 * mote_mask, 0.01, 0.28)
    height = 0.50 + 0.10 * sw_norm * 0.34 + 0.58 * sw_fine + 0.04 * macro + 0.025 * mote_mask
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=normal_strength)


def _make_dark_matter_brocade_tile(seed, base_hex="2c2046"):
    """Bespoke silver-amethyst runic & cosmic-wave oracle embroidery directly inspired by SourceCrops/37.jpg!

    Used on the folded shawl borders, vertical asymmetric stole tail, pointed central runic tabard apron,
    hood opening rim, and lower robe hem bands:
      - Twin pale-silver edge border rails framing each panel cleanly
      - Sweeping cosmic wave scrolls & celestial diamond-rune sigils down the center meridian
      - Stitched metallic silver-lavender threads with realistic raised embroidery normal relief!
    """
    albedo, orm, _ = _make_void_wool_tile(seed, base_hex=base_hex, highlight_hex="4d3875", mote_count=85, mote_intensity=0.28, rough_base=0.82)
    n = TILE
    emb = np.zeros((n, n), dtype=np.float32)

    def _ln(p0, p1, thick=2):
        cv2.line(emb, (int(p0[0] * n), int(p0[1] * n)), (int(p1[0] * n), int(p1[1] * n)), 1.0, thick, cv2.LINE_AA)

    def _circ(c, r, thick=2):
        cv2.circle(emb, (int(c[0] * n), int(c[1] * n)), int(r * n), 1.0, thick, cv2.LINE_AA)

    def _poly(pts, thick=2, closed=False):
        arr = np.array([[int(px * n), int(py * n)] for px, py in pts], dtype=np.int32)
        cv2.polylines(emb, [arr], closed, 1.0, thick, cv2.LINE_AA)

    # Twin crisp silver-amethyst border rails along both vertical edges (u=0.06..0.11 & u=0.89..0.94)
    for ux in (0.062, 0.098, 0.902, 0.938):
        _ln((ux, 0.0), (ux, 1.0), 3 if ux in (0.062, 0.938) else 2)

    # Flowing cosmic wave scroll motif running inside the twin border bands & across horizontal hem bands
    for side_x in (0.080, 0.920):
        pts = [(side_x + 0.015 * sin(t * 10.0 * pi), t) for t in np.linspace(0.0, 1.0, 96)]
        _poly(pts, 2)

    # Horizontal cosmic wave scroll bands near top & bottom (reads crisply on shawl borders & robe hems!)
    for vy in (0.08, 0.92):
        _ln((0.0, vy - 0.028), (1.0, vy - 0.028), 2)
        _ln((0.0, vy + 0.028), (1.0, vy + 0.028), 2)
        wpts = [(t, vy + 0.018 * sin(t * 12.0 * pi)) for t in np.linspace(0.0, 1.0, 96)]
        _poly(wpts, 2)

    # Central Dark-Matter Oracle vertical runic sigil spine (exact spirit of SourceCrops/37.jpg tabard & stole!)
    _ln((0.50, 0.06), (0.50, 0.94), 2)
    # Framing sinuous astral wave-curves hugging the central oracle glyph column
    for sx in (-1.0, 1.0):
        wave_col = [(0.50 + sx * (0.20 + 0.06 * sin(t * 5.0 * pi)), t) for t in np.linspace(0.08, 0.92, 72)]
        _poly(wave_col, 2)
        inner_arc = [(0.50 + sx * (0.12 * sin(t * 3.0 * pi) ** 2 + 0.05), t) for t in np.linspace(0.14, 0.86, 60)]
        _poly(inner_arc, 1)

    # Upper & Lower Astral Diamond Sigils + Central Eye-of-the-Void Medallion (37.jpg!)
    for cy, rx, ry in ((0.24, 0.13, 0.10), (0.50, 0.16, 0.13), (0.76, 0.14, 0.11)):
        _poly([
            (0.50, cy - ry),
            (0.50 + rx, cy),
            (0.50, cy + ry),
            (0.50 - rx, cy),
        ], 2, closed=True)
        _circ((0.50, cy), rx * 0.36, 2)
        cv2.circle(emb, (int(0.50 * n), int(cy * n)), 5, 1.0, -1, cv2.LINE_AA)

    # Delicate angled oracle rune glyphs flanking the center spine
    glyph_y = (0.16, 0.36, 0.64, 0.84)
    for gy in glyph_y:
        for sx in (-1.0, 1.0):
            _ln((0.50 + sx * 0.25, gy - 0.025), (0.50 + sx * 0.33, gy), 2)
            _ln((0.50 + sx * 0.33, gy), (0.50 + sx * 0.25, gy + 0.025), 2)
            _ln((0.50 + sx * 0.29, gy - 0.015), (0.50 + sx * 0.36, gy - 0.015), 1)
            cv2.circle(emb, (int((0.50 + sx * 0.37) * n), int(gy * n)), 3, 1.0, -1, cv2.LINE_AA)

    # Pointed bottom diamond border mirroring 37.jpg's pointed front tabard
    _poly([(0.16, 0.82), (0.50, 0.96), (0.84, 0.82)], 3)

    emb_soft = cv2.GaussianBlur(emb, (3, 3), 0.72).astype(np.float64)
    y, x = np.mgrid[0:n, 0:n]
    stitch = 0.86 + 0.14 * np.sin(2.0 * pi * (x * 0.18 + y * 0.14))
    silver_lav = _hex("cbc3ec")
    silver_hi = _hex("ede8ff")
    thread_rgb = (silver_lav * 0.68 + silver_hi * 0.32)[None, None, :] * stitch[..., None]

    albedo = np.clip(albedo * (1.0 - emb_soft[..., None]) + thread_rgb * emb_soft[..., None], 0.0, 1.0)
    ao = np.clip(orm[..., 0] * (1.0 - 0.11 * cv2.GaussianBlur(emb, (7, 7), 1.8) + 0.12 * emb_soft), 0.72, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - emb_soft) + 0.30 * emb_soft, 0.24, 0.94)
    metal = np.clip(orm[..., 2] * (1.0 - emb_soft) + 0.76 * emb_soft, 0.01, 0.84)

    _, sw_norm, _, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, crop_margin=10, repeat=2)
    height = 0.48 + 0.09 * sw_norm * 0.30 + 0.48 * sw_fine + 0.24 * emb_soft
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.7)


def _make_antique_brass_tile(seed, base_hex="b89356"):
    """Burnished antique dark-brass grounded in Nano Banana pbr_hammered_brass.png (belt medallion & hip talisman)."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_hammered_brass.png", flatten_strength=0.84)

    macro = _tile_noise(rng, n, (2, 4, 8))
    patina = np.clip(-sw_med * 2.2 - macro * 0.24, 0.0, 0.55)
    high = np.clip(sw_med * 2.6 + 0.18, 0.0, 0.58)

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.96 - 0.11 * patina + 0.04 * sw_norm * 0.35, 0.76, 1.0)
    albedo = np.clip(
        tinted * (0.98 + 0.05 * macro)[..., None] * ao[..., None]
        + high[..., None] * np.array([0.075, 0.060, 0.028])
        - patina[..., None] * np.array([0.04, 0.03, 0.025]),
        0.0,
        1.0,
    )
    rough = np.clip(0.28 + 0.15 * patina - 0.08 * high, 0.16, 0.50)
    metal = np.clip(0.88 - 0.12 * patina + 0.05 * high, 0.66, 0.96)
    height = 0.52 + 0.14 * sw_norm * 0.42 + 0.65 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_obsidian_mask_tile(seed, base_hex="1d1b36", sheen_hex="3e366e"):
    """Sleek dark-obsidian / cosmic-void recessed oracle mask grounded in Nano Banana pbr_brushed_titanium.png.

    Features smooth cosmic-indigo specular contours, deep shadowed ocular hollows, and delicate
    silver-violet etched astral contour lines matching SourceCrops/37.jpg's haunting obsidian mask!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    _, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.90)
    macro = _tile_noise(rng, n, (2, 4, 6))

    # Deep dark-matter obsidian with subtle vertical cosmic-violet sheen down cheeks & center crest
    base = _hex(base_hex)
    sheen = _hex(sheen_hex)
    deep = _hex("0b0a18")

    # Subtle vertical face-contour shading (eye band darker so the two violet-white pinlights pop!)
    eye_band = np.exp(-((v - 0.47) / 0.13) ** 2) * np.exp(-((np.abs(u - 0.5) - 0.13) / 0.11) ** 2)
    cheek_glow = np.exp(-((np.abs(u - 0.5) - 0.19) / 0.13) ** 2) * np.clip((v - 0.30) / 0.55, 0.0, 1.0)
    brow_sheen = np.exp(-((u - 0.5) / 0.16) ** 2) * np.exp(-((v - 0.28) / 0.18) ** 2)

    col = base[None, None, :] * (1.0 - 0.34 * cheek_glow[..., None] - 0.24 * brow_sheen[..., None])
    col += sheen[None, None, :] * (0.34 * cheek_glow[..., None] + 0.24 * brow_sheen[..., None])
    col = col * (1.0 - 0.72 * eye_band[..., None]) + deep[None, None, :] * (0.72 * eye_band[..., None])
    col *= (0.97 + 0.03 * macro[..., None] + 0.018 * sw_norm[..., None] * 0.25)

    # Delicate hairline silver-violet etched astral seam filigree tracing the mask planes (37.jpg!)
    filigree = np.zeros((n, n), dtype=np.float32)
    for sx in (-1.0, 1.0):
        # Sweeping vertical contour seams descending from brow temples to narrow tapered chin
        pts = [
            (0.50 + sx * 0.28, 0.26),
            (0.50 + sx * 0.24, 0.44),
            (0.50 + sx * 0.18, 0.64),
            (0.50 + sx * 0.09, 0.84),
            (0.50 + sx * 0.02, 0.94),
        ]
        arr = np.array([[int(px * n), int(py * n)] for px, py in pts], dtype=np.int32)
        cv2.polylines(filigree, [arr], False, 1.0, 2, cv2.LINE_AA)
        # Subtle cheek chevron accent
        pts2 = [
            (0.50 + sx * 0.23, 0.52),
            (0.50 + sx * 0.13, 0.62),
            (0.50 + sx * 0.07, 0.78),
        ]
        arr2 = np.array([[int(px * n), int(py * n)] for px, py in pts2], dtype=np.int32)
        cv2.polylines(filigree, [arr2], False, 0.75, 1, cv2.LINE_AA)

    # Subtle non-lamp etched brow diamond contour (echoes 37.jpg silhouette without being a giant lamp!)
    dpts = np.array([
        [int(0.50 * n), int(0.20 * n)],
        [int(0.555 * n), int(0.29 * n)],
        [int(0.50 * n), int(0.38 * n)],
        [int(0.445 * n), int(0.29 * n)],
    ], dtype=np.int32)
    cv2.polylines(filigree, [dpts], True, 0.85, 2, cv2.LINE_AA)

    fil_soft = cv2.GaussianBlur(filigree, (3, 3), 0.75).astype(np.float64)
    fil_col = _hex("a9a0d9")
    col = np.clip(col * (1.0 - 0.65 * fil_soft[..., None]) + fil_col[None, None, :] * (0.65 * fil_soft[..., None]), 0.0, 1.0)

    ao = np.clip(0.96 - 0.18 * eye_band + 0.04 * fil_soft, 0.72, 1.0)
    # Satin cosmic-void obsidian finish (no harsh white mirror glare competing with the two pinlight eyes!)
    rough = np.clip(0.42 + 0.20 * eye_band - 0.12 * fil_soft + 0.02 * sw_med, 0.28, 0.72)
    metal = np.clip(0.22 * (1.0 - 0.55 * eye_band) + 0.52 * fil_soft, 0.08, 0.82)
    height = 0.50 + 0.03 * sw_norm * 0.22 + 0.22 * sw_fine - 0.08 * fil_soft
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.7)


def _make_pinlight_glow_tile(seed, base_hex="e2d6ff"):
    """Crisp ethereal luminous violet-white pinlight emission map (ONLY Gaze pinlights & palm/fingertip rings)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.34) ** 2)
    base = _hex(base_hex)
    hot = np.array([0.97, 0.95, 1.0], dtype=np.float64)
    col = np.clip(base * (0.85 + 0.15 * core)[..., None] * (1.0 - 0.42 * core[..., None]) + hot * (0.42 * core[..., None]), 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.12), np.full((n, n), 0.05)))
    return col, orm, _height_to_normal(0.5 + 0.02 * core, strength=0.4)


def _make_silver_amethyst_metal_tile(seed, base_hex="d2cbed"):
    """Gleaming burnished silver-amethyst alloy grounded in Nano Banana pbr_brushed_titanium.png.

    High-contrast moonlit metallic silver-lavender for gauntlet wrist cuffs, knuckle filigree,
    mask astral seam piping, twin-orb shawl brooch, and runic trim borders!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_brushed_titanium.png", flatten_strength=0.88)
    macro = _tile_noise(rng, n, (2, 4, 8))

    base = _hex(base_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    ao = np.clip(0.97 + 0.03 * sw_norm * 0.30, 0.86, 1.0)
    albedo = np.clip(tinted * (0.98 + 0.04 * macro[..., None]) * ao[..., None] + 0.035, 0.0, 1.0)
    rough = np.clip(0.22 - 0.05 * sw_med + 0.03 * np.abs(macro), 0.14, 0.34)
    metal = np.clip(0.86 + 0.06 * sw_med, 0.76, 0.94)
    height = 0.50 + 0.08 * sw_norm * 0.32 + 0.42 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.0)


def _make_saddle_leather_tile(seed, base_hex="2d223c"):
    """Dark plum-charcoal embossed saddle leather grounded in Nano Banana pbr_saddle_leather.png (belt & boots)."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.78)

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
        + burnish[..., None] * np.array([0.05, 0.04, 0.08]),
        0.0,
        1.0,
    )
    rough = np.clip(0.50 - 0.12 * burnish + 0.14 * crease + 0.03 * med, 0.32, 0.78)
    metal = np.full((n, n), 0.04, dtype=np.float64)
    height = 0.52 + 0.14 * sw_norm * 0.44 + 0.85 * sw_fine
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_gauntlet_amethyst_tile(seed, base_hex="786aa8", hi_hex="a598d4"):
    """High-contrast twilight-amethyst satin-leather gauntlet material (CRITICAL for Reply hand separation!).

    Clearly lifted in value above the dark midnight-violet chest (`#261b3d`) with subtle silver-violet
    stitched chevron sheen so both articulated hands read unmistakably against the torso in Bump & Reply!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.84)
    macro = _tile_noise(rng, n, (2, 4, 8))

    base = _hex(base_hex)
    hi = _hex(hi_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.08)
    tinted = np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)

    # Subtle silver-violet articulated chevron weave lines across gauntlet leather
    chev = np.exp(-(((np.abs(u - 0.5) * 4.0 + v * 6.0) % 1.0 - 0.5) / 0.06) ** 2)
    albedo = tinted * (1.0 - 0.35 * chev[..., None]) + hi[None, None, :] * (0.35 * chev[..., None])
    albedo = np.clip(albedo * (0.98 + 0.05 * macro[..., None] + 0.03 * sw_norm[..., None] * 0.28), 0.0, 1.0)

    ao = np.clip(0.96 + 0.03 * sw_norm * 0.3, 0.84, 1.0)
    rough = np.clip(0.36 - 0.10 * chev + 0.04 * np.abs(sw_med), 0.22, 0.52)
    metal = np.clip(0.24 + 0.34 * chev, 0.16, 0.62)
    height = 0.50 + 0.09 * sw_norm * 0.32 + 0.55 * sw_fine + 0.06 * chev
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.4)


def _make_amethyst_gem_tile(seed):
    """Glossy cosmic amethyst cabochon glass with internal violet-silver nebula shimmer (brooch & belt gem)."""
    rng = np.random.default_rng(seed)
    n = TILE
    swirl = _tile_noise(rng, n, (2, 4, 8))
    cloud = _tile_noise(rng, n, (3, 6, 12))

    deep = _hex("2c1b5c")
    mid = _hex("6848b8")
    bright = _hex("cbb6ff")

    t1 = np.clip(0.50 + 0.32 * swirl + 0.25 * cloud, 0.0, 1.0)
    albedo = deep * (1.0 - t1[..., None]) + mid * t1[..., None]
    glow_patch = np.clip(0.5 * swirl + 0.5 * cloud, 0.0, 1.0) ** 1.7
    albedo = np.clip(albedo + bright[None, None, :] * glow_patch[..., None] * 0.52, 0.0, 1.0)

    mote_rgb, mote_mask = _draw_nebular_shimmer(rng, n, 45, 0.65, 1.8, 0.72, tint=(0.92, 0.88, 1.0))
    albedo = np.clip(albedo + mote_rgb * 0.75, 0.0, 1.0)

    ao = np.ones((n, n), dtype=np.float64)
    rough = np.clip(0.10 + 0.04 * np.abs(cloud) - 0.03 * mote_mask, 0.06, 0.18)
    metal = np.full((n, n), 0.20, dtype=np.float64)
    height = 0.50 + 0.02 * swirl
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=0.6)


def _gimp_enhance(path_albedo):
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass for crisp dark-matter weave & silver-amethyst clarity."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v37_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'oracle-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 1.15); c1.set_property('scale', 0.28); c1.set_property('threshold', 0.008); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'void-silk-contrast'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.05); c2.set_property('brightness', 0.006); "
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
    # Row 2 (bottom): 0..3
    tiles[0] = _make_void_wool_tile(3700, base_hex="2a1f42", highlight_hex="46346b", mote_count=105, mote_intensity=0.34, rough_base=0.84, normal_strength=1.90)
    tiles[1] = _make_dark_matter_brocade_tile(3701, base_hex="2f224d")
    tiles[2] = _make_antique_brass_tile(3702, base_hex="bd9758")
    tiles[3] = _make_obsidian_mask_tile(3703, base_hex="1b1933", sheen_hex="423876")
    # Row 1 (middle): 4..7
    tiles[4] = _make_pinlight_glow_tile(3704, base_hex="e4d8ff")
    tiles[5] = _make_silver_amethyst_metal_tile(3705, base_hex="d6cff0")
    tiles[6] = _make_void_wool_tile(3706, base_hex="151024", highlight_hex="22193a", mote_count=18, mote_intensity=0.12, rough_base=0.90, normal_strength=1.55)
    tiles[7] = _make_saddle_leather_tile(3707, base_hex="2c213a")
    # Row 0 (top): 8..11
    tiles[8] = _make_gauntlet_amethyst_tile(3708, base_hex="7c6eb0", hi_hex="b0a4df")
    tiles[9] = _make_amethyst_gem_tile(3709)
    tiles[10] = _make_void_wool_tile(3710, base_hex="18122e", highlight_hex="352762", mote_count=190, mote_intensity=0.56, rough_base=0.86, normal_strength=1.65)
    tiles[11] = _make_void_wool_tile(3711, base_hex="3f2d5e", highlight_hex="61478b", mote_count=75, mote_intensity=0.26, rough_base=0.82, normal_strength=2.05)

    def _assemble(idx):
        rows = []
        for start in (8, 4, 0):
            rows.append(np.hstack([tiles[start + k][idx] for k in range(4)]))
        return np.vstack(rows)

    albedo_arr = np.clip(_assemble(0) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    orm_arr = np.clip(_assemble(1) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    normal_arr = np.clip(_assemble(2) * 255.0 + 0.5, 0, 255).astype(np.uint8)

    p_albedo = OUT_DIR / "v37_albedo.png"
    p_orm = OUT_DIR / "v37_orm.png"
    p_normal = OUT_DIR / "v37_normal.png"

    Image.fromarray(albedo_arr, mode="RGB").save(p_albedo, format="PNG", optimize=True)
    Image.fromarray(orm_arr, mode="RGB").save(p_orm, format="PNG", optimize=True)
    Image.fromarray(normal_arr, mode="RGB").save(p_normal, format="PNG", optimize=True)

    gimp_ok = _gimp_enhance(p_albedo)
    print(f"Generated v37 PBR atlas (2048x1536) in {OUT_DIR} | GIMP 3.2 GEGL pass: {gimp_ok}")


if __name__ == "__main__":
    main()
