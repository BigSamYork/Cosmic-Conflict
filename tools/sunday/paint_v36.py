"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #36 Acolyte Zephyr.

Team 2 — Forge Meridian Wave 7 Masterpiece Rebuild (Priya Nair)
"Each vial holds a different colour of morning sky."

Blends all 4 seamless Nano Banana Pro PBR swatches (`pbr_wool_twill.png`, `pbr_saddle_leather.png`,
`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + raised gold alchemical sigil & collar-ray
embroidery normal relief + planar-projected angular alchemist helm filigree + 4-hue morning-sky
alchemy glass + GIMP 3.2 GEGL look-dev polish into:
    tools/sunday/textures/v36_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v36_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v36_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #36 Acolyte Zephyr ("The Stellar Alchemist"):
    0  : Deep twilight-indigo woven alchemist velvet-wool (pbr_wool_twill.png)
    1  : Seamless gold alchemical ray & astrolabe embroidered velvet brocade (Flap0/1, cuffs, cape hem)
    2  : Burnished antique champagne-gold / hammered alchemist brass (pbr_hammered_brass.png)
    3  : Planar-projected angular faceted midnight-violet & burnished-gold alchemical helm faceplate
    4  : Luminous horizon sky-cyan & dawn-amber optical visor slit glow (Pilot light — recessed Gaze)
    5  : Dedicated bespoke heraldic front Sash banner (alchemical planetary circle, meridian spire & reticle)
    6  : Deep matte void-obsidian under-layer (throat cowl, recessed visor cavity, under-trousers, soles)
    7  : Oiled warm espresso-umber saddle leather (pbr_saddle_leather.png — belt, vial bandolier, straps)
    8  : High flaring collar & broad mantle radial gold alchemical ray embroidery (pbr_wool_twill + brass)
    9  : 4-quadrant photorealistic morning-sky alchemy glass (Dawn Gold, Sky-Cyan, Rose-Amber, Twilight Violet)
    10 : Deep nocturnal twilight-indigo inner cape/robe/collar lining (pbr_wool_twill.png + subtle starlight)
    11 : Dark brushed violet-titanium alloy (pbr_brushed_titanium.png — helm facets, clasps, boot armor)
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


def _smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _load_nano_pbr(filename):
    """Load a 512x512 seamless Nano Banana Pro PBR swatch -> (rgb, norm_lum, highpass)."""
    p = NANO_DIR / filename
    if not p.is_file():
        return None, None, None
    im = Image.open(p).convert("RGB")
    if im.size != (TILE, TILE):
        im = im.resize((TILE, TILE), Image.Resampling.LANCZOS)
    rgb = np.asarray(im, dtype=np.float64) / 255.0
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mean_l = max(float(lum.mean()), 1e-4)
    norm_lum = lum / mean_l
    pad = 48
    padded = np.pad(lum.astype(np.float32), pad, mode="wrap")
    blur = cv2.GaussianBlur(padded, (21, 21), 5.0)[pad:-pad, pad:-pad].astype(np.float64)
    hp = (lum - blur) / (float(np.std(lum - blur)) + 1e-6)
    return rgb, norm_lum, hp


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


def _height_to_normal(height, strength=2.8):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_indigo_velvet_tile(seed, base_hex="312c4b", sheen_hex="47406a", rough_base=0.80, dust_stars=False):
    """Deep twilight-indigo alchemist wool-velvet blended with Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 96.0 + v * 32.0)) * 0.55 + np.sin(2.0 * pi * (v * 96.0 - u * 32.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 124.0) * np.cos(2.0 * pi * v * 124.0)
    drape = 0.58 * macro + 0.30 * med

    height = 0.5 + 0.09 * twill + 0.06 * warp + 0.06 * drape + 0.02 * fine
    ao = np.clip(0.95 + 0.045 * drape + 0.02 * twill - 0.04 * np.clip(-macro, 0.0, 1.0), 0.76, 1.0)
    tone = 0.99 + 0.06 * drape + 0.028 * twill + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(sheen_hex)
    sheen_m = np.clip(0.35 * (drape + 0.42), 0.0, 0.46)
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None], 0.0, 1.0)
    rough = np.clip(rough_base - 0.07 * sheen_m + 0.045 * med - 0.02 * twill + 0.02 * fine, 0.64, 0.95)
    metal = np.full((n, n), 0.015, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.60 + 0.40 * twill_lum, 0.70, 1.30)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.85 + 0.15 * twill_lum, 0.74, 1.02), 0.72, 1.0)
        rough = np.clip(rough - 0.028 * twill_hp, 0.64, 0.95)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.16 * twill_hp + 0.09 * (twill_lum - 1.0), 0.0, 1.0)

    if dust_stars:
        star_c = _hex("c4d2f8")
        gold_c = _hex("d8be88")
        for k in range(110):
            sx = int(rng.integers(10, n - 10))
            sy = int(rng.integers(10, n - 10))
            sr = float(rng.uniform(0.7, 1.5))
            br = float(rng.uniform(0.22, 0.68))
            spot = np.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2.0 * sr * sr)) * br
            col = gold_c if (k % 3 == 0) else star_c
            albedo = np.clip(albedo * (1.0 - 0.55 * spot[..., None]) + col * (0.75 * spot[..., None]), 0.0, 1.0)
            rough = np.clip(rough - 0.22 * spot, 0.38, 0.95)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _apply_gold_embroidery(albedo, orm, emb, base_hp=None, strength=3.5):
    """Overlay crisp raised burnished-gold thread embroidery with ambient halo & raised normal relief."""
    emb = np.clip(emb, 0.0, 1.0)
    emb_soft = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.65).astype(np.float64)

    gold_mid = _hex("c3a56f")
    gold_hi = _hex("e5cd98")
    thread_col = gold_mid * (1.0 - 0.38 * emb_soft[..., None]) + gold_hi * (0.38 * emb_soft[..., None])

    halo = np.clip(cv2.GaussianBlur(emb.astype(np.float32), (9, 9), 2.2).astype(np.float64) - emb_soft, 0.0, 1.0)
    albedo = albedo * (1.0 - 0.24 * halo[..., None])
    albedo = np.clip(albedo * (1.0 - 0.86 * emb_soft[..., None]) + thread_col * (0.86 * emb_soft[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.14 * halo + 0.07 * emb_soft), 0.66, 1.0)
    rough = np.clip(orm[..., 1] * (1.0 - 0.58 * emb_soft) + 0.30 * emb_soft, 0.24, 0.94)
    metal = np.clip(orm[..., 2] + 0.74 * emb_soft, 0.015, 0.80)

    h_base = 0.5 + (0.14 * base_hp if base_hp is not None else 0.0)
    height = h_base + 0.30 * emb_soft - 0.05 * halo
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=strength)


def _make_alchemist_brocade_tile(seed, base_hex="332d4e"):
    """Seamless deep twilight-indigo alchemist embroidered velvet brocade (Tile 1) for Flap0/1,
    tailored vambrace cuffs, shoulder chevron caps, and cape lower hem band.
    Features delicate gold astrolabe lines, triangular alchemical sigil motifs, and double hem borders!
    """
    albedo, orm, _ = _make_indigo_velvet_tile(seed, base_hex=base_hex, sheen_hex="4a4270", rough_base=0.78)
    n = TILE
    emb = np.zeros((n, n), dtype=np.float64)

    # Fine vertical alchemical meridian seams + geometric triangular rune corner accents (faithful to 36.jpg!)
    for ux in (0.045, 0.075, 0.925, 0.955):
        xi = round(ux * n)
        cv2.line(emb, (xi, 0), (xi, n - 1), 0.88 if ux in (0.045, 0.955) else 0.52, thickness=3, lineType=cv2.LINE_AA)

    # Lower ornamental border frame (PNG bottom v_png = 0.86..0.96 -> Blender hem v = 0.04..0.14)
    for vy, val, th in ((0.88, 0.62, 2), (0.935, 0.94, 4)):
        yi = round(vy * n)
        cv2.line(emb, (0, yi), (n - 1, yi), val, thickness=th, lineType=cv2.LINE_AA)

    # Delicate alchemical triangular prism & celestial sigil linework (aspect-compensated for Flap UV width!)
    for cx_f, cy_f, sx, sy in ((0.28, 0.74, 0.16, 0.10), (0.72, 0.74, 0.16, 0.10), (0.50, 0.34, 0.15, 0.09)):
        cx_i, cy_i = round(cx_f * n), round(cy_f * n)
        rx_i, ry_i = round(sx * n), round(sy * n)
        tri = np.array([[cx_i, cy_i - ry_i], [cx_i + rx_i, cy_i + ry_i], [cx_i - rx_i, cy_i + ry_i]], dtype=np.int32)
        cv2.polylines(emb, [tri], True, 0.74, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(emb, (cx_i, cy_i - round(ry_i * 1.45)), (cx_i, cy_i + round(ry_i * 1.25)), 0.60, thickness=2, lineType=cv2.LINE_AA)
        cv2.ellipse(emb, (cx_i, cy_i + round(ry_i * 0.28)), (round(rx_i * 0.48), round(ry_i * 0.36)), 0, 0, 360, 0.68, thickness=2, lineType=cv2.LINE_AA)

    # Fine diagonal gold astrolabe rays radiating through the panel field
    for k in range(6):
        x0 = round((0.12 + k * 0.15) * n)
        cv2.line(emb, (x0, round(0.10 * n)), (x0 + round(0.05 * n), round(0.45 * n)), 0.36, thickness=1, lineType=cv2.LINE_AA)
        cv2.line(emb, (x0 + round(0.04 * n), round(0.52 * n)), (x0 - round(0.03 * n), round(0.84 * n)), 0.36, thickness=1, lineType=cv2.LINE_AA)

    # Tiny gold alchemical star-dots along hem border
    for k in range(16):
        px_i = round((k + 0.5) / 16.0 * n)
        cv2.circle(emb, (px_i, round(0.908 * n)), 3, 0.78, thickness=-1, lineType=cv2.LINE_AA)

    _, _, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    return _apply_gold_embroidery(albedo, orm, emb, base_hp=twill_hp, strength=3.4)


def _make_collar_embroidery_tile(seed):
    """Dedicated high flaring collar & wide V-mantle gold alchemical ray embroidery (Tile 8 — EXACT 36.jpg!).

    Reproduces SourceCrops/36.jpg's iconic radial gold alchemical lines, rune tick marks, and crisp double
    burnished-gold borders framing both the high standing collar and broad V-pointed shoulder mantle!
    Blends pbr_wool_twill.png + pbr_hammered_brass.png metallic gold thread sheen!
    """
    albedo, orm, _ = _make_indigo_velvet_tile(seed, base_hex="342e50", sheen_hex="4d4474", rough_base=0.77)
    n = TILE
    emb = np.zeros((n, n), dtype=np.float64)

    # Double gold border bands at BOTH top (collar top / neck) and bottom (mantle outer V-rim)
    for vy, val, th in ((0.045, 0.96, 5), (0.095, 0.68, 2), (0.905, 0.68, 2), (0.955, 0.96, 5)):
        yi = round(vy * n)
        cv2.line(emb, (0, yi), (n - 1, yi), val, thickness=th, lineType=cv2.LINE_AA)

    # Central horizontal astrolabe divider track
    for vy, val, th in ((0.46, 0.56, 2), (0.54, 0.56, 2)):
        yi = round(vy * n)
        cv2.line(emb, (0, yi), (n - 1, yi), val, thickness=th, lineType=cv2.LINE_AA)

    # 24 crisp radial alchemical meridian rays + alternating shorter rune ticks (EXACT match to 36.jpg!)
    n_rays = 24
    for k in range(n_rays):
        u_c = (k + 0.5) / float(n_rays)
        xi = round(u_c * n)
        if k % 2 == 0:
            # Full-span primary ray with subtle double-chevron tick
            cv2.line(emb, (xi, round(0.11 * n)), (xi, round(0.89 * n)), 0.88, thickness=3, lineType=cv2.LINE_AA)
            cv2.circle(emb, (xi, round(0.50 * n)), 5, 0.90, thickness=2, lineType=cv2.LINE_AA)
            cv2.line(emb, (xi - 6, round(0.28 * n)), (xi + 6, round(0.28 * n)), 0.64, thickness=2, lineType=cv2.LINE_AA)
            cv2.line(emb, (xi - 6, round(0.72 * n)), (xi + 6, round(0.72 * n)), 0.64, thickness=2, lineType=cv2.LINE_AA)
        else:
            # Alternating shorter alchemical graduated rays + star-diamond dots
            cv2.line(emb, (xi, round(0.15 * n)), (xi, round(0.41 * n)), 0.68, thickness=2, lineType=cv2.LINE_AA)
            cv2.line(emb, (xi, round(0.59 * n)), (xi, round(0.85 * n)), 0.68, thickness=2, lineType=cv2.LINE_AA)
            cv2.circle(emb, (xi, round(0.50 * n)), 3, 0.78, thickness=-1, lineType=cv2.LINE_AA)
            cv2.circle(emb, (xi, round(0.24 * n)), 2, 0.74, thickness=-1, lineType=cv2.LINE_AA)
            cv2.circle(emb, (xi, round(0.76 * n)), 2, 0.74, thickness=-1, lineType=cv2.LINE_AA)

    _, _, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    a_out, o_out, n_out = _apply_gold_embroidery(albedo, orm, emb, base_hp=twill_hp, strength=3.7)
    if brass_lum is not None:
        # Infuse subtle hammered-brass shimmer directly onto the gold embroidered threads!
        m_emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.6).astype(np.float64)[..., None]
        b_mod = np.clip(0.82 + 0.24 * brass_lum, 0.80, 1.18)[..., None]
        a_out = np.clip(a_out * (1.0 - m_emb + m_emb * b_mod), 0.0, 1.0)
    return a_out, o_out, n_out


def _make_sash_astrolabe_tile(seed, base_hex="363055"):
    """Dedicated bespoke heraldic front Sash banner (Tile 5 — EXACT match to SourceCrops/36.jpg!).

    PNG top (y=0) = top under belt buckle; PNG bottom (y=511) = pointed chevron hem tip!
    Reproduces 36.jpg's iconic vertical astrolabe meridian axis, upper planetary circle, curved wing
    ribs, lower solar crosshair reticle circle, and bold double-gold framing rails!
    """
    albedo, orm, _ = _make_indigo_velvet_tile(seed, base_hex=base_hex, sheen_hex="4f4678", rough_base=0.77, dust_stars=True)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    grad = 0.93 + 0.12 * np.sin(pi * v) * (0.65 + 0.35 * np.sin(pi * u))
    albedo = np.clip(albedo * grad[..., None], 0.0, 1.0)

    emb = np.zeros((n, n), dtype=np.float64)
    cx = n // 2

    # Crisp double burnished-gold border rails along left & right edges
    for bx, val, th in ((0.048, 0.96, 5), (0.088, 0.66, 2), (0.912, 0.66, 2), (0.952, 0.96, 5)):
        xi = round(bx * n)
        cv2.line(emb, (xi, 0), (xi, n - 1), val, thickness=th, lineType=cv2.LINE_AA)

    # Central vertical astrolabe axis meridian spire
    cv2.line(emb, (cx, round(0.05 * n)), (cx, round(0.95 * n)), 0.92, thickness=3, lineType=cv2.LINE_AA)

    # Upper alchemical diamond-spire spearhead (aspect-compensated for tall narrow 1:4.2 Sash!)
    spear = np.array([
        [cx, round(0.08 * n)], [cx + round(0.11 * n), round(0.13 * n)],
        [cx, round(0.18 * n)], [cx - round(0.11 * n), round(0.13 * n)]
    ], dtype=np.int32)
    cv2.polylines(emb, [spear], True, 0.90, thickness=3, lineType=cv2.LINE_AA)

    # Iconic Upper Alchemical Planetary Circle (balanced crisp circle on narrow front Sash!)
    c1_y = round(0.30 * n)
    c1_rx, c1_ry = round(0.245 * n), round(0.088 * n)
    cv2.ellipse(emb, (cx, c1_y), (c1_rx, c1_ry), 0, 0, 360, 0.98, thickness=5, lineType=cv2.LINE_AA)
    cv2.ellipse(emb, (cx, c1_y), (round(c1_rx * 0.78), round(c1_ry * 0.78)), 0, 0, 360, 0.46, thickness=2, lineType=cv2.LINE_AA)
    cv2.line(emb, (round(cx - c1_rx * 1.24), c1_y), (round(cx + c1_rx * 1.24), c1_y), 0.76, thickness=2, lineType=cv2.LINE_AA)
    cv2.ellipse(emb, (cx, c1_y - c1_ry), (9, 4), 0, 0, 360, 0.96, thickness=-1, lineType=cv2.LINE_AA)
    cv2.ellipse(emb, (cx, c1_y + c1_ry), (9, 4), 0, 0, 360, 0.96, thickness=-1, lineType=cv2.LINE_AA)

    # Sweeping symmetric outer rib-arcs framing middle-to-lower sash cleanly OUTSIDE the lower reticle
    for sgn in (-1, 1):
        pts = np.array([
            [round(cx + sgn * 0.14 * n), round(0.43 * n)],
            [round(cx + sgn * 0.36 * n), round(0.56 * n)],
            [round(cx + sgn * 0.36 * n), round(0.76 * n)],
            [round(cx + sgn * 0.12 * n), round(0.91 * n)],
        ], dtype=np.int32)
        cv2.polylines(emb, [pts], False, 0.80, thickness=3, lineType=cv2.LINE_AA)
        cv2.line(emb, (round(cx + sgn * 0.06 * n), round(0.43 * n)), (round(cx + sgn * 0.28 * n), round(0.53 * n)), 0.56, thickness=2, lineType=cv2.LINE_AA)

    # Lower Solar/Alchemical Reticle Circle with crosshair & cardinal nodes (crisp true circle!)
    c2_y = round(0.66 * n)
    c2_rx, c2_ry = round(0.245 * n), round(0.092 * n)
    cv2.ellipse(emb, (cx, c2_y), (c2_rx, c2_ry), 0, 0, 360, 0.96, thickness=5, lineType=cv2.LINE_AA)
    cv2.ellipse(emb, (cx, c2_y), (round(c2_rx * 0.45), round(c2_ry * 0.45)), 0, 0, 360, 0.74, thickness=2, lineType=cv2.LINE_AA)
    cv2.line(emb, (round(cx - c2_rx * 1.28), c2_y), (round(cx + c2_rx * 1.28), c2_y), 0.84, thickness=2, lineType=cv2.LINE_AA)
    for ang_deg in (45, 135, 225, 315):
        rad = ang_deg * pi / 180.0
        px0 = round(cx + c2_rx * 0.65 * cos(rad))
        py0 = round(c2_y + c2_ry * 0.65 * sin(rad))
        px1 = round(cx + c2_rx * 1.15 * cos(rad))
        py1 = round(c2_y + c2_ry * 1.15 * sin(rad))
        cv2.line(emb, (px0, py0), (px1, py1), 0.66, thickness=2, lineType=cv2.LINE_AA)

    # Pointed bottom chevron V-trim inside the lower Sash tip
    v_tip = np.array([
        [round(0.12 * n), round(0.84 * n)],
        [cx, round(0.96 * n)],
        [round(0.88 * n), round(0.84 * n)],
    ], dtype=np.int32)
    cv2.polylines(emb, [v_tip], False, 0.92, thickness=4, lineType=cv2.LINE_AA)

    _, _, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    return _apply_gold_embroidery(albedo, orm, emb, base_hp=twill_hp, strength=3.6)


def _make_hammered_brass_tile(seed, base_hex="bfa26e", patina_hex="4a3c29", rough_base=0.31, metal_val=0.89):
    """Warm champagne-gold / hammered alchemist brass blended with Nano Banana pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 36))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    brush = np.sin(2.0 * pi * (v * 60.0 + 0.05 * macro)) * 0.22 + np.cos(2.0 * pi * u * 30.0) * 0.10

    c_base = _hex(base_hex)
    c_pat = _hex(patina_hex)
    patina = np.clip(-0.42 * macro + 0.24 * med, 0.0, 0.34)
    albedo = c_base * (1.0 - patina[..., None]) + c_pat * patina[..., None]
    albedo = np.clip(albedo * (1.0 + 0.06 * macro + 0.03 * med + 0.015 * fine + 0.02 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.14 * patina + 0.03 * macro, 0.72, 1.0)
    rough = np.clip(rough_base + 0.16 * patina + 0.04 * med + 0.02 * fine, 0.20, 0.58)
    metal = np.clip(metal_val - 0.24 * patina, 0.48, 0.95)
    height = 0.5 + 0.05 * macro + 0.04 * med + 0.025 * brush + 0.015 * fine

    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        b_mod = np.clip(0.70 + 0.30 * brass_lum, 0.76, 1.24)
        albedo = np.clip(albedo * b_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * brass_lum, 0.78, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.032 * brass_hp, 0.18, 0.60)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.15 * brass_hp + 0.08 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.7)


def _make_brushed_titanium_tile(seed, base_hex="4a4564"):
    """Dark violet-tinted brushed aerospace titanium blended with Nano Banana pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    brush = np.sin(2.0 * pi * (v * 92.0 + 0.04 * macro)) * 0.32 + np.sin(2.0 * pi * v * 176.0) * 0.14

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.98 + 0.07 * macro + 0.03 * med + 0.025 * brush)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 + 0.04 * macro, 0.78, 1.0)
    rough = np.clip(0.34 + 0.06 * med - 0.03 * brush, 0.20, 0.54)
    metal = np.full((n, n), 0.80, dtype=np.float64)
    height = 0.5 + 0.06 * macro + 0.03 * brush + 0.03 * med

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        t_mod = np.clip(0.68 + 0.32 * ti_lum, 0.74, 1.24)
        albedo = np.clip(albedo * t_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * ti_lum, 0.76, 1.02), 0.74, 1.0)
        rough = np.clip(rough - 0.038 * ti_hp, 0.18, 0.56)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.15 * ti_hp + 0.08 * (ti_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_helm_faceplate_tile(seed):
    """Planar-projected angular faceted midnight-violet & burnished-gold alchemical helm faceplate (Tile 3).

    Aligned sub-millimeter with voyager_c36.py frontal planar UV projection (`px = -0.5..+0.5`,
    `py = -0.5` crown .. `+0.5` chin, `uv_span = 0.30`):
      - Sleek brushed midnight-violet titanium armor facets (pbr_brushed_titanium.png)
      - Recessed dark-obsidian sleek V-chevron optical visor slit channel at brow (`py ~ -0.04`)
      - Iconic SourceCrops/36.jpg symmetrical burnished-gold filigree inlay sweeping from the
        forehead crest bezel down across the brow, temples, angular cheek plates, and fluted chin!
    """
    albedo, orm, _ = _make_brushed_titanium_tile(seed, base_hex="393452")
    n = TILE
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5  # -0.5 left .. +0.5 right
    py = (yy + 0.5) / float(n) - 0.5  # -0.5 crown .. +0.5 chin
    ax = np.abs(px)

    # Subtle faceted metallic armor plate shading (brighter center brow/nose bridge plane, deeper cheek bevels)
    center_plane = 1.0 - _smoothstep(0.11, 0.24, ax)
    facet_shade = 0.90 + 0.16 * center_plane + 0.06 * np.clip(-py, -0.3, 0.3)
    albedo = np.clip(albedo * facet_shade[..., None], 0.0, 1.0)

    # 1. Recessed dark-obsidian angular V-chevron optical visor slit channel (py ~ -0.04..+0.02, ax ~ 0.05..0.24)
    # V-angled sleek alchemist visor slit dipping subtly inward toward the nose bridge gem!
    visor_y = -0.032 - 0.18 * np.clip(ax - 0.04, 0.0, 0.24)
    visor_mask = (
        (1.0 - _smoothstep(0.016, 0.032, np.abs(py - visor_y)))
        * _smoothstep(0.035, 0.065, ax)
        * (1.0 - _smoothstep(0.22, 0.27, ax))
    )
    obsidian = _hex("0c0a16")
    albedo = albedo * (1.0 - 0.94 * visor_mask[..., None]) + obsidian * (0.94 * visor_mask[..., None])

    # 2. Crisp Burnished-Gold Geometric Filigree Inlay (EXACT SourceCrops/36.jpg helm linework!)
    filigree = np.zeros((n, n), dtype=np.float64)
    cx = n // 2

    def _pt(u_rel, v_rel):
        return (round((0.5 + u_rel) * n), round((0.5 + v_rel) * n))

    # Central vertical sagittal ridge & chin filigree axis
    cv2.line(filigree, _pt(0.0, -0.46), _pt(0.0, -0.34), 0.94, thickness=4, lineType=cv2.LINE_AA)
    cv2.line(filigree, _pt(0.0, -0.08), _pt(0.0, 0.44), 0.88, thickness=3, lineType=cv2.LINE_AA)

    # Forehead crest oval/diamond medallion frame (py = -0.285 — crisp bezel seat for 3D gem!)
    cv2.ellipse(filigree, _pt(0.0, -0.285), (round(0.092 * n), round(0.106 * n)), 0, 0, 360, 0.96, thickness=4, lineType=cv2.LINE_AA)

    # Nose-bridge diamond bezel frame (py = -0.105)
    nd = np.array([_pt(0.0, -0.155), _pt(0.048, -0.105), _pt(0.0, -0.055), _pt(-0.048, -0.105)], dtype=np.int32)
    cv2.polylines(filigree, [nd], True, 0.94, thickness=3, lineType=cv2.LINE_AA)

    # Symmetrical swept gold arabesques around temples, visor rim, cheeks, and tapered chin!
    # Carefully aligned to reinforce (never double-ghost!) the 3D sculpted gold helm ribs!
    for sgn in (-1, 1):
        # Swept brow-visor upper gold arch tracing the sculpted angular brow
        brow_u = np.array([
            _pt(sgn * 0.04, -0.10), _pt(sgn * 0.14, -0.13), _pt(sgn * 0.25, -0.16), _pt(sgn * 0.33, -0.11)
        ], dtype=np.int32)
        cv2.polylines(filigree, [brow_u], False, 0.92, thickness=3, lineType=cv2.LINE_AA)

        # Delicate inner cheek geometric filigree chevron + subtle fluted vertical chin line (EXACT 36.jpg!)
        flute_c = np.array([
            _pt(sgn * 0.075, 0.04), _pt(sgn * 0.115, 0.18), _pt(sgn * 0.065, 0.38)
        ], dtype=np.int32)
        cv2.polylines(filigree, [flute_c], False, 0.86, thickness=3, lineType=cv2.LINE_AA)

        # Fine orbital lower-visor gold pinstripe framing the recessed optical slit
        sub_v = np.array([
            _pt(sgn * 0.05, 0.005), _pt(sgn * 0.14, 0.015), _pt(sgn * 0.22, -0.025)
        ], dtype=np.int32)
        cv2.polylines(filigree, [sub_v], False, 0.88, thickness=3, lineType=cv2.LINE_AA)

    fil_soft = cv2.GaussianBlur(filigree.astype(np.float32), (3, 3), 0.6).astype(np.float64)
    fil_halo = np.clip(cv2.GaussianBlur(filigree.astype(np.float32), (9, 9), 2.0).astype(np.float64) - fil_soft, 0.0, 1.0)

    gold_mid = _hex("c5a770")
    gold_hi = _hex("ebd4a0")
    gold_col = gold_mid * (1.0 - 0.35 * fil_soft[..., None]) + gold_hi * (0.35 * fil_soft[..., None])
    _, brass_lum, _ = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        gold_col = np.clip(gold_col * np.clip(0.84 + 0.18 * brass_lum, 0.82, 1.16)[..., None], 0.0, 1.0)

    albedo = albedo * (1.0 - 0.32 * fil_halo[..., None])
    albedo = np.clip(albedo * (1.0 - 0.92 * fil_soft[..., None]) + gold_col * (0.92 * fil_soft[..., None]), 0.0, 1.0)

    ao = np.clip(orm[..., 0] * (1.0 - 0.22 * fil_halo - 0.72 * visor_mask + 0.08 * fil_soft), 0.18, 1.0)
    # Satin-refined brushed violet-steel finish (silky smooth armor facets, razor-crisp gold inlay!)
    rough = np.clip(orm[..., 1] * (1.0 - 0.45 * fil_soft) + 0.22 * fil_soft + 0.52 * visor_mask, 0.22, 0.92)
    metal = np.clip(orm[..., 2] * (1.0 - 0.85 * visor_mask) + 0.16 * fil_soft, 0.04, 0.95)

    _, _, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    # Refined fine-brushed micro-relief on base faceplate (zero heavy pebbling!) + crisp high-relief gold inlay!
    h_base = 0.5 + (0.025 * ti_hp if ti_hp is not None else 0.0)
    height = h_base + 0.26 * fil_soft - 0.08 * fil_halo - 0.44 * visor_mask
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_sky_optic_glow_tile(seed):
    """Luminous horizon sky-cyan & subtle dawn-amber optical glow (Tile 4, Pilot light) for recessed Gaze visor."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt((u * 0.75) ** 2 + (v * 1.45) ** 2)

    core = np.exp(-(r / 0.24) ** 2)
    falloff = 1.0 - _smoothstep(0.10, 0.52, r)
    rim = _hex("4890d8")
    sky = _hex("88d6ff")
    dawn_core = _hex("fff4dc")  # subtle warm dawn-amber inner filament highlight!
    col = rim * (1.0 - falloff[..., None]) + sky * falloff[..., None]
    col = col + (dawn_core - col) * (0.58 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.06)))
    return albedo, orm, _height_to_normal(0.5 + 0.10 * core, strength=1.2)


def _make_saddle_leather_tile(seed, base_hex="4d3428"):
    """Rich oiled espresso-umber saddle leather blended with Nano Banana pbr_saddle_leather.png (Tile 7)."""
    rng = np.random.default_rng(seed)
    n = TILE
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (12, 24, 40))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    c0 = _hex(base_hex)
    albedo = np.clip(c0 * (0.98 + 0.08 * macro + 0.04 * med + 0.02 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.94 + 0.05 * macro, 0.76, 1.0)
    rough = np.clip(0.54 + 0.08 * med + 0.03 * fine, 0.36, 0.74)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.5 + 0.06 * macro + 0.04 * med + 0.02 * fine

    _, lth_lum, lth_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if lth_lum is not None:
        l_mod = np.clip(0.60 + 0.40 * lth_lum, 0.68, 1.30)
        albedo = np.clip(albedo * l_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * lth_lum, 0.74, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.042 * lth_hp, 0.32, 0.76)
        height = 0.36 * height + 0.64 * np.clip(0.5 + 0.17 * lth_hp + 0.10 * (lth_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_morning_sky_glass_tile(seed):
    """4-quadrant photorealistic morning-sky alchemy vial glass & crystal tile (Tile 9)!

    Quadrant mapping (PNG coords -> Blender UV):
      Top-left     (y<256, x<256 -> UV u in [0.06, 0.44], v in [0.56, 0.94]) : Rose-Amber Dawn
      Top-right    (y<256, x>=256 -> UV u in [0.56, 0.94], v in [0.56, 0.94]): Twilight Violet
      Bottom-left  (y>=256, x<256 -> UV u in [0.06, 0.44], v in [0.06, 0.44]): Dawn Gold
      Bottom-right (y>=256, x>=256 -> UV u in [0.56, 0.94], v in [0.06, 0.44]): Horizon Sky-Cyan (vials + gems!)
    """
    n = TILE
    half = n // 2
    albedo = np.zeros((n, n, 3), dtype=np.float64)
    ao = np.ones((n, n), dtype=np.float64)
    rough = np.full((n, n), 0.10, dtype=np.float64)
    metal = np.full((n, n), 0.18, dtype=np.float64)
    height = np.full((n, n), 0.50, dtype=np.float64)

    # (row_idx, col_idx, deep_hex, mid_hex, glow_hex, top_hex) — richer jewel-luminous morning-sky hues!
    quads = [
        (0, 0, "8e302c", "f27c5a", "ffe4c2", "ff9e7d"),  # Top-left: Rose-Amber Dawn
        (0, 1, "3c2485", "9a6cf5", "ecddff", "bc96ff"),  # Top-right: Twilight Violet
        (1, 0, "8a5912", "f0ba46", "fff7c4", "ffd878"),  # Bottom-left: Dawn Gold
        (1, 1, "1e5a9e", "4eb8ff", "e2f8ff", "80d2ff"),  # Bottom-right: Horizon Sky-Cyan
    ]

    yy, xx = np.mgrid[0:half, 0:half]
    u = (xx + 0.5) / float(half) - 0.5
    v = (yy + 0.5) / float(half) - 0.5  # -0.5 top of vial .. +0.5 bottom of vial
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    for qr, qc, c_deep, c_mid, c_glow, c_top in quads:
        deep = _hex(c_deep)
        mid = _hex(c_mid)
        glow = _hex(c_glow)
        top = _hex(c_top)

        # Rich morning-sky alchemy gradient inside glass + luminous liquid core & glass specular rim!
        core = np.exp(-((u / 0.24) ** 2 + ((v - 0.04) / 0.22) ** 2))
        vert = _smoothstep(-0.42, 0.38, v)  # richer depth toward bottom, bright horizon glow mid-upper
        facet = 0.5 + 0.5 * np.cos(8.0 * ang + 0.3) * 0.28
        meniscus = np.exp(-((v + 0.22) / 0.055) ** 2) * (1.0 - _smoothstep(0.20, 0.44, np.abs(u)))

        col = top * (1.0 - vert[..., None]) + mid * vert[..., None]
        col = col * (0.72 + 0.28 * (1.0 - _smoothstep(0.18, 0.52, r)))[..., None] + deep * (0.28 * _smoothstep(0.22, 0.52, r))[..., None]
        col = col + (glow - col) * np.clip(0.68 * core + 0.34 * meniscus + 0.14 * facet, 0.0, 0.94)[..., None]

        y0, y1 = qr * half, (qr + 1) * half
        x0, x1 = qc * half, (qc + 1) * half
        albedo[y0:y1, x0:x1] = np.clip(col, 0.0, 1.0)
        ao[y0:y1, x0:x1] = np.clip(0.92 + 0.08 * core, 0.85, 1.0)
        rough[y0:y1, x0:x1] = np.clip(0.08 + 0.05 * (1.0 - facet) - 0.02 * meniscus, 0.05, 0.16)
        metal[y0:y1, x0:x1] = np.clip(0.16 + 0.10 * core, 0.12, 0.30)
        height[y0:y1, x0:x1] = 0.5 + 0.18 * core + 0.08 * meniscus + 0.05 * facet

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.2)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev polish (single-threaded CPU GEGL + strict pixel integrity check)."""
    if not GIMP_CONSOLE.is_file():
        return False
    orig = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.int16)
    tmp_out = path_albedo.with_name("v36_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.008 0.026) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    import os
    env = os.environ.copy()
    env["GEGL_USE_OPENCL"] = "no"
    env["GEGL_THREADS"] = "1"
    for _attempt in range(2):
        try:
            res = subprocess.run(
                [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
                capture_output=True, text=True, timeout=150, env=env
            )
            if res.returncode == 0 and tmp_out.is_file():
                im = Image.open(tmp_out).convert("RGB")
                if im.size == (TILE * 4, TILE * 3):
                    cand = np.asarray(im, dtype=np.int16)
                    im.close()
                    max_delta = int(np.abs(cand - orig).max())
                    if max_delta <= 32:
                        shutil.move(str(tmp_out), str(path_albedo))
                        return True
                    tmp_out.unlink(missing_ok=True)
                else:
                    im.close()
                    tmp_out.unlink(missing_ok=True)
        except Exception:
            tmp_out.unlink(missing_ok=True)
    return False


def build_atlas():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tiles_a = [None] * 12
    tiles_o = [None] * 12
    tiles_n = [None] * 12

    # Bottom row (0..3) — Twilight-indigo alchemist velvet, embroidered brocade, hammered brass, helm faceplate!
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_indigo_velvet_tile(3600, "312c4b", "47406a", rough_base=0.80, dust_stars=False)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_alchemist_brocade_tile(3601, "332d4e")
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_hammered_brass_tile(3602, "bfa26e", "4a3c29", rough_base=0.31, metal_val=0.89)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_helm_faceplate_tile(3603)

    # Middle row (4..7) — Sky-cyan optical glow, bespoke astrolabe Sash banner, void shadow, saddle leather!
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_sky_optic_glow_tile(3604)
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_sash_astrolabe_tile(3605, "363055")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_indigo_velvet_tile(3606, "151324", "201d36", rough_base=0.90, dust_stars=False)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_saddle_leather_tile(3607, "4d3428")

    # Top row (8..11) — High collar & mantle radial gold rays, 4-hue morning-sky glass, twilight lining, violet titanium!
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_collar_embroidery_tile(3608)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_morning_sky_glass_tile(3609)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_indigo_velvet_tile(3610, "1c1932", "2a2549", rough_base=0.85, dust_stars=True)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_brushed_titanium_tile(3611, "4a4564")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v36_albedo.png")
    p_normal = _save(tiles_n, "v36_normal.png")
    p_orm = _save(tiles_o, "v36_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V36 ACOLYTE ZEPHYR PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
