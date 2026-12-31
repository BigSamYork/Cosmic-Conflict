"""Reproducible high-resolution (2048x1536, 512px/tile) photorealistic marine PBR painter
for #13 Naia of the Azure Drift ("The Abyssal Star-Swimmer").

Generates:
  textures/v13_albedo.png  — Wet glistening cerulean-azure marine skin with subtle micro-scales/pores
                             & bioluminescent turquoise pressure-sensor dot clusters, finely striated
                             translucent aqua-to-orchid fin membranes, pearlescent pale-lavender belly
                             tissue, gossamer sea-silk trailing veil, frothy water-ribbons, and sleek
                             brushed hydro-titanium transponder clasp.
  textures/v13_normal.png  — OpenGL tangent-space micro-relief normal map (fine radiating fin rays,
                             organic marine skin micro-pores/scales, flowing hydrodynamic sea-silk
                             flutes, water-ribbon caustic ripples, etched acoustic transponder rings).
  textures/v13_orm.png     — Ambient Occlusion (R), Roughness (G), Metallic (B).

Atlas layout matches voyager_pbr.py / voyagers.py exactly:
  Blender row 0 (tiles 0..3)  -> bottom third of PNG
  Blender row 1 (tiles 4..7)  -> middle third of PNG
  Blender row 2 (tiles 8..11) -> top third of PNG
"""
from math import pi, sin, cos, sqrt
from pathlib import Path
import numpy as np
from PIL import Image

TILE = 512
OUT_DIR = Path(__file__).resolve().parent / "textures"


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n, octaves=(2, 4, 8, 16), modes_per_oct=4):
    """Tileable multi-octave Fourier noise in [-1, 1]."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    total = 0.0
    for freq in octaves:
        for _ in range(modes_per_oct):
            kx = int(rng.integers(1, max(2, freq + 1)))
            ky = int(rng.integers(0, max(2, freq + 1)))
            if rng.random() < 0.5:
                kx, ky = ky, kx
            if kx == 0 and ky == 0:
                kx = 1
            if rng.random() < 0.5:
                ky = -ky
            phase = rng.uniform(-pi, pi)
            acc += amp * np.sin(2.0 * pi * (kx * x + ky * y) + phase)
            total += amp
        amp *= 0.55
    return acc / max(total, 1e-6)


def _smooth_box(arr, passes=2):
    out = arr.copy()
    for _ in range(passes):
        out = (
            out * 2.0
            + np.roll(out, 1, 0) + np.roll(out, -1, 0)
            + np.roll(out, 1, 1) + np.roll(out, -1, 1)
        ) / 6.0
    return out


def _caustics(rng, n, num_pts=22, warp_u=None, warp_v=None, sharpness=0.055):
    """Tileable delicate underwater caustic shimmer / organic dermal cell network."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    if warp_u is not None:
        x = (x + warp_u) % 1.0
    if warp_v is not None:
        y = (y + warp_v) % 1.0
    pts = rng.uniform(0.0, 1.0, (num_pts, 2))
    d1 = np.full((n, n), 10.0, dtype=np.float64)
    d2 = np.full((n, n), 10.0, dtype=np.float64)
    for px, py in pts:
        dx = np.abs(x - px)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(y - py)
        dy = np.minimum(dy, 1.0 - dy)
        d = np.sqrt(dx * dx + dy * dy)
        m1 = d < d1
        d2 = np.where(m1, d1, np.minimum(d2, d))
        d1 = np.where(m1, d, d1)
    edge = d2 - d1
    ridge = np.exp(-((edge / sharpness) ** 2))
    halo = np.exp(-((edge / (sharpness * 3.0)) ** 2))
    return ridge, halo


