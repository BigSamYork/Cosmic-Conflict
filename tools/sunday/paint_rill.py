"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR texture atlas generator
for Rill (Ex-Navy Six-Armed Cook & Kharon Orchard Keeper — Sunday Pay / Galley Pass).

Credit: Elena Vance — Character Sculptor, Cloth & Rigging Specialist

Directly composites:
  - tools/sunday/textures/nano_banana/rill_nano.png        (8K-grade macro portrait: olive-jade pores, brow scar, sun-burnished cheeks, gill ridges, weary amber eyes, chapped plum lips & frayed olive-brown woven hood)
  - tools/sunday/textures/nano_banana/pbr_wool_twill.png   (battle-stained chef linen tunic, draped shawl-cloak, dark neck scarf)
  - tools/sunday/textures/nano_banana/pbr_saddle_leather.png (scuffed cognac apron harness, cleaver grip, dermal micro-reticulation)
  - tools/sunday/textures/nano_banana/pbr_hammered_brass.png (tarnished wrist bangles, FreeCAD apron buckles, hammered copper ladle)
  - tools/sunday/textures/nano_banana/pbr_brushed_titanium.png (forged scratched galley cleaver, spatula, fork, tasting spoon)
Finished with a GIMP 3.2 native Python-Fu GEGL look-dev clarity & filmic contrast pass.

12-tile 4x3 Atlas Layout (PNG top-to-bottom -> Blender V=1..0):
  Row 0 (top,    ty=2): 8=forged galley steel, 9=fire-patinated copper, 10=weary amber-gold iris, 11=frayed olive-brown traveler hood/cloak weave
  Row 1 (middle, ty=1): 4=battle-worn ASTRA apron bib, 5=scuffed cognac leather, 6=charcoal-plum scarf & chapped lip tissue, 7=tarnished hammered brass
  Row 2 (bottom, ty=0): 0=registered rill_nano.png face portrait, 1=scarred olive-jade limb/neck dermis, 2=smoke-stained chef linen, 3=oil-stained rust apron canvas
