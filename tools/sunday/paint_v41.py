"""Reproducible 2048x1536 (512x512 per tile) photorealistic diplomatic PBR atlas for #41 Ambassador Vorax.

Team 2 — Forge Meridian Wave 9 Masterpiece Rebuild (Priya Nair)
"Vorax signs both copies of a treaty while shaking hands with the delegates."

Blends all 4 seamless Nano Banana Pro PBR swatches (`pbr_wool_twill.png`, `pbr_hammered_brass.png`,
`pbr_saddle_leather.png`, `pbr_brushed_titanium.png`) + ornate burnished-gold diplomatic-treaty
embroidery normals, warm alien skin dermal micro-pores & subtle bronze mottling, luminous
turquoise-cyan gemstone/eye iridescence, vellum treaty-scroll parchment, and GIMP 3.2 GEGL
look-dev polish into:
    tools/sunday/textures/v41_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v41_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v41_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #41 Ambassador Vorax ("The Four-Armed Diplomat"):
    0  : Deep regal royal-plum diplomatic wool-twill + fine woven sheen (`pbr_wool_twill.png`)
    1  : Royal-plum brocade w/ ornate raised gold diplomatic-treaty chevrons & borders (`wool_twill` + `hammered_brass`)
    2  : Warm hammered burnished diplomatic gold / engraved antique brass (`pbr_hammered_brass.png`)
    3  : Warm ochre-sand / bronze-tan alien diplomat skin w/ dermal micro-pores & subtle scale grain
    4  : Calm luminous jewel turquoise-cyan irises & diplomatic seal cabochon gemstones (Pilot light)
    5  : Brushed antique bronze-pewter alloy for forearm bracers, claws & seal rings (`brushed_titanium` + `brass`)
    6  : Tailored deep plum-charcoal ceremonial boot leather w/ fine saddle stitching (`pbr_saddle_leather.png`)
    7  : Rich oiled dark mahogany-amber saddle leather for diplomatic belt, pouches & scroll-tube (`pbr_saddle_leather.png`)
    8  : Aged vellum-ivory diplomatic treaty parchment w/ fine treaty script & gold wax-seal weave (`pbr_wool_twill.png`)
    9  : Deep lustrous dark teal-obsidian glossy eye cornea & dark orbital glaze
    10 : Deep royal burgundy-aubergine velvet inner lining for split robe panels, sash & cape (`pbr_wool_twill.png`)
    11 : Warm terracotta-bronze alien crest, temple-fin, antenna & lip dermal shading w/ fine micro-scales
"""
from math import cos, pi, sin
import os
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_royal_plum_wool_tile(seed, base_hex="4a3659", shadow_hex="2a1d36", lining=False):
    """Deep regal royal-plum diplomatic wool-twill (Tile 0 & Tile 10) blended with pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 76.0 + v * 26.0)) * 0.55 + np.sin(2.0 * pi * (v * 76.0 - u * 26.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0)
    drape = 0.52 * macro + 0.28 * med

    c_base = _hex(base_hex)
    c_shad = _hex(shadow_hex)
    c_sheen = _hex("684d7a" if not lining else "46294b")

    fold_m = _smoothstep(-0.35, 0.55, drape)
    albedo = c_shad * (1.0 - fold_m[..., None]) + c_base * fold_m[..., None]
    sheen_m = _smoothstep(0.18, 0.75, drape + 0.15 * twill) * (0.24 if not lining else 0.14)
    albedo = albedo * (1.0 - sheen_m[..., None]) + c_sheen * sheen_m[..., None]

    albedo = np.clip(albedo * (0.98 + 0.05 * drape + 0.024 * twill + 0.012 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.94 + 0.07 * drape + 0.025 * twill, 0.72, 1.0)
    rough = np.clip((0.86 if lining else 0.78) - 0.08 * sheen_m + 0.04 * med + 0.02 * fine, 0.60, 0.96)
    metal = np.full((n, n), 0.02, dtype=np.float64)
    height = 0.5 + 0.08 * twill + 0.05 * warp + 0.06 * drape + 0.02 * fine

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        t_mod = np.clip(0.66 + 0.34 * twill_lum, 0.74, 1.24)
        albedo = np.clip(albedo * t_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * twill_lum, 0.76, 1.02), 0.70, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.58, 0.96)
        height = 0.34 * height + 0.66 * np.clip(0.5 + 0.16 * twill_hp + 0.08 * (twill_lum - 1.0), 0.0, 1.0)

    # Subtle woven jacquard diplomatic lozenge micro-texture on outer ceremonial wool (Tile 0)
    if not lining:
        du = np.abs(((u * 8.0) % 1.0) - 0.5)
        dv = np.abs(((v * 8.0) % 1.0) - 0.5)
        diamond = np.exp(-((du + dv - 0.34) / 0.042) ** 2)
        c_jacq = _hex("5e4770")
        albedo = np.clip(albedo * (1.0 - 0.22 * diamond[..., None]) + c_jacq * (0.22 * diamond[..., None]), 0.0, 1.0)
        rough = np.clip(rough - 0.08 * diamond, 0.54, 0.96)
        height = height + 0.055 * diamond

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_diplomatic_brocade_tile(seed):
    """Ornate Royal-Plum & Burnished-Gold Diplomatic-Treaty Embroidery Brocade (Tile 1).

    Combines Nano Banana `pbr_wool_twill.png` + `pbr_hammered_brass.png` metallic gold thread
    embroidery: crisp gold double-border filigree along both vertical edges, central gold
    treaty chevrons, circular planetary diplomatic seal rings, and tactile raised stitch normals!
    """
    albedo, orm, _ = _make_royal_plum_wool_tile(seed, "473558", "261a33", lining=False)
    ao = orm[..., 0].copy()
    rough = orm[..., 1].copy()
    metal = orm[..., 2].copy()

    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Base wool heightfield
    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    height = np.full((n, n), 0.5, dtype=np.float64)
    if twill_hp is not None:
        height = np.clip(0.5 + 0.14 * twill_hp + 0.06 * (twill_lum - 1.0), 0.0, 1.0)

    # Draw crisp symmetric gold diplomatic embroidery mask (OpenCV AA lines & circles!)
    emb = np.zeros((n, n), dtype=np.float64)
    # 1. Twin vertical antique-gold diplomatic framing borders near u = 0.08..0.15 and 0.85..0.92
    for bx in (42, 62, n - 63, n - 43):
        cv2.line(emb, (bx, 0), (bx, n - 1), 0.96, thickness=5 if bx in (42, n - 43) else 3, lineType=cv2.LINE_AA)
    # Delicate ladder-stitch gold ticks between double border rails
    for yi in range(10, n, 24):
        cv2.line(emb, (44, yi), (60, yi), 0.72, thickness=2, lineType=cv2.LINE_AA)
        cv2.line(emb, (n - 61, yi), (n - 45, yi), 0.72, thickness=2, lineType=cv2.LINE_AA)

    # 2. Iconic vertical V-chevron diplomatic treaty motifs down centerline (exact match to 41.jpg!)
    cx = n // 2
    cv2.line(emb, (cx, 24), (cx, n - 24), 0.55, thickness=2, lineType=cv2.LINE_AA)
    for row_y in range(56, n - 24, 96):
        # Outer sweeping V-chevron
        pts_o = np.array([[cx - 118, row_y - 34], [cx, row_y + 30], [cx + 118, row_y - 34]], np.int32)
        cv2.polylines(emb, [pts_o], False, 0.98, thickness=6, lineType=cv2.LINE_AA)
        # Inner nested delicate V-chevron
        pts_i = np.array([[cx - 72, row_y - 32], [cx, row_y + 8], [cx + 72, row_y - 32]], np.int32)
        cv2.polylines(emb, [pts_i], False, 0.85, thickness=3, lineType=cv2.LINE_AA)
        # Diplomatic circular treaty seal dot & ring nestled inside chevron apex
        cv2.circle(emb, (cx, row_y - 26), 14, 0.90, thickness=3, lineType=cv2.LINE_AA)
        cv2.circle(emb, (cx, row_y - 26), 5, 0.96, thickness=-1, lineType=cv2.LINE_AA)
        # Flanking tiny curved treaty script flourishes
        for sgn in (-1, 1):
            cv2.ellipse(emb, (cx + sgn * 84, row_y + 18), (18, 8), sgn * 28, 0, 180, 0.78, thickness=2, lineType=cv2.LINE_AA)

    # 3. Horizontal ornamental hem band near top/bottom edges for cape & mantle borders
    for hy in (24, n - 25):
        cv2.line(emb, (0, hy), (n - 1, hy), 0.94, thickness=6, lineType=cv2.LINE_AA)
    for xi in range(16, n, 32):
        cv2.circle(emb, (xi, 46), 5, 0.84, thickness=2, lineType=cv2.LINE_AA)
        cv2.circle(emb, (xi, n - 47), 5, 0.84, thickness=2, lineType=cv2.LINE_AA)

    # Fine diagonal gold thread texture inside embroidery strokes
    thread = 0.86 + 0.14 * np.sin(2.0 * pi * (u * 130.0 + v * 65.0))
    emb = np.clip(emb * thread, 0.0, 1.0)

    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    c_gold = _hex("dfb466")
    if brass_lum is not None:
        gold_col = np.clip(c_gold * np.clip(0.72 + 0.28 * brass_lum, 0.78, 1.25)[..., None], 0.0, 1.0)
    else:
        gold_col = np.broadcast_to(c_gold, (n, n, 3)).copy()

    # Subtle turquoise micro-thread accent inside the circular seal centers
    turq = np.zeros((n, n), dtype=np.float64)
    for row_y in range(56, n - 24, 96):
        cv2.circle(turq, (cx, row_y - 26), 4, 0.85, thickness=-1, lineType=cv2.LINE_AA)
    c_turq = _hex("58d8e0")

    albedo = albedo * (1.0 - emb[..., None]) + gold_col * emb[..., None]
    albedo = np.clip(albedo * (1.0 - turq[..., None]) + c_turq * turq[..., None], 0.0, 1.0)
    ao = np.clip(ao + 0.04 * emb, 0.70, 1.0)
    rough = np.clip(rough * (1.0 - emb) + 0.29 * emb, 0.22, 0.96)
    metal = np.clip(metal * (1.0 - emb) + 0.86 * emb, 0.02, 0.90)
    height = height + 0.28 * emb + (0.04 * brass_hp * emb if brass_hp is not None else 0.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_burnished_gold_tile(seed, base_hex="d9ae62", patina_hex="6e5128", rough_base=0.28, metal_val=0.89):
    """Warm hammered burnished diplomatic gold / engraved ceremonial brass (Tile 2)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    brush = np.sin(2.0 * pi * (u * 84.0 + 0.04 * macro)) * 0.22

    # Fine engraved diplomatic filigree grooves
    engr = np.zeros((n, n), dtype=np.float64)
    for hy in (32, 48, n - 49, n - 33):
        cv2.line(engr, (0, hy), (n - 1, hy), 0.65, thickness=2, lineType=cv2.LINE_AA)
    for xi in range(32, n, 64):
        cv2.circle(engr, (xi, n // 2), 18, 0.45, thickness=2, lineType=cv2.LINE_AA)

    c_base = _hex(base_hex)
    c_pat = _hex(patina_hex)
    patina = _smoothstep(0.05, 0.72, -0.45 * macro + 0.30 * med) * 0.42 + 0.35 * engr

    albedo = c_base * (1.0 - 0.50 * patina[..., None]) + c_pat * (0.50 * patina[..., None])
    albedo = np.clip(albedo * (0.98 + 0.06 * macro + 0.025 * brush + 0.015 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.96 - 0.16 * patina, 0.66, 1.0)
    rough = np.clip(rough_base + 0.18 * patina - 0.04 * macro + 0.02 * fine, 0.16, 0.64)
    metal = np.clip(metal_val - 0.22 * patina, 0.55, 0.96)
    height = 0.52 + 0.08 * macro + 0.04 * brush - 0.16 * engr + 0.02 * fine

    _, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        b_mod = np.clip(0.68 + 0.32 * brass_lum, 0.74, 1.24)
        albedo = np.clip(albedo * b_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * brass_lum, 0.76, 1.02), 0.64, 1.0)
        rough = np.clip(rough - 0.03 * brass_hp, 0.15, 0.66)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.15 * brass_hp + 0.08 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.6)


def _make_alien_skin_tile(seed, base_hex="b8986b", mottle_hex="8f6848", pore_strength=1.7, deeper=False):
    """Warm dignified ochre-sand / bronze-tan alien diplomat skin (Tile 3 & Tile 11).

    Features refined organic dermal micro-pores, softly noise-warped subtle micro-scale grain
    (ZERO mechanical polka-dot grid!), subtle vertical neck/skin striations, warm terracotta-bronze
    subsurface mottling, and natural satin specular roughness.
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    pores = _tile_noise(rng, n, (28, 52, 84))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    # Organically warped subtle fine dermal cell grain (broken up with macro+med domain warp -> zero polka-dots!)
    freq = 36.0 if not deeper else 30.0
    uw = u + 0.022 * macro + 0.009 * med
    vw = v + 0.022 * med - 0.009 * macro
    row_id = np.floor(vw * freq).astype(np.int32)
    su = (uw * freq + 0.5 * (row_id % 2)) % 1.0
    sv = (vw * freq) % 1.0
    cell_d = np.sqrt((su - 0.5) ** 2 + (sv - 0.48) ** 2)
    scale_dome = np.clip(1.0 - (cell_d / 0.58) ** 2, 0.0, 1.0)
    scale_vis = (0.14 if not deeper else 0.22) * (0.45 + 0.55 * _smoothstep(-0.25, 0.55, med))

    # Fine vertical anatomical skin striations & micro-crease grain
    striation = np.sin(2.0 * pi * (u * 22.0 + 0.22 * macro)) * 0.45 + np.sin(2.0 * pi * (v * 14.0 - 0.18 * med)) * 0.25

    c_base = _hex(base_hex)
    c_mottle = _hex(mottle_hex)
    c_hi = _hex("cfb68c" if not deeper else "a87e58")

    mottle_m = _smoothstep(-0.25, 0.65, -0.50 * macro + 0.34 * med)
    hi_m = _smoothstep(0.12, 0.72, 0.55 * macro + 0.20 * scale_dome) * 0.30

    albedo = c_base * (1.0 - 0.44 * mottle_m[..., None]) + c_mottle * (0.44 * mottle_m[..., None])
    albedo = albedo * (1.0 - hi_m[..., None]) + c_hi * hi_m[..., None]
    # Subtle warm rose-terracotta micro-vasculature warmth
    blush = _smoothstep(0.18, 0.76, med * 0.62 - macro * 0.32) * (0.14 if not deeper else 0.20)
    albedo = albedo * (1.0 - blush[..., None]) + _hex("9e614a") * blush[..., None]

    # Delicate micro-pore & dermal AO
    scale_ao = 1.0 - scale_vis * 0.14 * (1.0 - scale_dome)
    albedo = np.clip(albedo * scale_ao[..., None] * (0.985 + 0.032 * pores + 0.016 * striation + 0.012 * fine)[..., None], 0.0, 1.0)

    ao = np.clip(0.96 * scale_ao + 0.03 * macro, 0.78, 1.0)
    rough = np.clip((0.48 if not deeper else 0.44) + 0.06 * pores - 0.04 * scale_dome * scale_vis + 0.04 * med, 0.32, 0.66)
    metal = np.full((n, n), 0.02 if not deeper else 0.04, dtype=np.float64)
    height = 0.50 + 0.14 * scale_dome * scale_vis + 0.10 * pores + 0.05 * striation + 0.04 * macro + 0.02 * fine

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=pore_strength)


def _make_bronze_alloy_tile(seed):
    """Brushed antique bronze-pewter alloy (Tile 5) blended with pbr_brushed_titanium.png + pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (10, 20, 32))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)
    brush = np.sin(2.0 * pi * (v * 92.0 + 0.03 * macro)) * 0.24

    c_base = _hex("746350")
    c_dark = _hex("44382c")
    pat = _smoothstep(0.0, 0.70, -0.45 * macro + 0.32 * med) * 0.45
    albedo = c_base * (1.0 - pat[..., None]) + c_dark * pat[..., None]
    albedo = np.clip(albedo * (0.98 + 0.05 * macro + 0.025 * brush + 0.012 * fine)[..., None], 0.0, 1.0)
    ao = np.clip(0.95 - 0.14 * pat, 0.68, 1.0)
    rough = np.clip(0.35 + 0.16 * pat + 0.03 * fine, 0.20, 0.65)
    metal = np.clip(0.80 - 0.18 * pat, 0.50, 0.92)
    height = 0.5 + 0.07 * macro + 0.04 * brush + 0.02 * fine

    _, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    _, br_lum, br_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if ti_lum is not None:
        mix_lum = ti_lum if br_lum is None else (0.65 * ti_lum + 0.35 * br_lum)
        mix_hp = ti_hp if br_hp is None else (0.65 * ti_hp + 0.35 * br_hp)
        albedo = np.clip(albedo * np.clip(0.68 + 0.32 * mix_lum, 0.72, 1.26)[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.88 + 0.12 * mix_lum, 0.76, 1.02), 0.66, 1.0)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.16 * mix_hp + 0.08 * (mix_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.5)


