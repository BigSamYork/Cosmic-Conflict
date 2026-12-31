"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR texture atlas generator
for Rill (Six-Armed Cook — Sunday Pay / Galley Pass).

Credit: Atelier Solaris — Elena Vance (Team 1A)

Blends all 4 Nano Banana Pro seamless PBR swatches:
  - pbr_wool_twill.png       (chef linen jacket, pleated toque, rust-terracotta canvas apron, plum collar)
  - pbr_saddle_leather.png   (cognac stitched apron straps & utility loops)
  - pbr_hammered_brass.png   (triple wrist bangles, buttons, collar clasp, hammered copper ladles)
  - pbr_brushed_titanium.png (hammered stainless-steel galley spoons, slotted spoons, thermometer)
plus multi-scale organic mottled jade-sage alien dermis (pores, subtle amphibian mottling,
warm dermal depth, matte-satin finish — zero toy gloss), embroidered cream ASTRA badge,
and photorealistic warm amber-gold iridescent alien iris stroma, finished with a GIMP 3.2
native Python-Fu GEGL look-dev pass.

Generates (under tools/sunday/textures/):
  - rill_albedo.png
  - rill_normal.png
  - rill_orm.png

12-tile 4x3 Atlas Layout (PNG top-to-bottom -> Blender V=1..0):
  Row 0 (top,    ty=2): tiles  8 (hammered steel), 9 (hammered copper), 10 (amber-gold alien iris), 11 (plum alien lips)
  Row 1 (middle, ty=1): tiles  4 (embroidered ASTRA apron bib), 5 (cognac saddle leather), 6 (dark plum under-collar), 7 (hammered brass)
  Row 2 (bottom, ty=0): tiles  0 (jade-sage face dermis), 1 (jade-sage limb dermis), 2 (cream-linen chef twill), 3 (rust-terracotta apron canvas)
