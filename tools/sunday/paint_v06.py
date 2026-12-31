"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #06 Mara Dun.

Team 1 — Atelier Solaris (Elena Vance)
Sources genuine Nano Banana Pro seamless PBR tiles & portrait:
    tools/sunday/textures/nano_banana/v06_face.png
    tools/sunday/textures/nano_banana/pbr_wool_twill.png
    tools/sunday/textures/nano_banana/pbr_saddle_leather.png
    tools/sunday/textures/nano_banana/pbr_brushed_titanium.png
    tools/sunday/textures/nano_banana/pbr_hammered_brass.png

Generates 2048x1536 PBR atlases (4x3 tiles, 512x512 each):
    tools/sunday/textures/v06_albedo.png  (sRGB)
    tools/sunday/textures/v06_normal.png  (OpenGL tangent-space normal map)
    tools/sunday/textures/v06_orm.png     (R=AO, G=Roughness, B=Metallic)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top):    tiles  8 (sun-bleached ivory stitch),  9 (dark satin gunmetal),     10 (burnt-ochre cloth lining), 11 (portrait blinked eyes)
    Row 1 (middle): tiles  4 (outrider teal signal pip),   5 (brushed titanium armor),   6 (charcoal cloth & rubber),   7 (distressed saddle leather)
    Row 2 (bottom): tiles  0 (golden-ochre woven hood),    1 (sand-cream desert tunic),  2 (hammered desert brass),     3 (portrait open eyes)

Exact outrider_eyes.gdshader registration (Tiles 3 & 11, arborist=false for id=6):
    p = (UV - vec2(0.875, 0.833333)) * vec2(4.0, 3.0)  -> p in [-0.5, 0.5]^2 (px right, py down)
    Eyes center:  |px| = 0.1394, py = -0.0212
    Tile 3 pixel: L=(184.627, 245.146), R=(327.373, 245.146)
