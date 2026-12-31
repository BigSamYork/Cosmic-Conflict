"""Generate high-resolution (2048x1536, 512px/tile) photorealistic Crystal & Astral Cloth PBR atlas
for Voyager #12 Kael-Thas ("The Living Prism").

Team 3 — Studio Vespera:
Produces:
  tools/sunday/textures/v12_albedo.png  (sRGB base color with micro-AO, GIMP 3.2 GEGL look-dev polished)
  tools/sunday/textures/v12_normal.png  (OpenGL tangent-space normal map — razor-sharp crystal cleavage facets!)
  tools/sunday/textures/v12_orm.png     (R=AO, G=Roughness, B=Metallic)

Harmonizes woven astral mantle cloth with seamless Nano Banana `textures/nano_banana/pbr_wool_twill.png`.

Atlas layout (Blender bottom-to-top before PNG flip):
  Row 0 (bottom of PNG):
    0 = Hero glacial-ice & pale sapphire living crystal plates (sharp cleavage facets + cyan fracture veins)
    1 = Hero amethyst-periwinkle & lavender-sapphire living crystal plates (faceted refraction + glow veins)
    2 = Luminous lavender-silver / frost-platinum faceted prism trim & clasp alloy
    3 = Smoothly faceted pale glacial-quartz / moonstone crystal mask-head & brow plates
  Row 1 (middle of PNG):
    4 = Radiant star-prism ice-cyan living core glow (EMISSIVE slot: chest star core, Gaze eyes, fracture veins)
    5 = Translucent-look prismatic glacial-cyan to amethyst crystal crown & shoulder spires (growth striations)
    6 = Deep midnight-indigo / obsidian crystalline mineral under-core with hairline glowing cyan-violet fractures
    7 = Deep-indigo / cosmic-violet woven astral mantle cloth (harmonized with pbr_wool_twill.png!)
  Row 2 (top of PNG):
    8 = Luminous twilight-violet astral mantle lining with subtle woven silver-prism jacquard diamonds
    9 = Deep royal sapphire-indigo faceted crystal secondary armor & bevel plates
   10 = Articulated glacial-sapphire & amethyst faceted crystal phalanges / hands & feet plates
   11 = Deep-indigo astral border band richly embroidered with luminous lavender-silver geometric prisms
"""
from math import cos, pi, sin, sqrt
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


def _load_nano_luma(name, n=TILE):
    """Load a seamless Nano Banana PBR tile as zero-mean normalized luminance detail in [-1, 1]."""
    p = NANO_DIR / name
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGB").resize((n, n), Image.Resampling.LANCZOS)
    arr = np.asarray(im, dtype=np.float64) / 255.0
    luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # Remove low-frequency illumination drift so the weave wraps cleanly and seamlessly
    low = _blur_wrap(luma, 14.0)
    detail = luma - low
    std = float(np.std(detail))
    return np.clip(detail / max(std * 2.5, 1e-5), -1.0, 1.0)


def _crystal_voronoi_facets(rng, u, v, n_pts=28, aniso_x=1.0, aniso_y=1.0):
    """Generate a seamless periodic Voronoi crystalline cleavage facet field.

    Returns:
      plane_h: planar tilted crystal facet heights in [0, 1] (razor-sharp bevel normal edges!)
      edge_mask: sharp cleavage ridge/fracture line mask in [0, 1] along Voronoi cell borders
      cell_tone: per-facet subtle refractive color/brightness variation in [0, 1]
    """
    pts_x = rng.uniform(0.0, 1.0, n_pts)
    pts_y = rng.uniform(0.0, 1.0, n_pts)
    slp_x = rng.uniform(-1.35, 1.35, n_pts)
    slp_y = rng.uniform(-1.35, 1.35, n_pts)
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

    # Distance to Voronoi boundary = (d2 - d1)
    border_dist = np.maximum(0.0, d2 - d1)
    # Razor-thin internal cleavage ridge line (bright specular edge on real cut crystal, NOT thick dark mortar!)
    edge_mask = np.exp(-((border_dist / 0.008) ** 2))
    # Crisp bright crystalline bevel catching specular light along facet transitions
    bevel_hi = np.exp(-((border_dist / 0.014) ** 2))

    # Each facet is a genuinely flat tilted crystal cleavage plane with distinct orientation!
    plane_val = slp_x[best_idx] * best_dx + slp_y[best_idx] * best_dy
    plane_h = 0.50 + 2.15 * plane_val + 0.05 * bevel_hi
    plane_h = np.clip(plane_h, 0.0, 1.0)
    cell_tone = tones[best_idx]
    return plane_h, edge_mask, bevel_hi, cell_tone


