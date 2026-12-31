"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Bioluminescent Gel & Containment Hardware PBR atlas
for Voyager #49 Echo-9 ("The Translucent Gel-Born").

Team 3 — Studio Vespera:
"Echo's pressure suit holds a small ocean lit from within."

Produces:
  tools/sunday/textures/v49_albedo.png  (sRGB base color — translucent seafoam-cyan/violet gel, bioluminescent organelles, brushed titanium & brass, GIMP 3.2 polished)
  tools/sunday/textures/v49_normal.png  (OpenGL tangent-space normal map — glossy rippled organic gel caustics, striated jellyfish membrane, brushed titanium & hammered brass)
  tools/sunday/textures/v49_orm.png     (R=AO, G=Roughness, B=Metallic — ultra-glossy wet gel vs satin brushed titanium vs hammered brass)

Harmonizes containment hardware with seamless Nano Banana Pro PBR tiles:
  - pbr_hammered_brass.png    -> Tile 2 (Containment collar fasteners, hose couplings, regulator trim rings, waist/cuff pins)
  - pbr_brushed_titanium.png  -> Tile 3 (Containment collar ring, curved lateral rib-clamps, dorsal pressure-regulator pack, waist ring, wrist cuffs)

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Translucent seafoam-cyan & deep-violet gelatinous outer membrane (caustic gel ripples, micro-veins, glossy wet normal)
    1 = Deep pelagic ocean-teal & abyssal violet internal fluid core (drifting plankton, deep liquid caustics)
    2 = Hammered marine containment brass with subtle aqua-patina accents (pbr_hammered_brass.png)
    3 = Sleek satin brushed aerospace titanium containment rings & clamps (pbr_brushed_titanium.png)
  Row 1 (middle of PNG):
    4 = Radiant lavender-violet & electric ice-cyan bioluminescent core / eye-nodes (EMISSIVE Pilot light)
    5 = Luminous seafoam-mint & aqua-emerald marine muscle/organelle filaments (internal bioluminescent strands)
    6 = Dark vulcanized pressure-hose rubber & regulator gasket seals
    7 = Deep iridescent sea-violet & plum-indigo jellyfish organelle tissue
  Row 2 (top of PNG):
    8 = Undulating iridescent seafoam-cyan & violet ocean-membrane Veil & hip-drape outer sheet
    9 = Deep iridescent teal-violet ocean-membrane inner lining sheen
   10 = Luminous pale ice-cyan branching bioluminescent nerve filaments & veil edge ribs
   11 = Crystal-aqua suspended micro-bubbles & glossy wet gel specular highlight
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


def _caustic_web(u, v, macro, med, scale=6.0):
    """Organic ocean-caustic & delicate bioluminescent vein network in [0, 1]."""
    w1 = np.sin(2.0 * pi * (u * scale + 0.36 * macro) + 1.3 * np.cos(2.0 * pi * (v * scale - 0.28 * med)))
    w2 = np.cos(2.0 * pi * (v * scale * 1.15 - 0.32 * macro) + 1.1 * np.sin(2.0 * pi * (u * scale * 0.85 + 0.24 * med)))
    ridge1 = np.exp(-((w1) / 0.24) ** 2)
    ridge2 = np.exp(-((w2) / 0.26) ** 2)
    return np.clip(0.65 * np.maximum(ridge1, ridge2) + 0.35 * (ridge1 * ridge2), 0.0, 1.0)


