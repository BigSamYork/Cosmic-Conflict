"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Reptilian Scale & Commander Salvage PBR atlas
for Voyager #47 Commander Krall ("The Scaled Heavyweight").

Team 3 — Studio Vespera:
Produces:
  tools/sunday/textures/v47_albedo.png  (sRGB base color with deep scale AO, GIMP 3.2 GEGL look-dev polished)
  tools/sunday/textures/v47_normal.png  (OpenGL tangent-space normal map — crisp imbricated 3D scale domes!)
  tools/sunday/textures/v47_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes armor, harness, hardware & commander battle-cloak with seamless Nano Banana PBR tiles:
  - pbr_brushed_titanium.png  -> Salvage steel chestplate, forearm bracers, back winch pack & knee pads
  - pbr_hammered_brass.png    -> Salvage winch shackles, rivets, buckles & cloak clasps
  - pbr_saddle_leather.png    -> Winch harness straps, utility belt, hip salvage pouches & tassets
  - pbr_wool_twill.png        -> Weathered dark-olive battle-cloak & ochre-brown lining

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Hero olive-moss overlapping dorsal reptilian scales (imbricated leaf/diamond domes + keels + shadow AO)
    1 = Heavy armored olive-bronze osteoderm shoulder/crest/limb scale plates (deep overlap + subtle ridge wear)
    2 = Aged hammered brass / bronze salvage shackles, clasps & rivets (pbr_hammered_brass.png)
    3 = Warm pale sand-ochre / parchment-tan segmented ventral belly, pec & jaw scutes (EXACT 47.jpg!)
  Row 1 (middle of PNG):
    4 = Molten amber-gold glowing reptilian iris & salvage status beacon (EMISSIVE slot!)
    5 = Weathered brushed titanium / salvage steel chestplate, bracers & winch housing (pbr_brushed_titanium.png)
    6 = Dark striated keratin horn / claws, dark slit pupils & vulcanized harness seals
    7 = Heavy weathered chestnut saddle leather harness, utility belt & hip pouches (pbr_saddle_leather.png)
  Row 2 (top of PNG):
    8 = Weathered dark-olive commander wool-twill battle-cloak (pbr_wool_twill.png)
    9 = Weathered matte-satin olive-gunmetal knee pads & heavy winch drum armor (pbr_brushed_titanium.png)
   10 = Warm weathered ochre-brown cloak lining & heavy trim twill (pbr_wool_twill.png)
   11 = Weathered warm ivory-horn fang / claw-tip & tactical stencil accent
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
    """Load a seamless Nano Banana PBR tile as (rgb_01, zero_mean_luma_detail in [-1, 1])."""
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


