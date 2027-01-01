"""Generate 2048x1536 (512px/tile, 4x3 atlas) photorealistic PBR textures for Jo Sayer
(Sunday Pay's copper-scaled manta-ray Pilot).

Credit: Studio Vespera — Clara Lindqvist (Team 3B)

Produces under tools/sunday/textures/:
  - jo_albedo.png  (sRGB base color with deep inter-scale & stitch AO, GIMP 3.2 GEGL look-dev polished)
  - jo_normal.png  (OpenGL tangent-space normal map — crisp imbricated copper scales, twill, leather, fin rays)
  - jo_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes pilot gear & copper dermal detail with Nano Banana Pro seamless PBR swatches:
  - pbr_wool_twill.png       -> Tailored midnight-navy frontier pilot flight jacket & ribbed collar
  - pbr_saddle_leather.png   -> Stitched chestnut flight harness straps
  - pbr_hammered_brass.png   -> Hammered-brass triple harness buckles, collar seal ring & copper scale dimpling
  - pbr_brushed_titanium.png -> Pressure collar latch fittings & subtle micro-grain

4x3 Atlas Layout (Blender bottom-to-top before PNG vertical flip):
  Row 0 (V = 0..1/3):
    0 = Hero overlapping hammered-copper & burnt-terracotta biological dermal scales
    1 = Fine transitional copper-terracotta cheek/brow/neck scales
    2 = Weathered hammered-brass / brushed-gold collar seal ring, buckles & rivets (pbr_hammered_brass.png)
    3 = Soft warm cream-terracotta & apricot marine rostrum/chin skin with fine pores
  Row 1 (V = 1/3..2/3):
    4 = Dedicated photorealistic sea-turquoise marine eye (low-glare iris, horizontal pupil, lid shadow)
    5 = Tailored weathered midnight-navy frontier pilot wool-twill flight jacket (pbr_wool_twill.png)
    6 = Ribbed dark midnight-slate neoprene/twill pressure neck collar & yoke trim
    7 = Stitched chestnut saddle-leather flight harness straps (pbr_saddle_leather.png)
  Row 2 (V = 2/3..1):
    8 = Striated aquatic manta cephalic wing-fin membrane (warm copper root -> translucent amber edge)
    9 = Stitched midnight-navy pilot chest nameplate patch with embossed cream-gold "SAYER"
   10 = Warm burnt-terracotta & mahogany organic dermal tissue (lips, eyelids, nostril rims, barbels)
   11 = Striated burnished copper-bronze dermal cartilage (twin crown crests & integrated brow ridges)
"""
from math import pi
import os
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TILE = 640
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
JO_NANO = NANO_DIR / "jo_nano.png"
JO_SHEET = NANO_DIR / "jo_pbr_sheet.png"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")
_JO_SHEET_CACHE = None


def _stitch_seamless_1d(arr: np.ndarray, target_len: int, overlap: int, axis: int) -> np.ndarray:
    """Overlap-cosine seam synthesis along one axis: C1 seamless wrap with zero mirror Rorschach."""
    if axis == 0:
        return np.swapaxes(_stitch_seamless_1d(np.swapaxes(arr, 0, 1), target_len, overlap, axis=1), 0, 1)
    h = arr.shape[0]
    u8 = np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    im = Image.fromarray(u8, mode="RGB").resize((target_len + overlap, h), Image.Resampling.LANCZOS)
    src = np.asarray(im, dtype=np.float64) / 255.0
    out = src[:, :target_len, :].copy()
    alpha = (0.5 - 0.5 * np.cos(pi * np.arange(overlap, dtype=np.float64) / float(overlap)))[None, :, None]
    out[:, :overlap, :] = (1.0 - alpha) * src[:, target_len:target_len + overlap, :] + alpha * src[:, :overlap, :]
    return out


def _make_seamless_2d(patch: np.ndarray, n: int, overlap_frac: float = 0.22, tile_rep: int = 1) -> np.ndarray:
    """Turn an inner quadrant crop into a seamless tiled (n, n, 3) array."""
    sub = max(64, n // max(1, tile_rep))
    ov = max(12, int(round(sub * overlap_frac)))
    s1 = _stitch_seamless_1d(patch, sub, ov, axis=1)
    s2 = _stitch_seamless_1d(s1, sub, ov, axis=0)
    if tile_rep > 1:
        tiled = np.tile(s2, (tile_rep, tile_rep, 1))
        if tiled.shape[0] != n or tiled.shape[1] != n:
            u8 = np.clip(tiled * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
            tiled = np.asarray(Image.fromarray(u8, mode="RGB").resize((n, n), Image.Resampling.LANCZOS), dtype=np.float64) / 255.0
        return tiled
    return s2


def _flatten_lighting(arr: np.ndarray, sigma: float = 42.0, strength: float = 0.72) -> np.ndarray:
    """Remove broad macro vignette/falloff while keeping 100% of scute bevels, pits, and salt flecks."""
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), sigma).astype(np.float64)
    mean_l = float(np.mean(lum))
    gain = np.clip(1.0 + strength * (mean_l / np.maximum(low, 0.06) - 1.0), 0.70, 1.42)
    return np.clip(arr * gain[:, :, None], 0.0, 1.0)


def _harmonize_verdigris_to_jo_slate(arr: np.ndarray) -> np.ndarray:
    """Harmonize Bottom-Left scale sheet's green verdigris patina to jo_nano.png's dark oxidized slate
    while preserving 100% of tarnished hammered-copper scales, scratches, and inter-scale crevices."""
    out = arr.copy()
    r, g, b = out[:, :, 0], out[:, :, 1], out[:, :, 2]
    # Detect cool/greenish patina (where G exceeds R) vs warm copper (where R > G)
    patina_w = np.clip((g - r + 0.03) / 0.14, 0.0, 1.0)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    slate_r = lum * 0.74
    slate_g = lum * 0.84
    slate_b = lum * 0.90
    out[:, :, 0] = r * (1.0 - patina_w * 0.88) + slate_r * (patina_w * 0.88)
    out[:, :, 1] = g * (1.0 - patina_w * 0.88) + slate_g * (patina_w * 0.88)
    out[:, :, 2] = b * (1.0 - patina_w * 0.88) + slate_b * (patina_w * 0.88)
    # Match overall contrast & richness to jo_nano.png
    return np.clip(out * np.array([1.02, 0.96, 0.94])[None, None, :] * 0.92, 0.0, 1.0)


