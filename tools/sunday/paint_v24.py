"""Generate 2048x1536 photorealistic Nano Banana Pro + GIMP 3.2 PBR atlases for #24 Jax Mercer.

Outputs into <out_dir>:
  - v24_albedo.png (2048x1536, 512x512 per tile)
  - v24_normal.png (2048x1536, OpenGL tangent-space normal map with stitched leather seam normals)
  - v24_orm.png    (2048x1536, R=AO, G=Roughness, B=Metallic)

Atlas tile layout (4x3, 512x512 per tile; top-down PNG rows: [8..11], [4..7], [0..3]):
  0 JACKET_LEATHER - Distressed warm saddle-brown pilot jacket leather (pbr_saddle_leather.png + stitched seams)
  1 VEST_QUILT     - Dark charcoal quilted flight vest & inner jacket lining (pbr_wool_twill.png + quilting)
  2 BRASS_ACCENT   - Warm aged pilot brass zippers, buckles, rivets & manifest pen clip (pbr_hammered_brass.png)
  3 FACE_NEUTRAL   - Photorealistic 1024x1024 Nano Banana Pro portrait (v24_face.png) registered to outrider_eyes.gdshader
  4 SIGNAL_CYAN    - Luminous sky-cyan holographic nav-brace readout & shoulder comm LED (emissive tile)
  5 TITANIUM       - Matte brushed cyber-pilot titanium nav-brace, knee guards & canister (pbr_brushed_titanium.png)
  6 DARK_RUBBER    - Ribbed matte charcoal ballistic neoprene, soles, cushions & data conduits
  7 DARK_LEATHER   - Deep espresso-mahogany boots, utility belt, holsters & flight gloves (pbr_saddle_leather.png)
  8 HAIR_DARK      - Fine matte dark-espresso/walnut natural pilot hair strands
  9 GLASS_NAV      - Deep glossy dark-cyan optical nav-display & comm lens glass
 10 TROUSER_TWILL  - Distressed olive-umber woven pilot trousers & weathered aviator scarf (pbr_wool_twill.png)
 11 FACE_SPEAKING  - Synthesized ultra-soft closed eyelids + softly parted speaking mouth & cheek transitions

Run with sunday-render Python:
  C:\\temp\\Cosmic_Conflict\\.tools\\sunday-render\\Scripts\\python.exe -B paint_v24.py
"""
from math import pi
from pathlib import Path
import shutil
import subprocess
import sys
import time

import cv2
import numpy as np
from PIL import Image

if __package__:
    from . import voyager_c24 as jax
else:
    import voyager_c24 as jax


SIZE = 512
ROOT_DIR = Path(__file__).resolve().parent
NANO_DIR = ROOT_DIR / "textures" / "nano_banana"
OUT_DIR = ROOT_DIR / "textures"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _ramp(a, b, t):
    r = np.clip((t - a) / (b - a), 0.0, 1.0)
    return r * r * (3.0 - 2.0 * r)


def _wash(rgb, pigment, weight):
    w = np.clip(weight, 0.0, 1.0)[..., None]
    return rgb + w * (pigment - rgb)


def _load_nano_tile(filename, n=SIZE):
    path = NANO_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing Nano Banana PBR asset: {path}")
    img = Image.open(path).convert("RGB")
    if img.size != (n, n):
        img = img.resize((n, n), Image.Resampling.LANCZOS)
    return np.array(img, dtype=np.float32)


def _recolor_nano(src_rgb, target_rgb, contrast=1.0, sat_blend=0.35):
    """Recolor a photorealistic Nano Banana PBR tile while preserving 100% of its real micro-grain & tone variation."""
    lum = 0.299 * src_rgb[..., 0] + 0.587 * src_rgb[..., 1] + 0.114 * src_rgb[..., 2]
    mean_l = max(float(lum.mean()), 1.0)
    rel = np.clip(1.0 + (lum / mean_l - 1.0) * contrast, 0.35, 1.75)
    # Mix neutral luminance re-tint with subtle chromatic hue transfer from real photo tile
    src_mean = np.maximum(src_rgb.mean(axis=(0, 1)), 1.0)
    chroma_tint = src_rgb * (target_rgb / src_mean)[None, None, :]
    lum_tint = target_rgb[None, None, :] * rel[..., None]
    out = lum_tint * (1.0 - sat_blend) + chroma_tint * sat_blend
    return np.clip(out, 0.0, 255.0), rel


def _tile_noise(rng, n, octaves=(4, 8, 16, 32)):
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float32)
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
            phase = float(rng.uniform(-pi, pi))
            acc += amp * np.sin(2.0 * pi * (kx * x + ky * y) + phase)
            total += amp
        amp *= 0.55
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.0):
    """Top-to-bottom PNG heightfield -> OpenGL tangent-space normal map in [0, 255]."""
    h = height.astype(np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    ny = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))
    return np.clip(nrm * 255.0 + 0.5, 0.0, 255.0)


