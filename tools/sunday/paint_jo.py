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

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = OUT_DIR / "nano_banana"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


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

    # --- Dark Horizontal-Oval Marine Ray Pupil (softly contoured, matching jo.png!) ---
    # Authentic marine ray/elasmobranch subtle dorsal operculum slight dip on upper pupil edge
    p_u = du / 0.168
    p_v = (dv + 0.018 * np.exp(-((du / 0.09) ** 2)) * (dv > 0)) / 0.105
    p_rad = np.sqrt(p_u * p_u + p_v * p_v)
    pupil_mask = np.clip((1.03 - p_rad) / 0.075, 0.0, 1.0)
    pupil_col = _rgb("05090c")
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


def _make_nameplate_tile(wo_rgb, wo_det, n: int = TILE):
    """Stitched midnight-navy pilot chest nameplate patch with embossed cream-gold SAYER."""
    rng = np.random.default_rng(7099)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    base_navy = _rgb("15202d")
    hi_navy = _rgb("243448")
    stitch_gold = _rgb("d4bc88")
    letter_gold = _rgb("efe0b8")
    letter_shade = _rgb("a68d5c")

    det = wo_det if wo_det is not None else _tile_noise(rng, n, (16, 32))
    if wo_rgb is not None:
        wo_navy = np.clip(wo_rgb * np.array([0.52, 0.62, 0.78]), 0.0, 1.0)
        bg = 0.55 * wo_navy + 0.45 * base_navy
    else:
        bg = np.broadcast_to(base_navy, (n, n, 3)).copy()
    bg = np.clip(bg * (0.95 + 0.09 * det[..., None]), 0.0, 1.0)

    # Render crisp high-resolution SAYER text & embroidered border in PIL (row 0 = top -> flip for Blender V!)
    mask_im = Image.new("L", (n, n), 0)
    border_im = Image.new("L", (n, n), 0)
    draw_t = ImageDraw.Draw(mask_im)
    draw_b = ImageDraw.Draw(border_im)

    # Stitched rectangular pilot nameplate border (proportioned cleanly for 2.6:1 chest patch!)
    mx, my = 28, 138
    for px in range(mx, n - mx, 18):
        draw_b.line([(px, my), (min(px + 10, n - mx), my)], fill=235, width=5)
        draw_b.line([(px, n - my), (min(px + 10, n - mx), n - my)], fill=235, width=5)
    for py in range(my, n - my, 18):
        draw_b.line([(mx, py), (mx, min(py + 10, n - my))], fill=235, width=5)
        draw_b.line([(n - mx, py), (n - mx, min(py + 10, n - my))], fill=235, width=5)

    # Load clean sans-serif bold font (Windows Segoe UI / Arial / DejaVu fallback)
    font = None
    for fpath in (
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\bahnschrift.ttf",
        r"C:\Windows\Fonts\calibrib.ttf",
    ):
        if Path(fpath).is_file():
            font = ImageFont.truetype(fpath, 102)
            break
    if font is None:
        font = ImageFont.load_default()

    # Draw individually spaced letters "S A Y E R" centered crisply inside the rectangular patch
    letters = list("SAYER")
    letter_boxes = [draw_t.textbbox((0, 0), ch, font=font) for ch in letters]
    widths = [b[2] - b[0] for b in letter_boxes]
    heights = [b[3] - b[1] for b in letter_boxes]
    gap = 22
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

    # Subtle satin embroidery sheen along diagonal threads inside lettering
    thread = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 85.0 + v * 35.0))
    emb_col = letter_shade * (1.0 - thread[..., None]) + letter_gold * thread[..., None]
    emb_col = 0.30 * emb_col + 0.70 * letter_gold

    # Dark recess around patch perimeter & slight drop-AO around raised letters
    edge_dist = np.minimum(np.minimum(u, 1.0 - u), np.minimum(v, 1.0 - v))
    patch_ao = np.clip(0.70 + 0.30 * np.clip(edge_dist / 0.08, 0.0, 1.0) - 0.25 * text_halo, 0.55, 1.0)

    color = bg * patch_ao[..., None]
    color = color * (1.0 - border_mask[..., None] * 0.78) + stitch_gold * (border_mask[..., None] * 0.78)
    color = color * (1.0 - text_soft[..., None]) + emb_col * text_soft[..., None]

    # Raised embroidery normal height
    height = np.clip(0.46 + 0.08 * det + 0.32 * text_soft + 0.14 * border_mask + 0.03 * thread * text_soft, 0.0, 1.0)
    rough = np.clip(0.84 - 0.34 * text_soft - 0.22 * border_mask + 0.04 * det, 0.38, 0.94)
    metal = np.clip(0.01 + 0.18 * text_soft + 0.12 * border_mask, 0.0, 0.28)
    orm = np.dstack((patch_ao, rough, metal))
    nrm = _height_to_normal(height, 2.8)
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

    if tile_id == 0:
        # Hero Overlapping Hammered-Copper & Burnt-Terracotta Biological Dermal Scales
        h_sc, ao_sc, rim_sc, crown_sc, var_sc = _imbricated_copper_scales(
            u, v, cols=10, rows=11, macro=macro, med=med, hammer_det=br_det, relief_scale=1.0
        )
        c_deep = _rgb("782f13")     # Deep burnt-sienna root / shadow
        c_mid = _rgb("c85c24")      # Rich organic copper-orange body (iconic Jo!)
        c_crown = _rgb("e8863d")    # Sun-warmed burnished copper scale dome
        c_amber = _rgb("f0a356")    # Subtle gold-copper bevel catch
        c_crevice = _rgb("341409")  # Deep warm umber inter-scale crevice

        # Rich organic per-scale tonal shift + subtle macro patina
        t_var = np.clip(0.35 + 0.55 * var_sc + 0.14 * macro, 0.0, 1.0)
        base_sc = c_deep * (1.0 - t_var[..., None]) + c_mid * t_var[..., None]
        # Warm copper dome highlight + subtle bevel rim glint
        col = base_sc * (1.0 - crown_sc[..., None] * 0.58) + c_crown * (crown_sc[..., None] * 0.58)
        col = col * (1.0 - rim_sc[..., None] * 0.30) + c_amber * (rim_sc[..., None] * 0.30)
        # Subtle hammered-copper micro-variation from Nano Banana pbr_hammered_brass
        if br_det is not None:
            col = np.clip(col * (1.0 + 0.075 * br_det[..., None] * crown_sc[..., None]), 0.0, 1.0)
        # Blend dark inter-scale crevices
        crev = np.clip((0.68 - ao_sc) / 0.30, 0.0, 1.0)
        col = col * (1.0 - crev[..., None] * 0.72) + c_crevice * (crev[..., None] * 0.72)
        col = np.clip(col * (0.48 + 0.52 * ao_sc[..., None]), 0.0, 1.0)

        height = np.clip(h_sc + 0.015 * fine, 0.0, 1.0)
        # Realistic biological copper iridescence: metallic luster ONLY on scale crowns, matte in crevices!
        metal = np.clip(0.03 + 0.30 * crown_sc + 0.12 * rim_sc - 0.18 * crev, 0.02, 0.38)
        rough = np.clip(0.56 - 0.22 * crown_sc + 0.24 * crev + 0.03 * np.abs(med), 0.28, 0.84)
        orm = np.dstack((ao_sc, rough, metal))
        nrm = _height_to_normal(height, 3.8)
        return col, orm, nrm

    elif tile_id == 1:
        # Fine Transitional Cheek / Brow / Neck Copper-Terracotta Dermal Scales
        h_sc, ao_sc, rim_sc, crown_sc, var_sc = _imbricated_copper_scales(
            u, v, cols=18, rows=19, macro=macro, med=med, hammer_det=br_det, relief_scale=0.72
        )
        c_skin = _rgb("ba5526")
        c_warm = _rgb("dc7434")
        c_crown = _rgb("ea934b")
        c_crevice = _rgb("542110")

        t_var = np.clip(0.42 + 0.45 * var_sc + 0.12 * macro, 0.0, 1.0)
        col = c_skin * (1.0 - t_var[..., None]) + c_warm * t_var[..., None]
        col = col * (1.0 - crown_sc[..., None] * 0.44) + c_crown * (crown_sc[..., None] * 0.44)
        crev = np.clip((0.72 - ao_sc) / 0.32, 0.0, 1.0)
        col = col * (1.0 - crev[..., None] * 0.55) + c_crevice * (crev[..., None] * 0.55)
        col = np.clip(col * (0.62 + 0.38 * ao_sc[..., None]), 0.0, 1.0)

        height = np.clip(h_sc + 0.015 * fine, 0.0, 1.0)
        metal = np.clip(0.02 + 0.16 * crown_sc + 0.06 * rim_sc, 0.02, 0.22)
        rough = np.clip(0.58 - 0.14 * crown_sc + 0.18 * crev + 0.03 * np.abs(med), 0.38, 0.80)
        orm = np.dstack((ao_sc, rough, metal))
        nrm = _height_to_normal(height, 2.7)
        return col, orm, nrm

    elif tile_id == 2:
        # Weathered Hammered-Brass / Brushed-Gold Collar Seal Ring & Triple Harness Buckles
        brass_base = _rgb("cc9f4e")
        brass_hi = _rgb("edd088")
        brass_tarnish = _rgb("573f1c")

        det = br_det if br_det is not None else (0.5 * med + 0.5 * fine)
        tarnish = np.clip(-0.40 * det - 0.20 * macro, 0.0, 0.56)
        shine = np.clip(0.45 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, macro), 0.0, 0.65)

        if br_rgb is not None:
            br_lifted = np.clip(br_rgb * np.array([1.36, 1.24, 0.96]) + 0.04, 0.0, 1.0)
            col = 0.62 * br_lifted + 0.38 * brass_base
        else:
            col = brass_base.copy()
        col = col * (1.0 - tarnish[..., None] * 0.58) + brass_tarnish * (tarnish[..., None] * 0.58)
        col = col * (1.0 - shine[..., None] * 0.36) + brass_hi * (shine[..., None] * 0.36)

        height = np.clip(0.52 + 0.22 * det + 0.08 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.16 * tarnish + 0.04 * shine, 0.68, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.20 * tarnish - 0.10 * shine + 0.02 * np.abs(med), 0.18, 0.56)
        metal = np.clip(0.90 - 0.14 * tarnish + 0.05 * shine, 0.72, 0.97)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.8)
        return col, orm, nrm

    elif tile_id == 3:
        # Seamless Radial Marine Rostrum Skin -> Warm Copper-Terracotta Dermal Blend!
        # Center (u=0.5, v=0.5) = soft velvety cream-apricot rostrum around mouth & nostrils;
        # Outer rim (r -> 0.5)  = organically fades into warm copper-terracotta micro-scales (ZERO hard seam!)
        rostrum_cream = _rgb("e8ae72")  # Warm soft cream-apricot core (matches jo.png!)
        rostrum_mid = _rgb("d68144")    # Soft peach-terracotta cheek transition
        rostrum_terra = _rgb("be5b28")  # Warm copper-terracotta outer blend matching T_SCALES_FINE!
        rostrum_deep = _rgb("8d3c19")   # Subtle pore & organic freckle shadow

        n_coarse = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 24.0)
        n_coarse /= max(float(np.std(n_coarse)), 1e-5)
        n_mid = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 6.5)
        n_mid /= max(float(np.std(n_mid)), 1e-5)
        n_pore = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 1.5)
        n_pore /= max(float(np.std(n_pore)), 1e-5)

        # Radial blend distance from rostrum center with organic mottling breakup
        du_r = (u - 0.5) / 0.48
        dv_r = (v - 0.5) / 0.46
        rad = np.sqrt(du_r * du_r + dv_r * dv_r) + 0.08 * n_coarse + 0.03 * n_mid
        t_mid = np.clip((rad - 0.34) / 0.40, 0.0, 1.0)
        t_out = np.clip((rad - 0.64) / 0.36, 0.0, 1.0)

        pore_pits = np.clip(-n_pore - 0.55, 0.0, 2.0) * 0.42
        col = rostrum_cream * (1.0 - t_mid[..., None]) + rostrum_mid * t_mid[..., None]
        col = col * (1.0 - t_out[..., None]) + rostrum_terra * t_out[..., None]

        # Subtle biological copper micro-scales fading in around the outer perimeter (r > 0.55)
        h_sc, ao_sc, _, crown_sc, _ = _imbricated_copper_scales(
            u, v, cols=18, rows=19, macro=macro, med=med, hammer_det=br_det, relief_scale=0.55
        )
        scale_w = np.clip((rad - 0.55) / 0.40, 0.0, 1.0)
        col = col * (1.0 - scale_w[..., None] * 0.35 * (1.0 - ao_sc[..., None]))
        col = np.clip(col + scale_w[..., None] * crown_sc[..., None] * np.array([0.08, 0.04, 0.01]), 0.0, 1.0)

        freckle = np.clip(n_mid - 1.15, 0.0, 1.5) * 0.22 * (0.4 + 0.6 * t_mid)
        col = col * (1.0 - freckle[..., None]) + rostrum_deep * freckle[..., None]
        col = col * (1.0 - pore_pits[..., None] * 0.12)

        height = np.clip(
            (0.52 + 0.04 * n_coarse + 0.025 * n_mid - 0.09 * pore_pits) * (1.0 - scale_w * 0.65)
            + h_sc * (scale_w * 0.65) + 0.01 * fine,
            0.0, 1.0,
        )
        ao = np.clip((0.96 - 0.10 * pore_pits) * (1.0 - scale_w * 0.5) + ao_sc * (scale_w * 0.5), 0.66, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.60 + 0.07 * pore_pits - 0.06 * scale_w * crown_sc + 0.02 * fine, 0.44, 0.78)
        metal = np.clip(0.01 + 0.12 * scale_w * crown_sc, 0.01, 0.16)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.0)
        return col, orm, nrm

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
        # Stitched Chestnut Saddle-Leather Flight Harness Straps (Nano Banana pbr_saddle_leather.png)
        le_base = _rgb("5e361e")
        le_burnish = _rgb("8c5531")
        le_crease = _rgb("2b170b")
        stitch_col = _rgb("cfb587")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        crease = np.clip(-0.45 * det + 0.22 * np.maximum(0.0, -macro), 0.0, 0.68)
        burnish = np.clip(0.38 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, macro), 0.0, 0.55)

        if le_rgb is not None:
            le_warm = np.clip(le_rgb * np.array([1.42, 1.06, 0.80]), 0.0, 1.0)
            col = 0.66 * le_warm + 0.34 * le_base
        else:
            col = le_base.copy()
        col = col * (1.0 - crease[..., None] * 0.50) + le_crease * (crease[..., None] * 0.50)
        col = col * (1.0 - burnish[..., None] * 0.36) + le_burnish * (burnish[..., None] * 0.36)

        # Parallel saddle-stitching running along harness edges (u ≈ 0.11, 0.89)
        st_u = np.exp(-((u - 0.11) / 0.011) ** 2) + np.exp(-((u - 0.89) / 0.011) ** 2)
        st_dash = np.clip(np.sin(2.0 * pi * v * 26.0) * 1.4, 0.0, 1.0)
        stitch = np.clip(st_u * st_dash, 0.0, 1.0)
        groove_u = np.exp(-((u - 0.11) / 0.022) ** 2) + np.exp(-((u - 0.89) / 0.022) ** 2)

        col = col * (1.0 - groove_u[..., None] * 0.22)
        col = col * (1.0 - stitch[..., None] * 0.82) + stitch_col * (stitch[..., None] * 0.82)

        height = np.clip(0.50 + 0.22 * det + 0.09 * macro - 0.08 * groove_u + 0.16 * stitch, 0.0, 1.0)
        ao = np.clip(0.94 - 0.22 * crease - 0.12 * groove_u + 0.05 * stitch, 0.56, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.54 + 0.16 * crease - 0.14 * burnish + 0.18 * stitch, 0.32, 0.84)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 3.4)
        return col, orm, nrm

    elif tile_id == 8:
        # Striated Aquatic Manta Cephalic Wing-Fin Membrane (root u=0 -> warm translucent amber edge u=1)
        c_root = _rgb("aa451c")   # Thick coppery-terracotta fin root
        c_mid = _rgb("d96f2e")    # Iconic orange-copper manta fin body
        c_edge = _rgb("f2a956")   # Warm luminous copper-amber translucent wing margin
        c_ray = _rgb("8d3917")    # Darker cartilaginous fin-ray striations

        # Radial longitudinal cartilaginous fin rays + delicate cross-membrane striations
        rays_coarse = np.sin(2.0 * pi * (v * 9.0 + 0.08 * np.sin(2.0 * pi * u * 2.0) + 0.06 * macro))
        rays_fine = np.sin(2.0 * pi * (v * 38.0 + 0.14 * med))
        cross_vein = np.sin(2.0 * pi * (u * 26.0 + 0.25 * macro)) * 0.5 + 0.5

        t_edge = np.clip(u ** 0.85, 0.0, 1.0)
        col = c_root * (1.0 - t_edge[..., None]) + c_mid * t_edge[..., None]
        edge_glow = np.clip((u - 0.52) / 0.48, 0.0, 1.0) ** 1.25
        col = col * (1.0 - edge_glow[..., None] * 0.72) + c_edge * (edge_glow[..., None] * 0.72)

        # Raised dark-copper cartilaginous ribs fading softly toward translucent outer edge
        ray_w = np.clip(rays_coarse * 0.5 + 0.5, 0.0, 1.0) ** 2.2 * (1.0 - 0.45 * edge_glow)
        col = col * (1.0 - ray_w[..., None] * 0.36) + c_ray * (ray_w[..., None] * 0.36)
        col *= (0.94 + 0.08 * rays_fine[..., None] * 0.5 + 0.04 * cross_vein[..., None])

        height = np.clip(0.48 + 0.20 * rays_coarse + 0.08 * rays_fine + 0.05 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.06 * rays_coarse - 0.10 * (1.0 - u) * 0.4, 0.68, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        # Slightly sleeker wet-marine sheen toward fin edge (soft, never plastic)
        rough = np.clip(0.48 - 0.12 * edge_glow + 0.08 * ray_w + 0.03 * np.abs(med), 0.30, 0.68)
        metal = np.clip(0.08 * (1.0 - edge_glow) + 0.06 * ray_w, 0.02, 0.18)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.8)
        return col, orm, nrm

    elif tile_id == 9:
        return _make_nameplate_tile(wo_rgb, wo_det, n)

    elif tile_id == 10:
        # Warm Burnt-Terracotta & Mahogany Organic Dermal Tissue (Lips, Eyelids, Nostril Rims, Barbels)
        c_base = _rgb("8d3c20")
        c_hi = _rgb("b85a32")
        c_deep = _rgb("4a1c10")

        creases = np.sin(2.0 * pi * (u * 24.0 + 0.35 * macro)) * 0.45 + 0.35 * med
        ring = np.sin(2.0 * pi * (v * 18.0 + 0.22 * macro)) * 0.35
        hi_w = np.clip(0.32 * np.maximum(0.0, creases) + 0.20 * macro + 0.15, 0.0, 0.55)
        deep_w = np.clip(0.36 * np.maximum(0.0, -creases) + 0.18 * np.maximum(0.0, -macro), 0.0, 0.58)

        col = c_base * (1.0 - hi_w[..., None]) + c_hi * hi_w[..., None]
        col = col * (1.0 - deep_w[..., None]) + c_deep * deep_w[..., None]

        height = np.clip(0.50 + 0.12 * creases + 0.08 * ring + 0.05 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.92 - 0.16 * deep_w + 0.05 * hi_w, 0.62, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.12 * deep_w - 0.06 * hi_w + 0.03 * np.abs(med), 0.34, 0.66)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.2)
        return col, orm, nrm

    else:  # tile_id == 11
        # Striated Burnished Copper-Bronze Dermal Cartilage (Twin Crown Ridges & Integrated Brow Arches)
        c_ridge = _rgb("b44d1e")
        c_hi = _rgb("df7d38")
        c_groove = _rgb("5c230d")

        striation = np.sin(2.0 * pi * (u * 18.0 + 0.25 * macro)) * 0.45 + 0.35 * np.sin(2.0 * pi * (u * 42.0 - 0.18 * med))
        det = br_det if br_det is not None else med
        hi_w = np.clip(0.35 * np.maximum(0.0, striation) + 0.22 * np.maximum(0.0, det) + 0.12, 0.0, 0.62)
        gr_w = np.clip(0.38 * np.maximum(0.0, -striation) + 0.16 * np.maximum(0.0, -det), 0.0, 0.58)

        col = c_ridge * (1.0 - hi_w[..., None]) + c_hi * hi_w[..., None]
        col = col * (1.0 - gr_w[..., None]) + c_groove * gr_w[..., None]

        height = np.clip(0.50 + 0.18 * striation + 0.10 * det + 0.05 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.93 - 0.18 * gr_w + 0.05 * hi_w, 0.62, 1.0)
        col = np.clip(col * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.36 + 0.16 * gr_w - 0.08 * hi_w + 0.03 * np.abs(med), 0.24, 0.60)
        metal = np.clip(0.24 + 0.18 * hi_w - 0.12 * gr_w, 0.08, 0.44)
        orm = np.dstack((ao, rough, metal))
        nrm = _height_to_normal(height, 2.8)
        return col, orm, nrm


