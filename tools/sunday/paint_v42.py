"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Glacial Ice, Arctic Basalt
& Frost-Weathered Expedition Mantle PBR atlas for Voyager #42 Korgath ("The Living Glacier").

Team 3 — Studio Vespera:
"The blue heart of the glacier holds a record of ancient weather."

Produces:
  tools/sunday/textures/v42_albedo.png  (sRGB base color with fractured ice depth & basalt AO, GIMP 3.2 GEGL polished)
  tools/sunday/textures/v42_normal.png  (OpenGL tangent-space normal map — crisp glacial fractures, basalt crags & wool twill!)
  tools/sunday/textures/v42_orm.png     (R=AO, G=Roughness, B=Metallic — true matte basalt / frosted stone / glossy ice contrast!)

Harmonizes woven mantle, trim & frosted alloy surfaces with seamless Nano Banana Pro PBR tiles:
  - pbr_wool_twill.png        -> Frost-encrusted dark-slate expedition cloak/mantle, lining & tasset cloth
  - pbr_brushed_titanium.png  -> Frosted arctic-steel collar rivets, tasset studs & glacial plate micro-wear
  - pbr_saddle_leather.png    -> Rugged arctic strap/binding grain for mantle edge & tasset tabs

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Pale frosted glacial stone-ice armor plates (primary faceted torso, thigh, gauntlet & shin slabs)
    1 = Cooler blue-grey dense glacial armor plates (pauldrons, knee boulders, layered rib & hip plates)
    2 = Frosted arctic-steel / dark-silver collar rivets, tasset studs & mechanical frost-bound clasps
    3 = Chiseled pale glacial-quartz cranium & enclosed crystalline visor-mask plating
  Row 1 (middle of PNG):
    4 = Controlled deep cold arctic-azure emissive core (recessed Gaze eyes & compact internal heart core — ZERO glare!)
    5 = Translucent-look fractured glacial-blue crystal ice (crown horns, dorsal glacier spires, forearm blades, heart facets)
    6 = Rugged dark arctic slate-basalt rock & striated dark joint core (neck, flanks, joints, shadowed heart cavity, treads)
    7 = Frost-encrusted dark-slate arctic expedition cloak/mantle (harmonized pbr_wool_twill.png with frost rime!)
  Row 2 (top of PNG):
    8 = Deep frozen-slate / arctic-navy inner cloak lining & tasset cloth backing (pbr_wool_twill.png)
    9 = Deep abyssal glacier-blue fractured ice (recessed crystal roots, deep heart cavity facets & wet-ice bevels)
   10 = Frost-rimmed weathered slate-silver cloak border & split tasset binding weave
   11 = Pale wind-scoured snow-frost & bright crystalline crest highlights (crown keel, ice ridge peaks)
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