def _fracture_veins(u, v, macro, med, freq=3.0, sharpness=0.055):
    """Crisp glowing internal crystalline fracture veins winding cleanly across mineral plates."""
    w1 = np.sin(2.0 * pi * (u * freq + v * (freq * 0.67) + 0.42 * macro + 0.14 * med))
    w2 = np.cos(2.0 * pi * (u * (freq * 0.67) - v * freq - 0.38 * macro + 0.12 * med))
    v1 = np.exp(-((w1 / sharpness) ** 2))
    v2 = np.exp(-((w2 / (sharpness * 1.15)) ** 2)) * 0.65
    # Crisp glowing intersection bursts where fractures cross
    vein = np.clip(np.maximum(v1, v2) + 0.35 * v1 * v2, 0.0, 1.0)
    # Soft internal subsurface halo around each luminous fracture line
    halo = np.clip(
        np.exp(-((w1 / (sharpness * 4.2)) ** 2)) * 0.55
        + np.exp(-((w2 / (sharpness * 4.5)) ** 2)) * 0.35,
        0.0, 1.0,
    )
    return vein, halo


def _make_tile(tile_id, wool_detail, n=TILE):
    rng = np.random.default_rng(12000 + tile_id * 313 + 47)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 32))
    fine = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.85)
    micro = _blur_wrap(rng.normal(0.0, 1.0, (n, n)), 0.42)

    if tile_id == 0:
        # HERO Tile 0: Glacial-Ice & Pale Sapphire Living Crystal Plates (EXACT 12.jpg luminous ice-silver!)
        ice_base = _rgb("b4d4f2")
        frost_hi = _rgb("ecfbff")
        amethyst_tint = _rgb("98a2e6")
        deep_facet = _rgb("6884c2")
        cyan_vein = _rgb("c4fbff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=14, aniso_x=1.15, aniso_y=0.92)
        vein, halo = _fracture_veins(u, v, macro, med, freq=3.0, sharpness=0.040)
        striation = np.sin(2.0 * pi * (u * 18.0 + v * 46.0 + 0.25 * macro)) * 0.018

        # Crisp crystalline cleavage planes with internal sapphire depth & bright refractive bevel ridges!
        am_w = np.clip(0.18 + 0.34 * ctone + 0.14 * macro, 0.0, 0.56)
        deep_w = np.clip(0.36 * (1.0 - plane_h), 0.0, 0.48)
        hi_w = np.clip(0.45 * np.maximum(0.0, plane_h - 0.50) * 2.0 + 0.38 * bevel_h, 0.0, 0.72)

        color = ice_base * (1.0 - am_w[..., None]) + amethyst_tint * am_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + deep_facet * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_hi * hi_w[..., None]
        # Internal glowing cyan fracture lines & subsurface crystal light scatter!
        glow_w = np.clip(0.62 * vein + 0.20 * halo, 0.0, 0.76)
        color = color * (1.0 - glow_w[..., None]) + cyan_vein * glow_w[..., None]

        height = np.clip(plane_h - 0.09 * vein + striation + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.06 * (1.0 - plane_h) + 0.04 * bevel_h, 0.86, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Razor-sharp low-roughness specular ice/sapphire sheen!
        rough = np.clip(0.09 + 0.08 * edge_m + 0.04 * vein + 0.025 * np.abs(med), 0.06, 0.24)
        metal = np.clip(0.30 + 0.20 * ctone + 0.16 * bevel_h, 0.16, 0.62)
        nstr = 4.2

    elif tile_id == 1:
        # HERO Tile 1: Faceted Amethyst-Periwinkle & Lavender-Sapphire Living Crystal Plates
        amethyst = _rgb("868ed8")
        violet_deep = _rgb("5458a2")
        cyan_sheen = _rgb("98ccf4")
        frost_edge = _rgb("e2e6ff")
        vein_glow = _rgb("9ef4ff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=16, aniso_x=0.95, aniso_y=1.12)
        vein, halo = _fracture_veins(u, v, macro, med, freq=3.0, sharpness=0.044)
        striation = np.sin(2.0 * pi * (v * 52.0 - u * 16.0 + 0.22 * macro)) * 0.018

        cyan_w = np.clip(0.24 + 0.36 * ctone + 0.15 * macro, 0.0, 0.58)
        deep_w = np.clip(0.38 * (1.0 - plane_h), 0.0, 0.50)
        hi_w = np.clip(0.40 * np.maximum(0.0, plane_h - 0.50) * 2.0 + 0.42 * bevel_h, 0.0, 0.68)

        color = amethyst * (1.0 - cyan_w[..., None]) + cyan_sheen * cyan_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + violet_deep * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_edge * hi_w[..., None]
        glow_w = np.clip(0.62 * vein + 0.20 * halo, 0.0, 0.76)
        color = color * (1.0 - glow_w[..., None]) + vein_glow * glow_w[..., None]

        height = np.clip(plane_h - 0.09 * vein + striation + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.07 * (1.0 - plane_h) + 0.04 * bevel_h, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.10 + 0.08 * edge_m + 0.04 * vein + 0.025 * np.abs(med), 0.07, 0.26)
        metal = np.clip(0.34 + 0.20 * ctone + 0.16 * bevel_h, 0.18, 0.64)
        nstr = 4.4

    elif tile_id == 2:
        # Luminous Lavender-Silver / Frost-Platinum Faceted Prism Trim & Clasp Alloy
        silver = _rgb("d4ccf8")
        frost_hi = _rgb("f2f6ff")
        indigo_pat = _rgb("787cb4")
        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=12)
        brush = np.sin(2.0 * pi * (v * 95.0 + 0.14 * macro)) * 0.25 + 0.75 * np.sin(2.0 * pi * (u * 32.0 + v * 32.0)) * 0.25

        deep_w = np.clip(0.24 * (1.0 - plane_h), 0.0, 0.36)
        hi_w = np.clip(0.38 * bevel_h + 0.24 * ctone, 0.0, 0.56)
        color = silver * (1.0 - deep_w[..., None]) + indigo_pat * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + frost_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.34 * (plane_h - 0.5) + 0.05 * brush + 0.01 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.05 * (1.0 - plane_h), 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.16 + 0.06 * edge_m + 0.03 * np.abs(med), 0.10, 0.32)
        metal = np.clip(0.86 + 0.08 * bevel_h, 0.72, 0.96)
        nstr = 2.6

    elif tile_id == 3:
        # Smoothly Faceted Pale Glacial-Quartz / Moonstone Living Crystal (Mask-Head & Brow Planes)
        # Sleek luminous cut-quartz planes with ZERO mortar lines!
        quartz = _rgb("c4dcf4")
        lavender = _rgb("a4b2ea")
        ice_hi = _rgb("f2fbff")
        slate_shadow = _rgb("7e94cc")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=10)
        vein, halo = _fracture_veins(u, v, macro, med, freq=2.0, sharpness=0.036)
        lav_w = np.clip(0.20 + 0.28 * ctone + 0.14 * macro, 0.0, 0.48)
        deep_w = np.clip(0.26 * (1.0 - plane_h), 0.0, 0.34)
        hi_w = np.clip(0.36 * np.maximum(0.0, plane_h - 0.50) * 2.0 + 0.32 * bevel_h + 0.26 * vein, 0.0, 0.62)

        color = quartz * (1.0 - lav_w[..., None]) + lavender * lav_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + slate_shadow * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + ice_hi * hi_w[..., None]

        height = np.clip(0.50 + 0.45 * (plane_h - 0.5) - 0.05 * vein + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.99 - 0.05 * (1.0 - plane_h), 0.90, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.12 + 0.05 * edge_m + 0.025 * np.abs(med), 0.08, 0.24)
        metal = np.clip(0.24 + 0.16 * ctone, 0.14, 0.46)
        nstr = 2.4

    elif tile_id == 4:
        # EMISSIVE SLOT: Radiant Star-Prism Ice-Cyan Living Core Glow (chest star, Gaze eyes, fracture veins)
        base = _rgb("9ef6ff")
        hot = _rgb("f2ffff")
        rim = _rgb("4ad2ff")
        r_c = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        glow = np.exp(-((r_c / 0.82) ** 2))
        facet_shimmer = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 4.0 + v * 4.0)) * np.cos(2.0 * pi * (u * 3.0 - v * 5.0))
        color = rim * (1.0 - glow[..., None]) + base * glow[..., None]
        color = np.clip(color + (0.42 * (glow ** 1.6) + 0.14 * facet_shimmer)[..., None] * (hot - base), 0.0, 1.0)
        height = 0.50 + 0.06 * glow + 0.03 * facet_shimmer
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.10, dtype=np.float64)
        metal = np.full((n, n), 0.08, dtype=np.float64)
        nstr = 0.8

    elif tile_id == 5:
        # Translucent-Look Glacial-Cyan to Amethyst Crystal Crown & Shoulder Spires (with longitudinal growth striations!)
        cyan_spire = _rgb("a6dcf8")
        amethyst_root = _rgb("8c86dc")
        prism_tip = _rgb("f2fcff")
        deep_edge = _rgb("5a6eb4")

        # Natural quartz-prism longitudinal growth striations (along V) + subtle angular facets
        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=10, aniso_x=1.8, aniso_y=0.42)
        growth_lines = (
            0.55 * np.sin(2.0 * pi * (v * 38.0 + 0.12 * macro))
            + 0.30 * np.sin(2.0 * pi * (v * 82.0 - 0.08 * med))
            + 0.15 * np.cos(2.0 * pi * (u * 12.0))
        )
        # Gradient from rich amethyst-sapphire root (low v) to radiant pale glacial-ice apex (high v)!
        tip_grad = np.clip(v ** 0.85, 0.0, 1.0)
        color = amethyst_root * (1.0 - tip_grad[..., None]) + cyan_spire * tip_grad[..., None]
        deep_w = np.clip(0.26 * (1.0 - plane_h), 0.0, 0.36)
        hi_w = np.clip(0.45 * (tip_grad ** 1.5) + 0.42 * bevel_h + 0.14 * np.maximum(0.0, growth_lines), 0.0, 0.76)
        color = color * (1.0 - deep_w[..., None]) + deep_edge * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + prism_tip * hi_w[..., None]

        height = np.clip(plane_h + 0.06 * growth_lines + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.99 - 0.05 * (1.0 - plane_h) + 0.04 * bevel_h, 0.88, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.07 + 0.05 * edge_m + 0.02 * np.abs(growth_lines), 0.05, 0.18)
        metal = np.clip(0.34 + 0.20 * bevel_h + 0.14 * tip_grad, 0.18, 0.66)
        nstr = 3.8

    elif tile_id == 6:
        # Deep Midnight-Indigo / Obsidian Crystalline Mineral Under-Core with Glowing Cyan-Violet Fracture Veins!
        obsidian = _rgb("1d243c")
        mineral_mid = _rgb("2f3c62")
        deep_crevice = _rgb("111628")
        cyan_fracture = _rgb("6ce8ff")
        violet_fracture = _rgb("9c86ff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=34)
        vein, halo = _fracture_veins(u, v, macro, med, freq=4.0, sharpness=0.042)
        # Subtle striated mineral sinew grain
        striation = np.sin(2.0 * pi * (u * 32.0 + 0.25 * macro)) * 0.04

        mid_w = np.clip(0.30 + 0.35 * ctone + 0.20 * bevel_h, 0.0, 0.62)
        dark_w = np.clip(0.35 * (1.0 - plane_h) + 0.28 * edge_m, 0.0, 0.62)
        color = obsidian * (1.0 - mid_w[..., None]) + mineral_mid * mid_w[..., None]
        color = color * (1.0 - dark_w[..., None]) + deep_crevice * dark_w[..., None]

        # Glowing cyan-violet internal fracture veins coursing through the dark mineral core!
        fv_mix = np.clip(0.5 + 0.5 * macro, 0.0, 1.0)
        frac_col = cyan_fracture * fv_mix[..., None] + violet_fracture * (1.0 - fv_mix[..., None])
        vein_w = np.clip(0.75 * vein + 0.22 * halo, 0.0, 0.85)
        color = color * (1.0 - vein_w[..., None]) + frac_col * vein_w[..., None]

        height = np.clip(plane_h - 0.16 * vein + striation + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.92 - 0.22 * edge_m + 0.10 * vein, 0.62, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.34 + 0.14 * edge_m - 0.12 * vein + 0.04 * np.abs(med), 0.18, 0.56)
        metal = np.clip(0.24 + 0.14 * bevel_h, 0.12, 0.44)
        nstr = 4.0

    elif tile_id == 7:
        # Deep-Indigo / Cosmic-Violet Woven Astral Mantle Cloth (harmonized with Nano Banana pbr_wool_twill!)
        indigo = _rgb("1d1c48")
        violet_hi = _rgb("362e72")
        midnight_fold = _rgb("0f0e2a")
        silver_fleck = _rgb("c4c4ff")

        twill = 0.52 * np.sin(2.0 * pi * (u * 68.0 + v * 18.0)) + 0.48 * np.sin(2.0 * pi * (v * 68.0 - u * 18.0))
        weave = np.sin(2.0 * pi * u * 102.0) * np.cos(2.0 * pi * v * 102.0)
        if wool_detail is not None:
            twill = 0.42 * twill + 0.58 * wool_detail
        drape = 0.48 * macro + 0.34 * np.sin(2.0 * pi * (u * 3.0 + 0.32 * macro) + 0.8 * v)
        # Subtle stardust shimmer woven sparingly into the cosmic twilight twill
        stars = np.clip(np.sin(2.0 * pi * (u * 29.0 + 0.5 * med)) * np.cos(2.0 * pi * (v * 31.0 - 0.5 * med)) - 0.92, 0.0, 1.0) * 12.0

        fold_w = np.clip(-0.36 * drape + 0.12 * np.maximum(0.0, -twill), 0.0, 0.52)
        hi_w = np.clip(0.28 * np.maximum(0.0, drape) + 0.14 * np.maximum(0.0, twill), 0.0, 0.42)
        color = indigo * (1.0 - fold_w[..., None]) + midnight_fold * fold_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + violet_hi * hi_w[..., None]
        color = color * (1.0 - 0.35 * stars[..., None]) + silver_fleck * (0.35 * stars[..., None])

        height = np.clip(0.52 + 0.14 * twill + 0.05 * weave + 0.16 * drape + 0.02 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.09 * drape + 0.04 * twill, 0.64, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.84 - 0.25 * stars + 0.05 * med - 0.03 * twill + 0.02 * fine, 0.52, 0.95)
        metal = np.clip(0.02 + 0.35 * stars, 0.01, 0.42)
        nstr = 2.9

    elif tile_id == 8:
        # Luminous Twilight-Violet Astral Mantle Inner Lining with Woven Silver-Prism Jacquard Diamonds!
        twilight = _rgb("3c2f70")
        deep_lining = _rgb("221a48")
        jacq_silver = _rgb("b8b4f4")

        twill = 0.5 * np.sin(2.0 * pi * (u * 64.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 64.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.55 * twill + 0.45 * wool_detail
        # Subtle geometric diamond-prism jacquard weave across the lining
        du_j = np.abs(((u * 8.0) % 1.0) - 0.5)
        dv_j = np.abs(((v * 8.0) % 1.0) - 0.5)
        diamond_ring = np.exp(-(((du_j + dv_j - 0.38) / 0.038) ** 2))
        drape = 0.45 * macro + 0.28 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro) + 0.7 * v)

        dark_w = np.clip(-0.30 * drape, 0.0, 0.42)
        color = twilight * (1.0 - dark_w[..., None]) + deep_lining * dark_w[..., None]
        jq_w = np.clip(0.32 * diamond_ring, 0.0, 0.38)
        color = color * (1.0 - jq_w[..., None]) + jacq_silver * jq_w[..., None]

        height = np.clip(0.50 + 0.10 * twill + 0.12 * drape + 0.08 * diamond_ring + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.93 + 0.08 * drape, 0.68, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.68 - 0.26 * jq_w + 0.05 * med, 0.36, 0.84)
        metal = np.clip(0.05 + 0.48 * jq_w, 0.03, 0.58)
        nstr = 2.6

    elif tile_id == 9:
        # Deep Royal Sapphire-Indigo Faceted Crystal Secondary Armor & Bevel Plates
        sapphire = _rgb("485ea8")
        royal_deep = _rgb("2b3972")
        ice_bevel = _rgb("a6ccfa")
        cyan_vein = _rgb("84f2ff")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=16)
        vein, halo = _fracture_veins(u, v, macro, med, freq=3.0, sharpness=0.044)

        deep_w = np.clip(0.38 * (1.0 - plane_h), 0.0, 0.50)
        hi_w = np.clip(0.42 * bevel_h + 0.24 * ctone, 0.0, 0.60)
        color = sapphire * (1.0 - deep_w[..., None]) + royal_deep * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + ice_bevel * hi_w[..., None]
        glow_w = np.clip(0.58 * vein + 0.18 * halo, 0.0, 0.72)
        color = color * (1.0 - glow_w[..., None]) + cyan_vein * glow_w[..., None]

        height = np.clip(plane_h - 0.10 * vein + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.97 - 0.08 * (1.0 - plane_h) + 0.05 * bevel_h, 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.11 + 0.08 * edge_m + 0.04 * vein, 0.07, 0.26)
        metal = np.clip(0.36 + 0.20 * bevel_h, 0.20, 0.64)
        nstr = 4.2

    elif tile_id == 10:
        # Articulated Glacial-Sapphire & Amethyst Faceted Crystal Phalanges / Hands & Feet!
        # Crisp bright-edged crystal facets so crystal fingers and crystal toes catch razor-sharp specular glints!
        digit_blue = _rgb("92b2e4")
        digit_amethyst = _rgb("7c84d2")
        digit_hi = _rgb("e4f4ff")
        digit_joint = _rgb("485896")

        plane_h, edge_m, bevel_h, ctone = _crystal_voronoi_facets(rng, u, v, n_pts=20, aniso_x=1.4, aniso_y=0.75)
        vein, halo = _fracture_veins(u, v, macro, med, freq=4.0, sharpness=0.038)

        am_w = np.clip(0.24 + 0.32 * ctone, 0.0, 0.54)
        deep_w = np.clip(0.32 * (1.0 - plane_h), 0.0, 0.44)
        hi_w = np.clip(0.46 * bevel_h + 0.36 * np.maximum(0.0, plane_h - 0.50) * 2.0 + 0.32 * vein, 0.0, 0.72)

        color = digit_blue * (1.0 - am_w[..., None]) + digit_amethyst * am_w[..., None]
        color = color * (1.0 - deep_w[..., None]) + digit_joint * deep_w[..., None]
        color = color * (1.0 - hi_w[..., None]) + digit_hi * hi_w[..., None]

        height = np.clip(plane_h - 0.08 * vein + 0.006 * micro, 0.0, 1.0)
        ao = np.clip(0.98 - 0.07 * (1.0 - plane_h) + 0.05 * bevel_h, 0.84, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.10 + 0.07 * edge_m + 0.025 * np.abs(med), 0.07, 0.24)
        metal = np.clip(0.32 + 0.20 * bevel_h, 0.18, 0.62)
        nstr = 4.2

    else:  # tile_id == 11
        # Deep-Indigo Astral Border Band Richly Embroidered with Luminous Lavender-Silver Geometric Prisms!
        base = _rgb("1c1946")
        lav_silver = _rgb("e8e2ff")
        ice_accent = _rgb("aef4ff")
        violet_trim = _rgb("52449e")

        twill = 0.5 * np.sin(2.0 * pi * (u * 62.0 + v * 16.0)) + 0.5 * np.sin(2.0 * pi * (v * 62.0 - u * 16.0))
        if wool_detail is not None:
            twill = 0.5 * twill + 0.5 * wool_detail

        # Crisp geometric prism diamond chain & double parallel astral border lines along U
        uc = ((u * 8.0) % 1.0) - 0.5
        vc = v - 0.50
        diamond_out = np.exp(-(((np.abs(uc) * 0.95 + np.abs(vc) * 1.65 - 0.32) / 0.032) ** 2))
        diamond_in = np.exp(-(((np.abs(uc) * 1.45 + np.abs(vc) * 2.40 - 0.15) / 0.028) ** 2))
        rail_lines = (
            np.exp(-((v - 0.14) / 0.022) ** 2)
            + np.exp(-((v - 0.86) / 0.022) ** 2)
            + 0.65 * np.exp(-((v - 0.21) / 0.012) ** 2)
            + 0.65 * np.exp(-((v - 0.79) / 0.012) ** 2)
        )
        silver_emb = np.clip(diamond_out + rail_lines, 0.0, 1.0)
        cyan_emb = np.clip(diamond_in, 0.0, 1.0)
        emb_total = np.clip(silver_emb + cyan_emb, 0.0, 1.0)

        color = base * (0.95 + 0.08 * macro + 0.05 * twill)[..., None]
        # Subtle violet backing band inside the rails
        band_m = np.clip(1.0 - np.abs(v - 0.5) / 0.36, 0.0, 1.0) * 0.30
        color = color * (1.0 - band_m[..., None]) + violet_trim * band_m[..., None]
        color = color * (1.0 - 0.88 * silver_emb[..., None]) + lav_silver * (0.88 * silver_emb[..., None])
        color = color * (1.0 - 0.85 * cyan_emb[..., None]) + ice_accent * (0.85 * cyan_emb[..., None])

        height = np.clip(0.48 + 0.10 * twill + 0.22 * emb_total + 0.06 * macro + 0.015 * fine, 0.0, 1.0)
        ao = np.clip(0.94 + 0.06 * macro, 0.74, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.80 - 0.52 * emb_total + 0.04 * med, 0.20, 0.92)
        metal = np.clip(0.03 + 0.78 * silver_emb + 0.45 * cyan_emb, 0.02, 0.86)
        nstr = 3.2

    orm = np.dstack((ao, rough, metal))
    nrm = _height_to_normal(height, nstr)
    return color, orm, nrm


