"""Generate 2048x1536 photorealistic PBR atlases (Albedo, Normal, ORM) for #21 Archon Cygnus-4.

Atlas tile layout (4x3, 512x512 per tile; top-down PNG rows: [8..11], [4..7], [0..3]):
  0 CLOTH_SLATE     - Deep charcoal-slate diplomatic velvet/wool weave (cape & tabard exterior)
  1 CERAMIC_PEARL   - Satin pearl-ivory / cool alabaster ceramic-enamel armor plate with micro-bevels
  2 GOLD_BURNISHED  - Burnished imperial kintsugi gold (rims, seams, medallions, ear-wings)
  3 GOLD_MATTE_FACE - Warm satin antique-gold faceplate & heraldic forearm shield alloy
  4 SIGNAL_CYAN     - Luminous pale ice-cyan diplomatic optic visor (emissive tile)
  5 STEEL_SILVER    - Satin machined titanium-silver secondary armor plates & greaves
  6 UNDERSUIT_DARK  - Ribbed dark titanium-slate ballistic undersuit & mechanical joints
  7 GOLD_EMBROIDERY - Raised woven gold geometric diplomatic embroidery trim (cape/tabard borders)
  8 CERAMIC_KINTSUGI- Pearl-ivory ceramic armor with delicate inlaid burnished-gold kintsugi seams
  9 GLASS_VISOR     - Glossy deep obsidian-cyan tinted optical visor housing
 10 CLOTH_LINING    - Rich slate-indigo satin inner cloth lining (double-sided cape/flaps interior)
 11 TITANIUM_DARK   - Brushed dark gunmetal titanium accents, bezels & recessed hardware

Includes an automated GIMP 3.2 CLI look-dev pass (subtle micro-contrast & color polish)
when gimp-console-3.2.exe is available.

Run:
  C:\\temp\\Cosmic_Conflict\\.tools\\sunday-render\\Scripts\\python.exe -B paint_v21.py
"""
from math import cos, pi, sin
from pathlib import Path
import shutil
import subprocess

import time
import cv2
import numpy as np
from PIL import Image


TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"
GIMP_CONSOLE = Path(r"C:\Users\lakdu\AppData\Local\Programs\GIMP 3\bin\gimp-console-3.2.exe")


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_blur(arr, sigma):
    """Seamlessly tileable Gaussian blur via periodic wrap padding."""
    pad = max(4, int(round(sigma * 3.0)) + 2)
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _tile_fbm(rng, n, sigmas=(52.0, 22.0, 9.0, 3.2), weights=(0.44, 0.28, 0.18, 0.10)):
    """Seamlessly tileable multi-scale fBm noise normalized to roughly [-1, 1]."""
    acc = np.zeros((n, n), dtype=np.float64)
    for sigma, w in zip(sigmas, weights):
        white = rng.normal(0.0, 1.0, (n, n))
        band = _tile_blur(white, sigma)
        std = float(np.std(band))
        if std > 1e-6:
            band = band / std
        acc += w * band
    std = float(np.std(acc))
    return np.clip(acc / max(std * 1.8, 1e-6), -1.0, 1.0)