def _make_leather_tile(seed, base_hex="6b442a", crease_hex="382114", dark_boot=False):
    """Rich weathered saddle leather (Tile 7) & tailored dark ceremonial boot leather (Tile 6)
    blended with Nano Banana `pbr_saddle_leather.png` + fine saddle-stitched borders!
    """
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    pebble = np.sin(2.0 * pi * (u * 44.0 + 0.32 * med)) * np.cos(2.0 * pi * (v * 44.0 - 0.32 * med))
    crease = np.exp(-((np.sin(2.0 * pi * (u * 2.0 + v * 3.0 + 0.42 * macro))) / 0.16) ** 2)

    c_base = _hex(base_hex)
    c_cr = _hex(crease_hex)
    c_burnish = _hex("44364a" if dark_boot else "8c5d3a")

    cr_m = np.clip(0.55 * crease + 0.25 * _smoothstep(0.15, 0.72, -macro), 0.0, 0.85)
    burn = _smoothstep(0.12, 0.68, macro + 0.18 * pebble) * (0.28 if dark_boot else 0.32)

    albedo = c_base * (1.0 - 0.55 * cr_m[..., None]) + c_cr * (0.55 * cr_m[..., None])
    albedo = albedo * (1.0 - burn[..., None]) + c_burnish * burn[..., None]
    albedo = np.clip(albedo * (0.98 + 0.05 * macro + 0.025 * pebble + 0.015 * fine)[..., None], 0.0, 1.0)

    ao = np.clip(0.95 - 0.22 * crease + 0.04 * pebble, 0.60, 1.0)
    rough = np.clip((0.46 if dark_boot else 0.56) - 0.12 * burn + 0.14 * crease + 0.03 * fine, 0.30, 0.84)
    metal = np.full((n, n), 0.04 if dark_boot else 0.02, dtype=np.float64)
    height = 0.52 + 0.12 * pebble - 0.20 * crease + 0.08 * macro + 0.02 * fine

    _, lth_lum, lth_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if lth_lum is not None:
        l_mod = np.clip(0.66 + 0.34 * lth_lum, 0.72, 1.24)
        albedo = np.clip(albedo * l_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.86 + 0.14 * lth_lum, 0.74, 1.02), 0.58, 1.0)
        rough = np.clip(rough - 0.03 * lth_hp, 0.28, 0.86)
        height = 0.35 * height + 0.65 * np.clip(0.5 + 0.16 * lth_hp + 0.09 * (lth_lum - 1.0), 0.0, 1.0)

    # Fine stitched seam lines along edges
    stitch = np.zeros((n, n), dtype=np.float64)
    for yi in (22, n - 23):
        for xi in range(6, n, 14):
            cv2.line(stitch, (xi, yi), (min(n - 1, xi + 8), yi), 0.82, thickness=2, lineType=cv2.LINE_AA)
    c_st = _hex("b89458" if dark_boot else "cfa96c")
    albedo = np.clip(albedo * (1.0 - 0.65 * stitch[..., None]) + c_st * (0.65 * stitch[..., None]), 0.0, 1.0)
    height = height + 0.14 * stitch

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_parchment_scroll_tile(seed):
    """Aged vellum-ivory diplomatic treaty parchment w/ fine script lines & gold seal weave (Tile 8)."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.6).astype(np.float64)

    c_base = _hex("e0d1ae")
    c_age = _hex("bfa67b")
    age_m = _smoothstep(-0.15, 0.70, -0.45 * macro + 0.30 * med) * 0.45
    albedo = c_base * (1.0 - age_m[..., None]) + c_age * age_m[..., None]

    # Delicate handwritten diplomatic treaty script lines & gold header rule
    ink = np.zeros((n, n), dtype=np.float64)
    for row_y in range(52, n - 44, 28):
        cv2.line(ink, (42, row_y), (n - 42, row_y), 0.35, thickness=2, lineType=cv2.LINE_AA)
        for xi in range(48, n - 52, 18):
            h_sc = int(rng.integers(3, 8))
            cv2.line(ink, (xi, row_y - h_sc), (xi + 11, row_y + (h_sc // 2)), 0.58, thickness=2, lineType=cv2.LINE_AA)
    c_ink = _hex("4d3826")
    albedo = np.clip(albedo * (1.0 - 0.52 * ink[..., None]) + c_ink * (0.52 * ink[..., None]), 0.0, 1.0)

    ao = np.clip(0.96 - 0.06 * age_m, 0.80, 1.0)
    rough = np.clip(0.80 + 0.06 * med + 0.02 * fine, 0.68, 0.94)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    height = 0.50 + 0.06 * macro + 0.03 * med + 0.02 * fine

    _, tw_lum, tw_hp = _load_nano_pbr("pbr_wool_twill.png")
    if tw_lum is not None:
        albedo = np.clip(albedo * np.clip(0.84 + 0.16 * tw_lum, 0.86, 1.14)[..., None], 0.0, 1.0)
        height = 0.65 * height + 0.35 * np.clip(0.5 + 0.10 * tw_hp, 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.5)


def _make_turquoise_glow_tile(seed):
    """Calm luminous jewel turquoise-cyan irises & diplomatic seal cabochon gemstones (Tile 4, Pilot light)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    # Delicate crystalline/iris radial striations for lifelike calm jewel depth
    rays = 0.5 + 0.5 * np.sin(ang * 24.0 + 3.2 * r)
    core = np.exp(-((r / 0.24) ** 2))
    ring = np.exp(-(((r - 0.30) / 0.11) ** 2))
    inner_m = 1.0 - _smoothstep(0.14, 0.46, r)

    c_rim = _hex("156674")
    c_mid = _hex("4ad4dc")
    c_hot = _hex("b8f9ff")

    col = c_rim * (1.0 - inner_m[..., None]) + c_mid * inner_m[..., None]
    col = col + (c_hot - col) * (0.46 * core + 0.18 * ring * rays)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.14), np.full((n, n), 0.08)))
    height = 0.50 + 0.12 * core + 0.06 * rays * ring
    return albedo, orm, _height_to_normal(height, strength=1.4)


