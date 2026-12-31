"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Star-Shard Crystal,
Multi-Settlement Patchwork Armor & Royal Battle-Cloth PBR atlas for Voyager #20 General Ignis
("The Star-Shard Champion").

Team 1 — Atelier Solaris (Marcus Korr):
"Each shard of armour came from a different settlement under the general's protection."

Produces:
  tools/sunday/textures/v20_albedo.png  (sRGB base color with micro-AO, GIMP 3.2 GEGL look-dev polished)
  tools/sunday/textures/v20_normal.png  (OpenGL tangent-space normal map — crystal cleavage + alloy + wool twill)
  tools/sunday/textures/v20_orm.png     (R=AO, G=Roughness, B=Metallic)

Blends all 4 seamless Nano Banana Pro PBR tiles from textures/nano_banana/:
  - pbr_wool_twill.png       -> War-skirt panels, sash, royal slate-blue cape, lining & gold-embroidered trim
  - pbr_brushed_titanium.png -> Multi-settlement pearl-silver & steel-slate forged star-shard armor plates
  - pbr_hammered_brass.png   -> Champagne-gold crown crest, inlaid settlement seam-welds & warm pewter-bronze shards
  - pbr_saddle_leather.png   -> Deep indigo-obsidian joint seals, recessed orbital housing & boot sole trim

Atlas layout (Blender bottom-to-top before PNG flip, 4x3 grid of 512px tiles):
  Row 0 (tiles 0..3):
    0 = SHARD_PEARL         : Luminous pearl-ivory & frost-silver settlement star-shard armor plate
    1 = SHARD_SLATE         : Cool steel-slate & pale-lavender settlement star-shard armor plate
    2 = GOLD_SEAM           : Champagne-gold & hammered brass crown crest & inlaid settlement seam-welds
    3 = ASTRAL_CRYSTAL_BODY : Radiant ice-cyan & sapphire crystalline astral energy-body (neck/abs/arms/legs)
  Row 1 (tiles 4..7):
    4 = STAR_CORE_GLOW      : EMISSIVE radiant diamond star-shard cyan-white glow (chest core, Gaze optics, runes)
    5 = HELM_CRYSTAL        : Faceted sapphire-cyan to pearlescent helm & crown crystal spires
    6 = DARK_JOINTS         : Deep indigo-obsidian recessed orbital visor housing, joint under-seals & soles
    7 = SKIRT_CLOTH         : Weathered warm silver-taupe / pewter-stone woven battle-cloth (Flap0/1 & Sash)
  Row 2 (tiles 8..11):
    8 = CAPE_ROYAL          : Sweeping royal slate-blue champion battle mantle cloth (Cape outer)
    9 = SHARD_BRONZE_SLATE  : Warm hammered pewter-bronze / rose-slate settlement armor shard (patchwork variety)
   10 = LINING_TWILL        : Deep royal-indigo woven battle-cloth inner lining (Cape / Flap / Sash reverse)
   11 = GOLD_BORDER_BAND    : Royal slate-blue & champagne-gold geometric star-shard embroidered hem trim band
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


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16)):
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


def _blur_wrap(arr, sigma):
    pad = max(4, int(sigma * 3.0 + 1))
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _height_to_normal(height, strength=2.8):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_luma(name, n=TILE, blur_sigma=14.0):
    """Load a seamless Nano Banana Pro PBR tile as zero-mean normalized detail in [-1, 1]."""
    p = NANO_DIR / name
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, blur_sigma)
    detail = luma - low
    std = float(np.std(detail))
    return np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)