def _biolum_dots(rng, n, cluster_count=7, dots_per_cluster=9, r_min=0.0045, r_max=0.0115):
    """Tileable organic lateral-line bioluminescent pressure-sensor dot clusters."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    core = np.zeros((n, n), dtype=np.float64)
    halo = np.zeros((n, n), dtype=np.float64)
    for _ in range(cluster_count):
        cx, cy = rng.uniform(0.0, 1.0, 2)
        ang = rng.uniform(-0.45, 0.45)
        ca, sa = cos(ang), sin(ang)
        for k in range(dots_per_cluster):
            t = (k / max(dots_per_cluster - 1, 1) - 0.5) * 0.24
            jitter_u = rng.normal(0.0, 0.018)
            jitter_v = rng.normal(0.0, 0.016)
            px = (cx + t * ca + jitter_u) % 1.0
            py = (cy + t * sa + jitter_v) % 1.0
            rad = rng.uniform(r_min, r_max)
            bright = rng.uniform(0.55, 1.0)
            dx = np.abs(x - px)
            dx = np.minimum(dx, 1.0 - dx)
            dy = np.abs(y - py)
            dy = np.minimum(dy, 1.0 - dy)
            r2 = (dx * dx + dy * dy) / (rad * rad)
            core = np.maximum(core, bright * np.exp(-r2 * 2.4))
            halo = np.maximum(halo, bright * 0.42 * np.exp(-r2 * 0.34))
    return np.clip(core, 0.0, 1.0), np.clip(halo, 0.0, 1.0)


def _micro_scales(u, v, freq_u=38.0, freq_v=46.0, warp=0.0):
    """Ultra-subtle smooth overlapping marine micro-scales (dolphin/abyssal fish satin skin)."""
    su = (u * freq_u + warp * 1.4) % 1.0
    row_id = np.floor(u * freq_u + warp * 1.4).astype(int)
    sv = (v * freq_v + 0.5 * (row_id % 2) + warp * 1.1) % 1.0
    dome = np.clip(1.0 - ((su - 0.5) ** 2 * 3.4 + (sv - 0.40) ** 2 * 3.8), 0.0, 1.0)
    return dome ** 0.85


def _height_to_normal(height, strength=2.6):
    """Convert bottom-to-top heightfield in [0,1] to OpenGL tangent-space normal map."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_tile(tile_idx, n=TILE):
    rng = np.random.default_rng(13013 + tile_idx * 419)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 7), 4)
    med = _tile_noise(rng, n, (8, 16, 26), 4)
    fine = _smooth_box(rng.normal(0.0, 1.0, (n, n)), 1)
    micro = _tile_noise(rng, n, (30, 56, 84), 3)

    if tile_idx == 0:
        # MANTLE_VEIL: Gossamer sea-silk / translucent cerulean-turquoise trailing mantle
        # with delicate radiating betta-fin rays, iridescent lavender-orchid hem wash & cyan shimmer!
        deep_cer = _rgb("236f96")
        aqua_mid = _rgb("4cb4cf")
        orchid_hem = _rgb("caa4dc")
        cyan_glow = _rgb("98f5f2")

        # Fine gossamer weave + flowing longitudinal hydrodynamic fin-rays
        ray_major = np.sin(2.0 * pi * (u * 14.0 + 0.14 * macro + 0.06 * np.sin(2.0 * pi * v * 2.0)))
        ray_fine = np.sin(2.0 * pi * (u * 56.0 + 0.18 * med))
        silk_weave = np.sin(2.0 * pi * (u * 124.0 + 0.08 * macro)) * np.sin(2.0 * pi * (v * 124.0 - 0.08 * macro))
        ridge = np.clip(0.5 + 0.5 * ray_major, 0.0, 1.0) ** 2.1
        hem_t = np.clip((1.0 - v) ** 1.45, 0.0, 1.0)  # v=0 is trailing scalloped hem!
        caust, chalo = _caustics(rng, n, num_pts=18, warp_u=0.07 * macro, warp_v=0.07 * med, sharpness=0.042)

        height = 0.50 + 0.13 * ray_major + 0.06 * ray_fine + 0.04 * silk_weave + 0.07 * macro + 0.02 * fine
        ao = np.clip(0.92 + 0.06 * ray_major + 0.03 * macro, 0.78, 1.0)

        col = (
            deep_cer * (0.58 * (1.0 - 0.55 * hem_t) * (1.0 - 0.35 * ridge))[..., None]
            + aqua_mid * (0.48 + 0.22 * ridge + 0.12 * macro)[..., None]
            + orchid_hem * (0.46 * hem_t * (0.55 + 0.45 * (1.0 - ridge)))[..., None]
            + cyan_glow * (0.18 * ridge + 0.12 * caust + 0.05 * chalo + 0.14 * (hem_t ** 2.4))[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.32 - 0.10 * ridge - 0.08 * hem_t + 0.05 * np.abs(med), 0.15, 0.48)
        metal = np.clip(0.12 + 0.12 * ridge + 0.08 * hem_t, 0.06, 0.32)
        nstr = 4.2

    elif tile_idx == 1:
        # FIN_MEMBRANE: Finely striated translucent aqua-cyan to pearl-orchid betta/manta fin webbing
        # Used on forearm fins, shoulder fins, calf caudal fins, outer hip-skirt ribs & webbed hands/feet!
        aqua_root = _rgb("3694b4")
        cyan_web = _rgb("78d6e4")
        orchid_tip = _rgb("d4aedc")
        ice_ray = _rgb("b4f6fa")

        # Crisp cartilaginous fin striations running along the membrane
        ray_a = np.sin(2.0 * pi * (u * 18.0 + 0.12 * macro))
        ray_b = np.sin(2.0 * pi * (u * 54.0 + 0.15 * med))
        cross_vein = np.sin(2.0 * pi * (v * 34.0 + 0.10 * macro))
        ray_crest = np.clip(0.5 + 0.5 * ray_a, 0.0, 1.0) ** 2.4
        tip_wash = np.clip(0.5 + 0.5 * np.sin(pi * (v * 0.9 + 0.15 * macro)), 0.0, 1.0) ** 1.3
        irid = np.clip(0.5 + 0.45 * macro + 0.25 * med, 0.0, 1.0)

        height = 0.50 + 0.17 * ray_a + 0.07 * ray_b + 0.03 * cross_vein + 0.06 * macro + 0.015 * fine
        ao = np.clip(0.93 + 0.06 * ray_a + 0.02 * macro, 0.80, 1.0)

        col = (
            aqua_root * (0.48 * (1.0 - 0.50 * tip_wash))[..., None]
            + cyan_web * (0.44 + 0.18 * (1.0 - irid))[..., None]
            + orchid_tip * (0.42 * tip_wash * (0.45 + 0.55 * irid))[..., None]
            + ice_ray * (0.22 * ray_crest + 0.06 * np.clip(ray_b, 0.0, 1.0))[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.24 - 0.08 * ray_crest + 0.04 * np.abs(med), 0.12, 0.36)
        metal = np.clip(0.14 + 0.10 * ray_crest + 0.06 * tip_wash, 0.08, 0.30)
        nstr = 4.6

    elif tile_idx == 2:
        # FIN_ORCHID: Iridescent translucent pearl-lavender / orchid-pink inner scalloped fin web
        # Matches SourceCrops/13.jpg's signature pink-lavender glow inside crown, ear, forearm & hip fins!
        orchid_core = _rgb("cfacd8")
        rose_pearl = _rgb("e6c8ea")
        aqua_edge = _rgb("78d0df")
        ice_vein = _rgb("eaf6ff")

        ray_a = np.sin(2.0 * pi * (u * 16.0 + 0.10 * macro))
        ray_b = np.sin(2.0 * pi * (u * 48.0 + 0.12 * med))
        ray_crest = np.clip(0.5 + 0.5 * ray_a, 0.0, 1.0) ** 2.2
        edge_mix = np.clip((1.0 - v) ** 1.6, 0.0, 1.0)
        shimmer = np.clip(0.5 + 0.40 * macro + 0.20 * med, 0.0, 1.0)

        height = 0.50 + 0.15 * ray_a + 0.06 * ray_b + 0.05 * macro + 0.015 * fine
        ao = np.clip(0.95 + 0.05 * ray_a, 0.84, 1.0)

        col = (
            orchid_core * (0.58 * (1.0 - 0.35 * edge_mix))[..., None]
            + rose_pearl * (0.34 * shimmer + 0.12 * (1.0 - edge_mix))[..., None]
            + aqua_edge * (0.36 * edge_mix + 0.14 * (1.0 - shimmer))[..., None]
            + ice_vein * (0.20 * ray_crest)[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.22 - 0.06 * ray_crest + 0.04 * np.abs(med), 0.12, 0.34)
        metal = np.clip(0.14 + 0.08 * ray_crest + 0.05 * shimmer, 0.08, 0.28)
        nstr = 4.0

    elif tile_idx == 3:
        # MARINE_SKIN: Wet glistening deep-azure / cerulean marine skin with ultra-subtle micro-scales/pores,
        # delicate turquoise underwater shimmer & soft bioluminescent lateral-line dot clusters!
        cerulean = _rgb("4ea2c6")
        azure_deep = _rgb("2d77a0")
        aqua_sheen = _rgb("80d6e5")
        pearl_tint = _rgb("c8d8ee")
        dot_cyan = _rgb("b4ffff")

        scales = _micro_scales(u, v, freq_u=42.0, freq_v=50.0, warp=0.10 * macro)
        pores = _tile_noise(rng, n, (26, 52, 78), 3)
        caust, chalo = _caustics(rng, n, num_pts=16, warp_u=0.09 * macro, warp_v=0.09 * med, sharpness=0.032)
        dots, dot_halo = _biolum_dots(rng, n, cluster_count=6, dots_per_cluster=7, r_min=0.0038, r_max=0.0082)

        mottle = np.clip(0.5 + 0.36 * macro + 0.16 * med, 0.0, 1.0)
        skin_base = (
            azure_deep * (0.34 * (1.0 - mottle))[..., None]
            + cerulean * (0.56 + 0.12 * (1.0 - mottle))[..., None]
            + aqua_sheen * (0.28 * mottle)[..., None]
            + pearl_tint * (0.06 * scales)[..., None]
        )
        color = (
            skin_base
            + aqua_sheen * (0.06 * caust + 0.03 * chalo)[..., None]
            + dot_cyan * (0.42 * dots + 0.12 * dot_halo)[..., None]
        )
        color = np.clip(color, 0.0, 1.0)

        height = 0.50 + 0.045 * scales + 0.035 * macro + 0.020 * pores + 0.025 * dots + 0.008 * fine
        ao = np.clip(0.95 + 0.04 * scales + 0.02 * mottle, 0.88, 1.0)
        # Wet glistening marine skin: smooth low-medium roughness (0.24..0.38) without harsh plastic blowout!
        rough = np.clip(0.30 - 0.045 * scales - 0.04 * dots + 0.04 * np.abs(med) + 0.015 * pores, 0.21, 0.40)
        metal = np.clip(0.08 + 0.04 * scales + 0.04 * mottle, 0.05, 0.16)
        nstr = 1.65

    elif tile_idx == 4:
        # BIOLUM_CYAN: Radiant emissive sea-cyan / pure-ice bioluminescence (material slot 1!)
        # Used for Gaze, lateral-line pressure-sensor nodes, acoustic pulse ring, fin-edge filaments!
        core_col = _rgb("e2ffff")
        cyan_tint = _rgb("84f4f6")
        wisp = np.clip(0.5 + 0.5 * (0.6 * macro + 0.4 * med), 0.0, 1.0)
        color = np.clip(core_col * (0.86 + 0.14 * wisp)[..., None] + cyan_tint * (0.16 * (1.0 - wisp))[..., None], 0.0, 1.0)
        height = 0.50 + 0.04 * macro + 0.02 * med
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.14)
        metal = np.full((n, n), 0.06)
        nstr = 0.7

    elif tile_idx == 5:
        # WATER_RIBBON: Translucent frothy aquamarine-glass swirling sea-water collar ribbons!
        water_deep = _rgb("369cb8")
        water_hi = _rgb("98ecf2")
        foam_white = _rgb("e6fcff")

        flow_a = np.sin(2.0 * pi * (u * 5.0 + 0.22 * macro + 0.14 * np.sin(2.0 * pi * v * 2.0)))
        flow_b = np.sin(2.0 * pi * (u * 16.0 - 0.18 * med + 0.08 * v))
        caust, chalo = _caustics(rng, n, num_pts=20, warp_u=0.10 * macro, warp_v=0.10 * med, sharpness=0.040)
        crest = np.clip(0.5 + 0.5 * flow_a, 0.0, 1.0) ** 1.5
        edge_foam = np.clip(np.abs(flow_a) ** 2.4 * 0.5 + caust * 0.55, 0.0, 1.0)

        height = 0.50 + 0.14 * flow_a + 0.06 * flow_b + 0.08 * caust + 0.04 * macro
        ao = np.clip(0.95 + 0.05 * flow_a, 0.88, 1.0)
        col = (
            water_deep * (0.38 * (1.0 - crest))[..., None]
            + water_hi * (0.52 + 0.22 * crest + 0.10 * chalo)[..., None]
            + foam_white * (0.38 * edge_foam)[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.16 - 0.05 * crest - 0.04 * edge_foam + 0.03 * np.abs(med), 0.08, 0.26)
        metal = np.clip(0.18 + 0.12 * crest + 0.08 * edge_foam, 0.10, 0.36)
        nstr = 3.2

    elif tile_idx == 6:
        # ABYSSAL_DEEP: Deep ocean sapphire-teal organic gill-recess & dorsal spine marine skin
        abyss_base = _rgb("1d587c")
        indigo_teal = _rgb("296b92")
        cyan_rim = _rgb("54aec6")

        scales = _micro_scales(u, v, freq_u=36.0, freq_v=44.0, warp=0.08 * macro)
        rib = np.sin(2.0 * pi * (v * 18.0 + 0.14 * macro))
        mottle = np.clip(0.5 + 0.35 * macro + 0.15 * med, 0.0, 1.0)

        height = 0.50 + 0.09 * rib + 0.05 * scales + 0.05 * macro + 0.015 * fine
        ao = np.clip(0.90 + 0.08 * rib + 0.03 * scales, 0.74, 1.0)
        col = (
            abyss_base * (0.58 * (1.0 - 0.35 * mottle))[..., None]
            + indigo_teal * (0.40 + 0.16 * mottle)[..., None]
            + cyan_rim * (0.14 * np.clip(rib, 0.0, 1.0) + 0.08 * scales)[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.28 - 0.04 * scales + 0.05 * np.abs(med), 0.18, 0.40)
        metal = np.clip(0.10 + 0.05 * scales, 0.06, 0.18)
        nstr = 2.6

    elif tile_idx == 7:
        # TRANSPONDER_TRIM: Lightweight brushed deep-sea titanium-pearl hydro-acoustic clasp
        # Subtle turquoise sonar-wave micro-etching for her flooded-dock rescue transponder!
        ti_base = _rgb("8ca4b8")
        ti_bright = _rgb("c8dce8")
        ti_dark = _rgb("485c70")
        sonar_aqua = _rgb("78e6ea")

        brush = np.sin(2.0 * pi * (u * 120.0 + 0.08 * macro)) * 0.55 + 0.45 * fine
        # Concentric acoustic pressure-wave grooves
        r = np.sqrt(((u - 0.5) * 2.0) ** 2 + ((v - 0.5) * 2.0) ** 2)
        wave_ring = np.exp(-((np.sin(r * pi * 6.0) / 0.16) ** 2)) * (r < 0.85)
        height = 0.52 + 0.08 * wave_ring + 0.04 * macro + 0.025 * brush
        ao = np.clip(0.95 - 0.08 * wave_ring + 0.04 * macro, 0.80, 1.0)
        col = (
            ti_base * (0.94 + 0.06 * macro + 0.025 * brush)[..., None] * ao[..., None]
            + ti_bright * (0.14 * np.clip(macro, 0.0, 1.0))[..., None]
            - (ti_base - ti_dark) * (0.18 * np.clip(-macro, 0.0, 1.0))[..., None]
            + sonar_aqua * (0.22 * wave_ring)[..., None]
        )
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.24 - 0.06 * wave_ring + 0.04 * np.abs(med), 0.14, 0.36)
        metal = np.clip(0.84 - 0.18 * wave_ring, 0.58, 0.92)
        nstr = 3.2

    elif tile_idx == 8:
        # PEARL_BELLY: Luminous pale pearlescent lavender-aqua wet marine skin
        # Exact SourceCrops/13.jpg belly, sternum, inner-arm & inner-thigh highlight tissue!
        pearl_lav = _rgb("cad0e6")
        ice_aqua = _rgb("b0e6ee")
        soft_rose = _rgb("dcd2ea")

        pores = _tile_noise(rng, n, (28, 56, 84), 3)
        sheen = np.clip(0.5 + 0.34 * macro + 0.16 * med, 0.0, 1.0)
        height = 0.50 + 0.03 * macro + 0.015 * pores + 0.008 * fine
        ao = np.clip(0.97 + 0.03 * macro, 0.92, 1.0)
        col = (
            pearl_lav * (0.58 + 0.12 * (1.0 - sheen))[..., None]
            + ice_aqua * (0.26 * sheen)[..., None]
            + soft_rose * (0.20 * (1.0 - sheen))[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.28 - 0.04 * sheen + 0.03 * np.abs(med), 0.20, 0.36)
        metal = np.clip(0.10 + 0.04 * sheen, 0.06, 0.16)
        nstr = 1.25

    elif tile_idx == 9:
        # EYE_CORNEA: Crystalline pale sea-ice cyan cornea framing Naia's serene luminous Gaze
        base = _rgb("a6eef5")
        bright = _rgb("e8ffff")
        r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
        radial = np.clip(1.0 - r * 2.0, 0.0, 1.0)
        color = np.clip(base * (0.84 + 0.16 * radial)[..., None] + bright * (0.38 * radial ** 2)[..., None], 0.0, 1.0)
        height = 0.50 + 0.04 * radial + 0.015 * macro
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.08)
        metal = np.full((n, n), 0.20)
        nstr = 0.7

    elif tile_idx == 10:
        # VEIL_INNER: Iridescent deep-azure / pearl-orchid inner lining for double-sided Veil & Flaps
        deep_az = _rgb("2c6e98")
        orchid_in = _rgb("b896d0")
        aqua_glint = _rgb("78dce8")

        ray = np.sin(2.0 * pi * (u * 16.0 + 0.14 * macro))
        silk = np.sin(2.0 * pi * (u * 110.0 + 0.08 * macro)) * np.sin(2.0 * pi * (v * 110.0 - 0.08 * macro))
        crest = np.clip(0.5 + 0.5 * ray, 0.0, 1.0) ** 2.0
        hem_t = np.clip((1.0 - v) ** 1.35, 0.0, 1.0)

        height = 0.50 + 0.12 * ray + 0.05 * silk + 0.06 * macro
        ao = np.clip(0.92 + 0.06 * ray + 0.03 * macro, 0.78, 1.0)
        col = (
            deep_az * (0.56 * (1.0 - 0.45 * hem_t))[..., None]
            + orchid_in * (0.42 * hem_t + 0.18 * (1.0 - crest))[..., None]
            + aqua_glint * (0.24 * crest + 0.10 * hem_t)[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.30 - 0.08 * crest - 0.06 * hem_t + 0.04 * np.abs(med), 0.14, 0.44)
        metal = np.clip(0.14 + 0.10 * crest + 0.06 * hem_t, 0.08, 0.30)
        nstr = 3.8

    else:  # tile_idx == 11
        # MARINE_LIPS: Smooth wet cerulean-orchid-aqua sculpted marine lips
        lip_base = _rgb("64a6c8")
        lip_hi = _rgb("b4dce8")
        lip_rose = _rgb("9ca6cc")
        grain = np.sin(2.0 * pi * (u * 48.0 + 0.18 * macro)) * 0.5 + 0.5 * micro
        sheen = np.clip(0.5 + 0.4 * macro, 0.0, 1.0)
        height = 0.50 + 0.05 * grain + 0.04 * macro + 0.015 * fine
        ao = np.clip(0.96 + 0.04 * macro, 0.88, 1.0)
        col = (
            lip_base * (0.72 + 0.10 * sheen)[..., None]
            + lip_rose * (0.20 * (1.0 - sheen))[..., None]
            + lip_hi * (0.18 * sheen)[..., None]
        ) * ao[..., None]
        color = np.clip(col, 0.0, 1.0)
        rough = np.clip(0.22 - 0.05 * sheen + 0.03 * np.abs(med), 0.14, 0.32)
        metal = np.full((n, n), 0.08)
        nstr = 1.4

    normal = _height_to_normal(height, nstr)
    orm = np.dstack((ao, rough, metal))
    return color, normal, orm


def _save_atlas(tiles, path):
    """Assemble 12 tiles in Blender bottom-to-top UV layout and save as top-to-bottom PNG."""
    rows_bl = [np.hstack(tiles[r:r + 4]) for r in (0, 4, 8)]
    atlas_bl = np.vstack(rows_bl)
    atlas_png = np.clip(atlas_bl[::-1] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(atlas_png, mode="RGB").save(path, format="PNG", optimize=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    albedos, normals, orms = [], [], []
    for t in range(12):
        a, nm, o = _make_tile(t, TILE)
        albedos.append(a)
        normals.append(nm)
        orms.append(o)

    p_alb = OUT_DIR / "v13_albedo.png"
    p_nrm = OUT_DIR / "v13_normal.png"
    p_orm = OUT_DIR / "v13_orm.png"
    _save_atlas(albedos, p_alb)
    _save_atlas(normals, p_nrm)
    _save_atlas(orms, p_orm)
    for p in (p_alb, p_nrm, p_orm):
        print(f"Wrote {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