"""
from math import atan2, cos, pi, sin, sqrt
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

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


def _load_nano_swatch(name, flatten_strength=0.84, crop_margin=6, repeat=1):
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
    lum_macro = _periodic_blur(lum, sigma=44.0)
    lum_mean = float(np.mean(lum))
    gain = lum_mean / np.maximum(lum_macro, 0.08)
    gain = 1.0 + flatten_strength * (gain - 1.0)
    flat_rgb = np.clip(arr * gain[..., None], 0.0, 1.0)

    flat_lum = 0.299 * flat_rgb[..., 0] + 0.587 * flat_rgb[..., 1] + 0.114 * flat_rgb[..., 2]
    detail_med = flat_lum - _periodic_blur(flat_lum, sigma=16.0)
    detail_fine = flat_lum - _periodic_blur(flat_lum, sigma=3.0)
    detail_norm = (flat_lum - float(np.mean(flat_lum))) / (float(np.std(flat_lum)) + 1e-6)
    res = (flat_rgb, detail_norm, detail_med, detail_fine)
    _SWATCH_CACHE[key] = res
    return res


def _tint_swatch(sw_rgb, target_hex):
    base = _hex(target_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.06)
    return np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)


def _organic_pores(rng, n, count=1400, r_min=1.3, r_max=3.4):
    """Tileable soft cellular dermal pore field for matte-satin organic alien skin."""
    pts_x = rng.uniform(0, n, count)
    pts_y = rng.uniform(0, n, count)
    rads = rng.uniform(r_min, r_max, count)
    depths = rng.uniform(0.45, 1.0, count)
    canvas = np.zeros((n, n), dtype=np.float32)
    for px, py, rr, dd in zip(pts_x, pts_y, rads, depths):
        ix, iy, ir = int(round(px)), int(round(py)), max(1, int(round(rr)))
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                cx, cy = ix + ox, iy + oy
                if -ir <= cx < n + ir and -ir <= cy < n + ir:
                    cv2.circle(canvas, (cx, cy), ir, float(dd), -1, cv2.LINE_AA)
    return _periodic_blur(canvas.astype(np.float64), sigma=1.15)


def _make_skin_tile(seed, base_hex, warm_hex, deep_hex, spot_hex, is_limb=False):
    """Organic mottled jade-sage alien chef dermis with fine pores, soft amphibian mottling,
    warm subsurface cheek/brow variation, and matte-satin organic roughness (ZERO toy gloss!)."""
    rng = np.random.default_rng(seed)
    n = TILE

    # Subtle micro-grain leather base for organic biological skin reticulation
    _, _, le_med, le_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.92, repeat=2)

    macro = _tile_noise(rng, n, (2, 3, 5))
    mottle = _tile_noise(rng, n, (4, 7, 11, 16))
    fine_grain = _tile_noise(rng, n, (18, 32, 52))
    pores = _organic_pores(rng, n, count=1600 if not is_limb else 1300, r_min=1.2, r_max=3.0)

    # Organic soft amphibian mottling patches (subtle, warm, natural — not loud polka dots)
    spot_mask = np.clip((mottle - 0.18) * 1.85, 0.0, 1.0) ** 1.4
    warm_mask = np.clip((-macro + 0.25) * 0.85, 0.0, 1.0)
    crevice_mask = np.clip((-mottle - 0.15) * 1.6, 0.0, 1.0)

    base = _hex(base_hex)
    warm = _hex(warm_hex)
    deep = _hex(deep_hex)
    spot = _hex(spot_hex)

    col = np.broadcast_to(base, (n, n, 3)).copy()
    col = col * (1.0 - 0.28 * warm_mask[..., None]) + warm[None, None, :] * (0.28 * warm_mask[..., None])
    col = col * (1.0 - 0.22 * spot_mask[..., None]) + spot[None, None, :] * (0.22 * spot_mask[..., None])
    col = col * (1.0 - 0.24 * crevice_mask[..., None]) + deep[None, None, :] * (0.24 * crevice_mask[..., None])

    # Subtle skin reticulation & fine organic pore shading (refined biological micro-pores, zero harsh speckles!)
    col *= (1.0 + 0.045 * fine_grain[..., None] + 0.22 * le_fine[..., None] - 0.038 * pores[..., None])

    # Subtle anatomical skin texture variation for arms (no artificial horizontal stripes)
    if is_limb:
        tendon = _tile_noise(rng, n, (3, 5, 9)) * 0.5 + 0.5
        crease_groove = np.clip((0.22 - tendon) / 0.22, 0.0, 1.0) * 0.28
        col *= (1.0 - 0.045 * crease_groove[..., None])
    else:
        crease_groove = np.zeros((n, n), dtype=np.float64)

    # Fine dermal stipple freckles (very delicate warm golden-ochre flecks)
    freckle_field = np.clip((_tile_noise(rng, n, (24, 42, 64)) - 0.46) * 3.2, 0.0, 1.0)
    ochre = _hex("98b272")
    col = col * (1.0 - 0.09 * freckle_field[..., None]) + ochre[None, None, :] * (0.09 * freckle_field[..., None])

    ao = np.clip(0.98 - 0.065 * pores - 0.05 * crevice_mask - 0.04 * crease_groove + 0.12 * le_fine, 0.78, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)

    # Matte-satin biological dermis: roughness 0.58 .. 0.76 -> NEVER shiny plastic!
    rough = np.clip(
        (0.63 if not is_limb else 0.67)
        + 0.07 * pores
        + 0.04 * crevice_mask
        - 0.04 * warm_mask
        + 0.025 * np.abs(fine_grain),
        0.55, 0.80
    )
    metal = np.full((n, n), 0.01, dtype=np.float64)

    height = (
        0.52
        + 0.040 * macro
        + 0.045 * mottle
        + 0.42 * le_fine
        + 0.16 * le_med
        + 0.022 * fine_grain
        - 0.11 * pores
        - 0.05 * crease_groove
    )
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.1)


def _make_fabric_tile(seed, base_hex, mode="linen", repeat=2):
    """Tailored chef linen, weathered rust-terracotta canvas, or ribbed plum under-collar
    grounded directly in Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.88, repeat=repeat)
    macro = _tile_noise(rng, n, (2, 4, 7))
    med = _tile_noise(rng, n, (6, 12, 20))
    y, x = np.mgrid[0:n, 0:n] / float(n)

    col = _tint_swatch(sw_rgb, base_hex)

    if mode == "linen":
        # Warm unbleached cream-linen chef coat with refined twill weave & subtle flour patina
        base_c = _hex(base_hex)
        # Soften dark wool-twill contrast so cream linen looks crisp, woven, and tailored (not gray speckled)
        col = base_c[None, None, :] * (0.94 + 0.065 * np.clip(sw_norm, -1.6, 1.6)[..., None] * 0.45 + 0.035 * macro[..., None])
        # Subtle woven slub cross-threads
        slub = (np.sin(2.0 * pi * x * 72.0) * 0.012 + np.sin(2.0 * pi * y * 72.0) * 0.012)
        col = np.clip(col + slub[..., None], 0.0, 1.0)
        # Very faint warm kitchen flour & steam patina
        flour = np.clip((med - 0.25) * 1.4, 0.0, 1.0) * 0.05
        col = np.clip(col * (1.0 - flour[..., None]) + _hex("faf3e6")[None, None, :] * flour[..., None], 0.0, 1.0)
        # Subtle double-stitched panel seam along top/bottom edge
        seam = np.exp(-((y - 0.04) / 0.004) ** 2) + np.exp(-((y - 0.96) / 0.004) ** 2)
        stitch = np.exp(-((y - 0.056) / 0.0022) ** 2) * (np.sin(2.0 * pi * x * 42.0) > 0.15)
        col = col * (1.0 - 0.15 * seam[..., None]) + _hex("fff9ee")[None, None, :] * (0.12 * stitch[..., None])
        ao = np.clip(0.96 - 0.12 * seam + 0.03 * np.clip(sw_norm, -1.5, 1.5) * 0.2, 0.78, 1.0)
        rough = np.clip(0.86 + 0.04 * np.abs(macro) - 0.02 * np.clip(sw_norm, -1.5, 1.5) * 0.15, 0.78, 0.95)
        height = 0.50 + 0.34 * sw_fine + 0.12 * sw_med - 0.09 * seam + 0.05 * stitch
    elif mode == "apron":
        # Weathered rust-terracotta heavy woven canvas apron with subtle spice/flour kitchen patina
        col = col * (0.91 + 0.10 * macro[..., None] + 0.045 * med[..., None])
        # Subtle cross-canvas duck weave
        duck = 0.022 * np.sin(2.0 * pi * x * 52.0) * np.sin(2.0 * pi * y * 52.0)
        col = np.clip(col + duck[..., None], 0.0, 1.0)
        # Delicate authentic kitchen flour dusting in lower folds
        flour = np.clip((mottle_f := _tile_noise(rng, n, (3, 6, 12))) - 0.22, 0.0, 1.0) * 0.14
        col = np.clip(col * (1.0 - flour[..., None]) + _hex("ebd9bf")[None, None, :] * flour[..., None], 0.0, 1.0)
        ao = np.clip(0.94 + 0.05 * sw_norm * 0.25 - 0.04 * np.clip(-macro, 0.0, 1.0), 0.72, 1.0)
        rough = np.clip(0.88 + 0.05 * np.abs(macro) + 0.04 * flour, 0.80, 0.96)
        height = 0.50 + 0.48 * sw_fine + 0.18 * sw_med + 0.03 * duck
    else:
        # Dark plum-indigo ribbed chef under-collar & neckerchief weave
        rib = np.sin(2.0 * pi * y * 48.0) * 0.5 + 0.5
        col = col * (0.86 + 0.18 * rib[..., None] + 0.05 * macro[..., None])
        ao = np.clip(0.92 + 0.06 * rib + 0.03 * sw_norm * 0.25, 0.70, 1.0)
        rough = np.clip(0.83 + 0.05 * (1.0 - rib) + 0.03 * np.abs(macro), 0.74, 0.94)
        height = 0.50 + 0.36 * sw_fine + 0.12 * rib

    col = np.clip(col * ao[..., None], 0.0, 1.0)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_apron_badge_tile(seed):
    """Tile 4: Weathered rust-terracotta woven canvas apron bib with stitched cream hem
    and subtly embroidered cream-ivory 'ASTRA' lettering (PNG top-to-bottom -> UV V=1..0)."""
    col, orm, _ = _make_fabric_tile(seed, "b34426", mode="apron", repeat=2)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)

    # Stitched double-thread border framing the apron bib
    border_mask = np.zeros((n, n), dtype=np.float32)
    pad = int(n * 0.065)
    # Dashed stitch lines along all 4 sides
    dash_step = 14
    for d in range(pad, n - pad, dash_step):
        d2 = min(d + 7, n - pad)
        cv2.line(border_mask, (d, pad), (d2, pad), 1.0, 3, cv2.LINE_AA)
        cv2.line(border_mask, (d, n - pad), (d2, n - pad), 1.0, 3, cv2.LINE_AA)
        cv2.line(border_mask, (pad, d), (pad, d2), 1.0, 3, cv2.LINE_AA)
        cv2.line(border_mask, (n - pad, d), (n - pad, d2), 1.0, 3, cv2.LINE_AA)
    # Inner subtle dark hem fold groove
    seam_mask = np.zeros((n, n), dtype=np.float32)
    cv2.rectangle(seam_mask, (pad - 8, pad - 8), (n - pad + 8, n - pad + 8), 1.0, 4, cv2.LINE_AA)
    seam_soft = cv2.GaussianBlur(seam_mask, (7, 7), 1.8).astype(np.float64)

    # Render crisp embroidered "A S T R A" lettering via Pillow TrueType or fallback vector strokes
    txt_img = Image.new("L", (n, n), 0)
    draw = ImageDraw.Draw(txt_img)
    font = None
    for fpath in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\georgia.ttf",
    ):
        if Path(fpath).is_file():
            try:
                font = ImageFont.truetype(fpath, 64)
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()

    # Draw generously spaced letters "A  S  T  R  A" centered in upper-mid chest bib
    letters = ["A", "S", "T", "R", "A"]
    xs = np.linspace(n * 0.22, n * 0.78, len(letters))
    cy = int(n * 0.36)
    for ch, cx_f in zip(letters, xs):
        bbox = draw.textbbox((0, 0), ch, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((int(cx_f - tw * 0.5) - bbox[0], int(cy - th * 0.5) - bbox[1]), ch, fill=255, font=font)

    # Subtle decorative culinary chevron/rule under ASTRA
    draw.line([(int(n * 0.25), int(n * 0.49)), (int(n * 0.75), int(n * 0.49))], fill=210, width=4)
    # Small stitched star / diamond centered on the rule
    cx_m, cy_m = n // 2, int(n * 0.49)
    draw.polygon([(cx_m, cy_m - 10), (cx_m + 10, cy_m), (cx_m, cy_m + 10), (cx_m - 10, cy_m)], fill=235)

    txt_raw = np.asarray(txt_img, dtype=np.float64) / 255.0
    # Add realistic satin-stitch diagonal embroidery thread texture to the lettering!
    stitch_tex = 0.88 + 0.12 * np.sin(2.0 * pi * (x * 120.0 + y * 95.0))
    txt_emb = cv2.GaussianBlur(txt_raw.astype(np.float32), (3, 3), 0.7).astype(np.float64)
    txt_shadow = cv2.GaussianBlur(np.roll(txt_raw, 3, axis=0).astype(np.float32), (5, 5), 1.4).astype(np.float64)

    cream_thread = _hex("efe4cc")
    stitch_col = _hex("d8c4a0")

    # Darken seam groove & text drop shadow on canvas
    col = col * (1.0 - 0.26 * seam_soft[..., None])
    col = col * (1.0 - 0.24 * np.clip(txt_shadow - txt_emb, 0.0, 1.0)[..., None])
    # Overlay stitched border
    b_soft = cv2.GaussianBlur(border_mask, (3, 3), 0.6).astype(np.float64)
    col = col * (1.0 - 0.82 * b_soft[..., None]) + stitch_col[None, None, :] * (0.82 * b_soft[..., None])
    # Overlay embroidered ASTRA cream thread
    col = col * (1.0 - 0.90 * txt_emb[..., None]) + (cream_thread[None, None, :] * stitch_tex[..., None]) * (0.90 * txt_emb[..., None])

    ao = np.clip(orm[..., 0] - 0.12 * seam_soft - 0.10 * np.clip(txt_shadow - txt_emb, 0.0, 1.0) + 0.03 * txt_emb, 0.65, 1.0)
    rough = np.clip(orm[..., 1] - 0.14 * txt_emb - 0.06 * b_soft, 0.68, 0.96)
    metal = orm[..., 2]

    _, _, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.88, repeat=2)
    height = 0.50 + 0.44 * sw_fine + 0.16 * sw_med - 0.14 * seam_soft + 0.24 * txt_emb * stitch_tex + 0.14 * b_soft
    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_leather_tile(seed, base_hex):
    """Stitched cognac saddle-leather apron straps grounded in Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.86, repeat=1)
    macro = _tile_noise(rng, n, (2, 4, 8))
    y, x = np.mgrid[0:n, 0:n] / float(n)

    col = _tint_swatch(sw_rgb, base_hex)
    col *= (0.93 + 0.09 * macro[..., None])

    # Edge saddle-stitching along strap margins
    stitch = (
        (np.exp(-((x - 0.08) / 0.008) ** 2) + np.exp(-((x - 0.92) / 0.008) ** 2))
        * np.clip(np.sin(2.0 * pi * y * 28.0), 0.0, 1.0)
    )
    edge_burnish = np.exp(-((x - 0.03) / 0.025) ** 2) + np.exp(-((x - 0.97) / 0.025) ** 2)
    col = col * (1.0 - 0.30 * edge_burnish[..., None])
    col = col * (1.0 - 0.72 * stitch[..., None]) + _hex("dfcca6")[None, None, :] * (0.72 * stitch[..., None])

    ao = np.clip(0.94 + 0.06 * sw_norm * 0.25 - 0.16 * edge_burnish, 0.68, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.56 + 0.08 * np.abs(macro) - 0.08 * edge_burnish + 0.12 * stitch, 0.42, 0.76)
    metal = np.full((n, n), 0.03, dtype=np.float64)
    height = 0.50 + 0.48 * sw_fine + 0.24 * sw_med + 0.14 * stitch - 0.06 * edge_burnish
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_hammered_metal_tile(seed, base_hex, swatch_name, rough_base=0.26, metal_base=0.89, patina_hex="4a321b"):
    """Hammered brass, burnished galley copper, or working brushed stainless steel."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(swatch_name, flatten_strength=0.85, repeat=1)
    macro = _tile_noise(rng, n, (2, 4, 8))

    col = _tint_swatch(sw_rgb, base_hex)
    col *= (0.94 + 0.08 * macro[..., None])

    # Authentic crevice patina in hammered dimples
    crevice = np.clip(-sw_norm * 0.45, 0.0, 1.0)
    patina = _hex(patina_hex)
    col = col * (1.0 - 0.30 * crevice[..., None]) + patina[None, None, :] * (0.30 * crevice[..., None])

    ao = np.clip(0.96 - 0.14 * crevice + 0.04 * sw_norm * 0.2, 0.72, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base + 0.10 * crevice + 0.04 * np.abs(macro) - 0.03 * np.clip(sw_norm, 0.0, 1.0), 0.18, 0.48)
    metal = np.clip(metal_base - 0.16 * crevice, 0.65, 0.96)
    height = 0.50 + 0.44 * sw_fine + 0.28 * sw_med + 0.03 * macro
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.5)