def _crystal_voronoi_facets(rng, u, v, n_pts=16, aniso_x=1.0, aniso_y=1.0):
    """Seamless periodic Voronoi crystalline cleavage facet field."""
    pts_x = rng.uniform(0.0, 1.0, n_pts)
    pts_y = rng.uniform(0.0, 1.0, n_pts)
    slp_x = rng.uniform(-1.25, 1.25, n_pts)
    slp_y = rng.uniform(-1.25, 1.25, n_pts)
    tones = rng.uniform(0.0, 1.0, n_pts)

    d1 = np.full_like(u, 1e9)
    d2 = np.full_like(u, 1e9)
    best_dx = np.zeros_like(u)
    best_dy = np.zeros_like(u)
    best_idx = np.zeros(u.shape, dtype=np.int32)

    for k in range(n_pts):
        dx = ((u - pts_x[k] + 0.5) % 1.0) - 0.5
        dy = ((v - pts_y[k] + 0.5) % 1.0) - 0.5
        dist = np.sqrt((dx * aniso_x) ** 2 + (dy * aniso_y) ** 2)
        closer1 = dist < d1
        d2 = np.where(closer1, d1, np.minimum(d2, dist))
        d1 = np.where(closer1, dist, d1)
        best_dx = np.where(closer1, dx, best_dx)
        best_dy = np.where(closer1, dy, best_dy)
        best_idx = np.where(closer1, k, best_idx)

    border_dist = np.maximum(0.0, d2 - d1)
    edge_mask = np.exp(-((border_dist / 0.0085) ** 2))
    bevel_hi = np.exp(-((border_dist / 0.0155) ** 2))
    plane_val = slp_x[best_idx] * best_dx + slp_y[best_idx] * best_dy
    plane_h = np.clip(0.50 + 2.05 * plane_val + 0.045 * bevel_hi, 0.0, 1.0)
    cell_tone = tones[best_idx]
    return plane_h, edge_mask, bevel_hi, cell_tone


def _energy_veins(u, v, macro, med, freq=3.0, sharpness=0.044):
    """Crisp glowing internal crystalline energy fractures."""
    w1 = np.sin(2.0 * pi * (u * freq + v * (freq * 0.65) + 0.38 * macro + 0.12 * med))
    w2 = np.cos(2.0 * pi * (u * (freq * 0.65) - v * freq - 0.34 * macro + 0.11 * med))
    v1 = np.exp(-((w1 / sharpness) ** 2))
    v2 = np.exp(-((w2 / (sharpness * 1.15)) ** 2)) * 0.68
    vein = np.clip(np.maximum(v1, v2) + 0.32 * v1 * v2, 0.0, 1.0)
    halo = np.clip(
        np.exp(-((w1 / (sharpness * 4.0)) ** 2)) * 0.55
        + np.exp(-((w2 / (sharpness * 4.2)) ** 2)) * 0.35,
        0.0, 1.0,
    )
    return vein, halo


