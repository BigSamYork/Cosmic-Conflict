"""Reproducible high-resolution (2048x1536, 512px/tile) photorealistic celestial PBR painter
for #15 Astraea ("The Starlight Vessel").

Generates:
  textures/v15_albedo.png  — Deep nebula-indigo/periwinkle luminous starlight skin with
                             constellation veins & embedded starfields, mirror-burnished
                             antique champagne-gold celestial filigree, starry midnight-silk
                             observatory mantle with gold astronomical-chart embroidery,
                             translucent icy-periwinkle gossamer drapes & energy trails.
  textures/v15_normal.png  — OpenGL tangent-space micro-relief normal map (engraved gold
                             filigree scrollwork, astronomical-chart embroidery, fine silk
                             jacquard weave, flowing aurora/energy striations, subtle skin glow).
  textures/v15_orm.png     — Ambient Occlusion (R), Roughness (G), Metallic (B).

Atlas layout matches build_voyager_local.py / voyager_pbr.py exactly:
  Blender row 0 (tiles 0..3)  -> bottom third of PNG
  Blender row 1 (tiles 4..7)  -> middle third of PNG
  Blender row 2 (tiles 8..11) -> top third of PNG
"""
from math import pi, sin, cos, atan2, sqrt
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


def _voronoi_filaments(rng, n, num_pts=26, warp_u=None, warp_v=None, sharpness=0.042):
    """Tileable organic branching starlight filament network via periodic Voronoi ridges."""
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
        mask1 = d < d1
        d2 = np.where(mask1, d1, np.minimum(d2, d))
        d1 = np.where(mask1, d, d1)
    edge = d2 - d1
    ridge = np.exp(-((edge / sharpness) ** 2))
    halo = np.exp(-((edge / (sharpness * 3.4)) ** 2))
    return ridge, halo


