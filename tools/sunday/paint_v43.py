"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Abyssal Diver PBR atlas
for Voyager #43 Glaucus ("The Abyssal Diver").

Team 3 — Studio Vespera:
"A pressure collar lets Glaucus work on either side of the tide gate."

Produces:
  tools/sunday/textures/v43_albedo.png  (sRGB base color with speckled amphibian skin, hammered brass, GIMP 3.2 GEGL polished)
  tools/sunday/textures/v43_normal.png  (OpenGL tangent-space normal map — wet pores, fin striations, brass hammer marks, leather & twill!)
  tools/sunday/textures/v43_orm.png     (R=AO, G=Roughness, B=Metallic — wet skin / hammered brass / brushed titanium / matte oilskin contrast!)

Harmonizes metallic, leather & cloth surfaces with ALL FOUR seamless Nano Banana Pro PBR tiles:
  - pbr_hammered_brass.png    -> Tile 2 (Bolted pressure collar flanges, dome bezel ribs, tide-gate valve wheel, depth-gauge bezel)
  - pbr_brushed_titanium.png  -> Tile 3 (Main pressure collar ring, ear-comms pods, chest junction box, twin dorsal pressure tanks)
  - pbr_saddle_leather.png    -> Tile 7 (Crossed diving harness straps, utility belt, twin hip pouches, strap bindings)
  - pbr_wool_twill.png        -> Tile 8 & 9 (Salt-weathered olive-slate diver's oilskin mantle, lining & split utility hip panels)

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Wet speckled teal-jade amphibian skin (head, outer arms, shoulders, outer legs, hands, feet)
    1 = Pale seafoam-cream amphibious ventral skin (muzzle, chin, chest, abs, inner thighs, inner arms)
    2 = Hammered aged marine brass with subtle verdigris patina (pbr_hammered_brass.png)
    3 = Salt-weathered brushed diving-grade titanium-steel (pbr_brushed_titanium.png)
  Row 1 (middle of PNG):
    4 = Controlled warm golden-aqua emissive glow (depth-gauge dial arc, collar status pip, subtle eye rim)
    5 = Translucent striated cream-tan aquatic fin membrane & interdigital webbing (dorsal, forearm, calf, hand, foot fins)
    6 = Dark vulcanized deep-sea neoprene rubber seals, corrugated pressure hoses, glossy pupils & gill shadows
    7 = Salt-darkened weathered saddle leather harness, utility belt & hip pouches (pbr_saddle_leather.png)
  Row 2 (top of PNG):
    8 = Salt-weathered olive-slate heavy oilskin diver's mantle & split hip panels (pbr_wool_twill.png)
    9 = Deep abyssal kelp-slate inner oilskin lining & hip-panel backing (pbr_wool_twill.png)
   10 = Deep abyssal teal-emerald textured amphibian ridge skin, bony fin spines & dorsal tubercles
   11 = Crisp specular crystal highlight, glass gauge cover & glossy eye catchlight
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


def _height_to_normal(height, strength=3.0):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _organic_spots(rng, n, count=58, r_min=0.014, r_max=0.044):
    """Generate seamless tileable amphibian mottling/speckle spots with soft organic halos."""
    yy, xx = np.mgrid[0:n, 0:n] / float(n)
    spots = np.zeros((n, n), dtype=np.float64)
    rings = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        cx = rng.uniform(0.0, 1.0)
        cy = rng.uniform(0.0, 1.0)
        rad = rng.uniform(r_min, r_max)
        aspect = rng.uniform(0.75, 1.35)
        amp = rng.uniform(0.45, 1.0)
        dx = np.abs(xx - cx)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(yy - cy)
        dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt((dx * aspect) ** 2 + (dy / aspect) ** 2) / max(rad, 1e-4)
        g = np.exp(-(dist ** 2.4))
        spots = np.maximum(spots, g * amp)
        rings = np.maximum(rings, np.exp(-(((dist - 1.05) / 0.35) ** 2)) * amp * 0.5)
    return np.clip(spots, 0.0, 1.0), np.clip(rings, 0.0, 1.0)


def _load_nano_tile(name, n=TILE):
    """Load a seamless Nano Banana Pro PBR tile as (rgb_01, zero_mean_luma_detail in [-1, 1])."""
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


def _make_tile(tile_id, nanos, n=TILE):
    rng = np.random.default_rng(43000 + tile_id * 613 + 31)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    br_rgb, br_det = nanos["brass"]
    ti_rgb, ti_det = nanos["titanium"]
    le_rgb, le_det = nanos["leather"]
    wo_rgb, wo_det = nanos["wool"]

    if tile_id == 0:
        # HERO Tile 0: Wet Speckled Teal-Jade Amphibian Skin (EXACT SourceCrops/43.jpg!)
        # Rich sea-teal dermis with subtle darker jade spots, pale aqua freckles, wet skin pores & glossy moisture!
        skin_base = _rgb("42948d")
        skin_deep = _rgb("256464")
        skin_pale = _rgb("78bfb4")
        skin_freckle = _rgb("9dd4c6")

        dark_spots, spot_halos = _organic_spots(rng, n, count=52, r_min=0.018, r_max=0.048)
        pale_specks, _ = _organic_spots(rng, n, count=64, r_min=0.008, r_max=0.022)
        pores = _tile_noise(rng, n, (24, 48, 64))

        mottle_dark = np.clip(0.38 * dark_spots + 0.22 * np.maximum(0.0, -macro), 0.0, 0.58)
        mottle_hi = np.clip(0.28 * np.maximum(0.0, macro) + 0.22 * spot_halos, 0.0, 0.46)
        freckle_w = np.clip(0.34 * pale_specks * (0.55 + 0.45 * np.maximum(0.0, med)), 0.0, 0.36)

        color = skin_base * (1.0 - mottle_dark[..., None]) + skin_deep * mottle_dark[..., None]
        color = color * (1.0 - mottle_hi[..., None]) + skin_pale * mottle_hi[..., None]
        color = color * (1.0 - freckle_w[..., None]) + skin_freckle * freckle_w[..., None]

        # Subtle wet amphibian pebble-pore micro-relief (never noisy or scaly-dry!)
        height = np.clip(0.52 + 0.11 * dark_spots + 0.08 * macro + 0.06 * pores + 0.04 * pale_specks + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.10 * dark_spots + 0.05 * macro + 0.03 * pores, 0.76, 1.0)
        color = np.clip(color * (0.86 + 0.14 * ao)[..., None], 0.0, 1.0)
        # Authentic moist glistening amphibian skin contrast
        rough = np.clip(0.34 + 0.10 * mottle_dark - 0.08 * mottle_hi + 0.04 * np.abs(pores), 0.22, 0.54)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.0

    elif tile_id == 1:
        # HERO Tile 1: Pale Seafoam-Cream Amphibious Ventral Skin (muzzle, chin, chest, abs, inner limbs!)
        belly_base = _rgb("b4ceb4")
        belly_hi = _rgb("d2e2cc")
        belly_tint = _rgb("89b09c")
        belly_warm = _rgb("cad4b2")

        soft_spots, _ = _organic_spots(rng, n, count=36, r_min=0.014, r_max=0.036)
        pores = _tile_noise(rng, n, (20, 42, 60))

        cool_w = np.clip(0.26 * np.maximum(0.0, -macro) + 0.22 * soft_spots, 0.0, 0.42)
        hi_w = np.clip(0.28 * np.maximum(0.0, macro) + 0.10 * np.maximum(0.0, med), 0.0, 0.40)
        warm_w = np.clip(0.18 * (0.5 + 0.5 * med), 0.0, 0.24)

        color = belly_base * (1.0 - cool_w[..., None]) + belly_tint * cool_w[..., None]
        color = color * (1.0 - warm_w[..., None]) + belly_warm * warm_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + belly_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.07 * macro + 0.05 * pores + 0.03 * soft_spots + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.96 + 0.04 * macro - 0.05 * soft_spots, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.08 * np.abs(pores) + 0.05 * cool_w - 0.05 * hi_w, 0.30, 0.60)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 1.45

    elif tile_id == 2:
        # HERO Tile 2: Hammered Aged Marine Brass with Verdigris Patina (pbr_hammered_brass.png!)
        brass_base = _rgb("bc9552")
        brass_hi = _rgb("e2c17a")
        brass_dark = _rgb("6e5026")
        verdigris = _rgb("3d786a")

        det = br_det if br_det is not None else (0.55 * med + 0.45 * fine)
        patina = np.clip(-0.48 * det + 0.36 * np.maximum(0.0, -macro) + 0.16 * np.maximum(0.0, med), 0.0, 1.0)
        verd_w = np.clip((patina - 0.46) * 0.95, 0.0, 0.38)
        burnish = np.clip(0.42 * np.maximum(0.0, det) + 0.24 * np.maximum(0.0, macro), 0.0, 0.56)

        if br_rgb is not None:
            br_luma = 0.299 * br_rgb[:, :, 0] + 0.587 * br_rgb[:, :, 1] + 0.114 * br_rgb[:, :, 2]
            br_norm = np.clip(br_luma / max(float(np.mean(br_luma)), 1e-4), 0.60, 1.38)
            color = np.clip(brass_base * br_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()

        color = color * (1.0 - 0.36 * patina[..., None]) + brass_dark * (0.36 * patina[..., None])
        color = color * (1.0 - burnish[..., None]) + brass_hi * burnish[..., None]
        color = color * (1.0 - verd_w[..., None]) + verdigris * verd_w[..., None]

        height = np.clip(0.52 + 0.24 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.20 * patina + 0.06 * burnish, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.26 * patina + 0.20 * verd_w - 0.12 * burnish, 0.16, 0.72)
        metal = np.clip(0.90 - 0.42 * verd_w - 0.12 * patina + 0.06 * burnish, 0.36, 0.96)
        nstr = 3.2

    elif tile_id == 3:
        # HERO Tile 3: Salt-Weathered Brushed Diving Titanium-Steel (pbr_brushed_titanium.png!)
        ti_base = _rgb("85929a")
        ti_hi = _rgb("bcc8cf")
        ti_dark = _rgb("47535c")
        salt_tint = _rgb("a5b4b2")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        brush = np.sin(2.0 * pi * (v * 68.0 + 0.18 * macro)) * 0.24
        wear = np.clip(0.38 * np.maximum(0.0, det) + 0.20 * np.maximum(0.0, macro), 0.0, 0.52)
        grime = np.clip(-0.42 * det + 0.24 * np.maximum(0.0, -macro), 0.0, 0.52)
        salt = np.clip((grime - 0.30) * 0.55 * np.maximum(0.0, med), 0.0, 0.24)

        if ti_rgb is not None:
            ti_luma = 0.299 * ti_rgb[:, :, 0] + 0.587 * ti_rgb[:, :, 1] + 0.114 * ti_rgb[:, :, 2]
            ti_norm = np.clip(ti_luma / max(float(np.mean(ti_luma)), 1e-4), 0.62, 1.36)
            color = np.clip(ti_base * ti_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(ti_base, (n, n, 3)).copy()

        color = color * (1.0 - 0.42 * grime[..., None]) + ti_dark * (0.42 * grime[..., None])
        color = color * (1.0 - wear[..., None]) + ti_hi * wear[..., None]
        color = color * (1.0 - salt[..., None]) + salt_tint * salt[..., None]

        height = np.clip(0.52 + 0.20 * det + 0.08 * brush + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.18 * grime + 0.05 * wear, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.32 + 0.20 * grime + 0.18 * salt - 0.12 * wear, 0.18, 0.68)
        metal = np.clip(0.84 - 0.24 * salt - 0.12 * grime + 0.08 * wear, 0.46, 0.94)
        nstr = 2.8

    elif tile_id == 4:
        # Tile 4: Controlled Luminous Golden-Aqua Emissive Slot (eye iris rim, depth-gauge pip, collar lamp)
        glow_core = _rgb("e2c66c")
        glow_aqua = _rgb("6fd8c8")
        glow_deep = _rgb("a08434")

        w_aq = np.clip(0.30 + 0.25 * macro, 0.05, 0.55)
        w_dp = np.clip(0.20 * np.maximum(0.0, -med), 0.0, 0.28)
        color = glow_core * (1.0 - w_aq[..., None]) + glow_aqua * w_aq[..., None]
        color = color * (1.0 - w_dp[..., None]) + glow_deep * w_dp[..., None]

        height = np.clip(0.50 + 0.04 * macro + 0.02 * med, 0.0, 1.0)
        ao = np.full((n, n), 0.98, dtype=np.float64)
        rough = np.full((n, n), 0.18, dtype=np.float64)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 0.6

    elif tile_id == 5:
        # HERO Tile 5: Translucent Striated Cream-Tan Aquatic Fin Membrane & Interdigital Webbing (EXACT 43.jpg!)
        fin_cream = _rgb("dfd2aa")
        fin_warm = _rgb("c8b482")
        fin_teal_root = _rgb("6c9a8d")
        fin_ray_dark = _rgb("8d7f5e")

        # Fine radiating organic fin-ray striations along v with delicate cross-membrane ripples!
        rays = np.sin(2.0 * pi * (u * 26.0 + 0.14 * macro)) * 0.5 + 0.5
        fine_rays = np.sin(2.0 * pi * (u * 58.0 + 0.08 * med)) * 0.5 + 0.5
        ray_ridge = np.clip(0.65 * (rays ** 2.2) + 0.35 * (fine_rays ** 2.0), 0.0, 1.0)
        # Subtle teal-jade organic transition near membrane root (v near 0/1)
        teal_wash = np.clip(0.32 * np.maximum(0.0, -macro) + 0.18 * np.abs(np.cos(pi * v)), 0.0, 0.44)
        warm_w = np.clip(0.32 * (1.0 - ray_ridge) + 0.18 * np.maximum(0.0, macro), 0.0, 0.48)

        color = fin_cream * (1.0 - warm_w[..., None]) + fin_warm * warm_w[..., None]
        color = color * (1.0 - 0.32 * ray_ridge[..., None]) + fin_ray_dark * (0.32 * ray_ridge[..., None])
        color = color * (1.0 - teal_wash[..., None]) + fin_teal_root * teal_wash[..., None]

        height = np.clip(0.46 + 0.28 * ray_ridge + 0.10 * macro + 0.03 * fine, 0.0, 1.0)
        ao = np.clip(0.95 - 0.14 * ray_ridge + 0.05 * macro, 0.72, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Wet translucent-look glistening fin membrane
        rough = np.clip(0.32 + 0.14 * ray_ridge + 0.05 * np.abs(med), 0.20, 0.54)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.1

    elif tile_id == 6:
        # Tile 6: Dark Vulcanized Deep-Sea Neoprene Rubber Seals, Corrugated Hoses, Glossy Pupils & Gill Shadows
        rub_base = _rgb("1d272c")
        rub_hi = _rgb("36454c")
        rub_deep = _rgb("0d1317")

        rib = np.sin(2.0 * pi * (v * 34.0 + 0.06 * macro))
        hi_w = np.clip(0.30 * np.maximum(0.0, rib) + 0.16 * np.maximum(0.0, macro), 0.0, 0.42)
        dp_w = np.clip(0.38 * np.maximum(0.0, -rib) + 0.20 * np.maximum(0.0, -macro), 0.0, 0.52)

        color = rub_base * (1.0 - dp_w[..., None]) + rub_deep * dp_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + rub_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.22 * rib + 0.08 * macro + 0.03 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * rib, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.14 * dp_w - 0.10 * hi_w, 0.26, 0.68)
        metal = np.full((n, n), 0.05, dtype=np.float64)
        nstr = 2.9

    elif tile_id == 7:
        # HERO Tile 7: Salt-Darkened Weathered Saddle Leather Harness, Utility Belt & Hip Pouches (pbr_saddle_leather.png!)
        le_base = _rgb("6c5038")
        le_hi = _rgb("947152")
        le_dark = _rgb("3c2a1b")

        det = le_det if le_det is not None else (0.55 * med + 0.45 * fine)
        crease = np.exp(-((np.sin(2.0 * pi * (u * 2.0 + v * 3.0 + 0.35 * macro))) / 0.18) ** 2) * 0.45
        dark_w = np.clip(-0.36 * det + 0.32 * crease + 0.18 * np.maximum(0.0, -macro), 0.0, 0.56)
        hi_w = np.clip(0.32 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, macro), 0.0, 0.46)

        if le_rgb is not None:
            le_luma = 0.299 * le_rgb[:, :, 0] + 0.587 * le_rgb[:, :, 1] + 0.114 * le_rgb[:, :, 2]
            le_norm = np.clip(le_luma / max(float(np.mean(le_luma)), 1e-4), 0.60, 1.38)
            color = np.clip(le_base * le_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(le_base, (n, n, 3)).copy()

        color = color * (1.0 - dark_w[..., None]) + le_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + le_hi * hi_w[..., None]

        height = np.clip(0.54 + 0.22 * det - 0.20 * crease + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.22 * crease + 0.06 * hi_w, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 + 0.16 * crease - 0.14 * hi_w, 0.36, 0.82)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 3.2

    elif tile_id == 8:
        # HERO Tile 8: Salt-Weathered Olive-Slate Heavy Oilskin Diver's Mantle & Hip Panels (pbr_wool_twill.png!)
        oil_base = _rgb("44554d")
        oil_fold = _rgb("25312c")
        oil_hi = _rgb("62786d")
        salt_rime = _rgb("98aba4")
        brass_stitch = _rgb("a0844e")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 52.0 + v * 14.0))
            + 0.50 * np.sin(2.0 * pi * (v * 52.0 - u * 14.0))
        )
        if wo_det is not None:
            twill = 0.30 * twill + 0.70 * wo_det

        drape = 0.48 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.85 * v)
        # Tide-line salt-spray weathering along lower hem & fold peaks!
        hem_salt = np.clip(1.0 - v * 3.0 + 0.35 * macro + 0.20 * med, 0.0, 1.0) ** 1.8
        salt_w = np.clip(0.24 * hem_salt + 0.12 * np.maximum(0.0, drape) * np.maximum(0.0, med), 0.0, 0.38)
        # Subtle maritime woven hem stripe near bottom border
        stripe = np.exp(-(((v - 0.14 + 0.005 * np.sin(2.0 * pi * u * 6.0)) / 0.018) ** 2)) * 0.48

        if wo_rgb is not None:
            wo_luma = 0.299 * wo_rgb[:, :, 0] + 0.587 * wo_rgb[:, :, 1] + 0.114 * wo_rgb[:, :, 2]
            wo_norm = np.clip(wo_luma / max(float(np.mean(wo_luma)), 1e-4), 0.58, 1.38)
            color = np.clip(oil_base * wo_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(oil_base, (n, n, 3)).copy()

        fold_w = np.clip(-0.44 * drape, 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.16 * np.maximum(0.0, twill), 0.0, 0.42)
        color = color * (1.0 - fold_w[..., None]) + oil_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + oil_hi * hi_w[..., None]
        color = color * (1.0 - stripe[..., None]) + brass_stitch * stripe[..., None]
        color = color * (1.0 - salt_w[..., None] * 0.55) + salt_rime * (salt_w[..., None] * 0.55)

        height = np.clip(0.50 + 0.20 * twill + 0.16 * drape + 0.06 * salt_w + 0.03 * stripe + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.11 * drape + 0.05 * twill, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Waxed heavy oilskin: matte-to-damp-satin contrast with drier salt-spray crust!
        rough = np.clip(0.68 + 0.18 * salt_w + 0.06 * med - 0.08 * np.maximum(0.0, drape), 0.46, 0.94)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.5

    elif tile_id == 9:
        # Tile 9: Deep Abyssal Kelp-Slate Inner Oilskin Lining & Panel Backing (pbr_wool_twill.png!)
        lin_base = _rgb("253230")
        lin_hi = _rgb("3b4d49")
        lin_dark = _rgb("131b1a")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 56.0 + v * 16.0))
            + 0.50 * np.sin(2.0 * pi * (v * 56.0 - u * 16.0))
        )
        if wo_det is not None:
            twill = 0.35 * twill + 0.65 * wo_det
        drape = 0.46 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.24 * macro) + 0.8 * v)

        dark_w = np.clip(-0.40 * drape, 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = lin_base * (1.0 - dark_w[..., None]) + lin_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + lin_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.16 * twill + 0.14 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * drape, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.03 * twill, 0.70, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.9

    elif tile_id == 10:
        # Tile 10: Deep Abyssal Teal-Emerald Bony Fin Spines, Dorsal Ridge Tubercles & Gill Covers
        sp_base = _rgb("296b67")
        sp_hi = _rgb("4f9991")
        sp_deep = _rgb("153e40")

        flute = np.sin(2.0 * pi * (u * 14.0 + 0.18 * macro)) * 0.5 + 0.5
        spots, _ = _organic_spots(rng, n, count=36, r_min=0.014, r_max=0.034)

        hi_w = np.clip(0.32 * flute + 0.20 * np.maximum(0.0, macro), 0.0, 0.48)
        dp_w = np.clip(0.34 * (1.0 - flute) + 0.24 * spots, 0.0, 0.52)

        color = sp_base * (1.0 - dp_w[..., None]) + sp_deep * dp_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + sp_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.22 * flute + 0.12 * spots + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.16 * dp_w + 0.06 * hi_w, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.34 + 0.12 * dp_w - 0.08 * hi_w, 0.22, 0.56)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.8

    else:  # tile_id == 11
        # Tile 11: Crisp Specular Crystal Highlight, Glass Gauge Cover & Eye Catchlight
        spec_base = _rgb("dcf6fa")
        spec_hi = _rgb("ffffff")
        spec_aqua = _rgb("98dce6")

        hi_w = np.clip(0.35 + 0.25 * macro, 0.10, 0.65)
        aq_w = np.clip(0.25 * np.maximum(0.0, -macro), 0.0, 0.35)
        color = spec_base * (1.0 - aq_w[..., None]) + spec_aqua * aq_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + spec_hi * hi_w[..., None]

        height = np.clip(0.52 + 0.03 * macro + 0.01 * med, 0.0, 1.0)
        ao = np.full((n, n), 0.99, dtype=np.float64)
        rough = np.clip(0.07 + 0.03 * np.abs(macro), 0.04, 0.14)
        metal = np.full((n, n), 0.12, dtype=np.float64)
        nstr = 0.4

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp amphibian pores, hammered brass & fin rays."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v43_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'abyssal-diver-pbr-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.25)\n"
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
                    try:
                        tmp_out.unlink(missing_ok=True)
                    except OSError:
                        pass
                else:
                    shutil.move(str(tmp_out), str(path_albedo))
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask abyssal-diver-pbr-clarity)", flush=True)
                return True
        print(f"GIMP_LOOKDEV fallback (rc={res.returncode}): {res.stderr.strip()[:200]}", flush=True)
    except Exception as exc:
        print(f"GIMP_LOOKDEV exception fallback: {exc}", flush=True)
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    nanos = {
        "brass": _load_nano_tile("pbr_hammered_brass.png"),
        "titanium": _load_nano_tile("pbr_brushed_titanium.png"),
        "leather": _load_nano_tile("pbr_saddle_leather.png"),
        "wool": _load_nano_tile("pbr_wool_twill.png"),
    }
    loaded = [k for k, v in nanos.items() if v[0] is not None]
    print(f"Loaded Nano Banana Pro PBR tiles: {loaded}", flush=True)

    albedo_tiles, orm_tiles, nrm_tiles = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, nanos, TILE)
        albedo_tiles.append(c)
        orm_tiles.append(o)
        nrm_tiles.append(nm)

    p_alb = OUT_DIR / "v43_albedo.png"
    p_orm = OUT_DIR / "v43_orm.png"
    p_nrm = OUT_DIR / "v43_normal.png"
    _save_atlas(albedo_tiles, p_alb)
    _save_atlas(orm_tiles, p_orm)
    _save_atlas(nrm_tiles, p_nrm)
    _gimp_lookdev_pass(p_alb)
    print(f"Saved {p_alb.name}, {p_orm.name}, {p_nrm.name} ({TILE * 4}x{TILE * 3})", flush=True)


if __name__ == "__main__":
    main()
