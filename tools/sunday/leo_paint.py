"""Paint Leo Kross (#10) photorealistic 2048x1536 PBR atlases (Albedo, Normal, ORM).

Outputs into <out_dir>:
  - v10_albedo.png (2048x1536, 512x512 per tile)
  - v10_normal.png (2048x1536, OpenGL tangent-space normal map)
  - v10_orm.png    (2048x1536, R=AO, G=Roughness, B=Metallic)
  - leo_dye.png    (copy of v10_albedo.png for helper compatibility)

Run with the sunday-render interpreter:
  python leo_paint.py C:\\temp\\Cosmic_Conflict\\tools\\sunday\\textures
"""
from math import pi
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

if __package__:
    from . import voyager_leo as leo
else:
    import voyager_leo as leo


SIZE = 512


def _ramp(a, b, t):
    r = np.clip((t - a) / (b - a), 0.0, 1.0)
    return r * r * (3.0 - 2.0 * r)


def _wash(rgb, pigment, weight):
    w = np.clip(weight, 0.0, 1.0)[..., None]
    return rgb + w * (pigment - rgb)


def _tile_noise(rng, n, octaves=(4, 8, 16, 32)):
    """Tileable multi-octave Fourier noise in [-1, 1]."""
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
    # +V in UV is UP (-y in PNG), so dh/dv = (h[y-1] - h[y+1])*0.5; ny = -dh/dv = (h[y+1] - h[y-1])*0.5
    ny = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx = -dx
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    nrm = np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))
    return np.clip(nrm * 255.0 + 0.5, 0.0, 255.0)


NANO_FACE_PATH = Path(__file__).resolve().parent / "textures" / "nano_banana" / "v10_face.png"