def _stitched_leather_seams(u, v):
    """Authentic pilot-jacket double-stitched panel seam grooves & raised saddle-stitch threads (tileable)."""
    # Subtle horizontal & vertical panel join seams (1 seam per 512px tile so jacket looks tailored, not grid-like!)
    dv_s = np.abs(np.sin(pi * (v - 0.18)))
    du_s = np.abs(np.sin(pi * (u - 0.24)))
    seam_v = np.exp(-((dv_s / 0.0085) ** 2))
    seam_u = np.exp(-((du_s / 0.0085) ** 2))
    groove = np.clip(np.maximum(seam_v, seam_u), 0.0, 1.0)

    # Raised twin parallel top-stitching dashes flanking each panel seam
    off = 0.018
    st_v1 = np.exp(-((np.abs(np.sin(pi * (v - 0.18 - off))) / 0.0038) ** 2))
    st_v2 = np.exp(-((np.abs(np.sin(pi * (v - 0.18 + off))) / 0.0038) ** 2))
    dash_u = np.clip(np.sin(2.0 * pi * u * 36.0) * 1.6 - 0.2, 0.0, 1.0)

    st_u1 = np.exp(-((np.abs(np.sin(pi * (u - 0.24 - off))) / 0.0038) ** 2))
    st_u2 = np.exp(-((np.abs(np.sin(pi * (u - 0.24 + off))) / 0.0038) ** 2))
    dash_v = np.clip(np.sin(2.0 * pi * v * 36.0) * 1.6 - 0.2, 0.0, 1.0)

    stitch = np.clip(np.maximum((st_v1 + st_v2) * dash_u, (st_u1 + st_u2) * dash_v), 0.0, 1.0)
    # Soft pillow bevel puff right alongside seam groove
    puff = np.clip(
        np.exp(-((np.abs(np.sin(pi * (v - 0.18))) - 0.022) / 0.016) ** 2)
        + np.exp(-((np.abs(np.sin(pi * (u - 0.24))) - 0.022) / 0.016) ** 2),
        0.0, 1.0,
    )
    return groove, stitch, puff


