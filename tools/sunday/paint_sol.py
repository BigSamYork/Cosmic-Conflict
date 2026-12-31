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

import cv2
import numpy as np
from PIL import Image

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


def _height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_tile(name: str, n: int = TILE):
    p = NANO_DIR / name
    if not p.is_file():
        return None, None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 16.0)
    detail = luma - low
    std = float(np.std(detail))
    norm_detail = np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)
    return arr, norm_detail


def _voronoi_crackle(rng, n: int, grid_res: int, jitter: float = 0.42, warp_x=None, warp_y=None) -> np.ndarray:
    """Fast tileable Worley F2-F1 cellular crackle field in [0, 1] (0 at deep fissures, 1 inside islands)."""
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)
    if warp_x is not None:
        u = (u + warp_x) % 1.0
    if warp_y is not None:
        v = (v + warp_y) % 1.0

    gu = u * grid_res
    gv = v * grid_res
    ix = np.floor(gu).astype(np.int32)
    iy = np.floor(gv).astype(np.int32)
    fx = gu - ix
    fy = gv - iy

    pts_x = rng.uniform(0.5 - jitter, 0.5 + jitter, (grid_res, grid_res))
    pts_y = rng.uniform(0.5 - jitter, 0.5 + jitter, (grid_res, grid_res))

    d1 = np.full((n, n), 1e9, dtype=np.float64)
    d2 = np.full((n, n), 1e9, dtype=np.float64)

    for oy in (-1, 0, 1):
        ny_idx = (iy + oy) % grid_res
        for ox in (-1, 0, 1):
            nx_idx = (ix + ox) % grid_res
            dx = (ox + pts_x[ny_idx, nx_idx]) - fx
            dy = (oy + pts_y[ny_idx, nx_idx]) - fy
            dist = np.sqrt(dx * dx + dy * dy + 1e-10)
            closer = dist < d1
            d2 = np.where(closer, d1, np.minimum(d2, dist))
            d1 = np.where(closer, dist, d1)

    edge = np.clip((d2 - d1) * 2.2, 0.0, 1.0)
    return edge