"""
from math import cos, pi, sin, sqrt
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
RILL_NANO = NANO_DIR / "rill_nano.png"
GIMP_CONSOLE = Path(os.environ.get("LOCALAPPDATA", r"C:\Users\lakdu\AppData\Local")) / "Programs" / "GIMP 3" / "bin" / "gimp-console-3.2.exe"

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


def _gauss_blur_np(arr, radius):
    """Non-periodic Gaussian blur via PIL (supports 2D float64 in [0,1] or arbitrary range)."""
    lo, hi = float(np.min(arr)), float(np.max(arr))
    if hi - lo < 1e-9:
        return arr.copy()
    u8 = np.clip((arr - lo) / (hi - lo) * 255.0, 0.0, 255.0).astype(np.uint8)
    im = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return (np.asarray(im, dtype=np.float64) / 255.0) * (hi - lo) + lo


def _height_to_normal(height, strength=2.5):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> Blender V=1)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_swatch(name, flatten_strength=0.85, crop_margin=8, repeat=1):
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
    lum_macro = _periodic_blur(lum, sigma=42.0)
    lum_mean = float(np.mean(lum))
    gain = lum_mean / np.maximum(lum_macro, 0.08)
    gain = 1.0 + flatten_strength * (gain - 1.0)
    flat_rgb = np.clip(arr * gain[..., None], 0.0, 1.0)

    flat_lum = 0.299 * flat_rgb[..., 0] + 0.587 * flat_rgb[..., 1] + 0.114 * flat_rgb[..., 2]
    detail_med = flat_lum - _periodic_blur(flat_lum, sigma=14.0)
    detail_fine = flat_lum - _periodic_blur(flat_lum, sigma=2.8)
    detail_norm = (flat_lum - float(np.mean(flat_lum))) / (float(np.std(flat_lum)) + 1e-6)
    res = (flat_rgb, detail_norm, detail_med, detail_fine)
    _SWATCH_CACHE[key] = res
    return res


def _tint_swatch(sw_rgb, target_hex):
    base = _hex(target_hex)
    sw_mean = np.maximum(np.mean(sw_rgb, axis=(0, 1)), 0.06)
    return np.clip(sw_rgb * (base / sw_mean)[None, None, :], 0.0, 1.0)


def _make_nano_face_tile(limb_col, limb_orm, limb_h):
    """Tile 0: Direct 1:1 sub-pixel registered projection of rill_nano.png onto Rill's 3D face.

    In rill_nano.png (1408x768):
      - Midline x = 704, LeftEye = (539, 248), RightEye = (869, 248), Mouth seam = (704, 630).
      - Crop square 720x720 centered at x=704 (x=344..1064, y=28..748) -> resized to 512x512.
      - Smoothly heals ONLY the two small open eyeball apertures with Rill's own upper/lower eyelid
        dermis so live 3D Eye0/Eye1 + UpperLid0/1 + LowerLid0/1 animate cleanly with zero double-eyes,
        while preserving 100% of rill_nano.png's real brow scar, pores, freckles, sun-burnished
        cheekbones, temple gill ridges, nose, nostrils, lip scar, and chapped plum lips!
    """
    n = TILE
    if not RILL_NANO.is_file():
        return limb_col, limb_orm, _height_to_normal(limb_h, strength=2.6)

    raw = Image.open(RILL_NANO).convert("RGB")
    w0, h0 = raw.size
    sx, sy = w0 / 1408.0, h0 / 768.0
    box = (int(round(344 * sx)), int(round(28 * sy)), int(round(1064 * sx)), int(round(748 * sy)))
    crop = raw.crop(box).resize((n, n), Image.Resampling.LANCZOS)
    face_rgb = np.asarray(crop, dtype=np.float64) / 255.0

    # Gently flatten extreme directional studio shadow so live Godot lights sculpt the 3D bone structure
    lum = 0.299 * face_rgb[..., 0] + 0.587 * face_rgb[..., 1] + 0.114 * face_rgb[..., 2]
    lum_broad = _gauss_blur_np(lum, radius=46)
    gain = 0.44 / np.maximum(lum_broad, 0.14)
    gain = np.clip(1.0 + 0.42 * (gain - 1.0), 0.78, 1.32)
    face_rgb = np.clip(face_rgb * gain[..., None], 0.0, 1.0)

    y, x = np.mgrid[0:n, 0:n] / float(n)  # y=0 top (V=1), y=1 bottom (V=0)

    # Smoothly heal open eyeball sclera/iris inside palpebral fissures ((0.2708, 0.3056) and (0.7292, 0.3056))
    # by vertically blending Rill's real upper & lower eyelid skin across the aperture!
    healed = face_rgb.copy()
    for ex_u in (0.2708, 0.7292):
        du = (x - ex_u) / 0.092
        dv = (y - 0.3056) / 0.044
        r2 = du * du + dv * dv
        eye_mask = np.clip(1.0 - (r2 - 0.55) / 0.55, 0.0, 1.0)
        eye_mask = eye_mask * eye_mask * (3.0 - 2.0 * eye_mask)
        # Sample upper eyelid skin (y ~ 0.252) and lower eyelid skin (y ~ 0.358)
        row_up = int(round(0.252 * n))
        row_lo = int(round(0.358 * n))
        t_v = np.clip((y - 0.262) / 0.088, 0.0, 1.0)[..., None]
        lid_fill = face_rgb[row_up:row_up + 1, :, :] * (1.0 - t_v) + face_rgb[row_lo:row_lo + 1, :, :] * t_v
        # Darken center slightly for natural recessed orbital socket shadow
        socket_ao = 1.0 - 0.32 * np.exp(-r2 * 1.4)[..., None]
        healed = healed * (1.0 - eye_mask[..., None]) + (lid_fill * socket_ao) * eye_mask[..., None]

    # Feather outer border (where hood/background sits in rill_nano.png, |x-0.5| > 0.31) into seamless olive-jade limb dermis!
    rx_m = np.abs(x - 0.5) / 0.345
    ry_m = np.abs(y - 0.50) / 0.475
    r_ellip = np.maximum(rx_m ** 2.6 + (ry_m ** 4.0) * 0.35, ry_m ** 3.2)
    edge_blend = np.clip((r_ellip - 0.62) / 0.34, 0.0, 1.0)
    edge_blend = edge_blend * edge_blend * (3.0 - 2.0 * edge_blend)

    col = healed * (1.0 - edge_blend[..., None]) + limb_col * edge_blend[..., None]

    # Extract real micro-pore, wrinkle, scar & lip-fissure normal height from healed face luminance!
    h_lum = 0.299 * col[..., 0] + 0.587 * col[..., 1] + 0.114 * col[..., 2]
    h_fine = h_lum - _gauss_blur_np(h_lum, radius=2.2)
    h_med = h_lum - _gauss_blur_np(h_lum, radius=9.5)
    face_h = 0.50 + 1.35 * h_fine + 0.55 * h_med
    height = face_h * (1.0 - edge_blend) + limb_h * edge_blend

    ao = np.clip(0.96 + 0.85 * h_fine + 0.35 * h_med, 0.68, 1.0)
    # Specular/roughness breakup: 0.42 on nose bridge/tip & chapped lips vs ~0.72 matte weathered dermis!
    lip_zone = np.exp(-(((x - 0.5) / 0.14) ** 2 + ((y - 0.836) / 0.048) ** 2))
    nose_zone = np.exp(-(((x - 0.5) / 0.055) ** 2 + ((y - 0.54) / 0.15) ** 2))
    cheek_tubercle = (
        np.exp(-(((x - 0.25) / 0.085) ** 2 + ((y - 0.55) / 0.085) ** 2))
        + np.exp(-(((x - 0.75) / 0.085) ** 2 + ((y - 0.55) / 0.085) ** 2))
    )
    col = col * (1.0 - 0.14 * cheek_tubercle[..., None]) + _hex("9e5536")[None, None, :] * (0.14 * cheek_tubercle[..., None])
    oil_sheen = np.clip(np.maximum(lip_zone, nose_zone * 0.92), 0.0, 1.0)
    rough = np.clip(0.72 - 0.30 * oil_sheen - 0.22 * h_fine + 0.04 * cheek_tubercle, 0.40, 0.84)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    orm = np.dstack((ao, rough, metal)) * (1.0 - edge_blend[..., None]) + limb_orm * edge_blend[..., None]
    return np.clip(col, 0.0, 1.0), orm, _height_to_normal(height, strength=2.8)


def _make_limb_skin_tile(seed):
    """Tile 1: Scarred, calloused olive-jade amphibious-humanoid dermis matched directly to rill_nano.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    _, _, le_med, le_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.92, repeat=2)

    # Also sample real organic pore grain from rill_nano.png forehead/cheek patch if available
    nano_fine = np.zeros((n, n), dtype=np.float64)
    if RILL_NANO.is_file():
        raw = Image.open(RILL_NANO).convert("RGB")
        w0, h0 = raw.size
        patch = raw.crop((int(w0 * 0.41), int(h0 * 0.07), int(w0 * 0.59), int(h0 * 0.25))).resize((n // 2, n // 2), Image.Resampling.LANCZOS)
        p_arr = np.asarray(patch, dtype=np.float64) / 255.0
        # Make mirror-tileable 2x2 so zero seam
        top = np.hstack((p_arr, p_arr[:, ::-1, :]))
        full = np.vstack((top, top[::-1, :, :]))
        nlum = 0.299 * full[..., 0] + 0.587 * full[..., 1] + 0.114 * full[..., 2]
        nano_fine = nlum - _periodic_blur(nlum, sigma=3.2)

    macro = _tile_noise(rng, n, (2, 4, 7))
    mottle = _tile_noise(rng, n, (5, 10, 18))
    fine = _tile_noise(rng, n, (22, 40, 64))
    y, x = np.mgrid[0:n, 0:n] / float(n)

    # Weary olive-jade (#6e7d48) + terracotta-sienna tubercle mottling (#9e5536) matched to Clara's audit & rill_nano.png!
    base = _hex("6e7d48") * 0.55 + _hex("746a49") * 0.45
    light = _hex("8a9162")
    crevice = _hex("444729")
    blush = _hex("9e5536")
    freckle_c = _hex("3b311e")

    col = base[None, None, :] * (1.0 + 0.08 * macro[..., None])
    w_hi = np.clip((macro + 0.2) * 0.65, 0.0, 0.65)
    w_cr = np.clip((-mottle - 0.12) * 1.4, 0.0, 0.65)
    w_bl = np.clip((_tile_noise(rng, n, (3, 6)) - 0.28) * 1.5, 0.0, 0.45)

    col = col * (1.0 - w_hi[..., None] * 0.45) + light[None, None, :] * (w_hi[..., None] * 0.45)
    col = col * (1.0 - w_cr[..., None] * 0.42) + crevice[None, None, :] * (w_cr[..., None] * 0.42)
    col = col * (1.0 - w_bl[..., None] * 0.35) + blush[None, None, :] * (w_bl[..., None] * 0.35)

    # Freckles & old pale galley knife/burn scars
    freckles = np.clip((_tile_noise(rng, n, (26, 48)) - 0.48) * 3.8, 0.0, 1.0)
    col = col * (1.0 - 0.32 * freckles[..., None]) + freckle_c[None, None, :] * (0.32 * freckles[..., None])

    scar = np.zeros((n, n), dtype=np.float64)
    for sx, sy, ang, slen in ((0.28, 0.42, 0.55, 0.14), (0.71, 0.66, -0.42, 0.11), (0.52, 0.21, 1.10, 0.09)):
        dx = ((x - sx + 0.5) % 1.0) - 0.5
        dy = ((y - sy + 0.5) % 1.0) - 0.5
        along = dx * cos(ang) + dy * sin(ang)
        across = -dx * sin(ang) + dy * cos(ang)
        scar += np.exp(-((along / slen) ** 2) - ((across / 0.0055) ** 2))
    scar = np.clip(scar, 0.0, 1.0)
    col = col * (1.0 - 0.28 * scar[..., None]) + _hex("9a8770")[None, None, :] * (0.28 * scar[..., None])

    col *= (1.0 + 0.55 * nano_fine[..., None] + 0.28 * le_fine[..., None] + 0.04 * fine[..., None])
    ao = np.clip(0.96 - 0.10 * w_cr - 0.06 * freckles + 0.22 * nano_fine + 0.14 * le_fine - 0.08 * scar, 0.70, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)

    rough = np.clip(0.72 + 0.06 * w_cr - 0.08 * scar + 0.04 * np.abs(fine) - 0.12 * nano_fine, 0.54, 0.86)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.50 + 0.85 * nano_fine + 0.45 * le_fine + 0.18 * le_med + 0.05 * mottle - 0.14 * scar
    return col, np.dstack((ao, rough, metal)), height


def _make_hood_cloak_tile(seed):
    """Tile 11: Frayed, dust-weathered coarse olive-brown woven burlap/twill traveler hood & shawl-cloak,
    compositing real hood weave extracted from rill_nano.png + pbr_wool_twill.png!"""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.86, repeat=2)

    nano_weave = np.zeros((n, n), dtype=np.float64)
    if RILL_NANO.is_file():
        raw = Image.open(RILL_NANO).convert("RGB")
        w0, h0 = raw.size
        # Left hood panel in rill_nano.png: x=225..335, y=280..540
        hpatch = raw.crop((int(w0 * 0.165), int(h0 * 0.36), int(w0 * 0.235), int(h0 * 0.70))).resize((n // 2, n // 2), Image.Resampling.LANCZOS)
        hp = np.asarray(hpatch, dtype=np.float64) / 255.0
        top = np.hstack((hp, hp[:, ::-1, :]))
        full = np.vstack((top, top[::-1, :, :]))
        hlum = 0.299 * full[..., 0] + 0.587 * full[..., 1] + 0.114 * full[..., 2]
        nano_weave = hlum - _periodic_blur(hlum, sigma=5.0)

    y, x = np.mgrid[0:n, 0:n] / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 28))

    # Coarse hopsack/burlap cross-threads matching rill_nano.png's rugged olive-drab hood
    burlap = 0.035 * (np.sin(2.0 * pi * x * 64.0) + np.sin(2.0 * pi * y * 64.0))
    base = _tint_swatch(sw_rgb, "544d34")
    dust_mask = np.clip((macro + 0.18) * 0.85, 0.0, 0.65)
    soot_mask = np.clip((-med - 0.22) * 1.3, 0.0, 0.55)

    col = base * (1.0 + 0.85 * nano_weave[..., None] + burlap[..., None] + 0.08 * macro[..., None])
    col = col * (1.0 - 0.28 * dust_mask[..., None]) + _hex("786f52")[None, None, :] * (0.28 * dust_mask[..., None])
    col = col * (1.0 - 0.32 * soot_mask[..., None]) + _hex("282418")[None, None, :] * (0.32 * soot_mask[..., None])

    ao = np.clip(0.93 + 0.35 * nano_weave + 0.05 * sw_norm * 0.25 - 0.12 * soot_mask, 0.64, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.90 + 0.04 * dust_mask - 0.04 * np.abs(nano_weave), 0.82, 0.98)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.50 + 0.95 * nano_weave + 0.42 * sw_fine + 0.16 * sw_med + 0.14 * burlap
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.1)


