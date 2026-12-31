"""Unified photorealistic PBR material, normal-map, and flowing-cloth engine for Cosmic Conflict voyagers.

Provides:
- High-resolution (256x256 per tile -> 1024x768 atlas, or 2048x1536 when drop-in PNGs are supplied)
  physically based Albedo (with micro-AO), Tangent-Space Normal Map, and ORM (AO/Roughness/Metallic) atlases.
- Drop-in overrides for Nano Banana / GIMP 3.2 textures:
    textures/v{XX}_albedo.png (or {name}_dye.png)
    textures/v{XX}_normal.png
    textures/v{XX}_orm.png
- Automatic flowing-cloth Blender shape keys ('Flow' and 'Sway') for Cape, Cloak, Veil, Sash, Flap0, Flap1, Hood
  so garments billow with stride, lag naturally on turns, and settle cleanly without piercing legs or shoulders.
"""
from math import pi, sin, cos
from pathlib import Path
import bpy
import numpy as np


def _rgb(hexcode):
    return np.array([int(hexcode[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float64)


def _tile_noise(rng, n, octaves=(4, 8, 16, 32)):
    """Tileable multi-octave value/Fourier noise in [-1, 1] using pure NumPy."""
    y, x = np.mgrid[0:n, 0:n] / float(n)
    acc = np.zeros((n, n), dtype=np.float64)
    amp = 1.0
    total = 0.0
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
            total += amp
        amp *= 0.55
    return acc / max(total, 1e-6)


def _height_to_normal(height, strength=2.2):
    """Convert a tileable heightfield in [0, 1] to an OpenGL tangent-space normal map in [0, 1]."""
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    return np.dstack((nx * inv * 0.5 + 0.5, ny * inv * 0.5 + 0.5, nz * inv * 0.5 + 0.5, np.ones_like(height)))


def _smooth_box(arr, radius=1):
    out = arr.copy()
    for _ in range(radius):
        out = (
            out
            + np.roll(out, 1, 0) + np.roll(out, -1, 0)
            + np.roll(out, 1, 1) + np.roll(out, -1, 1)
        ) * 0.2
    return out


def _generate_tile_pbr(tile, code, index, n, surface_kinds=None):
    """Generate (albedo_rgba, orm_rgba, normal_rgba) for one 256x256 material tile."""
    rng = np.random.default_rng(index * 997 + tile * 131 + 17)
    y, x = np.mgrid[0:n, 0:n]
    u = x / float(n)
    v = y / float(n)

    macro = _tile_noise(rng, n, (2, 4, 8))
    med = _tile_noise(rng, n, (8, 16, 28))
    fine = rng.normal(0.0, 1.0, (n, n))
    fine_soft = _smooth_box(fine, 1)

    kind = None
    if surface_kinds and tile in surface_kinds:
        kind = surface_kinds[tile]
    elif tile in (0, 10):
        kind = "cloth"
    elif tile == 1:
        kind = "cloth" if index in (1, 3, 5, 6, 7, 26) else "plate"
    elif tile == 2:
        kind = "brass"
    elif tile == 3:
        if index == 18 or index == 44:
            kind = "chitin"
        elif index in (12, 20, 42):
            kind = "crystal"
        elif index == 14:
            kind = "bark"
        elif index in (47,):
            kind = "scales"
        elif index in (11, 13, 15, 16, 17, 19, 49):
            kind = "biolum"
        else:
            kind = "skin"
    elif tile in (4, 11):
        kind = "signal"
    elif tile == 5:
        kind = "metal"
    elif tile == 6:
        kind = "rubber"
    elif tile == 7:
        kind = "leather"
    elif tile == 8:
        kind = "canvas"
    elif tile == 9:
        kind = "glass"
    else:
        kind = "cloth"

    base_rgb = _rgb(code)
    height = np.zeros((n, n), dtype=np.float64)
    ao = np.ones((n, n), dtype=np.float64)
    rough = np.full((n, n), 0.72, dtype=np.float64)
    metallic = np.full((n, n), 0.02, dtype=np.float64)
    normal_strength = 2.0

    if kind == "cloth":
        # Heavy frontier twill / wool weave with diagonal warp-weft, soft drape creases, and fiber slubs
        twill = np.sin(2.0 * pi * (u * 48.0 + v * 12.0)) * 0.5 + np.sin(2.0 * pi * (v * 48.0 - u * 12.0)) * 0.5
        warp = np.sin(2.0 * pi * u * 64.0) * np.cos(2.0 * pi * v * 64.0)
        slub = np.sin(2.0 * pi * (v * 22.0 + 0.15 * macro)) * 0.25
        drape = np.sin(2.0 * pi * (u * 3.0 + 0.35 * macro) + 0.8 * v) * 0.35 + 0.45 * macro
        height = 0.5 + 0.14 * twill + 0.10 * warp + 0.05 * slub + 0.16 * drape + 0.03 * fine_soft
        ao = np.clip(0.92 + 0.12 * drape + 0.06 * twill - 0.08 * np.maximum(0.0, -macro), 0.62, 1.0)
        tone = 0.96 + 0.08 * drape + 0.05 * twill + 0.03 * med + 0.02 * fine_soft
        # Subtle dust/weathering in creases
        dust = np.clip(-drape * 0.35 + 0.15 * med, 0.0, 0.22)
        color = np.clip(base_rgb * tone[..., None] * ao[..., None] + dust[..., None] * np.array([0.07, 0.06, 0.045]), 0.0, 1.0)
        rough = np.clip(0.84 + 0.07 * med - 0.04 * twill + 0.03 * fine_soft, 0.68, 0.96)
        metallic[:] = 0.01
        normal_strength = 2.6

    elif kind == "leather":
        # Full-grain weathered leather with pebble cells, stress creases, and burnished highlights
        pebble = np.sin(2.0 * pi * (u * 34.0 + 0.4 * med)) * np.cos(2.0 * pi * (v * 34.0 - 0.4 * med))
        crease = np.exp(-((np.sin(2.0 * pi * (u * 2.0 + v * 3.0 + 0.45 * macro))) / 0.18) ** 2)
        height = 0.55 + 0.16 * pebble - 0.24 * crease + 0.12 * macro + 0.03 * fine_soft
        ao = np.clip(0.95 - 0.26 * crease + 0.08 * pebble, 0.55, 1.0)
        burnish = np.clip(macro * 0.35 + 0.15, 0.0, 0.3)
        tone = 0.96 + 0.10 * macro + 0.05 * pebble - 0.14 * crease
        color = np.clip(base_rgb * tone[..., None] * ao[..., None] + burnish[..., None] * np.array([0.06, 0.04, 0.02]), 0.0, 1.0)
        rough = np.clip(0.62 - 0.14 * burnish + 0.16 * crease + 0.04 * fine_soft, 0.36, 0.88)
        metallic[:] = 0.02
        normal_strength = 3.0

    elif kind in ("metal", "plate", "brass"):
        # Brushed aerospace alloy / painted composite plate / aged brass with directional scratches
        brush = np.sin(2.0 * pi * (v * 72.0 + 0.2 * macro)) * 0.35 + 0.65 * _smooth_box(rng.normal(0, 1, (n, 1)) * np.ones((1, n)), 1) * 0.15
        scratches = np.zeros((n, n), dtype=np.float64)
        for _ in range(38):
            su, sv = rng.uniform(0, n, 2)
            ang = rng.uniform(-pi, pi)
            ca, sa = cos(ang), sin(ang)
            du = ((x - su + n * 0.5) % n) - n * 0.5
            dv = ((y - sv + n * 0.5) % n) - n * 0.5
            along = du * ca + dv * sa
            across = -du * sa + dv * ca
            length = rng.uniform(n * 0.08, n * 0.28)
            width = rng.uniform(0.65, 1.5)
            scratches += np.exp(-(along / length) ** 2 - (across / width) ** 2) * rng.uniform(0.4, 1.0)
        scratches = np.clip(scratches, 0.0, 1.2)
        patina = np.clip(-macro * 0.5 + 0.25 * med, 0.0, 1.0)
        height = 0.52 + 0.08 * macro + 0.06 * brush - 0.18 * scratches + 0.025 * fine_soft
        ao = np.clip(0.95 - 0.14 * patina - 0.10 * scratches, 0.65, 1.0)
        is_brass = (kind == "brass")
        is_metal = (kind in ("metal", "brass"))
        tone = 0.96 + 0.08 * macro + 0.04 * brush + 0.14 * scratches
        if is_brass:
            color = np.clip(base_rgb * tone[..., None] * ao[..., None] + patina[..., None] * np.array([-0.06, 0.01, -0.02]), 0.0, 1.0)
            rough = np.clip(0.32 + 0.18 * patina - 0.10 * scratches + 0.03 * fine_soft, 0.16, 0.62)
            metallic = np.clip(0.86 - 0.20 * patina + 0.08 * scratches, 0.45, 0.96)
        elif is_metal:
            color = np.clip(base_rgb * tone[..., None] * ao[..., None] + scratches[..., None] * 0.09, 0.0, 1.0)
            rough = np.clip(0.36 + 0.14 * patina - 0.12 * scratches + 0.03 * fine_soft, 0.18, 0.64)
            metallic = np.clip(0.78 - 0.15 * patina + 0.10 * scratches, 0.45, 0.94)
        else:
            # Painted aerospace composite / armor plate with chipped metallic edges
            color = np.clip(base_rgb * tone[..., None] * ao[..., None] + scratches[..., None] * 0.12, 0.0, 1.0)
            rough = np.clip(0.46 + 0.12 * patina - 0.14 * scratches + 0.03 * fine_soft, 0.22, 0.72)
            metallic = np.clip(0.24 + 0.48 * scratches, 0.10, 0.82)
        normal_strength = 2.4

    elif kind == "skin":
        # Natural photorealistic skin pores, subtle mottling, warm micro-variation
        pores = _tile_noise(rng, n, (24, 48, 64))
        mottle = _tile_noise(rng, n, (3, 6, 12))
        height = 0.5 + 0.08 * pores + 0.06 * mottle + 0.02 * fine_soft
        ao = np.clip(0.96 + 0.05 * mottle, 0.84, 1.0)
        warmth = np.clip(mottle * 0.5 + 0.5, 0.0, 1.0)
        color = np.clip(
            base_rgb * (0.97 + 0.05 * mottle + 0.02 * pores)[..., None]
            + (warmth - 0.5)[..., None] * np.array([0.045, -0.008, -0.014]),
            0.0, 1.0
        )
        rough = np.clip(0.48 + 0.08 * pores + 0.05 * mottle, 0.34, 0.66)
        metallic[:] = 0.0
        normal_strength = 1.35

    elif kind == "chitin":
        # Organic iridescent alien exoskeleton with growth ridges and specular depth
        ridge = np.sin(2.0 * pi * (u * 8.0 + 0.25 * macro) + 0.5 * np.sin(2.0 * pi * v * 4.0))
        ribs = np.cos(2.0 * pi * (v * 18.0 + 0.15 * med))
        height = 0.5 + 0.24 * ridge + 0.10 * ribs + 0.05 * med
        ao = np.clip(0.88 + 0.14 * ridge + 0.06 * ribs, 0.58, 1.0)
        irid = np.clip(0.5 + 0.35 * ridge + 0.15 * macro, 0.0, 1.0)
        color = np.clip(
            base_rgb * (0.90 + 0.14 * ribs)[..., None] * ao[..., None]
            + irid[..., None] * np.array([0.03, 0.12, 0.11]),
            0.0, 1.0
        )
        rough = np.clip(0.32 - 0.14 * irid + 0.06 * med, 0.14, 0.52)
        metallic = np.clip(0.35 + 0.28 * irid, 0.18, 0.72)
        normal_strength = 3.2

    elif kind == "crystal":
        # Faceted crystalline plates with internal glow veins and crisp specular facets
        facet = np.abs(np.sin(2.0 * pi * (u * 5.0 + v * 3.0 + 0.3 * macro)) - np.cos(2.0 * pi * (u * 3.0 - v * 6.0)))
        vein = np.exp(-((np.sin(2.0 * pi * (u * 4.0 + v * 4.0 + 0.5 * macro))) / 0.12) ** 2)
        height = 0.5 + 0.28 * facet - 0.18 * vein
        ao = np.clip(0.92 + 0.10 * facet - 0.12 * vein, 0.68, 1.0)
        color = np.clip(base_rgb * (0.92 + 0.16 * facet)[..., None] + vein[..., None] * np.array([0.14, 0.22, 0.28]), 0.0, 1.0)
        rough = np.clip(0.16 + 0.12 * vein + 0.04 * med, 0.08, 0.42)
        metallic = np.clip(0.28 + 0.18 * facet, 0.15, 0.55)
        normal_strength = 3.4

    elif kind == "biolum":
        # Translucent phosphor-organic / aquatic membrane with luminous subsurface veins
        vein = np.exp(-((np.sin(2.0 * pi * (u * 5.0 + 0.45 * macro)) * np.cos(2.0 * pi * (v * 5.0 - 0.35 * macro))) / 0.16) ** 2)
        height = 0.5 + 0.14 * macro + 0.12 * vein + 0.04 * med
        ao = np.clip(0.92 + 0.08 * macro, 0.72, 1.0)
        color = np.clip(base_rgb * (0.94 + 0.10 * macro)[..., None] + vein[..., None] * np.array([0.08, 0.18, 0.22]), 0.0, 1.0)
        rough = np.clip(0.28 + 0.12 * med - 0.08 * vein, 0.14, 0.48)
        metallic[:] = 0.06
        normal_strength = 2.0

    elif kind == "bark":
        furrow = np.sin(2.0 * pi * (u * 14.0 + 0.65 * macro)) + 0.45 * np.sin(2.0 * pi * (u * 29.0 + v * 3.0))
        height = 0.5 + 0.26 * furrow + 0.12 * med
        ao = np.clip(0.84 + 0.20 * furrow, 0.45, 1.0)
        color = np.clip(base_rgb * (0.92 + 0.14 * furrow + 0.06 * med)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.08 * med, 0.72, 0.98)
        metallic[:] = 0.0
        normal_strength = 3.8

    elif kind == "scales":
        su = (u * 14.0) % 1.0
        sv = (v * 14.0 + 0.5 * ((u * 14.0).astype(int) % 2)) % 1.0
        dome = np.clip(1.0 - ((su - 0.5) ** 2 + (sv - 0.35) ** 2) * 3.2, 0.0, 1.0)
        height = 0.35 + 0.55 * dome + 0.08 * macro
        ao = np.clip(0.68 + 0.34 * dome, 0.55, 1.0)
        color = np.clip(base_rgb * (0.90 + 0.16 * dome + 0.05 * macro)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.42 - 0.12 * dome + 0.06 * med, 0.22, 0.64)
        metallic = np.clip(0.12 * dome, 0.0, 0.22)
        normal_strength = 3.5

    elif kind == "rubber":
        # Ribbed ballistic undersuit / vulcanized seal
        rib = np.sin(2.0 * pi * v * 42.0) * 0.5 + np.sin(2.0 * pi * u * 42.0) * 0.2
        height = 0.5 + 0.14 * rib + 0.06 * macro + 0.03 * fine_soft
        ao = np.clip(0.92 + 0.08 * rib, 0.72, 1.0)
        color = np.clip(base_rgb * (0.95 + 0.07 * macro + 0.04 * rib)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.64 + 0.10 * med - 0.06 * rib, 0.45, 0.84)
        metallic[:] = 0.05
        normal_strength = 2.2

    elif kind == "canvas":
        weave = np.sin(2.0 * pi * u * 56.0) * np.cos(2.0 * pi * v * 56.0)
        height = 0.5 + 0.14 * weave + 0.10 * macro + 0.03 * fine_soft
        ao = np.clip(0.94 + 0.08 * macro, 0.76, 1.0)
        color = np.clip(base_rgb * (0.96 + 0.07 * macro + 0.04 * weave)[..., None] * ao[..., None], 0.0, 1.0)
        rough = np.clip(0.86 + 0.06 * med, 0.74, 0.96)
        metallic[:] = 0.01
        normal_strength = 2.2

    elif kind == "glass":
        height = 0.5 + 0.015 * macro
        color = np.clip(base_rgb * (0.97 + 0.05 * macro)[..., None], 0.0, 1.0)
        rough = np.clip(0.08 + 0.03 * np.abs(macro), 0.05, 0.14)
        metallic[:] = 0.18
        normal_strength = 0.4

    else:  # signal / emissive
        height = 0.5 + 0.03 * med
        color = np.clip(base_rgb * (0.98 + 0.04 * med)[..., None], 0.0, 1.0)
        rough[:] = 0.18
        metallic[:] = 0.05
        normal_strength = 0.5

    albedo_rgba = np.dstack((color, np.ones((n, n))))
    orm_rgba = np.dstack((ao, rough, metallic, np.ones((n, n))))
    normal_rgba = _height_to_normal(height, normal_strength)
    return albedo_rgba, orm_rgba, normal_rgba


def _pack_image(label, array, linear=False):
    h, w = array.shape[:2]
    im = bpy.data.images.new(label, width=w, height=h, alpha=False)
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(array.astype("f4").ravel())
    im.update()
    im.pack()
    return im


def _load_optional_image(candidates, label, linear=False):
    for p in candidates:
        path = Path(p)
        if path.is_file():
            im = bpy.data.images.load(str(path.resolve()))
            im.name = label
            if linear:
                im.colorspace_settings.name = "Non-Color"
            im.pack()
            return im
    return None


def make_pbr_materials(colors, index, design=None, tile_size=256):
    """Build unified photorealistic PBR materials (Albedo + Normal Map + ORM) for Voyager #index."""
    surface_kinds = getattr(design, "SURFACE_KINDS", None) if design is not None else None
    vid = f"v{index:02d}"
    portraits = {5: "zephyr", 6: "mara", 10: "leo", 26: "mira"}

    albedo_candidates = [
        Path("textures") / f"{vid}_albedo.png",
        Path(f"{vid}_albedo.png"),
        Path("textures") / f"{vid}_dye.png",
        Path(f"{vid}_dye.png"),
    ]
    if index in portraits:
        albedo_candidates.extend([
            Path(f"{portraits[index]}_dye.png"),
            Path("textures") / f"{portraits[index]}_dye.png",
        ])

    normal_candidates = [
        Path("textures") / f"{vid}_normal.png",
        Path(f"{vid}_normal.png"),
    ]
    orm_candidates = [
        Path("textures") / f"{vid}_orm.png",
        Path(f"{vid}_orm.png"),
    ]

    albedo_img = _load_optional_image(albedo_candidates, "Dye and wear", linear=False)
    normal_img = _load_optional_image(normal_candidates, "Surface normal", linear=True)
    orm_img = _load_optional_image(orm_candidates, "Weave and alloy", linear=True)

    if albedo_img is None or normal_img is None or orm_img is None:
        a_tiles, o_tiles, n_tiles = [], [], []
        for tile, code in enumerate(colors):
            a, o, nm = _generate_tile_pbr(tile, code, index, tile_size, surface_kinds)
            a_tiles.append(a)
            o_tiles.append(o)
            n_tiles.append(nm)
        if albedo_img is None:
            albedo_img = _pack_image("Dye and wear", np.vstack([np.hstack(a_tiles[j:j + 4]) for j in (0, 4, 8)]), False)
        if orm_img is None:
            orm_img = _pack_image("Weave and alloy", np.vstack([np.hstack(o_tiles[j:j + 4]) for j in (0, 4, 8)]), True)
        if normal_img is None:
            normal_img = _pack_image("Surface normal", np.vstack([np.hstack(n_tiles[j:j + 4]) for j in (0, 4, 8)]), True)

    mats = []
    mat_count = 3 if index == 7 else 2
    for k in range(mat_count):
        mat = bpy.data.materials.new(("Station enamel", "Pilot light", "Recessed optics")[k])
        mat.use_nodes = True
        nt = mat.node_tree
        bs = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = albedo_img
        tex.location = (-730, 280)
        nt.links.new(tex.outputs[0], bs.inputs["Base Color"])
        if k:
            bs.inputs["Emission Color"].default_value = (*(_rgb(colors[11 if k == 2 else 4]) ** 2.2), 1.0)
            bs.inputs["Emission Strength"].default_value = 1.05 if index == 7 else 2.7
            bs.inputs["Roughness"].default_value = 0.2
        else:
            data = nt.nodes.new("ShaderNodeTexImage")
            data.image = orm_img
            data.location = (-750, -50)
            split = nt.nodes.new("ShaderNodeSeparateColor")
            split.location = (-430, -45)
            nt.links.new(data.outputs[0], split.inputs[0])
            nt.links.new(split.outputs[1], bs.inputs["Roughness"])
            nt.links.new(split.outputs[2], bs.inputs["Metallic"])

            # Wire tangent-space normal map for true photorealistic micro-relief in Godot
            ntex = nt.nodes.new("ShaderNodeTexImage")
            ntex.image = normal_img
            ntex.location = (-750, -360)
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (-430, -340)
            nmap.inputs["Strength"].default_value = 0.85
            nt.links.new(ntex.outputs[0], nmap.inputs["Color"])
            nt.links.new(nmap.outputs[0], bs.inputs["Normal"])
        mats.append(mat)
    return mats


CLOTH_GROUPS = ("Cape", "Cloak", "Veil", "Sash")


def add_cloth_shape_keys(obj, vertices, group_name):
    """Attach 'Flow' (stride billow/trail) and 'Sway' (lateral turn-lag wave) shape keys to flowing garments.

    Coordinates are in Blender group-local space (front is -Y, back is +Y, up is +Z).
    The top anchor (highest Z) remains pinned with zero displacement so seams stay sealed to the shoulders/waist.
    """
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    # 0 at top anchor (shoulders/waist), 1 at free lower hem
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)  # smoothstep so top edge never tears away
    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    # Key 0: 'Flow' — backward trailing billow + organic vertical ripple along hem during stride
    flow_key = obj.shape_key_add(name="Flow", from_mix=False)
    flow_key.slider_min = -1.0
    flow_key.slider_max = 1.5
    ripple = np.sin(x * 16.0 + t * 5.2) * 0.014 * pin
    if group_name in ("Cape", "Cloak", "Veil"):
        dy = (0.145 * pin + 0.035 * t * t * np.sin(x * 11.0)) + ripple
        dz = 0.042 * pin * t + 0.010 * np.cos(x * 14.0 + t * 4.0) * pin
        dx = 0.022 * np.sign(x) * (np.abs(x) / max(np.max(np.abs(x)), 0.05)) * pin
    elif group_name.startswith("Flap"):
        # Coat/robe split panels flare outward & slightly clear of knees when striding
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        dx = side * 0.036 * pin + 0.008 * np.sin(y * 14.0 + t * 4.0) * pin
        dy = 0.048 * pin + ripple * 0.7
        dz = 0.018 * pin * t
    else:  # Sash / Hood / secondary cloth
        dy = 0.075 * pin + ripple
        dz = 0.024 * pin * t
        dx = 0.015 * np.sin(t * 6.0) * pin
    flow_co = rest + np.column_stack((dx, dy, dz))
    flow_key.data.foreach_set("co", flow_co.astype("f4").ravel())

    # Key 1: 'Sway' — lateral turn-lag whip and secondary hem fold wave
    sway_key = obj.shape_key_add(name="Sway", from_mix=False)
    sway_key.slider_min = -1.2
    sway_key.slider_max = 1.2
    s_amp = 0.115 if group_name in ("Cape", "Cloak", "Veil") else 0.048
    sx = s_amp * pin * (0.75 + 0.25 * np.cos(t * 4.5))
    sy = 0.028 * pin * np.sin(x * 12.0 + t * 5.0)
    sz = 0.016 * pin * np.abs(np.sin(t * 3.14))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway_key.data.foreach_set("co", sway_co.astype("f4").ravel())
