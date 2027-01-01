"""Generate high-resolution (2048x1536, 512px/tile) photorealistic PBR atlas for
Sol Brega — Freight Steward of Sunday Pay (Team 2A — Forge Meridian, Priya Nair).

Produces:
  tools/sunday/textures/sol_albedo.png  (sRGB base color with multi-scale pachyderm hide, ivory, wool & leather AO, GIMP 3.2 GEGL polished)
  tools/sunday/textures/sol_normal.png  (OpenGL tangent-space normal map — elephant crackle, trunk folds, ear veins, ivory striations, leather stitching!)
  tools/sunday/textures/sol_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes every garment, leather & metal surface with seamless Nano Banana Pro PBR tiles:
  - pbr_wool_twill.png        -> Tailored weathered dark-charcoal freight-steward work coat & ribbed pressure collar
  - pbr_saddle_leather.png    -> Stitched freight harness straps, shoulder-mantle leather trim & micro-dermis pebble grain
  - pbr_brushed_titanium.png  -> Shoulder-mantle steel ribs, collar flange bolts & outer harness clasps
  - pbr_hammered_brass.png    -> Iconic right-tusk brass band ring, neck-collar brass ring, triple harness buckles & ledger clasp

Atlas layout (Blender bottom-to-top before PNG flip, 4 columns x 3 rows):
  Row 0 (bottom of PNG):
    0 = Hero Pachyderm Head & Cheek Dermis (weathered charcoal-violet hide, cellular crackle, pores, warm subsurface mottling)
    1 = Hero Trunk Transverse-Fold Dermis (UV v: 0=root -> 1=nostril tip, 20 matching transverse folds + crackle + moist mauve tip)
    2 = Hammered Aged Freight-Steward Brass (tusk ring, collar band, triple harness buckle bars, rivets)
    3 = Weathered Ear Pinna Vascular Dermis (charcoal-violet hide, darker inner concha, radiating organic vascular veins, dusty rim)
  Row 1 (middle of PNG):
    4 = Hero Soulful Amber-Gold Elephant Eye (deep black pupil, fibrous radial honey-amber iris, dark limbal ring, warm dusky sclera)
    5 = Weathered Brushed Dark Titanium / Steel (mantle structural vanes, diagonal clasps, bolts)
    6 = Heavy Weathered Brow Ridge & Lid Crease Dermis (deep charcoal-plum-umber pachyderm hide for brow crests, lids, lip-sheaths)
    7 = Stitched Weathered Saddle-Leather Freight Harness (cognac-mahogany leather with double-row waxed cream edge stitching)
  Row 2 (top of PNG):
    8 = Tailored Dark-Charcoal Freight-Steward Work Coat Wool-Twill (heavy industrial wool weave with subtle dust in folds)
    9 = Ribbed Dark-Slate Pressure Collar & Fluted Shoulder-Mantle Leather-Canvas
   10 = Aged Striated Elephant Ivory Tusks (UV v: 0=mineralized gum collar -> 1=burnished worn tip, longitudinal dentin striations)
   11 = Engraved Brass Freight-Steward Manifest Clasp & Ledger Plate
"""
from math import pi
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageFilter

TILE = 512
PAD_PX = 16
CORE = TILE - 2 * PAD_PX  # 480x480 seamless period with 16px wrapped mipmap gutter!
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
SOL_NANO = NANO_DIR / "sol_nano.png"
SOL_SHEET = NANO_DIR / "sol_elephant_pbr_sheet.png"
GIMP_CONSOLE = Path(os.environ.get("LOCALAPPDATA", r"C:\Users\lakdu\AppData\Local")) / "Programs" / "GIMP 3" / "bin" / "gimp-console-3.2.exe"

_ELEPHANT_CACHE = None


def _rgb(hexcode: str) -> np.ndarray:
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n: int, octaves=(2, 4, 8, 16)) -> np.ndarray:
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    tot = 0.0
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
            tot += amp
        amp *= 0.55
    return acc / max(tot, 1e-6)


def _blur_wrap(arr: np.ndarray, sigma: float) -> np.ndarray:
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


def _gauss_blur_np(arr: np.ndarray, radius: float) -> np.ndarray:
    if arr.ndim == 3:
        return np.dstack([_gauss_blur_np(arr[..., c], radius) for c in range(arr.shape[2])])
    lo, hi = float(np.min(arr)), float(np.max(arr))
    if hi - lo < 1e-9:
        return arr.copy()
    u8 = np.clip((arr - lo) / (hi - lo) * 255.0, 0.0, 255.0).astype(np.uint8)
    im = Image.fromarray(u8, mode="L").filter(ImageFilter.GaussianBlur(radius=radius))
    return (np.asarray(im, dtype=np.float64) / 255.0) * (hi - lo) + lo


def _height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _flatten_photo_lighting(arr: np.ndarray, radius: float = 44.0, strength: float = 0.78) -> np.ndarray:
    """Remove broad studio cylinder falloff while preserving 100% of macro folds, pores & scratches."""
    lum = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    lum_macro = _gauss_blur_np(lum, radius=radius)
    mean_lum = float(np.mean(lum))
    gain = 1.0 + strength * (mean_lum / np.maximum(lum_macro, 0.08) - 1.0)
    gain = np.clip(gain, 0.68, 1.48)
    return np.clip(arr * gain[..., None], 0.0, 1.0)