def _make_eye_cornea_tile(seed):
    """Deep lustrous dark teal-obsidian glossy eye cornea & dark limbus iris bezel (Tile 9)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    c_deep = _hex("0c1e24")
    c_teal = _hex("1e505c")
    c_glint = _hex("8feaf0")

    glow = np.exp(-((r / 0.34) ** 2))
    spec = np.exp(-(((u + 0.16) ** 2 + (v + 0.18) ** 2) / (2.0 * 0.065 ** 2)))
    col = c_deep * (1.0 - 0.65 * glow[..., None]) + c_teal * (0.65 * glow[..., None])
    col = np.clip(col + c_glint * (0.45 * spec[..., None]), 0.0, 1.0)

    ao = np.ones((n, n), dtype=np.float64)
    rough = np.clip(0.08 + 0.04 * r, 0.06, 0.14)
    metal = np.full((n, n), 0.16, dtype=np.float64)
    height = 0.50 + 0.06 * glow
    return col, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=0.7)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev polish (single-threaded CPU GEGL + strict integrity check)."""
    if not GIMP_CONSOLE.is_file():
        return False
    orig = np.asarray(Image.open(path_albedo).convert("RGB"), dtype=np.int16)
    tmp_out = path_albedo.with_name("v41_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.004 0.020) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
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
                    if max_delta <= 48:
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

    # Bottom row (0..3) — Royal plum wool, gold-embroidered diplomatic brocade, hammered gold, alien ochre skin
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_royal_plum_wool_tile(4100, "4a3659", "2a1d36", lining=False)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_diplomatic_brocade_tile(4101)
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_burnished_gold_tile(4102, "d9ae62", "6e5128", 0.28, 0.89)
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_alien_skin_tile(4103, "b8986b", "8f6848", 1.5, deeper=False)

    # Middle row (4..7) — Luminous turquoise-cyan, brushed bronze alloy, dark ceremonial boot leather, saddle leather
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_turquoise_glow_tile(4104)
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_bronze_alloy_tile(4105)
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_leather_tile(4106, "271f2c", "151018", dark_boot=True)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(4107, "6b442a", "382114", dark_boot=False)

    # Top row (8..11) — Vellum treaty scroll parchment, dark glossy eye cornea, burgundy-plum lining, bronze-terracotta crest skin
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_parchment_scroll_tile(4108)
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_eye_cornea_tile(4109)
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_royal_plum_wool_tile(4110, "2e1b35", "180e1d", lining=True)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_alien_skin_tile(4111, "8e6648", "63432d", 2.5, deeper=True)

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v41_albedo.png")
    p_normal = _save(tiles_n, "v41_normal.png")
    p_orm = _save(tiles_o, "v41_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V41 AMBASSADOR VORAX PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