def _starfield(rng, n, count=140, r_min=0.0022, r_max=0.0095, cross_ratio=0.14):
    """Tileable crisp pinprick starfield + soft starlight halos + occasional 4-point star sparkles."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    core = np.zeros((n, n), dtype=np.float64)
    halo = np.zeros((n, n), dtype=np.float64)
    for i in range(count):
        px, py = rng.uniform(0.0, 1.0, 2)
        rad = rng.uniform(r_min, r_max)
        bright = rng.uniform(0.45, 1.0)
        dx = np.abs(x - px)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(y - py)
        dy = np.minimum(dy, 1.0 - dy)
        r2 = (dx * dx + dy * dy) / (rad * rad)
        core = np.maximum(core, bright * np.exp(-r2 * 2.6))
        halo += bright * 0.35 * np.exp(-r2 * 0.24)
        if i < int(count * cross_ratio):
            # Subtle 4-point diffraction star
            spike = (
                np.exp(-((dx / (rad * 0.45)) ** 2 + (dy / (rad * 3.4)) ** 2))
                + np.exp(-((dy / (rad * 0.45)) ** 2 + (dx / (rad * 3.4)) ** 2))
            )
            core = np.maximum(core, bright * 0.9 * spike)
    return np.clip(core, 0.0, 1.0), np.clip(halo, 0.0, 1.0)


def _constellation_chart(rng, n, num_rings=3, num_stars=22):
    """Tileable astronomical chart embroidery: concentric celestial rings, meridian arcs, and linked stars."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    emb = np.zeros((n, n), dtype=np.float64)

    # Periodic astrolabe/celestial circles centered at (0.5, 0.5) and corners (0,0) for seamless tiling
    for cx, cy in ((0.5, 0.5), (0.0, 0.0)):
        dx = np.abs(x - cx)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(y - cy)
        dy = np.minimum(dy, 1.0 - dy)
        r = np.sqrt(dx * dx + dy * dy)
        ang = np.arctan2(dy, dx)
        for ri, rad in enumerate((0.14, 0.27, 0.40)[:num_rings]):
            ring = np.exp(-(((r - rad) / 0.0042) ** 2))
            # Subtle degree tick marks along the outer ring
            ticks = np.exp(-(((r - rad) / 0.012) ** 2)) * (np.cos(ang * 24.0) > 0.94).astype(np.float64) * 0.65
            emb = np.maximum(emb, ring * 0.85)
            emb = np.maximum(emb, ticks)
        # Fine radial meridian rays
        ray_mask = (r > 0.14) & (r < 0.40)
        rays = (np.abs(np.sin(ang * 6.0)) < 0.022).astype(np.float64) * ray_mask * 0.55
        emb = np.maximum(emb, rays)

    # Constellation star nodes + fine connecting segments
    pts = rng.uniform(0.08, 0.92, (num_stars, 2))
    for i in range(num_stars):
        px, py = pts[i]
        dx = x - px
        dy = y - py
        d2 = dx * dx + dy * dy
        emb = np.maximum(emb, np.exp(-d2 / (0.0065 ** 2)))
        # Link to nearest neighbor within range
        best_j = -1
        best_d = 0.28
        for j in range(i + 1, num_stars):
            dist = sqrt((pts[j, 0] - px) ** 2 + (pts[j, 1] - py) ** 2)
            if 0.07 < dist < best_d:
                best_d = dist
                best_j = j
        if best_j >= 0:
            qx, qy = pts[best_j]
            vx, vy = qx - px, qy - py
            len2 = vx * vx + vy * vy + 1e-8
            t = np.clip(((x - px) * vx + (y - py) * vy) / len2, 0.0, 1.0)
            proj_x = px + t * vx
            proj_y = py + t * vy
            seg_d = np.sqrt((x - proj_x) ** 2 + (y - proj_y) ** 2)
            emb = np.maximum(emb, 0.62 * np.exp(-((seg_d / 0.0026) ** 2)))

    return np.clip(emb, 0.0, 1.0)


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
    rng = np.random.default_rng(15015 + tile_idx * 359)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 7), 4)
    med = _tile_noise(rng, n, (8, 15, 26), 4)
    fine = _smooth_box(rng.normal(0.0, 1.0, (n, n)), 1)
    micro = _tile_noise(rng, n, (28, 54, 80), 3)

    if tile_idx == 0:
        # MANTLE_OUTER: Deep starry midnight-indigo silk with raised gold astronomical-chart embroidery
        base = _rgb("242959")
        nebula_v = _rgb("3d3c84")
        nebula_b = _rgb("355094")
        gold_emb = _rgb("dfc080")
        star_col = _rgb("dbe9ff")

        warp = np.sin(2.0 * pi * (u * 124.0 + 0.10 * macro))
        weft = np.sin(2.0 * pi * (v * 124.0 - 0.10 * macro))
        twill = 0.5 * (np.sin(2.0 * pi * (u * 76.0 + v * 26.0)) + np.sin(2.0 * pi * (v * 76.0 - u * 26.0)))
        weave = 0.55 * warp * weft + 0.45 * twill
        pleat = 0.55 * macro + 0.25 * med + 0.20 * np.sin(2.0 * pi * (u * 3.0 + 0.25 * macro))

        chart = _constellation_chart(rng, n, num_rings=3, num_stars=20)
        stars, star_halo = _starfield(rng, n, count=110, r_min=0.0020, r_max=0.0065, cross_ratio=0.10)

        height = 0.48 + 0.12 * pleat + 0.08 * weave + 0.24 * chart + 0.025 * fine
        ao = np.clip(0.92 + 0.05 * pleat + 0.03 * weave - 0.04 * (1.0 - chart) * np.maximum(0.0, -macro), 0.76, 1.0)
        neb = np.clip(0.5 + 0.45 * macro + 0.20 * med, 0.0, 1.0)
        cloth_col = (
            base * (1.0 - 0.35 * neb)[..., None]
            + nebula_v * (0.24 * neb)[..., None]
            + nebula_b * (0.18 * (1.0 - neb))[..., None]
        ) * (0.96 + 0.05 * weave)[..., None] * ao[..., None]
        color = (
            cloth_col * (1.0 - 0.82 * chart)[..., None]
            + gold_emb * (0.86 * chart)[..., None]
            + star_col * (0.65 * stars + 0.16 * star_halo)[..., None]
        )
        color = np.clip(color, 0.0, 1.0)
        rough = np.clip(0.62 - 0.36 * chart - 0.06 * neb + 0.05 * med, 0.20, 0.78)
        metal = np.clip(0.05 + 0.76 * chart, 0.04, 0.86)
        nstr = 5.4

    elif tile_idx == 1:
        # GOLD_FILIGREE: Sleek mirror-burnished antique champagne gold with refined chased sheen
        gold_base = _rgb("d7b87c")
        gold_hi = _rgb("f7e6bb")
        bronze_recess = _rgb("9c7c49")

        # Delicate satin chased architectural-astronomical micro-flutes (lets 3D geometry shine!)
        flute_a = np.sin(2.0 * pi * (u * 14.0 + 0.14 * np.sin(2.0 * pi * v * 2.0) + 0.06 * macro))
        flute_b = np.sin(2.0 * pi * (v * 5.0 + 0.10 * np.cos(2.0 * pi * u * 3.0) + 0.08 * med))
        ridge = np.clip(0.5 + 0.5 * flute_a, 0.0, 1.0) ** 2.6
        engrave = np.exp(-((flute_a / 0.12) ** 2)) * np.clip(0.35 + 0.65 * flute_b, 0.0, 1.0)
        brush = np.sin(2.0 * pi * (u * 130.0 + 0.10 * macro)) * 0.55 + 0.45 * fine

        height = 0.52 + 0.09 * ridge - 0.08 * engrave + 0.05 * macro + 0.02 * brush
        ao = np.clip(0.97 + 0.03 * ridge - 0.09 * engrave, 0.84, 1.0)
        color = (
            gold_base * (0.96 + 0.05 * macro + 0.02 * brush)[..., None] * ao[..., None]
            + gold_hi * (0.16 * ridge)[..., None]
            - (gold_base - bronze_recess) * (0.24 * engrave)[..., None]
        )
        color = np.clip(color, 0.0, 1.0)
        rough = np.clip(0.24 - 0.06 * ridge + 0.09 * engrave + 0.025 * np.abs(med), 0.15, 0.38)
        metal = np.clip(0.90 + 0.05 * ridge - 0.08 * engrave, 0.80, 0.96)
        nstr = 3.2

    elif tile_idx == 2:
        # GOLD_TRIM: Burnished celestial gold braided cord & astrolabe filigree border
        gold_warm = _rgb("e4c587")
        gold_bright = _rgb("fff0c8")
        bronze = _rgb("967442")

        cord_a = np.sin(2.0 * pi * (u * 42.0 + v * 14.0))
        cord_b = np.sin(2.0 * pi * (u * 42.0 - v * 14.0))
        pat = 0.55 * cord_a + 0.45 * cord_b
        crest = np.clip(0.5 + 0.5 * pat, 0.0, 1.0) ** 2.0
        trough = np.clip(0.5 - 0.5 * pat, 0.0, 1.0) ** 2.2

        height = 0.50 + 0.18 * pat + 0.05 * macro + 0.02 * fine
        ao = np.clip(0.95 + 0.05 * crest - 0.16 * trough, 0.76, 1.0)
        color = np.clip(
            gold_warm * (0.95 + 0.05 * macro)[..., None] * ao[..., None]
            + gold_bright * (0.20 * crest)[..., None]
            - (gold_warm - bronze) * (0.28 * trough)[..., None],
            0.0, 1.0,
        )
        rough = np.clip(0.20 - 0.06 * crest + 0.10 * trough + 0.025 * np.abs(med), 0.12, 0.36)
        metal = np.clip(0.92 + 0.04 * crest - 0.08 * trough, 0.80, 0.97)
        nstr = 4.4

    elif tile_idx == 3:
        # STAR_SKIN: Velvety pearlescent nebula-indigo / periwinkle luminous starlight skin
        # Zero harsh plastic hotspot, zero polygonal caustics — silky nebula glow + crisp stars!
        indigo_core = _rgb("5c66b2")
        periwinkle = _rgb("8496dc")
        violet_deep = _rgb("3d3e82")
        icy_vein = _rgb("d2e6ff")
        star_white = _rgb("f6faff")

        warp_u = 0.11 * macro + 0.03 * med
        warp_v = 0.10 * med - 0.03 * macro
        vein_sharp, vein_halo = _voronoi_filaments(rng, n, num_pts=18, warp_u=warp_u, warp_v=warp_v, sharpness=0.015)
        # Dreamy cosmic nebula ribbons flowing gently along the body
        stream = np.exp(-((np.sin(2.0 * pi * (u * 2.0 + 0.36 * macro + 0.16 * np.sin(2.0 * pi * v * 2.0))) / 0.24) ** 2))
        stars, star_halo = _starfield(rng, n, count=240, r_min=0.0016, r_max=0.0055, cross_ratio=0.11)

        nebula = np.clip(0.5 + 0.36 * macro + 0.16 * med, 0.0, 1.0)
        base_col = (
            violet_deep * (0.30 * (1.0 - nebula))[..., None]
            + indigo_core * (0.60 + 0.14 * (1.0 - nebula))[..., None]
            + periwinkle * (0.42 * nebula)[..., None]
        )
        color = (
            base_col
            + icy_vein * (0.11 * vein_sharp + 0.04 * vein_halo + 0.10 * stream)[..., None]
            + star_white * (0.82 * stars + 0.14 * star_halo)[..., None]
        )
        color = np.clip(color, 0.0, 1.0)

        height = 0.50 + 0.05 * macro + 0.03 * vein_sharp + 0.03 * stream + 0.015 * micro + 0.008 * fine
        ao = np.clip(0.96 + 0.04 * nebula, 0.90, 1.0)
        # Velvety pearlescent celestial sheen — eliminates plastic wet glare on forehead/neck!
        rough = np.clip(0.40 - 0.05 * stream + 0.05 * np.abs(med) + 0.02 * micro, 0.32, 0.50)
        metal = np.clip(0.10 + 0.05 * stream, 0.06, 0.18)
        nstr = 1.4

    elif tile_idx == 4:
        # STARLIGHT: Radiant emissive icy-white / pale-periwinkle starlight core
        core_col = _rgb("e2eeff")
        tint = _rgb("b4d0ff")
        wisp = np.clip(0.5 + 0.5 * (0.6 * macro + 0.4 * med), 0.0, 1.0)
        color = np.clip(core_col * (0.88 + 0.12 * wisp)[..., None] + tint * (0.14 * (1.0 - wisp))[..., None], 0.0, 1.0)
        height = 0.50 + 0.05 * macro + 0.03 * med
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.14)
        metal = np.full((n, n), 0.06)
        nstr = 0.8

    elif tile_idx == 5:
        # GOSSAMER_DRAPE: Ethereal sheer translucent celestial gossamer silk with soft aurora mist & stars
        base = _rgb("637bc2")
        icy_mist = _rgb("bad4fc")
        deep_ind = _rgb("364285")
        star_c = _rgb("eff6ff")

        sheer_u = np.sin(2.0 * pi * (u * 120.0 + 0.10 * macro))
        sheer_v = np.sin(2.0 * pi * (v * 120.0 - 0.10 * macro))
        weave = sheer_u * sheer_v
        aurora = 0.55 * macro + 0.25 * med + 0.20 * np.sin(2.0 * pi * (u * 3.0 + 0.28 * macro) + 0.7 * v)
        aurora_hi = np.clip(0.5 + 0.5 * aurora, 0.0, 1.0) ** 1.5
        edge_glow = np.clip(1.0 - v, 0.0, 1.0) ** 1.5
        stars, shalo = _starfield(rng, n, count=130, r_min=0.0018, r_max=0.0058, cross_ratio=0.10)

        height = 0.50 + 0.12 * aurora + 0.06 * weave + 0.02 * fine
        ao = np.clip(0.93 + 0.05 * aurora + 0.02 * weave, 0.84, 1.0)
        color = (
            deep_ind * (0.28 * (1.0 - aurora_hi) * (1.0 - 0.5 * edge_glow))[..., None]
            + base * (0.68 + 0.10 * (1.0 - aurora_hi))[..., None]
            + icy_mist * (0.30 * aurora_hi + 0.28 * edge_glow)[..., None]
            + star_c * (0.68 * stars + 0.15 * shalo)[..., None]
        ) * ao[..., None]
        color = np.clip(color, 0.0, 1.0)
        rough = np.clip(0.36 - 0.12 * aurora_hi - 0.10 * edge_glow + 0.04 * np.abs(med), 0.18, 0.52)
        metal = np.clip(0.14 + 0.10 * aurora_hi + 0.08 * edge_glow, 0.08, 0.34)
        nstr = 3.8

    elif tile_idx == 6:
        # GOLD_DEEP: Silky brushed dark antiqued celestial bronze-gold (zero checkerboard!)
        bronze = _rgb("8a6a3c")
        warm = _rgb("b9945a")
        dark = _rgb("574122")

        brush = np.sin(2.0 * pi * (u * 92.0 + 0.14 * macro)) * 0.6 + 0.4 * fine
        pat = 0.65 * macro + 0.35 * med
        height = 0.50 + 0.09 * pat + 0.04 * brush
        ao = np.clip(0.90 + 0.10 * pat, 0.72, 1.0)
        hi = np.clip(0.5 + 0.5 * pat, 0.0, 1.0) ** 1.8
        color = np.clip(
            bronze * (0.92 + 0.08 * pat + 0.025 * brush)[..., None] * ao[..., None]
            + warm * (0.18 * hi)[..., None]
            - (bronze - dark) * (0.20 * (1.0 - ao))[..., None],
            0.0, 1.0,
        )
        rough = np.clip(0.32 - 0.06 * hi + 0.06 * np.abs(med), 0.20, 0.48)
        metal = np.clip(0.86 + 0.05 * hi, 0.74, 0.94)
        nstr = 3.4

    elif tile_idx == 7:
        # ENERGY_TRAIL: Bright luminous icy-white / periwinkle translucent spectral aurora ribbons
        periw = _rgb("a6c2f8")
        ice_hi = _rgb("f2f8ff")
        indigo_edge = _rgb("7288d4")

        stream_major = np.sin(2.0 * pi * (u * 4.0 + 0.18 * macro + 0.10 * np.sin(2.0 * pi * v * 2.0)))
        stream_fine = np.sin(2.0 * pi * (u * 18.0 + 0.18 * med))
        crest = np.clip(0.5 + 0.5 * stream_major, 0.0, 1.0) ** 1.4
        tip_bright = np.clip(0.35 + 0.65 * v, 0.0, 1.0)
        stars, shalo = _starfield(rng, n, count=95, r_min=0.0018, r_max=0.0055, cross_ratio=0.14)

        height = 0.50 + 0.10 * stream_major + 0.05 * stream_fine + 0.04 * macro
        ao = np.clip(0.96 + 0.04 * stream_major, 0.90, 1.0)
        color = (
            indigo_edge * (0.14 * (1.0 - crest) * (1.0 - 0.65 * tip_bright))[..., None]
            + periw * (0.64 + 0.10 * (1.0 - crest))[..., None]
            + ice_hi * (0.42 * crest + 0.34 * tip_bright + 0.45 * stars + 0.14 * shalo)[..., None]
        ) * ao[..., None]
        color = np.clip(color, 0.0, 1.0)
        rough = np.clip(0.24 - 0.05 * crest - 0.04 * tip_bright + 0.03 * np.abs(med), 0.14, 0.34)
        metal = np.clip(0.16 + 0.10 * crest + 0.06 * tip_bright, 0.10, 0.34)
        nstr = 2.2

    elif tile_idx == 8:
        # SKIN_AURA: Smooth luminous pale-periwinkle starlight highlight skin (velvety glow!)
        pale = _rgb("b0c6f6")
        icy = _rgb("edf6ff")
        lav = _rgb("7c8ed4")

        stars, shalo = _starfield(rng, n, count=120, r_min=0.0016, r_max=0.0052, cross_ratio=0.14)
        height = 0.50 + 0.04 * macro + 0.015 * micro
        ao = np.clip(0.97 + 0.03 * macro, 0.93, 1.0)
        mix = np.clip(0.5 + 0.34 * macro, 0.0, 1.0)
        color = (
            lav * (0.20 * (1.0 - mix))[..., None]
            + pale * (0.78 + 0.10 * mix)[..., None]
            + icy * (0.16 * mix + 0.58 * stars + 0.14 * shalo)[..., None]
        ) * ao[..., None]
        color = np.clip(color, 0.0, 1.0)
        rough = np.clip(0.34 + 0.04 * np.abs(med), 0.26, 0.42)
        metal = np.full((n, n), 0.12)
        nstr = 1.2

    elif tile_idx == 9:
        # EYE_HALO: Crystalline pale ice-periwinkle cornea halo framing Astraea's radiant Gaze
        base = _rgb("9ec0ff")
        bright = _rgb("eaf4ff")
        r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2)
        radial = np.clip(1.0 - r * 2.1, 0.0, 1.0)
        color = np.clip(base * (0.82 + 0.18 * radial)[..., None] + bright * (0.42 * radial ** 2)[..., None], 0.0, 1.0)
        height = 0.50 + 0.04 * radial + 0.02 * macro
        ao = np.ones((n, n), dtype=np.float64)
        rough = np.full((n, n), 0.08)
        metal = np.full((n, n), 0.22)
        nstr = 0.8

    elif tile_idx == 10:
        # MANTLE_INNER: Travelling Observatory inner lining — deep cosmos, luminous nebula,
        # golden-silver celestial meridian charts & dense sparkling starfield!
        cosmos = _rgb("191e4a")
        neb_cyan = _rgb("4a74bd")
        neb_vio = _rgb("5c4b9e")
        gold_arc = _rgb("e8cc8e")
        star_w = _rgb("f0f7ff")

        warp = np.sin(2.0 * pi * (u * 110.0 + 0.08 * macro))
        weft = np.sin(2.0 * pi * (v * 110.0 - 0.08 * macro))
        weave = warp * weft
        chart = _constellation_chart(rng, n, num_rings=3, num_stars=28)
        stars, shalo = _starfield(rng, n, count=280, r_min=0.0018, r_max=0.0085, cross_ratio=0.18)

        neb1 = np.clip(0.5 + 0.55 * macro + 0.20 * med, 0.0, 1.0) ** 1.4
        neb2 = np.clip(0.5 - 0.45 * macro + 0.30 * med, 0.0, 1.0) ** 1.6
        sky = (
            cosmos
            + neb_cyan * (0.42 * neb1)[..., None]
            + neb_vio * (0.38 * neb2)[..., None]
        ) * (0.97 + 0.03 * weave)[..., None]
        color = (
            sky * (1.0 - 0.72 * chart)[..., None]
            + gold_arc * (0.85 * chart)[..., None]
            + star_w * (0.95 * stars + 0.32 * shalo)[..., None]
        )
        color = np.clip(color, 0.0, 1.0)
        height = 0.50 + 0.07 * macro + 0.05 * weave + 0.18 * chart + 0.02 * fine
        ao = np.clip(0.94 + 0.05 * macro, 0.84, 1.0)
        rough = np.clip(0.48 - 0.26 * chart - 0.10 * neb1 + 0.04 * np.abs(med), 0.16, 0.62)
        metal = np.clip(0.10 + 0.70 * chart + 0.08 * stars, 0.08, 0.84)
        nstr = 4.0

    else:  # tile_idx == 11
        # LIP_AURA: Serene luminous lavender-periwinkle spectral lips
        lip_base = _rgb("8a95d8")
        lip_hi = _rgb("c8d8fc")
        grain = np.sin(2.0 * pi * (u * 52.0 + 0.2 * macro)) * 0.5 + 0.5 * micro
        height = 0.50 + 0.06 * grain + 0.05 * macro + 0.02 * fine
        ao = np.clip(0.96 + 0.04 * macro, 0.88, 1.0)
        sheen = np.clip(0.5 + 0.4 * macro, 0.0, 1.0)
        color = np.clip((lip_base * (0.94 + 0.08 * sheen)[..., None] + lip_hi * (0.20 * sheen)[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.28 - 0.06 * sheen + 0.04 * np.abs(med), 0.18, 0.40)
        metal = np.full((n, n), 0.10)
        nstr = 1.6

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

    p_alb = OUT_DIR / "v15_albedo.png"
    p_nrm = OUT_DIR / "v15_normal.png"
    p_orm = OUT_DIR / "v15_orm.png"
    _save_atlas(albedos, p_alb)
    _save_atlas(normals, p_nrm)
    _save_atlas(orms, p_orm)
    for p in (p_alb, p_nrm, p_orm):
        print(f"Wrote {p.name}: {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