def _save_atlas(tiles, path: Path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo: Path) -> bool:
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp copper-scale & wool-twill clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("jo_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'copper-scale-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.30)\n"
        "c1.set_property('threshold', 0.008)\n"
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
        if res.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 10000:
            shutil.move(str(tmp_out), str(path_albedo))
            print("GIMP_LOOKDEV ok (GIMP 3.2 GEGL unsharp-mask applied to jo_albedo.png)", flush=True)
            return True
        print("GIMP_LOOKDEV warning:", res.returncode, res.stderr[-240:], flush=True)
    except Exception as exc:
        print("GIMP_LOOKDEV warning:", exc, flush=True)
    finally:
        if tmp_out.is_file():
            tmp_out.unlink(missing_ok=True)
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nano = {
        "wool": _load_nano_tile("pbr_wool_twill.png", repeat=2),
        "leather": _load_nano_tile("pbr_saddle_leather.png", repeat=1),
        "brass": _load_nano_tile("pbr_hammered_brass.png", repeat=1),
        "titanium": _load_nano_tile("pbr_brushed_titanium.png", repeat=1),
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
    _gimp_lookdev_pass(p_albedo)

    print(
        f"JO_PBR_GENERATED {p_albedo.name} ({p_albedo.stat().st_size // 1024}KB), "
        f"{p_normal.name} ({p_normal.stat().st_size // 1024}KB), "
        f"{p_orm.name} ({p_orm.stat().st_size // 1024}KB)",
        flush=True,
    )


if __name__ == "__main__":
    main()
