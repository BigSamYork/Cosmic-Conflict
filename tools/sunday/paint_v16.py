"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Porous Calcareous Coral,
Deep-Plum Marine Reef Tissue, Bioluminescent Turquoise Polyp & Woven Sea-Silk PBR atlas
for Voyager #16 Coral-Born Vane ("The Reef-Spire Sentinel").

Team 3 — Studio Vespera:
"The branching crest shelters the last seedlings of a drowned reef."

Produces:
  tools/sunday/textures/v16_albedo.png  (sRGB base color with pitted corallite micro-AO + GIMP 3.2 pass)
  tools/sunday/textures/v16_normal.png  (OpenGL tangent-space normal map — porous coral, calcified ridges, weave!)
  tools/sunday/textures/v16_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes woven sea-silk mantle & lining with seamless Nano Banana textile weave:
  textures/nano_banana/pbr_wool_twill.png

Atlas layout (Blender bottom-to-top before PNG flip -> glTF V=0..1):
  Row 0 (bottom of PNG, V=0/3..1/3):
    0 = CORAL_PLATE    : Calcareous rose-ivory / pearl-coral reef armor plates (pitted corallite pores & calcified growth ridges)
    1 = PLUM_REEF      : Deep plum-burgundy striated organic marine coral-muscle undersuit (waist flanks, inner thighs, neck sides)
    2 = ROSE_CORAL     : Living pink-rose & dusty orchid porous staghorn coral (antler bases, reef-plate under-lips, polyp cups)
    3 = REEF_VISAGE    : Sculpted pearl-plum & rose-ivory calcareous sentinel face (silky cool marine pearl + rose blush contour)
  Row 1 (middle of PNG, V=1/3..2/3):
    4 = CYAN_POLYP     : EMISSIVE Slot 1 — Luminous cyan-turquoise bioluminescent Gaze eyes, sternum reef-heart, seedling polyps & tendril nodes
    5 = AQUA_SCALE     : Iridescent sea-aqua / turquoise-pearl layered reef scale plates (abdominal chevrons, biceps, webbed insteps)
    6 = DEEP_PLUM_CORAL: Dark wine-plum porous abyssal reef stone (joint condyles, plate recesses, lip line, grounded soles)
    7 = SEA_SILK       : Deep-plum & coral-rose woven sea-silk mantle (Nano Banana pbr_wool_twill + iridescent marine sheen)
  Row 2 (top of PNG, V=2/3..3/3):
    8 = PEARL_NACRE    : Iridescent mother-of-pearl / nacre encrustations, forehead crest & polished reef-plate rims
    9 = TENDRIL_SILK   : Iridescent translucent-look pearl-lavender & sea-cyan trailing kelp/anemone reef tendrils
   10 = SILK_LINING    : Deep-plum sea-silk inner lining with luminous pearl-ivory & turquoise coral-wave hem embroidery
   11 = CORAL_SPIRE    : Vertical gradient rose-coral -> pearl-orchid -> ice-cyan calcareous reef spires (antlers, pauldrons, fins!)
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


def _corallite_pores(rng, n, u, v, count=95, r_min=0.008, r_max=0.019):
    """Generate authentic seamless stony-coral porous trabeculae & organic corallite dimples.

    Blends subtle cellular calcareous ridges with soft organic corallite pits (no harsh dark dots!).
    Returns (pit_depth, crater_rim) in [0, 1] with true periodic tiling across [0, 1)^2.
    """
    # Fine multi-scale cellular spongy stony-coral porosity (fast vectorized)
    c1 = _tile_noise(rng, n, (12, 20, 32))
    c2 = _tile_noise(rng, n, (24, 40, 56))
    sponge = np.clip(-c1 * 0.55 - c2 * 0.45, 0.0, 1.0) ** 1.75
    ridge_net = np.clip(c1 * 0.60 + c2 * 0.40 + 0.15, 0.0, 1.0) ** 1.35

    pits = sponge * 0.55
    rims = ridge_net * 0.50
    cx = rng.uniform(0.0, 1.0, count)
    cy = rng.uniform(0.0, 1.0, count)
    radii = rng.uniform(r_min, r_max, count)
    strengths = rng.uniform(0.45, 0.85, count)

    for k in range(count):
        dx = ((u - cx[k] + 0.5) % 1.0) - 0.5
        dy = ((v - cy[k] + 0.5) % 1.0) - 0.5
        r = radii[k]
        d2 = (dx * dx + dy * dy) / (r * r)
        mask = d2 < 6.5
        if not np.any(mask):
            continue
        d = np.sqrt(d2[mask])
        st = strengths[k]
        pits[mask] = np.maximum(pits[mask], st * np.exp(-((d / 0.68) ** 2.1)))
        rims[mask] = np.maximum(rims[mask], st * 0.85 * np.exp(-(((d - 1.05) / 0.42) ** 2)))
    return np.clip(pits, 0.0, 1.0), np.clip(rims, 0.0, 1.0)


