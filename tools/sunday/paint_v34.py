"""Reproducible 2048x1536 (512x512 per tile) photorealistic PBR atlas generator for #34 Brother Vane.

Team 2 — Forge Meridian (Devon Briggs)
Blends Nano Banana Pro seamless PBR swatches (`pbr_wool_twill.png`, `pbr_saddle_leather.png`,
`pbr_brushed_titanium.png`, `pbr_hammered_brass.png`) + procedural celestial embroidery & shadowed
monastic visage + GIMP 3.2 look-dev polish into:
    tools/sunday/textures/v34_albedo.png  (sRGB 2048x1536, 4x3 tiles)
    tools/sunday/textures/v34_normal.png  (OpenGL tangent-space normal map 2048x1536)
    tools/sunday/textures/v34_orm.png     (R=AO, G=Roughness, B=Metallic 2048x1536)

Atlas row layout (PNG top-to-bottom -> glTF V=0..1):
    Row 0 (top,    V=0/3..1/3): tiles  8,  9, 10, 11
    Row 1 (middle, V=1/3..2/3): tiles  4,  5,  6,  7
    Row 2 (bottom, V=2/3..3/3): tiles  0,  1,  2,  3

Tile map for #34 Brother Vane ("The Void Monk"):
    0  : Deep weathered indigo-plum hand-woven monastic wool twill (pbr_wool_twill.png)
    1  : Celestial-constellation & star-map embroidered twilight-indigo cloth (Sash, lapels, mantle/skirt trim)
    2  : Aged burnished watch-counting brass (pbr_hammered_brass.png — prayer beads, clasps, tassels)
    3  : Shadowed bronze-slate monk visage (hood-shadow brow gradient + realistic lower-face pores & lips)
    4  : Luminous calm violet-silver emissive glow (Gaze eyes + watch-counting vigil prayer beads)
    5  : Oxidized moonlit silver-pewter trim (pbr_brushed_titanium.png)
    6  : Deep matte charcoal-plum heavy woven cloth (baggy monk trousers, boot soles)
    7  : Weathered dark umber-espresso saddle leather (pbr_saddle_leather.png — belt, pouch, cord, boots)
    8  : Hand-wound weathered charcoal-lavender linen wraps (forearms, palms, shins, cowl accent)
    9  : Faceted deep void-sapphire crystal (twin belt clasps, outer iris ring)
    10 : Deep void-plum matte shadow wool lining (inner hood cavity, inner cape, skirt/sash backing)
    11 : Pale moonlit slate-ash monk hand skin (clean subtle pores for bare fingers & palm)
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
    blur = cv2.GaussianBlur(lum.astype(np.float32), (21, 21), 5.0).astype(np.float64)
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
    ny = dy  # OpenGL +Y up (PNG row 0 is top -> dH/dy_up = -dH/dy_png -> ny = +dy)
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_monastic_wool_tile(seed, base_hex="342d46", alt_hex="473e5e", rough_base=0.85, dust_amt=0.10):
    """Deep weathered indigo-plum hand-woven monastic wool twill blended with Nano Banana pbr_wool_twill.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 6))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.7).astype(np.float64)

    twill = np.sin(2.0 * pi * (u * 88.0 + v * 28.0)) * 0.55 + np.sin(2.0 * pi * (v * 88.0 - u * 28.0)) * 0.45
    warp = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    slub = np.sin(2.0 * pi * (v * 26.0 + 0.12 * macro)) * 0.15
    drape = 0.58 * macro + 0.30 * med

    height = 0.5 + 0.11 * twill + 0.08 * warp + 0.04 * slub + 0.07 * drape + 0.025 * fine
    ao = np.clip(0.95 + 0.048 * drape + 0.025 * twill - 0.05 * np.clip(-macro, 0.0, 1.0), 0.78, 1.0)
    tone = 0.99 + 0.06 * drape + 0.035 * twill + 0.02 * med + 0.015 * fine

    c0 = _hex(base_hex)
    c1 = _hex(alt_hex)
    sheen_m = np.clip(0.32 * (drape + 0.40), 0.0, 0.44)
    dust = np.clip(-drape * 0.42 + 0.18 * med, 0.0, 0.35) * dust_amt
    mixed = c0 * (1.0 - sheen_m[..., None]) + c1 * sheen_m[..., None]
    albedo = np.clip(mixed * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.11, 0.10, 0.14]), 0.0, 1.0)
    rough = np.clip(rough_base - 0.06 * sheen_m + 0.05 * med - 0.02 * twill + 0.02 * fine, 0.68, 0.96)
    metal = np.full((n, n), 0.012, dtype=np.float64)

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    if twill_lum is not None:
        twill_mod = np.clip(0.58 + 0.42 * twill_lum, 0.68, 1.32)
        albedo = np.clip(albedo * twill_mod[..., None], 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * twill_lum, 0.74, 1.02), 0.72, 1.0)
        rough = np.clip(rough - 0.03 * twill_hp, 0.70, 0.96)
        height = 0.40 * height + 0.60 * np.clip(0.5 + 0.18 * twill_hp + 0.10 * (twill_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.2)


def _make_celestial_stole_tile(seed, base_hex="443a5e"):
    """Dusty indigo-violet celestial-constellation & star-map embroidered monastic cloth (matches 34.jpg!).

    Carefully composed so that:
      - On the independent front `Sash` (u=0..1 left-to-right, v=0..1 bottom-to-top -> PNG row 511..0):
        * Twin vertical silver-lavender star-map border bands frame left & right edges
        * Upper-center (PNG y ~ 0.34) displays the iconic celestial astrolabe circle + cardinal crosshairs!
        * Lower-center (PNG y ~ 0.66) displays the elongated diamond star-compass glyph & tail spire!
      - On the crossed chest lapels, shoulder mantle hem, and skirt borders, the repeating star-lines,
        constellation dots, and rune geometry read as rich hand-stitched silver-lavender monastic embroidery!
    """
    albedo, orm, _ = _make_monastic_wool_tile(seed, base_hex=base_hex, alt_hex="5a4d7a", rough_base=0.80, dust_amt=0.08)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Subtle weathered tonal gradient (slightly deeper indigo near top waist, dusty lavender-violet sheen mid-stole)
    grad = 0.92 + 0.14 * np.sin(pi * v)
    albedo = np.clip(albedo * grad[..., None], 0.0, 1.0)

    emb = np.zeros((n, n), dtype=np.float64)
    glow_acc = np.zeros((n, n), dtype=np.float64)

    # 1. Framed vertical celestial border rails (left & right edges of Sash + repeating edges on trim)
    for bx in (0.075, 0.115, 0.885, 0.925):
        px_b = round(bx * n)
        cv2.line(emb, (px_b, 0), (px_b, n - 1), 0.72, thickness=2 if bx in (0.075, 0.925) else 1, lineType=cv2.LINE_AA)
    # Repeating star-rune ticks & geometric chevrons along border margins
    for k in range(16):
        yc = round(((k + 0.5) / 16.0) * n)
        for bx in (0.095, 0.905):
            xc = round(bx * n)
            cv2.circle(emb, (xc, yc), 3, 0.85, -1, lineType=cv2.LINE_AA)
            cv2.line(emb, (xc - 8, yc - 10), (xc + 8, yc + 10), 0.45, thickness=1, lineType=cv2.LINE_AA)
            cv2.line(emb, (xc + 8, yc - 10), (xc - 8, yc + 10), 0.45, thickness=1, lineType=cv2.LINE_AA)

    # 2. Central vertical star-axis thread
    cx = n // 2
    cv2.line(emb, (cx, 24), (cx, n - 24), 0.52, thickness=1, lineType=cv2.LINE_AA)

    # 3. Upper-Center Celestial Astrolabe Circle & Star Crosshair (EXACT motif on front sash in 34.jpg!)
    cy_top = round(0.35 * n)
    cv2.circle(emb, (cx, cy_top), 78, 0.82, thickness=2, lineType=cv2.LINE_AA)
    cv2.circle(emb, (cx, cy_top), 56, 0.56, thickness=1, lineType=cv2.LINE_AA)
    cv2.circle(emb, (cx, cy_top), 14, 0.90, thickness=2, lineType=cv2.LINE_AA)
    cv2.circle(glow_acc, (cx, cy_top), 10, 0.85, -1, lineType=cv2.LINE_AA)
    # Cardinal crosshair rays & constellation nodes around astrolabe
    cv2.line(emb, (cx - 104, cy_top), (cx + 104, cy_top), 0.65, thickness=1, lineType=cv2.LINE_AA)
    cv2.line(emb, (cx, cy_top - 104), (cx, cy_top + 104), 0.65, thickness=1, lineType=cv2.LINE_AA)
    for k in range(8):
        ang = k * pi / 4.0
        r_dot = 78 if k % 2 == 0 else 56
        px_d = round(cx + r_dot * cos(ang))
        py_d = round(cy_top + r_dot * sin(ang))
        cv2.circle(emb, (px_d, py_d), 4 if k % 2 == 0 else 3, 0.92, -1, lineType=cv2.LINE_AA)

    # 4. Lower-Center Elongated Void-Monk Diamond Compass Spire (EXACT motif on lower sash in 34.jpg!)
    cy_bot = round(0.68 * n)
    diamond_outer = np.array([
        [cx, cy_bot - 78],
        [cx + 46, cy_bot],
        [cx, cy_bot + 86],
        [cx - 46, cy_bot],
    ], dtype=np.int32)
    diamond_inner = np.array([
        [cx, cy_bot - 48],
        [cx + 26, cy_bot],
        [cx, cy_bot + 54],
        [cx - 26, cy_bot],
    ], dtype=np.int32)
    cv2.polylines(emb, [diamond_outer], True, 0.92, thickness=3, lineType=cv2.LINE_AA)
    cv2.polylines(emb, [diamond_inner], True, 0.70, thickness=2, lineType=cv2.LINE_AA)
    cv2.circle(glow_acc, (cx, cy_bot), 14, 0.90, -1, lineType=cv2.LINE_AA)
    cv2.circle(emb, (cx, cy_bot), 8, 0.95, -1, lineType=cv2.LINE_AA)

    # 5. Sweeping diagonal star-chart constellation lines across upper & lower quarters (also shines on lapels & mantle!)
    const_pts = [
        (82, 58), (154, 112), (212, 74), (256, 98), (318, 66), (372, 116), (430, 62),
        (92, 248), (146, 286), (192, 232), (324, 240), (378, 284), (422, 238),
        (88, 434), (158, 396), (206, 448), (308, 446), (364, 394), (424, 436),
    ]
    for p, q in zip(const_pts[:-1], const_pts[1:]):
        if abs(p[0] - q[0]) < 130 and abs(p[1] - q[1]) < 95:
            cv2.line(emb, p, q, 0.56, thickness=1, lineType=cv2.LINE_AA)
    for px_c, py_c in const_pts:
        cv2.circle(emb, (px_c, py_c), 3, 0.88, -1, lineType=cv2.LINE_AA)

    emb = cv2.GaussianBlur(emb.astype(np.float32), (3, 3), 0.55).astype(np.float64)
    glow_acc = cv2.GaussianBlur(glow_acc.astype(np.float32), (11, 11), 2.8).astype(np.float64)

    silver_lav = _hex("d2cbf0")
    soft_violet = _hex("a898e6")
    albedo = np.clip(
        albedo * (1.0 - 0.84 * emb[..., None])
        + silver_lav * (0.84 * emb[..., None])
        + soft_violet * (0.34 * glow_acc[..., None]),
        0.0, 1.0,
    )
    ao = np.clip(orm[:, :, 0] + 0.06 * emb, 0.74, 1.0)
    rough = np.clip(orm[:, :, 1] - 0.40 * emb - 0.14 * glow_acc, 0.26, 0.90)
    metal = np.clip(orm[:, :, 2] + 0.58 * emb, 0.02, 0.68)

    weave = np.sin(2.0 * pi * u * 116.0) * np.cos(2.0 * pi * v * 116.0)
    height = 0.5 + 0.08 * weave + 0.32 * emb
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)