def _portrait(u, v, rng):
    """Build Tile 3 (open neutral face) and Tile 11 (ultra-soft blinked eyelids + softly parted
    speaking mouth) by compositing Nano Banana Pro v24_face.png with sub-pixel registration to
    outrider_eyes.gdshader and voyager_c24.py:
      - Eyes centered at |x| = 46.0 mm, y = -7.0 mm  -> shader p = (+-0.1394, -0.0212)
      - Lips centered at x = 0.0 mm,   y = 85.8 mm   -> shader p = (0.0, 0.260)
    """
    n = u.shape[0]
    x = (u - 0.5) * jax.UV_SPAN * 1000.0 / 0.93
    y = (v - 0.5) * jax.UV_SPAN * 1000.0 / 0.93
    a = np.abs(x)
    px = (u * n - 0.5).astype(np.float32)
    py = (v * n - 0.5).astype(np.float32)

    def spot(cx, cy, w, h):
        return np.exp(-((a - cx) / w) ** 2 - ((y - cy) / h) ** 2)

    fine_n = rng.normal(0.0, 1.0, x.shape).astype(np.float32)
    pores_hi = cv2.GaussianBlur(fine_n, (0, 0), 0.7) - cv2.GaussianBlur(fine_n, (0, 0), 2.1)
    pores_md = cv2.GaussianBlur(fine_n, (0, 0), 2.2) - cv2.GaussianBlur(fine_n, (0, 0), 5.5)

    face_path = NANO_DIR / "v24_face.png"
    if not face_path.is_file():
        raise FileNotFoundError(f"Missing Nano Banana Pro portrait: {face_path}")

    src_rgb = np.array(Image.open(face_path).convert("RGB"), dtype=np.float32)

    # Measured exact landmark coordinates in v24_face.png (1024x1024):
    #   L_eye=(377.31, 461.40), R_eye=(635.76, 460.48), Mouth midline=(511.92, 755.00)
    src_pts = np.array([
        [377.31, 461.40],
        [635.76, 460.48],
        [511.92, 755.00],
    ], dtype=np.float32)
    dst_pts = np.array([
        [(0.5 - 0.1394) * n - 0.5, (0.5 - 0.0212) * n - 0.5],
        [(0.5 + 0.1394) * n - 0.5, (0.5 - 0.0212) * n - 0.5],
        [0.5 * n - 0.5,            (0.5 + 0.2600) * n - 0.5],
    ], dtype=np.float32)

    M = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        src_rgb, M, (n, n),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REFLECT_101,
    )

    # Proven Leo-99/100 exposure/contrast calibration for outrider_eyes.gdshader (* 0.79)
    norm = np.clip(warped / 255.0, 0.0, 1.0)
    lifted = np.clip((norm ** 0.85) * 1.045 * 255.0, 0.0, 252.0)
    blur_usm = cv2.GaussianBlur(lifted, (0, 0), 1.05)
    warped_cal = np.clip(lifted + 0.24 * (lifted - blur_usm), 0.0, 253.0)

    # Seamless anatomical face mask excluding background, photo ears, and scalp hair above 3D hairline
    dx_lim = (
        85.0
        - 6.0 * _ramp(30.0, 95.0, y)
        - 16.0 * _ramp(95.0, 144.0, y)
        - 8.0 * _ramp(-48.0, -86.0, y)
    )
    y_top_lim = -86.0 + 14.0 * (np.clip(a / 88.0, 0.0, 1.2) ** 2)
    mask_x = _ramp(dx_lim + 6.0, dx_lim - 16.0, a)
    mask_top = _ramp(y_top_lim - 14.0, y_top_lim + 12.0, y)
    mask_bot = _ramp(152.0, 132.0, y)
    face_mask = cv2.GaussianBlur(np.clip(mask_x * mask_top * mask_bot, 0.0, 1.0).astype(np.float32), (0, 0), 5.5)

    # Matched perimeter skin (warm tanned pilot neck/cheek tone so bare neck blends seamlessly into jaw!)
    forehead_col = warped_cal[145:195, 210:302].mean(axis=(0, 1))
    cheek_col = warped_cal[275:335, 160:210].mean(axis=(0, 1)) * 0.90
    jaw_col = warped_cal[395:440, 175:215].mean(axis=(0, 1)) * 0.92

    w_top = _ramp(0.0, -85.0, y)
    w_bot = _ramp(35.0, 130.0, y)
    perim_col = (
        cheek_col * (1.0 - 0.65 * w_top - 0.35 * w_bot)[..., None]
        + forehead_col * (0.65 * w_top)[..., None]
        + jaw_col * (0.35 * w_bot)[..., None]
    )
    perim_tex = (
        1.0
        + 0.013 * np.clip(pores_hi, -1.8, 1.8)
        + 0.009 * np.clip(pores_md, -1.5, 1.5)
        - 0.055 * _ramp(92.0, 152.0, a)
        - 0.055 * _ramp(126.0, 164.0, y)
        - 0.045 * _ramp(82.0, 138.0, -y)
    )
    perim_skin = np.clip(perim_col * perim_tex[..., None], 0.0, 250.0)

    # Soft elliptical side-jaw stubble continuation (zero hard seams!)
    sb_noise = cv2.GaussianBlur(fine_n, (0, 0), sigmaX=0.45, sigmaY=1.25)
    sb_mask = spot(84.0, 96.0, 26.0, 32.0) * 0.58
    perim_skin = _wash(perim_skin, jaw_col * 0.78, sb_mask * np.clip(0.30 + 0.20 * sb_noise, 0.0, 0.52))

    # Composite Tile 3 (Neutral Open Face)
    neutral = perim_skin * (1.0 - face_mask[..., None]) + warped_cal * face_mask[..., None]

    # Calibrated warm shaded neck/ear/fingertip skin swatch on far-left outer margin (u < 0.15, v in [0.36, 0.62]):
    # matches outrider_eyes.gdshader's rendered lower-jaw luminance under standard PBR lighting!
    swatch_mask = _ramp(0.18, 0.13, u) * _ramp(0.32, 0.38, v) * _ramp(0.66, 0.58, v)
    neck_target = np.clip(cheek_col * np.array([0.82, 0.78, 0.75], dtype=np.float32), 0.0, 250.0)
    neck_patch = neck_target[None, None, :] * (1.0 + 0.015 * np.clip(pores_hi, -1.6, 1.6))[..., None]
    neutral = neutral * (1.0 - swatch_mask[..., None]) + neck_patch * swatch_mask[..., None]

    # Tile 11 (Ultra-Soft Closed Eyelids + Softly Parted Speaking Mouth & Smooth Cheek Transitions)
    speaking = neutral.copy()

    # 4a. Ultra-soft feathered closed eyelids (zero harsh circular cutout edge!)
    eye_cx_L = float(dst_pts[0, 0])
    eye_cx_R = float(dst_pts[1, 0])
    eye_cy = float(dst_pts[0, 1])

    for ecx in (eye_cx_L, eye_cx_R):
        lid_patch = neutral[
            int(round(eye_cy - 20)):int(round(eye_cy - 12)),
            int(round(ecx - 15)):int(round(ecx + 15)),
        ]
        lid_col = lid_patch.mean(axis=(0, 1))
        shifted_lid = cv2.remap(
            neutral, px, (py - 12.5).astype(np.float32),
            interpolation=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REFLECT_101,
        )
        smooth_lid = lid_col * (
            1.0 + 0.014 * np.clip(pores_hi, -1.5, 1.5) + 0.009 * np.clip(pores_md, -1.3, 1.3)
        )[..., None]
        lid_skin = 0.44 * shifted_lid + 0.56 * smooth_lid

        dx_e = px - ecx
        dy_e = py - eye_cy
        # Soft convex eyeball-dome highlight + gentle palpebral crease shadow
        lid_dome = np.exp(-((dx_e / 24.0) ** 2) - (((dy_e + 1.2) / 9.0) ** 2))
        crease_y = eye_cy - 13.0 + 0.0080 * dx_e * dx_e
        crease_sh = np.exp(-(((py - crease_y) / 2.8) ** 2)) * np.exp(-((dx_e / 31.0) ** 2))
        lid_skin = lid_skin * (0.97 + 0.095 * lid_dome - 0.13 * crease_sh)[..., None]

        # Wide gentle feathered elliptical transition into surrounding real upper cheek & brow skin
        open_mask = _ramp(1.16, 0.52, np.sqrt((dx_e / 34.5) ** 2 + ((dy_e - 0.5) / 15.5) ** 2))
        speaking = speaking * (1.0 - open_mask[..., None]) + lid_skin * open_mask[..., None]

        # Soft natural closed lash seam curving smoothly across lower-mid eye line
        shut_y = eye_cy + 4.0 - 0.0022 * dx_e * dx_e
        lash_span = _ramp(33.0, 19.0, np.abs(dx_e))
        lash_line = lash_span * np.exp(-(((py - shut_y + 0.12 * fine_n) / 1.95) ** 2))
        lash_soft = lash_span * np.exp(-(((py - shut_y + 0.9) / 4.2) ** 2))
        speaking = _wash(speaking, np.array([66.0, 44.0, 34.0], dtype=np.float32), lash_soft * 0.30)
        speaking = _wash(speaking, np.array([36.0, 23.0, 18.0], dtype=np.float32), lash_line * 0.85)

    # 4b. Softly Parted Speaking Mouth (gentle warp + soft cheek/stubble transition!)
    mx = float(dst_pts[2, 0])
    my = float(dst_pts[2, 1])
    dx_m = px - mx
    dy_m = py - my

    u_open = np.clip(np.abs(dx_m) / 43.0, 0.0, 1.5)
    arch_o = np.clip(1.0 - (u_open ** 1.90), 0.0, 1.0)
    cav_top = -3.8 * arch_o
    cav_bot = 8.4 * arch_o

    shift_y = np.where(
        dy_m <= cav_top,
        -cav_top * np.exp(-np.maximum(0.0, cav_top - dy_m) / 16.0),
        np.where(
            dy_m >= cav_bot,
            -cav_bot * np.exp(-np.maximum(0.0, dy_m - cav_bot) / 22.0),
            0.0,
        ),
    )
    horiz_env = np.exp(-((dx_m / 64.0) ** 4))
    warped_mouth = cv2.remap(
        speaking,
        px,
        (py + shift_y * horiz_env).astype(np.float32),
        interpolation=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )
    # Extra-wide soft envelope so cheek stubble transitions smoothly with zero step edge during speech!
    mouth_env = _ramp(1.08, 0.48, np.sqrt((dx_m / 84.0) ** 2 + (dy_m / 48.0) ** 2))
    speaking = speaking * (1.0 - mouth_env[..., None]) + warped_mouth * mouth_env[..., None]

    # Photorealistic shadowed oral cavity + subtle natural warm-ivory upper teeth
    in_cav = (
        _ramp(cav_top - 1.3, cav_top + 1.1, dy_m)
        * _ramp(cav_bot + 1.3, cav_bot - 1.1, dy_m)
        * _ramp(1.02, 0.76, u_open)
    )
    cavity = np.broadcast_to(np.array([44.0, 20.0, 19.0], dtype=np.float32), speaking.shape).copy()
    tongue = np.exp(-((dx_m / 20.0) ** 2) - (((dy_m - 5.8) / 4.2) ** 2))
    cavity = _wash(cavity, np.array([94.0, 46.0, 43.0], dtype=np.float32), tongue * 0.52)

    tooth_band = (
        _ramp(cav_top - 0.3, cav_top + 0.9, dy_m)
        * _ramp(cav_top + 5.2, cav_top + 3.2, dy_m)
        * _ramp(0.84, 0.50, u_open)
    )
    tooth_sep = 1.0 - 0.11 * np.exp(-((np.sin(dx_m * 0.42)) / 0.18) ** 2)
    tooth_shade = (
        0.91
        - 0.34 * (u_open ** 1.8)
        - 0.25 * np.exp(-(((dy_m - cav_top) / 1.8) ** 2))
    ) * tooth_sep
    teeth_col = np.array([216.0, 206.0, 193.0], dtype=np.float32) * np.clip(tooth_shade, 0.35, 1.0)[..., None]
    cavity = _wash(cavity, teeth_col, tooth_band * 0.88)

    speaking = _wash(speaking, cavity, in_cav)
    lip_rim = (
        np.exp(-(((dy_m - cav_top) / 1.6) ** 2)) * 0.40
        + np.exp(-(((dy_m - cav_bot) / 1.8) ** 2)) * 0.26
    ) * _ramp(1.02, 0.70, u_open)
    speaking = _wash(speaking, np.array([64.0, 32.0, 28.0], dtype=np.float32), np.clip(lip_rim, 0.0, 0.50))

    # Derive authentic portrait Normal & ORM directly from v24_face.png micro-luminance detail
    lum = (0.299 * neutral[..., 0] + 0.587 * neutral[..., 1] + 0.114 * neutral[..., 2]) / 255.0
    lum_hp = lum - cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 2.4)
    lum_mp = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 1.8) - cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 7.0)
    stubble_zone = _ramp(54.0, 94.0, y) * _ramp(146.0, 118.0, y) * _ramp(98.0, 56.0, a)
    brow_zone = spot(45.0, -24.0, 34.0, 12.0)
    dark_detail = np.clip(-lum_hp * 6.0, 0.0, 1.0)

    p_height = 0.5 + 0.40 * np.clip(lum_hp, -0.18, 0.18) + 0.16 * np.clip(lum_mp, -0.15, 0.15)
    p_normal = _height_to_normal(p_height, strength=1.65)
    p_ao = np.clip(0.97 - 0.10 * dark_detail * (stubble_zone + brow_zone) - 0.06 * spot(46.0, -7.0, 26.0, 14.0), 0.78, 1.0)
    p_rough = np.clip(0.56 + 0.14 * stubble_zone + 0.10 * brow_zone * dark_detail - 0.05 * spot(0.0, 32.0, 22.0, 22.0), 0.44, 0.80)
    p_metal = np.zeros_like(p_ao)
    p_orm = np.clip(np.dstack((p_ao, p_rough, p_metal)) * 255.0 + 0.5, 0.0, 255.0)

    return neutral, speaking, p_normal, p_orm


