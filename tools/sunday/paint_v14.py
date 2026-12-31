"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Botanical Bark, Blossom,
Moss-Linen & Frontier Field-Gear PBR atlas for Voyager #14 Sylas Thistle-Root
("The Bio-Synthesizer").

Team 3 — Studio Vespera:
Produces:
  tools/sunday/textures/v14_albedo.png  (sRGB base color with deep furrow micro-AO + GIMP 3.2 GEGL pass)
  tools/sunday/textures/v14_normal.png  (OpenGL tangent-space normal map — furrowed bark, petal veins, weave!)
  tools/sunday/textures/v14_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes woven moss-linen mantle, seed-vial pouches & atmospheric sampler hardware with seamless
Nano Banana tiles:
  textures/nano_banana/pbr_wool_twill.png
  textures/nano_banana/pbr_saddle_leather.png
  textures/nano_banana/pbr_hammered_brass.png

Atlas layout (Blender bottom-to-top before PNG flip -> glTF V=0..1):
  Row 0 (bottom of PNG, V=0/3..1/3):
    0 = Furrowed ancient cedar / ironwood bark sinew (warm chestnut-umber ridges + mossy crevices)
    1 = Carved pale sage-olive living heartwood / leaf-armor bark (breastplate, pauldrons, bracers, knees)
    2 = Weathered hammered antique brass (Nano Banana pbr_hammered_brass + verdigris patina — hardware only!)
    3 = Sculpted noble sylvan carved-wood face (fine pale sage-ivory woodgrain, calm organic warmth)
  Row 1 (middle of PNG, V=1/3..2/3):
    4 = Luminous sky-blue / cyan-heart air-safety blossom core & Gaze eyes (Material Slot 1 EMISSIVE!)
    5 = Living emerald-olive botanical foliage, leaf veins, calyx sepals & vine tendrils
    6 = Gnarled dark ironwood / ancient branch bark (multi-tine wooden antlers, stems, root-toes — ZERO metal!)
    7 = Weathered moss-green & deep-earth woven linen mantle (Nano Banana pbr_wool_twill + organic dye)
  Row 2 (top of PNG, V=2/3..3/3):
    8 = Weathered botanical saddle leather (Nano Banana pbr_saddle_leather — seed pouches & belt harness)
    9 = Translucent-look sky-blue & cerulean botanical blossom petals (delicate radial veins, waxy satin sheen)
   10 = Deep forest-moss inner linen lining with raised antique-gold embroidered botanical vine scrollwork
   11 = Iridescent pale lavender-sage / opaline sylvan crown bud crest (matching SourceCrops/14.jpg!)