def _make_brass_tile(seed, base_hex="bc975a"):
    """Aged burnished watch-counting brass blended with Nano Banana pbr_hammered_brass.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    v = y / float(n)
    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (10, 20, 32))
    brush = np.sin(2.0 * pi * (v * 124.0 + 0.06 * macro)) * 0.18

    patina = np.clip(-macro * 0.36 + 0.18 * med, 0.0, 0.55)
    height = 0.52 + 0.06 * macro + 0.07 * brush
    ao = np.clip(0.95 - 0.10 * patina, 0.74, 1.0)
    base = _hex(base_hex)
    albedo = np.clip(base * (0.98 + 0.06 * macro + 0.04 * brush)[..., None] * ao[..., None]
                     + patina[..., None] * np.array([-0.045, -0.030, -0.035]), 0.0, 1.0)
    rough = np.clip(0.28 + 0.14 * patina + 0.02 * brush, 0.16, 0.56)
    metal = np.clip(0.88 - 0.10 * patina, 0.62, 0.96)

    brass_rgb, brass_lum, brass_hp = _load_nano_pbr("pbr_hammered_brass.png")
    if brass_lum is not None:
        brass_mod = np.clip(0.55 + 0.45 * brass_lum, 0.62, 1.38)
        albedo = np.clip(albedo * brass_mod[..., None], 0.0, 1.0)
        albedo = np.clip(0.74 * albedo + 0.26 * brass_rgb * (base / np.maximum(brass_rgb.mean(axis=(0, 1)), 0.05)), 0.0, 1.0)
        ao = np.clip(ao * np.clip(0.84 + 0.16 * brass_lum, 0.72, 1.04), 0.70, 1.0)
        rough = np.clip(rough + 0.06 * np.clip(1.0 - brass_lum, -0.35, 0.45) - 0.025 * brass_hp, 0.15, 0.56)
        height = 0.38 * height + 0.62 * np.clip(0.5 + 0.16 * brass_hp + 0.14 * (brass_lum - 1.0), 0.0, 1.0)

    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.9)


def _make_silver_titanium_tile(seed, base_hex="9892b4"):
    """Oxidized moonlit silver-pewter trim blended with Nano Banana pbr_brushed_titanium.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    macro = _tile_noise(rng, n, (2, 4, 8))
    base = _hex(base_hex)
    ti_rgb, ti_lum, ti_hp = _load_nano_pbr("pbr_brushed_titanium.png")
    if ti_lum is not None:
        mod = np.clip(0.58 + 0.42 * ti_lum, 0.65, 1.35)
        albedo = np.clip(base * mod[..., None] * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
        ao = np.clip(0.86 + 0.14 * ti_lum, 0.72, 1.0)
        rough = np.clip(0.32 + 0.08 * np.clip(1.0 - ti_lum, -0.3, 0.5) - 0.025 * ti_hp, 0.18, 0.58)
        metal = np.full((n, n), 0.80, dtype=np.float64)
        height = np.clip(0.5 + 0.16 * ti_hp + 0.10 * (ti_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=2.5)
    albedo = np.clip(base * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
    return albedo, np.dstack((np.full((n, n), 0.94), np.full((n, n), 0.34), np.full((n, n), 0.78))), _height_to_normal(0.5 + 0.06 * macro, strength=2.0)


def _make_leather_tile(seed, base_hex="4c3a32"):
    """Weathered dark umber-espresso saddle leather blended from Nano Banana pbr_saddle_leather.png."""
    rng = np.random.default_rng(seed)
    n = TILE
    base = _hex(base_hex)
    l_rgb, l_lum, l_hp = _load_nano_pbr("pbr_saddle_leather.png")
    if l_rgb is not None:
        l_mean = np.maximum(l_rgb.mean(axis=(0, 1)), 0.05)
        tinted = np.clip(l_rgb * (base / l_mean), 0.0, 1.0)
        albedo = np.clip(0.76 * tinted + 0.24 * (base * np.clip(0.55 + 0.45 * l_lum, 0.55, 1.38)[..., None]), 0.0, 1.0)
        burnish = np.clip((l_lum - 1.0) * 0.42, 0.0, 0.32)
        albedo = np.clip(albedo + burnish[..., None] * np.array([0.045, 0.028, 0.020]), 0.0, 1.0)
        ao = np.clip(0.84 + 0.16 * l_lum, 0.64, 1.0)
        rough = np.clip(0.60 - 0.14 * burnish + 0.10 * np.clip(1.0 - l_lum, 0.0, 0.6) - 0.025 * l_hp, 0.36, 0.86)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        height = np.clip(0.52 + 0.18 * l_hp + 0.16 * (l_lum - 1.0), 0.0, 1.0)
        return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.4)
    macro = _tile_noise(rng, n, (2, 4, 8))
    return np.clip(base * (0.98 + 0.07 * macro)[..., None], 0.0, 1.0), np.dstack((np.full((n, n), 0.92), np.full((n, n), 0.62), np.full((n, n), 0.02))), _height_to_normal(0.5 + 0.08 * macro, strength=2.6)


def _make_linen_wraps_tile(seed, base_hex="463f52"):
    """Layered hand-wound charcoal-lavender linen forearm & shin wraps with strong directional bandage rib weave."""
    albedo, orm, _ = _make_monastic_wool_tile(seed, base_hex=base_hex, alt_hex="5a5268", rough_base=0.88, dust_amt=0.14)
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    # Tactile horizontal bandage-strip rib weave + frayed edge shadow lines
    rib = np.sin(2.0 * pi * v * 28.0) * 0.45 + np.sin(2.0 * pi * v * 84.0) * 0.25
    cross_thread = np.sin(2.0 * pi * u * 112.0) * 0.22
    seam = np.exp(-((np.sin(pi * v * 6.0)) / 0.12) ** 2)

    albedo = np.clip(albedo * (1.0 + 0.06 * rib - 0.18 * seam)[..., None], 0.0, 1.0)
    ao = np.clip(orm[:, :, 0] - 0.18 * seam + 0.03 * rib, 0.62, 1.0)
    rough = np.clip(orm[:, :, 1] + 0.04 * seam, 0.76, 0.97)
    metal = orm[:, :, 2]

    _, twill_lum, twill_hp = _load_nano_pbr("pbr_wool_twill.png")
    height = 0.5 + 0.14 * rib + 0.06 * cross_thread - 0.16 * seam
    if twill_hp is not None:
        height = 0.55 * height + 0.45 * np.clip(0.5 + 0.15 * twill_hp, 0.0, 1.0)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.6)


def _make_sapphire_gem_tile(seed, base_hex="3d4e96"):
    """Faceted deep void-sapphire crystal for Brother Vane's twin belt clasps (exact match to 34.jpg!)."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)

    facet = 0.5 + 0.5 * np.cos(8.0 * ang + 0.4) * (1.0 - _smoothstep(0.05, 0.48, r) * 0.4)
    core = np.exp(-(r / 0.24) ** 2)
    deep = _hex("1d2658")
    base = _hex(base_hex)
    hi = _hex("9cb8ff")

    col = deep * (1.0 - 0.75 * facet[..., None]) + base * (0.75 * facet[..., None])
    col = col + (hi - col) * (0.58 * core + 0.18 * facet * (1.0 - r * 1.4).clip(0.0, 1.0))[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    ao = np.clip(0.88 + 0.12 * core, 0.80, 1.0)
    rough = np.clip(0.14 + 0.06 * (1.0 - facet), 0.08, 0.24)
    metal = np.full((n, n), 0.22, dtype=np.float64)
    height = 0.5 + 0.22 * core + 0.14 * facet
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=3.0)


def _make_violet_glow_tile(seed, base_hex="9a86e8"):
    """Calm luminous violet-silver glow for Brother Vane's `Gaze` eyes & watch-counting vigil prayer beads."""
    n = TILE
    y, x = np.mgrid[0:n, 0:n]
    u = (x + 0.5) / float(n) - 0.5
    v = (y + 0.5) / float(n) - 0.5
    r = np.sqrt(u * u + v * v)

    core = np.exp(-(r / 0.24) ** 2)
    falloff = 1.0 - _smoothstep(0.12, 0.52, r)
    base = _hex(base_hex)
    silver_core = _hex("dfd8ff")
    rim = _hex("4c3c8f")
    col = rim * (1.0 - falloff[..., None]) + base * falloff[..., None]
    col = col + (silver_core - col) * (0.52 * core)[..., None]
    albedo = np.clip(col, 0.0, 1.0)
    orm = np.dstack((np.ones((n, n)), np.full((n, n), 0.20), np.full((n, n), 0.06)))
    return albedo, orm, _height_to_normal(0.5 + 0.08 * core, strength=1.2)


def _make_shadowed_monk_face_tile(seed):
    """Shadowed bronze-slate monk visage (Tile 3) matched to voyager_c34.py's planar frontal face UVs!

    UV convention in Blender/PNG:
      - PNG y=0 (py = -0.5) = crown / upper forehead (deep velvety matte hood shadow!)
      - PNG y=256 (py = 0.0) = eye bridge z=1.658 (enigmatic shadow across eyes & upper nose bridge!)
      - PNG y=315..465 (py = +0.12..+0.41) = sculpted nose tip, philtrum, solemn stoic lips,
        chiseled warm bronze-slate cheekbones, jaw & chin emerging cleanly from hood shadow (EXACT 34.jpg!)
    """
    rng = np.random.default_rng(seed)
    n = TILE
    yy, xx = np.mgrid[0:n, 0:n]
    px = (xx + 0.5) / float(n) - 0.5  # -0.5..+0.5 left-to-right
    py = (yy + 0.5) / float(n) - 0.5  # -0.5 (top/forehead) .. +0.5 (bottom/chin)
    ax = np.abs(px)

    # Realistic fine organic skin pores & soft warm bronze-slate mottling
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 14.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)

    # Noble shadowed bronze-slate monk skin base (subtle warm bronze-ash undertone, realistic & solemn)
    base_skin = _hex("988c9a")
    warm_plane = _hex("a898a2")
    hood_shadow = _hex("08060e")
    lip_col = _hex("6a5b6c")
    lip_crease = _hex("3b3042")

    albedo = np.broadcast_to(base_skin, (n, n, 3)).copy()
    albedo *= (1.0 + 0.016 * mottle + 0.013 * pores)[..., None]

    # Soft realistic planes on nose ridge, cheekbones, upper lip philtrum, and chin
    nose_hi = np.exp(-((px / 0.032) ** 2) - (((py - 0.132) / 0.062) ** 2))
    cheek_hi = np.exp(-(((ax - 0.138) / 0.072) ** 2) - (((py - 0.145) / 0.062) ** 2))
    chin_hi = np.exp(-((px / 0.066) ** 2) - (((py - 0.378) / 0.044) ** 2))
    albedo = albedo + (warm_plane - albedo) * np.clip(0.50 * nose_hi + 0.45 * cheek_hi + 0.48 * chin_hi, 0.0, 0.72)[..., None]
    albedo *= (1.0 + 0.10 * nose_hi + 0.08 * chin_hi + 0.06 * cheek_hi)[..., None]

    # Delicate anatomical shadows (soft nostrils, subtle nasolabial plane, gentle chin fold — NO harsh black dots!)
    nostril = np.exp(-(((ax - 0.032) / 0.015) ** 2) - (((py - 0.162) / 0.010) ** 2))
    nose_under = np.exp(-((px / 0.044) ** 2) - (((py - 0.172) / 0.014) ** 2))
    nasolabial = np.exp(-(((ax - (0.066 + 0.24 * np.clip(py - 0.15, 0.0, 0.18))) / 0.022) ** 2)) * _smoothstep(0.15, 0.21, py) * (1.0 - _smoothstep(0.28, 0.34, py))
    chin_fold = np.exp(-((px / 0.058) ** 2) - (((py - 0.334) / 0.018) ** 2))
    albedo *= (1.0 - 0.22 * nostril - 0.16 * nose_under - 0.11 * nasolabial - 0.14 * chin_fold)[..., None]

    # Composed stoic monastic lips (py ~ +0.278)
    u_lip = np.clip(px / 0.102, -1.0, 1.0)
    in_lip = 1.0 - _smoothstep(0.74, 1.0, np.abs(u_lip))
    lip_y_center = 0.278 - 0.007 * np.cos(pi * u_lip) + 0.005 * (u_lip ** 2)
    lip_band = in_lip * np.exp(-(((py - lip_y_center) / 0.020) ** 2))
    lip_line = in_lip * np.exp(-(((py - (lip_y_center + 0.002)) / 0.0046) ** 2))
    albedo = albedo * (1.0 - 0.52 * lip_band[..., None]) + lip_col * (0.52 * lip_band[..., None])
    albedo = albedo * (1.0 - 0.62 * lip_line[..., None]) + lip_crease * (0.62 * lip_line[..., None])

    # Deep velvety enigmatic hood-shadow gradient blanketing the entire upper face, forehead, brows & eyes!
    # Sweeps down smoothly to the mid-nose bridge (py ~ +0.095) matching SourceCrops/34.jpg's iconic dark hood shadow!
    shadow_edge = 0.098 + 0.056 * (ax / 0.34) ** 1.35 - 0.024 * np.exp(-(px / 0.052) ** 2)
    hood_cast = 1.0 - _smoothstep(shadow_edge - 0.068, shadow_edge + 0.066, py)
    eye_pocket = np.exp(-(((ax - 0.142) / 0.082) ** 2) - (((py + 0.016) / 0.048) ** 2))
    side_shade = _smoothstep(0.24, 0.44, ax)
    total_shadow = np.clip(0.985 * hood_cast + 0.45 * eye_pocket + 0.42 * side_shade, 0.0, 0.99)
    albedo = albedo * (1.0 - total_shadow[..., None]) + hood_shadow * (total_shadow[..., None])

    albedo = np.clip(albedo, 0.0, 1.0)
    # Ultra-matte roughness (0.96) & deep AO (0.34) inside the hood shadow so Neutral Light NEVER washes out the shadow!
    ao = np.clip(0.96 - 0.62 * total_shadow - 0.08 * nose_under - 0.08 * lip_line, 0.32, 1.0)
    rough = np.clip(0.56 + 0.04 * pores + 0.40 * total_shadow - 0.05 * (nose_hi + chin_hi), 0.42, 0.96)
    metal = np.full((n, n), 0.008, dtype=np.float64)
    height = 0.5 + 0.042 * pores + 0.020 * mottle - 0.05 * lip_line
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(height, strength=1.45)