def _portrait(u, v, skin_rgb, rng):
    """Build Tile 3 (open neutral face) and Tile 11 (blinked closed eyelids + parted speaking mouth)
    by compositing the real 1024x1024 Nano Banana Pro portrait (textures/nano_banana/v10_face.png)
    with exact sub-pixel registration to outrider_eyes.gdshader and voyager_leo.py:
      - Eyes centered at |x| = 46.0 mm, y = -7.0 mm  -> shader p = (±0.1394, -0.0212) -> px (184.13, 244.65), (326.87, 244.65)
      - Lips centered at x = 0.0 mm,   y = 85.8 mm   -> shader p = (0.0, 0.260)       -> px (255.50, 388.62)
    """
    n = u.shape[0]
    x = (u - 0.5) * leo.UV_SPAN * 1000.0 / 0.93
    y = (v - 0.5) * leo.UV_SPAN * 1000.0 / 0.93
    a = np.abs(x)
    px = (u * n - 0.5).astype(np.float32)
    py = (v * n - 0.5).astype(np.float32)

    upper, lower = np.array([leo.lids(i) for i in x[0]], dtype=np.float32).T
    arch = np.array([leo.brow(i) for i in x[0]], dtype=np.float32)
    seam = np.array([leo.mouth(i) for i in x[0]], dtype=np.float32)

    def spot(cx, cy, w, h):
        return np.exp(-((a - cx) / w) ** 2 - ((y - cy) / h) ** 2)

    fine_n = rng.normal(0.0, 1.0, x.shape).astype(np.float32)
    pores_hi = cv2.GaussianBlur(fine_n, (0, 0), 0.7) - cv2.GaussianBlur(fine_n, (0, 0), 2.1)
    pores_md = cv2.GaussianBlur(fine_n, (0, 0), 2.2) - cv2.GaussianBlur(fine_n, (0, 0), 5.5)

    if not NANO_FACE_PATH.is_file():
        raise FileNotFoundError(f"Missing Nano Banana Pro portrait: {NANO_FACE_PATH}")

    # 1. Load 1024x1024 Nano Banana Pro portrait & register sub-pixel to shader landmarks
    src_rgb = np.array(Image.open(NANO_FACE_PATH).convert("RGB"), dtype=np.float32)

    # Measured exact landmark coordinates in v10_face.png (1024x1024):
    #   L_eye=(386.64, 471.82), R_eye=(634.01, 472.33), Mouth midline=(510.32, 754.0)
    src_pts = np.array([
        [386.64, 471.82],
        [634.01, 472.33],
        [510.32, 754.00],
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

    # 2. Gentle exposure/contrast calibration for outrider_eyes.gdshader (* 0.79) + crisp pore unsharp
    norm = np.clip(warped / 255.0, 0.0, 1.0)
    lifted = np.clip((norm ** 0.85) * 1.045 * 255.0, 0.0, 252.0)
    blur_usm = cv2.GaussianBlur(lifted, (0, 0), 1.05)
    warped_cal = np.clip(lifted + 0.26 * (lifted - blur_usm), 0.0, 253.0)

    # 3. Seamless anatomical face mask excluding ears, background & scalp hair above 3D hairline
    #    (voyager_leo.py parks rear/nape UVs at |x| = 144 mm, so perimeter must be clean matched skin!)
    dx_lim = (
        85.0
        - 6.5 * _ramp(30.0, 95.0, y)
        - 17.0 * _ramp(95.0, 144.0, y)
        - 8.0 * _ramp(-48.0, -86.0, y)
    )
    y_top_lim = -88.0 + 14.0 * np.clip(a / 88.0, 0.0, 1.2) ** 2
    mask_x = _ramp(dx_lim + 6.0, dx_lim - 16.0, a)
    mask_top = _ramp(y_top_lim - 14.0, y_top_lim + 12.0, y)
    mask_bot = _ramp(152.0, 132.0, y)
    face_mask = np.clip(mask_x * mask_top * mask_bot, 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (0, 0), 5.0)

    # Build seamless matched perimeter skin (sampled directly from calibrated forehead/cheek/jaw tones!)
    forehead_col = warped_cal[145:195, 210:302].mean(axis=(0, 1))
    cheek_col = warped_cal[265:330, 155:210].mean(axis=(0, 1))
    jaw_col = warped_cal[380:435, 165:215].mean(axis=(0, 1))

    w_top = _ramp(0.0, -85.0, y)
    w_bot = _ramp(30.0, 125.0, y)
    perim_col = (
        cheek_col * (1.0 - 0.65 * w_top - 0.45 * w_bot)[..., None]
        + forehead_col * (0.65 * w_top)[..., None]
        + jaw_col * (0.45 * w_bot)[..., None]
    )
    # Subtle natural skin pores + soft perimeter falloff for temples/nape/neck
    perim_tex = (
        1.0
        + 0.014 * np.clip(pores_hi, -1.8, 1.8)
        + 0.010 * np.clip(pores_md, -1.5, 1.5)
        - 0.07 * _ramp(90.0, 150.0, a)
        - 0.06 * _ramp(124.0, 162.0, y)
        - 0.05 * _ramp(80.0, 136.0, -y)
    )
    perim_skin = np.clip(perim_col * perim_tex[..., None], 0.0, 250.0)

    # Smooth elliptical side-jaw stubble continuation (zero rectangular edges!)
    sb_noise = cv2.GaussianBlur(fine_n, (0, 0), sigmaX=0.45, sigmaY=1.25)
    sb_mask = spot(84.0, 96.0, 26.0, 32.0) * 0.65
    perim_skin = _wash(perim_skin, jaw_col * 0.78, sb_mask * np.clip(0.32 + 0.22 * sb_noise, 0.0, 0.55))

    # Composite Tile 3 (Open Neutral Face): 100% real Nano Banana Pro inside face_mask, seamless matched skin outside
    neutral = perim_skin * (1.0 - face_mask[..., None]) + warped_cal * face_mask[..., None]

    # 4. Synthesize Tile 11 (Blinked Closed Eyelids + Parted Speaking Mouth) directly from Tile 3!
    speaking = neutral.copy()

    # 4a. Closed Eyelids (exact registration to shader fold at |x| = 46 mm, y = -7 mm)
    eye_cx_L = float(dst_pts[0, 0])
    eye_cx_R = float(dst_pts[1, 0])
    eye_cy = float(dst_pts[0, 1])

    for ecx in (eye_cx_L, eye_cx_R):
        # Sample clean upper-eyelid skin just above this eye (14..21 px above eye center)
        lid_patch = neutral[
            int(round(eye_cy - 21)):int(round(eye_cy - 13)),
            int(round(ecx - 14)):int(round(ecx + 14)),
        ]
        lid_col = lid_patch.mean(axis=(0, 1))

        # Clone-shift real upper-eyelid texture downward by +13 px to cover the open sclera/iris cleanly
        map_x = px.copy()
        map_y = py - 13.5
        shifted_lid = cv2.remap(
            neutral, map_x, map_y,
            interpolation=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REFLECT_101,
        )
        # Blend shifted lid texture with smooth lid tone + subtle pores so brow hairs never clone into lid
        smooth_lid = lid_col * (1.0 + 0.015 * np.clip(pores_hi, -1.6, 1.6) + 0.010 * np.clip(pores_md, -1.4, 1.4))[..., None]
        lid_skin = 0.42 * shifted_lid + 0.58 * smooth_lid

        # Convex closed eyelid shading (natural eyeball dome highlight + subtle palpebral crease shadow)
        dx_e = px - ecx
        dy_e = py - eye_cy
        lid_dome = np.exp(-((dx_e / 23.0) ** 2) - (((dy_e + 1.5) / 8.0) ** 2))
        crease_y = eye_cy - 13.5 + 0.0085 * dx_e * dx_e
        crease_sh = np.exp(-(((py - crease_y) / 2.2) ** 2)) * np.exp(-((dx_e / 30.0) ** 2))
        lid_skin = lid_skin * (0.96 + 0.11 * lid_dome - 0.16 * crease_sh)[..., None]

        # Elliptical aperture covering entire open eye + lash line, feathered cleanly into surrounding real skin
        open_mask = (
            _ramp(1.08, 0.58, np.sqrt((dx_e / 33.5) ** 2 + ((dy_e - 0.5) / 14.5) ** 2))
        )
        speaking = speaking * (1.0 - open_mask[..., None]) + lid_skin * open_mask[..., None]

        # Crisp organic dark-espresso closed eyelash seam gently curving downward at mid-lower closure
        shut_y = eye_cy + 4.2 - 0.0024 * dx_e * dx_e
        lash_span = _ramp(33.0, 21.0, np.abs(dx_e))
        lash_line = lash_span * np.exp(-(((py - shut_y + 0.15 * fine_n) / 1.85) ** 2))
        lash_soft = lash_span * np.exp(-(((py - shut_y + 0.8) / 3.8) ** 2))
        speaking = _wash(speaking, np.array([62.0, 40.0, 32.0], dtype=np.float32), lash_soft * 0.35)
        speaking = _wash(speaking, np.array([34.0, 21.0, 16.0], dtype=np.float32), lash_line * 0.90)

    # 4b. Parted Speaking Mouth (warps Leo's REAL Nano Banana Pro lips apart + composites realistic oral cavity & teeth!)
    mx = float(dst_pts[2, 0])
    my = float(dst_pts[2, 1])
    dx_m = px - mx
    dy_m = py - my

    # Smooth horizontal arch tapering to zero at mouth corners (|dx| ~ 48 px)
    u_open = np.clip(np.abs(dx_m) / 44.0, 0.0, 1.5)
    arch_o = np.clip(1.0 - u_open ** 1.85, 0.0, 1.0)
    # Parted cavity vertical bounds in pixels (centered cleanly inside shader's lips mask |dx|<105, |dy|<54)
    cav_top = -4.2 * arch_o
    cav_bot = 9.0 * arch_o

    # Smooth vertical warp field: lift REAL upper lip up by -cav_top, push REAL lower lip & chin down by +cav_bot
    up_decay = np.exp(-np.maximum(0.0, -(dy_m - cav_top)) / 14.0) * (dy_m <= 0.0)
    lo_decay = np.exp(-np.maximum(0.0, (dy_m - cav_bot)) / 20.0) * (dy_m > 0.0)
    # Inside the parted gap, map smoothly back toward seam (will be covered by oral cavity)
    shift_y = np.where(
        dy_m <= cav_top,
        -cav_top * np.exp(-np.maximum(0.0, cav_top - dy_m) / 14.0),
        np.where(
            dy_m >= cav_bot,
            -cav_bot * np.exp(-np.maximum(0.0, dy_m - cav_bot) / 20.0),
            0.0,
        ),
    )
    # Feather warp horizontally so cheeks stay 100% locked
    horiz_env = np.exp(-((dx_m / 60.0) ** 4))
    warped_mouth = cv2.remap(
        speaking,
        px,
        (py + shift_y * horiz_env).astype(np.float32),
        interpolation=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REFLECT_101,
    )

    # Blend warped mouth strictly within the mouth envelope (keeps eyes & nose 100% untouched!)
    mouth_env = _ramp(1.0, 0.55, np.sqrt((dx_m / 78.0) ** 2 + (dy_m / 44.0) ** 2))
    speaking = speaking * (1.0 - mouth_env[..., None]) + warped_mouth * mouth_env[..., None]

    # Photorealistic shadowed oral cavity + subtle natural ivory upper-front teeth row
    in_cav = (
        _ramp(cav_top - 1.2, cav_top + 1.0, dy_m)
        * _ramp(cav_bot + 1.2, cav_bot - 1.0, dy_m)
        * _ramp(1.02, 0.78, u_open)
    )
    cavity = np.broadcast_to(np.array([44.0, 19.0, 18.0], dtype=np.float32), speaking.shape).copy()
    # Soft recessed tongue shadow near lower cavity
    tongue = np.exp(-((dx_m / 20.0) ** 2) - (((dy_m - 6.2) / 4.2) ** 2))
    cavity = _wash(cavity, np.array([96.0, 46.0, 44.0], dtype=np.float32), tongue * 0.55)
    # Subtle natural upper teeth row (feathered under upper-lip cast shadow, realistic warm ivory)
    tooth_band = (
        _ramp(cav_top - 0.3, cav_top + 0.9, dy_m)
        * _ramp(cav_top + 5.6, cav_top + 3.4, dy_m)
        * _ramp(0.86, 0.52, u_open)
    )
    tooth_sep = 1.0 - 0.11 * np.exp(-((np.sin(dx_m * 0.42)) / 0.18) ** 2)
    tooth_shade = (
        0.92
        - 0.34 * (u_open ** 1.8)
        - 0.26 * np.exp(-(((dy_m - cav_top) / 1.8) ** 2))
    ) * tooth_sep
    teeth_col = np.array([218.0, 208.0, 195.0], dtype=np.float32) * np.clip(tooth_shade, 0.35, 1.0)[..., None]
    cavity = _wash(cavity, teeth_col, tooth_band * 0.90)

    speaking = _wash(speaking, cavity, in_cav)
    # Subtle inner-lip rim occlusion right at the parted lip edges & mouth corners
    lip_rim = (
        np.exp(-(((dy_m - cav_top) / 1.5) ** 2)) * 0.45
        + np.exp(-(((dy_m - cav_bot) / 1.6) ** 2)) * 0.30
    ) * _ramp(1.02, 0.72, u_open)
    speaking = _wash(speaking, np.array([64.0, 30.0, 26.0], dtype=np.float32), np.clip(lip_rim, 0.0, 0.55))

    # 5. Derive authentic portrait Normal & ORM directly from real Nano Banana Pro luminance micro-detail!
    lum = (0.299 * neutral[..., 0] + 0.587 * neutral[..., 1] + 0.114 * neutral[..., 2]) / 255.0
    lum_hp = lum - cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 2.4)
    lum_mp = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 1.8) - cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 7.0)
    # Stubble & brow density estimated directly from real dark micro-features in lower jaw / brow zones
    stubble_zone = _ramp(56.0, 96.0, y) * _ramp(146.0, 118.0, y) * _ramp(98.0, 56.0, a)
    brow_zone = spot(45.0, -24.0, 34.0, 12.0)
    dark_detail = np.clip(-lum_hp * 6.0, 0.0, 1.0)

    p_height = 0.5 + 0.42 * np.clip(lum_hp, -0.18, 0.18) + 0.18 * np.clip(lum_mp, -0.15, 0.15)
    p_normal = _height_to_normal(p_height, strength=1.8)
    p_ao = np.clip(0.97 - 0.10 * dark_detail * (stubble_zone + brow_zone) - 0.07 * spot(46, -7, 26, 14), 0.78, 1.0)
    p_rough = np.clip(0.55 + 0.14 * stubble_zone + 0.10 * brow_zone * dark_detail - 0.06 * spot(0, 32, 22, 22), 0.42, 0.80)
    p_metal = np.zeros_like(p_ao)
    p_orm = np.clip(np.dstack((p_ao, p_rough, p_metal)) * 255.0 + 0.5, 0.0, 255.0)

    return neutral, speaking, p_normal, p_orm