def _calcified_ridges(rng, n, u, v, freq_v=5.0, warp_amp=0.14):
    """Organic undulating calcareous coral plate growth strata (domain-warped — ZERO uniform stripes!)."""
    w1 = _tile_noise(rng, n, (2, 3, 5))
    w2 = _tile_noise(rng, n, (6, 10, 16))
    vw = v + warp_amp * w1 + 0.045 * w2
    uw = u + 0.09 * w1
    strata = 0.5 + 0.5 * np.sin(2.0 * pi * (vw * freq_v + 0.35 * np.sin(2.0 * pi * uw * 2.0 + 1.2 * w1)))
    lip = np.clip(strata ** 2.2, 0.0, 1.0)
    groove = np.clip((1.0 - strata) ** 2.8, 0.0, 1.0) * (0.45 + 0.55 * np.clip(0.5 + w2, 0.0, 1.0))
    return strata, lip, groove


def _striated_reef_tissue(rng, n, u, v):
    """Deep-plum striated organic marine muscle/coral-tissue fibers (EXACT SourceCrops/16.jpg!)."""
    w1 = _tile_noise(rng, n, (2, 4, 7))
    w2 = _tile_noise(rng, n, (8, 16, 26))
    uw = (u + 0.065 * w1 + 0.020 * w2) % 1.0
    bundles = 0.5 + 0.5 * np.sin(2.0 * pi * (uw * 11.0 + 0.32 * np.sin(2.0 * pi * v * 2.0 + w1)))
    fine_fib = 0.5 + 0.5 * np.sin(2.0 * pi * (uw * 34.0 + 0.30 * w2))
    grooves = np.clip((1.0 - bundles) ** 2.1, 0.0, 1.0)
    crowns = np.clip(bundles ** 1.10, 0.0, 1.0)
    return crowns, grooves, fine_fib