"""
from math import pi
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TILE = 512
TEX_DIR = Path(__file__).resolve().parent / "textures"
NANO_DIR = TEX_DIR / "nano_banana"
NANO_FACE = NANO_DIR / "v06_face.png"


def _hex(code):
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _load_swatch(name):
    path = NANO_DIR / name
    im = Image.open(path).convert("RGB")
    if im.size != (TILE, TILE):
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
    return np.asarray(im, dtype=np.float64) / 255.0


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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def _make_twill_cloth_tile(twill_rgb, seed, base_hex, shadow_hex, rough_base=0.86, dust_strength=0.14, norm_strength=2.2, contrast=0.72, tile_repeat=2):
    """Recolor Nano Banana pbr_wool_twill.png with fine woven cloth micro-weave, AO & normal relief."""
    rng = np.random.default_rng(seed)
    n = TILE
    if tile_repeat > 1:
        sub = cv2.resize(twill_rgb, (n // tile_repeat, n // tile_repeat), interpolation=cv2.INTER_AREA)
        twill_src = np.tile(sub, (tile_repeat, tile_repeat, 1))
    else:
        twill_src = twill_rgb
    lum = _luma(twill_src)
    mean_l = float(np.mean(lum))
    # Separate crisp micro-weave from soft macro mottling
    blur = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 7.0).astype(np.float64)
    detail = (lum - blur) / (np.std(lum - blur) + 1e-6)
    macro_src = (blur - mean_l) / (np.std(blur) + 1e-6)
    macro_syn = _tile_noise(rng, n, (2, 4, 6))

    c_base = _hex(base_hex)
    c_sh = _hex(shadow_hex)
    blend = np.clip(0.50 + 0.16 * macro_src + 0.24 * macro_syn, 0.0, 1.0)
    mixed = c_sh * (1.0 - blend[..., None]) + c_base * blend[..., None]

    # Subtle woven twill shading + warm desert sand dust in low threads
    weave_tone = 1.0 + 0.085 * contrast * np.clip(detail, -2.5, 2.5) + 0.055 * macro_syn
    dust = np.clip(-0.35 * macro_syn + 0.15 * np.clip(-detail, 0.0, 2.0), 0.0, 0.45) * dust_strength
    ao = np.clip(0.96 + 0.032 * np.clip(detail, -2.0, 2.0) + 0.032 * macro_syn, 0.80, 1.0)

    albedo = np.clip(
        mixed * weave_tone[..., None] * ao[..., None]
        + dust[..., None] * np.array([0.14, 0.115, 0.080]),
        0.0, 1.0,
    )
    height = 0.50 + 0.095 * np.clip(detail, -2.5, 2.5) + 0.045 * macro_src + 0.04 * macro_syn
    rough = np.clip(rough_base - 0.04 * np.clip(detail, -2.0, 2.0) + 0.04 * macro_syn, 0.74, 0.96)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=norm_strength)


def _make_leather_tile(leather_rgb, seed, tint_hex="784d2f"):
    """Enhance Nano Banana pbr_saddle_leather.png into warm sun-worn outrider saddle leather."""
    rng = np.random.default_rng(seed)
    n = TILE
    lum = _luma(leather_rgb)
    mean_l = float(np.mean(lum))
    blur = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 14.0).astype(np.float64)
    hi = (lum - blur) / (np.std(lum - blur) + 1e-6)
    macro = (blur - mean_l) / (np.std(blur) + 1e-6)
    syn = _tile_noise(rng, n, (2, 4))

    # Preserve genuine leather hue & crease depth while lifting slightly to warm chestnut-saddle
    tint = _hex(tint_hex)
    src_mean = np.mean(leather_rgb, axis=(0, 1))
    ratio = tint / np.maximum(src_mean, 0.05)
    # Mix 60% ratio-matched photo + 40% luminance-shaded tint for rich realistic saddle tone
    recolored = np.clip(leather_rgb * ratio[None, None, :], 0.0, 1.0)
    burnish = np.clip(0.28 + 0.25 * macro + 0.18 * syn, 0.0, 0.55)
    albedo = np.clip(
        recolored * (0.94 + 0.06 * syn)[..., None]
        + burnish[..., None] * np.array([0.055, 0.036, 0.016]),
        0.0, 1.0,
    )

    crease = np.clip(-macro * 0.55 - hi * 0.25, 0.0, 1.0)
    ao = np.clip(0.96 - 0.22 * crease, 0.64, 1.0)
    rough = np.clip(0.58 - 0.16 * burnish + 0.16 * crease - 0.03 * np.clip(hi, -2.0, 2.0), 0.34, 0.86)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.50 + 0.13 * np.clip(hi, -2.5, 2.5) + 0.11 * np.clip(macro, -2.0, 2.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_titanium_tile(ti_rgb, seed, tint_hex="919592", metallic_val=0.80, rough_base=0.38, dark_mode=False):
    """Enhance Nano Banana pbr_brushed_titanium.png into weathered desert armor or dark satin gunmetal."""
    rng = np.random.default_rng(seed)
    n = TILE
    # Trim 4% edge margin via zoom so no dark photo border wraps across UV seams
    pad = int(n * 0.04)
    crop = cv2.resize(ti_rgb[pad:n - pad, pad:n - pad], (n, n), interpolation=cv2.INTER_LANCZOS4)
    lum = _luma(crop)
    # Remove low-frequency lighting vignette from photo while keeping brushed grain & scratches
    vignette = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 56.0).astype(np.float64)
    flat_lum = lum - vignette + float(np.mean(lum))
    blur = cv2.GaussianBlur(flat_lum.astype(np.float32), (0, 0), 10.0).astype(np.float64)
    scratches = (flat_lum - blur) / (np.std(flat_lum - blur) + 1e-6)
    macro = (blur - float(np.mean(blur))) / (np.std(blur) + 1e-6)
    syn = _tile_noise(rng, n, (2, 4, 8))

    tint = _hex(tint_hex)
    tone = 1.0 + 0.13 * np.clip(scratches, -2.5, 3.0) + 0.07 * np.clip(macro, -2.0, 2.0) + 0.04 * syn
    bright_scratch = np.clip(scratches - 0.7, 0.0, 2.2) * (0.055 if dark_mode else 0.085)
    dust = np.clip(-macro * 0.45 + 0.20 * syn, 0.0, 0.5) * (0.04 if dark_mode else 0.08)

    ao = np.clip(0.95 + 0.04 * np.clip(macro, -2.0, 2.0) - 0.04 * np.clip(-scratches, 0.0, 2.0), 0.76, 1.0)
    albedo = np.clip(
        tint * tone[..., None] * ao[..., None]
        + bright_scratch[..., None] * np.array([0.85, 0.87, 0.90])
        + dust[..., None] * np.array([0.14, 0.12, 0.085]),
        0.0, 1.0,
    )
    rough = np.clip(rough_base - 0.08 * np.clip(scratches, -1.5, 2.5) + 0.07 * dust * 6.0 + 0.03 * syn, 0.18, 0.68)
    metal = np.clip(metallic_val + 0.07 * np.clip(scratches, -1.5, 2.0) - 0.18 * dust * 4.0, 0.45, 0.94)
    height = 0.50 + 0.11 * np.clip(scratches, -2.5, 2.5) + 0.05 * np.clip(macro, -2.0, 2.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.8)


def _make_brass_tile(brass_rgb, seed, tint_hex="c89448"):
    """Enhance Nano Banana pbr_hammered_brass.png into hammered antique desert brass (flattened lighting)."""
    n = TILE
    lum = _luma(brass_rgb)
    # Flatten photo's baked directional sheen so hammered dimples catch live Godot lights cleanly
    vignette = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 48.0).astype(np.float64)
    flat_lum = lum / np.maximum(vignette, 0.15) * float(np.mean(lum))
    flat_rgb = np.clip(brass_rgb * (flat_lum / np.maximum(lum, 0.05))[..., None], 0.0, 1.0)

    blur = cv2.GaussianBlur(flat_lum.astype(np.float32), (0, 0), 14.0).astype(np.float64)
    dimples = (flat_lum - blur) / (np.std(flat_lum - blur) + 1e-6)
    macro = (blur - float(np.mean(blur))) / (np.std(blur) + 1e-6)

    tint = _hex(tint_hex)
    src_mean = np.mean(flat_rgb, axis=(0, 1))
    ratio = tint / np.maximum(src_mean, 0.05)
    albedo = np.clip(flat_rgb * (0.78 * ratio + 0.22)[None, None, :], 0.0, 1.0)
    patina = np.clip(-dimples * 0.35 - macro * 0.35, 0.0, 1.0)
    ao = np.clip(0.96 - 0.14 * patina, 0.72, 1.0)
    rough = np.clip(0.30 + 0.20 * patina - 0.06 * np.clip(dimples, 0.0, 2.0), 0.16, 0.62)
    metal = np.clip(0.88 - 0.20 * patina, 0.50, 0.96)
    height = 0.50 + 0.14 * np.clip(dimples, -2.5, 2.5) + 0.07 * np.clip(macro, -2.0, 2.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_signal_tile(base_hex="78e6d6"):
    """Subtle desert-outrider status pip glow (used only for tiny chest badge / respirator LED)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
    core = np.exp(-(r / 0.42) ** 2)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.85 + 0.22 * core)[..., None], 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.18), np.full((n, n), 0.05)))
    normal = np.dstack((np.full((n, n), 0.5), np.full((n, n), 0.5), np.ones((n, n))))
    return albedo, orm, normal


