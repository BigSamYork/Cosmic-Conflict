"""Generate 2048x1536 photorealistic PBR atlases (Albedo, Normal, ORM) for #09 Captain Theron Vance.

Atlas tile layout (4x3, 512x512 per tile; PNG rows top-to-bottom are [8..11], [4..7], [0..3]):
  0 COAT   - Heavy dark slate-blue expedition wool (felted diagonal twill, subtle dust weathering)
  1 SHELL  - Weathered pale bone-stone aerospace pressure-suit composite (ceramic enamel + micro-scuffs)
  2 TRIM   - Warm sand-khaki expedition canvas binding & webbing tape
  3 SKIN   - Weathered human facial skin (pores, warm capillary mottling, micro-creases)
  4 SIGNAL - Illuminated cyan-ice aerospace telemetry display (subtle micro-scanlines)
  5 IRON   - Brushed dark gunmetal aerospace steel (directional grain, hairline scratches, oil patina)
  6 INK    - Deep warm charcoal-taupe tactical trouser cloth & vulcanized rubber seal
  7 HIDE   - Distressed full-grain dark saddle leather (organic pebble grain, burnished creases)
  8 CANVAS - Weathered pale stone-ivory pressure-suit linen / rope / warm-ivory eye sclera
  9 GLASS  - Deep smoky obsidian-sapphire ballistic visor glass / dark steel-blue iris
 10 ROSE   - Bloodshot crimson capillary & recessed contracture scar tissue
 11 PALE   - Glossy poreless hypertrophic collagen scar ridge & eye catchlight

Run:
  C:\\temp\\Cosmic_Conflict\\.tools\\sunday-render\\Scripts\\python.exe -B paint_v09.py
"""
from math import cos, pi, sin
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


TILE = 512


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_blur(arr, sigma):
    """Seamlessly tileable Gaussian blur via periodic padding."""
    pad = max(4, int(round(sigma * 3.0)) + 2)
    padded = np.pad(arr.astype(np.float32), pad, mode="wrap")
    blurred = cv2.GaussianBlur(padded, (0, 0), sigmaX=sigma, sigmaY=sigma)
    return blurred[pad:-pad, pad:-pad].astype(np.float64)


def _tile_fbm(rng, n, sigmas=(48.0, 20.0, 8.0, 3.0), weights=(0.45, 0.28, 0.17, 0.10)):
    """Seamlessly tileable multi-scale fBm noise normalized to roughly [-1, 1]."""
    acc = np.zeros((n, n), dtype=np.float64)
    for sigma, w in zip(sigmas, weights):
        white = rng.normal(0.0, 1.0, (n, n))
        band = _tile_blur(white, sigma)
        std = float(np.std(band))
        if std > 1e-6:
            band = band / std
        acc += w * band
    std = float(np.std(acc))
    return np.clip(acc / max(std * 1.8, 1e-6), -1.0, 1.0)


def _voronoi_cells(rng, n, count):
    """Tileable organic cell distance field (for pebbled leather & micro-pores)."""
    pts = rng.uniform(0.0, n, (count, 2))
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    d1 = np.full((n, n), 1e9, dtype=np.float32)
    d2 = np.full((n, n), 1e9, dtype=np.float32)
    half = n * 0.5
    for px, py in pts:
        dx = np.abs(x - px)
        dx = np.minimum(dx, n - dx)
        dy = np.abs(y - py)
        dy = np.minimum(dy, n - dy)
        dist = np.sqrt(dx * dx + dy * dy)
        mask1 = dist < d1
        d2 = np.where(mask1, d1, np.minimum(d2, dist))
        d1 = np.where(mask1, dist, d1)
    edge = np.clip((d2 - d1) / (n / np.sqrt(count) * 0.45), 0.0, 1.0)
    dome = np.clip(1.0 - (d1 / (n / np.sqrt(count) * 0.72)) ** 2, 0.0, 1.0)
    return dome.astype(np.float64), edge.astype(np.float64)