def _scratches(rng, n, count, len_range=(0.05, 0.20), width_range=(0.55, 1.25)):
    """Seamlessly tileable fine brushed/micro-scratch field in [0, 1]."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    field = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        su, sv = rng.uniform(0.0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        length = rng.uniform(n * len_range[0], n * len_range[1])
        width = rng.uniform(width_range[0], width_range[1])
        field += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.30, 0.90)
    return np.clip(field, 0.0, 1.0)


def _aniso_brush(rng, n, horizontal=True):
    """Seamlessly tileable directional brushed-metal micro-grain in [-1, 1]."""
    if horizontal:
        rows = _tile_blur(rng.normal(0.0, 1.0, (n, 8)), 0.75)
        img = cv2.resize(rows.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC).astype(np.float64)
    else:
        cols = _tile_blur(rng.normal(0.0, 1.0, (8, n)), 0.75)
        img = cv2.resize(cols.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC).astype(np.float64)
    std = float(np.std(img))
    return np.clip(img / max(std * 2.0, 1e-6), -1.0, 1.0)


def _kintsugi_veins(rng, n, macro, med):
    """Delicate tileable diplomatic kintsugi gold-inlay fracture & geometric panel-seam mask."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    u = x / float(n)
    v = y / float(n)

    # Subtle architectural ceramic panel join lines (refined double-tile grid with gentle bevels)
    panel_u = np.abs(np.sin(pi * u * 2.0))
    panel_v = np.abs(np.sin(pi * v * 2.0))
    panel_line = np.maximum(
        np.exp(-((panel_u / 0.016) ** 2)),
        np.exp(-((panel_v / 0.016) ** 2)),
    )

    # Delicate organic kintsugi gold seams (domain-warped zero-crossings)
    warp_a = np.sin(2.0 * pi * (u * 1.0 + v * 1.0) + 1.35 * macro + 0.35 * med)
    warp_b = np.sin(2.0 * pi * (u * 2.0 - v * 1.0) - 1.10 * macro + 0.30 * med)
    vein_a = np.exp(-((warp_a / 0.042) ** 2))
    vein_b = np.exp(-((warp_b / 0.036) ** 2)) * np.clip(0.5 + 0.8 * macro, 0.0, 1.0)

    seam = np.clip(np.maximum(panel_line * 0.72, np.maximum(vein_a * 0.92, vein_b * 0.78)), 0.0, 1.0)
    # Soft recessed groove shoulder around each gold inlay
    groove = _tile_blur(seam, 2.2)
    return seam, groove


