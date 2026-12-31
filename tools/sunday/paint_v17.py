"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Iridescent Aurora-Borealis,
Pearlescent Celadon-Aqua & Amethyst Skin, Sunlit-Gold Signal Filigree & Gossamer Silk PBR atlas
for Voyager #17 Nomi Vance ("The Aurora Dancer").

Team 3 — Studio Vespera:
"Nomi teaches docking crews to signal through a radio blackout."

Produces:
  tools/sunday/textures/v17_albedo.png  (sRGB base color with iridescent sheen + GIMP 3.2 pass)
  tools/sunday/textures/v17_normal.png  (OpenGL tangent-space normal map — gossamer weave, silk folds, skin & tendril striations)
  tools/sunday/textures/v17_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes gossamer aurora drapes & veil ribbons with seamless Nano Banana textile weave:
  textures/nano_banana/pbr_wool_twill.png

Atlas layout (Blender bottom-to-top before PNG flip -> glTF V=0..1):
  Row 0 (bottom of PNG, V=0/3..1/3):
    0 = GOSSAMER_DRAPE : Sheer opalescent pearlescent white-aqua-lilac gossamer silk hip cloth (Nano Banana twill micro-weave)
    1 = IRID_BODICE    : Opalescent iridescent ocean-teal -> sunlit-gold -> rose-coral bodice shimmer with signal veins
    2 = AURORA_GOLD    : Luminous champagne & rose-gold organic signal filigree, chest starburst trim & hem piping
    3 = AURORA_VISAGE  : Silky pearlescent celadon-aqua & pale-lavender dancer facial skin (soft glowing brow/cheeks)
  Row 1 (middle of PNG, V=1/3..2/3):
    4 = AURORA_GLOW    : EMISSIVE Slot 1 — Radiant warm sunlit-gold & pale aurora-aqua bioluminescence (Gaze, sternum core, signal tips)
    5 = AQUA_SKIN      : Luminous celadon-aqua / turquoise-mint iridescent dancer skin (shoulders, chest, abs, thighs, shins)
    6 = VIOLET_SKIN    : Deep luminous amethyst-lavender / periwinkle dancer skin (outer limbs, flanks, hands, feet, condyles)
    7 = VEIL_RIBBON    : Multi-chromatic aurora-borealis gossamer trailing veil silk (teal -> gold -> rose-orchid + fine weave)
  Row 2 (top of PNG, V=2/3..3/3):
    8 = ROSE_PEARL     : Soft opalescent rose-quartz & blush-orchid pearlescent sheen (ears, lips, collarbone accents)
    9 = WRIST_SIGNAL   : Vertical gradient amethyst-lavender -> luminous sunlit lime-gold -> aqua-gold glowing forearm/shin skin!
   10 = DRAPE_LINING   : Sheer iridescent ice-aqua & lavender inner silk lining with rose-gold & pale-cyan aurora-wave hem embroidery
   11 = CREST_AURORA   : Vertical gradient rose-orchid roots -> pearlescent lavender -> luminous ice-cyan tips (swept hair-crest & wisps!)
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


def _height_to_normal(height, strength=2.6):
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -dx, -dy, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _load_nano_luma(name, n=TILE):
    """Load a seamless Nano Banana PBR tile as zero-mean normalized luminance detail in [-1, 1]."""
    p = NANO_DIR / name
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    low = _blur_wrap(luma, 16.0)
    detail = luma - low
    std = float(np.std(detail))
    return np.clip(detail / max(std * 2.4, 1e-5), -1.0, 1.0)


def _aurora_veins(rng, n, u, v, freq=4.0, sharpness=0.14):
    """Delicate organic bioluminescent aurora signal filaments rippling through iridescent skin/bodice."""
    w1 = _tile_noise(rng, n, (2, 4, 8))
    w2 = _tile_noise(rng, n, (6, 12, 20))
    wave_a = np.sin(2.0 * pi * (u * freq + 0.35 * w1) + 1.4 * np.sin(2.0 * pi * v * 2.0 + 0.6 * w2))
    wave_b = np.sin(2.0 * pi * (v * (freq * 0.75) - 0.30 * w1) + 1.1 * np.cos(2.0 * pi * u * 2.0))
    vein_a = np.exp(-((wave_a / sharpness) ** 2))
    vein_b = np.exp(-((wave_b / (sharpness * 1.2)) ** 2)) * 0.65
    sparkle = np.clip(0.5 + 0.5 * w2, 0.0, 1.0)
    return np.clip((vein_a + vein_b * 0.55) * (0.45 + 0.55 * sparkle), 0.0, 1.0)