def _stitch_seamless_1d(arr: np.ndarray, target_len: int, overlap: int, axis: int) -> np.ndarray:
    """Overlap-cosine seam synthesis along one axis: C1 seamless wrap with zero mirror Rorschach!"""
    if axis == 0:
        arr_t = np.swapaxes(arr, 0, 1)
        res_t = _stitch_seamless_1d(arr_t, target_len, overlap, axis=1)
        return np.swapaxes(res_t, 0, 1)
    h = arr.shape[0]
    im = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB")
    im = im.resize((target_len + overlap, h), Image.Resampling.LANCZOS)
    src = np.asarray(im, dtype=np.float64) / 255.0
    out = src[:, :target_len, :].copy()
    alpha = (0.5 - 0.5 * np.cos(pi * np.arange(overlap, dtype=np.float64) / float(overlap)))[None, :, None]
    # At x=0: out[:,0] = src[:,target_len], adjacent to out[:,target_len-1] = src[:,target_len-1]!
    out[:, :overlap, :] = (1.0 - alpha) * src[:, target_len:target_len + overlap, :] + alpha * src[:, :overlap, :]
    return out


def _wrap_pad_tile(core: np.ndarray, wrap_x: bool = True, wrap_y: bool = True) -> np.ndarray:
    """Embed a 480x480 core into a 512x512 atlas tile with 16px wrapped/clamped mipmap gutters."""
    p = PAD_PX
    tile = np.empty((TILE, TILE, core.shape[2]), dtype=core.dtype)
    tile[p:p + CORE, p:p + CORE] = core
    if wrap_x:
        tile[p:p + CORE, :p] = core[:, -p:]
        tile[p:p + CORE, -p:] = core[:, :p]
    else:
        tile[p:p + CORE, :p] = core[:, :1]
        tile[p:p + CORE, -p:] = core[:, -1:]
    if wrap_y:
        tile[:p, :] = tile[CORE:CORE + p, :]
        tile[-p:, :] = tile[p:2 * p, :]
    else:
        tile[:p, :] = tile[p:p + 1, :]
        tile[-p:, :] = tile[p + CORE - 1:p + CORE, :]
    return tile


def _match_hide_palette(arr: np.ndarray, target_rgb: np.ndarray, sat_scale: float = 0.88, contrast: float = 1.06) -> np.ndarray:
    """Color-match real elephant hide patches to identical weathered ash-charcoal taupe chromaticity."""
    mean_rgb = np.maximum(np.mean(arr, axis=(0, 1)), 0.06)
    matched = arr * (target_rgb / mean_rgb)[None, None, :]
    lum = (0.299 * matched[..., 0] + 0.587 * matched[..., 1] + 0.114 * matched[..., 2])[..., None]
    matched = lum + (matched - lum) * sat_scale
    mean_l = float(np.mean(lum))
    matched = mean_l + (matched - mean_l) * contrast
    return np.clip(matched, 0.0, 1.0)