def _build_material_tile(tile, base_rgb, u, v, rng, nano):
    """Build photorealistic Nano Banana PBR-powered (albedo, normal, orm) tiles."""
    n = u.shape[0]
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 0.85)

    height = np.full((n, n), 0.5, dtype=np.float32)
    ao = np.ones((n, n), dtype=np.float32)
    rough = np.full((n, n), 0.72, dtype=np.float32)
    metallic = np.full((n, n), 0.02, dtype=np.float32)
    n_strength = 2.0

    if tile == 0:
        # JACKET_LEATHER: Distressed warm saddle-brown pilot jacket leather (pbr_saddle_leather.png + stitched seams!)
        col, rel = _recolor_nano(nano["leather"], base_rgb, contrast=1.18, sat_blend=0.55)
        groove, stitch, puff = _stitched_leather_seams(u, v)
        # Subtle warm burnishing on high grain & edge highlights
        burnish = np.clip((rel - 1.0) * 0.65, 0.0, 0.25)
        color = col * (1.0 - 0.32 * groove + 0.06 * puff)[..., None]
        color = color + burnish[..., None] * np.array([26.0, 15.0, 8.0], dtype=np.float32)
        # Warm tan waxed thread on saddle stitches
        color = _wash(color, np.array([176.0, 132.0, 88.0], dtype=np.float32), stitch * 0.78)
        grain_hp = rel - cv2.GaussianBlur(rel.astype(np.float32), (0, 0), 4.0)
        height = 0.52 + 0.26 * (rel - 1.0) + 0.22 * grain_hp - 0.28 * groove + 0.08 * puff + 0.14 * stitch
        ao = np.clip(0.95 + 0.10 * (rel - 1.0) - 0.34 * groove, 0.54, 1.0)
        rough = np.clip(0.56 - 0.14 * burnish + 0.22 * groove + 0.06 * med - 0.08 * (rel - 1.0), 0.38, 0.86)
        metallic[:] = 0.02
        n_strength = 3.2

    elif tile == 1:
        # VEST_QUILT: Dark charcoal quilted flight vest & inner jacket lining (pbr_wool_twill.png + horizontal baffles)
        col, rel = _recolor_nano(nano["wool"], base_rgb, contrast=1.10, sat_blend=0.35)
        # Subtle quilted baffle channels (6 horizontal channels per tile)
        baffle = np.abs(np.sin(pi * v * 6.0))
        channel = np.exp(-((baffle / 0.065) ** 2))
        puff = np.sin(pi * v * 6.0) ** 2
        color = col * (0.94 + 0.09 * puff - 0.22 * channel)[..., None]
        height = 0.50 + 0.14 * (rel - 1.0) + 0.11 * puff - 0.18 * channel
        ao = np.clip(0.94 + 0.06 * puff - 0.24 * channel, 0.64, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.04 * puff + 0.06 * channel, 0.72, 0.96)
        metallic[:] = 0.01
        n_strength = 2.4

    elif tile == 2:
        # BRASS_ACCENT: Warm aged pilot brass hardware & manifest pen clip (pbr_hammered_brass.png)
        col, rel = _recolor_nano(nano["brass"], base_rgb, contrast=1.15, sat_blend=0.55)
        patina = np.clip(-macro * 0.45 + 0.20 * med, 0.0, 0.55)
        color = col * (1.0 - 0.14 * patina)[..., None]
        height = 0.50 + 0.22 * (rel - 1.0) + 0.04 * macro
        ao = np.clip(0.96 - 0.14 * patina + 0.06 * (rel - 1.0), 0.74, 1.0)
        rough = np.clip(0.28 + 0.18 * patina - 0.06 * (rel - 1.0), 0.16, 0.56)
        metallic = np.clip(0.88 - 0.16 * patina, 0.60, 0.96)
        n_strength = 2.0

    elif tile == 4:
        # SIGNAL_CYAN: Luminous sky-cyan holo-nav display bars & shoulder comm LED (emissive tile)
        grid = 0.5 * np.sin(2.0 * pi * u * 32.0) * np.sin(2.0 * pi * v * 32.0)
        color = base_rgb * (0.98 + 0.04 * med + 0.02 * grid)[..., None]
        height = 0.5 + 0.01 * grid
        ao[:] = 1.0
        rough[:] = 0.14
        metallic[:] = 0.05
        n_strength = 0.3

    elif tile == 5:
        # TITANIUM: Matte brushed cyber-pilot titanium nav-brace, knee guards & canister (pbr_brushed_titanium.png)
        col, rel = _recolor_nano(nano["titanium"], base_rgb, contrast=1.12, sat_blend=0.40)
        # Subtle machined panel bevel lines
        panel = np.maximum(
            np.exp(-((np.abs(np.sin(pi * u * 2.0)) / 0.014) ** 2)),
            np.exp(-((np.abs(np.sin(pi * v * 2.0)) / 0.014) ** 2)),
        )
        color = col * (1.0 - 0.18 * panel + 0.04 * macro)[..., None]
        height = 0.50 + 0.20 * (rel - 1.0) - 0.16 * panel + 0.03 * macro
        ao = np.clip(0.96 - 0.20 * panel + 0.05 * (rel - 1.0), 0.68, 1.0)
        # Matte aerospace satin titanium finish (not chrome mirror!)
        rough = np.clip(0.42 + 0.10 * med - 0.08 * (rel - 1.0) + 0.14 * panel, 0.28, 0.64)
        metallic = np.clip(0.76 - 0.12 * panel + 0.05 * (rel - 1.0), 0.54, 0.88)
        n_strength = 2.1

    elif tile == 6:
        # DARK_RUBBER: Ribbed matte charcoal ballistic neoprene, boot soles, cushions & data conduits
        rib = np.sin(2.0 * pi * v * 34.0) * 0.55 + 0.22 * np.sin(2.0 * pi * u * 34.0)
        height = 0.50 + 0.11 * rib + 0.05 * macro + 0.025 * fine
        ao = np.clip(0.92 + 0.08 * rib, 0.72, 1.0)
        tone = 0.96 + 0.06 * macro + 0.04 * rib + 0.02 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.66 + 0.08 * med - 0.05 * rib, 0.50, 0.82)
        metallic[:] = 0.04
        n_strength = 1.9

    elif tile == 7:
        # DARK_LEATHER: Deep espresso-mahogany boots, belt, holsters & gloves (pbr_saddle_leather.png)
        col, rel = _recolor_nano(nano["leather"], base_rgb, contrast=1.22, sat_blend=0.50)
        groove, stitch, puff = _stitched_leather_seams(u, v)
        scuff = np.clip(macro * 0.45 + 0.20 * med, 0.0, 0.35)
        color = col * (1.0 - 0.28 * groove + 0.05 * puff)[..., None] + scuff[..., None] * np.array([20.0, 12.0, 6.0], dtype=np.float32)
        color = _wash(color, np.array([138.0, 98.0, 66.0], dtype=np.float32), stitch * 0.65)
        height = 0.52 + 0.24 * (rel - 1.0) - 0.24 * groove + 0.12 * stitch
        ao = np.clip(0.94 + 0.10 * (rel - 1.0) - 0.30 * groove, 0.55, 1.0)
        rough = np.clip(0.54 - 0.10 * scuff + 0.18 * groove - 0.06 * (rel - 1.0), 0.36, 0.84)
        metallic[:] = 0.02
        n_strength = 3.0

    elif tile == 8:
        # HAIR_DARK: Fine dry-matte rich dark-espresso pilot hair strands matching v24_face.png eyebrows & stubble!
        h1 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=0.58, sigmaY=16.0)
        h2 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=1.25, sigmaY=30.0)
        h3 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=0.40, sigmaY=7.0)
        strands = np.clip(0.52 * h1 + 0.36 * h2 + 0.36 * h3, -1.5, 1.5)
        height = 0.50 + 0.18 * strands + 0.04 * macro
        ao = np.clip(0.85 + 0.15 * strands + 0.05 * macro, 0.56, 1.0)
        hilite = np.clip(0.50 + 0.44 * strands + 0.14 * macro, 0.0, 1.0)
        color = (
            base_rgb * (0.70 + 0.46 * hilite)[..., None] * ao[..., None]
            + (hilite ** 2)[..., None] * np.array([18.0, 12.0, 7.0], dtype=np.float32)
        )
        rough = np.clip(0.72 - 0.10 * hilite + 0.05 * med, 0.58, 0.84)
        metallic[:] = 0.01
        n_strength = 2.05

    elif tile == 9:
        # GLASS_NAV: Deep glossy dark-cyan optical nav-display & comm lens glass
        height = 0.50 + 0.012 * macro
        ao[:] = 1.0
        color = base_rgb * (0.96 + 0.08 * macro)[..., None]
        rough = np.clip(0.10 + 0.03 * np.abs(macro), 0.06, 0.16)
        metallic[:] = 0.18
        n_strength = 0.35

    else:  # tile == 10
        # TROUSER_TWILL: Distressed olive-umber woven pilot trousers & weathered aviator scarf (pbr_wool_twill.png)
        col, rel = _recolor_nano(nano["wool"], base_rgb, contrast=1.18, sat_blend=0.35)
        dust = np.clip(-macro * 0.28 + 0.14 * med, 0.0, 0.18)
        color = col + dust[..., None] * np.array([24.0, 20.0, 14.0], dtype=np.float32)
        height = 0.50 + 0.20 * (rel - 1.0) + 0.06 * macro
        ao = np.clip(0.94 + 0.08 * (rel - 1.0) - 0.06 * np.maximum(0.0, -macro), 0.72, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.04 * (rel - 1.0), 0.70, 0.96)
        metallic[:] = 0.01
        n_strength = 2.4

    albedo = np.clip(color, 0.0, 255.0)
    normal = _height_to_normal(height, strength=n_strength)
    orm = np.clip(np.dstack((ao, rough, metallic)) * 255.0 + 0.5, 0.0, 255.0)
    return albedo, normal, orm