def _overlapping_reptile_scales(u, v, cols=12, rows=12, macro=None, med=None, keel_amp=0.18, pointy=0.85):
    """Generate razor-crisp overlapping imbricated reptilian scale domes with dark overlap crevices!

    Evaluates a true multi-row overlapping shingle/scale z-buffer so lower scale tips genuinely
    lap OVER the roots of the row beneath them, giving authentic draconian/crocodilian depth!
    Returns:
      height: [0, 1] scale dome relief with raised central osteoderm keel
      ao: [0.38, 1.0] deep inter-scale overlap shadow occlusion
      ridge: [0, 1] central longitudinal scale keel + crown highlight mask
      cell_var: [0, 1] deterministic per-scale natural tonal variation
    """
    if macro is None:
        macro = np.zeros_like(u)
    if med is None:
        med = np.zeros_like(u)

    # Organic slight warp so scale rows breathe naturally instead of looking rigidly mechanical
    uw = u * cols + 0.16 * macro + 0.05 * med
    vw = v * rows + 0.14 * macro + 0.04 * med

    best_h = np.zeros_like(u)
    best_ao = np.full_like(u, 0.42)
    best_ridge = np.zeros_like(u)
    best_var = np.full_like(u, 0.5)

    # Check neighboring overlapping rows/columns (staggered brick-shingle layout)
    # Higher row index overlaps lower row index (scales cascade downward along -v)
    base_row = np.floor(vw).astype(np.int32)
    for dr in (-1, 0, 1, 2):
        r_idx = base_row + dr
        stagger = 0.5 * (r_idx & 1)
        u_shift = uw - stagger
        base_col = np.floor(u_shift).astype(np.int32)
        for dc in (-1, 0, 1):
            c_idx = base_col + dc
            # Local coordinates centered on this scale cell
            lu = (u_shift - (c_idx + 0.5)) * 1.08  # roughly [-0.6, 0.6]
            lv = (vw - (r_idx + 0.5))              # roughly [-0.8, 0.8]

            # Pointed leaf/shield reptilian scale outline: wider near root (+lv), tapering to blunt point at (-lv)
            taper = np.clip(0.88 + 0.34 * lv * pointy, 0.38, 1.18)
            dx = lu / taper
            dy = (lv - 0.10) * 0.92
            rad2 = (dx / 0.56) ** 2 + (dy / 0.72) ** 2

            inside = rad2 < 1.0
            if not np.any(inside):
                continue

            # Convex domed scale body with subtle central dorsal keel ridge & upturned rim lip!
            dome = np.sqrt(np.clip(1.0 - rad2, 0.0, 1.0))
            keel = np.exp(-((dx / 0.16) ** 2)) * np.clip(1.0 - ((lv - 0.05) / 0.65) ** 2, 0.0, 1.0)
            # Slope upward slightly toward the overlapping lower tip so each scale catches top-down light!
            shingle_tilt = np.clip(0.68 - 0.30 * lv, 0.25, 1.05)
            h_val = (0.28 + 0.56 * (dome ** 0.72) + keel_amp * keel) * shingle_tilt

            # Deterministic per-scale natural hue/brightness variation (hash of wrapped cell id)
            rc = r_idx % rows
            cc = c_idx % cols
            hsh = np.sin(rc * 12.9898 + cc * 78.233) * 43758.5453
            cvar = hsh - np.floor(hsh)

            # Deep ambient occlusion right inside the tucked seam edge of each scale
            rim_ao = np.clip(0.42 + 0.58 * (dome ** 0.55), 0.42, 1.0)

            # Priority: scales from higher rows (dr larger) naturally overlap lower rows cleanly!
            # Use height + tiny row priority so overlapping tip crisply covers root below
            score = h_val + 0.06 * dr
            prev_score = best_h + 0.06 * (-2.0)  # compare against actual winning z-height
            # Actually track winning z directly using h_val + row ramp:
            win = inside & (h_val + 0.14 * (lv < 0.35) * (dr >= 0) > best_h - 0.02)
            # Clean painter's-order override: higher row (larger dr) wins wherever inside its solid mask!
            solid = rad2 < 0.92
            if dr > -1:
                win = solid & ((h_val > best_h * 0.68) | (best_h < 0.18))
            else:
                win = solid & (h_val > best_h)

            best_h = np.where(win, np.clip(h_val, 0.0, 1.0), best_h)
            best_ao = np.where(win, rim_ao, best_ao)
            best_ridge = np.where(win, np.clip(keel * dome, 0.0, 1.0), best_ridge)
            best_var = np.where(win, cvar, best_var)

    # Extra crisp crevice darkening along scale borders (gradient magnitude -> recessed seam!)
    gx = np.roll(best_h, -1, axis=1) - np.roll(best_h, 1, axis=1)
    gy = np.roll(best_h, -1, axis=0) - np.roll(best_h, 1, axis=0)
    edge_step = np.clip(np.sqrt(gx * gx + gy * gy) * 3.2, 0.0, 1.0)
    ao = np.clip(best_ao * (1.0 - 0.38 * edge_step), 0.36, 1.0)
    return np.clip(best_h, 0.0, 1.0), ao, best_ridge, best_var