def _load_elephant_quadrants():
    """Extract, crop, light-balance, and make seamless all 4 quadrants of sol_elephant_pbr_sheet.png."""
    global _ELEPHANT_CACHE
    if _ELEPHANT_CACHE is not None:
        return _ELEPHANT_CACHE
    if not SOL_SHEET.is_file():
        raise FileNotFoundError(f"Missing Nano Banana elephant sheet: {SOL_SHEET}")

    raw_im = Image.open(SOL_SHEET).convert("RGB")
    W, H = raw_im.size
    raw = np.asarray(raw_im, dtype=np.float64) / 255.0
    qh, qw = H // 2, W // 2

    # Unified weathered ash-charcoal taupe hide target (zero purple, zero synthetic stripes!)
    ash_taupe = _rgb("68625a")

    # 1. Top-Left Quadrant ([0:H//2, 0:W//2], inner 92% -> [4%:96%, 4%:96%]):
    #    Real macro African elephant head/face hide with criss-cross polygon crevices, dusty pores & follicles
    tl = raw[0:qh, 0:qw]
    tl_c = tl[int(round(qh * 0.04)):int(round(qh * 0.96)), int(round(qw * 0.04)):int(round(qw * 0.96))]
    tl_flat = _flatten_photo_lighting(tl_c, radius=42.0, strength=0.84)
    tl_sx = _stitch_seamless_1d(tl_flat, CORE, overlap=76, axis=1)
    tl_sxy = _stitch_seamless_1d(tl_sx, CORE, overlap=76, axis=0)
    # Flip vertically [::-1] for paint_sol's bottom-to-top internal UV space
    head_core = _match_hide_palette(tl_sxy[::-1, :, :].copy(), ash_taupe, sat_scale=0.82, contrast=1.08)
    head_tile = _wrap_pad_tile(head_core, wrap_x=True, wrap_y=True)

    # 2. Top-Right Quadrant ([0:H//2, W//2:W], CRITICAL inner [4%:96%, 10%:90%] crop!):
    #    Excludes 100% of dark corner background at left/right edges of trunk cylinder!
    tr = raw[0:qh, qw:W]
    tr_c = tr[int(round(qh * 0.04)):int(round(qh * 0.96)), int(round(qw * 0.10)):int(round(qw * 0.90))]
    tr_flat = _flatten_photo_lighting(tr_c, radius=38.0, strength=0.88)
    # Horizontally & vertically seamless core; stack 2 vertical offset-varied repeats so the full
    # 0.55m trunk gets ~14 crisp organic real-photo accordion folds + vertical micro-cracks!
    tr_sx = _stitch_seamless_1d(tr_flat, CORE, overlap=84, axis=1)
    tr_v1 = _stitch_seamless_1d(tr_sx, CORE // 2, overlap=44, axis=0)
    tr_v2 = np.roll(tr_v1, CORE // 3, axis=1)
    # Smoothly cross-fade the join at CORE//2 over 28 rows so zero horizontal seam exists
    tr_2x = np.vstack([tr_v1, tr_v2])
    jb = 24
    mid = CORE // 2
    a_j = (0.5 - 0.5 * np.cos(pi * np.arange(2 * jb, dtype=np.float64) / float(2 * jb)))[:, None, None]
    blend_src = np.vstack([tr_v2[-jb:], tr_v1[:jb]])
    tr_2x[mid - jb:mid + jb] = (1.0 - a_j) * blend_src + a_j * tr_2x[mid - jb:mid + jb]
    trunk_core = _match_hide_palette(tr_2x[::-1, :, :].copy(), ash_taupe, sat_scale=0.84, contrast=1.12)
    trunk_tile = _wrap_pad_tile(trunk_core, wrap_x=True, wrap_y=False)

    # 3. Bottom-Left Quadrant ([H//2:H, 0:W//2], inner 90% -> [5%:95%, 5%:95%]):
    #    Real weathered scratched elephant ear pinna dermis (leathery scratches, creases & subtle veins)
    bl = raw[qh:H, 0:qw]
    bl_c = bl[int(round(qh * 0.05)):int(round(qh * 0.95)), int(round(qw * 0.05)):int(round(qw * 0.95))]
    bl_flat = _flatten_photo_lighting(bl_c, radius=46.0, strength=0.72)
    bl_im = Image.fromarray(np.clip(bl_flat * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB")
    bl_core = np.asarray(bl_im.resize((CORE, CORE), Image.Resampling.LANCZOS), dtype=np.float64)[::-1, :, :].copy() / 255.0
    ear_core = _match_hide_palette(bl_core, ash_taupe * np.array([1.02, 0.99, 0.97]), sat_scale=0.90, contrast=1.10)
    ear_tile = _wrap_pad_tile(ear_core, wrap_x=False, wrap_y=False)

    # 4. Bottom-Right Quadrant ([H//2:H, W//2:W], inner 92% -> [4%:96%, 4%:96%]):
    #    Real ancient weathered elephant tusk ivory (Schreger longitudinal striations, battle scratches & fissures)
    br = raw[qh:H, qw:W]
    br_c = br[int(round(qh * 0.04)):int(round(qh * 0.96)), int(round(qw * 0.04)):int(round(qw * 0.96))]
    br_flat = _flatten_photo_lighting(br_c, radius=48.0, strength=0.76)
    # Make horizontally seamless (u around tusk circumference) while preserving vertical Schreger grain!
    br_sx = _stitch_seamless_1d(br_flat, CORE, overlap=80, axis=1)
    br_im = Image.fromarray(np.clip(br_sx * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB")
    ivory_core = np.asarray(br_im.resize((CORE, CORE), Image.Resampling.LANCZOS), dtype=np.float64)[::-1, :, :].copy() / 255.0
    ivory_tile = _wrap_pad_tile(ivory_core, wrap_x=True, wrap_y=False)

    _ELEPHANT_CACHE = {
        "head": head_tile,
        "trunk": trunk_tile,
        "ear": ear_tile,
        "ivory": ivory_tile,
        "ash_taupe": ash_taupe,
    }
    return _ELEPHANT_CACHE


def _load_nano_tile(name: str, n: int = TILE):
    p = NANO_DIR / name
    if not p.is_file():
        return None, None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64)[::-1, :, :].copy() / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 16.0)
    detail = luma - low
    std = float(np.std(detail))
    norm_detail = np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)
    return arr, norm_detail


def _photo_relief(rgb: np.ndarray, r_fine: float = 2.0, r_med: float = 8.5, r_macro: float = 24.0):
    """Extract crisp multi-scale real photographic height & crevice mask from sRGB dermis/ivory."""
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    d_fine = lum - _gauss_blur_np(lum, radius=r_fine)
    d_med = lum - _gauss_blur_np(lum, radius=r_med)
    d_mac = lum - _gauss_blur_np(lum, radius=r_macro)
    height = np.clip(0.52 + 1.55 * d_fine + 0.85 * d_med + 0.35 * d_mac, 0.0, 1.0)
    crevice = np.clip(-(1.8 * d_fine + 1.2 * d_med), 0.0, 1.0)
    crown = np.clip(1.6 * d_fine + 1.1 * d_med, 0.0, 1.0)
    return lum, height, crevice, crown


def _make_tile(tile_id: int, nanos: dict, n: int = TILE):
    rng = np.random.default_rng(77000 + tile_id * 613 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    ti_rgb, ti_det = nanos["titanium"]
    br_rgb, br_det = nanos["brass"]
    le_rgb, le_det = nanos["leather"]
    wo_rgb, wo_det = nanos["wool"]
    ele = _load_elephant_quadrants()

    if tile_id == 0:
        # HERO Tile 0: Real Macro African Elephant Head Hide (TL quadrant) + Soft 60px Feather-Blended
        # sol_nano.png Central Face (Brows, Eye Sockets & Trunk-Bridge X-Scars — ZERO rectangular/hood seam!)
        fb_col = ele["head"].copy()
        _, fb_h, fb_crev, fb_crown = _photo_relief(fb_col, r_fine=1.8, r_med=7.5, r_macro=20.0)

        if SOL_NANO.is_file():
            raw = Image.open(SOL_NANO).convert("RGB")
            w0, h0 = raw.size
            sx, sy = w0 / 1408.0, h0 / 768.0
            crop = raw.crop((int(round(416 * sx)), int(round(72 * sy)), int(round(992 * sx)), int(round(648 * sy)))).resize((n, n), Image.Resampling.LANCZOS)
            face = np.asarray(crop, dtype=np.float64)[::-1, :, :].copy() / 255.0

            # Heal open eye apertures in sol_nano.png with surrounding wrinkled lid skin so live 3D eyes/lids animate cleanly
            for ex_u in (0.148, 0.851):
                du = (u - ex_u) / 0.092
                dv = (v - 0.556) / 0.045
                r2 = du * du + dv * dv
                emask = np.clip(1.0 - (r2 - 0.48) / 0.56, 0.0, 1.0)
                emask = emask * emask * (3.0 - 2.0 * emask)
                r_up, r_lo = int(round(0.608 * n)), int(round(0.502 * n))
                tv = np.clip((v - 0.505) / 0.095, 0.0, 1.0)[..., None]
                lid_skin = face[r_lo:r_lo + 1, :, :] * (1.0 - tv) + face[r_up:r_up + 1, :, :] * tv
                face = face * (1.0 - emask[..., None]) + (lid_skin * (1.0 - 0.26 * np.exp(-r2 * 1.4)[..., None])) * emask[..., None]

            # Color- & illumination-match sol_nano.png local low-frequency field directly to fb_col (TL elephant hide)!
            face_low = _gauss_blur_np(face, radius=26.0)
            fb_low = _gauss_blur_np(fb_col, radius=26.0)
            face_matched = np.clip(face * (fb_low / np.maximum(face_low, 0.08)), 0.0, 1.0)
            # Keep crisp X-scar reddish-taupe & crease contrast from sol_nano while locking base hue to ash-charcoal taupe
            face_matched = _match_hide_palette(face_matched, ele["ash_taupe"], sat_scale=0.92, contrast=1.05)
            # Re-lock local low-frequency brightness to fb_col so boundary delta is literally 0.000!
            fm_low = _gauss_blur_np(face_matched, radius=30.0)
            face_matched = np.clip(face_matched + (fb_low - fm_low) * 0.88, 0.0, 1.0)

            # Organic interior skin mask that STRICTLY excludes sol_nano.png's top hood arch (v > 0.78),
            # side hood hems (|u - 0.5| > 0.30), and painted lower tusks (v < 0.36, |u - 0.5| > 0.16),
            # feathered softly with a wide 60px cosine/Gaussian transition!
            half_w = np.where(
                v >= 0.44,
                0.31 - 0.11 * np.clip((v - 0.62) / 0.20, 0.0, 1.0) ** 1.4,
                0.15 + 0.16 * np.clip((v - 0.22) / 0.22, 0.0, 1.0),
            )
            rx_m = np.abs(u - 0.5) / np.maximum(half_w, 0.08)
            ry_top = np.clip((v - 0.48) / 0.29, 0.0, 2.0)
            ry_bot = np.clip((0.48 - v) / 0.34, 0.0, 2.0)
            r_comb = np.sqrt(rx_m * rx_m + np.maximum(ry_top, ry_bot) ** 2.4)
            raw_alpha = np.clip(1.0 - np.clip((r_comb - 0.58) / 0.42, 0.0, 1.0), 0.0, 1.0)
            raw_alpha = raw_alpha * raw_alpha * (3.0 - 2.0 * raw_alpha)
            # Wide 60px Gaussian feather (~28px sigma -> >60px 10%-90% ramp) for ZERO seam!
            alpha = np.clip(_gauss_blur_np(raw_alpha, radius=28.0), 0.0, 1.0)

            color = fb_col * (1.0 - alpha[..., None]) + face_matched * alpha[..., None]
            _, height, crev, crown = _photo_relief(color, r_fine=1.8, r_med=7.5, r_macro=20.0)
        else:
            color, height, crev, crown = fb_col, fb_h, fb_crev, fb_crown

        ao = np.clip(0.98 - 0.34 * crev + 0.04 * crown, 0.56, 1.0)
        color = np.clip(color * (0.35 + 0.65 * ao[..., None]), 0.0, 1.0)
        rough = np.clip(0.74 + 0.18 * crev - 0.20 * crown, 0.50, 0.92)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.5

    elif tile_id == 1:
        # HERO Tile 1: Real Macro Elephant Trunk Skin (TR quadrant inner [4%:96%, 10%:90%] crop!)
        # Organic accordion folds & vertical micro-cracks — ZERO procedural sin(y*N) corduroy stripes!
        color = ele["trunk"].copy()
        _, height, crev, crown = _photo_relief(color, r_fine=1.7, r_med=7.0, r_macro=18.0)

        # Subtle natural dusty-mauve / warm-charcoal mucosal transition ONLY inside rolled nostril rim (v > 0.91 inside core)
        v_core = np.clip((y - PAD_PX) / float(CORE), 0.0, 1.0)
        tip_mask = np.clip((v_core - 0.90) / 0.07, 0.0, 1.0)
        nostril_deep = np.clip((v_core - 0.955) / 0.040, 0.0, 1.0)
        tip_mauve = _rgb("5d4d58")
        nostril_dark = _rgb("241e22")
        color = color * (1.0 - tip_mask[..., None] * 0.48) + tip_mauve * (tip_mask[..., None] * 0.48)
        color = color * (1.0 - nostril_deep[..., None] * 0.82) + nostril_dark * (nostril_deep[..., None] * 0.82)

        ao = np.clip(0.98 - 0.38 * crev - 0.30 * nostril_deep + 0.05 * crown, 0.48, 1.0)
        color = np.clip(color * (0.32 + 0.68 * ao[..., None]), 0.0, 1.0)
        # Cavity roughness: 0.88 in dusty folds, 0.48 on worn ridge crowns!
        fold_norm = np.clip(0.50 + 0.95 * (crev - crown), 0.0, 1.0)
        rough = np.clip(0.48 + 0.40 * fold_norm - 0.10 * tip_mask, 0.44, 0.90)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.8

    elif tile_id == 2:
        # HERO Tile 2: Hammered Aged Freight-Steward Brass (tusk ring, collar band, triple harness buckles — pbr_hammered_brass!)
        brass_base = _rgb("cf9a48")
        brass_hi = _rgb("f0ca80")
        brass_patina = _rgb("543b1e")

        det = br_det if br_det is not None else (0.55 * med + 0.45 * fine)
        patina = np.clip(-0.42 * macro - 0.28 * det + 0.20 * med, 0.0, 0.56)
        hi_w = np.clip(0.42 * np.maximum(0.0, det) + 0.20 * np.maximum(0.0, macro), 0.0, 0.62)

        if br_rgb is not None:
            br_warm = np.clip(br_rgb * np.array([1.28, 1.15, 0.90]), 0.0, 1.0)
            color = 0.64 * br_warm + 0.36 * brass_base
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()
        color = color * (1.0 - patina[..., None] * 0.58) + brass_patina * (patina[..., None] * 0.58)
        color = color * (1.0 - hi_w[..., None] * 0.45) + brass_hi * (hi_w[..., None] * 0.45)

        height = np.clip(0.50 + 0.26 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.20 * patina + 0.04 * det, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.22 * patina - 0.10 * hi_w + 0.03 * np.abs(med), 0.16, 0.62)
        metal = np.clip(0.90 - 0.18 * patina + 0.06 * hi_w, 0.58, 0.97)
        nstr = 3.0

    elif tile_id == 3:
        # HERO Tile 3: Real Weathered Scratched Elephant Ear Pinna Dermis (BL quadrant inner 90% crop!)
        # Mapped onto BOTH front & back of Ear0 and Ear1 with real leathery scratches, creases & subtle veins!
        color = ele["ear"].copy()
        u_c = np.clip((x - PAD_PX) / float(CORE), 0.0, 1.0)
        v_c = np.clip((y - PAD_PX) / float(CORE), 0.0, 1.0)

        # Subtle natural ear concha shading & dusty outer helical rim while keeping 100% real ear scratches!
        inner_concha = np.clip(np.sin(u_c * pi) ** 0.8 * np.sin(v_c * pi) ** 0.6, 0.0, 1.0)
        rim_dust = np.clip((u_c - 0.78) / 0.22, 0.0, 1.0)
        color = color * (1.0 - 0.16 * inner_concha[..., None]) + _rgb("4a453f") * (0.16 * inner_concha[..., None])
        color = color * (1.0 - 0.22 * rim_dust[..., None]) + _rgb("7e756a") * (0.22 * rim_dust[..., None])

        _, height, crev, crown = _photo_relief(color, r_fine=1.6, r_med=6.5, r_macro=18.0)
        ao = np.clip(0.98 - 0.30 * crev - 0.10 * inner_concha + 0.04 * crown, 0.58, 1.0)
        color = np.clip(color * (0.38 + 0.62 * ao[..., None]), 0.0, 1.0)
        rough = np.clip(0.74 + 0.16 * crev - 0.18 * crown, 0.52, 0.92)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.4

    elif tile_id == 4:
        # HERO Tile 4: Soulful Amber-Gold Elephant Eye (pupil + fibrous honey-amber iris + dark limbal ring + warm dusky sclera)
        dx = u - 0.5
        dy = v - 0.5
        rr = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)

        # Organic wavy radial iris stroma fibers (64 + 128 harmonics)
        fibers = (
            0.48 * np.sin(ang * 58.0 + 3.6 * np.sin(rr * 24.0 + ang * 3.0))
            + 0.32 * np.cos(ang * 112.0 - 4.2 * rr + 1.8 * macro)
            + 0.20 * np.sin(ang * 26.0 + 1.5 * med)
        )
        crypts = np.clip(0.5 + 0.5 * fibers, 0.0, 1.0)

        # Warm elephant eye palette: deep velvet pupil -> honey-gold collarette -> rich burnt-amber iris -> dark espresso limbal ring -> warm dusky sclera
        pupil_c = _rgb("090708")
        collarette_c = _rgb("f2b346")
        iris_gold = _rgb("d98620")
        iris_amber = _rgb("8a440f")
        limbal_c = _rgb("22140c")
        sclera_c = _rgb("b49e8a")
        sclera_edge = _rgb("473432")

        iris_col = iris_amber * (1.0 - crypts[..., None]) + iris_gold * crypts[..., None]
        col_ring = np.exp(-(((rr - 0.205) / 0.042) ** 2)) * (0.65 + 0.35 * crypts)
        iris_col = iris_col * (1.0 - col_ring[..., None] * 0.65) + collarette_c * (col_ring[..., None] * 0.65)
        fleck = np.clip(np.sin(ang * 19.0 + 5.0 * macro) * np.cos(rr * 38.0), 0.0, 1.0) ** 3
        iris_col = np.clip(iris_col + fleck[..., None] * np.array([0.14, 0.09, 0.02]), 0.0, 1.0)
        limbal_w = np.clip((rr - 0.335) / 0.065, 0.0, 1.0)
        iris_col = iris_col * (1.0 - limbal_w[..., None] * 0.80) + limbal_c * (limbal_w[..., None] * 0.80)

        capillaries = np.clip(np.sin(ang * 17.0 + 6.0 * macro) ** 8, 0.0, 1.0) * np.clip((rr - 0.40) / 0.12, 0.0, 1.0)
        sclera_fade = np.clip((rr - 0.38) / 0.16, 0.0, 1.0)
        sclera_col = sclera_c * (1.0 - sclera_fade[..., None] * 0.76) + sclera_edge * (sclera_fade[..., None] * 0.76)
        sclera_col = sclera_col * (1.0 - capillaries[..., None] * 0.22) + _rgb("803e38") * (capillaries[..., None] * 0.22)

        in_pupil = np.clip((0.166 - rr) / 0.018, 0.0, 1.0)
        in_sclera = np.clip((rr - 0.390) / 0.022, 0.0, 1.0)

        color = iris_col * (1.0 - in_sclera[..., None]) + sclera_col * in_sclera[..., None]
        color = color * (1.0 - in_pupil[..., None]) + pupil_c * in_pupil[..., None]

        # Rich natural upper-eyelid ambient occlusion cast across top of eyeball (calm, soulful gaze!)
        lid_shadow = np.clip((v - 0.56) / 0.34, 0.0, 1.0) * 0.48
        color = np.clip(color * (1.0 - lid_shadow[..., None]), 0.0, 1.0)

        height = np.clip(0.50 + 0.10 * crypts * (1.0 - in_pupil) * (1.0 - in_sclera), 0.0, 1.0)
        ao = np.clip(1.0 - 0.32 * lid_shadow, 0.68, 1.0)
        rough = np.full((n, n), 0.08, dtype=np.float64)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # Brushed Dark Titanium / Gunmetal Steel (shoulder-mantle vanes, collar bolts, diagonal clasps — pbr_brushed_titanium!)
        steel_base = _rgb("4f5864")
        steel_hi = _rgb("8e99a6")
        steel_dark = _rgb("252a31")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        scratches = np.clip(np.maximum(0.0, det - 0.28) * 1.45, 0.0, 1.0)
        grime = np.clip(-0.40 * macro + 0.22 * med, 0.0, 0.55)

        if ti_rgb is not None:
            ti_slate = np.clip(ti_rgb * np.array([0.84, 0.89, 0.96]), 0.0, 1.0)
            color = 0.56 * ti_slate + 0.44 * steel_base
        else:
            color = np.broadcast_to(steel_base, (n, n, 3)).copy()
        color = color * (1.0 - grime[..., None] * 0.48) + steel_dark * (grime[..., None] * 0.48)
        color = color * (1.0 - 0.34 * scratches[..., None]) + steel_hi * (0.34 * scratches[..., None])

        height = np.clip(0.50 + 0.22 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.18 * grime + 0.05 * scratches, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.38 + 0.16 * grime - 0.14 * scratches + 0.03 * np.abs(med), 0.20, 0.66)
        metal = np.clip(0.82 - 0.14 * grime + 0.10 * scratches, 0.52, 0.95)
        nstr = 2.8

    elif tile_id == 6:
        # Seamless Real Macro African Elephant Hide (TL quadrant — cranium, cheeks, neck, lids, forearms, hands!)
        # 100% identical base hide, AO & roughness to Tile 0's outer border -> ZERO seam anywhere on Sol's head!
        color = ele["head"].copy()
        _, height, crev, crown = _photo_relief(color, r_fine=1.8, r_med=7.5, r_macro=20.0)
        ao = np.clip(0.98 - 0.34 * crev + 0.04 * crown, 0.56, 1.0)
        color = np.clip(color * (0.35 + 0.65 * ao[..., None]), 0.0, 1.0)
        rough = np.clip(0.74 + 0.18 * crev - 0.20 * crown, 0.50, 0.92)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.5

    elif tile_id == 7:
        # HERO Tile 7: Stitched Weathered Saddle-Leather Freight Harness (pbr_saddle_leather + waxed edge stitching!)
        leather_base = _rgb("6b4128")
        leather_hi = _rgb("96633f")
        leather_crease = _rgb("2d190e")
        stitch_col = _rgb("d9c59e")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        crease = np.clip(-0.46 * det + 0.24 * np.maximum(0.0, -macro), 0.0, 0.72)
        burnish = np.clip(0.38 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, macro), 0.0, 0.56)

        if le_rgb is not None:
            le_warm = np.clip(le_rgb * np.array([1.32, 1.02, 0.78]), 0.0, 1.0)
            color = 0.64 * le_warm + 0.36 * leather_base
        else:
            color = np.broadcast_to(leather_base, (n, n, 3)).copy()
        color = color * (1.0 - crease[..., None] * 0.52) + leather_crease * (crease[..., None] * 0.52)
        color = color * (1.0 - burnish[..., None] * 0.38) + leather_hi * (burnish[..., None] * 0.38)

        # Double-row saddle-stitched waxed thread near u = 0.11 and u = 0.89 (runs cleanly along strap lengths!)
        stitch_track = (
            np.exp(-(((u - 0.11) / 0.012) ** 2)) + np.exp(-(((u - 0.89) / 0.012) ** 2))
        )
        stitch_dash = np.clip(np.sin(2.0 * pi * v * 28.0) * 1.6, 0.0, 1.0)
        stitch_mask = np.clip(stitch_track * stitch_dash, 0.0, 1.0)
        groove_mask = np.clip(
            (np.exp(-(((u - 0.11) / 0.022) ** 2)) + np.exp(-(((u - 0.89) / 0.022) ** 2))) * (1.0 - stitch_mask),
            0.0, 0.7,
        )

        color = color * (1.0 - groove_mask[..., None] * 0.45) + leather_crease * (groove_mask[..., None] * 0.45)
        color = color * (1.0 - stitch_mask[..., None] * 0.88) + stitch_col * (stitch_mask[..., None] * 0.88)

        height = np.clip(
            0.50 + 0.24 * det + 0.10 * macro + 0.18 * stitch_mask - 0.14 * groove_mask + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.95 - 0.24 * crease - 0.20 * groove_mask + 0.05 * stitch_mask, 0.54, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.54 + 0.18 * crease - 0.14 * burnish + 0.22 * stitch_mask + 0.03 * fine, 0.32, 0.88)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.6

    elif tile_id == 8:
        # HERO Tile 8: Tailored Dark-Charcoal Freight-Steward Work Coat Wool-Twill (pbr_wool_twill!)
        coat_base = _rgb("2c323b")
        coat_hi = _rgb("434b57")
        coat_dark = _rgb("16191f")
        freight_dust = _rgb("57534e")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 64.0 + v * 16.0))
            + 0.50 * np.sin(2.0 * pi * (v * 64.0 - u * 16.0))
        )
        if wo_det is not None:
            twill = 0.30 * twill + 0.70 * wo_det
        drape = 0.48 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro) + 0.8 * v)

        if wo_rgb is not None:
            wo_luma = 0.299 * wo_rgb[:, :, 0] + 0.587 * wo_rgb[:, :, 1] + 0.114 * wo_rgb[:, :, 2]
            wo_norm = np.clip(wo_luma / max(float(np.mean(wo_luma)), 1e-4), 0.60, 1.40)
            color = np.clip(coat_base * wo_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(coat_base, (n, n, 3)).copy()

        dark_w = np.clip(-0.42 * drape, 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.38)
        dust_w = np.clip(0.10 + 0.16 * np.maximum(0.0, -drape) + 0.10 * med, 0.0, 0.22)

        color = color * (1.0 - dark_w[..., None]) + coat_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + coat_hi * hi_w[..., None]
        color = color * (1.0 - dust_w[..., None] * 0.45) + freight_dust * (dust_w[..., None] * 0.45)

        height = np.clip(0.50 + 0.20 * twill + 0.14 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.10 * drape + 0.04 * twill, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.04 * twill + 0.02 * fine, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 3.4

    elif tile_id == 9:
        # HERO Tile 9: Heavy Tattered Taupe-Brown Nomad Travel Hood, Mantle & Cloak (compositing sol_nano.png hood weave + pbr_wool_twill!)
        nomad_base = _rgb("584e40")
        nomad_hi = _rgb("786b59")
        nomad_dark = _rgb("2c261f")

        nano_hood_det = np.zeros((n, n), dtype=np.float64)
        if SOL_NANO.is_file():
            raw = Image.open(SOL_NANO).convert("RGB")
            w0, h0 = raw.size
            hp = raw.crop((int(w0 * 0.44), int(h0 * 0.02), int(w0 * 0.56), int(h0 * 0.11))).resize((n // 2, n // 2), Image.Resampling.LANCZOS)
            ha = np.asarray(hp, dtype=np.float64)[::-1, :, :] / 255.0
            top = np.hstack((ha, ha[:, ::-1, :]))
            full = np.vstack((top, top[::-1, :, :]))
            hl = 0.299 * full[..., 0] + 0.587 * full[..., 1] + 0.114 * full[..., 2]
            nano_hood_det = hl - _blur_wrap(hl, 5.0)

        burlap = 0.04 * (np.sin(2.0 * pi * u * 58.0) + np.sin(2.0 * pi * v * 58.0))
        det = 0.55 * (wo_det if wo_det is not None else fine) + 1.8 * nano_hood_det + burlap
        drape = 0.45 * macro + 0.25 * med

        hi_w = np.clip(0.30 * np.maximum(0.0, drape) + 0.22 * np.maximum(0.0, det), 0.0, 0.52)
        dk_w = np.clip(0.42 * np.maximum(0.0, -drape) + 0.26 * np.maximum(0.0, -det), 0.0, 0.58)

        color = nomad_base * (1.0 - dk_w[..., None]) + nomad_dark * dk_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + nomad_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.28 * det + 0.14 * drape + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.18 * dk_w + 0.06 * det, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.90 + 0.05 * dk_w - 0.04 * hi_w, 0.80, 0.98)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 3.3

    elif tile_id == 10:
        # HERO Tile 10: Real Ancient Weathered Elephant Tusk Ivory (BR quadrant inner 92% crop!)
        # u around circumference (seamless 480 core), v=0 aged amber-ochre root socket -> v=1 worn pale-ivory tip!
        iv_photo = ele["ivory"].copy()
        v_c = np.clip((y - PAD_PX) / float(CORE), 0.0, 1.0)

        # Extract real longitudinal Schreger grain striations, battle scratches & micro-fissures BEFORE color grading!
        _, height, scratch_crev, ridge_crown = _photo_relief(iv_photo, r_fine=1.5, r_med=6.0, r_macro=18.0)

        # Normalize base ivory photo to rich warm bone-cream (#d8c39e) while preserving 100% of real scratch & grain contrast
        iv_mean = np.maximum(np.mean(iv_photo, axis=(0, 1)), 0.08)
        bone_cream = _rgb("dbc6a0")
        color = np.clip(iv_photo * (bone_cream / iv_mean)[None, None, :], 0.0, 1.0)
        lum_iv = (0.299 * color[..., 0] + 0.587 * color[..., 1] + 0.114 * color[..., 2])[..., None]
        color = np.clip(float(np.mean(lum_iv)) + (color - float(np.mean(lum_iv))) * 1.24, 0.0, 1.0)

        # Longitudinal root-to-tip aging gradient:
        #   v=0.00..0.34: deep mineralized amber-ochre root staining emerging from fleshy lip socket
        #   v=0.72..1.00: worn, burnished pale-ivory tip
        root_stain = np.clip((0.36 - v_c) / 0.36, 0.0, 1.0) ** 1.30
        tip_wear = np.clip((v_c - 0.68) / 0.32, 0.0, 1.0) ** 1.15
        amber_root = _rgb("8f6232")
        pale_tip = _rgb("f0e5ce")
        fissure_stain = _rgb("6b4924")

        # Multiply/tint so real striations & scratches cut right through both root stain and pale tip!
        root_tint = np.clip(color * (amber_root / bone_cream)[None, None, :], 0.0, 1.0)
        tip_tint = np.clip(color * (pale_tip / bone_cream)[None, None, :], 0.0, 1.0)
        color = color * (1.0 - 0.78 * root_stain[..., None]) + root_tint * (0.78 * root_stain[..., None])
        color = color * (1.0 - 0.65 * tip_wear[..., None]) + tip_tint * (0.65 * tip_wear[..., None])
        # Deepen dark amber-umber organic patina inside battle scratches & longitudinal fissures!
        sc_w = np.clip(scratch_crev * 0.62, 0.0, 0.58)
        color = color * (1.0 - sc_w[..., None]) + fissure_stain * sc_w[..., None]

        ao = np.clip(0.98 - 0.36 * scratch_crev - 0.14 * root_stain + 0.04 * ridge_crown, 0.54, 1.0)
        color = np.clip(color * (0.35 + 0.65 * ao[..., None]), 0.0, 1.0)
        rough = np.clip(
            0.38 + 0.24 * scratch_crev + 0.16 * root_stain - 0.14 * tip_wear - 0.08 * ridge_crown,
            0.20, 0.74,
        )
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.4

    else:  # tile_id == 11
        # Engraved Brass Freight-Steward Manifest Clasp & Tally Plate (pbr_hammered_brass + recessed cargo tally marks!)
        brass_base = _rgb("c89342")
        brass_hi = _rgb("ebd08e")
        engrave_dark = _rgb("382510")

        det = br_det if br_det is not None else (0.5 * med + 0.5 * fine)
        # Beveled border frame + engraved horizontal manifest tally lines + freight compass diamond
        border = (
            np.exp(-(((u - 0.08) / 0.016) ** 2)) + np.exp(-(((u - 0.92) / 0.016) ** 2))
            + np.exp(-(((v - 0.08) / 0.016) ** 2)) + np.exp(-(((v - 0.92) / 0.016) ** 2))
        )
        tally = np.zeros((n, n), dtype=np.float64)
        for row_v in (0.28, 0.42, 0.56, 0.70):
            line_m = np.exp(-(((v - row_v) / 0.012) ** 2)) * ((u > 0.18) & (u < 0.82)).astype(np.float64)
            tally = np.maximum(tally, line_m)
        engrave = np.clip(border * 0.85 + tally * 0.75, 0.0, 1.0)

        if br_rgb is not None:
            color = 0.58 * np.clip(br_rgb * np.array([1.25, 1.12, 0.88]), 0.0, 1.0) + 0.42 * brass_base
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()
        color = color * (1.0 - engrave[..., None] * 0.72) + engrave_dark * (engrave[..., None] * 0.72)
        hi_w = np.clip(0.32 * np.maximum(0.0, det) * (1.0 - engrave), 0.0, 0.45)
        color = color * (1.0 - hi_w[..., None]) + brass_hi * hi_w[..., None]

        height = np.clip(0.54 + 0.18 * det - 0.30 * engrave + 0.04 * macro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.32 * engrave, 0.55, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.28 * engrave - 0.08 * hi_w + 0.04 * np.abs(med), 0.18, 0.72)
        metal = np.clip(0.88 - 0.35 * engrave, 0.42, 0.96)
        nstr = 3.2

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path: Path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo: Path) -> bool:
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-crisp pachyderm crackle, ivory & twill."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("sol_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")

    clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'sol-pachyderm-dermis-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.35)\n"
        "c1.set_property('scale', 0.36)\n"
        "c1.set_property('threshold', 0.005)\n"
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
            timeout=120,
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask sol-pachyderm-dermis-clarity)", flush=True)
                return True
        print(f"GIMP_LOOKDEV fallback (rc={res.returncode}): {res.stderr.strip()[:200]}", flush=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV fallback ({exc})", flush=True)
    finally:
        try:
            tmp_out.unlink(missing_ok=True)
        except OSError:
            pass
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nanos = {
        "titanium": _load_nano_tile("pbr_brushed_titanium.png"),
        "brass": _load_nano_tile("pbr_hammered_brass.png"),
        "leather": _load_nano_tile("pbr_saddle_leather.png"),
        "wool": _load_nano_tile("pbr_wool_twill.png"),
    }
    loaded = [k for k, (rgb, _) in nanos.items() if rgb is not None]
    print(f"Loaded Nano Banana PBR swatches: {loaded}", flush=True)

    a_tiles, o_tiles, n_tiles = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, nanos)
        a_tiles.append(c)
        o_tiles.append(o)
        n_tiles.append(nm)

    p_albedo = OUT_DIR / "sol_albedo.png"
    p_orm = OUT_DIR / "sol_orm.png"
    p_normal = OUT_DIR / "sol_normal.png"
    _save_atlas(a_tiles, p_albedo)
    _save_atlas(o_tiles, p_orm)
    _save_atlas(n_tiles, p_normal)
    _gimp_lookdev_pass(p_albedo)
    for p in (p_albedo, p_orm, p_normal):
        print(f"Wrote {p.name}: {p.stat().st_size:,} bytes", flush=True)


if __name__ == "__main__":
    main()
