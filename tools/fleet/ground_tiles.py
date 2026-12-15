"""Bake seamless 1K terrain swatches in Blender. All coordinates wrap at the tile edges."""

import bpy
import numpy as np

from tile_fields import cells, lattice, mix, smooth


def _reed_litter(rng, shape):
    """Short broken stems. Wrap each fibre before depositing its tapered tip."""
    h, w = shape
    result = np.zeros(shape, np.float32)
    for _ in range(1750):
        n = rng.integers(6, 45)
        t = np.linspace(-0.5, 0.5, n)
        bend = rng.uniform(-0.41, 0.41)
        phi = rng.normal(-0.6, 0.72)
        direction = np.array([np.cos(phi), np.sin(phi)])
        normal = np.array([-direction[1], direction[0]])
        position = rng.random(2) * (w, h)
        p = position + n * (t[:, None] * direction + (bend * t**2)[:, None] * normal)
        x, y = np.rint(p).astype(np.int32).T
        result[y % h, x % w] = rng.uniform(0.5, 1.0) * (1 - 3.6 * t * t)
    return result


def _land(sector, x, y, broad, grain, grit, flecks):
    # Independent streams keep subset bakes identical to a full export.
    seed = {"ignis": 731, "cryo": 371, "vespera": 525, "xylo": 705, "kharon": 307}
    rng = np.random.default_rng(seed[sector])
    scatter = lattice(rng, x, y, 9, 8)
    s = x + 0.045 * broad + 0.006 * grain + 0.0012 * grit
    t = y + 0.028 * scatter - 0.009 * grain
    bed = lattice(rng, s, t, 5, 7)
    rock = lattice(rng, s, t, 44, 40)
    if sector == "ignis":
        # Dense clinker lies between patches of iron-stained cinders.
        radius, joint, iron = cells(rng, s, t, 82, 94)
        fines = 0.63 * rock + 0.31 * grit + 0.24 * flecks
        weather = smooth(-0.24, 0.71, 0.62 * bed + 0.24 * grain + 0.48 * (iron - 0.5))
        cinders = smooth(0.02, 0.23, joint) * (1 - smooth(0.30, 0.69, radius))
        pits = smooth(0.34, 0.83, -grit + 0.29 * flecks - 0.26 * grain)
        h = 0.44 + 0.18 * bed + 0.20 * fines + 0.24 * cinders - 0.26 * pits
        tint = weather[..., None] * (26, 5, -7)
    elif sector == "cryo":
        # Compression fractures veil the dark interior. Shear along an
        # oblique axis to leave elongated plates and cloudy inclusions.
        radius, edge, region = cells(rng, s, t + s, 6, 12)
        milky = smooth(-0.39, 0.54, 0.65 * bed + 0.35 * scatter + 0.21 * rock)
        fissure = np.exp(-edge * 29.0) * (0.36 + 0.64 * milky)
        sealed = np.exp(-((edge - 0.044) * 53.0) ** 2) * (1.0 - milky)
        brine = smooth(0.23, 0.86, -bed + 0.32 * grain + 0.22 * radius)
        h = (0.31 + 0.31 * milky + 0.24 * region + 0.09 * rock + 0.058 * grit
             + 0.064 * flecks - 0.28 * fissure + 0.42 * sealed - 0.18 * brine)
        tint = brine[..., None] * (-12, 7, 6) + sealed[..., None] * (25, 11, 4)
    elif sector == "vespera":
        # Coarse chips sit proud of old aggregate. A resurfaced section
        # has broken local edges, sealed saw cuts and much less texture.
        radius, edge, basalt = cells(rng, x, y, 208, 224)
        chip = smooth(0.025, 0.38, edge) * (1 - smooth(0.16, 0.59, radius))
        gravel = (basalt - 0.39) * chip
        repair = smooth(0.11, 0.24, 0.74 * bed + 0.20 * rock + 0.23 * grain + 0.085 * grit)
        cut = np.abs((x * 2 + grain * 0.002 + 0.26) % 1 - 0.5)
        join = (1 - smooth(0.003, 0.009, cut)) * smooth(-0.46, 0.25, bed + scatter)
        old = 0.56 + 0.096 * grain + 0.14 * grit + 0.19 * flecks + 0.62 * gravel
        tar = 0.27 + 0.08 * scatter + 0.069 * grit + 0.14 * gravel
        h = mix(old, tar, repair) - 0.31 * join
        tint = (rock + 0.38 * scatter + gravel)[..., None] * (9, 4, -6)
    elif sector == "xylo":
        # Peat, yellow moss and clay have distinct pigments. Fallen reed
        # fragments collect along the wettest edge of a moss colony.
        fibre = _reed_litter(rng, x.shape)
        moss = smooth(-0.32, 0.41, 0.53 * bed + 0.32 * grain + 0.23 * rock + 0.19 * grit)
        silt = smooth(-0.33, 0.49, scatter - 0.32 * bed + 0.23 * grain)
        clods = (0.63 * rock + 0.44 * grit + 0.39 * flecks)
        h = 0.24 + 0.39 * moss + 0.17 * clods + 0.14 * scatter + 0.14 * grit
        tint = ((1 - moss) * silt)[..., None] * (40, 4, -4)
        tint += fibre[..., None] * (67, 49, 14) * (1 - 0.52 * moss[..., None])
    else:  # Kharon
        # Cross bedding marks older dunes under a fine, more uniform cover.
        strata = lattice(rng, s, t - s, 4, 16)
        sediment = 0.55 * bed + 0.28 * strata + 0.17 * rock
        iron = smooth(-0.14, 0.52, sediment + 0.28 * grain + 0.10 * grit)
        quartz = smooth(0.59, 0.91, flecks + 0.26 * grit)
        gravel = smooth(0.46, 0.90, -flecks + 0.23 * rock)
        h = (0.59 + 0.11 * strata - 0.14 * sediment + 0.061 * grit + 0.058 * flecks
             + 0.29 * quartz - (0.16 + 0.15 * iron) * gravel)
        tint = iron[..., None] * (6, -10, -11) + quartz[..., None] * (10, 16, 32)
    return h, tint