def _make_tile(tile_id, wool_detail, n=TILE):
    rng = np.random.default_rng(16000 + tile_id * 353 + 19)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    if tile_id == 0:
        # HERO Tile 0: CORAL_PLATE — Calcareous Rose-Ivory / Pearl-Coral Reef Armor Plates (EXACT 16.jpg!)
        # Refined creamy pearl-ivory & rose-coral calcified limestone with fine organic stony-coral pores
        # (subtle natural reef variation — ZERO harsh stripes so sculpted plate tiers shine cleanly!)
        ivory_hi = _rgb("eadcd6")
        coral_mid = _rgb("d3bab5")
        rose_blush = _rgb("c893a1")
        plum_pit = _rgb("8d6373")
        cyan_pore = _rgb("8cebf5")

        ridge, lip, groove = _calcified_ridges(rng, n, u, v, freq_v=3.0, warp_amp=0.18)
        pits, rims = _corallite_pores(rng, n, u, v, count=110, r_min=0.005, r_max=0.012)

        # Delicate glowing seafoam-turquoise polyp specks nestled organically inside select fine pores
        polyp_mask = np.clip((pits - 0.62) * 2.4, 0.0, 1.0) * np.clip(macro * 1.5 - 0.42, 0.0, 1.0)
        blush_m = np.clip(0.26 + 0.26 * macro + 0.16 * med, 0.0, 0.52)
        hi_m = np.clip(0.32 * lip + 0.26 * rims + 0.22 * (0.5 + 0.5 * macro), 0.0, 0.72)

        color = coral_mid * (1.0 - blush_m[..., None]) + rose_blush * blush_m[..., None]
        color = color * (1.0 - hi_m[..., None]) + ivory_hi * hi_m[..., None]
        color = color * (1.0 - 0.16 * groove[..., None]) + plum_pit * (0.16 * groove[..., None])
        color = color * (1.0 - 0.34 * pits[..., None]) + plum_pit * (0.34 * pits[..., None])
        color = color * (1.0 - 0.62 * polyp_mask[..., None]) + cyan_pore * (0.62 * polyp_mask[..., None])

        height = np.clip(
            0.58 + 0.09 * ridge + 0.07 * lip + 0.11 * rims - 0.28 * pits - 0.08 * groove + 0.025 * fine,
            0.0, 1.0,
        )
        ao = np.clip(0.98 - 0.22 * pits - 0.09 * groove + 0.04 * rims, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.40 + 0.30 * pits + 0.10 * groove - 0.08 * hi_m + 0.03 * np.abs(med), 0.26, 0.80)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 3.8

    elif tile_id == 1:
        # HERO Tile 1: PLUM_REEF — Deep Plum-Burgundy Striated Marine Muscle / Coral-Tissue Undersuit (EXACT 16.jpg!)
        plum_mid = _rgb("6e3b4d")
        plum_hi = _rgb("8d5266")
        plum_deep = _rgb("432132")
        rose_sheen = _rgb("a5667a")

        crowns, grooves, fine_fib = _striated_reef_tissue(rng, n, u, v)
        pits_s, _ = _corallite_pores(rng, n, u, v, count=50, r_min=0.004, r_max=0.009)

        hi_m = np.clip(0.46 * crowns + 0.20 * fine_fib, 0.0, 0.72)
        sheen_m = np.clip((crowns - 0.58) * 1.1 * (0.5 + 0.5 * macro), 0.0, 0.35)

        color = plum_mid * (1.0 - hi_m[..., None]) + plum_hi * hi_m[..., None]
        color = color * (1.0 - sheen_m[..., None]) + rose_sheen * sheen_m[..., None]
        color = color * (1.0 - 0.42 * grooves[..., None]) + plum_deep * (0.42 * grooves[..., None])
        color = color * (1.0 - 0.18 * pits_s[..., None]) + plum_deep * (0.18 * pits_s[..., None])

        height = np.clip(0.56 + 0.18 * crowns + 0.05 * fine_fib - 0.24 * grooves - 0.08 * pits_s + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.96 - 0.26 * grooves - 0.08 * pits_s + 0.04 * crowns, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.18 * grooves - 0.10 * crowns + 0.04 * np.abs(med), 0.32, 0.74)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.6

    elif tile_id == 2:
        # HERO Tile 2: ROSE_CORAL — Living Pink-Rose & Dusty Orchid Porous Staghorn Coral!
        rose_hi = _rgb("e8b2c4")
        rose_mid = _rgb("cc859d")
        orchid_mid = _rgb("a96d90")
        plum_pore = _rgb("784461")
        pearl_rim = _rgb("f0dce5")

        pits, rims = _corallite_pores(rng, n, u, v, count=120, r_min=0.005, r_max=0.012)

        orch_m = np.clip(0.42 - 0.42 * macro, 0.0, 0.58)
        hi_m = np.clip(0.38 * rims + 0.24 * (0.5 + 0.5 * med), 0.0, 0.70)

        color = rose_mid * (1.0 - orch_m[..., None]) + orchid_mid * orch_m[..., None]
        color = color * (1.0 - hi_m[..., None]) + rose_hi * hi_m[..., None]
        color = color * (1.0 - 0.24 * rims[..., None]) + pearl_rim * (0.24 * rims[..., None])
        color = color * (1.0 - 0.40 * pits[..., None]) + plum_pore * (0.40 * pits[..., None])

        height = np.clip(0.60 + 0.14 * rims - 0.30 * pits + 0.06 * macro + 0.025 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.26 * pits + 0.05 * rims, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.50 + 0.26 * pits - 0.10 * rims + 0.03 * np.abs(med), 0.34, 0.84)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 4.2

    elif tile_id == 3:
        # HERO Tile 3: REEF_VISAGE — Sculpted Pearl-Plum & Rose-Ivory Calcareous Sentinel Face (EXACT 16.jpg!)
        # Warm-cool pearlescent sea-lavender & rose-ivory sentinel skin — ZERO harsh chalkiness!
        face_base = _rgb("b9aebc")
        face_hi = _rgb("d7cdd8")
        face_aqua = _rgb("9fc2cc")
        face_rose = _rgb("c293a2")

        pore = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.60)
        soft_m = 0.5 + 0.5 * macro
        hi_m = np.clip(0.30 * soft_m + 0.16 * (0.5 + 0.5 * med), 0.0, 0.48)
        aqua_m = np.clip(0.28 * (1.0 - soft_m), 0.0, 0.32)
        rose_m = np.clip(0.24 * (0.5 + 0.5 * np.sin(2.0 * pi * (u + 0.3 * med))), 0.0, 0.28)

        color = face_base * (1.0 - hi_m[..., None]) + face_hi * hi_m[..., None]
        color = color * (1.0 - aqua_m[..., None]) + face_aqua * aqua_m[..., None]
        color = color * (1.0 - rose_m[..., None]) + face_rose * rose_m[..., None]

        height = np.clip(0.52 + 0.04 * macro + 0.02 * med + 0.014 * pore, 0.0, 1.0)
        ao = np.clip(0.98 - 0.04 * (1.0 - soft_m), 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 + 0.06 * np.abs(med) - 0.05 * hi_m + 0.02 * np.abs(pore), 0.32, 0.58)
        metal = np.full((n, n), 0.03, dtype=np.float64)
        nstr = 1.4

    elif tile_id == 4:
        # HERO Tile 4 (EMISSIVE Slot 1): CYAN_POLYP — Luminous Cyan-Turquoise Bioluminescent Reef Polyps & Gaze!
        core_ice = _rgb("dcffff")
        cyan_mid = _rgb("68eef9")
        teal_rim = _rgb("22b0cf")

        glow_ring = np.exp(-((np.sin(pi * (v * 2.0 + 0.15 * macro))) / 0.55) ** 2)
        cell = 0.5 + 0.5 * med
        color = cyan_mid * (1.0 - 0.30 * (1.0 - cell)[..., None]) + teal_rim * (0.30 * (1.0 - cell)[..., None])
        color = color * (1.0 - 0.62 * glow_ring[..., None]) + core_ice * (0.62 * glow_ring[..., None])

        height = np.clip(0.50 + 0.08 * glow_ring + 0.04 * med, 0.0, 1.0)
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.16, dtype=np.float64)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 1.2

    elif tile_id == 5:
        # HERO Tile 5: AQUA_SCALE — Iridescent Sea-Aqua / Turquoise-Pearl Layered Reef Scale Plates (EXACT 16.jpg!)
        aqua_hi = _rgb("bfeaf0")
        aqua_mid = _rgb("7dbdc9")
        teal_seam = _rgb("4f8799")
        pearl_glint = _rgb("e2f6f8")

        ridge, lip, groove = _calcified_ridges(rng, n, u, v, freq_v=2.5, warp_amp=0.16)
        pits_s, _ = _corallite_pores(rng, n, u, v, count=45, r_min=0.004, r_max=0.009)
        sheen = np.clip(0.36 * lip + 0.30 * ridge + 0.28 * (0.5 + 0.5 * macro), 0.0, 0.80)

        color = aqua_mid * (1.0 - sheen[..., None]) + aqua_hi * sheen[..., None]
        color = color * (1.0 - 0.24 * lip[..., None]) + pearl_glint * (0.24 * lip[..., None])
        color = color * (1.0 - 0.20 * groove[..., None]) + teal_seam * (0.20 * groove[..., None])
        color = color * (1.0 - 0.14 * pits_s[..., None]) + teal_seam * (0.14 * pits_s[..., None])

        height = np.clip(0.56 + 0.10 * ridge + 0.07 * lip - 0.12 * groove - 0.08 * pits_s + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.12 * groove - 0.06 * pits_s + 0.04 * lip, 0.80, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.26 + 0.12 * groove + 0.12 * pits_s - 0.06 * lip, 0.16, 0.48)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 2.4

    elif tile_id == 6:
        # Tile 6: DEEP_PLUM_CORAL — Dark Wine-Plum & Shadowed Abyssal Reef Carapace / Joint Condyles
        deep_mid = _rgb("4a243b")
        deep_hi = _rgb("6e3c58")
        abyss_pit = _rgb("230f1e")
        rose_fleck = _rgb("8f5570")

        pits, rims = _corallite_pores(rng, n, u, v, count=95, r_min=0.007, r_max=0.015)
        hi_m = np.clip(0.40 * rims + 0.30 * (0.5 + 0.5 * macro), 0.0, 0.70)

        color = deep_mid * (1.0 - hi_m[..., None]) + deep_hi * hi_m[..., None]
        color = color * (1.0 - 0.24 * rims[..., None]) + rose_fleck * (0.24 * rims[..., None])
        color = color * (1.0 - 0.56 * pits[..., None]) + abyss_pit * (0.56 * pits[..., None])

        height = np.clip(0.56 + 0.14 * rims - 0.34 * pits + 0.05 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 - 0.36 * pits + 0.04 * rims, 0.50, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.58 + 0.24 * pits - 0.08 * hi_m, 0.42, 0.90)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 4.2

    elif tile_id == 7:
        # HERO Tile 7: SEA_SILK — Deep-Plum & Coral-Rose Woven Sea-Silk Mantle (Nano Banana pbr_wool_twill!)
        plum_cloth = _rgb("502741")
        deep_fold = _rgb("2d1326")
        coral_weft = _rgb("985573")
        pearl_sheen = _rgb("c89ab2")

        twill = 0.5 * np.sin(2.0 * pi * (u * 58.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 58.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.34 * twill + 0.66 * wool_detail
        slub = np.sin(2.0 * pi * (v * 30.0 + 0.18 * macro)) * 0.24 + np.cos(2.0 * pi * (u * 26.0 - 0.15 * med)) * 0.18
        drape = 0.50 * macro + 0.30 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.7 * v)

        dark_w = np.clip(-0.42 * drape, 0.0, 0.54)
        coral_w = np.clip(0.32 * drape + 0.16 * twill + 0.12 * slub + 0.18 * (1.0 - v), 0.0, 0.52)
        sheen_w = np.clip((drape - 0.25) * 0.45 * np.clip(twill + 0.3, 0.0, 1.0), 0.0, 0.26)

        color = plum_cloth * (1.0 - dark_w[..., None]) + deep_fold * dark_w[..., None]
        color = color * (1.0 - coral_w[..., None]) + coral_weft * coral_w[..., None]
        color = color * (1.0 - sheen_w[..., None]) + pearl_sheen * sheen_w[..., None]

        height = np.clip(0.50 + 0.15 * twill + 0.12 * drape + 0.05 * slub + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.08 * drape + 0.03 * twill, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.68 + 0.10 * med - 0.08 * sheen_w - 0.04 * twill, 0.50, 0.88)
        metal = np.full((n, n), 0.04, dtype=np.float64)
        nstr = 3.2

    elif tile_id == 8:
        # Tile 8: PEARL_NACRE — Iridescent Mother-of-Pearl / Nacre Encrustations & Reef Crown Crest
        pearl_ivory = _rgb("f2e4e8")
        pearl_rose = _rgb("dfb6c8")
        pearl_aqua = _rgb("bce8ec")
        pearl_lav = _rgb("d2bede")

        irid_a = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.5 + v * 1.0 + 0.25 * macro))
        irid_b = 0.5 + 0.5 * np.cos(2.0 * pi * (u * 1.0 - v * 2.0 + 0.20 * med))
        color = pearl_ivory * 0.55 + pearl_rose * (0.20 * irid_a)[..., None] + pearl_aqua * (0.18 * irid_b)[..., None] + pearl_lav * (0.12 * (1.0 - irid_a))[..., None]
        color = np.clip(color, 0.0, 1.0)

        height = np.clip(0.52 + 0.06 * macro + 0.03 * med + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.98 + 0.02 * macro, 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.18 + 0.06 * np.abs(med), 0.12, 0.30)
        metal = np.full((n, n), 0.16, dtype=np.float64)
        nstr = 1.6

    elif tile_id == 9:
        # HERO Tile 9: TENDRIL_SILK — Iridescent Pearl-Lavender & Sea-Cyan Trailing Anemone/Kelp Tendrils (EXACT 16.jpg!)
        # Smooth organic gradient along v (root=0 pearl-lavender/coral -> mid sea-cyan -> tip luminous orchid-cyan!)
        root_pearl = _rgb("d8c4d8")
        mid_aqua = _rgb("84cde0")
        tip_orchid = _rgb("d49cd0")
        tip_cyan = _rgb("aef6ff")

        nerve = np.exp(-((np.sin(pi * (u * 10.0 + 0.18 * macro))) / 0.16) ** 2)
        wave = 0.5 + 0.5 * np.sin(2.0 * pi * (v * 3.0 + 0.22 * macro))
        v_mid = np.clip(v * 1.4, 0.0, 1.0)
        v_tip = np.clip((v - 0.58) / 0.42, 0.0, 1.0) ** 1.2

        color = root_pearl * (1.0 - v_mid[..., None]) + mid_aqua * v_mid[..., None]
        color = color * (1.0 - 0.48 * v_tip[..., None]) + tip_orchid * (0.48 * v_tip[..., None])
        color = color * (1.0 - 0.36 * nerve[..., None]) + tip_cyan * (0.36 * nerve[..., None])
        color = color * (0.92 + 0.12 * wave[..., None])
        color = np.clip(color, 0.0, 1.0)

        height = np.clip(0.50 + 0.14 * nerve + 0.08 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.96 - 0.06 * (1.0 - wave), 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.26 + 0.08 * np.abs(med) - 0.06 * nerve, 0.16, 0.44)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 2.2

    elif tile_id == 10:
        # Tile 10: SILK_LINING — Deep-Plum Sea-Silk Lining with Luminous Pearl-Rose & Cyan Coral-Wave Embroidery!
        deep_plum = _rgb("36182e")
        mid_plum = _rgb("4d2442")
        pearl_emb = _rgb("ebd4df")
        cyan_emb = _rgb("78e6f4")

        twill = 0.5 * np.sin(2.0 * pi * (u * 60.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 60.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.38 * twill + 0.62 * wool_detail

        # Flowing marine coral-wave & polyp-pearl embroidered border bands
        wave_a = 0.50 + 0.15 * np.sin(2.0 * pi * u * 3.0)
        wave_b = 0.50 - 0.15 * np.sin(2.0 * pi * u * 3.0)
        line_a = np.exp(-(((v - wave_a) / 0.015) ** 2))
        line_b = np.exp(-(((v - wave_b) / 0.013) ** 2)) * 0.80
        uc3 = (u * 3.0) % 1.0
        polyp_1 = np.exp(-(((uc3 - 0.25) / 0.055) ** 2) - (((v - 0.50) / 0.055) ** 2))
        polyp_2 = np.exp(-(((uc3 - 0.75) / 0.055) ** 2) - (((v - 0.50) / 0.055) ** 2))
        rails = (
            np.exp(-((v - 0.12) / 0.014) ** 2)
            + np.exp(-((v - 0.88) / 0.014) ** 2)
            + 0.60 * np.exp(-((v - 0.175) / 0.008) ** 2)
            + 0.60 * np.exp(-((v - 0.825) / 0.008) ** 2)
        )
        p_emb = np.clip(line_a + line_b + rails, 0.0, 1.0)
        c_emb = np.clip(polyp_1 + polyp_2, 0.0, 1.0)
        emb_tot = np.clip(p_emb + c_emb, 0.0, 1.0)

        drape = 0.5 + 0.5 * macro
        color = deep_plum * (1.0 - 0.45 * drape[..., None]) + mid_plum * (0.45 * drape[..., None])
        color = color * (0.94 + 0.08 * twill)[..., None]
        color = color * (1.0 - 0.88 * p_emb[..., None]) + pearl_emb * (0.88 * p_emb[..., None])
        color = color * (1.0 - 0.90 * c_emb[..., None]) + cyan_emb * (0.90 * c_emb[..., None])

        height = np.clip(0.48 + 0.10 * twill + 0.24 * emb_tot + 0.05 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.95 + 0.06 * macro, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.70 - 0.42 * p_emb - 0.36 * c_emb + 0.04 * med, 0.20, 0.86)
        metal = np.clip(0.04 + 0.38 * p_emb + 0.20 * c_emb, 0.02, 0.50)
        nstr = 3.2

    else:  # tile_id == 11: CORAL_SPIRE
        # HERO Tile 11: CORAL_SPIRE — Vertical Rose-Coral -> Pearl-Orchid -> Ice-Cyan Calcareous Reef Spires!
        # Matches SourceCrops/16.jpg antlers, shoulder crystal-coral spires, forearm & calf reef fins!
        base_rose = _rgb("c8819a")
        mid_pearl = _rgb("dfd0dc")
        tip_aqua = _rgb("8beaf7")
        tip_ice = _rgb("d4fbff")
        plum_pore = _rgb("633650")

        # Longitudinal coral flutes + fine calcareous pores near base fading into crystalline cyan tip!
        flute = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 7.0 + 0.18 * macro))
        pits_s, rims_s = _corallite_pores(rng, n, u, v, count=80, r_min=0.006, r_max=0.013)
        pore_env = np.clip(1.0 - v * 1.15, 0.0, 1.0)
        pits = pits_s * pore_env
        rims = rims_s * pore_env

        t_mid = np.clip(v / 0.52, 0.0, 1.0)
        t_tip = np.clip((v - 0.46) / 0.54, 0.0, 1.0) ** 1.05
        t_ice = np.clip((v - 0.78) / 0.22, 0.0, 1.0) ** 1.3

        color = base_rose * (1.0 - t_mid[..., None]) + mid_pearl * t_mid[..., None]
        color = color * (1.0 - t_tip[..., None]) + tip_aqua * t_tip[..., None]
        color = color * (1.0 - 0.65 * t_ice[..., None]) + tip_ice * (0.65 * t_ice[..., None])
        color = color * (0.92 + 0.14 * flute[..., None])
        color = color * (1.0 - 0.36 * pits[..., None]) + plum_pore * (0.36 * pits[..., None])
        color = np.clip(color, 0.0, 1.0)

        height = np.clip(0.54 + 0.14 * flute + 0.10 * rims - 0.32 * pits + 0.04 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.38 * pits + 0.04 * flute, 0.54, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Porous satin calcareous base grading into gleaming sea-crystal translucent cyan tip!
        rough = np.clip(0.48 - 0.30 * t_tip + 0.24 * pits + 0.03 * np.abs(med), 0.14, 0.80)
        metal = np.clip(0.04 + 0.12 * t_tip, 0.02, 0.20)
        nstr = 3.8

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp calcareous coral pores & sea-silk clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v16_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'vane-coral-pore-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.28)\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask vane-coral-pore-clarity)", flush=True)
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

    p_albedo = OUT_DIR / "v16_albedo.png"
    p_orm = OUT_DIR / "v16_orm.png"
    p_normal = OUT_DIR / "v16_normal.png"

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