def _make_fabric_tile(seed, base_hex, mode="linen", repeat=2):
    """Battle-stained chef linen, oil-weathered rust apron canvas, or soot-charcoal scarf/lip tissue."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.88, repeat=repeat)
    macro = _tile_noise(rng, n, (2, 4, 7))
    med = _tile_noise(rng, n, (6, 12, 22))
    y, x = np.mgrid[0:n, 0:n] / float(n)

    col = _tint_swatch(sw_rgb, base_hex)

    if mode == "linen":
        # Battle-stained, smoke-and-broth-weathered oatmeal/ash linen tunic (NO pristine white toy coat!)
        grime = np.clip((-macro - 0.05) * 1.15, 0.0, 0.65)
        scorch = np.clip((_tile_noise(rng, n, (4, 9, 18)) - 0.30) * 1.6, 0.0, 0.50)
        slub = 0.018 * (np.sin(2.0 * pi * x * 68.0) + np.sin(2.0 * pi * y * 68.0))
        col = col * (0.94 + 0.08 * np.clip(sw_norm, -1.6, 1.6)[..., None] * 0.35 + slub[..., None])
        col = col * (1.0 - 0.34 * grime[..., None]) + _hex("5c5342")[None, None, :] * (0.34 * grime[..., None])
        col = col * (1.0 - 0.25 * scorch[..., None]) + _hex("483828")[None, None, :] * (0.25 * scorch[..., None])
        seam = np.exp(-((y - 0.04) / 0.005) ** 2) + np.exp(-((y - 0.96) / 0.005) ** 2)
        col = col * (1.0 - 0.22 * seam[..., None])
        ao = np.clip(0.94 - 0.14 * seam - 0.10 * grime + 0.04 * sw_norm * 0.2, 0.68, 1.0)
        rough = np.clip(0.87 + 0.05 * grime + 0.03 * np.abs(med), 0.78, 0.96)
        height = 0.50 + 0.38 * sw_fine + 0.14 * sw_med - 0.10 * seam
    elif mode == "apron":
        # Heavy oil-and-soot-stained weathered rust-umber canvas apron
        oil_stain = np.clip((-macro + 0.05) * 1.2, 0.0, 0.65)
        ash_dust = np.clip((med - 0.24) * 1.4, 0.0, 0.40)
        duck = 0.024 * np.sin(2.0 * pi * x * 54.0) * np.sin(2.0 * pi * y * 54.0)
        col = col * (0.92 + 0.08 * med[..., None] + duck[..., None])
        col = col * (1.0 - 0.38 * oil_stain[..., None]) + _hex("36180f")[None, None, :] * (0.38 * oil_stain[..., None])
        col = col * (1.0 - 0.18 * ash_dust[..., None]) + _hex("8f7e68")[None, None, :] * (0.18 * ash_dust[..., None])
        ao = np.clip(0.93 - 0.12 * oil_stain + 0.05 * sw_norm * 0.25, 0.66, 1.0)
        rough = np.clip(0.86 - 0.10 * oil_stain + 0.06 * ash_dust, 0.68, 0.96)
        height = 0.50 + 0.48 * sw_fine + 0.18 * sw_med + 0.04 * duck
    else:
        # Dark soot-plum/charcoal neck gaiter & chapped dark-plum lip interior tissue
        rib = np.sin(2.0 * pi * y * 44.0) * 0.5 + 0.5
        col = col * (0.86 + 0.16 * rib[..., None] + 0.06 * macro[..., None])
        ao = np.clip(0.92 + 0.06 * rib, 0.70, 1.0)
        rough = np.clip(0.78 + 0.08 * (1.0 - rib), 0.66, 0.92)
        height = 0.50 + 0.34 * sw_fine + 0.10 * rib

    col = np.clip(col * ao[..., None], 0.0, 1.0)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.7)


def _make_apron_badge_tile(seed):
    """Tile 4: Battle-worn rust-umber canvas apron bib with distressed cream-ochre 'ASTRA' stencil/embroidery."""
    col, orm, _ = _make_fabric_tile(seed, "7c3520", mode="apron", repeat=2)
    rng = np.random.default_rng(seed + 99)
    n = TILE
    y, x = np.mgrid[0:n, 0:n] / float(n)

    border_img = Image.new("L", (n, n), 0)
    bdraw = ImageDraw.Draw(border_img)
    pad = int(n * 0.065)
    for d in range(pad, n - pad, 14):
        d2 = min(d + 7, n - pad)
        bdraw.line([(d, pad), (d2, pad)], fill=255, width=3)
        bdraw.line([(d, n - pad), (d2, n - pad)], fill=255, width=3)
        bdraw.line([(pad, d), (pad, d2)], fill=255, width=3)
        bdraw.line([(n - pad, d), (n - pad, d2)], fill=255, width=3)
    b_soft = _gauss_blur_np(np.asarray(border_img, dtype=np.float64) / 255.0, radius=0.8)

    seam_img = Image.new("L", (n, n), 0)
    ImageDraw.Draw(seam_img).rectangle([pad - 8, pad - 8, n - pad + 8, n - pad + 8], outline=255, width=4)
    seam_soft = _gauss_blur_np(np.asarray(seam_img, dtype=np.float64) / 255.0, radius=1.8)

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

    letters = ["A", "S", "T", "R", "A"]
    xs = np.linspace(n * 0.22, n * 0.78, len(letters))
    cy = int(n * 0.36)
    for ch, cx_f in zip(letters, xs):
        bbox = draw.textbbox((0, 0), ch, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((int(cx_f - tw * 0.5) - bbox[0], int(cy - th * 0.5) - bbox[1]), ch, fill=255, font=font)
    draw.line([(int(n * 0.25), int(n * 0.49)), (int(n * 0.75), int(n * 0.49))], fill=210, width=4)

    txt_raw = np.asarray(txt_img, dtype=np.float64) / 255.0
    # Weather/fray the embroidery slightly so it looks years old, not factory-new!
    wear = np.clip(0.76 + 0.34 * _tile_noise(rng, n, (8, 18, 36)), 0.35, 1.0)
    stitch_tex = 0.88 + 0.12 * np.sin(2.0 * pi * (x * 120.0 + y * 95.0))
    txt_emb = _gauss_blur_np(txt_raw, radius=0.6) * wear
    txt_shadow = _gauss_blur_np(np.roll(txt_raw, 3, axis=0), radius=1.5)

    cream_thread = _hex("cbb894")
    stitch_col = _hex("a9926e")

    col = col * (1.0 - 0.30 * seam_soft[..., None])
    col = col * (1.0 - 0.26 * np.clip(txt_shadow - txt_emb, 0.0, 1.0)[..., None])
    col = col * (1.0 - 0.75 * b_soft[..., None]) + stitch_col[None, None, :] * (0.75 * b_soft[..., None])
    col = col * (1.0 - 0.86 * txt_emb[..., None]) + (cream_thread[None, None, :] * stitch_tex[..., None]) * (0.86 * txt_emb[..., None])

    ao = np.clip(orm[..., 0] - 0.14 * seam_soft - 0.10 * np.clip(txt_shadow - txt_emb, 0.0, 1.0), 0.62, 1.0)
    rough = np.clip(orm[..., 1] - 0.08 * txt_emb, 0.68, 0.96)
    _, _, sw_med, sw_fine = _load_nano_swatch("pbr_wool_twill.png", flatten_strength=0.88, repeat=2)
    height = 0.50 + 0.44 * sw_fine + 0.16 * sw_med - 0.14 * seam_soft + 0.22 * txt_emb * stitch_tex + 0.12 * b_soft
    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, orm[..., 2])), _height_to_normal(height, strength=2.9)


def _make_leather_tile(seed, base_hex):
    """Scuffed cognac-mahogany saddle leather grounded in Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch("pbr_saddle_leather.png", flatten_strength=0.86, repeat=1)
    macro = _tile_noise(rng, n, (2, 4, 8))
    scuff = np.clip((_tile_noise(rng, n, (6, 14, 28)) - 0.32) * 1.8, 0.0, 0.55)
    y, x = np.mgrid[0:n, 0:n] / float(n)

    col = _tint_swatch(sw_rgb, base_hex) * (0.91 + 0.10 * macro[..., None])
    col = col * (1.0 - 0.26 * scuff[..., None]) + _hex("8c6240")[None, None, :] * (0.26 * scuff[..., None])

    stitch = (
        (np.exp(-((x - 0.08) / 0.008) ** 2) + np.exp(-((x - 0.92) / 0.008) ** 2))
        * np.clip(np.sin(2.0 * pi * y * 28.0), 0.0, 1.0)
    )
    edge_burnish = np.exp(-((x - 0.03) / 0.025) ** 2) + np.exp(-((x - 0.97) / 0.025) ** 2)
    col = col * (1.0 - 0.36 * edge_burnish[..., None])
    col = col * (1.0 - 0.68 * stitch[..., None]) + _hex("c4ad86")[None, None, :] * (0.68 * stitch[..., None])

    ao = np.clip(0.93 + 0.06 * sw_norm * 0.25 - 0.18 * edge_burnish, 0.64, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(0.58 + 0.12 * scuff - 0.10 * edge_burnish + 0.10 * stitch, 0.40, 0.82)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.50 * sw_fine + 0.24 * sw_med + 0.14 * stitch - 0.08 * scuff
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_hammered_metal_tile(seed, base_hex, swatch_name, rough_base=0.30, metal_base=0.86, patina_hex="382614"):
    """Tarnished hammered brass, fire-blackened galley copper, or scratched forged steel."""
    rng = np.random.default_rng(seed)
    n = TILE
    sw_rgb, sw_norm, sw_med, sw_fine = _load_nano_swatch(swatch_name, flatten_strength=0.85, repeat=1)
    macro = _tile_noise(rng, n, (2, 4, 8))

    col = _tint_swatch(sw_rgb, base_hex) * (0.92 + 0.10 * macro[..., None])
    crevice = np.clip(-sw_norm * 0.52 + 0.22 * np.maximum(0.0, -macro), 0.0, 1.0)
    patina = _hex(patina_hex)
    col = col * (1.0 - 0.42 * crevice[..., None]) + patina[None, None, :] * (0.42 * crevice[..., None])

    ao = np.clip(0.95 - 0.18 * crevice + 0.04 * sw_norm * 0.2, 0.66, 1.0)
    col = np.clip(col * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base + 0.16 * crevice + 0.04 * np.abs(macro), 0.18, 0.58)
    metal = np.clip(metal_base - 0.22 * crevice, 0.52, 0.95)
    height = 0.50 + 0.46 * sw_fine + 0.28 * sw_med + 0.04 * macro
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_eye_iris_tile(seed):
    """Tile 10: Deep-set weary photorealistic amber-gold eye matched to rill_nano.png!
    Natural human-amphibian iris ratio (r_iris=0.52, r_pupil=0.20) + dusky bloodshot-weary sclera
    so rotating spherical Eye0/Eye1 look like a tired veteran human-alien, NEVER cartoon saucers!"""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    nx = (x - n * 0.5) / (n * 0.5)
    ny = (y - n * 0.5) / (n * 0.5)
    r = np.sqrt(nx * nx + ny * ny)
    theta = np.arctan2(ny, nx)

    fibers = np.zeros((n, n), dtype=np.float64)
    for k, amp in ((18, 0.34), (35, 0.28), (61, 0.22), (97, 0.16)):
        ph = rng.uniform(-pi, pi)
        fibers += amp * np.sin(k * theta + ph + 1.8 * r)
    fibers = fibers * 0.5 + 0.5
    swirl = _tile_noise(rng, n, (6, 12, 24)) * 0.5 + 0.5

    # Weary dusky warm-ivory/rose-taupe sclera (matches rill_nano.png tired lower caruncle & sclera!)
    sclera_base = _hex("b8a596") * (0.92 + 0.10 * swirl[..., None])
    capillary = np.clip((r - 0.52) / 0.36, 0.0, 1.0)
    vein = np.clip(np.sin(theta * 21.0 + 3.5 * swirl) * 0.5 + 0.5, 0.0, 1.0) ** 4
    sclera_col = sclera_base * (1.0 - 0.38 * capillary[..., None]) + _hex("7a5348")[None, None, :] * (0.38 * capillary[..., None])
    sclera_col = sclera_col * (1.0 - 0.18 * vein[..., None] * capillary[..., None]) + _hex("843c32")[None, None, :] * (0.18 * vein[..., None] * capillary[..., None])

    # Deep burnt-honey & amber-gold iris (r in 0.19 .. 0.52) matched to rill_nano.png [84, 51, 18]..[168, 112, 34]
    amber_deep = _hex("54300c")
    amber_mid = _hex("9e641c")
    amber_gold = _hex("d69838")
    limbal_dark = _hex("1d140c")

    iris_t = np.clip((r - 0.19) / 0.33, 0.0, 1.0)
    collarette = np.exp(-((r - 0.28) / 0.065) ** 2)
    iris_col = amber_mid[None, None, :] * (1.0 - iris_t[..., None]) + amber_deep[None, None, :] * iris_t[..., None]
    iris_col = iris_col * (0.72 + 0.46 * fibers[..., None]) + amber_gold[None, None, :] * (0.32 * collarette[..., None] * fibers[..., None])

    limbal = np.exp(-((r - 0.505) / 0.042) ** 2)
    iris_col = iris_col * (1.0 - 0.85 * limbal[..., None]) + limbal_dark[None, None, :] * (0.85 * limbal[..., None])

    iris_mask = 1.0 / (1.0 + np.exp((r - 0.52) / 0.015))
    pupil_mask = 1.0 / (1.0 + np.exp((r - 0.195) / 0.014))

    col = sclera_col * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]
    col = col * (1.0 - pupil_mask[..., None]) + _hex("070608")[None, None, :] * pupil_mask[..., None]

    # Subtle upper-lid ambient shadow across upper sclera/iris
    top_shadow = np.clip((-ny - 0.18) / 0.65, 0.0, 1.0) ** 1.3
    col = col * (1.0 - 0.42 * top_shadow[..., None])

    ao = np.clip(0.98 - 0.26 * top_shadow - 0.14 * limbal, 0.62, 1.0)
    rough = np.clip(0.06 + 0.08 * (1.0 - iris_mask), 0.05, 0.16)
    metal = np.zeros((n, n), dtype=np.float64)
    height = 0.50 + 0.08 * fibers * iris_mask * (1.0 - pupil_mask) - 0.05 * pupil_mask
    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.4)