def _height_to_normal_png(height, strength=2.4):
    """Convert top-down PNG heightfield in [0, 1] to OpenGL tangent-space normal RGB in [0, 1]."""
    dh_du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dv = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength
    nx = -dh_du
    ny = -dh_dv
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_tile(tile_idx, n=TILE):
    rng = np.random.default_rng(21000 + tile_idx * 379 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_fbm(rng, n, (56.0, 24.0, 10.0), (0.48, 0.34, 0.18))
    med = _tile_fbm(rng, n, (14.0, 6.0, 2.4), (0.44, 0.36, 0.20))
    fine = _tile_blur(rng.normal(0.0, 1.0, (n, n)), 0.85)
    fine = np.clip(fine / max(float(np.std(fine)) * 2.2, 1e-6), -1.0, 1.0)

    height = np.full((n, n), 0.5, dtype=np.float64)
    ao = np.ones((n, n), dtype=np.float64)
    rough = np.full((n, n), 0.60, dtype=np.float64)
    metallic = np.full((n, n), 0.02, dtype=np.float64)
    normal_strength = 2.2

    if tile_idx == 0:
        # CLOTH_SLATE: Deep charcoal-slate diplomatic velvet/wool (#2e333d)
        base = _rgb("2e333d")
        twill_a = np.sin(2.0 * pi * (u * 124.0 + v * 62.0) + 0.32 * med)
        twill_b = np.sin(2.0 * pi * (u * 62.0 - v * 124.0) + 0.28 * med)
        velvet_nap = 0.48 * twill_a + 0.24 * twill_b + 0.52 * fine
        drape = 0.58 * macro + 0.42 * np.sin(2.0 * pi * (u * 3.0 + 0.20 * macro) + 0.7 * v)
        height = 0.50 + 0.060 * velvet_nap + 0.125 * drape + 0.045 * med
        ao = np.clip(0.91 + 0.10 * drape + 0.035 * med - 0.05 * np.maximum(0.0, -macro), 0.68, 1.0)
        sheen = np.clip(drape * 0.35 + 0.20, 0.0, 0.45)
        tone = 0.96 + 0.08 * drape + 0.035 * med + 0.025 * velvet_nap
        color = base * tone[..., None] * ao[..., None] + sheen[..., None] * np.array([0.022, 0.026, 0.036])
        rough = np.clip(0.84 - 0.07 * sheen + 0.045 * med + 0.02 * fine, 0.70, 0.95)
        metallic[:] = 0.015
        normal_strength = 2.8

    elif tile_idx == 1:
        # CERAMIC_PEARL: Satin pearl-ivory / cool alabaster ceramic-enamel armor (#dfe1e5)
        base = _rgb("dfe1e5")
        brush = _aniso_brush(rng, n, horizontal=True)
        scuff = _scratches(rng, n, 18, (0.03, 0.12), (0.45, 0.85))
        # Subtle architectural micro-bevel seam lines (very fine ceramic join)
        seam_u = np.exp(-((np.abs(np.sin(pi * u * 2.0)) / 0.009) ** 2))
        seam_v = np.exp(-((np.abs(np.sin(pi * v * 2.0)) / 0.009) ** 2))
        panel_seam = np.maximum(seam_u, seam_v) * 0.42
        pearl = 0.5 + 0.5 * macro
        height = 0.54 + 0.018 * macro + 0.018 * brush - 0.075 * panel_seam - 0.035 * scuff + 0.009 * fine
        ao = np.clip(0.98 - 0.08 * panel_seam - 0.03 * scuff + 0.012 * macro, 0.84, 1.0)
        tone = 0.992 + 0.016 * macro + 0.014 * brush - 0.028 * panel_seam
        # Subtle warm ivory / cool silver pearlescent shift (sleek, never blotchy!)
        color = (
            base * tone[..., None] * ao[..., None]
            + (pearl - 0.5)[..., None] * np.array([0.012, 0.008, -0.008])
            + scuff[..., None] * np.array([0.026, 0.026, 0.028])
        )
        # Satin porcelain-enamel composite with crisp specular highlights
        rough = np.clip(0.26 + 0.05 * np.abs(med) - 0.05 * scuff + 0.07 * panel_seam + 0.012 * fine, 0.18, 0.44)
        metallic = np.clip(0.42 + 0.08 * pearl + 0.12 * scuff - 0.10 * panel_seam, 0.30, 0.64)
        normal_strength = 1.7

    elif tile_idx == 2:
        # GOLD_BURNISHED: Imperial kintsugi burnished gold (#d4a64e)
        base = _rgb("d4a64e")
        brush = _aniso_brush(rng, n, horizontal=True)
        scuff = _scratches(rng, n, 38, (0.04, 0.18), (0.50, 1.05))
        patina = np.clip(-macro * 0.42 + 0.24 * med, 0.0, 0.85)
        height = 0.52 + 0.04 * macro + 0.038 * brush - 0.09 * scuff + 0.012 * fine
        ao = np.clip(0.96 - 0.11 * patina - 0.05 * scuff, 0.74, 1.0)
        tone = 0.98 + 0.06 * macro + 0.032 * brush + 0.09 * scuff - 0.04 * patina
        color = base * tone[..., None] * ao[..., None] + scuff[..., None] * np.array([0.09, 0.07, 0.025])
        rough = np.clip(0.22 + 0.11 * patina - 0.07 * scuff + 0.02 * brush, 0.13, 0.44)
        metallic = np.clip(0.92 - 0.08 * patina + 0.04 * scuff, 0.78, 0.98)
        normal_strength = 2.0

    elif tile_idx == 3:
        # GOLD_MATTE_FACE: Warm satin antique-gold faceplate & forearm heraldic shield (#c89b4d)
        base = _rgb("c89b4d")
        brush_v = _aniso_brush(rng, n, horizontal=False)
        scuff = _scratches(rng, n, 26, (0.04, 0.14), (0.50, 1.0))
        patina = np.clip(-macro * 0.35 + 0.22 * med, 0.0, 0.75)
        # Subtle micro-fluted vertical chased texture for ceremonial faceplate/gauntlets
        flute = np.sin(2.0 * pi * u * 36.0 + 0.18 * macro) * 0.18
        height = 0.52 + 0.045 * macro + 0.035 * brush_v + 0.028 * flute - 0.07 * scuff + 0.012 * fine
        ao = np.clip(0.96 - 0.09 * patina - 0.04 * scuff + 0.02 * flute, 0.76, 1.0)
        tone = 0.98 + 0.055 * macro + 0.028 * brush_v + 0.02 * flute + 0.07 * scuff
        color = base * tone[..., None] * ao[..., None] + scuff[..., None] * np.array([0.07, 0.055, 0.02])
        rough = np.clip(0.29 + 0.09 * patina - 0.06 * scuff + 0.02 * fine, 0.18, 0.48)
        metallic = np.clip(0.86 - 0.07 * patina + 0.05 * scuff, 0.72, 0.95)
        normal_strength = 2.1

    elif tile_idx == 4:
        # SIGNAL_CYAN: Luminous pale ice-cyan diplomatic optic visor (#8cf2ff)
        base = _rgb("8cf2ff")
        scan = 0.5 + 0.5 * np.sin(2.0 * pi * v * 72.0)
        core = 0.5 + 0.5 * np.sin(2.0 * pi * u * 24.0)
        tone = 0.95 + 0.045 * scan + 0.02 * core + 0.015 * med
        color = base * tone[..., None] + scan[..., None] * np.array([0.04, 0.06, 0.06])
        height = 0.50 + 0.018 * scan
        ao[:] = 1.0
        rough[:] = 0.12
        metallic[:] = 0.06
        normal_strength = 0.45

    elif tile_idx == 5:
        # STEEL_SILVER: Satin machined titanium-silver armor plate (#bec5cf)
        base = _rgb("bec5cf")
        brush = _aniso_brush(rng, n, horizontal=True)
        scuff = _scratches(rng, n, 24, (0.04, 0.16), (0.45, 0.85))
        patina = np.clip(-macro * 0.28 + 0.16 * med, 0.0, 0.65)
        height = 0.52 + 0.024 * macro + 0.030 * brush - 0.07 * scuff + 0.010 * fine
        ao = np.clip(0.97 - 0.07 * patina - 0.04 * scuff, 0.82, 1.0)
        tone = 0.99 + 0.026 * macro + 0.026 * brush + 0.055 * scuff - 0.025 * patina
        color = base * tone[..., None] * ao[..., None] + scuff[..., None] * 0.038
        rough = np.clip(0.26 + 0.08 * patina - 0.07 * scuff + 0.020 * brush, 0.16, 0.46)
        metallic = np.clip(0.76 - 0.07 * patina + 0.08 * scuff, 0.62, 0.92)
        normal_strength = 1.9

    elif tile_idx == 6:
        # UNDERSUIT_DARK: Ribbed dark titanium-slate ballistic undersuit & mechanical joints (#1f242e)
        base = _rgb("1f242e")
        rib = np.sin(2.0 * pi * v * 48.0 + 0.12 * macro)
        hex_mesh = np.sin(2.0 * pi * (u * 56.0 + v * 28.0)) * np.cos(2.0 * pi * (u * 56.0 - v * 28.0))
        height = 0.50 + 0.13 * rib + 0.045 * hex_mesh + 0.05 * macro + 0.02 * fine
        ao = np.clip(0.91 + 0.08 * rib + 0.04 * macro, 0.68, 1.0)
        tone = 0.96 + 0.08 * rib + 0.04 * macro + 0.03 * hex_mesh
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.56 - 0.08 * rib + 0.06 * med + 0.02 * fine, 0.38, 0.76)
        metallic = np.clip(0.24 + 0.08 * np.maximum(0.0, rib), 0.14, 0.40)
        normal_strength = 3.0

    elif tile_idx == 7:
        # GOLD_EMBROIDERY: Raised woven gold geometric diplomatic embroidery (#cca04f)
        base = _rgb("cca04f")
        # Braided chevron & bullion thread relief
        braid_a = np.sin(2.0 * pi * (u * 44.0 + np.abs(((v * 10.0) % 1.0) - 0.5) * 14.0))
        braid_b = np.sin(2.0 * pi * (v * 68.0 + 0.25 * braid_a))
        key_band = np.exp(-((np.abs(np.sin(pi * v * 4.0)) - 0.18) / 0.09) ** 2)
        weave = 0.50 * braid_a + 0.35 * braid_b + 0.35 * key_band
        height = 0.50 + 0.14 * weave + 0.06 * macro + 0.02 * fine
        ao = np.clip(0.90 + 0.09 * weave + 0.04 * macro, 0.66, 1.0)
        tone = 0.97 + 0.09 * weave + 0.05 * macro + 0.03 * med
        color = base * tone[..., None] * ao[..., None] + np.maximum(0.0, weave)[..., None] * np.array([0.07, 0.05, 0.015])
        rough = np.clip(0.36 - 0.08 * np.maximum(0.0, weave) + 0.05 * med, 0.22, 0.56)
        metallic = np.clip(0.76 + 0.12 * np.maximum(0.0, weave), 0.58, 0.92)
        normal_strength = 3.2

    elif tile_idx == 8:
        # CERAMIC_KINTSUGI: Pearl-ivory ceramic armor with recessed burnished-gold kintsugi seams!
        ceramic_rgb = _rgb("e2e1dc")
        gold_rgb = _rgb("d4a44a")
        brush = _aniso_brush(rng, n, horizontal=True)
        seam, groove = _kintsugi_veins(rng, n, macro, med)
        pearl = 0.5 + 0.5 * macro

        # Ceramic surface with warm alabaster-pearl glow; crisp recessed gold kintsugi channels
        cer_tone = 0.985 + 0.035 * macro + 0.015 * brush
        cer_col = ceramic_rgb * cer_tone[..., None] + (pearl - 0.5)[..., None] * np.array([0.02, 0.014, -0.01])
        gold_col = gold_rgb * (0.98 + 0.08 * brush + 0.05 * macro)[..., None]

        # Micro-AO darkening right along the ceramic lip flanking each gold inlay
        lip_ao = np.clip(1.0 - 0.18 * np.clip(groove - seam * 0.75, 0.0, 1.0), 0.76, 1.0)
        color = (cer_col * lip_ao[..., None]) * (1.0 - seam[..., None]) + gold_col * seam[..., None]

        # Recessed kintsugi seam groove with slightly convex molten-gold bead inside!
        height = 0.56 + 0.03 * macro + 0.015 * brush - 0.18 * groove + 0.11 * seam + 0.01 * fine
        ao = np.clip(lip_ao * (0.97 + 0.02 * macro), 0.72, 1.0)
        # Dramatic ORM contrast: satin porcelain ceramic (rough ~0.27, metal ~0.32) vs burnished gold inlay (rough ~0.18, metal ~0.94)!
        rough = np.clip(
            (0.27 + 0.06 * np.abs(med)) * (1.0 - seam) + (0.18 + 0.04 * np.abs(brush)) * seam,
            0.14, 0.45,
        )
        metallic = np.clip(
            (0.32 + 0.08 * pearl) * (1.0 - seam) + 0.94 * seam,
            0.22, 0.97,
        )
        normal_strength = 2.6

    elif tile_idx == 9:
        # GLASS_VISOR: Deep glossy obsidian-cyan optical visor lens (#112634)
        base = _rgb("112634")
        coat = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.0 + v * 0.5 + 0.10 * macro))
        height = 0.50 + 0.008 * macro + 0.004 * fine
        ao[:] = 1.0
        color = base * (0.94 + 0.10 * coat + 0.04 * macro)[..., None] + coat[..., None] * np.array([0.012, 0.032, 0.044])
        rough = np.clip(0.06 + 0.02 * np.abs(macro), 0.04, 0.10)
        metallic[:] = 0.24
        normal_strength = 0.25

    elif tile_idx == 10:
        # CLOTH_LINING: Rich slate-indigo satin inner lining for Cape & Flaps (#212631)
        base = _rgb("212631")
        satin = np.sin(2.0 * pi * (u * 96.0 + v * 32.0) + 0.25 * med)
        drape = 0.65 * macro + 0.35 * med
        height = 0.50 + 0.04 * satin + 0.09 * drape + 0.015 * fine
        ao = np.clip(0.92 + 0.08 * drape, 0.72, 1.0)
        tone = 0.96 + 0.07 * drape + 0.025 * satin
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.72 + 0.06 * med - 0.03 * satin, 0.58, 0.86)
        metallic[:] = 0.04
        normal_strength = 1.9

    else:
        # TITANIUM_DARK (tile 11): Brushed dark gunmetal titanium accents & hardware (#4a525e)
        base = _rgb("4a525e")
        brush = _aniso_brush(rng, n, horizontal=True)
        scuff = _scratches(rng, n, 48, (0.05, 0.22), (0.50, 1.15))
        oil = np.clip(-macro * 0.42 + 0.25 * med, 0.0, 0.85)
        height = 0.52 + 0.045 * macro + 0.038 * brush - 0.14 * scuff + 0.014 * fine
        ao = np.clip(0.95 - 0.12 * oil - 0.07 * scuff, 0.68, 1.0)
        tone = 0.97 + 0.06 * macro + 0.035 * brush + 0.12 * scuff - 0.05 * oil
        color = base * tone[..., None] * ao[..., None] + scuff[..., None] * 0.07
        rough = np.clip(0.32 + 0.13 * oil - 0.10 * scuff + 0.025 * brush, 0.16, 0.56)
        metallic = np.clip(0.82 - 0.12 * oil + 0.08 * scuff, 0.58, 0.95)
        normal_strength = 2.4

    albedo = np.clip(color, 0.0, 1.0)
    orm = np.clip(np.dstack((ao, rough, metallic)), 0.0, 1.0)
    normal = np.clip(_height_to_normal_png(height, normal_strength), 0.0, 1.0)
    return albedo, orm, normal