def _pachyderm_hide_base(rng, n: int, u, v, macro, med, fine, micro, le_det):
    """Multi-scale photorealistic elephant dermis: fine crisscross skin-grain, soft micro-fissures & pores."""
    wx = 0.018 * macro + 0.006 * med
    wy = 0.018 * np.roll(macro, n // 3, axis=1) + 0.006 * np.roll(med, n // 5, axis=0)

    # Fine authentic elephant skin micro-network (NOT oversized lizard/mud polygons!)
    c_coarse = _voronoi_crackle(rng, n, 30, 0.44, wx, wy)
    c_med = _voronoi_crackle(rng, n, 62, 0.42, wx * 0.6, wy * 0.6)
    c_fine = _voronoi_crackle(rng, n, 112, 0.40, wx * 0.3, wy * 0.3)

    # Soft organic skin creases (subtle feathered valleys, never harsh black wireframe lines!)
    fissure_coarse = np.exp(-((c_coarse / 0.19) ** 2))
    fissure_med = np.exp(-((c_med / 0.22) ** 2))
    fissure_fine = np.exp(-((c_fine / 0.24) ** 2))

    # Softly domed leathery dermal micro-pads
    islands = (
        0.48 * np.sqrt(np.clip(c_coarse, 0.0, 1.0))
        + 0.32 * np.sqrt(np.clip(c_med, 0.0, 1.0))
        + 0.20 * np.sqrt(np.clip(c_fine, 0.0, 1.0))
    )
    fissure = np.clip(0.55 * fissure_coarse + 0.34 * fissure_med + 0.22 * fissure_fine, 0.0, 1.0)

    pebble = le_det if le_det is not None else fine
    # Natural horizontal weathered elephant skin tension wrinkles
    striations = (
        0.65 * np.sin(2.0 * pi * (v * 14.0 + 0.22 * macro) + 0.45 * np.sin(2.0 * pi * u * 3.0))
        + 0.35 * np.sin(2.0 * pi * (v * 29.0 - 0.16 * med) + 0.30 * np.cos(2.0 * pi * u * 5.0))
    )
    striation_groove = np.exp(-(((striations + 0.80) / 0.42) ** 2))

    return islands, fissure, striation_groove, pebble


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

    # Shared Sol Brega warm charcoal-violet pachyderm palette (100% faithful to sol.png!)
    hide_base = _rgb("72657c")     # Signature warm charcoal-violet pachyderm hide
    hide_hi = _rgb("8a7f94")       # Dusty weathered ash-lavender dermal highlight
    hide_crevice = _rgb("3d3346")  # Soft deep plum-slate fold/crease shadow (organic, never black!)
    hide_warm = _rgb("7c6975")     # Subtle warm subsurface mauve-taupe cheek mottling
    hide_dust = _rgb("8d8590")     # Subtle freight-deck dry mineral dust

    if tile_id == 0:
        # HERO Tile 0: Pachyderm Head & Cheek Dermis (fine organic elephant skin + soft pores!)
        islands, fissure, stria, pebble = _pachyderm_hide_base(rng, n, u, v, macro, med, fine, micro, le_det)

        mottle_w = np.clip(0.32 + 0.34 * macro, 0.0, 0.62)
        color = hide_base * (1.0 - mottle_w[..., None] * 0.42) + hide_warm * (mottle_w[..., None] * 0.42)

        # Gentle organic leather micro-shading (let 3D sculpt + normal map drive dramatic lighting!)
        hi_w = np.clip(0.24 * np.maximum(0.0, islands - 0.45) + 0.14 * np.maximum(0.0, pebble), 0.0, 0.34)
        cr_w = np.clip(0.34 * fissure + 0.22 * stria, 0.0, 0.44)
        dust_w = np.clip(0.14 * (1.0 - fissure) * np.maximum(0.0, med + 0.25), 0.0, 0.16)

        color = color * (1.0 - hi_w[..., None]) + hide_hi * hi_w[..., None]
        color = color * (1.0 - cr_w[..., None]) + hide_crevice * cr_w[..., None]
        color = color * (1.0 - dust_w[..., None]) + hide_dust * dust_w[..., None]

        height = np.clip(
            0.54 + 0.18 * islands - 0.22 * fissure - 0.14 * stria + 0.10 * pebble + 0.04 * macro + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.97 - 0.20 * fissure - 0.12 * stria + 0.04 * islands, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.79 + 0.09 * fissure + 0.04 * med - 0.05 * hi_w + 0.02 * fine, 0.68, 0.94)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.0

    elif tile_id == 1:
        # HERO Tile 1: Trunk Transverse-Fold Dermis (v=0 seamless root -> v=1 nostril tip!)
        islands, fissure, _, pebble = _pachyderm_hide_base(rng, n, u, v, macro, med, fine, micro, le_det)

        body_v = np.clip(v / 0.914, 0.0, 1.0)
        # Smooth organic ramp at root (v = 0.00..0.15) so trunk root blends invisibly into forehead & cheeks!
        fold_env = np.clip((v - 0.01) / 0.14, 0.0, 1.0) * np.clip((0.92 - v) / 0.06, 0.0, 1.0)
        fold_phase = 2.0 * pi * 20.0 * body_v + 0.40 * np.sin(2.0 * pi * u) + 0.28 * macro
        fold_wave = np.cos(fold_phase)
        fold_valley = np.clip((-fold_wave - 0.10) / 0.90, 0.0, 1.0) ** 1.45 * fold_env
        fold_crest = np.clip((fold_wave - 0.16) / 0.84, 0.0, 1.0) * fold_env

        sub_valley = np.exp(-(((np.cos(fold_phase * 2.0 + 0.5 * med) + 0.88) / 0.28) ** 2)) * fold_env * 0.30

        # Soft mucosal dusty-mauve / warm-charcoal coloration inside rolled tip & nostrils (v > 0.90)
        tip_mask = np.clip((v - 0.89) / 0.08, 0.0, 1.0)
        nostril_deep = np.clip((v - 0.945) / 0.045, 0.0, 1.0)
        tip_mauve = _rgb("5f4d5d")
        nostril_dark = _rgb("251d28")

        mottle_w = np.clip(0.28 + 0.30 * macro, 0.0, 0.54)
        color = hide_base * (1.0 - mottle_w[..., None] * 0.38) + hide_warm * (mottle_w[..., None] * 0.38)

        hi_w = np.clip(0.24 * fold_crest + 0.18 * np.maximum(0.0, islands - 0.48) + 0.12 * np.maximum(0.0, pebble), 0.0, 0.40)
        cr_w = np.clip(0.56 * fold_valley + 0.28 * fissure + 0.24 * sub_valley, 0.0, 0.68)

        color = color * (1.0 - hi_w[..., None]) + hide_hi * hi_w[..., None]
        color = color * (1.0 - cr_w[..., None]) + hide_crevice * cr_w[..., None]
        color = color * (1.0 - tip_mask[..., None] * 0.60) + tip_mauve * (tip_mask[..., None] * 0.60)
        color = color * (1.0 - nostril_deep[..., None] * 0.85) + nostril_dark * (nostril_deep[..., None] * 0.85)

        height = np.clip(
            0.54 + 0.22 * fold_crest - 0.30 * fold_valley - 0.14 * fissure - 0.08 * sub_valley
            + 0.12 * islands + 0.08 * pebble + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.97 - 0.34 * fold_valley - 0.16 * fissure - 0.10 * sub_valley - 0.32 * nostril_deep, 0.46, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(
            0.78 + 0.11 * fold_valley + 0.06 * fissure - 0.07 * fold_crest - 0.18 * tip_mask + 0.03 * med,
            0.54, 0.95,
        )
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.6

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
        # HERO Tile 3: Weathered Ear Pinna Vascular Dermis (u=0 root -> u=1 outer rim, v=0 bottom -> v=1 top!)
        islands, fissure, _, pebble = _pachyderm_hide_base(rng, n, u, v, macro, med, fine, micro, le_det)

        # Organic radiating vascular veins fanning from ear root (u=0.05, v=0.52) across the pinna!
        du = u - 0.02
        dv = v - 0.52
        rad = np.sqrt(du * du + dv * dv + 1e-6)
        ang = np.arctan2(dv, np.maximum(du, 0.01))

        vein_field = np.zeros((n, n), dtype=np.float64)
        # 7 primary meandering veins with secondary bifurcations
        for k, base_ang in enumerate((-0.92, -0.58, -0.26, 0.02, 0.30, 0.62, 0.96)):
            wiggle = 0.055 * np.sin(rad * 11.0 + k * 1.9) + 0.028 * macro
            a_diff = np.abs(ang - (base_ang + wiggle))
            # Vein width narrows gracefully toward the outer ear margin
            width = (0.016 + 0.012 * (1.0 - np.clip(rad, 0.0, 1.0))) / np.maximum(rad + 0.18, 0.18)
            primary = np.exp(-((a_diff / np.maximum(width, 0.014)) ** 2))
            # Secondary fork splitting outward past rad > 0.38
            fork_sign = 1.0 if k % 2 == 0 else -1.0
            fork_ang = base_ang + wiggle + fork_sign * 0.16 * np.clip((rad - 0.36) / 0.45, 0.0, 1.0)
            fork = np.exp(-(((ang - fork_ang) / np.maximum(width * 0.72, 0.011)) ** 2)) * np.clip((rad - 0.34) / 0.14, 0.0, 1.0)
            vein_field = np.maximum(vein_field, np.clip(primary + 0.68 * fork, 0.0, 1.0))

        # Fade veins cleanly at the very root and outer rim margin
        vein_env = np.clip((rad - 0.08) / 0.12, 0.0, 1.0) * np.clip((0.92 - u) / 0.16, 0.0, 1.0)
        veins = vein_field * vein_env

        # Inner concha is richer dark plum-charcoal (honoring sol.png's dark inner ear!), blending to lighter dusty charcoal-violet at root & outer helical rim!
        concha_dark = _rgb("43374c")
        vein_tint = _rgb("81758c")
        rim_tint = _rgb("7b6f86")

        inner_mask = np.clip(np.sin(np.clip(u, 0.0, 1.0) * pi) ** 0.72 * np.sin(np.clip(v, 0.0, 1.0) * pi) ** 0.55, 0.0, 1.0)
        rim_mask = np.clip((u - 0.78) / 0.22, 0.0, 1.0)

        color = hide_base * (1.0 - inner_mask[..., None] * 0.74) + concha_dark * (inner_mask[..., None] * 0.74)
        color = color * (1.0 - rim_mask[..., None] * 0.50) + rim_tint * (rim_mask[..., None] * 0.50)
        color = color * (1.0 - veins[..., None] * 0.56) + vein_tint * (veins[..., None] * 0.56)

        hi_w = np.clip(0.18 * np.maximum(0.0, islands - 0.48) + 0.24 * veins, 0.0, 0.42)
        cr_w = np.clip(0.30 * fissure, 0.0, 0.38)
        color = color * (1.0 - hi_w[..., None] * 0.45) + hide_hi * (hi_w[..., None] * 0.45)
        color = color * (1.0 - cr_w[..., None]) + hide_crevice * cr_w[..., None]

        height = np.clip(
            0.50 + 0.32 * veins + 0.14 * islands - 0.16 * fissure + 0.08 * pebble + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.96 - 0.18 * fissure - 0.14 * inner_mask + 0.08 * veins, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.80 + 0.08 * fissure - 0.06 * veins + 0.03 * med, 0.68, 0.95)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.2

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
        # Heavy Weathered Brow Ridge & Eyelid Margin Dermis (harmonized deeper charcoal-plum-umber pachyderm hide!)
        islands, fissure, stria, pebble = _pachyderm_hide_base(rng, n, u, v, macro, med, fine, micro, le_det)

        brow_base = _rgb("4f4255")
        brow_hi = _rgb("685b70")
        brow_deep = _rgb("2d2433")
        brow_umber = _rgb("54444a")

        mottle_w = np.clip(0.35 + 0.32 * macro, 0.0, 0.65)
        color = brow_base * (1.0 - mottle_w[..., None] * 0.45) + brow_umber * (mottle_w[..., None] * 0.45)

        hi_w = np.clip(0.24 * np.maximum(0.0, islands - 0.44) + 0.12 * np.maximum(0.0, pebble), 0.0, 0.34)
        cr_w = np.clip(0.36 * fissure + 0.22 * stria, 0.0, 0.46)

        color = color * (1.0 - hi_w[..., None]) + brow_hi * hi_w[..., None]
        color = color * (1.0 - cr_w[..., None]) + brow_deep * cr_w[..., None]

        height = np.clip(
            0.52 + 0.18 * islands - 0.22 * fissure - 0.14 * stria + 0.10 * pebble + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.96 - 0.22 * fissure - 0.12 * stria, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.80 + 0.09 * fissure + 0.04 * med - 0.05 * hi_w, 0.68, 0.95)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.1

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
        # Ribbed Dark-Slate Pressure Collar & Fluted Shoulder-Mantle Leather-Canvas
        slate_base = _rgb("36404d")
        slate_hi = _rgb("576577")
        slate_dark = _rgb("1b2027")

        rib = np.sin(2.0 * pi * v * 26.0 + 0.18 * macro)
        det = 0.55 * (le_det if le_det is not None else med) + 0.45 * (wo_det if wo_det is not None else fine)

        hi_w = np.clip(0.28 * np.maximum(0.0, rib) + 0.22 * np.maximum(0.0, det), 0.0, 0.48)
        dk_w = np.clip(0.40 * np.maximum(0.0, -rib) + 0.26 * np.maximum(0.0, -det), 0.0, 0.58)

        color = slate_base * (1.0 - dk_w[..., None]) + slate_dark * dk_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + slate_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.18 * rib + 0.18 * det + 0.06 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.92 - 0.22 * np.maximum(0.0, -rib) + 0.04 * det, 0.56, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.16 * dk_w - 0.12 * hi_w + 0.03 * np.abs(med), 0.36, 0.84)
        metal = np.full((n, n), 0.16, dtype=np.float64)
        nstr = 3.2

    elif tile_id == 10:
        # HERO Tile 10: Aged Striated Elephant Ivory Tusks (v=0 gum-line collar -> v=1 burnished ivory tip!)
        ivory_base = _rgb("e8d8b6")
        ivory_tip = _rgb("f6ecd6")
        ivory_root = _rgb("8d6d46")
        ivory_groove = _rgb("9e8058")

        # Longitudinal dentin growth striations along v (wrapping around u)
        stria_major = np.sin(2.0 * pi * (u * 22.0 + 0.08 * macro)) * 0.55 + np.sin(2.0 * pi * (u * 53.0 - 0.05 * med)) * 0.45
        # Subtle concentric transverse growth rings along tusk length v
        growth_rings = np.sin(2.0 * pi * (v * 14.0 + 0.12 * macro)) * 0.5 + 0.5
        # Occasional fine hairline longitudinal weathering cracks
        cracks = np.exp(-(((np.sin(2.0 * pi * (u * 7.0 + 0.18 * macro))) / 0.045) ** 2)) * np.clip(1.0 - v * 0.75, 0.2, 1.0)

        # Mineralized dark amber-brown gum-line collar near v = 0..0.20, bright burnished tip near v = 0.82..1.0
        root_w = np.clip((0.24 - v) / 0.24, 0.0, 1.0) ** 1.35
        tip_w = np.clip((v - 0.74) / 0.26, 0.0, 1.0) ** 1.15
        groove_w = np.clip(0.30 * np.maximum(0.0, -stria_major) + 0.48 * cracks + 0.14 * (1.0 - growth_rings), 0.0, 0.68)

        color = ivory_base * (1.0 - root_w[..., None] * 0.76) + ivory_root * (root_w[..., None] * 0.76)
        color = color * (1.0 - tip_w[..., None] * 0.68) + ivory_tip * (tip_w[..., None] * 0.68)
        color = color * (1.0 - groove_w[..., None] * 0.42) + ivory_groove * (groove_w[..., None] * 0.42)

        height = np.clip(
            0.54 + 0.14 * stria_major + 0.05 * growth_rings - 0.24 * cracks + 0.03 * macro + 0.012 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.97 - 0.22 * cracks - 0.16 * root_w - 0.06 * groove_w, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.38 + 0.20 * root_w - 0.14 * tip_w + 0.10 * cracks + 0.03 * np.abs(med), 0.22, 0.68)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.4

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