def _load_warped_mara_face():
    """Load and similarity-register Nano Banana Pro v06_face.png (1024x1024) onto Tile 3 (512x512).

    Measured exact landmarks in v06_face.png (1024x1024):
      - Left iris center:   (356.6, 462.5) -> Tile 3 (184.627, 245.146)  [px=-0.1394, py=-0.0212]
      - Right iris center:  (663.0, 462.2) -> Tile 3 (327.373, 245.146)  [px=+0.1394, py=-0.0212]
      - Mouth seam center:  (511.9, 789.0) -> preserves natural aspect ratio (scale = 0.46588)
    """
    raw = Image.open(NANO_FACE).convert("RGB")
    src = np.asarray(raw, dtype=np.float32) / 255.0
    h_s, w_s = src.shape[:2]
    sx, sy = w_s / 1024.0, h_s / 1024.0

    # Exact eye centers + natural-aspect third anchor point (vertical midline below eyes)
    lx, ly = 356.6 * sx, 462.5 * sy
    rx, ry = 663.0 * sx, 462.2 * sy
    dx_s = rx - lx
    dy_s = ry - ly
    # Perpendicular downward point at distance = inter-pupillary distance
    mx = 0.5 * (lx + rx) - dy_s
    my = 0.5 * (ly + ry) + dx_s

    dst_l = ((0.5 - 0.1394) * TILE, (0.5 - 0.0212) * TILE)
    dst_r = ((0.5 + 0.1394) * TILE, (0.5 - 0.0212) * TILE)
    ipd_d = dst_r[0] - dst_l[0]
    dst_m = (0.5 * TILE, dst_l[1] + ipd_d)

    src_pts = np.float32([[lx, ly], [rx, ry], [mx, my]])
    dst_pts = np.float32([dst_l, dst_r, dst_m])
    mat = cv2.getAffineTransform(src_pts, dst_pts)
    warped = cv2.warpAffine(
        src, mat, (TILE, TILE),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return np.clip(warped.astype(np.float64), 0.0, 1.0)


def _paint_mara_portrait(blinked=False):
    """Composite Nano Banana Pro v06_face.png cleanly into Tile 3 (open) and Tile 11 (blinked).

    Registered sub-pixel to outrider_eyes.gdshader (arborist=false for id=6):
      - Eyes center: |px| = 0.1394, py = -0.0212
      - Shader multiplies skin by (0.36 + 0.48 * smoothstep(-0.24, -0.022, p.y)) for hood brow shadow,
        so we gently brighten the upper forehead/brow zone so Mara's weathered brows & skin remain
        luminous and legible under her desert hood without washing out!
    """
    n = TILE
    rng = np.random.default_rng(6006)
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5
    py = (yy + 0.5) / float(n) - 0.5
    ax = np.abs(px)

    warped = _load_warped_mara_face()

    # Sample warm sun-weathered skin tone directly from Mara's forehead & cheekbones
    patch_forehead = warped[145:185, 210:302]
    patch_cheek_l = warped[275:335, 145:195]
    patch_cheek_r = warped[275:335, 317:367]
    base_skin = (
        0.34 * patch_forehead.mean(axis=(0, 1))
        + 0.33 * patch_cheek_l.mean(axis=(0, 1))
        + 0.33 * patch_cheek_r.mean(axis=(0, 1))
    )

    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 12.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    backdrop = np.broadcast_to(base_skin, (n, n, 3)).copy()
    backdrop *= (1.0 + 0.008 * mottle + 0.010 * pores)[..., None]

    # Clean anatomical face mask excluding photo background, ears, and outer hair edges
    w_curve = np.where(
        py < -0.04,
        0.312 - 0.18 * np.clip(-0.04 - py, 0.0, 0.32) ** 1.35,
        0.312 - 0.18 * np.clip(py + 0.04, 0.0, 0.42) ** 1.50,
    )
    w_curve = np.maximum(w_curve, 0.175)
    rad_x = ax / w_curve
    rad_top = np.clip((-py - 0.02) / 0.295, 0.0, 2.0)
    rad_bot = np.clip((py - 0.02) / 0.415, 0.0, 2.0)
    rad_y = np.where(py < 0.02, rad_top, rad_bot)
    face_r = np.sqrt(rad_x ** 2 + rad_y ** 2)
    face_mask = 1.0 - _smoothstep(0.76, 0.98, face_r)

    # Exclude dark photo scalp hair at very top/sides so 3D sculpted dark hair bangs sit cleanly
    lum = _luma(warped)
    protect_eyes_brows = 1.0 - _smoothstep(0.095, 0.16, np.sqrt((ax - 0.1394) ** 2 + ((py + 0.042) / 0.85) ** 2))
    dark_hair = _smoothstep(0.34, 0.18, lum) * (1.0 - protect_eyes_brows) * _smoothstep(-0.12, -0.24, py - 0.16 * ax)
    dark_hair = cv2.GaussianBlur(dark_hair.astype(np.float32), (11, 11), 2.8).astype(np.float64)
    face_mask = np.clip(face_mask * (1.0 - np.clip(dark_hair * 1.4, 0.0, 1.0)), 0.0, 1.0)
    face_mask = cv2.GaussianBlur(face_mask.astype(np.float32), (13, 13), 3.0).astype(np.float64)

    img = backdrop * (1.0 - face_mask[..., None]) + warped * face_mask[..., None]

    # Gentle warm lift so complexion stays vibrant and natural under outrider_eyes.gdshader hood shading
    img = np.clip(img * np.array([1.14, 1.10, 1.05]), 0.0, 1.0)

    # Tile 11: Synthesize seamless photo-matched closed eyelids from Mara's own upper-lid skin
    ex = ax - 0.1394
    ey = py + 0.0212
    if blinked:
        lid_patch = np.roll(img, shift=16, axis=0)
        lid_smooth = cv2.GaussianBlur(lid_patch.astype(np.float32), (9, 9), 2.2).astype(np.float64)
        lid_tex = 0.65 * lid_patch + 0.35 * lid_smooth

        u_eye = np.clip(ex / 0.074, -1.0, 1.0)
        in_x = 1.0 - _smoothstep(0.84, 1.06, np.abs(ex) / 0.074)
        lid_up = -0.030 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.68) - 0.004 * u_eye
        lid_lo = +0.024 * np.power(np.maximum(0.0, 1.0 - u_eye * u_eye), 0.72) - 0.004 * u_eye
        cover = in_x * _smoothstep(lid_up - 0.008, lid_up + 0.004, ey) * (1.0 - _smoothstep(lid_lo - 0.005, lid_lo + 0.008, ey))
        cover = cv2.GaussianBlur(cover.astype(np.float32), (7, 7), 1.6).astype(np.float64)
        lid_dome = in_x * np.exp(-((ey + 0.009) / 0.020) ** 2)
        lid_tex = np.clip(lid_tex + 0.022 * lid_dome[..., None] * np.array([1.0, 0.90, 0.80]), 0.0, 1.0)
        img = img * (1.0 - cover[..., None]) + lid_tex * cover[..., None]

        closed_y = 0.0095 - 0.0075 * u_eye * u_eye - 0.003 * u_eye
        lash_w = 0.0038 * (0.78 + 0.42 * _smoothstep(-0.3, 0.7, u_eye)) * (1.0 - 0.45 * _smoothstep(0.72, 1.0, np.abs(u_eye)))
        closed_lash = in_x * np.exp(-((ey - closed_y) / np.maximum(lash_w, 0.0014)) ** 2)
        lash_sh = in_x * np.exp(-((ey - (closed_y + 0.0045)) / 0.0065) ** 2)
        lash_col = np.array([30.0, 19.0, 14.0]) / 255.0
        img *= 1.0 - 0.14 * lash_sh[..., None]
        img = img * (1.0 - 0.85 * closed_lash[..., None]) + lash_col * (0.85 * closed_lash[..., None])

    # Photo-derived skin micro-pore normal map & physically balanced skin ORM
    img_lum = _luma(img)
    blur_lum = cv2.GaussianBlur(img_lum.astype(np.float32), (11, 11), 2.5).astype(np.float64)
    highpass = np.clip((img_lum - blur_lum) * 2.0, -0.18, 0.18)

    socket = np.exp(-((ax - 0.1394) / 0.082) ** 2 - ((py + 0.024) / 0.052) ** 2)
    hi_forehead = np.exp(-(px / 0.14) ** 2 - ((py + 0.16) / 0.08) ** 2)
    skin_height = 0.50 + 0.058 * highpass + 0.020 * pores
    skin_ao = np.clip(0.97 - 0.05 * socket, 0.86, 1.0)
    skin_rough = np.clip(0.52 + 0.045 * pores - 0.05 * hi_forehead, 0.38, 0.68)
    skin_metal = np.full((n, n), 0.01, dtype=np.float64)
    return np.clip(img, 0.0, 1.0), np.dstack((skin_ao, skin_rough, skin_metal)), _height_to_normal(skin_height, strength=1.45)