def _gimp_lookdev_pass(path_albedo):
    """Run a non-destructive GIMP 3.2 CLI look-dev polish pass on the 2048x1536 albedo atlas.

    Applies a gentle GEGL unsharp-mask micro-detail crispness & subtle contrast polish
    while verifying exact 2048x1536 lossless PNG output.
    """
    if not GIMP_CONSOLE.is_file():
        print("GIMP_SKIP console not found", flush=True)
        return False

    tmp_out = path_albedo.with_name("v21_albedo_gimp.png")
    done_flag = path_albedo.with_name("v21_albedo_gimp.done")
    p_in = str(path_albedo).replace("\\", "/")
    p_out = str(tmp_out).replace("\\", "/")
    p_done = str(done_flag).replace("\\", "/")

    # GIMP 3.2 Python-Fu: load image, apply GEGL unsharp-mask + subtle brightness/contrast, save PNG
    py_script = (
        "from gi.repository import Gimp, Gio; "
        f"img = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path('{p_in}')); "
        "drw = img.get_layers()[0]; "
        "flt = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'lookdev-micro-crisp'); "
        "cfg = flt.get_config(); "
        "cfg.set_property('std-dev', 1.0); "
        "cfg.set_property('scale', 0.30); "
        "cfg.set_property('threshold', 0.01); "
        "drw.merge_filter(flt); "
        "drw.brightness_contrast(0.006, 0.024); "
        f"Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path('{p_out}')); "
        "img.delete(); "
        f"open('{p_done}', 'w').write('ok')"
    )
    for f in (tmp_out, done_flag):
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
        deadline = time.monotonic() + 75.0
        while time.monotonic() < deadline:
            if done_flag.is_file():
                # Give GIMP a brief moment to exit cleanly, then terminate if Windows event loop lingers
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
        if tmp_out.is_file() and done_flag.is_file():
            im = Image.open(tmp_out)
            size = im.size
            im.close()
            done_flag.unlink(missing_ok=True)
            if size == (TILE * 4, TILE * 3):
                shutil.move(str(tmp_out), str(path_albedo))
                print(f"GIMP_LOOKDEV_OK {size[0]}x{size[1]} -> {path_albedo}", flush=True)
                return True
            tmp_out.unlink(missing_ok=True)
        print("GIMP_LOOKDEV_WARN output not produced", flush=True)
    except Exception as exc:
        if proc is not None and proc.poll() is None:
            proc.kill()
        for f in (tmp_out, done_flag):
            try:
                f.unlink(missing_ok=True)
            except OSError:
                pass
        print(f"GIMP_LOOKDEV_ERR {exc}", flush=True)
    return False