def _make_tile(tile_id, nano, n=TILE):
    rng = np.random.default_rng(20000 + tile_id * 359 + 73)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    wool = nano.get("wool")
    ti = nano.get("ti")
    brass = nano.get("brass")
    leather = nano.get("leather")

    if tile_id == 0:
        # Tile 0: SHARD_PEARL — Luminous Pearl-Ivory & Frost-Silver Settlement Star-Shard Armor!
        # Calibrated ceramic-crystal metallic (0.28..0.44) so it stays bright & gleaming in dark cantina lighting!
        pearl = _rgb("e4e5ee")
        frost_hi = _rgb("fbfcff")
        cool_slate = _rgb("b4bbd0")
        warm_ivory = _rgb("eee5d4")
        gold_seam = _rgb("ebd092")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=12, aniso_x=1.15, aniso_y=0.90)
        ti_d = ti if ti is not None else np.sin(2.0 * pi * (v * 84.0 + 0.12 * macro)) * 0.35

        warm_w = np.clip(0.14 + 0.22 * ctone + 0.08 * macro, 0.0, 0.38)
        deep_w = np.clip(0.24 * (1.0 - plane_h), 0.0, 0.32)
        hi_w = np.clip(0.38 * np.maximum(0.0, plane_h - 0.50) * 2.0 + 0.36 * bevel_h, 0.0, 0.64)
        weld_mask = edge_m * np.clip(0.45 + 0.55 * macro, 0.0, 1.0) * 0.42

        color = pearl * (1.0 - warm_w[..., None]) + warm_ivory * warm_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + cool_slate * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_hi * hi_w[..., None]
        color = color * (1.0 - weld_mask[..., None]) + gold_seam * weld_mask[..., None]
        color = np.clip(color * (1.0 + 0.038 * ti_d)[..., None], 0.0, 1.0)

        height = np.clip(0.50 + 0.34 * (plane_h - 0.50) + 0.055 * ti_d - 0.06 * edge_m + 0.008 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.06 * edge_m - 0.05 * (1.0 - plane_h) + 0.04 * bevel_h, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.20 + 0.07 * edge_m - 0.04 * ti_d + 0.025 * np.abs(med), 0.12, 0.36)
        metal = np.clip(0.30 + 0.14 * bevel_h + 0.14 * weld_mask, 0.20, 0.54)
        nstr = 2.6

    elif tile_id == 1:
        # Tile 1: SHARD_SLATE — Cool Silver-Lavender & Steel-Slate Settlement Armor Shard (20.jpg greaves/pauldron trim!)
        slate = _rgb("aeb6ce")
        lavender_hi = _rgb("e0e6f8")
        steel_deep = _rgb("7882a2")
        ice_bevel = _rgb("eef4ff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=14, aniso_x=0.95, aniso_y=1.15)
        ti_d = ti if ti is not None else np.sin(2.0 * pi * (u * 78.0 + 0.14 * macro)) * 0.35

        deep_w = np.clip(0.30 * (1.0 - plane_h), 0.0, 0.38)
        hi_w = np.clip(0.34 * ctone + 0.32 * bevel_h, 0.0, 0.58)
        color = slate * (1.0 - deep_w[..., None]) + steel_deep * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + lavender_hi * hi_w[..., None]
        color = color * (1.0 - 0.26 * bevel_h[..., None]) + ice_bevel * (0.26 * bevel_h[..., None])
        color = np.clip(color * (1.0 + 0.045 * ti_d)[..., None], 0.0, 1.0)

        height = np.clip(0.50 + 0.36 * (plane_h - 0.50) + 0.065 * ti_d - 0.07 * edge_m + 0.008 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.07 * edge_m - 0.05 * (1.0 - plane_h) + 0.04 * bevel_h, 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.22 + 0.08 * edge_m - 0.05 * ti_d + 0.025 * np.abs(med), 0.13, 0.38)
        metal = np.clip(0.38 + 0.14 * bevel_h, 0.26, 0.58)
        nstr = 2.8

    elif tile_id == 2:
        # Tile 2: GOLD_SEAM — Champagne-Gold & Forged Brass Crown Crest & Inlaid Seam-Welds (pbr_hammered_brass!)
        gold = _rgb("e8ce92")
        bright_gold = _rgb("fff4d8")
        aged_bronze = _rgb("b08e56")

        br_d = brass if brass is not None else _tile_noise(rng, n, (6, 12, 24))
        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=10)

        deep_w = np.clip(0.22 * np.maximum(0.0, -br_d) + 0.14 * (1.0 - plane_h), 0.0, 0.34)
        hi_w = np.clip(0.34 * np.maximum(0.0, br_d) + 0.30 * bevel_h, 0.0, 0.58)
        color = gold * (1.0 - deep_w[..., None]) + aged_bronze * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + bright_gold * hi_w[..., None]

        height = np.clip(0.50 + 0.16 * br_d + 0.16 * (plane_h - 0.50) + 0.01 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.07 * np.maximum(0.0, -br_d), 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.20 + 0.09 * np.maximum(0.0, -br_d) + 0.03 * np.abs(med), 0.11, 0.36)
        metal = np.clip(0.76 + 0.10 * bevel_h, 0.62, 0.90)
        nstr = 2.6

    elif tile_id == 3:
        # Tile 3: ASTRAL_CRYSTAL_BODY — Radiant Ice-Cyan & Sapphire Crystalline Astral Body (20.jpg neck/abs/arms/hands!)
        # Luminous translucent-feeling glacial sapphire-cyan crystal with crisp bright internal energy veins!
        sapphire = _rgb("54b8f0")
        ice_cyan = _rgb("9cecff")
        deep_azure = _rgb("2c74ba")
        white_vein = _rgb("ecfeff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=15, aniso_x=1.2, aniso_y=0.85)
        vein, halo = _energy_veins(u, v, macro, med, freq=3.0, sharpness=0.042)

        cyan_w = np.clip(0.36 + 0.36 * ctone + 0.16 * macro, 0.0, 0.72)
        deep_w = np.clip(0.30 * (1.0 - plane_h), 0.0, 0.38)
        hi_w = np.clip(0.42 * bevel_h + 0.34 * np.maximum(0.0, plane_h - 0.50) * 2.0, 0.0, 0.66)

        color = sapphire * (1.0 - cyan_w[..., None]) + ice_cyan * cyan_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + deep_azure * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + white_vein * hi_w[..., None]
        glow_w = np.clip(0.74 * vein + 0.24 * halo, 0.0, 0.86)
        color = color * (1.0 - glow_w[..., None]) + white_vein * glow_w[..., None]

        height = np.clip(plane_h - 0.08 * vein + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.99 - 0.05 * (1.0 - plane_h) + 0.04 * bevel_h, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.11 + 0.06 * edge_m + 0.03 * vein, 0.07, 0.24)
        metal = np.clip(0.20 + 0.14 * bevel_h, 0.12, 0.42)
        nstr = 3.4

    elif tile_id == 4:
        # Tile 4: STAR_CORE_GLOW (EMISSIVE SLOT!) — Radiant Star-Shard Cyan-White Diamond Core & Battle Optics!
        core_cyan = _rgb("8ef4ff")
        core_hot = _rgb("f6ffff")
        core_rim = _rgb("36c6ff")

        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-((r_c / 0.84) ** 2))
        facet_glint = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 4.0 + v * 4.0)) * np.cos(2.0 * pi * (u * 3.0 - v * 5.0))
        color = core_rim * (1.0 - glow[..., None]) + core_cyan * glow[..., None]
        color = np.clip(color + (0.48 * (glow ** 1.5) + 0.12 * facet_glint)[..., None] * (core_hot - core_cyan), 0.0, 1.0)

        height = 0.50 + 0.06 * glow + 0.025 * facet_glint
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.09, dtype=np.float64)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # Tile 5: HELM_CRYSTAL — Faceted Sapphire-Cyan to Pearlescent Star-Shard Helm & Crown Spires!
        # Rich luminous ice-sapphire root transitioning to pearlescent frost-silver crystal tips with quartz striations!
        sapphire_root = _rgb("6ca8dc")
        pearl_spire = _rgb("d4e6f8")
        frost_tip = _rgb("f4fbff")
        deep_edge = _rgb("446ca4")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=11, aniso_x=1.75, aniso_y=0.45)
        growth = (
            0.55 * np.sin(2.0 * pi * (v * 36.0 + 0.12 * macro))
            + 0.30 * np.sin(2.0 * pi * (v * 76.0 - 0.08 * med))
            + 0.15 * np.cos(2.0 * pi * (u * 10.0))
        )
        tip_grad = np.clip(v ** 0.82, 0.0, 1.0)

        color = sapphire_root * (1.0 - tip_grad[..., None]) + pearl_spire * tip_grad[..., None]
        deep_w = np.clip(0.26 * (1.0 - plane_h), 0.0, 0.36)
        hi_w = np.clip(0.42 * (tip_grad ** 1.45) + 0.40 * bevel_h + 0.12 * np.maximum(0.0, growth), 0.0, 0.74)
        color = color * (1.0 - deep_w[..., None]) + deep_edge * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_tip * hi_w[..., None]

        height = np.clip(plane_h + 0.055 * growth + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.99 - 0.06 * (1.0 - plane_h) + 0.04 * bevel_h, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.08 + 0.05 * edge_m + 0.02 * np.abs(growth), 0.06, 0.20)
        metal = np.clip(0.38 + 0.20 * bevel_h + 0.14 * tip_grad, 0.22, 0.72)
        nstr = 3.8

    elif tile_id == 6:
        # Tile 6: DARK_JOINTS — Deep Indigo-Obsidian Recessed Visor Housing, Under-Seals & Boot Soles (pbr_saddle_leather!)
        obsidian = _rgb("1d2438")
        gunmetal = _rgb("313d5c")
        crevice = _rgb("101524")

        lt_d = leather if leather is not None else _tile_noise(rng, n, (12, 24, 48))
        rib = np.sin(2.0 * pi * (v * 34.0 + 0.18 * macro)) * 0.22

        mid_w = np.clip(0.26 + 0.24 * np.maximum(0.0, lt_d) + 0.15 * macro, 0.0, 0.52)
        dark_w = np.clip(0.30 * np.maximum(0.0, -lt_d), 0.0, 0.45)
        color = obsidian * (1.0 - mid_w[..., None]) + gunmetal * mid_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + crevice * dark_w[..., None]

        height = np.clip(0.50 + 0.16 * lt_d + 0.08 * rib + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.94 - 0.12 * np.maximum(0.0, -lt_d), 0.70, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.52 + 0.12 * np.maximum(0.0, -lt_d) + 0.04 * np.abs(med), 0.34, 0.74)
        metal = np.clip(0.26 + 0.12 * np.maximum(0.0, lt_d), 0.12, 0.46)
        nstr = 2.8

    elif tile_id == 7:
        # Tile 7: SKIRT_CLOTH — Weathered Warm Silver-Taupe / Pewter-Stone Woven Battle-Cloth (20.jpg Flap0/1 & Sash!)
        # Blended with seamless Nano Banana Pro pbr_wool_twill.png!
        taupe = _rgb("9c9392")
        stone_hi = _rgb("c4bbb8")
        deep_fold = _rgb("5c555c")
        warm_weft = _rgb("b4a69c")

        twill = 0.52 * np.sin(2.0 * pi * (u * 66.0 + v * 18.0)) + 0.48 * np.sin(2.0 * pi * (v * 66.0 - u * 18.0))
        weave = np.sin(2.0 * pi * u * 98.0) * np.cos(2.0 * pi * v * 98.0)
        if wool is not None:
            twill = 0.38 * twill + 0.62 * wool
        # Vertical battle-drape striations mirroring the weathered pleated skirt/tabard in 20.jpg!
        drape = 0.44 * macro + 0.38 * np.sin(2.0 * pi * (u * 4.0 + 0.28 * macro) + 0.45 * v)

        fold_w = np.clip(-0.34 * drape + 0.12 * np.maximum(0.0, -twill), 0.0, 0.48)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = taupe * (1.0 - fold_w[..., None]) + deep_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + stone_hi * hi_w[..., None]
        color = color * (1.0 - 0.16 * np.clip(med, 0.0, 1.0)[..., None]) + warm_weft * (0.16 * np.clip(med, 0.0, 1.0)[..., None])

        height = np.clip(0.52 + 0.15 * twill + 0.05 * weave + 0.16 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.94 + 0.09 * drape + 0.04 * twill, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.04 * twill + 0.02 * fine, 0.70, 0.96)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 3.0

    elif tile_id == 8:
        # Tile 8: CAPE_ROYAL — Sweeping Royal Slate-Blue Champion Battle Mantle (pbr_wool_twill!)
        royal = _rgb("364a74")
        slate_hi = _rgb("546fa4")
        midnight = _rgb("1c2844")
        gold_thread = _rgb("e6cb8e")

        twill = 0.52 * np.sin(2.0 * pi * (u * 68.0 + v * 18.0)) + 0.48 * np.sin(2.0 * pi * (v * 68.0 - u * 18.0))
        weave = np.sin(2.0 * pi * u * 102.0) * np.cos(2.0 * pi * v * 102.0)
        if wool is not None:
            twill = 0.36 * twill + 0.64 * wool
        drape = 0.46 * macro + 0.34 * np.sin(2.0 * pi * (u * 3.0 + 0.30 * macro) + 0.75 * v)
        # Subtle woven star-shard diamond jacquard texture across the royal mantle!
        du_j = np.abs(((u * 6.0) % 1.0) - 0.5)
        dv_j = np.abs(((v * 6.0) % 1.0) - 0.5)
        jacq = np.exp(-(((du_j + dv_j - 0.36) / 0.032) ** 2)) * 0.24

        fold_w = np.clip(-0.36 * drape + 0.12 * np.maximum(0.0, -twill), 0.0, 0.50)
        hi_w = np.clip(0.30 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.44)
        color = royal * (1.0 - fold_w[..., None]) + midnight * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + slate_hi * hi_w[..., None]
        color = color * (1.0 - jacq[..., None]) + gold_thread * jacq[..., None]

        height = np.clip(0.52 + 0.15 * twill + 0.05 * weave + 0.16 * drape + 0.05 * jacq + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.09 * drape + 0.04 * twill, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.82 - 0.30 * jacq + 0.05 * med - 0.03 * twill + 0.02 * fine, 0.46, 0.95)
        metal = np.clip(0.03 + 0.55 * jacq, 0.02, 0.60)
        nstr = 3.0

    elif tile_id == 9:
        # Tile 9: SHARD_BRONZE_SLATE — Warm Hammered Pewter-Bronze / Rose-Slate Settlement Armor Shard!
        # Luminous warm pewter-lilac metallic mineral matching 20.jpg's warm lower chest & hip plates!
        pewter = _rgb("b8a8b0")
        warm_hi = _rgb("e2d4d2")
        umber_deep = _rgb("7c6e7c")
        gold_edge = _rgb("ebd092")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=14)
        ti_d = ti if ti is not None else 0.0
        br_d = brass if brass is not None else 0.0
        alloy_d = 0.55 * ti_d + 0.45 * br_d

        deep_w = np.clip(0.28 * (1.0 - plane_h), 0.0, 0.36)
        hi_w = np.clip(0.32 * ctone + 0.30 * bevel_h, 0.0, 0.56)
        color = pewter * (1.0 - deep_w[..., None]) + umber_deep * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + warm_hi * hi_w[..., None]
        color = color * (1.0 - 0.20 * edge_m[..., None]) + gold_edge * (0.20 * edge_m[..., None])
        color = np.clip(color * (1.0 + 0.042 * alloy_d)[..., None], 0.0, 1.0)

        height = np.clip(0.50 + 0.32 * (plane_h - 0.50) + 0.075 * alloy_d - 0.06 * edge_m + 0.008 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.07 * edge_m - 0.05 * (1.0 - plane_h), 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.08 * edge_m - 0.04 * alloy_d + 0.025 * np.abs(med), 0.14, 0.40)
        metal = np.clip(0.36 + 0.14 * bevel_h, 0.24, 0.56)
        nstr = 2.7

    elif tile_id == 10:
        # Tile 10: LINING_TWILL — Deep Royal-Indigo Woven Inner Cloth Lining (Cape / Flap / Sash reverse)
        indigo = _rgb("253456")
        mid_blue = _rgb("3a4f7c")
        shadow = _rgb("162038")

        twill = 0.5 * np.sin(2.0 * pi * (u * 64.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 64.0 - u * 16.0))
        if wool is not None:
            twill = 0.40 * twill + 0.60 * wool
        drape = 0.44 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.24 * macro) + 0.65 * v)

        dark_w = np.clip(-0.32 * drape, 0.0, 0.44)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape), 0.0, 0.36)
        color = indigo * (1.0 - dark_w[..., None]) + shadow * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + mid_blue * hi_w[..., None]

        height = np.clip(0.50 + 0.12 * twill + 0.12 * drape + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.08 * drape, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.78 + 0.05 * med - 0.03 * twill, 0.66, 0.90)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.6

    else:  # tile_id == 11
        # Tile 11: GOLD_BORDER_BAND — Royal Slate-Blue & Champagne-Gold Geometric Star-Shard Embroidered Border!
        base = _rgb("2a3a60")
        gold_emb = _rgb("f0d494")
        cyan_emb = _rgb("96eeff")
        slate_mid = _rgb("465e92")

        twill = 0.5 * np.sin(2.0 * pi * (u * 62.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 62.0 - u * 16.0))
        if wool is not None:
            twill = 0.42 * twill + 0.58 * wool

        uc = ((u * 8.0) % 1.0) - 0.5
        vc = v - 0.50
        # Geometric star-shard diamond chain + crisp twin metallic gold rail lines along U!
        diamond_out = np.exp(-(((np.abs(uc) * 0.95 + np.abs(vc) * 1.65 - 0.31) / 0.032) ** 2))
        diamond_in = np.exp(-(((np.abs(uc) * 1.48 + np.abs(vc) * 2.40 - 0.14) / 0.028) ** 2))
        rails = (
            np.exp(-((v - 0.14) / 0.024) ** 2)
            + np.exp(-((v - 0.86) / 0.024) ** 2)
            + 0.65 * np.exp(-((v - 0.22) / 0.013) ** 2)
            + 0.65 * np.exp(-((v - 0.78) / 0.013) ** 2)
        )
        g_mask = np.clip(diamond_out + rails, 0.0, 1.0)
        c_mask = np.clip(diamond_in, 0.0, 1.0)
        emb_tot = np.clip(g_mask + c_mask, 0.0, 1.0)

        color = base * (0.95 + 0.08 * macro + 0.05 * twill)[..., None]
        band_m = np.clip(1.0 - np.abs(v - 0.5) / 0.36, 0.0, 1.0) * 0.28
        color = color * (1.0 - band_m[..., None]) + slate_mid * band_m[..., None]
        color = color * (1.0 - 0.90 * g_mask[..., None]) + gold_emb * (0.90 * g_mask[..., None])
        color = color * (1.0 - 0.84 * c_mask[..., None]) + cyan_emb * (0.84 * c_mask[..., None])

        height = np.clip(0.48 + 0.11 * twill + 0.24 * emb_tot + 0.06 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.94 + 0.06 * macro, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.80 - 0.56 * emb_tot + 0.04 * med, 0.18, 0.92)
        metal = np.clip(0.03 + 0.84 * g_mask + 0.42 * c_mask, 0.02, 0.90)
        nstr = 3.2

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-sharp crystalline & alloy clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v20_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'star-shard-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.32)\n"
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
        if res.returncode == 0 and tmp_out.is_file():
            im = Image.open(tmp_out)
            size, mode = im.size, im.mode
            im.close()
            if size == (TILE * 4, TILE * 3):
                if mode != "RGB":
                    Image.open(tmp_out).convert("RGB").save(path_albedo, format="PNG", optimize=True)
                    try:
                        tmp_out.unlink(missing_ok=True)
                    except OSError:
                        pass
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask star-shard-clarity)", flush=True)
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
    nano = {
        "wool": _load_nano_luma("pbr_wool_twill.png", TILE, blur_sigma=14.0),
        "ti": _load_nano_luma("pbr_brushed_titanium.png", TILE, blur_sigma=18.0),
        "brass": _load_nano_luma("pbr_hammered_brass.png", TILE, blur_sigma=16.0),
        "leather": _load_nano_luma("pbr_saddle_leather.png", TILE, blur_sigma=14.0),
    }
    print("Nano Banana PBR tiles loaded:", {k: (v is not None) for k, v in nano.items()}, flush=True)

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, nano, TILE)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v20_albedo.png"
    p_orm = OUT_DIR / "v20_orm.png"
    p_normal = OUT_DIR / "v20_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)

    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