def _make_eye_iris_tile(seed):
    """Tile 10: Soulful, warm, large amber-gold iridescent alien eye (planar-mapped front of eyeball).
    Large expressive dark pupil + expansive honey-amber striated iris + smoky dark-olive amphibian
    sclera (NO startled white stare!), matching Rill's beloved gentle eyes in rill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    nx = (x - n * 0.5) / (n * 0.5)
    ny = (y - n * 0.5) / (n * 0.5)  # -1 top, +1 bottom
    r = np.sqrt(nx * nx + ny * ny)
    # Large warm soulful slightly oval pupil matching Rill's signature friendly eyes!
    r_pupil = np.sqrt((nx / 0.94) ** 2 + (ny / 1.06) ** 2)
    theta = np.arctan2(ny, nx)

    # Multi-frequency radial iris stroma fibers
    fibers = np.zeros((n, n), dtype=np.float64)
    for k, amp in ((16, 0.34), (31, 0.28), (57, 0.22), (93, 0.16)):
        ph = rng.uniform(-pi, pi)
        fibers += amp * np.sin(k * theta + ph + 2.0 * r)
    fibers = fibers * 0.5 + 0.5

    swirl = _tile_noise(rng, n, (6, 12, 24)) * 0.5 + 0.5

    # Warm smoky dark-olive/charcoal amphibian outer sclera (replaces harsh white stare!)
    sclera_col = _hex("3e4847") * (0.90 + 0.12 * swirl[..., None])
    sclera_edge = np.clip((r - 0.78) / 0.22, 0.0, 1.0)
    sclera_col = sclera_col * (1.0 - 0.42 * sclera_edge[..., None]) + _hex("1d2426")[None, None, :] * (0.42 * sclera_edge[..., None])

    # Expansive warm amber-gold iridescent iris stroma (r in 0.40 .. 0.84)
    amber_deep = _hex("9e4e0a")
    amber_mid = _hex("df8c18")
    amber_gold = _hex("ffd15c")
    limbal_dark = _hex("1c1816")

    iris_t = np.clip((r - 0.40) / 0.44, 0.0, 1.0)
    collarette = np.exp(-((r - 0.50) / 0.085) ** 2)
    iris_col = (
        amber_mid[None, None, :] * (1.0 - iris_t[..., None])
        + amber_deep[None, None, :] * iris_t[..., None]
    )
    iris_col = iris_col * (0.74 + 0.44 * fibers[..., None]) + amber_gold[None, None, :] * (0.30 * collarette[..., None] * (0.5 + 0.5 * fibers[..., None]))

    # Rich dark limbal outer ring framing the amber iris (r ~ 0.78 .. 0.86)
    limbal = np.exp(-((r - 0.815) / 0.055) ** 2)
    iris_col = iris_col * (1.0 - 0.82 * limbal[..., None]) + limbal_dark[None, None, :] * (0.82 * limbal[..., None])

    # Warm lower-iris caustics glow (simulating real corneal light refraction!)
    lower_glow = np.clip((ny - 0.02) * 1.25, 0.0, 1.0) * np.clip(1.0 - np.abs(r - 0.60) / 0.22, 0.0, 1.0)
    iris_col = np.clip(iris_col + _hex("ffd26e")[None, None, :] * (0.28 * lower_glow[..., None]), 0.0, 1.0)

    # Blend sclera -> expansive iris -> big soulful pupil
    iris_mask = 1.0 / (1.0 + np.exp((r - 0.84) / 0.018))
    pupil_mask = 1.0 / (1.0 + np.exp((r_pupil - 0.43) / 0.016))

    col = sclera_col * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]
    pupil_col = _hex("0a090d")
    col = col * (1.0 - pupil_mask[..., None]) + pupil_col[None, None, :] * pupil_mask[..., None]

    # Soft upper-eyelid ambient shadow across top of eyeball (ny < -0.15)
    top_shadow = np.clip((-ny - 0.15) / 0.60, 0.0, 1.0) ** 1.25
    col = col * (1.0 - 0.50 * top_shadow[..., None])

    # Natural twin corneal specular catchlights (soft living warmth!)
    glint1 = np.exp(-(((nx + 0.24) / 0.075) ** 2 + ((ny + 0.24) / 0.075) ** 2))
    glint2 = np.exp(-(((nx - 0.18) / 0.040) ** 2 + ((ny - 0.18) / 0.040) ** 2)) * 0.42
    col = np.clip(col + np.clip(glint1 + glint2, 0.0, 1.0)[..., None] * 0.72, 0.0, 1.0)

    ao = np.clip(0.98 - 0.28 * top_shadow - 0.16 * limbal, 0.62, 1.0)
    rough = np.clip(0.09 + 0.06 * (1.0 - iris_mask), 0.06, 0.16)
    metal = np.zeros((n, n), dtype=np.float64)
    height = 0.50 + 0.09 * fibers * iris_mask * (1.0 - pupil_mask) - 0.06 * pupil_mask
    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.5)


def _make_lips_plum_tile(seed):
    """Tile 11: Natural organic muted dark-plum/slate-mulberry alien lips & soft orbital crease."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    fine = _tile_noise(rng, n, (16, 32, 56))
    lip_lines = np.sin(2.0 * pi * (x * 46.0 + 0.18 * macro)) * 0.5 + 0.5

    # Natural organic muted slate-plum (blends biologically with jade-sage skin, NOT bright lipstick!)
    base = _hex("3b3441")
    warm = _hex("4f4556")
    deep = _hex("25202a")

    col = base[None, None, :] * (0.86 + 0.18 * lip_lines[..., None] + 0.08 * macro[..., None])
    col = col * 0.80 + warm[None, None, :] * (0.20 * np.clip(macro + 0.4, 0.0, 1.0)[..., None])
    col = col * (1.0 - 0.16 * (1.0 - lip_lines)[..., None]) + deep[None, None, :] * (0.16 * (1.0 - lip_lines)[..., None])

    ao = np.clip(0.95 - 0.10 * (1.0 - lip_lines), 0.78, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.52 + 0.08 * (1.0 - lip_lines) + 0.03 * np.abs(fine), 0.46, 0.66)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.50 + 0.07 * lip_lines + 0.03 * fine
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.8)