"""
from math import cos, pi, sin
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


def _aniso_noise(rng, n, fx_list, fy_list):
    """Seamless anisotropic Fourier noise stretched longitudinally for wood fibers & bark furrows."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    tot = 0.0
    for fx, fy in zip(fx_list, fy_list):
        for _ in range(4):
            kx = int(rng.integers(max(1, fx // 2), max(2, fx + 1)))
            ky = int(rng.integers(0, max(2, fy + 1)))
            if rng.random() < 0.5:
                ky = -ky
            phase = rng.uniform(-pi, pi)
            acc += amp * np.sin(2.0 * pi * (kx * x + ky * y) + phase)
            tot += amp
        amp *= 0.58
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


def _organic_bark_field(rng, n, u, v, n_plates=18, stretch_y=3.4):
    """True organic ancient furrowed cedar/ironwood bark using periodic stretched Voronoi plates
    warped by multi-octave Fourier flow + longitudinal fibrous woodgrain — ZERO regular sine stripes!"""
    # Domain warp so fissures meander naturally like living tree bark
    w_macro = _tile_noise(rng, n, (2, 4, 6))
    w_med = _tile_noise(rng, n, (8, 14, 22))
    uw = (u + 0.055 * w_macro + 0.018 * w_med) % 1.0
    vw = (v + 0.025 * w_macro) % 1.0

    pts_x = rng.uniform(0.0, 1.0, n_plates)
    pts_y = rng.uniform(0.0, 1.0, n_plates)
    tones = rng.uniform(0.0, 1.0, n_plates)

    d1 = np.full_like(u, 1e9)
    d2 = np.full_like(u, 1e9)
    best_idx = np.zeros(u.shape, dtype=np.int32)

    for k in range(n_plates):
        dx = ((uw - pts_x[k] + 0.5) % 1.0) - 0.5
        dy = ((vw - pts_y[k] + 0.5) % 1.0) - 0.5
        # Elongated vertical bark ridges (stretch_y compresses dy distance -> long vertical bark plates!)
        dist = np.sqrt((dx * stretch_y) ** 2 + (dy * 0.72) ** 2)
        closer = dist < d1
        d2 = np.where(closer, d1, np.minimum(d2, dist))
        d1 = np.where(closer, dist, d1)
        best_idx = np.where(closer, k, best_idx)

    # Border distance -> sharp deep organic bark fissures between irregular elongated plates!
    bdist = np.maximum(0.0, d2 - d1)
    fissure = np.exp(-((bdist / 0.055) ** 1.65))
    plate_crown = np.clip(1.0 - np.exp(-((bdist / 0.14) ** 1.4)), 0.0, 1.0)

    # Fine vertical fibrous bark strands & subtle cross-grain checkering
    col_fiber = cv2.GaussianBlur(rng.normal(0.0, 1.0, (n // 2, n)).astype(np.float32), (3, 19), 0.7)
    col_fiber = cv2.resize(col_fiber, (n, n), interpolation=cv2.INTER_CUBIC).astype(np.float64)
    col_fiber = _blur_wrap(col_fiber, 0.7)
    col_fiber /= (float(np.std(col_fiber)) + 1e-6)
    col_fiber = np.clip(col_fiber * 0.35, -1.0, 1.0)

    plate_tone = tones[best_idx]
    return plate_crown, fissure, col_fiber, plate_tone


def _make_tile(tile_id, wool_detail, leather_detail, brass_detail, n=TILE):
    rng = np.random.default_rng(14000 + tile_id * 331 + 29)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.40)

    if tile_id == 0:
        # HERO Tile 0: Furrowed Ancient Cedar / Ironwood Bark Sinew (EXACT warm reddish-brown sinew of 14.jpg!)
        cedar_ridge = _rgb("846251")
        cedar_mid = _rgb("63463a")
        crevice_deep = _rgb("241713")
        moss_crevice = _rgb("4c683c")
        warm_fiber = _rgb("9c7965")

        crown, fissure, fiber, ptone = _organic_bark_field(rng, n, u, v, n_plates=26, stretch_y=3.6)
        # Secondary finer vertical bark splits
        _, fissure2, _, _ = _organic_bark_field(rng, n, (u + 0.37) % 1.0, (v + 0.19) % 1.0, n_plates=44, stretch_y=4.4)
        fiss_all = np.clip(fissure + 0.42 * fissure2, 0.0, 1.0)
        # Living moss nestled organically inside shadowed fissures
        moss_m = np.clip(fiss_all * (0.35 + 0.65 * np.clip(macro * 1.5 + 0.15, 0.0, 1.0)), 0.0, 0.60)
        hi_m = np.clip(0.35 * crown + 0.30 * ptone + 0.25 * np.clip(fiber, 0.0, 1.0), 0.0, 0.85)

        color = cedar_mid * (1.0 - hi_m[..., None]) + cedar_ridge * hi_m[..., None]
        color = color * (1.0 - 0.24 * np.clip(fiber, 0.0, 1.0)[..., None]) + warm_fiber * (0.24 * np.clip(fiber, 0.0, 1.0)[..., None])
        color = color * (1.0 - 0.82 * fiss_all[..., None]) + crevice_deep * (0.82 * fiss_all[..., None])
        color = color * (1.0 - 0.52 * moss_m[..., None]) + moss_crevice * (0.52 * moss_m[..., None])

        height = np.clip(0.62 + 0.22 * crown + 0.12 * fiber - 0.44 * fiss_all + 0.03 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.52 * fiss_all + 0.04 * crown, 0.42, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.76 + 0.16 * fiss_all - 0.06 * crown + 0.03 * np.abs(med), 0.62, 0.96)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 5.2

    elif tile_id == 1:
        # HERO Tile 1: Carved Pale Sage-Olive Living Heartwood / Leaf-Armor Bark (EXACT 14.jpg chest/shoulders/bracers!)
        sage_hi = _rgb("bfc490")
        sage_mid = _rgb("98a06e")
        olive_seam = _rgb("57633b")
        warm_bark = _rgb("7e7854")

        crown, fissure, fiber, ptone = _organic_bark_field(rng, n, u, v, n_plates=18, stretch_y=3.2)
        groove = np.clip(fissure * 0.72, 0.0, 1.0)
        hi_m = np.clip(0.32 * crown + 0.28 * ptone + 0.22 * np.clip(fiber, 0.0, 1.0), 0.0, 0.75)
        warm_m = np.clip(0.24 * (0.5 - 0.5 * macro), 0.0, 0.30)

        color = sage_mid * (1.0 - hi_m[..., None]) + sage_hi * hi_m[..., None]
        color = color * (1.0 - warm_m[..., None]) + warm_bark * warm_m[..., None]
        color = color * (1.0 - 0.66 * groove[..., None]) + olive_seam * (0.66 * groove[..., None])

        height = np.clip(0.60 + 0.18 * crown + 0.10 * fiber - 0.30 * groove + 0.025 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.34 * groove + 0.03 * crown, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.66 + 0.16 * groove - 0.06 * crown + 0.03 * np.abs(med), 0.52, 0.88)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 4.0

    elif tile_id == 2:
        # Tile 2: Weathered Hammered Antique Brass (Nano Banana pbr_hammered_brass — sampler, clasps, vial caps ONLY!)
        brass_base = _rgb("b99554")
        brass_hi = _rgb("dfbe7e")
        verdigris = _rgb("4d7263")
        patina_dark = _rgb("634e2a")

        hammer = brass_detail if brass_detail is not None else (0.55 * macro + 0.45 * med)
        brush = 0.5 * np.sin(2.0 * pi * (v * 110.0 + 0.05 * macro)) + 0.5 * fine
        crevice = np.clip(-hammer * 0.65 + 0.25 * med, 0.0, 1.0)
        verd_m = np.clip((crevice - 0.38) * 1.15 * np.clip(0.5 + 0.6 * macro, 0.0, 1.0), 0.0, 0.48)
        hi_m = np.clip(hammer * 0.65 + 0.18, 0.0, 0.72)

        color = brass_base * (1.0 - hi_m[..., None]) + brass_hi * hi_m[..., None]
        color = color * (1.0 - 0.45 * crevice[..., None]) + patina_dark * (0.45 * crevice[..., None])
        color = color * (1.0 - verd_m[..., None]) + verdigris * verd_m[..., None]

        height = np.clip(0.52 + 0.16 * hammer + 0.035 * brush + 0.03 * macro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.14 * crevice + 0.04 * hi_m, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 + 0.22 * crevice + 0.28 * verd_m - 0.06 * hi_m, 0.16, 0.78)
        metal = np.clip(0.88 - 0.18 * crevice - 0.65 * verd_m, 0.14, 0.96)
        nstr = 3.0

    elif tile_id == 3:
        # HERO Tile 3: Sculpted Noble Sylvan Carved-Wood Face (EXACT smooth pale olive-sage wood face of 14.jpg!)
        # Silky ultra-organic carved heartwood grain — ZERO stripes, calm organic warmth & natural micro-pores!
        face_base = _rgb("aeb482")
        face_hi = _rgb("cdd2a4")
        face_grain = _rgb("858d60")
        warm_cheek = _rgb("a19b6f")

        _, _, fiber, _ = _organic_bark_field(rng, n, u, v, n_plates=12, stretch_y=2.6)
        pore = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.55)
        swirl = 0.55 * macro + 0.30 * med + 0.15 * fiber
        hi_m = np.clip(0.26 + 0.24 * swirl, 0.0, 0.50)
        gr_m = np.clip(-0.22 * fiber - 0.12 * med, 0.0, 0.30)

        color = face_base * (1.0 - hi_m[..., None]) + face_hi * hi_m[..., None]
        color = color * (1.0 - gr_m[..., None]) + face_grain * gr_m[..., None]
        color = color * 0.88 + warm_cheek * 0.12

        height = np.clip(0.52 + 0.05 * fiber + 0.03 * macro + 0.018 * pore, 0.0, 1.0)
        ao = np.clip(0.97 - 0.05 * gr_m + 0.02 * macro, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 + 0.06 * gr_m - 0.05 * hi_m + 0.02 * np.abs(pore), 0.44, 0.72)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 1.6

    elif tile_id == 4:
        # HERO Tile 4 (EMISSIVE Slot 1): Luminous Sky-Blue / Cyan-Heart Air-Safety Blossom Petals & Gaze Eyes!
        sky_core = _rgb("d4fbff")
        azure_mid = _rgb("5ed9ff")
        cerulean_vein = _rgb("2188c6")

        vein_a = np.exp(-((np.sin(pi * (u * 8.0 + 0.22 * macro))) / 0.16) ** 2)
        vein_b = np.exp(-((np.sin(pi * (u * 16.0 - 0.16 * med))) / 0.22) ** 2) * 0.40
        veins = np.clip(vein_a + vein_b, 0.0, 1.0) * (0.55 + 0.45 * v)
        heart_glow = np.exp(-((v / 0.50) ** 2))
        tip_tint = np.clip((v - 0.28) / 0.72, 0.0, 1.0)

        color = azure_mid * (1.0 - 0.40 * tip_tint[..., None]) + cerulean_vein * (0.40 * tip_tint[..., None])
        color = color * (1.0 - 0.30 * veins[..., None]) + cerulean_vein * (0.30 * veins[..., None])
        color = color * (1.0 - 0.74 * heart_glow[..., None]) + sky_core * (0.74 * heart_glow[..., None])

        height = np.clip(0.50 + 0.12 * veins + 0.04 * macro, 0.0, 1.0)
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.18, dtype=np.float64)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 1.4

    elif tile_id == 5:
        # HERO Tile 5: Living Emerald-Olive Botanical Foliage, Calyx Sepals, Vine Tendrils & Leaf Fronds!
        leaf_base = _rgb("597840")
        leaf_hi = _rgb("84a658")
        leaf_deep = _rgb("2f4723")
        midrib_col = _rgb("a2bf70")

        uc = np.abs(u - 0.5)
        midrib = np.exp(-((uc / 0.022) ** 2))
        side_vein = np.exp(-((np.sin(pi * ((v - uc * 0.72) * 14.0 + 0.12 * macro))) / 0.15) ** 2) * (1.0 - np.exp(-((uc / 0.04) ** 2)))
        vein_total = np.clip(midrib + 0.52 * side_vein, 0.0, 1.0)
        mottle = 0.5 + 0.5 * macro

        color = leaf_base * (0.86 + 0.24 * mottle)[..., None]
        color = color * (1.0 - 0.35 * (1.0 - mottle)[..., None]) + leaf_deep * (0.35 * (1.0 - mottle)[..., None])
        color = color * (1.0 - 0.45 * vein_total[..., None]) + midrib_col * (0.45 * vein_total[..., None])
        color = color * (1.0 - 0.22 * np.clip(med, 0.0, 1.0)[..., None]) + leaf_hi * (0.22 * np.clip(med, 0.0, 1.0)[..., None])

        height = np.clip(0.48 + 0.22 * midrib + 0.11 * side_vein + 0.06 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.95 - 0.12 * (1.0 - mottle) + 0.05 * vein_total, 0.70, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.46 + 0.12 * (1.0 - mottle) - 0.08 * vein_total + 0.04 * np.abs(med), 0.32, 0.68)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 3.4

    elif tile_id == 6:
        # HERO Tile 6: Gnarled Dark Ironwood / Ancient Branch Bark (Wooden Antlers, Stems, Root-Toes — ZERO METAL!)
        iron_ridge = _rgb("644c3d")
        iron_mid = _rgb("47342a")
        iron_crack = _rgb("1b110d")
        lichen_fleck = _rgb("68814d")

        crown, fissure, fiber, ptone = _organic_bark_field(rng, n, u, v, n_plates=30, stretch_y=3.8)
        _, fissure2, _, _ = _organic_bark_field(rng, n, (u + 0.51) % 1.0, (v + 0.29) % 1.0, n_plates=48, stretch_y=4.6)
        crack = np.clip(fissure + 0.45 * fissure2, 0.0, 1.0)
        lichen = np.clip(crack * (0.35 + 0.65 * np.clip(macro * 1.6 + 0.1, 0.0, 1.0)), 0.0, 0.58)
        hi_m = np.clip(0.32 * crown + 0.28 * ptone + 0.25 * np.clip(fiber, 0.0, 1.0), 0.0, 0.80)

        color = iron_mid * (1.0 - hi_m[..., None]) + iron_ridge * hi_m[..., None]
        color = color * (1.0 - 0.86 * crack[..., None]) + iron_crack * (0.86 * crack[..., None])
        color = color * (1.0 - 0.58 * lichen[..., None]) + lichen_fleck * (0.58 * lichen[..., None])

        height = np.clip(0.60 + 0.22 * crown + 0.13 * fiber - 0.46 * crack + 0.035 * fine, 0.0, 1.0)
        ao = np.clip(0.96 - 0.54 * crack + 0.04 * crown, 0.38, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Strictly matte ancient organic branch bark — ZERO metallic sheen!
        rough = np.clip(0.84 + 0.12 * crack - 0.06 * crown + 0.03 * np.abs(med), 0.72, 0.98)
        metal = np.full((n, n), 0.0, dtype=np.float64)
        nstr = 5.6

    elif tile_id == 7:
        # HERO Tile 7: Weathered Moss-Green & Deep-Earth Woven Linen Mantle (Nano Banana pbr_wool_twill!)
        moss_base = _rgb("3d5336")
        earth_shade = _rgb("2b3725")
        sage_slub = _rgb("647b4d")
        earth_dust = _rgb("4f4634")

        twill = 0.5 * np.sin(2.0 * pi * (u * 58.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 58.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.38 * twill + 0.62 * wool_detail
        slub = np.sin(2.0 * pi * (v * 32.0 + 0.18 * macro)) * 0.25 + np.cos(2.0 * pi * (u * 28.0 - 0.15 * med)) * 0.20
        drape = 0.52 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.6 * v)

        dark_w = np.clip(-0.36 * drape, 0.0, 0.48)
        hi_w = np.clip(0.28 * drape + 0.14 * twill + 0.10 * slub, 0.0, 0.42)
        dust_w = np.clip(0.24 * np.clip(med + 0.2, 0.0, 1.0) * (1.0 - np.clip(drape + 0.3, 0.0, 1.0)), 0.0, 0.26)

        color = moss_base * (1.0 - dark_w[..., None]) + earth_shade * dark_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + sage_slub * hi_w[..., None]
        color = color * (1.0 - dust_w[..., None]) + earth_dust * dust_w[..., None]

        height = np.clip(0.50 + 0.14 * twill + 0.12 * drape + 0.05 * slub + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.94 + 0.08 * drape + 0.03 * twill, 0.66, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 + 0.07 * med - 0.04 * twill + 0.03 * fine, 0.70, 0.96)
        metal = np.full((n, n), 0.01, dtype=np.float64)
        nstr = 3.2

    elif tile_id == 8:
        # Tile 8: Pure Photorealistic Botanical Saddle Leather (driven directly by Nano Banana pbr_saddle_leather!)
        leath_base = _rgb("523828")
        leath_hi = _rgb("75523b")
        leath_deep = _rgb("2d1c13")

        pebble = leather_detail if leather_detail is not None else (0.5 * med + 0.5 * fine)
        hi_w = np.clip(0.28 * macro + 0.45 * np.clip(pebble, 0.0, 1.0) + 0.10, 0.0, 0.65)
        sh_w = np.clip(-0.55 * np.clip(pebble, -1.0, 0.0) + 0.18 * np.clip(-macro, 0.0, 1.0), 0.0, 0.60)

        color = leath_base * (1.0 - hi_w[..., None]) + leath_hi * hi_w[..., None]
        color = color * (1.0 - sh_w[..., None]) + leath_deep * sh_w[..., None]

        height = np.clip(0.54 + 0.28 * pebble + 0.08 * macro + 0.015 * micro, 0.0, 1.0)
        ao = np.clip(0.96 - 0.26 * sh_w + 0.04 * hi_w, 0.58, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.56 - 0.12 * hi_w + 0.18 * sh_w + 0.03 * np.abs(med), 0.34, 0.84)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 3.8

    elif tile_id == 9:
        # HERO Tile 9: Translucent Sky-Blue & Cerulean Botanical Flower Petals (delicate silky radial veins!)
        petal_rim = _rgb("c2f3ff")
        petal_mid = _rgb("68cdf5")
        petal_fold = _rgb("2d88c0")
        petal_heart = _rgb("e2fcff")

        # Soft silky botanical petal veining & translucent floral gradient
        vein1 = np.exp(-((np.sin(pi * (u * 9.0 + 0.24 * macro))) / 0.15) ** 2) * (0.45 + 0.55 * v)
        vein2 = np.exp(-((np.sin(pi * (u * 18.0 - 0.18 * med))) / 0.20) ** 2) * 0.38
        veins = np.clip(vein1 + vein2, 0.0, 1.0)
        heart = np.exp(-((v / 0.38) ** 2))
        rim = np.clip((v - 0.68) / 0.32, 0.0, 1.0) ** 1.3
        fold = np.clip(0.5 + 0.5 * macro, 0.0, 1.0) * 0.36

        color = petal_mid * (1.0 - fold[..., None]) + petal_fold * fold[..., None]
        color = color * (1.0 - 0.35 * veins[..., None]) + petal_rim * (0.35 * veins[..., None])
        color = color * (1.0 - 0.58 * rim[..., None]) + petal_rim * (0.58 * rim[..., None])
        color = color * (1.0 - 0.64 * heart[..., None]) + petal_heart * (0.64 * heart[..., None])

        height = np.clip(0.50 + 0.12 * veins + 0.06 * macro + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.98 - 0.08 * fold + 0.03 * veins, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 + 0.08 * fold - 0.06 * veins + 0.03 * np.abs(med), 0.20, 0.50)
        metal = np.full((n, n), 0.02, dtype=np.float64)
        nstr = 2.0

    elif tile_id == 10:
        # Tile 10: Deep Forest-Moss Linen Lining with Refined Antique-Gold Embroidered Botanical Vine Scrollwork!
        deep_moss = _rgb("293a24")
        mid_moss = _rgb("384e30")
        gold_vine = _rgb("dab974")
        sage_emb = _rgb("89a864")

        twill = 0.5 * np.sin(2.0 * pi * (u * 60.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 60.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.42 * twill + 0.58 * wool_detail

        # Refined intertwined double-vine botanical embroidery + crisp botanical leaf teardrops + fine gold rails
        vine_a = 0.50 + 0.15 * np.sin(2.0 * pi * u * 3.0)
        vine_b = 0.50 - 0.15 * np.sin(2.0 * pi * u * 3.0)
        stem_a = np.exp(-(((v - vine_a) / 0.016) ** 2))
        stem_b = np.exp(-(((v - vine_b) / 0.014) ** 2)) * 0.78
        # Crisp elliptical leaf buds nestled in the vine waves
        uc3 = ((u * 3.0) % 1.0)
        leaf_1 = np.exp(-(((uc3 - 0.25) / 0.075) ** 2) - (((v - 0.50) / 0.048) ** 2))
        leaf_2 = np.exp(-(((uc3 - 0.75) / 0.075) ** 2) - (((v - 0.50) / 0.048) ** 2))
        leaf_3 = np.exp(-(((uc3 - 0.50) / 0.055) ** 2) - (((v - 0.68) / 0.036) ** 2))
        leaf_4 = np.exp(-(((uc3 - 0.50) / 0.055) ** 2) - (((v - 0.32) / 0.036) ** 2))
        rails = (
            np.exp(-((v - 0.12) / 0.015) ** 2)
            + np.exp(-((v - 0.88) / 0.015) ** 2)
            + 0.60 * np.exp(-((v - 0.175) / 0.008) ** 2)
            + 0.60 * np.exp(-((v - 0.825) / 0.008) ** 2)
        )
        gold_emb = np.clip(stem_a + stem_b + rails, 0.0, 1.0)
        leaf_emb = np.clip(leaf_1 + leaf_2 + leaf_3 + leaf_4, 0.0, 1.0)
        emb_tot = np.clip(gold_emb + leaf_emb, 0.0, 1.0)

        drape = 0.5 + 0.5 * macro
        color = deep_moss * (1.0 - 0.45 * drape[..., None]) + mid_moss * (0.45 * drape[..., None])
        color = color * (0.94 + 0.08 * twill)[..., None]
        color = color * (1.0 - 0.80 * leaf_emb[..., None]) + sage_emb * (0.80 * leaf_emb[..., None])
        color = color * (1.0 - 0.88 * gold_emb[..., None]) + gold_vine * (0.88 * gold_emb[..., None])

        height = np.clip(0.48 + 0.10 * twill + 0.24 * emb_tot + 0.05 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.94 + 0.06 * macro, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.80 - 0.48 * gold_emb - 0.18 * leaf_emb + 0.04 * med, 0.22, 0.92)
        metal = np.clip(0.02 + 0.76 * gold_emb, 0.01, 0.84)
        nstr = 3.2

    else:  # tile_id == 11
        # Tile 11: Smooth Iridescent Pale Lavender-Sage / Opaline Sylvan Crown Bud Crest (EXACT 14.jpg!)
        bud_pearl = _rgb("dcd0e2")
        bud_sage = _rgb("a5baa9")
        bud_lav = _rgb("be9fce")
        bud_sheen = _rgb("f0ebf5")

        grad = np.clip(0.5 + 0.42 * np.sin(2.0 * pi * (v * 0.75 + 0.15 * macro)), 0.0, 1.0)
        center_glow = np.exp(-(((u - 0.5) / 0.30) ** 2))
        petal_sheen = np.clip(0.45 * macro + 0.30 * med + 0.25 * center_glow, 0.0, 1.0)

        color = bud_sage * (1.0 - grad[..., None]) + bud_lav * grad[..., None]
        color = color * (1.0 - 0.48 * center_glow[..., None]) + bud_pearl * (0.48 * center_glow[..., None])
        color = color * (1.0 - 0.32 * petal_sheen[..., None]) + bud_sheen * (0.32 * petal_sheen[..., None])

        height = np.clip(0.52 + 0.08 * macro + 0.04 * med + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.97 + 0.03 * macro, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 + 0.08 * np.abs(med) - 0.06 * center_glow, 0.14, 0.40)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 1.6

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for crisp furrowed bark & botanical petal clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v14_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'sylas-bark-petal-clarity')\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask sylas-bark-petal-clarity)", flush=True)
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
    leather_detail = _load_nano_luma("pbr_saddle_leather.png")
    brass_detail = _load_nano_luma("pbr_hammered_brass.png")
    print(
        f"NANO_BANANA tiles loaded: wool={wool_detail is not None} "
        f"leather={leather_detail is not None} brass={brass_detail is not None}",
        flush=True,
    )

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, wool_detail, leather_detail, brass_detail)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v14_albedo.png"
    p_orm = OUT_DIR / "v14_orm.png"
    p_normal = OUT_DIR / "v14_normal.png"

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