def _make_hand_skin_tile(seed, base_hex="948ea4"):
    """Clean pale moonlit slate-ash monk hand skin (Tile 11) with realistic pores and zero shadow band."""
    rng = np.random.default_rng(seed)
    n = TILE
    mottle = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (0, 0), 14.0).astype(np.float64)
    pores = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n, n)).astype(np.float32), (3, 3), 0.75).astype(np.float64)
    mottle /= (np.std(mottle) + 1e-6)
    pores /= (np.std(pores) + 1e-6)
    base = _hex(base_hex)
    albedo = np.clip(base * (1.0 + 0.016 * mottle + 0.012 * pores)[..., None], 0.0, 1.0)
    ao = np.clip(0.96 + 0.03 * mottle, 0.88, 1.0)
    rough = np.clip(0.56 + 0.05 * pores + 0.03 * mottle, 0.42, 0.72)
    metal = np.full((n, n), 0.01, dtype=np.float64)
    return albedo, np.dstack((ao, rough, metal)), _height_to_normal(0.5 + 0.042 * pores + 0.02 * mottle, strength=1.4)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive look-dev polish (refined tonal depth & crisp micro-contrast)."""
    if not GIMP_CONSOLE.is_file():
        return False
    tmp_out = path_albedo.with_name("v34_albedo_gimp.png")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    script = (
        f'(let* ((img (car (gimp-file-load RUN-NONINTERACTIVE "{p_in}"))) '
        f'(drw (vector-ref (car (gimp-image-get-layers img)) 0))) '
        f'(gimp-drawable-brightness-contrast drw 0.008 0.024) '
        f'(gimp-file-save RUN-NONINTERACTIVE img "{p_out}") '
        f'(gimp-image-delete img))'
    )
    try:
        res = subprocess.run(
            [str(GIMP_CONSOLE), "-i", "--batch-interpreter=plug-in-script-fu-eval", "-b", script, "-b", "(gimp-quit 0)"],
            capture_output=True, text=True, timeout=150
        )
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            if im.size == (TILE * 4, TILE * 3):
                im.close()
                shutil.move(str(tmp_out), str(path_albedo))
                return True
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

    # Bottom row (0..3)
    tiles_a[0], tiles_o[0], tiles_n[0] = _make_monastic_wool_tile(3400, "342d46", "483f62", rough_base=0.85, dust_amt=0.11)
    tiles_a[1], tiles_o[1], tiles_n[1] = _make_celestial_stole_tile(3401, "443a5e")
    tiles_a[2], tiles_o[2], tiles_n[2] = _make_brass_tile(3402, "bc975a")
    tiles_a[3], tiles_o[3], tiles_n[3] = _make_shadowed_monk_face_tile(3403)

    # Middle row (4..7)
    tiles_a[4], tiles_o[4], tiles_n[4] = _make_violet_glow_tile(3404, "9a86e8")
    tiles_a[5], tiles_o[5], tiles_n[5] = _make_silver_titanium_tile(3405, "9892b4")
    tiles_a[6], tiles_o[6], tiles_n[6] = _make_monastic_wool_tile(3406, "242030", "322c42", rough_base=0.88, dust_amt=0.08)
    tiles_a[7], tiles_o[7], tiles_n[7] = _make_leather_tile(3407, "4c3a32")

    # Top row (8..11)
    tiles_a[8], tiles_o[8], tiles_n[8] = _make_linen_wraps_tile(3408, "463f52")
    tiles_a[9], tiles_o[9], tiles_n[9] = _make_sapphire_gem_tile(3409, "3d4e96")
    tiles_a[10], tiles_o[10], tiles_n[10] = _make_monastic_wool_tile(3410, "1a1626", "241f34", rough_base=0.90, dust_amt=0.05)
    tiles_a[11], tiles_o[11], tiles_n[11] = _make_hand_skin_tile(3411, "948ea4")

    def _save(tiles, filename):
        atlas = np.vstack([np.hstack(tiles[r:r + 4]) for r in (8, 4, 0)])
        rgb = np.clip(atlas * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
        out = OUT_DIR / filename
        Image.fromarray(rgb, mode="RGB").save(out, format="PNG", optimize=True)
        return out

    p_albedo = _save(tiles_a, "v34_albedo.png")
    p_normal = _save(tiles_n, "v34_normal.png")
    p_orm = _save(tiles_o, "v34_orm.png")
    gimp_ok = _gimp_lookdev_pass(p_albedo)
    print(f"V34 MONASTIC PBR ATLAS BUILT: {p_albedo.name}, {p_normal.name}, {p_orm.name} (2048x1536, GIMP3.2={gimp_ok})")


if __name__ == "__main__":
    build_atlas()