def _voronoi_facets(rng, n, num_cells=26):
    """Tileable 2D Voronoi crystal/stone fracture map returning (f1, edge_dist, cell_id_norm)."""
    pts_x = rng.uniform(0.0, 1.0, num_cells)
    pts_y = rng.uniform(0.0, 1.0, num_cells)
    cell_val = rng.uniform(0.0, 1.0, num_cells)

    yy, xx = np.mgrid[0:n, 0:n] / float(n)
    d1 = np.full((n, n), 1e9, dtype=np.float64)
    d2 = np.full((n, n), 1e9, dtype=np.float64)
    cid = np.zeros((n, n), dtype=np.float64)

    for px, py, cv in zip(pts_x, pts_y, cell_val):
        dx = np.abs(xx - px)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(yy - py)
        dy = np.minimum(dy, 1.0 - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        m1 = dist < d1
        d2 = np.where(m1, d1, np.minimum(d2, dist))
        d1 = np.where(m1, dist, d1)
        cid = np.where(m1, cv, cid)

    edge = np.clip((d2 - d1) * np.sqrt(num_cells) * 1.4, 0.0, 1.0)
    return d1 * np.sqrt(num_cells), edge, cid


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
    rng = np.random.default_rng(42000 + tile_id * 521 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    ti_rgb, ti_det = nanos["titanium"]
    le_rgb, le_det = nanos["leather"]
    wo_rgb, wo_det = nanos["wool"]

    if tile_id == 0:
        # HERO Tile 0: Pale Frosted Glacial Stone-Ice Armor Plates (EXACT SourceCrops/42.jpg!)
        # Bold chiseled blue-grey glacial stone-ice slabs with subtle internal ice veins, frost rime & crisp planar facets!
        stone_base = _rgb("b4c0cc")
        stone_hi = _rgb("dee7f0")
        stone_mid = _rgb("8d9eb0")
        fracture_cool = _rgb("5f7388")
        ice_tint = _rgb("7eadd2")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=10)
        crack = np.exp(-((edge / 0.085) ** 2))
        fine_vein = np.exp(-((np.abs(np.sin(2.0 * pi * (u * 3.0 + v * 2.0 + 0.42 * macro))) / 0.045) ** 2)) * 0.35
        all_cracks = np.clip(crack * 0.55 + fine_vein, 0.0, 0.72)

        # Broad sculptural glacial-ice sheen + subtle wind-scoured frost dust (NO busy cobblestone grid!)
        facet_shade = (cid - 0.5) * 0.16 + 0.24 * macro + 0.10 * med
        frost_dust = np.clip(0.24 + 0.32 * np.maximum(0.0, med) + 0.14 * np.maximum(0.0, fine), 0.0, 0.48)
        glacial_vein = np.clip(0.28 * np.maximum(0.0, -macro) + 0.18 * fine_vein, 0.0, 0.40)
        ti_wear = ti_det * 0.12 if ti_det is not None else 0.0

        color = stone_base * (1.0 - 0.34 * np.clip(-facet_shade, 0.0, 1.0)[..., None]) + stone_mid * (0.34 * np.clip(-facet_shade, 0.0, 1.0)[..., None])
        color = color * (1.0 - 0.32 * np.clip(facet_shade + 0.22 * frost_dust, 0.0, 1.0)[..., None]) + stone_hi * (0.32 * np.clip(facet_shade + 0.22 * frost_dust, 0.0, 1.0)[..., None])
        color = color * (1.0 - 0.24 * glacial_vein[..., None]) + ice_tint * (0.24 * glacial_vein[..., None])
        color = color * (1.0 - 0.28 * all_cracks[..., None]) + fracture_cool * (0.28 * all_cracks[..., None])

        height = np.clip(0.56 + 0.12 * (cid - 0.5) + 0.14 * macro + 0.06 * med + ti_wear - 0.18 * all_cracks + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.14 * all_cracks + 0.04 * macro, 0.72, 1.0)
        color = np.clip(color * (0.80 + 0.20 * ao)[..., None], 0.0, 1.0)
        # Frosted matte-to-satin stone-ice contrast
        rough = np.clip(0.40 + 0.24 * frost_dust + 0.10 * all_cracks - 0.12 * np.maximum(0.0, facet_shade) + 0.03 * np.abs(med), 0.20, 0.76)
        metal = np.clip(0.08 + 0.06 * np.maximum(0.0, facet_shade) - 0.04 * frost_dust, 0.02, 0.18)
        nstr = 2.8

    elif tile_id == 1:
        # HERO Tile 1: Cooler Dense Blue-Grey Faceted Glacial Armor (pauldrons, knee boulders, layered chest/greaves!)
        plate_base = _rgb("94a4b6")
        plate_hi = _rgb("c6d4e2")
        plate_deep = _rgb("55677b")
        ice_glint = _rgb("6fa2ca")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=9)
        crack = np.exp(-((edge / 0.090) ** 2))
        strata = np.sin(2.0 * pi * (u * 2.0 + v * 6.0 + 0.36 * macro)) * 0.20 + 0.12 * med
        ti_wear = ti_det * 0.14 if ti_det is not None else 0.0

        hi_w = np.clip(0.26 * np.maximum(0.0, cid - 0.44) + 0.20 * np.maximum(0.0, strata), 0.0, 0.44)
        ice_w = np.clip(0.28 * np.maximum(0.0, -macro) + 0.14 * np.abs(strata), 0.0, 0.38)
        dark_w = np.clip(0.30 * crack + 0.18 * np.maximum(0.0, -strata), 0.0, 0.44)

        color = plate_base * (1.0 - ice_w[..., None]) + ice_glint * ice_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + plate_hi * hi_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + plate_deep * dark_w[..., None]

        height = np.clip(0.54 + 0.12 * (cid - 0.5) + 0.12 * strata + ti_wear - 0.18 * crack + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.16 * crack + 0.05 * macro, 0.70, 1.0)
        color = np.clip(color * (0.78 + 0.22 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.36 + 0.14 * crack - 0.12 * hi_w + 0.05 * np.abs(med), 0.18, 0.68)
        metal = np.clip(0.14 + 0.08 * hi_w - 0.04 * crack, 0.04, 0.26)
        nstr = 3.0

    elif tile_id == 2:
        # Frosted Arctic-Steel / Dark-Silver Collar Rivets, Tasset Studs & Clasp Hardware (pbr_brushed_titanium!)
        steel_base = _rgb("788999")
        steel_hi = _rgb("c8dae8")
        steel_dark = _rgb("36424f")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        scratches = np.clip(np.maximum(0.0, det - 0.26) * 1.45, 0.0, 1.0)
        rime = np.clip(-0.36 * macro + 0.26 * med, 0.0, 0.54)

        if ti_rgb is not None:
            ti_cool = np.clip(ti_rgb * np.array([0.98, 1.06, 1.18]) + 0.04, 0.0, 1.0)
            color = 0.55 * ti_cool + 0.45 * steel_base
        else:
            color = np.broadcast_to(steel_base, (n, n, 3)).copy()
        color = color * (1.0 - rime[..., None] * 0.42) + steel_dark * (rime[..., None] * 0.42)
        color = color * (1.0 - 0.38 * scratches[..., None]) + steel_hi * (0.38 * scratches[..., None])

        height = np.clip(0.52 + 0.20 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.18 * rime + 0.05 * scratches, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.24 * rime - 0.12 * scratches + 0.03 * np.abs(med), 0.16, 0.66)
        metal = np.clip(0.82 - 0.24 * rime + 0.10 * scratches, 0.44, 0.94)
        nstr = 3.0

    elif tile_id == 3:
        # HERO Tile 3: Chiseled Pale Glacial-Quartz Cranium & Enclosed Crystalline Visor-Mask (EXACT 42.jpg!)
        # Clean, monolithic ice-grey quartz facets with delicate internal frost veins (NO noisy dark crack web!)
        helm_base = _rgb("c0ccd8")
        helm_hi = _rgb("e6eff7")
        helm_shadow = _rgb("788ca0")
        ice_blue = _rgb("90bde0")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=12)
        crack = np.exp(-((edge / 0.075) ** 2))
        frost_grain = 0.52 * macro + 0.30 * med + 0.18 * fine

        hi_w = np.clip(0.28 * np.maximum(0.0, cid - 0.42) + 0.18 * np.maximum(0.0, frost_grain), 0.0, 0.44)
        ice_w = np.clip(0.20 * np.maximum(0.0, -macro), 0.0, 0.28)
        crack_w = np.clip(0.22 * crack + 0.14 * np.maximum(0.0, -frost_grain), 0.0, 0.34)

        color = helm_base * (1.0 - ice_w[..., None]) + ice_blue * ice_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + helm_hi * hi_w[..., None]
        color = color * (1.0 - crack_w[..., None]) + helm_shadow * crack_w[..., None]

        height = np.clip(0.55 + 0.10 * (cid - 0.5) + 0.09 * frost_grain - 0.14 * crack + 0.018 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.12 * crack + 0.03 * macro, 0.78, 1.0)
        color = np.clip(color * (0.84 + 0.16 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.12 * crack - 0.09 * hi_w + 0.04 * np.abs(med), 0.16, 0.56)
        metal = np.clip(0.10 + 0.06 * hi_w, 0.04, 0.20)
        nstr = 2.4

    elif tile_id == 4:
        # EMISSIVE SLOT (CONTROLLED, ZERO GLARE!): Deep Cold Arctic-Azure Gaze & Compact Recessed Heart Core!
        # Deliberately rich deep sapphire-azure -> ice-blue center (NO blown-out pure white wash!)
        core_rim = _rgb("144a75")
        core_mid = _rgb("369bd4")
        core_hi = _rgb("8cd8f7")

        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-((r_c / 0.78) ** 2))
        vein = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 4.0 + v * 6.0 + 0.4 * macro))
        color = core_rim * (1.0 - glow[..., None]) + core_mid * glow[..., None]
        color = np.clip(color + (0.42 * (glow ** 1.5) + 0.12 * vein * glow)[..., None] * (core_hi - core_mid), 0.0, 1.0)
        height = 0.50 + 0.08 * glow + 0.04 * vein
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.14, dtype=np.float64)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 1.0

    elif tile_id == 5:
        # HERO Tile 5: Translucent-Look Fractured Glacial-Blue Crystal Ice (NON-EMISSIVE PBR — ZERO GLARE!)
        # Internal frozen weather bubbles, air-pocket striations & conchoidal cleavage facets!
        # Used on crown horns, huge dorsal glacier spires, forearm ice blades, and outer chest diamond heart!
        ice_deep = _rgb("2d6d9e")
        ice_mid = _rgb("6eb9e6")
        ice_bright = _rgb("b8e5fa")
        bubble_frost = _rgb("def4ff")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=20)
        cleave = np.exp(-((edge / 0.11) ** 2))
        # Frozen ancient-weather vertical glacial striations & trapped air bubbles!
        striation = (
            0.52 * np.sin(2.0 * pi * (u * 14.0 + 0.35 * macro + 0.14 * med))
            + 0.30 * np.sin(2.0 * pi * (u * 32.0 - v * 6.0 + 0.22 * med))
            + 0.18 * fine
        )
        # Trapped frozen bubbles along stratified ice layers
        bubbles = np.clip(np.sin(2.0 * pi * (u * 26.0 + 0.6 * med)) * np.cos(2.0 * pi * (v * 34.0 - 0.5 * macro)), 0.0, 1.0) ** 6.0

        # Natural gradient from deep arctic blue at base/depth to luminous pale glacial-ice facets!
        depth_t = np.clip(0.28 + 0.58 * v + 0.22 * (cid - 0.5) + 0.14 * macro, 0.0, 1.0)
        color = ice_deep * (1.0 - depth_t[..., None]) + ice_mid * depth_t[..., None]
        hi_w = np.clip(0.46 * (depth_t ** 1.6) + 0.22 * np.maximum(0.0, striation), 0.0, 0.68)
        color = color * (1.0 - hi_w[..., None]) + ice_bright * hi_w[..., None]
        color = color * (1.0 - 0.55 * bubbles[..., None]) + bubble_frost * (0.55 * bubbles[..., None])
        # Crisp bright internal fracture catchlights + deep edge refraction!
        color = np.clip(color + (0.18 * cleave)[..., None] * np.array([0.55, 0.82, 1.0]), 0.0, 1.0)

        height = np.clip(0.52 + 0.22 * (cid - 0.5) + 0.12 * striation + 0.06 * bubbles - 0.22 * cleave + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.14 * cleave + 0.05 * depth_t, 0.72, 1.0)
        color = np.clip(color * (0.80 + 0.20 * ao)[..., None], 0.0, 1.0)
        # Glossy crystalline ice faces with subtle frosted bubble streaks
        rough = np.clip(0.14 + 0.16 * bubbles + 0.10 * cleave + 0.04 * np.abs(med), 0.08, 0.42)
        metal = np.clip(0.22 + 0.14 * depth_t - 0.08 * bubbles, 0.10, 0.42)
        nstr = 3.6

    elif tile_id == 6:
        # HERO Tile 6: Rugged Dark Arctic Slate-Basalt Rock & Striated Joints (EXACT SourceCrops/42.jpg!)
        # Deep charcoal-slate basalt with craggy rock facets, horizontal striated muscle-rock ribs & frost crevices
        basalt_base = _rgb("2b323d")
        basalt_hi = _rgb("4d5968")
        basalt_deep = _rgb("14181f")
        frost_trace = _rgb("6e859c")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=30)
        crag = np.exp(-((edge / 0.15) ** 2))
        # Striated basalt joint ribbing (matching dark ribbed flanks/neck/inner-thighs in SourceCrops/42.jpg!)
        rib = (
            0.55 * np.sin(2.0 * pi * (v * 18.0 + 0.24 * macro))
            + 0.30 * np.sin(2.0 * pi * (u * 8.0 + v * 36.0 + 0.18 * med))
            + 0.15 * fine
        )
        hi_w = np.clip(0.30 * np.maximum(0.0, rib) + 0.22 * np.maximum(0.0, cid - 0.45), 0.0, 0.48)
        deep_w = np.clip(0.58 * crag + 0.28 * np.maximum(0.0, -rib), 0.0, 0.78)
        frost_w = np.clip(0.18 * crag * np.maximum(0.0, med), 0.0, 0.22)

        color = basalt_base * (1.0 - hi_w[..., None]) + basalt_hi * hi_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + basalt_deep * deep_w[..., None]
        color = color * (1.0 - frost_w[..., None]) + frost_trace * frost_w[..., None]

        height = np.clip(0.50 + 0.18 * rib + 0.14 * (cid - 0.5) - 0.28 * crag + 0.04 * fine + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.92 - 0.36 * crag + 0.06 * rib, 0.42, 1.0)
        color = np.clip(color * (0.64 + 0.36 * ao)[..., None], 0.0, 1.0)
        # Matte rugged arctic basalt stone (high roughness contrasting sharply with glossy glacier crystals!)
        rough = np.clip(0.76 + 0.14 * crag - 0.08 * hi_w + 0.04 * np.abs(med), 0.58, 0.96)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 4.6

    elif tile_id == 7:
        # HERO Tile 7: Frost-Encrusted Dark-Slate Arctic Expedition Mantle (harmonized pbr_wool_twill.png!)
        mantle_base = _rgb("313d4d")
        mantle_hi = _rgb("506278")
        mantle_fold = _rgb("1a212b")
        frost_rime = _rgb("a6c2da")
        ice_band = _rgb("638cb0")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 56.0 + v * 14.0))
            + 0.50 * np.sin(2.0 * pi * (v * 56.0 - u * 14.0))
        )
        if wo_det is not None:
            twill = 0.32 * twill + 0.68 * wo_det

        drape = 0.48 * macro + 0.32 * np.sin(2.0 * pi * (u * 3.0 + 0.26 * macro) + 0.85 * v)
        # Frost-rime encrustation clinging to lower mantle hem & woven fold ridges!
        hem_frost = np.clip(1.0 - v * 2.8 + 0.35 * macro + 0.22 * med, 0.0, 1.0) ** 1.7
        ridge_frost = np.clip(0.28 * hem_frost + 0.18 * np.maximum(0.0, drape) * np.maximum(0.0, med), 0.0, 0.48)

        # Subtle woven arctic expedition geometric border band near lower hem (v ~ 0.14..0.22)
        band_a = np.exp(-(((v - 0.16 + 0.006 * np.sin(2.0 * pi * u * 8.0)) / 0.022) ** 2))
        chevron = np.exp(-(((v - 0.205) / 0.016) ** 2)) * np.clip(np.cos(2.0 * pi * u * 12.0), 0.0, 1.0)
        band_mask = np.clip((band_a * 0.55 + chevron * 0.45) * (0.65 + 0.35 * macro), 0.0, 0.52)

        if wo_rgb is not None:
            wo_luma = 0.299 * wo_rgb[:, :, 0] + 0.587 * wo_rgb[:, :, 1] + 0.114 * wo_rgb[:, :, 2]
            wo_norm = np.clip(wo_luma / max(float(np.mean(wo_luma)), 1e-4), 0.56, 1.38)
            color = np.clip(mantle_base * wo_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(mantle_base, (n, n, 3)).copy()

        fold_w = np.clip(-0.44 * drape, 0.0, 0.52)
        hi_w = np.clip(0.30 * np.maximum(0.0, drape) + 0.16 * np.maximum(0.0, twill), 0.0, 0.42)
        color = color * (1.0 - fold_w[..., None]) + mantle_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + mantle_hi * hi_w[..., None]
        color = color * (1.0 - band_mask[..., None]) + ice_band * band_mask[..., None]
        color = color * (1.0 - ridge_frost[..., None] * 0.62) + frost_rime * (ridge_frost[..., None] * 0.62)

        height = np.clip(0.50 + 0.20 * twill + 0.16 * drape + 0.08 * ridge_frost + 0.04 * band_mask + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.11 * drape + 0.05 * twill - 0.05 * band_mask, 0.56, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Matte heavy wool-twill with slightly cooler crisp frost-rime patches
        rough = np.clip(0.88 - 0.22 * ridge_frost + 0.05 * med - 0.03 * twill, 0.54, 0.98)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.6

    elif tile_id == 8:
        # Deep Frozen-Slate / Arctic-Navy Inner Mantle Lining & Tasset Backing (pbr_wool_twill!)
        lining_base = _rgb("222b37")
        lining_hi = _rgb("3a4a5e")
        lining_dark = _rgb("12171e")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 60.0 + v * 16.0))
            + 0.50 * np.sin(2.0 * pi * (v * 60.0 - u * 16.0))
        )
        if wo_det is not None:
            twill = 0.40 * twill + 0.60 * wo_det
        drape = 0.46 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.24 * macro) + 0.8 * v)

        dark_w = np.clip(-0.40 * drape, 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = lining_base * (1.0 - dark_w[..., None]) + lining_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + lining_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.16 * twill + 0.14 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * drape, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.03 * twill, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.9

    elif tile_id == 9:
        # Deep Abyssal Glacier-Blue Fractured Ice (crystal bases, deep heart facets & dark glacial undercuts)
        abyss_deep = _rgb("1b3f63")
        abyss_mid = _rgb("3673a6")
        abyss_glint = _rgb("78bde8")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=22)
        crack = np.exp(-((edge / 0.12) ** 2))
        vein = np.sin(2.0 * pi * (u * 10.0 + v * 6.0 + 0.4 * macro))

        mid_w = np.clip(0.45 + 0.35 * (cid - 0.5) + 0.20 * macro, 0.0, 0.85)
        glint_w = np.clip(0.32 * crack + 0.18 * np.maximum(0.0, vein), 0.0, 0.48)
        color = abyss_deep * (1.0 - mid_w[..., None]) + abyss_mid * mid_w[..., None]
        color = color * (1.0 - glint_w[..., None]) + abyss_glint * glint_w[..., None]

        height = np.clip(0.50 + 0.20 * (cid - 0.5) + 0.10 * vein - 0.24 * crack + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.20 * crack, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.16 + 0.10 * crack + 0.04 * np.abs(med), 0.10, 0.38)
        metal = np.clip(0.24 + 0.10 * glint_w, 0.12, 0.42)
        nstr = 3.5

    elif tile_id == 10:
        # Frost-Rimmed Weathered Slate-Silver Mantle Border & Tasset Leather-Cloth Binding
        trim_base = _rgb("5c7187")
        trim_frost = _rgb("a9c4dc")
        trim_dark = _rgb("2a3644")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        if wo_det is not None:
            det = 0.55 * det + 0.45 * wo_det
        frost_w = np.clip(0.26 * np.maximum(0.0, det) + 0.22 * np.maximum(0.0, macro), 0.0, 0.48)
        dark_w = np.clip(-0.38 * det + 0.20 * np.maximum(0.0, -macro), 0.0, 0.52)

        color = trim_base * (1.0 - dark_w[..., None]) + trim_dark * dark_w[..., None]
        color = color * (1.0 - frost_w[..., None]) + trim_frost * frost_w[..., None]

        height = np.clip(0.50 + 0.22 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.93 - 0.18 * dark_w + 0.05 * frost_w, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.62 - 0.14 * frost_w + 0.14 * dark_w, 0.38, 0.88)
        metal = np.full((n, n), 0.05, dtype=np.float64)
        nstr = 3.3

    else:  # tile_id == 11
        # Pale Wind-Scoured Snow-Frost & Bright Glacial Crest Highlights
        frost_base = _rgb("ccd9e6")
        frost_hi = _rgb("eef6fc")
        frost_cool = _rgb("8ca9c4")

        _, edge, cid = _voronoi_facets(rng, n, num_cells=24)
        crack = np.exp(-((edge / 0.11) ** 2))
        hi_w = np.clip(0.36 * np.maximum(0.0, cid - 0.35) + 0.22 * np.maximum(0.0, macro), 0.0, 0.56)
        cool_w = np.clip(0.32 * crack + 0.22 * np.maximum(0.0, -macro), 0.0, 0.48)

        color = frost_base * (1.0 - cool_w[..., None]) + frost_cool * cool_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_hi * hi_w[..., None]

        height = np.clip(0.54 + 0.14 * (cid - 0.5) + 0.08 * macro - 0.18 * crack + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.16 * crack, 0.72, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.14 * crack - 0.08 * hi_w, 0.16, 0.56)
        metal = np.clip(0.14 + 0.08 * hi_w, 0.06, 0.26)
        nstr = 2.8

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-crisp glacial facets, basalt crags & frost twill."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v42_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'glacier-facet-basalt-clarity')\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask glacier-facet-basalt-clarity)", flush=True)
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
        "titanium": _load_nano_tile("pbr_brushed_titanium.png", TILE),
        "leather": _load_nano_tile("pbr_saddle_leather.png", TILE),
        "wool": _load_nano_tile("pbr_wool_twill.png", TILE),
    }
    print(
        "Nano Banana tiles loaded:",
        {k: (v[0] is not None) for k, v in nanos.items()},
        flush=True,
    )

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, nanos, TILE)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v42_albedo.png"
    p_orm = OUT_DIR / "v42_orm.png"
    p_normal = OUT_DIR / "v42_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)

    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