def _gimp_enhance(path_albedo: Path) -> bool:
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass (single-threaded GEGL to avoid tile seams)."""
    if not GIMP_CONSOLE.is_file():
        return False
    import os
    tmp_out = path_albedo.with_name(path_albedo.stem + "_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    py_script = (
        "import gi; gi.require_version('Gimp', '3.0'); "
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'rill-micro-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 0.95); c1.set_property('scale', 0.22); c1.set_property('threshold', 0.010); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'rill-filmic-grade'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.02); c2.set_property('brightness', 0.002); "
        "drw.merge_filter(f2); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}')); "
        "img.delete()"
    )
    env = os.environ.copy()
    env["GEGL_THREADS"] = "1"
    env["GEGL_USE_OPENCL"] = "no"
    try:
        res = subprocess.run(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            capture_output=True, text=True, timeout=120, env=env,
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            size, mode = im.size, im.mode
            arr = np.asarray(im.convert("RGB"), dtype=np.int16)
            im.close()
            orig = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.int16)
            max_diff = int(np.max(np.abs(arr - orig)))
            if size == (TILE * 4, TILE * 3) and max_diff < 120:
                if mode != "RGB":
                    Image.fromarray(arr.astype(np.uint8), mode="RGB").save(path_albedo, format="PNG", optimize=True)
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


def build_rill_textures():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tiles = [None] * 12
    # Row 2 (bottom, ty=0)
    tiles[0] = _make_skin_tile(700, "6ab08b", "82bd93", "477c62", "5a9e7c", is_limb=False)
    tiles[1] = _make_skin_tile(701, "62a784", "78b58c", "40725a", "529272", is_limb=True)
    tiles[2] = _make_fabric_tile(702, "dcd0b4", mode="linen", repeat=2)
    tiles[3] = _make_fabric_tile(703, "b34426", mode="apron", repeat=2)
    # Row 1 (middle, ty=1)
    tiles[4] = _make_apron_badge_tile(704)
    tiles[5] = _make_leather_tile(705, "6e3d21")
    tiles[6] = _make_fabric_tile(706, "362840", mode="collar", repeat=2)
    tiles[7] = _make_hammered_metal_tile(707, "dca24a", "pbr_hammered_brass.png", rough_base=0.25, metal_base=0.90, patina_hex="4d3518")
    # Row 0 (top, ty=2)
    tiles[8] = _make_hammered_metal_tile(708, "c8d0d6", "pbr_brushed_titanium.png", rough_base=0.23, metal_base=0.91, patina_hex="535a60")
    tiles[9] = _make_hammered_metal_tile(709, "cc7244", "pbr_hammered_brass.png", rough_base=0.25, metal_base=0.90, patina_hex="4f2a18")
    tiles[10] = _make_eye_iris_tile(710)
    tiles[11] = _make_lips_plum_tile(711)
    _save_atlas("rill", tiles)


if __name__ == "__main__":
    build_rill_textures()