def build_atlases():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    twill = _load_swatch("pbr_wool_twill.png")
    leather = _load_swatch("pbr_saddle_leather.png")
    titanium = _load_swatch("pbr_brushed_titanium.png")
    brass = _load_swatch("pbr_hammered_brass.png")

    tiles = [None] * 12
    # Row 2 (bottom): 0=golden-ochre woven hood/scarf, 1=sand-cream quilted tunic, 2=hammered brass, 3=face open
    tiles[0] = _make_twill_cloth_tile(twill, 600, "cf9044", "9d6328", rough_base=0.86, dust_strength=0.14, norm_strength=2.1, contrast=0.72, tile_repeat=2)
    tiles[1] = _make_twill_cloth_tile(twill, 601, "cdc1a7", "a3947a", rough_base=0.85, dust_strength=0.12, norm_strength=2.0, contrast=0.66, tile_repeat=2)
    tiles[2] = _make_brass_tile(brass, 602, "cf9c4c")
    tiles[3] = _paint_mara_portrait(blinked=False)

    # Row 1 (middle): 4=outrider teal signal pip, 5=brushed titanium armor, 6=charcoal trousers/rubber, 7=saddle leather
    tiles[4] = _make_signal_tile("72e6d6")
    tiles[5] = _make_titanium_tile(titanium, 605, "969b98", metallic_val=0.80, rough_base=0.38, dark_mode=False)
    tiles[6] = _make_twill_cloth_tile(twill, 606, "363432", "242220", rough_base=0.84, dust_strength=0.06, norm_strength=2.0, contrast=0.58, tile_repeat=2)
    tiles[7] = _make_leather_tile(leather, 607, "794e30")

    # Row 0 (top): 8=ivory stitch/linen trim, 9=dark gunmetal respirator/buckles, 10=burnt-ochre lining/sash, 11=face blinked
    tiles[8] = _make_twill_cloth_tile(twill, 608, "e5d4b0", "c7b389", rough_base=0.84, dust_strength=0.05, norm_strength=1.6, contrast=0.45, tile_repeat=2)
    tiles[9] = _make_titanium_tile(titanium, 609, "42474b", metallic_val=0.84, rough_base=0.34, dark_mode=True)
    tiles[10] = _make_twill_cloth_tile(twill, 610, "9a622d", "6e411b", rough_base=0.88, dust_strength=0.12, norm_strength=2.2, contrast=0.70, tile_repeat=2)
    tiles[11] = _paint_mara_portrait(blinked=True)

    albedo_rows, orm_rows, norm_rows = [], [], []
    for row_start in (8, 4, 0):
        albedo_rows.append(np.hstack([tiles[j][0] for j in range(row_start, row_start + 4)]))
        orm_rows.append(np.hstack([tiles[j][1] for j in range(row_start, row_start + 4)]))
        norm_rows.append(np.hstack([tiles[j][2] for j in range(row_start, row_start + 4)]))

    albedo = np.vstack(albedo_rows)
    orm = np.vstack(orm_rows)
    normal = np.vstack(norm_rows)

    for suffix, arr in (("albedo", albedo), ("orm", orm), ("normal", normal)):
        out = TEX_DIR / f"v06_{suffix}.png"
        Image.fromarray(np.clip(arr * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(out, optimize=True)
        print(f"SAVED {out} ({arr.shape[1]}x{arr.shape[0]})")


if __name__ == "__main__":
    build_atlases()