def _load_jo_pbr_quadrants(n: int = TILE) -> dict:
    """Load & sanitize all 4 quadrants of tools/sunday/textures/nano_banana/jo_pbr_sheet.png (1024x1024),
    cropping the clean inner ~90% of each quadrant (and avoiding black background regions on TR & BR!)."""
    global _JO_SHEET_CACHE
    if _JO_SHEET_CACHE is not None and _JO_SHEET_CACHE.get("n") == n:
        return _JO_SHEET_CACHE
    if not JO_SHEET.is_file():
        raise FileNotFoundError(f"Missing Nano Banana Jo PBR sheet: {JO_SHEET}")

    raw = np.asarray(Image.open(JO_SHEET).convert("RGB"), dtype=np.float64) / 255.0
    H, W, _ = raw.shape
    qh, qw = H // 2, W // 2
    m_y, m_x = int(qh * 0.055), int(qw * 0.055)  # Clean inner ~89% margin -> zero quadrant border lines!

    # 1. Top-Left: Interlocking hexagonal tarnished hammered-copper & oxidized dark-slate cranial scutes!
    tl_crop = _flatten_lighting(raw[m_y:qh - m_y, m_x:qw - m_x, :], sigma=52.0, strength=0.62)
    scutes_crown = _make_seamless_2d(tl_crop, n, overlap_frac=0.22, tile_rep=2)[::-1, :, :].copy()
    scutes_forehead = _make_seamless_2d(tl_crop, n, overlap_frac=0.22, tile_rep=3)[::-1, :, :].copy()

    # 2. Top-Right: Aquatic manta mouth & cartilaginous oral plates + dermal denticles!
    #    Inspecting TR [0:qh, qw:W]: top ~24% is black sky; y=[148..348], x=[68..444] holds the full-bleed
    #    sleek cartilaginous upper/lower oral plates, micro-denticle lip rim, and segmented inner oral plates!
    tr_full = raw[0:qh, qw:W, :]
    tr_lip_strip = tr_full[int(qh * 0.535):int(qh * 0.695), int(qw * 0.12):int(qw * 0.88), :]   # Cartilaginous lip plate & denticles
    tr_cav_strip = tr_full[int(qh * 0.340):int(qh * 0.530), int(qw * 0.14):int(qw * 0.86), :]   # Segmented inner manta oral plates

    # Stitch horizontally seamless and grade from neutral silver-slate to Jo's dark slate-bronze wet-satin cartilage!
    lip_h = n - int(n * 0.46)
    cav_h = int(n * 0.46)
    lip_s = _stitch_seamless_1d(tr_lip_strip, n, max(16, n // 6), axis=1)
    lip_s = cv2.resize(lip_s.astype(np.float32), (n, lip_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)
    cav_s = _stitch_seamless_1d(tr_cav_strip, n, max(16, n // 6), axis=1)
    cav_s = cv2.resize(cav_s.astype(np.float32), (n, cav_h), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)

    # Color-grade lip_s -> dark slate-bronze cartilaginous oral plate (#2d3233 .. #5d574e) matching jo_nano.png!
    lip_lum = 0.299 * lip_s[:, :, 0] + 0.587 * lip_s[:, :, 1] + 0.114 * lip_s[:, :, 2]
    lip_low = cv2.GaussianBlur(lip_lum.astype(np.float32), (0, 0), 18.0).astype(np.float64)
    lip_det = lip_lum - lip_low
    lip_norm = np.clip(0.50 + lip_det / (float(np.std(lip_det)) * 2.4 + 1e-5) * 0.50, 0.0, 1.0)
    # Preserve natural rim shading (darker near inner oral cleft row 0, burnished ridge in mid-plate)
    v_lip = np.linspace(0.0, 1.0, lip_h)[:, None]
    rim_curve = 0.72 + 0.34 * np.sin(np.clip(v_lip * pi, 0.0, pi))
    c_lip_dark = _rgb("1d2122")
    c_lip_mid = _rgb("383e3f")
    c_lip_bronze = _rgb("5c5349")
    oral_lip = (c_lip_dark * (1.0 - lip_norm[..., None]) + c_lip_mid * lip_norm[..., None]) * rim_curve[..., None]
    bronze_glint = np.clip((lip_norm - 0.52) / 0.48, 0.0, 1.0) * np.sin(np.clip(v_lip * pi, 0.0, pi))
    oral_lip = oral_lip * (1.0 - bronze_glint[..., None] * 0.55) + c_lip_bronze * (bronze_glint[..., None] * 0.55)

    # Color-grade cav_s -> deep pelagic slate-bronze segmented inner oral plates (zero pure-black void!)
    cav_lum = 0.299 * cav_s[:, :, 0] + 0.587 * cav_s[:, :, 1] + 0.114 * cav_s[:, :, 2]
    cav_t = np.clip(cav_lum / max(float(np.percentile(cav_lum, 95)), 0.15), 0.0, 1.0)
    oral_cav = _rgb("090c10") * (1.0 - cav_t[..., None]) + _rgb("2b3135") * cav_t[..., None]

    # Stack V=0..0.46 = inner segmented oral cavity, V=0.46..1.0 = cartilaginous lip plate & denticles!
    oral_tile = np.vstack([oral_cav[::-1, :, :], oral_lip[::-1, :, :]])
    # Softly feather the V=0.46 lip-to-cavity seam over 14 px
    seam_y = cav_h
    for dy in range(-7, 8):
        ry = seam_y + dy
        if 0 <= ry < n:
            a_s = 0.5 + 0.5 * (dy / 7.5)
            oral_tile[ry] = oral_cav[::-1][min(cav_h - 1, max(0, cav_h - 1 + dy))] * (1.0 - a_s) + oral_lip[::-1][min(lip_h - 1, max(0, dy))] * a_s

    # High-frequency cartilaginous denticle & plate detail strip for sharpening T_FACE_NANO's mouth!
    mouth_hi_strip = cv2.resize(lip_norm.astype(np.float32), (n, n // 4), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)

    # 3. Bottom-Left: Overlapping hammered-copper & oxidized-slate scales for square jaw sides, neck & occiput!
    bl_crop = _harmonize_verdigris_to_jo_slate(_flatten_lighting(raw[qh + m_y:H - m_y, m_x:qw - m_x, :], sigma=48.0, strength=0.68))
    scales_body = _make_seamless_2d(bl_crop, n, overlap_frac=0.22, tile_rep=3)[::-1, :, :].copy()
    scales_fine = _make_seamless_2d(bl_crop, n, overlap_frac=0.22, tile_rep=4)[::-1, :, :].copy()

    # 4. Bottom-Right: Striated manta fin membrane! Crop upper-left/central clean interior [538:856, 538:980]
    #    avoiding the small black background triangle in the far bottom-right corner!
    br_crop = raw[qh + m_y:qh + int(qh * 0.67), qw + m_x:W - int(qw * 0.085), :]
    # Transpose so ribbed fin rays sweep radially outward along +U (root -> tip) across Fin0/1!
    br_oriented = np.swapaxes(br_crop, 0, 1)
    fin_tex = cv2.resize(br_oriented.astype(np.float32), (n, n), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)[::-1, :, :].copy()
    # Harmonize fin root (u -> 0) with oxidized dark-slate pedicle & tarnished copper membrane matching jo_nano.png
    u_grid = np.linspace(0.0, 1.0, n)[None, :, None]
    fin_tex = np.clip(fin_tex * np.array([0.96, 0.90, 0.88])[None, None, :], 0.0, 1.0)
    root_shade = np.clip((0.28 - u_grid) / 0.28, 0.0, 1.0) * 0.42
    fin_tex = fin_tex * (1.0 - root_shade) + _rgb("363d42")[None, None, :] * root_shade

    _JO_SHEET_CACHE = {
        "n": n,
        "scutes_crown": scutes_crown,
        "scutes_forehead": scutes_forehead,
        "oral_tile": np.clip(oral_tile, 0.0, 1.0),
        "mouth_hi_strip": mouth_hi_strip,
        "scales_body": scales_body,
        "scales_fine": scales_fine,
        "fin_tex": np.clip(fin_tex, 0.0, 1.0),
    }
    return _JO_SHEET_CACHE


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
    pad = max(4, int(sigma * 3.0 + 1))
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _height_to_normal(height: np.ndarray, strength: float = 2.8) -> np.ndarray:
    """OpenGL tangent-space normal map (+X right, +Y up in Blender V)."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_tile(name: str, n: int = TILE, repeat: int = 1):
    p = NANO_DIR / name
    if not p.is_file():
        return None, None
    im = Image.open(p).convert("RGB")
    if repeat > 1:
        sub = n // repeat
        im_s = im.resize((sub, sub), Image.Resampling.LANCZOS)
        tiled = Image.new("RGB", (n, n))
        for ry in range(repeat):
            for rx in range(repeat):
                tiled.paste(im_s, (rx * sub, ry * sub))
        im = tiled
    else:
        im = im.resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 20.0)
    detail = luma - low
    std = float(np.std(detail))
    norm_detail = np.clip(detail / max(std * 2.3, 1e-5), -1.0, 1.0)
    return arr, norm_detail


def _imbricated_copper_scales(u, v, cols=10, rows=11, macro=None, med=None,
                              hammer_det=None, relief_scale=1.0):
    """True overlapping imbricated biological marine-copper scales with domed crowns,
    subtle hammered-copper dimple luster, warm translucent bevel rims, and deep overlap AO.
    """
    if macro is None:
        macro = np.zeros_like(u)
    if med is None:
        med = np.zeros_like(u)
    if hammer_det is None:
        hammer_det = np.zeros_like(u)

    # Gentle organic flow warp so scales read as living dermis, not rigid tiles
    uw = u * cols + 0.13 * macro + 0.04 * med
    vw = v * rows + 0.11 * macro + 0.03 * med

    best_h = np.zeros_like(u)
    best_ao = np.full_like(u, 0.44)
    best_rim = np.zeros_like(u)
    best_crown = np.zeros_like(u)
    best_var = np.full_like(u, 0.5)
    best_depth_rank = np.full_like(u, -1e6)

    base_row = np.floor(vw).astype(np.int32)
    for dr in (-1, 0, 1, 2):
        r_idx = base_row + dr
        stagger = 0.5 * (r_idx & 1)
        u_shift = uw - stagger
        base_col = np.floor(u_shift).astype(np.int32)
        for dc in (-1, 0, 1):
            c_idx = base_col + dc
            lu = (u_shift - (c_idx + 0.5)) * 1.04
            lv = (vw - (r_idx + 0.5))

            # Rounded teardrop/shield marine scale: broader at upper root (+lv), cascading DOWNWARD to rounded tip (-lv)!
            taper = np.clip(0.92 + 0.24 * lv, 0.52, 1.16)
            dx = lu / taper
            dy = (lv - 0.08) * 0.90
            rad2 = (dx / 0.56) ** 2 + (dy / 0.70) ** 2

            inside = rad2 < 1.0
            if not np.any(inside):
                continue

            dome = np.sqrt(np.clip(1.0 - rad2, 0.0, 1.0))
            # Slight central longitudinal spine + subtle hammered micro-dimple across dome
            keel = np.exp(-((dx / 0.24) ** 2)) * np.clip(1.0 - ((lv - 0.04) / 0.65) ** 2, 0.0, 1.0)
            shingle_tilt = np.clip(0.72 - 0.28 * lv, 0.30, 1.04)
            h_val = (0.26 + 0.56 * (dome ** 0.68) + 0.11 * keel + 0.045 * hammer_det * dome) * shingle_tilt
            h_val = h_val * relief_scale + (1.0 - relief_scale) * 0.45

            # Higher rows (larger +v = crown) lap OVER lower rows (smaller v = rostrum) so scales shingle downward!
            rank = r_idx.astype(np.float64) * 1.15 + h_val * 0.45
            win = inside & (rank > best_depth_rank)

            # Soft dark inter-scale crevice shadow right around each scale's root & edge
            edge_ao = np.clip(0.46 + 0.56 * (dome ** 0.50), 0.40, 1.0)
            rim_mask = np.clip((1.0 - dome) * 2.2, 0.0, 1.0) * np.clip(dome * 4.5, 0.0, 1.0)
            crown_mask = np.clip((dome - 0.35) / 0.65, 0.0, 1.0)

            rc = r_idx % rows
            cc = c_idx % cols
            hsh = ((rc * 73856093) ^ (cc * 19349663)) & 0xFFFF
            var = (hsh.astype(np.float64) / 65535.0)

            best_depth_rank = np.where(win, rank, best_depth_rank)
            best_h = np.where(win, h_val, best_h)
            best_ao = np.where(win, edge_ao, best_ao)
            best_rim = np.where(win, rim_mask, best_rim)
            best_crown = np.where(win, crown_mask, best_crown)
            best_var = np.where(win, var, best_var)

    return np.clip(best_h, 0.0, 1.0), np.clip(best_ao, 0.38, 1.0), best_rim, best_crown, best_var


def _make_eye_tile(n: int = TILE):
    """Dedicated photorealistic sea-turquoise marine eye with REDUCED GLARE.
    Array row 0 = Blender V=0 (bottom), row n-1 = Blender V=1 (top).
    """
    rng = np.random.default_rng(7041)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    du = u - 0.5
    dv = v - 0.5
    r = np.sqrt(du * du + dv * dv)
    theta = np.arctan2(dv, du)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24))

    # --- Muted Marine Sclera (warm sage-ivory, NO glaring pure white!) ---
    sclera_center = _rgb("aebcb3")
    sclera_edge = _rgb("54635c")
    sclera_warm = _rgb("8d7a69")
    sclera_fall = np.clip((r - 0.33) / 0.18, 0.0, 1.0)
    color = sclera_center * (1.0 - sclera_fall[..., None]) + sclera_edge * sclera_fall[..., None]
    # Very subtle peripheral vascular warmth near socket margin
    vein_wave = np.sin(theta * 19.0 + 3.2 * macro) * np.sin(theta * 7.0 - 2.1 * med)
    vein_mask = np.clip((r - 0.39) / 0.11, 0.0, 1.0) * np.clip(vein_wave * 0.5 + 0.5, 0.0, 1.0) ** 3 * 0.25
    color = color * (1.0 - vein_mask[..., None]) + sclera_warm * vein_mask[..., None]

    # --- Rich Sea-Turquoise & Deep Jade Iris (r = 0.0 .. 0.365) ---
    iris_r = 0.365
    iris_t = np.clip(r / iris_r, 0.0, 1.0)
    iris_mask = np.clip((iris_r + 0.012 - r) / 0.024, 0.0, 1.0)

    # Multi-frequency radial stroma fibers (organic marine iris texture)
    ang_noise = np.zeros_like(theta)
    for freq, amp in ((18, 0.30), (37, 0.26), (64, 0.22), (112, 0.14)):
        ph = rng.uniform(-pi, pi)
        ang_noise += amp * np.sin(theta * freq + ph + 1.8 * r * np.sin(theta * 5.0 + ph))
    fibers = np.clip(0.5 + 0.45 * ang_noise, 0.0, 1.0)
    furrows = 0.5 + 0.5 * np.sin(r * 135.0 + 1.2 * macro)

    # Palette carefully tuned for cinema photorealism (vivid sea-turquoise without blown-out glare)
    iris_limbus = _rgb("13383b")     # Deep pelagic teal limbal ring
    iris_outer = _rgb("236f6d")      # Rich ocean turquoise-teal
    iris_mid = _rgb("4aa49a")        # Sea-turquoise mid stroma
    iris_hi = _rgb("7dc4b5")         # Delicate seafoam-jade fiber highlight
    iris_collarette = _rgb("9c9658") # Warm golden-ochre inner marine ring

    iris_col = iris_outer * (1.0 - fibers[..., None]) + iris_mid * fibers[..., None]
    fiber_hi = np.clip((fibers - 0.58) / 0.42, 0.0, 1.0) * (1.0 - iris_t * 0.45)
    iris_col = iris_col * (1.0 - fiber_hi[..., None] * 0.55) + iris_hi * (fiber_hi[..., None] * 0.55)

    # Subtle golden-ochre collarette ring around pupil
    coll = np.exp(-((iris_t - 0.52) / 0.11) ** 2) * (0.32 + 0.35 * fibers)
    iris_col = iris_col * (1.0 - coll[..., None]) + iris_collarette * coll[..., None]

    # Deep limbal ring framing the iris
    limbus = np.clip((iris_t - 0.78) / 0.22, 0.0, 1.0) ** 1.35
    iris_col = iris_col * (1.0 - limbus[..., None] * 0.85) + iris_limbus * (limbus[..., None] * 0.85)
    # Subtle concentric contraction furrow shading
    iris_col *= (0.90 + 0.13 * furrows[..., None])

    color = color * (1.0 - iris_mask[..., None]) + iris_col * iris_mask[..., None]

    # --- Sharp Vertical-Slit Elasmobranch / Manta Pupil (directly matching 6:36 PM jo_nano.png!) ---
    dv_norm = np.clip(np.abs(dv) / 0.245, 0.0, 1.5)
    slit_half_w = 0.044 * (np.clip(1.0 - dv_norm * dv_norm, 0.0, 1.0) ** 1.18) + 0.003
    p_rad = np.sqrt((du / np.maximum(slit_half_w, 1e-4)) ** 2 + (dv / 0.255) ** 2)
    pupil_mask = np.clip((1.06 - p_rad) / 0.14, 0.0, 1.0) * (np.abs(dv) < 0.258)
    pupil_col = _rgb("04080b")
    color = color * (1.0 - pupil_mask[..., None]) + pupil_col * pupil_mask[..., None]

    # --- Baked Natural Upper-Eyelid Cast Shadow & Orbital Perimeter AO (ELIMINATES GLARE!) ---
    # Top of eye is v -> 1.0; cast soft shadow from overhanging copper-scaled upper eyelid!
    lid_shadow = np.clip((v - 0.54) / 0.34, 0.0, 1.0) ** 1.35
    socket_ao = np.clip(1.0 - 0.58 * lid_shadow - 0.34 * np.clip((r - 0.37) / 0.15, 0.0, 1.0), 0.30, 1.0)
    color *= socket_ao[..., None]

    # Subtle, controlled warm-cream catchlight fleck (small, photographic, never blown out)
    glint1 = np.exp(-(((u - 0.415) / 0.022) ** 2 + ((v - 0.565) / 0.018) ** 2)) * 0.42
    glint2 = np.exp(-(((u - 0.585) / 0.012) ** 2 + ((v - 0.425) / 0.012) ** 2)) * 0.14
    color = np.clip(color + (glint1 + glint2)[..., None] * _rgb("f0eadb"), 0.0, 1.0)

    # Subtle iris stroma micro-relief normal (cornea itself stays sleek)
    height = 0.50 + 0.16 * iris_mask * (1.0 - pupil_mask) * (fibers * 0.65 + furrows * 0.35)
    # Controlled corneal roughness: moist & lifelike (0.18-0.24) instead of harsh mirror-glare!
    rough = np.clip(0.20 + 0.08 * (1.0 - iris_mask) + 0.05 * lid_shadow - 0.04 * pupil_mask, 0.16, 0.34)
    metal = np.full((n, n), 0.0, dtype=np.float64)
    orm = np.dstack((socket_ao, rough, metal))
    nrm = _height_to_normal(height, 1.1)
    return color, orm, nrm


def _pbr_from_organic_albedo(col: np.ndarray, rough_base: float = 0.50, rough_span: float = 0.22,
                             metal_max: float = 0.44, normal_strength: float = 3.6):
    """Derive crisp multi-scale height, OpenGL normal, AO, roughness & copper-metallic maps from Nano Banana organic tiles."""
    luma = 0.299 * col[:, :, 0] + 0.587 * col[:, :, 1] + 0.114 * col[:, :, 2]
    broad = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 14.0).astype(np.float64)
    mid = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 3.4).astype(np.float64)
    fine = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 1.0).astype(np.float64)

    d_mid = (mid - broad) / (float(np.std(mid - broad)) + 1e-5)
    d_hi = (fine - mid) / (float(np.std(fine - mid)) + 1e-5)
    crevice = np.clip((0.30 - luma) / 0.24, 0.0, 1.0)

    height = np.clip(0.54 + 0.18 * np.clip(d_mid, -2.3, 2.3) + 0.11 * np.clip(d_hi, -2.5, 2.5) - 0.24 * crevice, 0.0, 1.0)
    ao = np.clip(0.99 - 0.52 * crevice, 0.36, 1.0)
    crest = np.clip(0.45 * d_mid + 0.38, 0.0, 1.0)
    rough = np.clip(rough_base - rough_span * 0.55 * crest + rough_span * 0.85 * crevice + 0.06 * np.clip(-d_hi, 0.0, 1.5), 0.28, 0.80)
    copper_w = np.clip((col[:, :, 0] - col[:, :, 2]) * 2.4, 0.0, 1.0)
    metal = np.clip(0.05 + metal_max * copper_w * crest * (1.0 - 0.75 * crevice), 0.03, 0.52)
    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, normal_strength), height, ao


def _make_jo_nano_aquatic_face_tile(sheet: dict, n: int = TILE):
    """Tile 0 (T_FACE_NANO): Squat-and-square photographic projection from 768x768 jo_nano.png
    fused seamlessly with jo_pbr_sheet.png Top-Left (hexagonal cranial scutes on forehead/temples),
    Top-Right (sleek dark slate-bronze cartilaginous oral plate & micro-denticles on mouth margin),
    and Bottom-Left (seamless copper-slate cheek/square-jaw perimeter scales):
      - Centered on x_mid = 384.0: crop x=[118..650] (w=532), y=[60..664] (h=604):
          * Wide-set Eyes (±161.5px, y=270.0) -> u = 0.1964 / 0.8036, v = 0.6523
          * Supraorbital brow crest (y=228)   -> v = 0.7219
          * 3 V-chevron gill slits (y=300, 347, 386) -> v = 0.6026, 0.5248, 0.4603
          * Wide aquatic mouth cleft (y=490 center -> y=504 corners) -> v = 0.2881 -> 0.2649
          * Heavy flat-bottomed square chin (y=640) -> v = 0.0397
    """
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    if JO_NANO.is_file():
        raw = np.asarray(Image.open(JO_NANO).convert("RGB"), dtype=np.float64) / 255.0
        crop = raw[60:664, 118:650, :]
        face_top = cv2.resize(crop.astype(np.float32), (n, n), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)
        col = face_top[::-1, :, :].copy()
    else:
        col = sheet["scales_fine"].copy()

    sc_perim = sheet["scales_fine"]
    scutes_fh = sheet["scutes_forehead"]
    du_c = u - 0.50

    # --- 1. Seamless Nano Banana Perimeter Replacement (eliminates ALL hood cloth, collar & grey bg pixels!) ---
    luma_raw = 0.299 * col[:, :, 0] + 0.587 * col[:, :, 1] + 0.114 * col[:, :, 2]
    chroma = np.max(col, axis=2) - np.min(col, axis=2)
    # Keep Jo's wide square face core (wide jaw |du| <= 0.40, wide cheekbones |du| <= 0.45, forehead arch)
    chin_curve = 0.046 + 0.14 * np.clip((np.abs(du_c) - 0.24) / 0.18, 0.0, 1.0) ** 1.5
    core_keep = (
        np.clip((0.43 - np.abs(du_c)) / 0.055, 0.0, 1.0)
        * np.clip((v - chin_curve) / 0.036, 0.0, 1.0)
        * np.clip((0.91 - v - 0.34 * (du_c ** 2) / 0.13) / 0.07, 0.0, 1.0)
    )
    is_hood_px = ((col[:, :, 2] >= col[:, :, 0] - 0.020) & (luma_raw < 0.36)).astype(np.float64)
    is_bg_px = ((luma_raw > 0.68) & (chroma < 0.09)).astype(np.float64)
    is_collar_px = ((v < 0.22) & (luma_raw < 0.26)).astype(np.float64)
    edge_d = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    border_fade = np.clip((0.048 - edge_d) / 0.048, 0.0, 1.0)

    non_skin = np.clip(np.maximum(border_fade, (is_hood_px + is_bg_px + is_collar_px) * (1.0 - core_keep)), 0.0, 1.0)
    non_skin = np.clip(cv2.GaussianBlur(non_skin.astype(np.float32), (0, 0), 5.0).astype(np.float64), 0.0, 1.0)

    # Upper zone (v > 0.72) fills perimeter with Top-Left hexagonal cranial scutes; lower zone uses Bottom-Left jaw scales!
    upper_split = np.clip((v - 0.68) / 0.08, 0.0, 1.0)
    perim_fill = sc_perim * (1.0 - upper_split[..., None]) + scutes_fh * upper_split[..., None]
    col = col * (1.0 - non_skin[..., None]) + perim_fill * non_skin[..., None]

    # --- 2. Upper-Forehead Hexagonal Cranial Scutes Blend (Top-Left of jo_pbr_sheet.png!) ---
    # Color-harmonize scutes_fh locally to Jo's forehead copper-slate shading, then feather-blend across v = 0.73..0.98
    # so Jo's forehead has razor-sharp interlocking hexagonal scutes, micro-pitting & salt flecks!
    col_low = cv2.GaussianBlur(col.astype(np.float32), (0, 0), 22.0).astype(np.float64)
    fh_low = cv2.GaussianBlur(scutes_fh.astype(np.float32), (0, 0), 22.0).astype(np.float64)
    fh_matched = np.clip(scutes_fh * np.clip(col_low / np.maximum(fh_low, 0.08), 0.62, 1.45), 0.0, 1.0)
    fh_blend = (
        np.clip((v - 0.725) / 0.065, 0.0, 1.0)
        * (1.0 - 0.45 * np.exp(-(((v - 0.735) / 0.03) ** 2)))  # gentle entry above brow crest
    )
    # 52% crisp hexagonal scute fusion on central forehead, ramping to 100% toward upper crown/temples!
    fh_w = np.clip(fh_blend * (0.52 + 0.48 * np.maximum(non_skin, np.clip((v - 0.88) / 0.08, 0.0, 1.0))), 0.0, 1.0)
    col = col * (1.0 - fh_w[..., None]) + fh_matched * fh_w[..., None]

    # --- 3. Aquatic Cartilaginous Mouth Margin Enhancement (Top-Right of jo_pbr_sheet.png!) ---
    # Infuse crisp dermal denticle & cartilaginous oral-plate micro-texture onto upper & lower slate-bronze lip plates
    # while keeping the central parting cleft dark and sharp!
    m_strip = sheet["mouth_hi_strip"]
    mh = m_strip.shape[0]
    cleft_v_curve = 0.2881 - 0.0232 * np.clip((np.abs(du_c) / 0.335) ** 2.0, 0.0, 1.3)
    dv_m = v - cleft_v_curve
    # Map dv_m in [-0.055 .. +0.048] onto m_strip rows for crisp cartilaginous lip texture
    m_idx = np.clip(((np.abs(dv_m) / 0.052) * (mh - 1)).astype(np.int32), 0, mh - 1)
    dent_tex = m_strip[m_idx, x] - 0.50

    lip_band = (
        np.clip((0.355 - np.abs(du_c)) / 0.045, 0.0, 1.0)
        * np.exp(-((dv_m / 0.036) ** 2))
        * np.clip((np.abs(dv_m) - 0.0055) / 0.008, 0.0, 1.0)  # preserve dark parting slot right at dv_m ~ 0!
    )
    # Grade lip margin toward sleek wet-satin dark slate-bronze cartilage with crisp micro-denticle grain
    luma_m = 0.299 * col[:, :, 0] + 0.587 * col[:, :, 1] + 0.114 * col[:, :, 2]
    slate_bronze_lip = np.dstack((luma_m * 0.94, luma_m * 0.98, luma_m * 0.96)) + 0.14 * dent_tex[..., None]
    col = np.clip(col * (1.0 - 0.46 * lip_band[..., None]) + np.clip(slate_bronze_lip, 0.0, 1.0) * (0.46 * lip_band[..., None]), 0.0, 1.0)

    # --- 4. Darken inner orbital eyeball apertures (u = 0.1964, 0.8036, v = 0.6523) behind 3D Eye0/1 ---
    sock_total = np.zeros((n, n), dtype=np.float64)
    for eu in (0.1964, 0.8036):
        deu = (u - eu) / 0.062
        dev = (v - 0.6523) / 0.031
        sock_r = np.sqrt(deu * deu + dev * dev)
        sock_mask = np.clip((1.06 - sock_r) / 0.32, 0.0, 1.0) ** 1.35
        sock_total = np.maximum(sock_total, sock_mask)
        col = col * (1.0 - sock_mask[..., None] * 0.96) + _rgb("0c1013") * (sock_mask[..., None] * 0.96)

    # --- 5. Multi-Scale Relief, AO, Wet-Satin Oral Roughness (~0.32) & Copper Metallic ---
    luma = 0.299 * col[:, :, 0] + 0.587 * col[:, :, 1] + 0.114 * col[:, :, 2]
    mid_b = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 11.0).astype(np.float64)
    fine_b = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 2.2).astype(np.float64)
    hi_det = (luma - fine_b) / (float(np.std(luma - fine_b)) + 1e-5)
    mid_det = (fine_b - mid_b) / (float(np.std(fine_b - mid_b)) + 1e-5)

    gill_zone = np.clip((0.15 - np.abs(du_c)) / 0.05, 0.0, 1.0) * np.clip(1.0 - np.abs(v - 0.53) / 0.12, 0.0, 1.0)
    mouth_zone = np.clip((0.37 - np.abs(du_c)) / 0.05, 0.0, 1.0) * np.clip(1.0 - np.abs(dv_m) / 0.055, 0.0, 1.0)
    fh_zone = np.clip((v - 0.72) / 0.06, 0.0, 1.0)
    crevice_dark = np.clip((0.31 - luma) / 0.25, 0.0, 1.0) * (1.0 + 0.55 * gill_zone + 0.70 * mouth_zone + 0.45 * fh_zone) * (1.0 - sock_total)

    height = np.clip(
        0.54 + 0.18 * np.clip(mid_det, -2.4, 2.4) + 0.13 * np.clip(hi_det, -2.6, 2.6)
        + 0.08 * dent_tex * lip_band - 0.25 * crevice_dark,
        0.0, 1.0,
    )
    ao = np.clip(0.99 - 0.52 * np.clip((0.31 - luma) / 0.25, 0.0, 1.0), 0.34, 1.0)

    # Wet-satin dark slate-bronze cartilaginous oral plates (~0.31-0.33 roughness) vs armored copper-slate scales!
    is_oral_plate = np.maximum(lip_band, mouth_zone * np.clip((0.40 - np.abs(col[:, :, 0] - col[:, :, 2]) * 3.0), 0.0, 1.0) * (luma > 0.07))
    scale_crest = np.clip(mid_det * 0.45 + 0.36, 0.0, 1.0)
    rough = np.clip(0.54 - 0.18 * scale_crest + 0.20 * np.clip(-hi_det, 0.0, 1.5), 0.30, 0.76)
    rough = rough * (1.0 - 0.72 * is_oral_plate) + 0.315 * (0.72 * is_oral_plate)

    copper_warmth = np.clip((col[:, :, 0] - col[:, :, 2]) * 2.35, 0.0, 1.0)
    metal = np.clip(0.06 + 0.45 * copper_warmth * scale_crest * (1.0 - 0.75 * is_oral_plate), 0.03, 0.52)

    return np.clip(col, 0.0, 1.0), np.dstack((ao, rough, metal)), _height_to_normal(height, 4.0)


def _make_nameplate_tile(le_rgb, le_det, br_det, n: int = TILE):
    """Tile 9: Scuffed dark espresso-leather flight jacket patch with stamped tarnished-brass SAYER plate."""
    rng = np.random.default_rng(7099)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    base_leath = _rgb("241711")
    stitch_col = _rgb("a88d62")
    letter_brass = _rgb("c89b58")
    letter_patina = _rgb("6e522b")

    det = le_det if le_det is not None else _tile_noise(rng, n, (16, 32))
    if le_rgb is not None:
        bg = np.clip(le_rgb * np.array([0.48, 0.36, 0.28]) + 0.04, 0.0, 1.0)
        bg = 0.65 * bg + 0.35 * base_leath
    else:
        bg = np.broadcast_to(base_leath, (n, n, 3)).copy()
    bg = np.clip(bg * (0.94 + 0.10 * det[..., None]), 0.0, 1.0)

    # Render crisp high-resolution SAYER text & embroidered border in PIL (row 0 = top -> flip for Blender V!)
    mask_im = Image.new("L", (n, n), 0)
    border_im = Image.new("L", (n, n), 0)
    draw_t = ImageDraw.Draw(mask_im)
    draw_b = ImageDraw.Draw(border_im)

    # Stitched rectangular pilot nameplate border (proportioned cleanly for 2.6:1 chest patch at any TILE!)
    sc_k = n / 512.0
    mx, my = int(round(28 * sc_k)), int(round(138 * sc_k))
    step_b, seg_b, w_b = max(6, int(round(18 * sc_k))), max(3, int(round(10 * sc_k))), max(2, int(round(5 * sc_k)))
    for px in range(mx, n - mx, step_b):
        draw_b.line([(px, my), (min(px + seg_b, n - mx), my)], fill=235, width=w_b)
        draw_b.line([(px, n - my), (min(px + seg_b, n - mx), n - my)], fill=235, width=w_b)
    for py in range(my, n - my, step_b):
        draw_b.line([(mx, py), (mx, min(py + seg_b, n - my))], fill=235, width=w_b)
        draw_b.line([(n - mx, py), (n - mx, min(py + seg_b, n - my))], fill=235, width=w_b)

    # Load clean sans-serif bold font (Windows Segoe UI / Arial / DejaVu fallback)
    font = None
    for fpath in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if Path(fpath).is_file():
            font = ImageFont.truetype(fpath, int(round(102 * sc_k)))
            break
    if font is None:
        font = ImageFont.load_default()

    # Draw individually spaced letters "S A Y E R" centered crisply inside the rectangular patch
    letters = list("SAYER")
    letter_boxes = [draw_t.textbbox((0, 0), ch, font=font) for ch in letters]
    widths = [b[2] - b[0] for b in letter_boxes]
    heights = [b[3] - b[1] for b in letter_boxes]
    gap = int(round(22 * sc_k))
    total_w = sum(widths) + gap * (len(letters) - 1)
    cx = (n - total_w) // 2
    max_h = max(heights)
    cy = (n - max_h) // 2 - 4
    for ch, b, w in zip(letters, letter_boxes, widths):
        draw_t.text((cx - b[0], cy - b[1]), ch, fill=255, font=font)
        cx += w + gap

    # Flip vertically so row 0 = Blender V=0 (bottom), matching _save_atlas's grid[::-1]!
    text_mask = np.asarray(mask_im, dtype=np.float64)[::-1] / 255.0
    border_mask = np.asarray(border_im, dtype=np.float64)[::-1] / 255.0
    text_soft = cv2.GaussianBlur(text_mask.astype(np.float32), (0, 0), sigmaX=1.6).astype(np.float64)
    text_halo = np.clip(cv2.GaussianBlur(text_mask.astype(np.float32), (0, 0), sigmaX=5.0).astype(np.float64) - text_mask, 0.0, 1.0)

    # Stamped tarnished-brass SAYER lettering on scuffed espresso leather patch
    thread = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 85.0 + v * 35.0))
    ham_v = br_det if br_det is not None else thread
    emb_col = letter_patina * (1.0 - np.clip(0.5 + 0.4 * ham_v, 0.0, 1.0)[..., None]) + letter_brass * np.clip(0.5 + 0.4 * ham_v, 0.0, 1.0)[..., None]

    edge_dist = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    patch_ao = np.clip(0.68 + 0.32 * np.clip(edge_dist / 0.08, 0.0, 1.0) - 0.28 * text_halo, 0.50, 1.0)

    color = bg * patch_ao[..., None]
    color = color * (1.0 - border_mask[..., None] * 0.78) + stitch_col * (border_mask[..., None] * 0.78)
    color = color * (1.0 - text_soft[..., None]) + emb_col * text_soft[..., None]

    height = np.clip(0.46 + 0.12 * det + 0.34 * text_soft + 0.14 * border_mask, 0.0, 1.0)
    rough = np.clip(0.62 - 0.28 * text_soft + 0.12 * border_mask + 0.06 * det, 0.26, 0.86)
    metal = np.clip(0.02 + 0.78 * text_soft + 0.08 * border_mask, 0.02, 0.86)
    orm = np.dstack((patch_ao, rough, metal))
    nrm = _height_to_normal(height, 3.0)
    return np.clip(color, 0.0, 1.0), orm, nrm


def _make_tile(tile_id: int, nano: dict):
    n = TILE
    rng = np.random.default_rng(7000 + tile_id * 173 + 29)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    micro = rng.normal(0.0, 1.0, (n, n))
    fine = _blur_wrap(micro, 1.0)

    wo_rgb, wo_det = nano["wool"]
    le_rgb, le_det = nano["leather"]
    br_rgb, br_det = nano["brass"]
    ti_rgb, ti_det = nano["titanium"]
    sheet = nano["jo_sheet"]

    if tile_id == 0:
        return _make_jo_nano_aquatic_face_tile(sheet, n)

    elif tile_id == 1:
        # Tile 1 (T_SCALES_COPPER): Seamless overlapping copper & oxidized dark-slate scales from jo_pbr_sheet.png Bottom-Left!
        col, orm, nrm, _, _ = _pbr_from_organic_albedo(
            sheet["scales_body"], rough_base=0.52, rough_span=0.22, metal_max=0.44, normal_strength=3.6
        )
        return col, orm, nrm

    elif tile_id == 2:
        # Salt-Tarnished Hammered Brass & Aged Bronze Hardware (pbr_hammered_brass.png)
        brass_base = _rgb("9c783f")
        brass_hi = _rgb("caa464")
        brass_tarnish = _rgb("362815")

        det = br_det if br_det is not None else (0.5 * med + 0.5 * fine)
        tarnish = np.clip(-0.42 * det - 0.24 * macro, 0.0, 0.62)
        shine = np.clip(0.42 * np.maximum(0.0, det) + 0.20 * np.maximum(0.0, macro), 0.0, 0.60)

        if br_rgb is not None:
            br_lifted = np.clip(br_rgb * np.array([1.12, 1.02, 0.80]) + 0.02, 0.0, 1.0)
            col = 0.62 * br_lifted + 0.38 * brass_base
        else:
            col = brass_base.copy()
        col = col * (1.0 - tarnish[..., None] * 0.62) + brass_tarnish * (tarnish[..., None] * 0.62)
        col = col * (1.0 - shine[..., None] * 0.32) + brass_hi * (shine[..., None] * 0.32)

        height = np.clip(0.52 + 0.22 * det + 0.08 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.20 * tarnish + 0.04 * shine, 0.60, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.32 + 0.24 * tarnish - 0.08 * shine, 0.20, 0.62)
        metal = np.clip(0.88 - 0.18 * tarnish + 0.05 * shine, 0.65, 0.96)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.8)
        return col, orm, nrm

    elif tile_id == 3:
        # Tile 3 (T_ORAL_CARTILAGE): Wide sleek aquatic manta mouth & dark slate-bronze cartilaginous oral plates
        # + dermal denticles directly from jo_pbr_sheet.png Top-Right!
        # v = 0.46..1.0: Wet-satin (~0.32 roughness) dark slate-bronze cartilaginous oral plates & denticle rim
        # v = 0.00..0.46: Segmented inner pelagic manta oral filter plates
        col = sheet["oral_tile"].copy()
        luma_o = 0.299 * col[:, :, 0] + 0.587 * col[:, :, 1] + 0.114 * col[:, :, 2]
        broad_o = cv2.GaussianBlur(luma_o.astype(np.float32), (0, 0), 12.0).astype(np.float64)
        fine_o = cv2.GaussianBlur(luma_o.astype(np.float32), (0, 0), 1.4).astype(np.float64)
        det_o = (fine_o - broad_o) / (float(np.std(fine_o - broad_o)) + 1e-5)
        dent_hi = (luma_o - fine_o) / (float(np.std(luma_o - fine_o)) + 1e-5)
        is_lip = np.clip((v - 0.44) / 0.06, 0.0, 1.0)

        height = np.clip(0.32 + 0.26 * is_lip + 0.14 * np.clip(det_o, -2.2, 2.2) + 0.08 * np.clip(dent_hi, -2.4, 2.4), 0.0, 1.0)
        ao = np.clip(0.46 + 0.50 * is_lip - 0.20 * np.clip(-det_o, 0.0, 1.8), 0.34, 1.0)
        rough = np.clip(0.54 * (1.0 - is_lip) + 0.315 * is_lip + 0.05 * np.clip(-det_o, 0.0, 1.5) - 0.03 * np.clip(dent_hi, 0.0, 1.5), 0.26, 0.66)
        metal = np.clip(0.09 * is_lip * np.clip(0.5 + 0.3 * det_o, 0.0, 1.0), 0.01, 0.16)
        return col, np.dstack((ao, rough, metal)), _height_to_normal(height, 3.3)

    elif tile_id == 4:
        return _make_eye_tile(n)

    elif tile_id == 5:
        # Tailored Weathered Midnight-Navy Frontier Pilot Heavy Wool-Twill Flight Jacket
        navy_base = _rgb("1d2a3a")
        navy_hi = _rgb("31445c")
        navy_fold = _rgb("101822")
        wear_dust = _rgb("4f5b6b")

        twill = (
            0.5 * np.sin(2.0 * pi * (u * 68.0 + v * 17.0))
            + 0.5 * np.sin(2.0 * pi * (v * 68.0 - u * 17.0))
        )
        if wo_det is not None:
            twill = 0.35 * twill + 0.65 * wo_det

        drape = 0.45 * macro + 0.30 * np.sin(2.0 * pi * (u * 2.0 + 0.25 * macro) + 0.7 * v)
        if wo_rgb is not None:
            wo_navy = np.clip(wo_rgb * np.array([0.62, 0.78, 1.04]), 0.0, 1.0)
            col = 0.58 * wo_navy + 0.42 * navy_base
        else:
            col = navy_base.copy()

        dark_w = np.clip(-0.34 * drape, 0.0, 0.45)
        hi_w = np.clip(0.24 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.38)
        dust_w = np.clip(-0.18 * drape + 0.12 * med, 0.0, 0.16)
        col = col * (1.0 - dark_w[..., None]) + navy_fold * dark_w[..., None]
        col = col * (1.0 - hi_w[..., None]) + navy_hi * hi_w[..., None]
        col = col * (1.0 - dust_w[..., None]) + wear_dust * dust_w[..., None]

        height = np.clip(0.50 + 0.18 * twill + 0.14 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.09 * drape + 0.04 * twill, 0.64, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.04 * twill + 0.02 * fine, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 3.0)
        return col, orm, nrm

    elif tile_id == 6:
        # Ribbed Midnight-Slate Neoprene / Ballistic-Twill Pressure Neck Collar & Yoke Trim
        col_base = _rgb("18222e")
        col_crest = _rgb("2d3c4e")
        col_groove = _rgb("0c1118")

        ribs = np.sin(2.0 * pi * v * 14.0)
        rib_crest = np.clip(ribs * 0.5 + 0.5, 0.0, 1.0)
        rib_groove = np.clip(-ribs, 0.0, 1.0) ** 1.6
        grain = 0.55 * (wo_det if wo_det is not None else med) + 0.45 * (ti_det if ti_det is not None else fine)

        col = col_base * (1.0 - rib_crest[..., None] * 0.45) + col_crest * (rib_crest[..., None] * 0.45)
        col = col * (1.0 - rib_groove[..., None] * 0.62) + col_groove * (rib_groove[..., None] * 0.62)
        col = np.clip(col * (0.96 + 0.08 * grain[..., None]), 0.0, 1.0)

        height = np.clip(0.50 + 0.24 * ribs + 0.08 * grain + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 - 0.30 * rib_groove + 0.04 * grain, 0.54, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.16 * rib_groove - 0.08 * rib_crest + 0.03 * np.abs(grain), 0.40, 0.80)
        metal = np.clip(0.06 + 0.06 * rib_crest, 0.03, 0.14)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 3.2)
        return col, orm, nrm

    elif tile_id == 7:
        # Tile 7: Scuffed Dark Espresso-Leather Flight Jacket, Upturned Collar & Harness (matching jo_nano.png + pbr_saddle_leather!)
        le_base = _rgb("2d1e17")
        le_burnish = _rgb("52382a")
        le_crease = _rgb("140c08")
        stitch_col = _rgb("9c8663")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        crease = np.clip(-0.48 * det + 0.24 * np.maximum(0.0, -macro), 0.0, 0.72)
        burnish = np.clip(0.40 * np.maximum(0.0, det) + 0.24 * np.maximum(0.0, macro), 0.0, 0.58)

        if le_rgb is not None:
            le_warm = np.clip(le_rgb * np.array([0.62, 0.46, 0.36]) + 0.03, 0.0, 1.0)
            col = 0.62 * le_warm + 0.38 * le_base
        else:
            col = le_base.copy()
        col = col * (1.0 - crease[..., None] * 0.56) + le_crease * (crease[..., None] * 0.56)
        col = col * (1.0 - burnish[..., None] * 0.42) + le_burnish * (burnish[..., None] * 0.42)

        st_u = np.exp(-((u - 0.09) / 0.010) ** 2) + np.exp(-((u - 0.91) / 0.010) ** 2)
        st_dash = np.clip(np.sin(2.0 * pi * v * 28.0) * 1.4, 0.0, 1.0)
        stitch = np.clip(st_u * st_dash, 0.0, 1.0)
        col = col * (1.0 - stitch[..., None] * 0.72) + stitch_col * (stitch[..., None] * 0.72)

        height = np.clip(0.50 + 0.22 * det + 0.10 * macro + 0.14 * stitch, 0.0, 1.0)
        ao = np.clip(0.94 - 0.26 * crease + 0.05 * stitch, 0.52, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.52 + 0.20 * crease - 0.16 * burnish + 0.16 * stitch, 0.32, 0.84)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        return col, np.dstack((ao, rough, metal)), _height_to_normal(height, 3.4)

    elif tile_id == 8:
        # Tile 8 (T_MANTA_FIN): Striated tarnished-copper & dark-slate manta fin membrane from jo_pbr_sheet.png Bottom-Right!
        col, orm, nrm, _, _ = _pbr_from_organic_albedo(
            sheet["fin_tex"], rough_base=0.48, rough_span=0.20, metal_max=0.34, normal_strength=3.5
        )
        return col, orm, nrm

    elif tile_id == 9:
        return _make_nameplate_tile(le_rgb, le_det, br_det, n)

    elif tile_id == 10:
        # Tile 10: Worn Salt-Scuffed Dark Espresso/Charcoal Pilot Flight Gloves (Hand0/1)
        g_base = _rgb("211916")
        g_scuff = _rgb("47362d")
        g_seam = _rgb("0e0a08")
        det = le_det if le_det is not None else med
        rib = np.sin(2.0 * pi * v * 16.0) * np.clip(1.0 - np.abs(u - 0.5) / 0.35, 0.0, 1.0)
        scuff_w = np.clip(0.32 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, rib), 0.0, 0.55)
        seam_w = np.clip(-0.38 * det + 0.22 * np.maximum(0.0, -rib), 0.0, 0.55)
        col = g_base * (1.0 - scuff_w[..., None]) + g_scuff * scuff_w[..., None]
        col = col * (1.0 - seam_w[..., None]) + g_seam * seam_w[..., None]
        height = np.clip(0.50 + 0.16 * det + 0.14 * rib + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.94 - 0.22 * seam_w, 0.58, 1.0)
        rough = np.clip(0.58 - 0.14 * scuff_w + 0.16 * seam_w, 0.38, 0.82)
        return np.clip(col * ao[..., None], 0.0, 1.0), np.dstack((ao, rough, np.full((n, n), 0.02))), _height_to_normal(height, 2.8)

    else:  # tile_id == 11
        # Tile 11 (T_CRANIAL_SCUTES): Interlocking hexagonal tarnished hammered-copper & oxidized dark-slate
        # cranial scutes with salt crust & micro-pitting directly from jo_pbr_sheet.png Top-Left!
        col, orm, nrm, _, _ = _pbr_from_organic_albedo(
            sheet["scutes_crown"], rough_base=0.49, rough_span=0.22, metal_max=0.46, normal_strength=3.8
        )
        return col, orm, nrm


def _save_atlas(tiles, path: Path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo: Path, path_normal: Path, path_orm: Path) -> bool:
    """Run GIMP 3.2 non-interactive GEGL look-dev + gegl:normal-map & ORM micro-contrast pass
    directly driven by the new 6:36 PM fish-mouth jo_nano.png!"""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_alb = path_albedo.with_name("jo_albedo_gimp.png")
    tmp_nrm_src = path_normal.with_name("jo_face_h_gimp.png")
    tmp_nrm_out = path_normal.with_name("jo_face_nm_gimp.png")
    tmp_orm = path_orm.with_name("jo_orm_gimp.png")

    # Prepare full-atlas organic luminance relief so GIMP 3.2 gegl:normal-map sharpens ALL 5 Nano Banana organic tiles
    # (Tile 0 Face, Tile 1 Scales, Tile 3 Oral Cartilage, Tile 8 Fin Membrane, Tile 11 Cranial Scutes)!
    alb_arr = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.float64) / 255.0
    luma_all = 0.299 * alb_arr[:, :, 0] + 0.587 * alb_arr[:, :, 1] + 0.114 * alb_arr[:, :, 2]
    low_all = cv2.GaussianBlur(luma_all.astype(np.float32), (0, 0), 16.0).astype(np.float64)
    relief_all = np.clip(0.5 + (luma_all - low_all) * 1.70, 0.0, 1.0)
    Image.fromarray((relief_all * 255.0 + 0.5).astype(np.uint8), mode="L").save(tmp_nrm_src, format="PNG")

    p_alb_in = str(path_albedo).replace("\\", "/")
    p_alb_out = str(tmp_alb).replace("\\", "/")
    p_nsrc = str(tmp_nrm_src).replace("\\", "/")
    p_nout = str(tmp_nrm_out).replace("\\", "/")
    p_orm_in = str(path_orm).replace("\\", "/")
    p_orm_out = str(tmp_orm).replace("\\", "/")

    clean_env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL_ENV"))}
    if "PATH" in clean_env:
        clean_env["PATH"] = os.pathsep.join(
            p for p in clean_env["PATH"].split(os.pathsep) if "sunday-render" not in p.lower()
        )
    py_script = (
        "import gi\n"
        "gi.require_version('Gimp', '3.0')\n"
        "from gi.repository import Gimp, Gio\n"
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_alb_in}'))\n"
        "drw = img.get_layers()[0]\n"
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'copper-scale-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.10)\n"
        "c1.set_property('scale', 0.28)\n"
        "c1.set_property('threshold', 0.008)\n"
        "drw.merge_filter(f1)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_alb_out}'))\n"
        "img.delete()\n"
        f"img_n = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_nsrc}'))\n"
        "img_n.convert_rgb()\n"
        "drw_n = img_n.get_layers()[0]\n"
        "fn = Gimp.DrawableFilter.new(drw_n, 'gegl:normal-map', 'jo-nano-normal')\n"
        "cn = fn.get_config()\n"
        "cn.set_property('scale', 5.0)\n"
        "cn.set_property('flip-y', False)\n"
        "drw_n.merge_filter(fn)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img_n, Gio.File.new_for_path('{p_nout}'))\n"
        "img_n.delete()\n"
        f"img_o = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_orm_in}'))\n"
        "drw_o = img_o.get_layers()[0]\n"
        "fo = Gimp.DrawableFilter.new(drw_o, 'gegl:unsharp-mask', 'jo-orm-micro')\n"
        "co = fo.get_config()\n"
        "co.set_property('std-dev', 1.0)\n"
        "co.set_property('scale', 0.18)\n"
        "co.set_property('threshold', 0.006)\n"
        "drw_o.merge_filter(fo)\n"
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img_o, Gio.File.new_for_path('{p_orm_out}'))\n"
        "img_o.delete()\n"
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
        if res.returncode == 0 and tmp_alb.is_file() and tmp_alb.stat().st_size > 10000:
            Image.open(tmp_alb).convert("RGB").save(path_albedo, format="PNG", optimize=True)
            if tmp_orm.is_file():
                Image.open(tmp_orm).convert("RGB").save(path_orm, format="PNG", optimize=True)
            if tmp_nrm_out.is_file():
                gimp_nm = np.asarray(Image.open(tmp_nrm_out).convert("RGB"), dtype=np.float64) / 255.0
                base_nm = np.asarray(Image.open(path_normal).convert("RGB"), dtype=np.float64) / 255.0
                # Blend GIMP gegl:normal-map into all 5 Nano Banana organic tiles: 0, 1, 3 (bottom row y=2T..3T) and 8, 11 (top row y=0..T)!
                for tid in (0, 1, 3, 8, 11):
                    tx = tid % 4
                    ty_top = 2 - (tid // 4)
                    ys = slice(ty_top * TILE, (ty_top + 1) * TILE)
                    xs = slice(tx * TILE, (tx + 1) * TILE)
                    t_base = base_nm[ys, xs, :] * 2.0 - 1.0
                    t_gimp = gimp_nm[ys, xs, :] * 2.0 - 1.0
                    nx = t_base[:, :, 0] + 0.48 * t_gimp[:, :, 0]
                    ny = t_base[:, :, 1] + 0.48 * t_gimp[:, :, 1]
                    nz = np.maximum(0.2, t_base[:, :, 2])
                    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
                    base_nm[ys, xs, :] = np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))
                Image.fromarray(np.clip(base_nm * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB").save(path_normal, format="PNG", optimize=True)
            print("GIMP_LOOKDEV ok (GIMP 3.2 GEGL albedo + gegl:normal-map + ORM applied)", flush=True)
            return True
        print("GIMP_LOOKDEV warning:", res.returncode, res.stderr[-240:], flush=True)
    except Exception as exc:
        print("GIMP_LOOKDEV warning:", exc, flush=True)
    finally:
        for f_tmp in (tmp_alb, tmp_nrm_src, tmp_nrm_out, tmp_orm):
            f_tmp.unlink(missing_ok=True)
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nano = {
        "wool": _load_nano_tile("pbr_wool_twill.png", repeat=2),
        "leather": _load_nano_tile("pbr_saddle_leather.png", repeat=1),
        "brass": _load_nano_tile("pbr_hammered_brass.png", repeat=1),
        "titanium": _load_nano_tile("pbr_brushed_titanium.png", repeat=1),
        "jo_sheet": _load_jo_pbr_quadrants(TILE),
    }

    albedo_tiles, orm_tiles, normal_tiles = [], [], []
    for tid in range(12):
        c, o, n = _make_tile(tid, nano)
        albedo_tiles.append(c)
        orm_tiles.append(o)
        normal_tiles.append(n)

    p_albedo = OUT_DIR / "jo_albedo.png"
    p_orm = OUT_DIR / "jo_orm.png"
    p_normal = OUT_DIR / "jo_normal.png"

    _save_atlas(albedo_tiles, p_albedo)
    _save_atlas(orm_tiles, p_orm)
    _save_atlas(normal_tiles, p_normal)
    _gimp_lookdev_pass(p_albedo, p_normal, p_orm)

    print(
        f"JO_PBR_GENERATED {p_albedo.name} ({p_albedo.stat().st_size // 1024}KB), "
        f"{p_normal.name} ({p_normal.stat().st_size // 1024}KB), "
        f"{p_orm.name} ({p_orm.stat().st_size // 1024}KB)",
        flush=True,
    )


if __name__ == "__main__":
    main()