def bake_tiles(output, sectors=None):
    size = 1024
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / size
    rng = np.random.default_rng(39719)

    def noise(freq):
        table = rng.uniform(-1, 1, (freq, freq)).astype(np.float32)
        u, v = x * freq, y * freq
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        return ((1 - a) * table[j, i] + a * table[j, (i + 1) % freq]) * (1 - b) + (
            (1 - a) * table[(j + 1) % freq, i]
            + a * table[(j + 1) % freq, (i + 1) % freq]
        ) * b

    broad, grain, grit, flecks = noise(5), noise(26), noise(124), noise(390)
    micro = 0.50 * grain + 0.32 * grit + 0.18 * flecks

    for sector, low, high in [
        ("ignis", (34, 32, 35), (116, 102, 105)),
        ("cryo", (48, 92, 115), (211, 232, 239)),
        ("vespera", (25, 27, 32), (103, 108, 117)),
        ("xylo", (34, 36, 31), (119, 133, 77)),
        ("kharon", (122, 84, 60), (215, 170, 107)),
        ("thalassa", (28, 59, 68), (181, 191, 151)),
    ]:
        if sectors is not None and sector not in sectors:
            continue
        if sector != "thalassa":
            h, tint = _land(sector, x, y, broad, grain, grit, flecks)
        else:
            tint = 0.0
            # Pockets of shell grit and pale carbonate beneath mobile silt.
            # The water shader displaces the view through the surface.
            s = np.rint((x + 0.083 * broad - 0.023 * grain) * size).astype(int) % size
            t = np.rint((y + 0.091 * grain + 0.011 * grit) * size).astype(int) % size
            shelf = 0.76 * broad[t, s] + 0.24 * grain[t, s] + 0.12 * grit
            chalk = np.clip((shelf - 0.05) * 2.42, 0, 1)
            ridges = np.sin(2 * np.pi * (9 * x + 34 * y + broad * 2.34 + grain * 0.39))
            exposed = np.clip(0.62 + 0.59 * micro - 0.43 * broad, 0.0, 1.0)
            h = (0.24 + 0.43 * chalk + 0.22 * shelf + 0.17 * grit[t, s]
                 + exposed * (0.062 * ridges + 0.18 * np.maximum(flecks, 0)))
        shade = np.clip(
            (np.roll(h, 1, axis=1) - np.roll(h, -1, axis=1)) * 1.3
            + (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.85,
            -0.22,
            0.22,
        )
        # Land uses the live key light. Leave just the short-range
        # aggregate shadow in the swatch.
        if sector != "thalassa":
            shade *= 0.37
        albedo = np.array(low) + (np.array(high) - low) * np.clip(h + shade, 0, 1)[:, :, None] + tint
        rgba = np.ones((size, size, 4), dtype=np.float32)
        rgba[:, :, :3] = np.clip(albedo, 0, 255) / 255
        image = bpy.data.images.new(sector + " surface", size, size, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(rgba.ravel())
        image.file_format = "PNG"
        image.filepath_raw = str(output / (sector + "_surface.png"))
        image.save()
        bpy.data.images.remove(image)