def _build_material_tile(tile, base_rgb, u, v, rng):
    """Build bespoke photorealistic (albedo_u8, normal_u8, orm_u8) for non-portrait tiles."""
    n = u.shape[0]
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 0.85)

    height = np.full((n, n), 0.5, dtype=np.float32)
    ao = np.ones((n, n), dtype=np.float32)
    rough = np.full((n, n), 0.75, dtype=np.float32)
    metallic = np.full((n, n), 0.02, dtype=np.float32)
    n_strength = 1.6

    if tile == 0:
        # Off-white aerospace EVA flight-suit ripstop twill (crisp subtle weave, ZERO moire!)
        rip_u = np.sin(2.0 * pi * u * 24.0) ** 2
        rip_v = np.sin(2.0 * pi * v * 24.0) ** 2
        ripstop = np.maximum(np.exp(-((rip_u - 1.0) / 0.14) ** 2), np.exp(-((rip_v - 1.0) / 0.14) ** 2))
        twill = 0.5 * np.sin(2.0 * pi * (u * 72.0 + v * 36.0)) + 0.5 * np.cos(2.0 * pi * (v * 72.0 - u * 36.0))
        drape = 0.55 * macro + 0.25 * med
        height = 0.5 + 0.12 * drape + 0.045 * ripstop + 0.032 * twill + 0.018 * fine
        ao = np.clip(0.95 + 0.06 * drape - 0.04 * ripstop, 0.78, 1.0)
        dust = np.clip(-macro * 0.22 + 0.08 * med, 0.0, 0.10)
        tone = 0.98 + 0.045 * drape + 0.015 * ripstop + 0.012 * fine
        color = base_rgb * tone[..., None] * ao[..., None] - dust[..., None] * np.array([14.0, 15.0, 18.0], dtype=np.float32)
        rough = np.clip(0.82 + 0.06 * med - 0.03 * ripstop + 0.02 * fine, 0.70, 0.94)
        metallic[:] = 0.01
        n_strength = 1.35

    elif tile == 1:
        # Pearl-white painted aerospace composite plate (clean satin finish, ZERO harsh black scratches!)
        pebble = _tile_noise(rng, n, (20, 36, 56))
        panel_sheen = 0.65 * macro + 0.35 * med
        height = 0.5 + 0.05 * panel_sheen + 0.024 * pebble + 0.012 * fine
        ao = np.clip(0.97 + 0.03 * macro, 0.88, 1.0)
        tone = 0.99 + 0.032 * panel_sheen + 0.010 * pebble + 0.008 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.42 + 0.07 * macro + 0.04 * pebble + 0.02 * fine, 0.30, 0.58)
        metallic = np.clip(0.10 + 0.04 * macro, 0.05, 0.18)
        n_strength = 0.85

    elif tile == 2:
        # Brushed satin titanium / stainless aerospace hardware
        streak = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=14.0, sigmaY=0.7)
        height = 0.5 + 0.05 * macro + 0.06 * streak + 0.015 * fine
        ao = np.clip(0.96 + 0.04 * macro, 0.84, 1.0)
        tone = 0.98 + 0.06 * macro + 0.04 * streak + 0.015 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.30 + 0.08 * med - 0.04 * streak, 0.18, 0.44)
        metallic = np.clip(0.84 + 0.06 * macro, 0.72, 0.94)
        n_strength = 1.4

    elif tile == 4:
        # Luminous ice-cyan aerospace HUD / mission roundel core (emissive tile)
        grid = 0.5 * np.sin(2.0 * pi * u * 32.0) * np.sin(2.0 * pi * v * 32.0)
        color = base_rgb * (0.98 + 0.04 * med + 0.02 * grid)[..., None]
        height = 0.5 + 0.01 * grid
        ao[:] = 1.0
        rough[:] = 0.16
        metallic[:] = 0.05
        n_strength = 0.3

    elif tile == 5:
        # Beadblasted anodized gunmetal alloy (helmet rings, buckles, vents, rivets)
        bead = _tile_noise(rng, n, (24, 48, 72))
        height = 0.5 + 0.05 * macro + 0.035 * bead + 0.02 * fine
        ao = np.clip(0.95 + 0.05 * macro, 0.80, 1.0)
        tone = 0.97 + 0.06 * macro + 0.025 * bead + 0.015 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.38 + 0.08 * med + 0.03 * bead, 0.24, 0.54)
        metallic = np.clip(0.80 + 0.06 * macro, 0.68, 0.90)
        n_strength = 1.45

    elif tile == 6:
        # Charcoal ribbed ballistic neoprene / tactical rubber (neck gaiter, soles, helmet padding)
        rib = np.sin(2.0 * pi * v * 34.0) * 0.55 + 0.25 * np.sin(2.0 * pi * u * 34.0)
        height = 0.5 + 0.11 * rib + 0.05 * macro + 0.025 * fine
        ao = np.clip(0.92 + 0.08 * rib, 0.72, 1.0)
        tone = 0.96 + 0.06 * macro + 0.04 * rib + 0.02 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.66 + 0.08 * med - 0.05 * rib, 0.50, 0.82)
        metallic[:] = 0.04
        n_strength = 1.9

    elif tile == 7:
        # Dark slate heavy nylon harness webbing / cordura tactical gloves
        web_u = np.sin(2.0 * pi * u * 48.0)
        web_v = np.cos(2.0 * pi * v * 32.0 + 0.8 * web_u)
        weave = 0.55 * web_u * web_v + 0.45 * np.sin(2.0 * pi * (u * 48.0 + v * 24.0))
        height = 0.5 + 0.12 * weave + 0.06 * macro + 0.02 * fine
        ao = np.clip(0.93 + 0.07 * weave + 0.04 * macro, 0.74, 1.0)
        tone = 0.97 + 0.06 * macro + 0.05 * weave + 0.02 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.76 + 0.07 * med - 0.04 * weave, 0.62, 0.90)
        metallic[:] = 0.02
        n_strength = 2.1

    elif tile == 8:
        # Fine, dry-matte realistic short chestnut-espresso male hair strands (ZERO wavy zebra stripes!)
        h1 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=0.65, sigmaY=14.0)
        h2 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=1.35, sigmaY=26.0)
        h3 = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), sigmaX=0.45, sigmaY=6.5)
        strands = np.clip(0.50 * h1 + 0.35 * h2 + 0.35 * h3, -1.5, 1.5)
        height = 0.5 + 0.14 * strands + 0.04 * macro
        ao = np.clip(0.88 + 0.12 * strands + 0.05 * macro, 0.64, 1.0)
        hilite = np.clip(0.5 + 0.38 * strands + 0.14 * macro, 0.0, 1.0)
        color = (
            base_rgb * (0.78 + 0.34 * hilite)[..., None] * ao[..., None]
            + (hilite ** 2)[..., None] * np.array([18.0, 11.0, 7.0], dtype=np.float32)
        )
        # Matte-satin natural dry human hair roughness (no plastic/clay sheen!)
        rough = np.clip(0.72 - 0.10 * hilite + 0.05 * med, 0.58, 0.84)
        metallic[:] = 0.01
        n_strength = 1.65

    elif tile == 9:
        # Deep teal-cyan aerospace optical sensor glass
        height = 0.5 + 0.012 * macro
        ao[:] = 1.0
        color = base_rgb * (0.96 + 0.08 * macro)[..., None]
        rough = np.clip(0.10 + 0.03 * np.abs(macro), 0.06, 0.16)
        metallic[:] = 0.18
        n_strength = 0.35

    else:  # tile == 10
        # Cool stone-grey reinforced aerospace knee/panel canvas & piping
        weave = np.sin(2.0 * pi * u * 52.0) * np.cos(2.0 * pi * v * 52.0)
        height = 0.5 + 0.08 * macro + 0.055 * weave + 0.02 * fine
        ao = np.clip(0.95 + 0.05 * macro + 0.03 * weave, 0.78, 1.0)
        tone = 0.98 + 0.05 * macro + 0.025 * weave + 0.015 * fine
        color = base_rgb * tone[..., None] * ao[..., None]
        rough = np.clip(0.66 + 0.07 * med - 0.03 * weave, 0.52, 0.80)
        metallic[:] = 0.06
        n_strength = 1.55

    albedo = np.clip(color, 0.0, 255.0)
    normal = _height_to_normal(height, strength=n_strength)
    orm = np.clip(np.dstack((ao, rough, metallic)) * 255.0 + 0.5, 0.0, 255.0)
    return albedo, normal, orm