def _save_atlas(tiles, path):
    grid = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(grid[::-1, :, :3] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def _gimp_lookdev_pass(path_albedo):
    """Run GIMP 3.2 non-interactive GEGL look-dev pass for razor-sharp crystalline cleavage clarity."""
    if not GIMP_CONSOLE.is_file():
        print("GIMP_LOOKDEV skipped (gimp-console-3.2.exe not found)", flush=True)
        return False

    tmp_out = path_albedo.with_name("v12_albedo_gimp.png")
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
        "f1 = Gimp.DrawableFilter.new(drw, 'gegl:unsharp-mask', 'crystal-facet-clarity')\n"
        "c1 = f1.get_config()\n"
        "c1.set_property('std-dev', 1.15)\n"
        "c1.set_property('scale', 0.30)\n"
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
                print("GIMP_LOOKDEV applied cleanly (gegl:unsharp-mask crystal-facet-clarity)", flush=True)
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
    wool_detail = _load_nano_luma("pbr_wool_twill.png", TILE)
    print(f"Nano Banana wool twill loaded: {wool_detail is not None}", flush=True)

    albedos, orms, normals = [], [], []
    for tid in range(12):
        c, o, nm = _make_tile(tid, wool_detail, TILE)
        albedos.append(c)
        orms.append(o)
        normals.append(nm)

    p_albedo = OUT_DIR / "v12_albedo.png"
    p_orm = OUT_DIR / "v12_orm.png"
    p_normal = OUT_DIR / "v12_normal.png"

    _save_atlas(albedos, p_albedo)
    _save_atlas(orms, p_orm)
    _save_atlas(normals, p_normal)

    _gimp_lookdev_pass(p_albedo)

    for p in (p_albedo, p_orm, p_normal):
        print(f"WROTE {p} ({p.stat().st_size:,} bytes)", flush=True)


if __name__ == "__main__":
    main()
