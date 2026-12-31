"""Reproducible high-resolution (2048x1536, 512px/tile) photorealistic organic PBR painter
for #11 Lyra Solis ("The Phosphor-Bred Wanderer").

Generates:
  textures/v11_albedo.png  — Iridescent teal-azure phosphor skin with veins/pores/speckles,
                             gossamer silver-lavender silk cloth, pearlescent striated fins,
                             opal-aqua eyes, and deep sea-violet cloth lining.
  textures/v11_normal.png  — OpenGL tangent-space micro-relief normal map (pores, veins,
                             silk weave, drape micro-folds, radial fin striations).
  textures/v11_orm.png     — Ambient Occlusion (R), Roughness (G), Metallic (B).

Atlas layout matches build_voyager_local.py / voyager_pbr.py exactly:
  Blender row 0 (tiles 0..3)  -> bottom third of PNG
  Blender row 1 (tiles 4..7)  -> middle third of PNG
  Blender row 2 (tiles 8..11) -> top third of PNG
"""
from math import pi, sin, cos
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
        amp *= 0.56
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


def _voronoi_veins(rng, n, num_pts=28, warp_u=None, warp_v=None, sharpness=0.055):
    """Tileable organic branching vein network from periodic Voronoi ridge distances."""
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
    halo = np.exp(-((edge / (sharpness * 3.2)) ** 2))
    return ridge, halo, d1