def _front_mask(u, width=0.28):
    """Smooth periodic Gaussian mask peaking at u=0.75 (exact -Y Front in Sculpt.rings())."""
    du = ((u - 0.75 + 0.5) % 1.0) - 0.5
    return np.exp(-((du / width) ** 2))


def _make_tile(tile_id, wool_detail, n=TILE):
    rng = np.random.default_rng(17300 + tile_id * 409 + 31)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.40)

    if tile_id == 0:
        # HERO Tile 0: GOSSAMER_DRAPE — Sheer Opalescent White/Aqua/Lilac Gossamer Hip Cloth (EXACT 17.jpg!)
        pearl_white = _rgb("dfe9f0")
        ice_aqua = _rgb("b4e4e8")
        soft_lilac = _rgb("c8c0df")
        rose_tint = _rgb("e6d0de")
        fold_shadow = _rgb("96a2bc")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 78.0 + v * 18.0))
            + 0.5 * np.sin(2.0 * pi * (v * 78.0 - u * 18.0))
        )
        if wool_detail is not None:
            weave = 0.36 * weave + 0.64 * wool_detail

        drape = 0.48 * np.sin(2.0 * pi * (u * 5.0 + 0.22 * macro) + 0.6 * v) + 0.52 * macro
        irid_a = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 2.0 + v * 1.5 + 0.28 * macro))
        irid_b = 0.5 + 0.5 * np.cos(2.0 * pi * (u * 1.5 - v * 2.0 + 0.22 * med))

        aqua_m = np.clip(0.30 * irid_a + 0.14 * (1.0 - v), 0.0, 0.44)
        lilac_m = np.clip(0.28 * (1.0 - irid_a) + 0.12 * v, 0.0, 0.40)
        rose_m = np.clip(0.18 * irid_b * (0.5 + 0.5 * macro), 0.0, 0.26)
        sh_m = np.clip(-0.28 * drape, 0.0, 0.30)

        color = pearl_white * (1.0 - aqua_m[..., None]) + ice_aqua * aqua_m[..., None]
        color = color * (1.0 - lilac_m[..., None]) + soft_lilac * lilac_m[..., None]
        color = color * (1.0 - rose_m[..., None]) + rose_tint * rose_m[..., None]
        color = color * (1.0 - sh_m[..., None]) + fold_shadow * sh_m[..., None]
        color = color * (0.97 + 0.042 * weave[..., None])

        hem_glow = np.exp(-((v / 0.10) ** 2))
        color = color * (1.0 - 0.38 * hem_glow[..., None]) + _rgb("f0fafc") * (0.38 * hem_glow[..., None])

        height = np.clip(0.50 + 0.10 * drape + 0.08 * weave + 0.018 * fine, 0.0, 1.0)
        ao = np.clip(0.97 + 0.04 * drape + 0.02 * weave, 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.50 + 0.07 * np.abs(med) - 0.08 * irid_a - 0.03 * weave, 0.34, 0.68)
        metal = np.clip(0.06 + 0.06 * irid_b, 0.03, 0.16)
        nstr = 2.0

    elif tile_id == 1:
        # HERO Tile 1: UPPER_ARM_SKIN — Seamless Vertical Gradient Amethyst Elbow (v=0) -> Glowing Celadon-Aqua Shoulder (v=1)!
        # ZERO horizontal cutoff line between deltoid & bicep (EXACT SourceCrops/17.jpg!)
        elbow_violet = _rgb("7e6cae")
        mid_periwinkle = _rgb("8a84c2")
        shoulder_aqua = _rgb("76e5da")
        shoulder_pearl = _rgb("b4f8ec")
        rose_sheen = _rgb("cf9cc8")
        vein_gold = _rgb("e8f8be")

        veins = _aurora_veins(rng, n, u, v, freq=3.5, sharpness=0.14)
        t_sh = np.clip((v - 0.32) / 0.58, 0.0, 1.0)
        t_sh = t_sh * t_sh * (3.0 - 2.0 * t_sh)
        t_hi = np.clip((v - 0.58) / 0.42, 0.0, 1.0) ** 1.2
        fm = _front_mask(u, width=0.36)

        color = elbow_violet * (1.0 - 0.40 * v[..., None]) + mid_periwinkle * (0.40 * v[..., None])
        aqua_w = np.clip(t_sh * (0.72 + 0.28 * fm) + 0.12 * (0.5 + 0.5 * macro), 0.0, 1.0)
        color = color * (1.0 - aqua_w[..., None]) + shoulder_aqua * aqua_w[..., None]
        color = color * (1.0 - 0.36 * (t_hi * fm)[..., None]) + shoulder_pearl * (0.36 * t_hi * fm)[..., None]
        rose_m = np.clip(0.18 * (1.0 - t_sh) * (0.5 + 0.5 * macro), 0.0, 0.22)
        color = color * (1.0 - rose_m[..., None]) + rose_sheen * rose_m[..., None]
        color = color * (1.0 - 0.22 * (veins * (0.3 + 0.7 * t_sh))[..., None]) + vein_gold * (0.22 * veins * (0.3 + 0.7 * t_sh))[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.04 * veins + 0.015 * med + 0.010 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.04 * (1.0 - v), 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.05 * np.abs(med) - 0.06 * t_sh, 0.30, 0.54)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 1.2

    elif tile_id == 2:
        # HERO Tile 2: AURORA_GOLD — Luminous Champagne & Rose-Gold Organic Signal Filigree & Trim!
        gold_hi = _rgb("fff0c4")
        gold_mid = _rgb("e8c488")
        rose_gold = _rgb("df9fb4")
        warm_groove = _rgb("a58272")

        flute = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 6.0 + 0.16 * macro))
        rose_m = np.clip(0.32 * (0.5 + 0.5 * np.cos(2.0 * pi * (v * 2.0 + 0.28 * macro))), 0.0, 0.40)
        hi_m = np.clip(0.42 * flute + 0.20 * (0.5 + 0.5 * med), 0.0, 0.68)

        color = gold_mid * (1.0 - rose_m[..., None]) + rose_gold * rose_m[..., None]
        color = color * (1.0 - hi_m[..., None]) + gold_hi * hi_m[..., None]
        gr_m = np.clip((1.0 - flute) ** 2.4 * 0.20, 0.0, 0.22)
        color = color * (1.0 - gr_m[..., None]) + warm_groove * gr_m[..., None]

        height = np.clip(0.54 + 0.10 * flute + 0.03 * macro + 0.012 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.08 * gr_m, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.07 * gr_m - 0.05 * flute, 0.14, 0.38)
        metal = np.clip(0.66 - 0.10 * gr_m, 0.48, 0.82)
        nstr = 1.6

    elif tile_id == 3:
        # HERO Tile 3: AURORA_VISAGE — Seamless Airbrushed Dancer Facial & Neck Skin (EXACT SourceCrops/17.jpg!!)
        # Front face (u=0.75) = luminous silky celadon-mint/aqua; temples/jaw/sides/back = soft lavender-amethyst!
        celadon_hi = _rgb("ccf5e8")
        aqua_face = _rgb("98dcd6")
        lav_temple = _rgb("9286bf")
        violet_back = _rgb("7e6eae")
        rose_blush = _rgb("cfa4c8")

        pore = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.58)
        fm = _front_mask(u, width=0.25)
        fm_wide = _front_mask(u, width=0.38)
        brow_glow = np.exp(-(((v - 0.62) / 0.28) ** 2)) * fm
        cheek_rose = (
            np.exp(-((((((u - 0.63 + 0.5) % 1.0) - 0.5)) / 0.08) ** 2))
            + np.exp(-((((((u - 0.87 + 0.5) % 1.0) - 0.5)) / 0.08) ** 2))
        ) * np.exp(-(((v - 0.46) / 0.22) ** 2))

        color = violet_back * (1.0 - fm_wide[..., None]) + lav_temple * fm_wide[..., None]
        color = color * (1.0 - fm[..., None]) + aqua_face * fm[..., None]
        color = color * (1.0 - 0.45 * brow_glow[..., None]) + celadon_hi * (0.45 * brow_glow[..., None])
        color = color * (1.0 - 0.26 * cheek_rose[..., None]) + rose_blush * (0.26 * cheek_rose[..., None])
        color = color * (0.98 + 0.03 * macro[..., None])

        height = np.clip(0.52 + 0.025 * macro + 0.015 * med + 0.010 * pore, 0.0, 1.0)
        ao = np.clip(0.99 - 0.03 * (1.0 - fm), 0.92, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.05 * np.abs(med) - 0.05 * brow_glow + 0.015 * np.abs(pore), 0.36, 0.58)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 0.9

    elif tile_id == 4:
        # HERO Tile 4 (EMISSIVE Slot 1): AURORA_GLOW — Radiant Warm Sunlit-Gold & Pale Aurora-Aqua Bioluminescence!
        core_cream = _rgb("fffce6")
        sun_gold = _rgb("f9ecaa")
        aqua_halo = _rgb("b8fce8")

        pulse = np.exp(-((np.sin(pi * (v * 2.0 + 0.12 * macro))) / 0.60) ** 2)
        cell = 0.5 + 0.5 * med
        color = sun_gold * (1.0 - 0.28 * (1.0 - cell)[..., None]) + aqua_halo * (0.28 * (1.0 - cell)[..., None])
        color = color * (1.0 - 0.65 * pulse[..., None]) + core_cream * (0.65 * pulse[..., None])

        height = np.clip(0.50 + 0.05 * pulse + 0.02 * med, 0.0, 1.0)
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.16, dtype=np.float64)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # HERO Tile 5: AURORA_TORSO — Seamless Airbrushed Torso & Thigh Iridescent Aurora Skin (EXACT 17.jpg!!)
        # Front (u=0.75) glows luminous celadon-aqua -> grades organically into amethyst-violet flanks & back,
        # with an iridescent ocean-teal -> sunlit-gold -> rose-coral aurora chest sheen in upper zone (v=0.62..0.90)!
        violet_base = _rgb("7c6aad")
        lav_mid = _rgb("9284c4")
        aqua_core = _rgb("6ce0d2")
        aqua_hi = _rgb("a6f6e6")
        sun_gold = _rgb("f6e4a8")
        rose_coral = _rgb("d99ec6")
        vein_gold = _rgb("f4f8c4")

        veins = _aurora_veins(rng, n, u, v, freq=3.0, sharpness=0.14)
        fm = _front_mask(u, width=0.26)
        fm_wide = _front_mask(u, width=0.40)

        chest_band = np.exp(-(((v - 0.76) / 0.17) ** 2))
        sternum_warm = np.exp(-(((v - 0.74) / 0.13) ** 2)) * _front_mask(u, width=0.12)
        collar_rose = np.exp(-(((v - 0.88) / 0.10) ** 2)) * fm_wide

        color = violet_base * (1.0 - fm_wide[..., None]) + lav_mid * fm_wide[..., None]
        aqua_mix = np.clip(fm * (0.82 + 0.18 * (0.5 + 0.5 * macro)), 0.0, 1.0)
        color = color * (1.0 - aqua_mix[..., None]) + aqua_core * aqua_mix[..., None]
        hi_mix = np.clip(fm * (0.34 + 0.24 * chest_band + 0.14 * macro), 0.0, 0.62)
        color = color * (1.0 - hi_mix[..., None]) + aqua_hi * hi_mix[..., None]
        color = color * (1.0 - 0.58 * sternum_warm[..., None]) + sun_gold * (0.58 * sternum_warm[..., None])
        color = color * (1.0 - 0.34 * collar_rose[..., None]) + rose_coral * (0.34 * collar_rose[..., None])
        color = color * (1.0 - 0.20 * (veins * fm_wide)[..., None]) + vein_gold * (0.20 * veins * fm_wide)[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.04 * veins + 0.015 * med + 0.010 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.05 * (1.0 - fm_wide), 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.40 - 0.08 * chest_band - 0.05 * fm + 0.05 * np.abs(med), 0.24, 0.52)
        metal = np.clip(0.05 + 0.14 * chest_band * fm + 0.10 * sternum_warm, 0.03, 0.30)
        nstr = 1.2

    elif tile_id == 6:
        # Tile 6: VIOLET_SKIN — Smooth Luminous Amethyst-Lavender Organic Dancer Skin (hands, feet, joints)
        lav_hi = _rgb("a493ce")
        violet_mid = _rgb("806dae")
        violet_deep = _rgb("635290")
        aqua_sheen = _rgb("7cd2d2")
        rose_sheen = _rgb("c898c0")

        soft_m = 0.5 + 0.5 * macro
        veins = _aurora_veins(rng, n, u, v, freq=3.5, sharpness=0.15)
        hi_m = np.clip(0.36 * soft_m + 0.16 * (0.5 + 0.5 * med), 0.0, 0.54)
        deep_m = np.clip(0.34 * (1.0 - soft_m), 0.0, 0.38)
        aq_m = np.clip(0.18 * veins + 0.10 * np.clip(med, 0.0, 1.0), 0.0, 0.24)
        rs_m = np.clip(0.16 * (0.5 + 0.5 * np.sin(2.0 * pi * (u - v + 0.25 * macro))), 0.0, 0.20)

        color = violet_mid * (1.0 - hi_m[..., None]) + lav_hi * hi_m[..., None]
        color = color * (1.0 - deep_m[..., None]) + violet_deep * deep_m[..., None]
        color = color * (1.0 - aq_m[..., None]) + aqua_sheen * aq_m[..., None]
        color = color * (1.0 - rs_m[..., None]) + rose_sheen * rs_m[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.03 * veins + 0.015 * med + 0.010 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.06 * deep_m, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.06 * deep_m - 0.05 * hi_m, 0.30, 0.56)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 1.2

    elif tile_id == 7:
        # HERO Tile 7: VEIL_RIBBON — Multi-Chromatic Aurora-Borealis Trailing Veil Silk (Nano Banana pbr_wool_twill!)
        aurora_teal = _rgb("52c6c4")
        aurora_mint = _rgb("9ef0da")
        aurora_gold = _rgb("f6e0a0")
        aurora_rose = _rgb("e2a0ca")
        aurora_lav = _rgb("968ad0")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 72.0 + v * 16.0))
            + 0.5 * np.sin(2.0 * pi * (v * 72.0 - u * 16.0))
        )
        if wool_detail is not None:
            weave = 0.36 * weave + 0.64 * wool_detail

        curtain = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 2.0 + 0.30 * macro) + 0.9 * v)
        t_v = np.clip(v, 0.0, 1.0)
        color = aurora_teal * (1.0 - t_v[..., None]) + aurora_lav * t_v[..., None]
        color = color * (1.0 - 0.42 * curtain[..., None]) + aurora_mint * (0.42 * curtain[..., None])
        rose_band = np.exp(-(((u - 0.5 + 0.10 * macro) / 0.34) ** 2)) * (0.40 + 0.60 * (1.0 - t_v))
        color = color * (1.0 - 0.44 * rose_band[..., None]) + aurora_rose * (0.44 * rose_band[..., None])
        gold_edge = (
            np.exp(-(((v - 0.04) / 0.05) ** 2))
            + 0.72 * np.exp(-(((u - 0.04) / 0.045) ** 2))
            + 0.72 * np.exp(-(((u - 0.96) / 0.045) ** 2))
        )
        gold_edge = np.clip(gold_edge, 0.0, 1.0)
        color = color * (1.0 - 0.72 * gold_edge[..., None]) + aurora_gold * (0.72 * gold_edge[..., None])
        color = color * (0.96 + 0.045 * weave[..., None])

        height = np.clip(0.50 + 0.10 * curtain + 0.08 * weave + 0.08 * gold_edge + 0.018 * fine, 0.0, 1.0)
        ao = np.clip(0.97 + 0.03 * curtain, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.44 - 0.16 * gold_edge + 0.05 * np.abs(med) - 0.03 * weave, 0.20, 0.60)
        metal = np.clip(0.08 + 0.44 * gold_edge, 0.05, 0.60)
        nstr = 2.0

    elif tile_id == 8:
        # Tile 8: ROSE_PEARL — Soft Opalescent Rose-Quartz & Blush-Orchid Sheen (sculpted lips, pointed ears)
        pearl_hi = _rgb("ecd2e4")
        rose_mid = _rgb("cf98bc")
        lilac_mid = _rgb("b094c8")
        aqua_glint = _rgb("b2e4e4")

        irid = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.5 + v * 1.0 + 0.25 * macro))
        color = rose_mid * (1.0 - 0.42 * irid[..., None]) + pearl_hi * (0.42 * irid[..., None])
        color = color * (1.0 - 0.26 * (1.0 - irid)[..., None]) + lilac_mid * (0.26 * (1.0 - irid)[..., None])
        glint = np.clip((0.5 + 0.5 * med) * 0.18, 0.0, 0.20)
        color = color * (1.0 - glint[..., None]) + aqua_glint * glint[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.015 * med + 0.010 * micro, 0.0, 1.0)
        ao = np.clip(0.98 + 0.02 * macro, 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.38 + 0.05 * np.abs(med), 0.28, 0.50)
        metal = np.full((n, n), 0.06, dtype=np.float64)
        nstr = 1.0

    elif tile_id == 9:
        # HERO Tile 9: WRIST_SIGNAL — Seamless Vertical Gradient Sunlit Lime-Gold (v=0) -> Aqua -> Amethyst (v=1)!
        glow_gold = _rgb("eafaa6")
        glow_mint = _rgb("84f0cc")
        mid_aqua = _rgb("68ccc8")
        upper_violet = _rgb("806dae")
        vein_hi = _rgb("fffce2")

        veins = _aurora_veins(rng, n, u, v, freq=3.5, sharpness=0.14)
        t_glow = np.clip(1.0 - v * 1.18, 0.0, 1.0) ** 1.18
        t_mid = np.clip(1.0 - np.abs(v - 0.44) / 0.44, 0.0, 1.0)
        t_vio = np.clip((v - 0.34) / 0.66, 0.0, 1.0) ** 1.08

        color = mid_aqua * (1.0 - t_vio[..., None]) + upper_violet * t_vio[..., None]
        color = color * (1.0 - 0.54 * t_mid[..., None]) + glow_mint * (0.54 * t_mid[..., None])
        color = color * (1.0 - 0.86 * t_glow[..., None]) + glow_gold * (0.86 * t_glow[..., None])
        color = color * (1.0 - 0.38 * (veins * (0.30 + 0.70 * t_glow))[..., None]) + vein_hi * (0.38 * (veins * (0.30 + 0.70 * t_glow)))[..., None]

        height = np.clip(0.52 + 0.06 * veins + 0.03 * macro + 0.012 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.04 * t_vio, 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.34 + 0.10 * t_vio - 0.06 * veins, 0.22, 0.48)
        metal = np.clip(0.06 + 0.08 * t_glow, 0.03, 0.18)
        nstr = 1.4

    elif tile_id == 10:
        # Tile 10: DRAPE_LINING — Sheer Iridescent Ice-Aqua & Lavender Lining with Rose-Gold Aurora-Wave Hem!
        ice_lav = _rgb("bcc4e2")
        ice_aqua = _rgb("9ee0e4")
        gold_emb = _rgb("f4dc9e")
        rose_emb = _rgb("e6aace")

        weave = (
            0.5 * np.sin(2.0 * pi * (u * 72.0 + v * 16.0))
            + 0.5 * np.sin(2.0 * pi * (v * 72.0 - u * 16.0))
        )
        if wool_detail is not None:
            weave = 0.38 * weave + 0.62 * wool_detail

        wave_a = 0.50 + 0.16 * np.sin(2.0 * pi * u * 3.0)
        wave_b = 0.50 - 0.16 * np.sin(2.0 * pi * u * 3.0)
        line_a = np.exp(-(((v - wave_a) / 0.015) ** 2))
        line_b = np.exp(-(((v - wave_b) / 0.013) ** 2)) * 0.78
        rails = (
            np.exp(-((v - 0.10) / 0.014) ** 2)
            + np.exp(-((v - 0.90) / 0.014) ** 2)
        )
        g_emb = np.clip(line_a + rails, 0.0, 1.0)
        r_emb = np.clip(line_b, 0.0, 1.0)
        emb_tot = np.clip(g_emb + r_emb, 0.0, 1.0)

        drape = 0.5 + 0.5 * macro
        color = ice_lav * (1.0 - 0.48 * drape[..., None]) + ice_aqua * (0.48 * drape[..., None])
        color = color * (0.96 + 0.042 * weave[..., None])
        color = color * (1.0 - 0.80 * g_emb[..., None]) + gold_emb * (0.80 * g_emb[..., None])
        color = color * (1.0 - 0.70 * r_emb[..., None]) + rose_emb * (0.70 * r_emb[..., None])

        height = np.clip(0.48 + 0.08 * weave + 0.18 * emb_tot + 0.03 * macro + 0.012 * fine, 0.0, 1.0)
        ao = np.clip(0.96 + 0.04 * macro, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.48 - 0.24 * g_emb - 0.16 * r_emb + 0.04 * med, 0.18, 0.64)
        metal = np.clip(0.06 + 0.42 * g_emb + 0.20 * r_emb, 0.04, 0.56)
        nstr = 2.0

    else:  # tile_id == 11: CREST_AURORA
        # HERO Tile 11: CREST_AURORA — Silky Smooth Gradient Rose-Orchid Roots -> Lavender -> Ice-Cyan Tips!
        # Subtle silky hair luster (NO harsh pasta-rib stripes!) matching SourceCrops/17.jpg swept hair locks!
        root_rose = _rgb("daa4c6")
        root_pearl = _rgb("e2d2e8")
        mid_lav = _rgb("96a0da")
        tip_cyan = _rgb("78e6f6")
        tip_ice = _rgb("ccfaff")

        strand = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 6.0 + 0.14 * macro))
        fine_st = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 18.0 - 0.08 * med))

        t_mid = np.clip(v / 0.46, 0.0, 1.0)
        t_tip = np.clip((v - 0.40) / 0.60, 0.0, 1.0) ** 1.05
        t_ice = np.clip((v - 0.72) / 0.28, 0.0, 1.0) ** 1.20

        base_r = root_rose * 0.66 + root_pearl * 0.34
        color = base_r * (1.0 - t_mid[..., None]) + mid_lav * t_mid[..., None]
        color = color * (1.0 - t_tip[..., None]) + tip_cyan * t_tip[..., None]
        color = color * (1.0 - 0.68 * t_ice[..., None]) + tip_ice * (0.68 * t_ice[..., None])
        color = color * (0.96 + 0.055 * strand[..., None] + 0.020 * fine_st[..., None])
        color = np.clip(color, 0.0, 1.0)

        height = np.clip(0.52 + 0.055 * strand + 0.025 * fine_st + 0.02 * macro + 0.010 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.03 * (1.0 - strand), 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.38 - 0.14 * t_tip + 0.03 * (1.0 - strand), 0.20, 0.50)
        metal = np.clip(0.05 + 0.10 * t_tip, 0.03, 0.18)
        nstr = 1.2

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp iridescent aurora silk & filigree clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v17_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'nomi-aurora-silk-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.05)\n"
        "c1.set_property('scale', 0.24)\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask nomi-aurora-silk-clarity)", flush=True)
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
    wool_detail = _load_nano_luma("pbr_wool_twill.png")
    print(f"NANO_BANANA tiles loaded: wool={wool_detail is not None}", flush=True)

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, wool_detail)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v17_albedo.png"
    p_orm = OUT_DIR / "v17_orm.png"
    p_normal = OUT_DIR / "v17_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)
    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        im = Image.open(p)
        print(f"SAVED {p.name}: {im.size} {im.mode} ({p.stat().st_size:,} bytes)", flush=True)
        im.close()


if __name__ == "__main__":
    main()