def _micro_bubbles(rng, n, count=72, r_min=0.006, r_max=0.024):
    """Generate seamless floating marine micro-bubbles & bioluminescent plankton motes."""
    yy, xx = np.mgrid[0:n, 0:n] / float(n)
    fill = np.zeros((n, n), dtype=np.float64)
    rim = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        cx = rng.uniform(0.0, 1.0)
        cy = rng.uniform(0.0, 1.0)
        rad = rng.uniform(r_min, r_max)
        amp = rng.uniform(0.45, 1.0)
        dx = np.abs(xx - cx)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(yy - cy)
        dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt(dx * dx + dy * dy) / max(rad, 1e-4)
        fill = np.maximum(fill, np.exp(-(dist ** 2.6)) * amp)
        rim = np.maximum(rim, np.exp(-(((dist - 0.86) / 0.24) ** 2)) * amp)
    return np.clip(fill, 0.0, 1.0), np.clip(rim, 0.0, 1.0)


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
    rng = np.random.default_rng(49000 + tile_id * 719 + 41)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    br_rgb, br_det = nanos["brass"]
    ti_rgb, ti_det = nanos["titanium"]

    if tile_id == 0:
        # HERO Tile 0: Translucent Seafoam-Cyan & Deep-Violet Gelatinous Outer Membrane (EXACT 49.jpg!)
        # Luminous wet seafoam-cyan gel with delicate iridescent violet depth, subtle organic caustic ripples!
        gel_cyan = _rgb("6ee6ec")
        gel_ice = _rgb("ccfaff")
        gel_deep = _rgb("2d7c9c")
        gel_violet = _rgb("6c54bc")

        caustics = _caustic_web(u, v, macro, med, scale=4.0)
        bub_fill, bub_rim = _micro_bubbles(rng, n, count=36, r_min=0.004, r_max=0.013)
        ripple = 0.58 * macro + 0.28 * np.sin(2.0 * pi * (v * 5.0 + 0.22 * macro)) + 0.14 * med

        deep_w = np.clip(0.30 * np.maximum(0.0, -ripple), 0.0, 0.42)
        vio_w = np.clip(0.28 * np.maximum(0.0, -macro) * (0.5 + 0.5 * med), 0.0, 0.34)
        caust_w = np.clip(0.30 * caustics + 0.14 * bub_rim + 0.10 * bub_fill, 0.0, 0.46)

        color = gel_cyan * (1.0 - deep_w[..., None]) + gel_deep * deep_w[..., None]
        color = color * (1.0 - vio_w[..., None]) + gel_violet * vio_w[..., None]
        color = color * (1.0 - caust_w[..., None]) + gel_ice * caust_w[..., None]

        # Smooth, glossy, organically undulating gelatinous surface normal (rippled wet gel, NEVER grainy!)
        height = np.clip(0.50 + 0.14 * ripple + 0.10 * caustics + 0.05 * bub_fill + 0.010 * fine, 0.0, 1.0)
        ao = np.clip(0.97 + 0.03 * ripple, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.055 + 0.035 * np.abs(med) - 0.02 * caustics, 0.03, 0.14)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 1.65

    elif tile_id == 1:
        # HERO Tile 1: Deep Pelagic Ocean-Teal & Abyssal Indigo-Violet Internal Liquid Core
        # Sits inside the translucent gel shell so Echo-9 truly contains a deep miniature ocean lit from within!
        ocean_mid = _rgb("1d5c78")
        ocean_abyss = _rgb("132d56")
        ocean_violet = _rgb("46328a")
        ocean_mote = _rgb("84f5ea")

        caustics = _caustic_web(u, v, macro, med, scale=4.0)
        motes, mote_rim = _micro_bubbles(rng, n, count=96, r_min=0.003, r_max=0.012)

        abyss_w = np.clip(0.40 * np.maximum(0.0, -macro), 0.0, 0.50)
        vio_w = np.clip(0.44 * np.maximum(0.0, med) * (0.45 + 0.55 * np.maximum(0.0, -macro)), 0.0, 0.52)
        glow_w = np.clip(0.28 * caustics + 0.36 * motes + 0.18 * mote_rim, 0.0, 0.56)

        color = ocean_mid * (1.0 - abyss_w[..., None]) + ocean_abyss * abyss_w[..., None]
        color = color * (1.0 - vio_w[..., None]) + ocean_violet * vio_w[..., None]
        color = color * (1.0 - glow_w[..., None]) + ocean_mote * glow_w[..., None]

        height = np.clip(0.50 + 0.14 * macro + 0.10 * caustics + 0.06 * motes, 0.0, 1.0)
        ao = np.clip(0.93 + 0.07 * macro, 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.22 + 0.09 * np.abs(med) - 0.06 * caustics, 0.10, 0.36)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 1.7

    elif tile_id == 2:
        # HERO Tile 2: Hammered Containment Brass Accents with Warm Satin Luster (pbr_hammered_brass.png!)
        brass_base = _rgb("d8b46e")
        brass_hi = _rgb("f4dc9e")
        brass_dark = _rgb("8a6a36")
        aqua_patina = _rgb("549e9a")

        det = br_det if br_det is not None else (0.55 * med + 0.45 * fine)
        patina = np.clip(-0.44 * det + 0.30 * np.maximum(0.0, -macro) + 0.12 * np.maximum(0.0, med), 0.0, 1.0)
        pat_w = np.clip((patina - 0.56) * 0.75, 0.0, 0.24)
        burnish = np.clip(0.46 * np.maximum(0.0, det) + 0.26 * np.maximum(0.0, macro), 0.0, 0.60)

        if br_rgb is not None:
            br_luma = 0.299 * br_rgb[:, :, 0] + 0.587 * br_rgb[:, :, 1] + 0.114 * br_rgb[:, :, 2]
            br_norm = np.clip(br_luma / max(float(np.mean(br_luma)), 1e-4), 0.68, 1.36)
            color = np.clip(brass_base * br_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()

        color = color * (1.0 - 0.30 * patina[..., None]) + brass_dark * (0.30 * patina[..., None])
        color = color * (1.0 - burnish[..., None]) + brass_hi * burnish[..., None]
        color = color * (1.0 - pat_w[..., None]) + aqua_patina * pat_w[..., None]

        height = np.clip(0.52 + 0.24 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.16 * patina + 0.06 * burnish, 0.70, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.20 * patina + 0.14 * pat_w - 0.10 * burnish, 0.14, 0.56)
        metal = np.clip(0.78 - 0.28 * pat_w - 0.08 * patina + 0.06 * burnish, 0.44, 0.88)
        nstr = 2.9

    elif tile_id == 3:
        # HERO Tile 3: Light Satin Brushed Aerospace Silver-Titanium Containment Rings (EXACT SourceCrops/49.jpg!)
        ti_base = _rgb("bccbd4")
        ti_hi = _rgb("e2eef4")
        ti_dark = _rgb("748692")
        ocean_tint = _rgb("98bec8")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        brush = np.sin(2.0 * pi * (v * 74.0 + 0.15 * macro)) * 0.24
        wear = np.clip(0.42 * np.maximum(0.0, det) + 0.24 * np.maximum(0.0, macro), 0.0, 0.56)
        grime = np.clip(-0.36 * det + 0.20 * np.maximum(0.0, -macro), 0.0, 0.42)
        tint_w = np.clip(0.18 * np.maximum(0.0, med), 0.0, 0.20)

        if ti_rgb is not None:
            ti_luma = 0.299 * ti_rgb[:, :, 0] + 0.587 * ti_rgb[:, :, 1] + 0.114 * ti_rgb[:, :, 2]
            ti_norm = np.clip(ti_luma / max(float(np.mean(ti_luma)), 1e-4), 0.70, 1.34)
            color = np.clip(ti_base * ti_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(ti_base, (n, n, 3)).copy()

        color = color * (1.0 - 0.34 * grime[..., None]) + ti_dark * (0.34 * grime[..., None])
        color = color * (1.0 - wear[..., None]) + ti_hi * wear[..., None]
        color = color * (1.0 - tint_w[..., None]) + ocean_tint * tint_w[..., None]

        height = np.clip(0.52 + 0.20 * det + 0.09 * brush + 0.07 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.14 * grime + 0.05 * wear, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Satin aerospace titanium (metallic ~0.64 catches bright crisp neutral & cantina highlights — NEVER dark gray!)
        rough = np.clip(0.26 + 0.16 * grime - 0.10 * wear, 0.16, 0.52)
        metal = np.clip(0.64 - 0.10 * grime + 0.08 * wear, 0.44, 0.76)
        nstr = 2.6

    elif tile_id == 4:
        # HERO Tile 4: Radiant Lavender-Violet & Electric Ice-Cyan Emissive Core & Eye-Nodes (Pilot light!)
        lav_hi = _rgb("e8d8ff")
        lav_mid = _rgb("b894ff")
        cyan_core = _rgb("94f6ff")

        caustics = _caustic_web(u, v, macro, med, scale=4.0)
        w_cy = np.clip(0.32 + 0.28 * caustics + 0.14 * macro, 0.08, 0.62)
        w_hi = np.clip(0.34 * np.maximum(0.0, macro) + 0.22 * caustics, 0.0, 0.52)
        color = lav_mid * (1.0 - w_cy[..., None]) + cyan_core * w_cy[..., None]
        color = color * (1.0 - w_hi[..., None]) + lav_hi * w_hi[..., None]

        height = np.clip(0.50 + 0.06 * caustics + 0.04 * macro, 0.0, 1.0)
        ao = np.full((n, n), 0.99, dtype=np.float64)
        rough = np.full((n, n), 0.14, dtype=np.float64)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 0.7

    elif tile_id == 5:
        # HERO Tile 5: Luminous Seafoam-Mint & Aqua-Emerald Bioluminescent Marine Organelles (EXACT 49.jpg!)
        # Glowing green-cyan internal muscle-fiber ribbons, chest gill-chambers & flexible gel limb veins!
        mint_bright = _rgb("7effd4")
        mint_core = _rgb("4ae6b8")
        aqua_deep = _rgb("1fa09a")
        ice_vein = _rgb("d4fff5")

        fibers = np.sin(2.0 * pi * (u * 18.0 + 0.35 * macro)) * 0.5 + 0.5
        caustics = _caustic_web(u, v, macro, med, scale=5.0)
        deep_w = np.clip(0.34 * (1.0 - fibers) + 0.20 * np.maximum(0.0, -macro), 0.0, 0.48)
        hi_w = np.clip(0.34 * (fibers ** 2.2) + 0.26 * caustics, 0.0, 0.56)

        color = mint_core * (1.0 - deep_w[..., None]) + aqua_deep * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + mint_bright * hi_w[..., None]
        color = color * (1.0 - 0.22 * caustics[..., None]) + ice_vein * (0.22 * caustics[..., None])

        height = np.clip(0.50 + 0.20 * fibers + 0.12 * caustics + 0.06 * macro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.05 * fibers, 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.18 + 0.08 * (1.0 - fibers), 0.10, 0.32)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.0

    elif tile_id == 6:
        # Tile 6: Dark Deep-Ocean Vulcanized Pressure-Hose Rubber & Regulator Seal Gaskets
        rub_base = _rgb("1a2630")
        rub_hi = _rgb("354856")
        rub_deep = _rgb("0c1318")

        rib = np.sin(2.0 * pi * (v * 36.0 + 0.06 * macro))
        hi_w = np.clip(0.30 * np.maximum(0.0, rib) + 0.16 * np.maximum(0.0, macro), 0.0, 0.42)
        dp_w = np.clip(0.38 * np.maximum(0.0, -rib) + 0.20 * np.maximum(0.0, -macro), 0.0, 0.52)

        color = rub_base * (1.0 - dp_w[..., None]) + rub_deep * dp_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + rub_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.22 * rib + 0.08 * macro + 0.03 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * rib, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.14 * dp_w - 0.10 * hi_w, 0.26, 0.68)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 2.8

    elif tile_id == 7:
        # HERO Tile 7: Deep Iridescent Sea-Violet & Plum-Indigo Jellyfish Organelle Tissue
        # Adds vibrant deep-violet oceanic depth inside Echo-9's chest core, pelvis & suspended marine filaments!
        vio_mid = _rgb("5a3d9c")
        vio_deep = _rgb("2d1e5e")
        vio_hi = _rgb("9876e8")
        cyan_rim = _rgb("5ed8e6")

        caustics = _caustic_web(u, v, macro, med, scale=5.0)
        dp_w = np.clip(0.38 * np.maximum(0.0, -macro), 0.0, 0.48)
        hi_w = np.clip(0.34 * np.maximum(0.0, macro) + 0.20 * np.maximum(0.0, med), 0.0, 0.48)
        cy_w = np.clip(0.30 * caustics, 0.0, 0.34)

        color = vio_mid * (1.0 - dp_w[..., None]) + vio_deep * dp_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + vio_hi * hi_w[..., None]
        color = color * (1.0 - cy_w[..., None]) + cyan_rim * cy_w[..., None]

        height = np.clip(0.50 + 0.16 * macro + 0.14 * caustics + 0.04 * med, 0.0, 1.0)
        ao = np.clip(0.92 + 0.08 * macro, 0.72, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.22 + 0.10 * dp_w - 0.08 * cy_w, 0.12, 0.40)
        metal = np.full((n, n), 0.05, dtype=np.float64)
        nstr = 2.2

    elif tile_id == 8:
        # HERO Tile 8: Iridescent Seafoam-Cyan & Violet Undulating Ocean-Membrane Veil / Jellyfish-Frill Sheet!
        # Striated bioluminescent jellyfish-bell filaments with shimmering turquoise-to-lavender iridescence!
        veil_cyan = _rgb("64dce8")
        veil_violet = _rgb("7864cc")
        veil_deep = _rgb("2d6d8e")
        veil_glow = _rgb("c8fbff")

        rays = np.sin(2.0 * pi * (u * 22.0 + 0.18 * macro)) * 0.5 + 0.5
        fine_rays = np.sin(2.0 * pi * (u * 52.0 - 0.12 * med)) * 0.5 + 0.5
        frill_rib = np.clip(0.65 * (rays ** 2.4) + 0.35 * (fine_rays ** 2.0), 0.0, 1.0)
        caustics = _caustic_web(u, v, macro, med, scale=4.0)

        # Iridescent seafoam-to-violet gradient along drape height (v) + subtle glowing hem edge!
        vio_grad = np.clip(0.18 + 0.46 * (1.0 - v) + 0.18 * macro, 0.0, 0.68)
        hem_glow = np.exp(-(((v - 0.08) / 0.09) ** 2)) * 0.55
        rib_glow = np.clip(0.32 * frill_rib + 0.24 * caustics + hem_glow, 0.0, 0.68)

        color = veil_cyan * (1.0 - vio_grad[..., None]) + veil_violet * vio_grad[..., None]
        color = color * (1.0 - 0.26 * (1.0 - frill_rib)[..., None]) + veil_deep * (0.26 * (1.0 - frill_rib)[..., None])
        color = color * (1.0 - rib_glow[..., None]) + veil_glow * rib_glow[..., None]

        height = np.clip(0.46 + 0.26 * frill_rib + 0.14 * caustics + 0.08 * macro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.05 * frill_rib, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.14 + 0.08 * (1.0 - frill_rib), 0.08, 0.28)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.6

    elif tile_id == 9:
        # Tile 9: Deeper Iridescent Ocean-Violet Inner Membrane Lining Sheen
        in_teal = _rgb("368098")
        in_vio = _rgb("5c429e")
        in_hi = _rgb("8ce6f2")

        rays = np.sin(2.0 * pi * (u * 24.0 + 0.14 * macro)) * 0.5 + 0.5
        vio_w = np.clip(0.36 + 0.30 * (1.0 - v) + 0.16 * macro, 0.0, 0.68)
        hi_w = np.clip(0.28 * (rays ** 2.2), 0.0, 0.38)

        color = in_teal * (1.0 - vio_w[..., None]) + in_vio * vio_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + in_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.18 * rays + 0.10 * macro, 0.0, 1.0)
        ao = np.clip(0.94 + 0.06 * rays, 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.18 + 0.08 * (1.0 - rays), 0.10, 0.34)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.2

    elif tile_id == 10:
        # HERO Tile 10: Luminous Pale Ice-Cyan & Pearl-Aqua Branching Nerve Filaments & Veil Edge Ribs
        fil_base = _rgb("b4fbff")
        fil_hi = _rgb("ebffff")
        fil_mint = _rgb("7af2de")

        hi_w = np.clip(0.35 + 0.25 * macro, 0.10, 0.65)
        mt_w = np.clip(0.28 * np.maximum(0.0, -med), 0.0, 0.36)
        color = fil_base * (1.0 - mt_w[..., None]) + fil_mint * mt_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + fil_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.10 * macro + 0.04 * med, 0.0, 1.0)
        ao = np.full((n, n), 0.99, dtype=np.float64)
        rough = np.clip(0.12 + 0.04 * np.abs(macro), 0.06, 0.22)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 1.0

    else:  # tile_id == 11
        # Tile 11: Crystal-Aqua Suspended Micro-Bubbles & Glossy Wet Gel Specular Catchlights
        bub_base = _rgb("dcfcff")
        bub_hi = _rgb("ffffff")
        bub_lav = _rgb("c4d8ff")

        hi_w = np.clip(0.40 + 0.26 * macro, 0.12, 0.72)
        lv_w = np.clip(0.24 * np.maximum(0.0, -macro), 0.0, 0.32)
        color = bub_base * (1.0 - lv_w[..., None]) + bub_lav * lv_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + bub_hi * hi_w[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.01 * med, 0.0, 1.0)
        ao = np.full((n, n), 0.99, dtype=np.float64)
        rough = np.clip(0.05 + 0.02 * np.abs(macro), 0.02, 0.10)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 0.4

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp bioluminescent caustics, brushed titanium & brass."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v49_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'gel-born-biolum-pbr-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.20)\n"
        "c1.set_property('scale', 0.34)\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask gel-born-biolum-pbr-clarity)", flush=True)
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
    }
    loaded = [k for k, v in nanos.items() if v[0] is not None]
    print(f"Loaded Nano Banana Pro PBR tiles: {loaded}", flush=True)

    albedo_tiles, orm_tiles, nrm_tiles = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, nanos, TILE)
        albedo_tiles.append(c)
        orm_tiles.append(o)
        nrm_tiles.append(nm)

    p_alb = OUT_DIR / "v49_albedo.png"
    p_orm = OUT_DIR / "v49_orm.png"
    p_nrm = OUT_DIR / "v49_normal.png"
    _save_atlas(albedo_tiles, p_alb)
    _save_atlas(orm_tiles, p_orm)
    _save_atlas(nrm_tiles, p_nrm)
    _gimp_lookdev_pass(p_alb)
    print(f"Saved {p_alb.name}, {p_orm.name}, {p_nrm.name} ({TILE * 4}x{TILE * 3})", flush=True)


if __name__ == "__main__":
    main()