def _gimp_enhance(path_albedo: Path) -> bool:
    """Run GIMP 3.2 native Python-Fu GEGL look-dev pass (single-threaded GEGL to avoid tile seams)."""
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'rill-micro-clarity'); "
        "c1 = f1.get_config(); c1.set_property('std-dev', 0.90); c1.set_property('scale', 0.24); c1.set_property('threshold', 0.008); "
        "drw.merge_filter(f1); "
        "f2 = Gimp.DrawableFilter.new(drw, 'gegl:brightness-contrast', 'rill-filmic-grade'); "
        "c2 = f2.get_config(); c2.set_property('contrast', 1.03); c2.set_property('brightness', -0.004); "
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
        tmp_out.unlink(missing_ok=True)
    return False


def _save_atlas(name: str, tiles):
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
    limb_col, limb_orm, limb_h = _make_limb_skin_tile(701)
    # Row 2 (bottom, ty=0)
    tiles[0] = _make_nano_face_tile(limb_col, limb_orm, limb_h)
    tiles[1] = (limb_col, limb_orm, _height_to_normal(limb_h, strength=2.6))
    tiles[2] = _make_fabric_tile(702, "998f79", mode="linen", repeat=2)
    tiles[3] = _make_fabric_tile(703, "7c3520", mode="apron", repeat=2)
    # Row 1 (middle, ty=1)
    tiles[4] = _make_apron_badge_tile(704)
    tiles[5] = _make_leather_tile(705, "5c341c")
    tiles[6] = _make_fabric_tile(706, "34262c", mode="collar", repeat=2)
    tiles[7] = _make_hammered_metal_tile(707, "b88438", "pbr_hammered_brass.png", rough_base=0.31, metal_base=0.86, patina_hex="382510")
    # Row 0 (top, ty=2)
    tiles[8] = _make_hammered_metal_tile(708, "9ea5ab", "pbr_brushed_titanium.png", rough_base=0.29, metal_base=0.88, patina_hex="3d4348")
    tiles[9] = _make_hammered_metal_tile(709, "a85932", "pbr_hammered_brass.png", rough_base=0.30, metal_base=0.87, patina_hex="3b1e10")
    tiles[10] = _make_eye_iris_tile(710)
    tiles[11] = _make_hood_cloak_tile(711)
    _save_atlas("rill", tiles)


if __name__ == "__main__":
    build_rill_textures()