def build(folder):
    rng = np.random.default_rng(1010)
    v, u = (np.mgrid[:SIZE, :SIZE] + 0.5) / SIZE
    u = u.astype(np.float32)
    v = v.astype(np.float32)

    codes = leo.PALETTE.split() + [leo.TILE_OVERRIDES[i] for i in range(5, 12)]
    colors = [np.array(list(bytes.fromhex(code)), dtype=np.float32) for code in codes]

    neutral, speaking, p_normal, p_orm = _portrait(u, v, colors[3], rng)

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
            a, nrm, orm = _build_material_tile(idx, colors[idx], u, v, rng)
            a_tiles.append(a)
            n_tiles.append(nrm)
            o_tiles.append(orm)

    def _pack_atlas(tiles):
        arr = np.vstack([np.hstack(tiles[i:i + 4]) for i in (8, 4, 0)])
        return Image.fromarray(np.clip(arr, 0.0, 255.0).astype(np.uint8), mode="RGB")

    out_dir = Path(folder)
    out_dir.mkdir(exist_ok=True, parents=True)

    albedo_img = _pack_atlas(a_tiles)
    normal_img = _pack_atlas(n_tiles)
    orm_img = _pack_atlas(o_tiles)

    albedo_img.save(out_dir / "v10_albedo.png", optimize=True)
    albedo_img.save(out_dir / "leo_dye.png", optimize=True)
    normal_img.save(out_dir / "v10_normal.png", optimize=True)
    orm_img.save(out_dir / "v10_orm.png", optimize=True)
    print(f"LEO_PBR_BUILT 2048x1536 -> {out_dir / 'v10_albedo.png'}, v10_normal.png, v10_orm.png")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent / "textures")
    build(target)