def _scratches(rng, n, count, len_range=(0.06, 0.24), width_range=(0.7, 1.6)):
    """Tileable hairline scratch field in [0, 1]."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    field = np.zeros((n, n), dtype=np.float64)
    for _ in range(count):
        su, sv = rng.uniform(0.0, n, 2)
        ang = rng.uniform(-pi, pi)
        ca, sa = cos(ang), sin(ang)
        du = ((x - su + n * 0.5) % n) - n * 0.5
        dv = ((y - sv + n * 0.5) % n) - n * 0.5
        along = du * ca + dv * sa
        across = -du * sa + dv * ca
        length = rng.uniform(n * len_range[0], n * len_range[1])
        width = rng.uniform(width_range[0], width_range[1])
        field += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.35, 1.0)
    return np.clip(field, 0.0, 1.0)


def _height_to_normal_png(height, strength=2.4):
    """Convert top-down PNG heightfield in [0, 1] to OpenGL tangent-space normal RGB in [0, 1]."""
    # +u is right (+axis 1), +v (up in Blender UV) is up (-axis 0)
    dh_du = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dh_dv = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * 0.5 * strength
    nx = -dh_du
    ny = -dh_dv
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5))


def _make_tile(tile_idx, n=TILE):
    rng = np.random.default_rng(9000 + tile_idx * 313 + 7)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_fbm(rng, n, (56.0, 26.0, 11.0), (0.50, 0.32, 0.18))
    med = _tile_fbm(rng, n, (14.0, 6.0, 2.5), (0.45, 0.35, 0.20))
    fine = _tile_blur(rng.normal(0.0, 1.0, (n, n)), 0.9)
    fine = np.clip(fine / max(float(np.std(fine)) * 2.2, 1e-6), -1.0, 1.0)

    height = np.full((n, n), 0.5, dtype=np.float64)
    ao = np.ones((n, n), dtype=np.float64)
    rough = np.full((n, n), 0.72, dtype=np.float64)
    metallic = np.full((n, n), 0.02, dtype=np.float64)
    normal_strength = 2.2

    if tile_idx == 0:
        # COAT: Heavy brushed dark slate-blue expedition wool (#3e4656)
        base = _rgb("3e4656")
        # Fine organic felted twill (high-frequency diagonal fibers + felted slubs, zero blocky grid)
        twill_a = np.sin(2.0 * pi * (u * 128.0 + v * 64.0) + 0.45 * med)
        twill_b = np.sin(2.0 * pi * (u * 64.0 - v * 128.0) + 0.35 * med)
        felted = 0.55 * twill_a + 0.25 * twill_b + 0.55 * fine
        slub = _tile_blur(rng.normal(0.0, 1.0, (n, n)), 1.6)
        slub = np.clip(slub / max(float(np.std(slub)) * 2.0, 1e-6), -1.0, 1.0)
        # Soft broad wool drape undulation & faint weathered dust in folds
        drape = 0.65 * macro + 0.35 * np.sin(2.0 * pi * (u * 2.0 + 0.25 * macro) + 1.2 * v)
        height = 0.50 + 0.055 * felted + 0.04 * slub + 0.14 * drape + 0.05 * med
        ao = np.clip(0.92 + 0.10 * drape + 0.04 * med - 0.06 * np.maximum(0.0, -macro), 0.68, 1.0)
        dust = np.clip(-drape * 0.30 + 0.18 * med - 0.05, 0.0, 0.22)
        tone = 0.96 + 0.07 * drape + 0.035 * med + 0.025 * felted
        color = base * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.055, 0.052, 0.046])
        rough = np.clip(0.86 + 0.05 * med - 0.02 * felted + 0.025 * fine, 0.74, 0.96)
        metallic[:] = 0.01
        normal_strength = 2.6

    elif tile_idx == 1:
        # SHELL: Weathered pale bone-stone aerospace pressure-suit composite (#dcd6c7)
        base = _rgb("dcd6c7")
        scuff = _scratches(rng, n, 44, (0.04, 0.18), (0.65, 1.4))
        speckle = _tile_fbm(rng, n, (4.0, 1.6), (0.55, 0.45))
        grime = np.clip(-macro * 0.42 + 0.28 * med, 0.0, 0.85)
        height = 0.52 + 0.05 * macro + 0.025 * speckle - 0.13 * scuff + 0.015 * fine
        ao = np.clip(0.96 - 0.09 * grime - 0.07 * scuff, 0.74, 1.0)
        tone = 0.98 + 0.045 * macro + 0.02 * speckle - 0.06 * grime
        # Subtle chipped dark-metal undercoat along deepest micro-scratches
        color = base * tone[..., None] * ao[..., None] - scuff[..., None] * np.array([0.11, 0.10, 0.09])
        color += grime[..., None] * np.array([-0.03, -0.032, -0.038])
        rough = np.clip(0.46 + 0.14 * grime - 0.16 * scuff + 0.03 * speckle, 0.22, 0.72)
        metallic = np.clip(0.06 + 0.42 * scuff, 0.04, 0.62)
        normal_strength = 2.0

    elif tile_idx == 2:
        # TRIM: Warm sand-khaki expedition canvas binding & webbing (#b8a684)
        base = _rgb("b8a684")
        # Tight woven duck-canvas / herringbone webbing
        herring = np.sin(2.0 * pi * (u * 96.0 + np.abs(((v * 16.0) % 1.0) - 0.5) * 16.0))
        weft = np.sin(2.0 * pi * v * 112.0 + 0.25 * med)
        weave = 0.55 * herring + 0.45 * weft
        height = 0.50 + 0.08 * weave + 0.09 * macro + 0.04 * med + 0.02 * fine
        ao = np.clip(0.93 + 0.07 * macro + 0.04 * weave, 0.72, 1.0)
        tone = 0.96 + 0.07 * macro + 0.045 * weave + 0.025 * med
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.84 + 0.06 * med - 0.03 * weave + 0.02 * fine, 0.70, 0.95)
        metallic[:] = 0.02
        normal_strength = 2.4

    elif tile_idx == 3:
        # SKIN: Weathered human facial skin (#b97e61) - pores, subtle warmth, realistic specular
        base = _rgb("b97e61")
        pores = _tile_fbm(rng, n, (5.5, 2.2, 1.0), (0.35, 0.40, 0.25))
        mottle = _tile_fbm(rng, n, (36.0, 14.0, 6.0), (0.50, 0.32, 0.18))
        micro_lines = np.sin(2.0 * pi * (u * 26.0 + v * 18.0 + 0.6 * mottle)) * 0.25
        height = 0.50 + 0.06 * pores + 0.045 * mottle + 0.02 * micro_lines + 0.015 * fine
        ao = np.clip(0.96 + 0.045 * mottle + 0.02 * pores, 0.84, 1.0)
        ruddy = np.clip(0.5 + 0.45 * mottle + 0.15 * med, 0.0, 1.0)
        tone = 0.97 + 0.055 * mottle + 0.02 * pores
        color = base * tone[..., None] * ao[..., None] + (ruddy - 0.5)[..., None] * np.array([0.055, -0.012, -0.018])
        rough = np.clip(0.52 + 0.07 * pores + 0.04 * mottle, 0.38, 0.68)
        metallic[:] = 0.0
        normal_strength = 1.4

    elif tile_idx == 4:
        # SIGNAL: Illuminated cyan-ice aerospace telemetry display (#6be8f8)
        base = _rgb("6be8f8")
        scan = 0.5 + 0.5 * np.sin(2.0 * pi * v * 64.0)
        grid = 0.5 + 0.5 * np.sin(2.0 * pi * u * 32.0)
        tone = 0.94 + 0.05 * scan + 0.03 * grid + 0.02 * med
        color = base * tone[..., None]
        height = 0.50 + 0.015 * scan
        ao[:] = 1.0
        rough[:] = 0.14
        metallic[:] = 0.05
        normal_strength = 0.4

    elif tile_idx == 5:
        # IRON: Brushed dark gunmetal aerospace steel (#5b6269)
        base = _rgb("5b6269")
        # Fine anisotropic horizontal brush lines + crisp random scratches
        brush_rows = _tile_blur(rng.normal(0.0, 1.0, (n, 8)), 0.7)
        brush = cv2.resize(brush_rows.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC).astype(np.float64)
        brush = np.clip(brush / max(float(np.std(brush)) * 2.0, 1e-6), -1.0, 1.0)
        scuff = _scratches(rng, n, 60, (0.06, 0.28), (0.6, 1.3))
        oil = np.clip(-macro * 0.45 + 0.25 * med, 0.0, 0.9)
        height = 0.52 + 0.05 * macro + 0.04 * brush - 0.16 * scuff + 0.015 * fine
        ao = np.clip(0.95 - 0.14 * oil - 0.08 * scuff, 0.68, 1.0)
        tone = 0.96 + 0.07 * macro + 0.04 * brush + 0.16 * scuff - 0.06 * oil
        color = base * tone[..., None] * ao[..., None] + scuff[..., None] * 0.08
        rough = np.clip(0.34 + 0.15 * oil - 0.12 * scuff + 0.03 * brush, 0.16, 0.60)
        metallic = np.clip(0.84 - 0.16 * oil + 0.10 * scuff, 0.54, 0.96)
        normal_strength = 2.4

    elif tile_idx == 6:
        # INK: Deep warm charcoal-taupe expedition trousers & vulcanized seal (#322e2a)
        base = _rgb("322e2a")
        # Fine tactical ripstop/ribbed cloth with subtle dust
        rip_u = np.exp(-((np.sin(pi * u * 32.0)) / 0.12) ** 2)
        rip_v = np.exp(-((np.sin(pi * v * 32.0)) / 0.12) ** 2)
        rip = np.maximum(rip_u, rip_v) * 0.35
        weave = np.sin(2.0 * pi * u * 110.0) * np.cos(2.0 * pi * v * 110.0) * 0.25
        height = 0.50 + 0.06 * rip + 0.04 * weave + 0.10 * macro + 0.04 * med + 0.02 * fine
        ao = np.clip(0.92 + 0.08 * macro + 0.04 * rip, 0.70, 1.0)
        dust = np.clip(-macro * 0.25 + 0.15 * med, 0.0, 0.16)
        tone = 0.96 + 0.07 * macro + 0.035 * med + 0.03 * rip
        color = base * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.05, 0.045, 0.038])
        rough = np.clip(0.76 + 0.07 * med - 0.03 * rip + 0.02 * fine, 0.60, 0.90)
        metallic[:] = 0.03
        normal_strength = 2.2

    elif tile_idx == 7:
        # HIDE: Distressed full-grain dark saddle leather (#583e2d)
        base = _rgb("583e2d")
        dome, edge = _voronoi_cells(rng, n, 420)
        crease_a = np.exp(-((np.sin(2.0 * pi * (u * 2.0 + v * 3.0 + 0.38 * macro))) / 0.16) ** 2)
        crease_b = np.exp(-((np.sin(2.0 * pi * (u * 4.0 - v * 2.0 + 0.32 * med))) / 0.18) ** 2)
        crease = np.clip(0.75 * crease_a + 0.45 * crease_b, 0.0, 1.0)
        scuff = _scratches(rng, n, 26, (0.04, 0.15), (0.8, 1.8))
        height = 0.52 + 0.15 * dome * edge - 0.20 * crease + 0.10 * macro - 0.08 * scuff + 0.02 * fine
        ao = np.clip(0.92 + 0.08 * dome - 0.24 * crease, 0.56, 1.0)
        burnish = np.clip(macro * 0.40 + 0.20 - 0.25 * crease, 0.0, 0.35)
        tone = 0.95 + 0.09 * macro + 0.06 * dome - 0.14 * crease + 0.08 * scuff
        color = base * tone[..., None] * ao[..., None] + burnish[..., None] * np.array([0.075, 0.045, 0.022])
        color += scuff[..., None] * np.array([0.08, 0.055, 0.032])
        rough = np.clip(0.58 - 0.15 * burnish + 0.16 * crease + 0.05 * scuff, 0.34, 0.86)
        metallic[:] = 0.02
        normal_strength = 3.1

    elif tile_idx == 8:
        # CANVAS: Weathered pale stone-ivory pressure-suit cloth & warm-ivory sclera (#e0dad0)
        base = _rgb("e0dad0")
        # Fine low-contrast linen/canvas weave so it reads clean as tunic/rope AND eye sclera
        linen = np.sin(2.0 * pi * u * 120.0 + 0.2 * med) * 0.35 + np.sin(2.0 * pi * v * 120.0 - 0.2 * med) * 0.35
        height = 0.50 + 0.035 * linen + 0.05 * macro + 0.02 * med + 0.01 * fine
        ao = np.clip(0.96 + 0.04 * macro, 0.84, 1.0)
        tone = 0.985 + 0.035 * macro + 0.015 * linen + 0.012 * med
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.66 + 0.06 * med - 0.02 * linen, 0.50, 0.82)
        metallic[:] = 0.01
        normal_strength = 1.1

    elif tile_idx == 9:
        # GLASS: Deep smoky obsidian-sapphire ballistic visor glass & haunted steel-blue iris (#152638)
        base = _rgb("152638")
        # Subtle vertical/radial optical coating sheen
        coat = 0.5 + 0.5 * np.sin(2.0 * pi * (u * 1.0 + v * 0.5 + 0.12 * macro))
        height = 0.50 + 0.008 * macro + 0.004 * fine
        ao[:] = 1.0
        color = base * (0.94 + 0.10 * coat + 0.04 * macro)[..., None] + coat[..., None] * np.array([0.012, 0.024, 0.036])
        rough = np.clip(0.065 + 0.02 * np.abs(macro) + 0.01 * np.abs(med), 0.045, 0.11)
        metallic[:] = 0.24
        normal_strength = 0.25

    elif tile_idx == 10:
        # ROSE: Bloodshot crimson capillary & recessed contracture scar tissue (#9c3737)
        base = _rgb("9c3737")
        vein = _tile_fbm(rng, n, (16.0, 6.0, 2.0), (0.40, 0.35, 0.25))
        height = 0.50 + 0.05 * vein + 0.03 * macro
        ao = np.clip(0.94 + 0.06 * macro, 0.78, 1.0)
        tone = 0.96 + 0.08 * vein + 0.04 * macro
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.38 + 0.06 * np.abs(vein), 0.26, 0.52)
        metallic[:] = 0.0
        normal_strength = 1.2

    else:
        # PALE (tile 11): Healed hypertrophic collagen scar tissue & subtle eye catchlight (#d9b49c)
        base = _rgb("d9b49c")
        stretch = np.sin(2.0 * pi * (u * 14.0 + 0.35 * macro)) * 0.22 + 0.45 * macro
        height = 0.50 + 0.03 * stretch + 0.012 * med
        ao = np.clip(0.97 + 0.03 * macro, 0.88, 1.0)
        tone = 0.98 + 0.035 * stretch + 0.015 * med
        color = base * tone[..., None] * ao[..., None]
        rough = np.clip(0.42 + 0.05 * np.abs(med), 0.32, 0.54)
        metallic[:] = 0.0
        normal_strength = 0.75

    albedo = np.clip(color, 0.0, 1.0)
    orm = np.clip(np.dstack((ao, rough, metallic)), 0.0, 1.0)
    normal = np.clip(_height_to_normal_png(height, normal_strength), 0.0, 1.0)
    return albedo, orm, normal


def _save_rgb(arr, path):
    img = Image.fromarray(np.clip(arr * 255.0 + 0.5, 0.0, 255.0).astype(np.uint8), mode="RGB")
    img.save(path, format="PNG", optimize=True)


def build(out_dir=None):
    if out_dir is None:
        out_dir = Path(__file__).resolve().parent / "textures"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    albedo_tiles, orm_tiles, normal_tiles = [], [], []
    for idx in range(12):
        a, o, nm = _make_tile(idx, TILE)
        albedo_tiles.append(a)
        orm_tiles.append(o)
        normal_tiles.append(nm)

    # Top-down PNG row order matches glTF UV flip: top row = 8..11, mid = 4..7, bottom = 0..3
    albedo = np.vstack([np.hstack(albedo_tiles[i:i + 4]) for i in (8, 4, 0)])
    orm = np.vstack([np.hstack(orm_tiles[i:i + 4]) for i in (8, 4, 0)])
    normal = np.vstack([np.hstack(normal_tiles[i:i + 4]) for i in (8, 4, 0)])

    _save_rgb(albedo, out_dir / "v09_albedo.png")
    _save_rgb(orm, out_dir / "v09_orm.png")
    _save_rgb(normal, out_dir / "v09_normal.png")
    print(f"V09_PBR_BUILT {albedo.shape[1]}x{albedo.shape[0]} -> {out_dir}")


if __name__ == "__main__":
    build()
