"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Horned Nomad PBR atlas
for Voyager #50 Warlord Gorr ("The Horned Nomad").

Team 3 — Studio Vespera:
"Gorr wears the last strip of a banner now cut into blankets."

Produces:
  tools/sunday/textures/v50_albedo.png  (sRGB base color with deep bone/horn/weave AO, GIMP 3.2 GEGL polished)
  tools/sunday/textures/v50_normal.png  (OpenGL tangent-space normal map — crisp annular horn ridges & bone plates!)
  tools/sunday/textures/v50_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes every armor, leather, hardware & weathered banner surface with seamless Nano Banana Pro PBR tiles:
  - pbr_wool_twill.png        -> Weathered one-sided nomad banner-cloak, cowl, tattered loincloth & dark nomad trousers
  - pbr_saddle_leather.png    -> Crossed chest bandoliers, war-belt, hip pouches, boot straps & tasset trim
  - pbr_brushed_titanium.png  -> Belt buckle, bandolier chest clasp, knee shields, jaw bezel & dark forged iron
  - pbr_hammered_brass.png    -> Weathered bronze armor plates, spiked pauldron/gauntlets, greaves & horn-rings

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Weathered desert-taupe nomad banner-cloak wool-twill (faded clan stripe, sun-bleached dust wear, fray grain)
    1 = Weathered hammered nomad bronze-iron armor (spiked pauldron, spiked gauntlets, greaves & jaw flanges)
    2 = Aged hammered nomad brass / warm bronze trim (horn rings, brooch clasp, rivets & belt studs)
    3 = Warm sandstone-ochre segmented alien bone/carapace (tapered skull plates, plated chest/abs & plated arms)
  Row 1 (middle of PNG):
    4 = Fierce glowing sky-cyan / ice-blue nomad eyes & forehead third-eye medallion jewel (EMISSIVE slot!)
    5 = Weathered brushed titanium/steel (belt buckle, round pectoral clasp, knee shields & jaw trim)
    6 = Deeply annular-ridged & striated bone/keratin nomad horns, dark eye sockets & hoof-claw tips
    7 = Heavy scarred dark-brown nomad saddle leather (crossed bandoliers, war-belt, 3 hip pouches & straps)
  Row 2 (top of PNG):
    8 = Weathered dark olive-charcoal desert nomad trousers & armored undersuit twill
    9 = Darkened forged iron / gunmetal steel (armored jaw hinge/bezel, recessed buckle core & dark rivets)
   10 = Darker weathered umber-taupe nomad banner lining, tattered loincloth & hip tasset cloth
   11 = Weathered pale sandstone-ivory bone highlights (skull ridge crests, pauldron bone spikes & toe claws)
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
    rng = np.random.default_rng(50000 + tile_id * 419 + 23)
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

    if tile_id == 0:
        # HERO Tile 0: Weathered Desert-Taupe Nomad Banner-Cloak Wool-Twill (pbr_wool_twill!)
        # "Gorr wears the last strip of a banner now cut into blankets."
        banner_base = _rgb("7b644c")
        banner_sun = _rgb("a58e71")
        banner_fold = _rgb("423426")
        clan_stripe = _rgb("4f3626")
        ochre_thread = _rgb("9c7c52")
        dust_bleach = _rgb("b8a586")

        twill = (
            0.50 * np.sin(2.0 * pi * (u * 56.0 + v * 14.0))
            + 0.50 * np.sin(2.0 * pi * (v * 56.0 - u * 14.0))
        )
        if wo_det is not None:
            twill = 0.34 * twill + 0.66 * wo_det

        # Weathered woven banner threads, subtle faded nomadic clan band & sun-bleached sand-dust wear
        warp_slub = np.sin(2.0 * pi * (u * 30.0 + 0.25 * macro)) * 0.16 + np.sin(2.0 * pi * (v * 38.0 + 0.20 * med)) * 0.14
        drape = 0.48 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.85 * v)

        # Faded clan banner stripe & weathered geometric woven motif (worn & broken by desert travel!)
        stripe_a = np.exp(-(((v - 0.18 + 0.010 * np.sin(2.0 * pi * u * 6.0)) / 0.032) ** 2))
        stripe_b = np.exp(-(((v - 0.25 + 0.008 * np.cos(2.0 * pi * u * 12.0)) / 0.012) ** 2))
        diamond_motif = np.exp(-(((v - 0.215) / 0.022) ** 2)) * np.clip(np.cos(2.0 * pi * u * 10.0), 0.0, 1.0)
        stripe_wear = np.clip(0.52 + 0.46 * macro - 0.28 * np.abs(med), 0.10, 0.82)
        stripe_mask = np.clip((stripe_a * 0.65 + stripe_b * 0.48) * stripe_wear, 0.0, 0.64)
        motif_mask = np.clip(diamond_motif * stripe_wear * 0.52, 0.0, 0.45)

        # Frayed thread scuffing & desert sand-dust weathering in cloth troughs
        dust_w = np.clip(0.18 + 0.26 * np.maximum(0.0, -drape) + 0.16 * med, 0.0, 0.32)
        sun_w = np.clip(0.30 * np.maximum(0.0, drape) + 0.18 * np.maximum(0.0, twill), 0.0, 0.42)
        fold_w = np.clip(-0.42 * drape, 0.0, 0.50)

        if wo_rgb is not None:
            wo_luma = 0.299 * wo_rgb[:, :, 0] + 0.587 * wo_rgb[:, :, 1] + 0.114 * wo_rgb[:, :, 2]
            wo_norm = np.clip(wo_luma / max(float(np.mean(wo_luma)), 1e-4), 0.58, 1.38)
            color = np.clip(banner_base * wo_norm[..., None], 0.0, 1.0)
        else:
            color = np.broadcast_to(banner_base, (n, n, 3)).copy()

        color = color * (1.0 - fold_w[..., None]) + banner_fold * fold_w[..., None]
        color = color * (1.0 - sun_w[..., None]) + banner_sun * sun_w[..., None]
        color = color * (1.0 - stripe_mask[..., None]) + clan_stripe * stripe_mask[..., None]
        color = color * (1.0 - motif_mask[..., None]) + ochre_thread * motif_mask[..., None]
        color = color * (1.0 - dust_w[..., None] * 0.52) + dust_bleach * (dust_w[..., None] * 0.52)

        height = np.clip(0.50 + 0.19 * twill + 0.16 * drape + 0.08 * warp_slub + 0.04 * stripe_mask + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.11 * drape + 0.05 * twill - 0.06 * stripe_mask, 0.56, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.88 + 0.06 * med - 0.04 * twill + 0.02 * fine, 0.74, 0.98)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 3.5

    elif tile_id == 1:
        # HERO Tile 1: Weathered Hammered Nomad Bronze-Iron Armor (pauldron, spiked gauntlets, greaves, jaw flanges!)
        bronze_base = _rgb("796249")
        bronze_hi = _rgb("b29874")
        bronze_dark = _rgb("3d2f22")
        sand_patina = _rgb("635743")

        det_b = br_det if br_det is not None else (0.5 * med + 0.5 * macro)
        det_t = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        det = 0.62 * det_b + 0.38 * det_t

        # Hammered dimples, forged battle-scars & sandy oxidized crevice patina
        scratches = np.clip(np.maximum(0.0, det_t - 0.32) * 1.45, 0.0, 1.0)
        patina = np.clip(-0.42 * macro + 0.24 * med - 0.22 * det, 0.0, 0.62)
        hi_w = np.clip(0.32 * np.maximum(0.0, det) + 0.26 * scratches, 0.0, 0.58)

        if br_rgb is not None and ti_rgb is not None:
            br_t = np.clip(br_rgb * np.array([0.82, 0.74, 0.62]), 0.0, 1.0)
            ti_t = np.clip(ti_rgb * np.array([1.06, 0.94, 0.76]), 0.0, 1.0)
            color = 0.45 * br_t + 0.22 * ti_t + 0.33 * bronze_base
        else:
            color = np.broadcast_to(bronze_base, (n, n, 3)).copy()

        color = color * (1.0 - patina[..., None] * 0.55) + sand_patina * (patina[..., None] * 0.55)
        color = color * (1.0 - np.clip(-0.35 * det, 0.0, 0.45)[..., None]) + bronze_dark * np.clip(-0.35 * det, 0.0, 0.45)[..., None]
        color = color * (1.0 - hi_w[..., None]) + bronze_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.24 * det + 0.10 * macro + 0.05 * scratches + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.93 - 0.22 * patina + 0.06 * det, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.22 * patina - 0.14 * scratches + 0.03 * np.abs(med), 0.22, 0.74)
        metal = np.clip(0.70 - 0.22 * patina + 0.16 * scratches, 0.38, 0.90)
        nstr = 3.3

    elif tile_id == 2:
        # Aged Hammered Nomad Brass / Warm Bronze Hardware (horn rings, cloak pin, rivets & studs — pbr_hammered_brass!)
        brass_base = _rgb("b89860")
        brass_hi = _rgb("e6cb8e")
        brass_pat = _rgb("57462d")

        det = br_det if br_det is not None else (0.5 * med + 0.5 * macro)
        patina = np.clip(-0.44 * macro + 0.22 * med - 0.28 * det, 0.0, 0.62)
        hi_w = np.clip(0.34 * np.maximum(0.0, det) + 0.18 * np.maximum(0.0, macro), 0.0, 0.58)

        if br_rgb is not None:
            color = 0.62 * br_rgb + 0.38 * brass_base
        else:
            color = np.broadcast_to(brass_base, (n, n, 3)).copy()
        color = color * (1.0 - patina[..., None] * 0.54) + brass_pat * (patina[..., None] * 0.54)
        color = color * (1.0 - hi_w[..., None]) + brass_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.24 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.18 * patina + 0.06 * det, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.22 * patina - 0.10 * np.maximum(0.0, det) + 0.03 * fine, 0.16, 0.62)
        metal = np.clip(0.88 - 0.20 * patina + 0.06 * np.maximum(0.0, det), 0.58, 0.96)
        nstr = 3.2

    elif tile_id == 3:
        # HERO Tile 3: Warm Sandstone-Ochre Alien Bone / Dermal Carapace (EXACT SourceCrops/50.jpg!)
        # Organic porous ossified bone & weathered desert-chitin mottling (ZERO artificial horizontal zebra stripes!)
        bone_base = _rgb("a5916e")
        bone_hi = _rgb("c8b691")
        bone_crevice = _rgb("574934")
        ochre_var = _rgb("857252")

        # Organic multi-scale weathered bone micro-relief, fine travertine dermal pores & subtle irregular sutures!
        mottle = 0.52 * macro + 0.34 * med + 0.14 * fine
        # Irregular organic bone sutures (curved & faint — NEVER parallel horizontal bands!)
        suture_field = np.sin(2.0 * pi * (u * 3.0 + 0.55 * macro + 0.25 * med)) * np.cos(2.0 * pi * (v * 3.0 - 0.48 * macro + 0.22 * med))
        suture = np.exp(-((np.abs(suture_field) / 0.065) ** 2)) * np.clip(0.35 + 0.45 * med, 0.0, 0.75)

        # Fine wind-eroded bone pores & subtle pebble dermal osteoderm grain
        pores = np.clip(-fine * 0.60 - 0.35 * micro, 0.0, 1.0) ** 2.3
        pebble = 0.5 * np.sin(2.0 * pi * (u * 42.0 + 0.50 * med)) * np.cos(2.0 * pi * (v * 42.0 - 0.50 * med))
        subtle_leather = le_det * 0.22 if le_det is not None else 0.0

        var_w = np.clip(0.28 + 0.36 * macro + 0.18 * med, 0.0, 0.62)
        hi_w = np.clip(0.32 * np.maximum(0.0, mottle) + 0.12 * np.maximum(0.0, pebble), 0.0, 0.44)
        crev_w = np.clip(0.34 * suture + 0.22 * pores + 0.20 * np.maximum(0.0, -mottle), 0.0, 0.58)

        color = bone_base * (1.0 - var_w[..., None]) + ochre_var * var_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + bone_hi * hi_w[..., None]
        color = color * (1.0 - crev_w[..., None]) + bone_crevice * crev_w[..., None]

        height = np.clip(0.50 + 0.20 * mottle + 0.06 * pebble + subtle_leather - 0.14 * suture - 0.09 * pores + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.18 * suture - 0.12 * pores + 0.05 * mottle, 0.62, 1.0)
        color = np.clip(color * (0.70 + 0.30 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.16 * suture + 0.10 * pores - 0.08 * np.maximum(0.0, mottle) + 0.03 * np.abs(med), 0.38, 0.84)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.6

    elif tile_id == 4:
        # EMISSIVE SLOT: Fierce Glowing Sky-Cyan / Ice-Blue Nomad Eyes & Forehead Medallion Jewel!
        cyan_mid = _rgb("6ce8ff")
        cyan_core = _rgb("e6fdff")
        cyan_rim = _rgb("1d7ea3")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-((r_c / 0.86) ** 2))
        rays = 0.5 + 0.5 * np.sin(16.0 * np.arctan2(v - 0.5, u - 0.5) + 0.5 * macro)
        color = cyan_rim * (1.0 - glow[..., None]) + cyan_mid * glow[..., None]
        color = np.clip(color + (0.58 * (glow ** 1.35) + 0.12 * rays * glow)[..., None] * (cyan_core - cyan_mid), 0.0, 1.0)
        height = 0.50 + 0.08 * glow + 0.03 * rays
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.10, dtype=np.float64)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # Weathered Brushed Titanium / Frontier Steel (belt buckle, round pectoral clasp, knee shields, jaw rim!)
        steel_base = _rgb("90989b")
        steel_hi = _rgb("c8d0d3")
        steel_dark = _rgb("4f565a")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        scratches = np.clip(np.maximum(0.0, det - 0.24) * 1.45, 0.0, 1.0)
        grime = np.clip(-0.40 * macro + 0.22 * med, 0.0, 0.52)

        if ti_rgb is not None:
            ti_lift = np.clip(ti_rgb * 1.36 + 0.07, 0.0, 1.0)
            color = 0.56 * ti_lift + 0.44 * steel_base
        else:
            color = np.broadcast_to(steel_base, (n, n, 3)).copy()
        color = color * (1.0 - grime[..., None] * 0.46) + steel_dark * (grime[..., None] * 0.46)
        color = color * (1.0 - 0.34 * scratches[..., None]) + steel_hi * (0.34 * scratches[..., None])

        height = np.clip(0.52 + 0.20 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.18 * grime + 0.05 * scratches, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.34 + 0.18 * grime - 0.12 * scratches + 0.03 * np.abs(med), 0.18, 0.64)
        metal = np.clip(0.84 - 0.16 * grime + 0.10 * scratches, 0.56, 0.94)
        nstr = 2.9

    elif tile_id == 6:
        # HERO Tile 6: Deeply Annular-Ridged & Striated Nomad Bone/Keratin Horns (EXACT SourceCrops/50.jpg!)
        # Strong transverse annular growth rings along v + longitudinal keratin striations along u!
        horn_mid = _rgb("78644d")
        horn_crest = _rgb("b09b7c")
        horn_groove = _rgb("2f2419")
        horn_tip = _rgb("463728")

        # Sharp asymmetric transverse annular keratin growth ridges (sawtooth-ribbed ram/nomad horn!)
        phase = v * 14.0 + 0.22 * macro + 0.08 * np.sin(2.0 * pi * u * 3.0)
        frac = phase % 1.0
        # Asymmetric growth ring: steep shadowed step on one side, domed ridge crest on the other!
        annular_ridge = np.clip(np.sin(pi * (frac ** 0.62)), 0.0, 1.0) ** 1.25
        annular_groove = np.exp(-((np.minimum(frac, 1.0 - frac) / 0.11) ** 2))

        # Longitudinal keratin grain striations running lengthwise down the horn
        flute = (
            0.55 * np.sin(2.0 * pi * (u * 18.0 + 0.28 * macro + 0.12 * med))
            + 0.30 * np.sin(2.0 * pi * (u * 44.0 - 0.22 * med))
            + 0.15 * fine
        )
        crest_w = np.clip(0.56 * annular_ridge + 0.18 * np.maximum(0.0, flute), 0.0, 0.70)
        groove_w = np.clip(0.76 * annular_groove + 0.22 * np.maximum(0.0, -flute), 0.0, 0.86)
        dark_end = np.clip(0.28 * (1.0 - v), 0.0, 0.35)

        color = horn_mid * (1.0 - crest_w[..., None]) + horn_crest * crest_w[..., None]
        color = color * (1.0 - groove_w[..., None]) + horn_groove * groove_w[..., None]
        color = color * (1.0 - dark_end[..., None]) + horn_tip * dark_end[..., None]

        height = np.clip(
            0.34 + 0.46 * annular_ridge - 0.26 * annular_groove + 0.10 * flute + 0.04 * macro + 0.02 * micro,
            0.0, 1.0,
        )
        ao = np.clip(0.96 - 0.42 * annular_groove + 0.05 * annular_ridge, 0.44, 1.0)
        color = np.clip(color * (0.58 + 0.42 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.20 * annular_groove - 0.18 * annular_ridge + 0.04 * np.abs(med), 0.32, 0.84)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 4.8

    elif tile_id == 7:
        # Heavy Scarred Dark-Brown Nomad Saddle Leather (bandoliers, war-belt, 3 pouches & straps — pbr_saddle_leather!)
        leather_base = _rgb("573e2b")
        leather_burnish = _rgb("846043")
        leather_crease = _rgb("291b11")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        crease = np.clip(-0.46 * det + 0.26 * np.maximum(0.0, -macro), 0.0, 0.74)
        burnish = np.clip(0.36 * np.maximum(0.0, det) + 0.24 * np.maximum(0.0, macro), 0.0, 0.56)

        if le_rgb is not None:
            le_warm = np.clip(le_rgb * np.array([1.22, 1.00, 0.82]), 0.0, 1.0)
            color = 0.62 * le_warm + 0.38 * leather_base
        else:
            color = np.broadcast_to(leather_base, (n, n, 3)).copy()
        color = color * (1.0 - crease[..., None] * 0.54) + leather_crease * (crease[..., None] * 0.54)
        color = color * (1.0 - burnish[..., None] * 0.40) + leather_burnish * (burnish[..., None] * 0.40)

        height = np.clip(0.50 + 0.25 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.24 * crease + 0.05 * burnish, 0.56, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.18 * crease - 0.14 * burnish + 0.03 * fine, 0.34, 0.86)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.5

    elif tile_id == 8:
        # Weathered Dark Olive-Charcoal Desert Nomad Trousers & Undersuit Twill (pbr_wool_twill!)
        cloth_base = _rgb("4a4438")
        cloth_hi = _rgb("696150")
        cloth_dark = _rgb("25221c")
        dust = _rgb("7e735f")

        twill = (
            0.5 * np.sin(2.0 * pi * (u * 62.0 + v * 16.0))
            + 0.5 * np.sin(2.0 * pi * (v * 62.0 - u * 16.0))
        )
        if wo_det is not None:
            twill = 0.38 * twill + 0.62 * wo_det
        drape = 0.46 * macro + 0.30 * np.sin(2.0 * pi * (u * 4.0 + 0.28 * macro) + 0.8 * v)
        dust_w = np.clip(-0.18 * drape + 0.18 * med, 0.0, 0.24)
        dark_w = np.clip(-0.38 * drape, 0.0, 0.50)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.12 * np.maximum(0.0, twill), 0.0, 0.40)

        color = cloth_base * (1.0 - dark_w[..., None]) + cloth_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + cloth_hi * hi_w[..., None]
        color = color * (1.0 - dust_w[..., None]) + dust * dust_w[..., None]

        height = np.clip(0.50 + 0.16 * twill + 0.15 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.10 * drape + 0.04 * twill, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.03 * twill + 0.02 * fine, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.9

    elif tile_id == 9:
        # Darkened Forged Iron / Gunmetal Steel (armored jaw hinge, eye bezel, recessed seams — pbr_brushed_titanium!)
        iron_base = _rgb("3d3b37")
        iron_edge = _rgb("72706b")
        iron_deep = _rgb("1d1c1a")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        scratches = np.clip(np.maximum(0.0, det - 0.30) * 1.4, 0.0, 1.0)
        grime = np.clip(-0.42 * macro + 0.22 * med, 0.0, 0.55)

        if ti_rgb is not None:
            ti_dark = np.clip(ti_rgb * 0.66, 0.0, 1.0)
            color = 0.50 * ti_dark + 0.50 * iron_base
        else:
            color = np.broadcast_to(iron_base, (n, n, 3)).copy()
        color = color * (1.0 - grime[..., None] * 0.50) + iron_deep * (grime[..., None] * 0.50)
        color = color * (1.0 - 0.36 * scratches[..., None]) + iron_edge * (0.36 * scratches[..., None])

        height = np.clip(0.50 + 0.20 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.92 - 0.18 * grime + 0.05 * scratches, 0.60, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.44 + 0.18 * grime - 0.16 * scratches + 0.03 * np.abs(med), 0.22, 0.72)
        metal = np.clip(0.76 - 0.16 * grime + 0.14 * scratches, 0.46, 0.92)
        nstr = 2.9

    elif tile_id == 10:
        # Darker Weathered Umber-Taupe Banner Lining, Tattered Loincloth & Tasset Cloth (pbr_wool_twill!)
        lining_base = _rgb("634f3c")
        lining_hi = _rgb("897157")
        lining_dark = _rgb("362a1e")

        twill = (
            0.5 * np.sin(2.0 * pi * (u * 58.0 + v * 14.0))
            + 0.5 * np.sin(2.0 * pi * (v * 58.0 - u * 14.0))
        )
        if wo_det is not None:
            twill = 0.42 * twill + 0.58 * wo_det
        drape = 0.48 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.26 * macro) + 0.75 * v)

        dark_w = np.clip(-0.38 * drape, 0.0, 0.50)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = lining_base * (1.0 - dark_w[..., None]) + lining_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + lining_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.16 * twill + 0.15 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.92 + 0.10 * drape, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.03 * twill, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 2.9

    else:  # tile_id == 11
        # Weathered Pale Sandstone-Ivory Bone Highlights (brow/cheek crests, pauldron bone spikes, toe claws)
        ivory = _rgb("d4c4a4")
        ivory_hi = _rgb("ebe0c7")
        ivory_root = _rgb("8d7a5b")

        striation = np.sin(2.0 * pi * (u * 28.0 + 0.22 * macro)) * 0.42 + 0.28 * med
        dark_w = np.clip(0.36 * (1.0 - v) + 0.18 * np.maximum(0.0, -striation), 0.0, 0.56)
        hi_w = np.clip(0.28 * v + 0.16 * np.maximum(0.0, striation), 0.0, 0.46)
        color = ivory * (1.0 - dark_w[..., None]) + ivory_root * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + ivory_hi * hi_w[..., None]

        height = np.clip(0.52 + 0.14 * striation + 0.06 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.04 * striation, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.12 * (1.0 - v) + 0.04 * np.abs(med), 0.26, 0.66)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.2

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-crisp horn ridges, bone seams & weathered weave."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v50_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'nomad-ridge-weave-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.25)\n"
        "c1.set_property('scale', 0.34)\n"
        "c1.set_property('threshold', 0.006)\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask nomad-ridge-weave-clarity)", flush=True)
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
        "brass": _load_nano_tile("pbr_hammered_brass.png", TILE),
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

    p_albedo = OUT_DIR / "v50_albedo.png"
    p_orm = OUT_DIR / "v50_orm.png"
    p_normal = OUT_DIR / "v50_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)

    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