def _save_rgb(arr, path):
    img = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB")
    img.save(path, format="PNG", optimize=True)


def build(out_dir=None, run_gimp=True):
    if out_dir is None:
        out_dir = OUT_DIR
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    albedo_tiles, orm_tiles, normal_tiles = [], [], []
    for idx in range(12):
        a, o, nm = _make_tile(idx, TILE)
        albedo_tiles.append(a)
        orm_tiles.append(o)
        normal_tiles.append(nm)

    # Top-down PNG row order matches glTF UV flip: top=(8..11), mid=(4..7), bottom=(0..3)
    albedo = np.vstack([np.hstack(albedo_tiles[r:r + 4]) for r in (8, 4, 0)])
    orm = np.vstack([np.hstack(orm_tiles[r:r + 4]) for r in (8, 4, 0)])
    normal = np.vstack([np.hstack(normal_tiles[r:r + 4]) for r in (8, 4, 0)])

    p_albedo = out_dir / "v21_albedo.png"
    p_orm = out_dir / "v21_orm.png"
    p_normal = out_dir / "v21_normal.png"

    _save_rgb(albedo, p_albedo)
    _save_rgb(orm, p_orm)
    _save_rgb(normal, p_normal)

    if run_gimp:
        _gimp_lookdev_pass(p_albedo)

    print(f"V21_PBR_BUILT {albedo.shape[1]}x{albedo.shape[0]} -> {out_dir}", flush=True)


if __name__ == "__main__":
    build()