def _make_tile(tile_id, nanos, n=TILE):
    rng = np.random.default_rng(47000 + tile_id * 389 + 19)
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
        # HERO Tile 0: Olive-Moss Overlapping Dorsal Reptilian Scales (EXACT SourceCrops/47.jpg!)
        olive_base = _rgb("5a6f40")
        olive_deep = _rgb("2d3b1f")
        olive_crown = _rgb("8a9e5c")
        warm_moss = _rgb("6e7b42")

        sc_h, sc_ao, sc_ridge, sc_var = _overlapping_reptile_scales(
            u, v, cols=11, rows=12, macro=macro, med=med, keel_amp=0.22, pointy=0.90
        )
        # Fine reptilian keratin micro-pebble grain on every scale surface
        grain = 0.5 * np.sin(2.0 * pi * (u * 54.0 + 0.3 * med)) * np.cos(2.0 * pi * (v * 54.0 - 0.3 * med))
        warm_w = np.clip(0.24 + 0.42 * sc_var + 0.16 * macro, 0.0, 0.65)
        crown_w = np.clip(0.42 * sc_ridge + 0.30 * np.maximum(0.0, sc_h - 0.56) * 2.2, 0.0, 0.68)
        crev_w = np.clip((1.0 - sc_ao) * 1.15, 0.0, 0.78)

        color = olive_base * (1.0 - warm_w[..., None]) + warm_moss * warm_w[..., None]
        color = color * (1.0 - crown_w[..., None]) + olive_crown * crown_w[..., None]
        color = color * (1.0 - crev_w[..., None]) + olive_deep * crev_w[..., None]

        height = np.clip(0.14 + 0.76 * sc_h + 0.03 * grain + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(sc_ao, 0.40, 1.0)
        color = np.clip(color * (0.48 + 0.52 * ao)[..., None], 0.0, 1.0)
        # Matte crevices, weathered satin reptilian scale domes & keels!
        rough = np.clip(0.72 - 0.28 * sc_h - 0.10 * sc_ridge + 0.04 * np.abs(med), 0.32, 0.86)
        metal = np.clip(0.04 + 0.08 * sc_ridge, 0.02, 0.14)
        nstr = 4.6

    elif tile_id == 1:
        # HERO Tile 1: Heavy Armored Olive-Bronze Osteoderm Shoulder / Crest / Limb Scale Plates
        armor_olive = _rgb("4a5d34")
        crevice = _rgb("232e18")
        bronze_edge = _rgb("8d9558")
        moss_mid = _rgb("5d6f40")

        sc_h, sc_ao, sc_ridge, sc_var = _overlapping_reptile_scales(
            u, v, cols=8, rows=9, macro=macro, med=med, keel_amp=0.28, pointy=1.05
        )
        # Subtle battle-scar striations & keratin growth rings across heavy armored osteoderms
        growth = np.sin(2.0 * pi * (v * 36.0 + 0.45 * sc_h + 0.15 * macro)) * 0.03
        mid_w = np.clip(0.22 + 0.38 * sc_var + 0.15 * macro, 0.0, 0.60)
        hi_w = np.clip(0.50 * sc_ridge + 0.26 * np.maximum(0.0, sc_h - 0.58) * 2.2, 0.0, 0.72)
        crev_w = np.clip((1.0 - sc_ao) * 1.25, 0.0, 0.82)

        color = armor_olive * (1.0 - mid_w[..., None]) + moss_mid * mid_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + bronze_edge * hi_w[..., None]
        color = color * (1.0 - crev_w[..., None]) + crevice * crev_w[..., None]

        height = np.clip(0.10 + 0.80 * sc_h + growth + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(sc_ao, 0.36, 1.0)
        color = np.clip(color * (0.46 + 0.54 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.68 - 0.28 * sc_h - 0.12 * sc_ridge + 0.04 * np.abs(med), 0.28, 0.84)
        metal = np.clip(0.06 + 0.12 * sc_ridge, 0.03, 0.20)
        nstr = 5.0

    elif tile_id == 2:
        # Aged Hammered Brass / Bronze Salvage Hardware (harmonized with Nano Banana pbr_hammered_brass!)
        brass_base = _rgb("b99352")
        brass_hi = _rgb("e2c27e")
        verdigris_pat = _rgb("54462c")

        det = br_det if br_det is not None else (0.5 * med + 0.5 * macro)
        patina = np.clip(-0.45 * macro + 0.22 * med - 0.28 * det, 0.0, 0.65)
        hi_w = np.clip(0.32 * np.maximum(0.0, det) + 0.18 * np.maximum(0.0, macro), 0.0, 0.58)

        if br_rgb is not None:
            color = 0.62 * br_rgb + 0.38 * brass_base
        else:
            color = brass_base.copy()
        color = color * (1.0 - patina[..., None] * 0.55) + verdigris_pat * (patina[..., None] * 0.55)
        color = color * (1.0 - hi_w[..., None]) + brass_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.24 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.18 * patina + 0.06 * det, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.24 * patina - 0.10 * np.maximum(0.0, det) + 0.03 * fine, 0.16, 0.64)
        metal = np.clip(0.88 - 0.22 * patina + 0.06 * np.maximum(0.0, det), 0.56, 0.96)
        nstr = 3.2

    elif tile_id == 3:
        # HERO Tile 3: Warm Olive-Sand / Parchment-Khaki Organic Ventral Reptilian Scutes (EXACT 47.jpg!)
        tan_base = _rgb("b8ad74")
        tan_hi = _rgb("d3ca92")
        tan_seam = _rgb("6d653a")
        olive_blend = _rgb("8f8d56")

        # Soft organic curved crocodilian ventral scute bands (zero harsh brick lines!)
        v_warp = v * 7.0 + 0.36 * macro + 0.18 * np.sin(2.0 * pi * u * 2.0 + 0.9 * macro)
        u_warp = u * 2.0 + 0.28 * macro + 0.14 * med
        sv = v_warp % 1.0
        su = (u_warp + 0.42 * np.sin(pi * np.floor(v_warp))) % 1.0

        h_groove = np.exp(-((np.minimum(sv, 1.0 - sv) / 0.062) ** 2)) * 0.64
        v_groove = np.exp(-((np.minimum(su, 1.0 - su) / 0.085) ** 2)) * 0.24
        groove = np.clip(h_groove + v_groove * (1.0 - 0.5 * h_groove), 0.0, 0.78)

        pillow = (np.sin(pi * sv) ** 0.48) * (0.88 + 0.12 * (np.sin(pi * su) ** 0.45))
        pebble = 0.5 * np.sin(2.0 * pi * (u * 56.0 + 0.45 * med)) * np.cos(2.0 * pi * (v * 56.0 - 0.45 * med))
        wrinkle = np.sin(2.0 * pi * (v * 20.0 + 0.35 * macro)) * 0.14

        ol_w = np.clip(0.22 + 0.30 * macro + 0.12 * med, 0.0, 0.52)
        hi_w = np.clip(0.28 * pillow * (1.0 - groove), 0.0, 0.38)
        color = tan_base * (1.0 - ol_w[..., None]) + olive_blend * ol_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + tan_hi * hi_w[..., None]
        color = color * (1.0 - 0.48 * groove[..., None]) + tan_seam * (0.48 * groove[..., None])

        height = np.clip(0.42 + 0.38 * pillow - 0.20 * groove + 0.03 * wrinkle + 0.025 * pebble + 0.012 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.24 * groove + 0.03 * pillow, 0.66, 1.0)
        color = np.clip(color * (0.68 + 0.32 * ao)[..., None], 0.0, 1.0)
        rough = np.clip(0.56 + 0.12 * groove - 0.08 * pillow + 0.03 * np.abs(med), 0.38, 0.76)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.4

    elif tile_id == 4:
        # EMISSIVE SLOT: Intense Glowing Molten Amber-Gold Reptilian Iris & Salvage Beacon (EXACT 47.jpg eyes!)
        amber = _rgb("ffc43d")
        hot_gold = _rgb("fff6be")
        burnt_rim = _rgb("d46b12")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-((r_c / 0.90) ** 2))
        iris_rays = 0.5 + 0.5 * np.sin(18.0 * np.arctan2(v - 0.5, u - 0.5) + 0.6 * macro)
        color = burnt_rim * (1.0 - glow[..., None]) + amber * glow[..., None]
        color = np.clip(color + (0.52 * (glow ** 1.4) + 0.14 * iris_rays * glow)[..., None] * (hot_gold - amber), 0.0, 1.0)
        height = 0.50 + 0.06 * glow + 0.03 * iris_rays
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.12, dtype=np.float64)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # Weathered Brushed Titanium / Salvage Steel Armor (harmonized with Nano Banana pbr_brushed_titanium!)
        steel_base = _rgb("9ba3a6")
        steel_hi = _rgb("cfd7da")
        steel_dark = _rgb("545c60")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        # Subtle panel bevel seams + brushed combat wear
        scratches = np.clip(np.maximum(0.0, det - 0.25) * 1.4, 0.0, 1.0)
        grime = np.clip(-0.40 * macro + 0.20 * med, 0.0, 0.52)

        if ti_rgb is not None:
            # Lift Nano Banana brushed titanium cleanly to SourceCrops/47.jpg's crisp steel-grey chestplate tone!
            ti_lift = np.clip(ti_rgb * 1.42 + 0.08, 0.0, 1.0)
            color = 0.55 * ti_lift + 0.45 * steel_base
        else:
            color = steel_base.copy()
        color = color * (1.0 - grime[..., None] * 0.45) + steel_dark * (grime[..., None] * 0.45)
        color = color * (1.0 - 0.35 * scratches[..., None]) + steel_hi * (0.35 * scratches[..., None])

        height = np.clip(0.52 + 0.20 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.95 - 0.16 * grime + 0.05 * scratches, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.34 + 0.18 * grime - 0.12 * scratches + 0.03 * np.abs(med), 0.18, 0.62)
        metal = np.clip(0.82 - 0.16 * grime + 0.10 * scratches, 0.56, 0.94)
        nstr = 2.8

    elif tile_id == 6:
        # Dark Striated Keratin Horn / Claws, Dark Reptilian Slit Pupils & Rubber Harness Seals
        horn_dark = _rgb("423123")
        horn_root = _rgb("1d150f")
        horn_streak = _rgb("806449")

        striation = (
            np.sin(2.0 * pi * (u * 14.0 + 0.42 * macro + 0.16 * med)) * 0.45
            + np.sin(2.0 * pi * (u * 38.0 - 0.30 * med)) * 0.25
        )
        ring = np.sin(2.0 * pi * (v * 10.0 + 0.35 * macro)) * 0.30
        hi_w = np.clip(0.26 * np.maximum(0.0, striation) + 0.26 * v + 0.12 * macro, 0.0, 0.58)
        dark_w = np.clip(0.42 * (1.0 - v) + 0.22 * np.maximum(0.0, -striation), 0.0, 0.68)

        color = horn_dark * (1.0 - hi_w[..., None]) + horn_streak * hi_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + horn_root * dark_w[..., None]

        height = np.clip(0.50 + 0.14 * striation + 0.10 * ring + 0.06 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.92 + 0.06 * striation, 0.70, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.36 + 0.14 * (1.0 - v) + 0.05 * np.abs(med), 0.20, 0.60)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 2.4

    elif tile_id == 7:
        # Heavy Weathered Chestnut Saddle Leather (harmonized with Nano Banana pbr_saddle_leather!)
        leather_base = _rgb("5c3d28")
        leather_burnish = _rgb("855a3b")
        leather_crease = _rgb("2d1c12")

        det = le_det if le_det is not None else (0.5 * med + 0.5 * fine)
        crease = np.clip(-0.45 * det + 0.25 * np.maximum(0.0, -macro), 0.0, 0.72)
        burnish = np.clip(0.35 * np.maximum(0.0, det) + 0.25 * np.maximum(0.0, macro), 0.0, 0.55)

        if le_rgb is not None:
            # Blend Nano Banana saddle leather with warm chestnut tint matching 47.jpg pouches & straps!
            le_warm = np.clip(le_rgb * np.array([1.35, 1.08, 0.88]), 0.0, 1.0)
            color = 0.62 * le_warm + 0.38 * leather_base
        else:
            color = leather_base.copy()
        color = color * (1.0 - crease[..., None] * 0.52) + leather_crease * (crease[..., None] * 0.52)
        color = color * (1.0 - burnish[..., None] * 0.38) + leather_burnish * (burnish[..., None] * 0.38)

        height = np.clip(0.50 + 0.24 * det + 0.10 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.22 * crease + 0.05 * burnish, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.18 * crease - 0.14 * burnish + 0.03 * fine, 0.34, 0.86)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.4

    elif tile_id == 8:
        # Weathered Dark-Olive Commander Wool-Twill Battle-Cloak (harmonized with Nano Banana pbr_wool_twill!)
        olive_cloth = _rgb("38432b")
        olive_hi = _rgb("546340")
        fold_dark = _rgb("1d2416")
        dust_tint = _rgb("787158")

        twill = 0.5 * np.sin(2.0 * pi * (u * 64.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 64.0 - u * 16.0))
        if wo_det is not None:
            twill = 0.38 * twill + 0.62 * wo_det
        drape = 0.48 * macro + 0.32 * np.sin(2.0 * pi * (u * 3.0 + 0.30 * macro) + 0.8 * v)
        dust = np.clip(-0.22 * drape + 0.16 * med, 0.0, 0.22)

        dark_w = np.clip(-0.38 * drape, 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = olive_cloth * (1.0 - dark_w[..., None]) + fold_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + olive_hi * hi_w[..., None]
        color = color * (1.0 - dust[..., None]) + dust_tint * dust[..., None]

        height = np.clip(0.52 + 0.16 * twill + 0.16 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.10 * drape + 0.04 * twill, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med - 0.03 * twill + 0.02 * fine, 0.72, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 3.0

    elif tile_id == 9:
        # Weathered Olive-Gunmetal / Bronze-Steel Knee Pads & Heavy Winch Core (pbr_brushed_titanium!)
        gunmetal = _rgb("696857")
        edge_wear = _rgb("9c9b88")
        recess = _rgb("3a3a30")

        det = ti_det if ti_det is not None else (0.5 * med + 0.5 * fine)
        scratches = np.clip(np.maximum(0.0, det - 0.28) * 1.35, 0.0, 1.0)
        grime = np.clip(-0.42 * macro + 0.20 * med, 0.0, 0.54)

        if ti_rgb is not None:
            ti_tint = np.clip(ti_rgb * np.array([1.05, 1.04, 0.88]), 0.0, 1.0)
            color = 0.50 * ti_tint + 0.50 * gunmetal
        else:
            color = gunmetal.copy()
        color = color * (1.0 - grime[..., None] * 0.48) + recess * (grime[..., None] * 0.48)
        color = color * (1.0 - 0.34 * scratches[..., None]) + edge_wear * (0.34 * scratches[..., None])

        height = np.clip(0.50 + 0.20 * det + 0.08 * macro + 0.02 * micro, 0.0, 1.0)
        ao = np.clip(0.94 - 0.16 * grime + 0.05 * scratches, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.16 * grime - 0.16 * scratches + 0.03 * np.abs(med), 0.22, 0.72)
        metal = np.clip(0.52 - 0.14 * grime + 0.26 * scratches, 0.28, 0.86)
        nstr = 2.8

    elif tile_id == 10:
        # Rich Weathered Dark Olive-Umber Cloak Inner Lining & Frontier Trim (pbr_wool_twill!)
        lining_base = _rgb("473b29")
        lining_hi = _rgb("63543b")
        lining_dark = _rgb("292116")

        twill = 0.5 * np.sin(2.0 * pi * (u * 58.0 + v * 14.0)) + 0.5 * np.sin(2.0 * pi * (v * 58.0 - u * 14.0))
        if wo_det is not None:
            twill = 0.45 * twill + 0.55 * wo_det
        drape = 0.45 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro) + 0.7 * v)

        dark_w = np.clip(-0.34 * drape, 0.0, 0.46)
        hi_w = np.clip(0.24 * np.maximum(0.0, drape) + 0.12 * np.maximum(0.0, twill), 0.0, 0.38)
        color = lining_base * (1.0 - dark_w[..., None]) + lining_dark * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + lining_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.14 * twill + 0.14 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.08 * drape, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.06 * med - 0.03 * twill, 0.70, 0.95)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.7

    else:  # tile_id == 11
        # Warm Weathered Ivory-Bone / Pale Keratin (fang accents, claw tips, harness stencil)
        ivory = _rgb("dcd0ad")
        ivory_hi = _rgb("f2ead0")
        ivory_root = _rgb("988864")

        striation = np.sin(2.0 * pi * (u * 32.0 + 0.2 * macro)) * 0.4 + 0.3 * med
        dark_w = np.clip(0.32 * (1.0 - v) + 0.16 * np.maximum(0.0, -striation), 0.0, 0.52)
        hi_w = np.clip(0.28 * v + 0.14 * np.maximum(0.0, striation), 0.0, 0.45)
        color = ivory * (1.0 - dark_w[..., None]) + ivory_root * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + ivory_hi * hi_w[..., None]

        height = np.clip(0.52 + 0.12 * striation + 0.05 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.95 + 0.04 * striation, 0.78, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.36 + 0.10 * (1.0 - v) + 0.04 * np.abs(med), 0.22, 0.58)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 2.0

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-crisp reptilian scale & leather clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v47_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'scale-relief-clarity')\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask scale-relief-clarity)", flush=True)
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

    p_albedo = OUT_DIR / "v47_albedo.png"
    p_orm = OUT_DIR / "v47_orm.png"
    p_normal = OUT_DIR / "v47_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)

    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