def _gimp_enhance_leather_and_materials(path_albedo, path_normal, portrait_neutral, portrait_speaking, portrait_normal):
    """Run GIMP 3.2 CLI look-dev & stitched-seam normal crispness pass on material tiles while
    preserving the exact sub-pixel calibrated Nano Banana Pro portrait tiles (Tiles 3 & 11)."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_SKIP console not found", flush=True)
        return False

    tmp_a = path_albedo.with_name("v24_albedo_gimp.png")
    tmp_n = path_normal.with_name("v24_normal_gimp.png")
    done_flag = path_albedo.with_name("v24_gimp.done")
    pa_in, pa_out = str(path_albedo).replace("\\", "/"), str(tmp_a).replace("\\", "/")
    pn_in, pn_out = str(path_normal).replace("\\", "/"), str(tmp_n).replace("\\", "/")
    p_done = str(done_flag).replace("\\", "/")

    # GIMP 3.2 Python-Fu: crisp micro-detail unsharp-mask on material albedo + stitched normal enhancement
    py_script = (
        "from gi.repository import Gimp, Gio; "
        f"ia = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{pa_in}')); "
        "da = ia.get_layers()[0]; "
        "fa = Gimp.DrawableFilter.new(da, 'gegl:unsharp-mask', 'leather-crisp'); "
        "ca = fa.get_config(); ca.set_property('std-dev', 0.9); ca.set_property('scale', 0.28); ca.set_property('threshold', 0.01); "
        "da.merge_filter(fa); "
        "da.brightness_contrast(0.004, 0.020); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, ia, Gio.File.new_for_path('{pa_out}')); "
        "ia.delete(); "
        f"inm = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{pn_in}')); "
        "dn = inm.get_layers()[0]; "
        "fn = Gimp.DrawableFilter.new(dn, 'gegl:unsharp-mask', 'seam-normal-crisp'); "
        "cn = fn.get_config(); cn.set_property('std-dev', 0.75); cn.set_property('scale', 0.22); cn.set_property('threshold', 0.005); "
        "dn.merge_filter(fn); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, inm, Gio.File.new_for_path('{pn_out}')); "
        "inm.delete(); "
        f"open('{p_done}', 'w').write('ok')"
    )
    for f in (tmp_a, tmp_n, done_flag):
        if f.is_file():
            f.unlink(missing_ok=True)
    proc = None
    try:
        proc = subprocess.Popen(
            [
                str(GIMP_CONSOLE), "-i", "--no-data", "--no-fonts",
                "--batch-interpreter=python-fu-eval", "-b", py_script, "--quit",
            ],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + 115.0
        while time.monotonic() < deadline:
            if done_flag.is_file():
                try:
                    proc.wait(timeout=2.5)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3.0)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                break
            if proc.poll() is not None:
                break
            time.sleep(0.25)
        else:
            proc.terminate()

        if tmp_a.is_file() and tmp_n.is_file() and done_flag.is_file():
            done_flag.unlink(missing_ok=True)
            with Image.open(tmp_a) as im_a:
                arr_a = np.array(im_a.convert("RGB"), dtype=np.uint8)
            with Image.open(tmp_n) as im_n:
                arr_n = np.array(im_n.convert("RGB"), dtype=np.uint8)
            if arr_a.shape == (SIZE * 3, SIZE * 4, 3) and arr_n.shape == (SIZE * 3, SIZE * 4, 3):
                # Restore exact calibrated Nano Banana Pro portrait tiles (Tile 3 = bottom-right, Tile 11 = top-right)
                arr_a[SIZE * 2:SIZE * 3, SIZE * 3:SIZE * 4] = np.clip(portrait_neutral, 0.0, 255.0).astype(np.uint8)
                arr_a[0:SIZE, SIZE * 3:SIZE * 4] = np.clip(portrait_speaking, 0.0, 255.0).astype(np.uint8)
                pn_u8 = np.clip(portrait_normal, 0.0, 255.0).astype(np.uint8)
                arr_n[SIZE * 2:SIZE * 3, SIZE * 3:SIZE * 4] = pn_u8
                arr_n[0:SIZE, SIZE * 3:SIZE * 4] = pn_u8
                # Renormalize normal vectors after GIMP sharpening so tangent normals stay unit-length!
                nv = arr_n.astype(np.float32) / 127.5 - 1.0
                inv = 1.0 / np.sqrt(np.sum(nv * nv, axis=-1, keepdims=True) + 1e-8)
                arr_n = np.clip((nv * inv * 0.5 + 0.5) * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)

                Image.fromarray(arr_a, mode="RGB").save(path_albedo, optimize=True)
                Image.fromarray(arr_n, mode="RGB").save(path_normal, optimize=True)
                tmp_a.unlink(missing_ok=True)
                tmp_n.unlink(missing_ok=True)
                print(f"GIMP_LOOKDEV_OK 2048x1536 -> {path_albedo.name}, {path_normal.name}", flush=True)
                return True
        print("GIMP_LOOKDEV_WARN skipped or incomplete", flush=True)
    except Exception as exc:
        if proc is not None and proc.poll() is None:
            proc.kill()
        print(f"GIMP_LOOKDEV_ERR {exc}", flush=True)
    finally:
        for f in (tmp_a, tmp_n, done_flag):
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass
    return False


def build(folder=None, run_gimp=True):
    rng = np.random.default_rng(2424)
    v, u = (np.mgrid[:SIZE, :SIZE] + 0.5) / SIZE
    u = u.astype(np.float32)
    v = v.astype(np.float32)

    codes = jax.PALETTE.split() + list(jax.FINISH)
    colors = [np.array(list(bytes.fromhex(code)), dtype=np.float32) for code in codes]

    nano = {
        "leather": _load_nano_tile("pbr_saddle_leather.png", SIZE),
        "wool": _load_nano_tile("pbr_wool_twill.png", SIZE),
        "titanium": _load_nano_tile("pbr_brushed_titanium.png", SIZE),
        "brass": _load_nano_tile("pbr_hammered_brass.png", SIZE),
    }

    neutral, speaking, p_normal, p_orm = _portrait(u, v, rng)

    a_tiles, n_tiles, o_tiles = [], [], []
    for idx in range(12):
        if idx == 3:
            a_tiles.append(neutral)
            n_tiles.append(p_normal)
            o_tiles.append(p_orm)
        elif idx == 11:
            a_tiles.append(speaking)
            n_tiles.append(p_normal)
            o_tiles.append(p_orm)
        else:
            a, nrm, orm = _build_material_tile(idx, colors[idx], u, v, rng, nano)
            a_tiles.append(a)
            n_tiles.append(nrm)
            o_tiles.append(orm)

    def _pack_atlas(tiles):
        arr = np.vstack([np.hstack(tiles[i:i + 4]) for i in (8, 4, 0)])
        return Image.fromarray(np.clip(arr, 0.0, 255.0).astype(np.uint8), mode="RGB")

    out_dir = Path(folder) if folder else OUT_DIR
    out_dir.mkdir(exist_ok=True, parents=True)

    p_albedo_file = out_dir / "v24_albedo.png"
    p_normal_file = out_dir / "v24_normal.png"
    p_orm_file = out_dir / "v24_orm.png"

    _pack_atlas(a_tiles).save(p_albedo_file, optimize=True)
    _pack_atlas(n_tiles).save(p_normal_file, optimize=True)
    _pack_atlas(o_tiles).save(p_orm_file, optimize=True)

    if run_gimp:
        _gimp_enhance_leather_and_materials(p_albedo_file, p_normal_file, neutral, speaking, p_normal)

    print(f"V24_PBR_BUILT 2048x1536 -> {p_albedo_file}, {p_normal_file}, {p_orm_file}")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else str(OUT_DIR)
    build(target)