def _phosphor_spots(rng, n, count=65, r_min=0.008, r_max=0.026):
    """Tileable soft bioluminescent phosphor pores/droplets like Lyra's concept art."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    core = np.zeros((n, n), dtype=np.float64)
    glow = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        px, py = rng.uniform(0.0, 1.0, 2)
        rad = rng.uniform(r_min, r_max)
        strength = rng.uniform(0.45, 1.0)
        dx = np.abs(x - px)
        dx = np.minimum(dx, 1.0 - dx)
        dy = np.abs(y - py)
        dy = np.minimum(dy, 1.0 - dy)
        r2 = (dx * dx + dy * dy) / (rad * rad)
        core = np.maximum(core, strength * np.exp(-r2 * 1.6))
        glow += strength * 0.45 * np.exp(-r2 * 0.28)
    return np.clip(core, 0.0, 1.0), np.clip(glow, 0.0, 1.0)


def _height_to_normal(height, strength=2.2):
    """Convert bottom-to-top heightfield in [0,1] to OpenGL tangent-space normal map."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_tile(tile_idx, n=TILE):
    rng = np.random.default_rng(11007 + tile_idx * 313)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 7), 4)
    med = _tile_noise(rng, n, (8, 15, 26), 4)
    fine = _smooth_box(rng.normal(0.0, 1.0, (n, n)), 1)
    pores = _tile_noise(rng, n, (30, 56, 84), 3)

    if tile_idx == 0:
        # DRAPE: Iridescent silver-lavender / pale sea-mist gossamer silk cloth
        base = _rgb("bfcbe6")
        irid_cyan = _rgb("c2eef8")
        irid_lav = _rgb("aba6e0")
        warp = np.sin(2.0 * pi * (u * 116.0 + 0.14 * macro))
        weft = np.sin(2.0 * pi * (v * 116.0 - 0.12 * macro))
        twill = 0.5 * (np.sin(2.0 * pi * (u * 72.0 + v * 22.0)) + np.sin(2.0 * pi * (v * 72.0 - u * 22.0)))
        pleat = 0.55 * macro + 0.30 * med + 0.15 * np.sin(2.0 * pi * (u * 4.0 + 0.35 * macro))
        micro_fold = np.sin(2.0 * pi * (u * 14.0 + 0.45 * med) + 0.7 * v)
        weave = 0.55 * warp * weft + 0.45 * twill
        height = 0.5 + 0.14 * pleat + 0.08 * micro_fold + 0.09 * weave + 0.03 * fine
        ao = np.clip(0.94 + 0.04 * pleat + 0.02 * micro_fold + 0.02 * weave, 0.82, 1.0)
        sheen = np.clip(0.5 + 0.32 * macro + 0.14 * med, 0.0, 1.0)
        c_mix = (
            base * (1.0 - 0.20 * sheen)[..., None]
            + irid_cyan * (0.14 * sheen)[..., None]
            + irid_lav * (0.12 * (1.0 - sheen))[..., None]
        )
        color = np.clip(c_mix * (0.98 + 0.03 * weave + 0.015 * micro_fold)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.64 - 0.10 * sheen + 0.05 * med - 0.03 * weave, 0.46, 0.80)
        metal = np.full((n, n), 0.06)
        nstr = 5.0

    elif tile_idx == 1:
        # FIN_MEMBRANE: Pearlescent organic fin membrane with smooth flowing radial striations
        base = _rgb("7be0eb")
        rib_col = _rgb("c2faff")
        web_col = _rgb("7388d0")
        rays_major = np.sin(2.0 * pi * (u * 14.0 + 0.09 * macro))
        rays_fine = np.sin(2.0 * pi * (u * 44.0 + 0.16 * med + 0.08 * np.sin(2.0 * pi * v * 2.0)))
        sub_vein, _, _ = _voronoi_veins(rng, n, num_pts=20, warp_u=0.04 * macro, warp_v=0.06 * med, sharpness=0.038)
        rib_crest = np.clip(0.5 + 0.5 * rays_major, 0.0, 1.0) ** 2.4
        tip_grad = np.clip(0.2 + 0.8 * v, 0.0, 1.0)
        height = 0.48 + 0.24 * rays_major + 0.12 * rays_fine + 0.06 * sub_vein + 0.04 * pores
        ao = np.clip(0.89 + 0.09 * rays_major + 0.04 * rays_fine, 0.74, 1.0)
        c_mix = (
            web_col * (0.30 * (1.0 - rib_crest) * (1.0 - 0.5 * tip_grad))[..., None]
            + base * (0.68 + 0.14 * (1.0 - rib_crest))[..., None]
            + rib_col * (0.28 * rib_crest + 0.10 * sub_vein + 0.16 * tip_grad)[..., None]
        )
        color = np.clip(c_mix * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.24 - 0.08 * rib_crest + 0.05 * med + 0.03 * pores, 0.12, 0.38)
        metal = np.clip(0.08 + 0.08 * rib_crest, 0.04, 0.22)
        nstr = 5.4

    elif tile_idx == 2:
        # TRIM_SILK: Iridescent lavender-cyan woven corded trim & sash edge
        base = _rgb("a19ee6")
        hi = _rgb("bef2fb")
        cord = np.sin(2.0 * pi * (u * 48.0 + v * 24.0))
        braid = np.sin(2.0 * pi * (u * 48.0 - v * 24.0))
        herring = 0.55 * cord + 0.45 * braid
        height = 0.5 + 0.18 * herring + 0.08 * macro + 0.03 * fine
        ao = np.clip(0.92 + 0.07 * herring, 0.78, 1.0)
        spark = np.clip(0.5 + 0.5 * herring, 0.0, 1.0) ** 2.4
        color = np.clip((base * (0.95 + 0.06 * macro)[..., None] + hi * (0.18 * spark)[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.40 - 0.10 * spark + 0.05 * med, 0.24, 0.56)
        metal = np.clip(0.16 + 0.10 * spark, 0.10, 0.30)
        nstr = 4.8

    elif tile_idx == 3:
        # SKIN: Iridescent teal-azure phosphor-bred organic tissue with translucent vein network,
        # soft pores, subtle lavender subsurface shading, and delicate bioluminescent speckles!
        teal = _rgb("5ecadc")
        aqua_hi = _rgb("a6f6fc")
        periwinkle = _rgb("7086c9")
        deep_azure = _rgb("47a2c4")

        warp_u = 0.055 * macro + 0.020 * med
        warp_v = 0.055 * _tile_noise(rng, n, (2, 4, 7), 3) + 0.020 * med
        vein1, halo1, _ = _voronoi_veins(rng, n, num_pts=24, warp_u=warp_u, warp_v=warp_v, sharpness=0.036)
        vein2, _, _ = _voronoi_veins(rng, n, num_pts=58, warp_u=-warp_u * 0.7, warp_v=warp_v * 0.7, sharpness=0.024)
        spots_core, spots_glow = _phosphor_spots(rng, n, count=52, r_min=0.007, r_max=0.019)

        sub_shift = np.clip(0.5 + 0.50 * macro, 0.0, 1.0)
        base_skin = (
            teal * (0.68 + 0.18 * sub_shift)[..., None]
            + periwinkle * (0.26 * (1.0 - sub_shift))[..., None]
            + deep_azure * (0.10 * np.clip(-med, 0.0, 1.0))[..., None]
        )
        # Subtle translucent subsurface veins + luminous phosphor droplets
        vein_glow = np.clip(0.42 * vein1 + 0.22 * vein2 + 0.16 * halo1, 0.0, 1.0)
        color = (
            base_skin * (0.97 + 0.03 * pores)[..., None]
            + aqua_hi * (0.14 * vein_glow + 0.28 * spots_core + 0.11 * spots_glow)[..., None]
        )
        height = (
            0.50
            + 0.08 * macro
            + 0.10 * vein1 + 0.05 * vein2
            + 0.07 * spots_core
            + 0.085 * pores
            + 0.024 * fine
        )
        ao = np.clip(0.94 + 0.05 * macro - 0.04 * np.clip(-pores, 0.0, 1.0), 0.82, 1.0)
        color = np.clip(color * ao[..., None], 0.0, 1.0)
        # Velvety dewy translucent organic skin (no harsh plastic specular hotspots!)
        rough = np.clip(0.46 - 0.09 * vein_glow - 0.12 * spots_core + 0.06 * pores + 0.04 * med, 0.28, 0.60)
        metal = np.clip(0.03 + 0.04 * spots_core + 0.02 * vein1, 0.01, 0.10)
        nstr = 4.4

    elif tile_idx == 4:
        # PHOSPHOR: Emissive bioluminescent solar-stored cyan-white core
        base = _rgb("9cfcff")
        core = _rgb("dcffff")
        shimmer = np.clip(0.5 + 0.35 * med + 0.20 * macro, 0.0, 1.0)
        color = np.clip(base * (0.85 + 0.15 * shimmer)[..., None] + core * (0.25 * shimmer)[..., None], 0.0, 1.0)
        height = 0.5 + 0.04 * med
        ao = np.ones((n, n))
        rough = np.full((n, n), 0.16)
        metal = np.full((n, n), 0.04)
        nstr = 0.8

    elif tile_idx == 5:
        # VEIL_SILK: Ethereal gossamer iridescent aqua-lavender sea-silk (smooth moire, zero stripes)
        aqua = _rgb("93cce4")
        orchid = _rgb("a9a2e2")
        mist = _rgb("d2f4fc")
        moire = np.clip(0.5 + 0.42 * macro + 0.16 * med, 0.0, 1.0)
        gossamer = np.sin(2.0 * pi * u * 136.0) * np.cos(2.0 * pi * v * 136.0)
        twill = 0.5 * (np.sin(2.0 * pi * (u * 78.0 + v * 26.0)) + np.sin(2.0 * pi * (v * 78.0 - u * 26.0)))
        micro_wave = 0.55 * macro + 0.35 * med + 0.10 * np.sin(2.0 * pi * (u * 4.0 + 0.5 * macro))
        height = 0.5 + 0.12 * micro_wave + 0.09 * gossamer + 0.06 * twill + 0.025 * fine
        ao = np.clip(0.94 + 0.05 * macro + 0.02 * gossamer, 0.84, 1.0)
        c_mix = (
            aqua * (0.60 + 0.20 * moire)[..., None]
            + orchid * (0.34 * (1.0 - moire))[..., None]
            + mist * (0.14 * moire + 0.04 * np.clip(twill, 0.0, 1.0))[..., None]
        )
        color = np.clip(c_mix * (0.98 + 0.025 * gossamer)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.52 - 0.10 * moire + 0.05 * med - 0.03 * gossamer, 0.34, 0.68)
        metal = np.clip(0.10 + 0.06 * moire, 0.05, 0.18)
        nstr = 4.6

    elif tile_idx == 6:
        # SKIN_SHADOW: Soft deep periwinkle-indigo subsurface tissue (recesses, lash-line, shadow folds)
        base = _rgb("4c639e")
        teal = _rgb("4692b4")
        vein, _, _ = _voronoi_veins(rng, n, num_pts=24, warp_u=0.04 * macro, warp_v=0.04 * med, sharpness=0.042)
        height = 0.5 + 0.07 * macro + 0.07 * vein + 0.06 * pores
        ao = np.clip(0.90 + 0.07 * macro, 0.76, 1.0)
        color = np.clip((base * 0.80 + teal * (0.20 + 0.10 * vein)[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.38 - 0.05 * vein + 0.06 * pores, 0.24, 0.54)
        metal = np.full((n, n), 0.03)
        nstr = 3.4

    elif tile_idx == 7:
        # WAIST_BAND: Sculpted layered sea-silver silk sash binding (subtle woven folds, not harsh stripes)
        base = _rgb("8d9ec8")
        hi = _rgb("beddf2")
        band = np.sin(2.0 * pi * (v * 9.0 + 0.22 * macro))
        weave = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0)
        height = 0.5 + 0.18 * band + 0.09 * weave + 0.03 * fine
        ao = np.clip(0.92 + 0.07 * band, 0.78, 1.0)
        color = np.clip((base * (0.96 + 0.04 * band + 0.03 * macro)[..., None] + hi * (0.10 * np.clip(band, 0.0, 1.0))[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.48 - 0.08 * np.clip(band, 0.0, 1.0) + 0.05 * med, 0.34, 0.64)
        metal = np.full((n, n), 0.12)
        nstr = 4.6

    elif tile_idx == 8:
        # SKIN_GLOW: Luminous pale aquamarine subsurface highlight tissue (sternum, brow/cheek, fin roots)
        base = _rgb("90eef6")
        white_aqua = _rgb("d4fbff")
        teal = _rgb("63cade")
        vein, halo, _ = _voronoi_veins(rng, n, num_pts=26, warp_u=0.045 * macro, warp_v=0.045 * med, sharpness=0.040)
        spots_core, _ = _phosphor_spots(rng, n, count=38, r_min=0.007, r_max=0.017)
        height = 0.5 + 0.08 * vein + 0.06 * spots_core + 0.055 * pores
        ao = np.clip(0.96 + 0.03 * macro, 0.88, 1.0)
        color = np.clip(
            (base * 0.80 + teal * (0.16 * (1.0 - halo))[..., None]
             + white_aqua * (0.18 * vein + 0.22 * spots_core)[..., None]) * ao[..., None],
            0.0, 1.0
        )
        rough = np.clip(0.34 - 0.06 * vein - 0.06 * spots_core + 0.04 * pores, 0.22, 0.46)
        metal = np.full((n, n), 0.04)
        nstr = 3.2

    elif tile_idx == 9:
        # EYE_OPAL: Translucent opal-aqua cornea / soft radial iris
        outer = _rgb("5ea8cc")
        mid = _rgb("9cecf6")
        core = _rgb("e6ffff")
        r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2.0
        ang = np.arctan2(v - 0.5, u - 0.5)
        iris_rays = 0.5 + 0.5 * np.sin(ang * 28.0 + 2.5 * macro)
        t = np.clip(r, 0.0, 1.0)
        color = (
            core * (np.clip(1.0 - t * 1.4, 0.0, 1.0))[..., None]
            + mid * (np.clip(1.2 - np.abs(t - 0.45) * 2.0, 0.0, 1.0))[..., None]
            + outer * (np.clip(t * 1.1 - 0.25, 0.0, 1.0) * (0.85 + 0.15 * iris_rays))[..., None]
        )
        color = np.clip(color, 0.0, 1.0)
        height = 0.5 + 0.02 * iris_rays
        ao = np.ones((n, n))
        rough = np.full((n, n), 0.10)
        metal = np.full((n, n), 0.08)
        nstr = 0.6

    elif tile_idx == 10:
        # DRAPE_LINING: Cool deep sea-lavender reverse silk for inside of Veil & Flap0/1
        base = _rgb("5c6b9c")
        shift = _rgb("728abe")
        weave = np.sin(2.0 * pi * u * 96.0) * np.cos(2.0 * pi * v * 96.0)
        fold = np.sin(2.0 * pi * (u * 5.0 + 0.28 * macro))
        height = 0.5 + 0.14 * fold + 0.08 * weave + 0.025 * fine
        ao = np.clip(0.90 + 0.07 * fold, 0.76, 1.0)
        color = np.clip((base * 0.80 + shift * (0.20 + 0.06 * macro + 0.03 * fold)[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.70 + 0.06 * med - 0.03 * weave, 0.54, 0.84)
        metal = np.full((n, n), 0.05)
        nstr = 4.2

    else:
        # Tile 11 — LIP_TISSUE: Soft pearlescent periwinkle-azure organic lips & responsive eyelids
        base = _rgb("6b99c9")
        hi = _rgb("9cdaf0")
        lines = np.sin(2.0 * pi * (u * 30.0 + 0.45 * macro)) * 0.45 + np.sin(2.0 * pi * v * 6.0) * 0.20
        height = 0.5 + 0.08 * lines + 0.06 * pores
        ao = np.clip(0.94 + 0.04 * macro, 0.84, 1.0)
        color = np.clip((base * 0.88 + hi * (0.14 + 0.03 * macro + 0.025 * lines)[..., None]) * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.30 - 0.04 * lines + 0.04 * pores, 0.18, 0.42)
        metal = np.full((n, n), 0.05)
        nstr = 3.0

    orm = np.dstack((np.clip(ao, 0.0, 1.0), np.clip(rough, 0.0, 1.0), np.clip(metal, 0.0, 1.0)))
    normal = _height_to_normal(height, nstr)
    return color, orm, normal


def _save_atlas(tiles, path):
    """Stack 12 tiles in Blender bottom-to-top order, then flip Y for PNG top-to-bottom."""
    arr = np.vstack([np.hstack(tiles[j:j + 4]) for j in (0, 4, 8)])
    rgb = np.clip(arr[::-1] * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8)
    Image.fromarray(rgb, mode="RGB").save(path, format="PNG", optimize=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a_tiles, o_tiles, n_tiles = [], [], []
    for t in range(12):
        a, o, n = _make_tile(t, TILE)
        a_tiles.append(a)
        o_tiles.append(o)
        n_tiles.append(n)
    _save_atlas(a_tiles, OUT_DIR / "v11_albedo.png")
    _save_atlas(o_tiles, OUT_DIR / "v11_orm.png")
    _save_atlas(n_tiles, OUT_DIR / "v11_normal.png")
    print(f"Wrote {OUT_DIR / 'v11_albedo.png'}, v11_orm.png, v11_normal.png ({TILE*4}x{TILE*3})")


if __name__ == "__main__":
    main()
