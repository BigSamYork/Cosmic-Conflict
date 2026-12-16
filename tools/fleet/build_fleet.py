"""Build the editable fleet and the one-draw meshes used by Godot.

Run inside a fresh Blender scene from the repository root. Blender +Y is the
bow and +Z is up. The glTF exporter maps these to Godot -Z and +Y.
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path.cwd()
OUTPUT = ROOT / "current_dev/assets/fleet"
SIDES = (-1, 1)
# Lacquer, contrasting stripe, running lights, smoked glazing.
LIVERIES = {
    "union": ("d3dcd7", "e84a29", "64eaf7", "14445a"),
    "patrol": ("89a8be", "f6b544", "9af6ff", "164255"),
    "gunmetal": ("566d83", "e79143", "6fe7ff", "1b3645"),
    "royal": ("8a82ae", "dcc98f", "9af6ff", "302745"),
    "rescue": ("ef923e", "f1e3c5", "8df8dd", "1b4448"),
    "pirate": ("ab5746", "f4b14c", "ff805c", "2d3544"),
    "web": ("785e85", "ddb890", "ff77bc", "32233b"),
    "cryo": ("e0ece7", "437dc9", "82ffff", "1a3a6c"),
    "nyx": ("515074", "c685bc", "fd74dc", "321b54"),
    "tide": ("418596", "ebe0ba", "65ffe1", "163d50"),
    "desert": ("c79850", "42786f", "84ffe8", "264a4c"),
    "hive": ("677f53", "d19e69", "d3ff57", "46384f"),
}
COMMON = {
    "frame": "36434c",
    "seam": "202c36",
    "steel": "859499",
    "ceramic": "eee8d6",
    "copper": "b88453",
    "red": "ff6250",
    "green": "8af5b5",
    "rubber": "161c22",
    "alloy": "58646a",
    "seal": "273139",
}
FINISH = {
    "glass": 0.44,
    "jet": 0.73,
    "light": 0.88,
    "red": 0.91,
    "green": 0.94,
    "steel": 0.29,
    "copper": 0.32,
    "seam": 0.08,
    "frame": 0.18,
    "paint": 0.15,
    "stripe": 0.16,
    "stencil": 0.16,
    "membrane": 0.205,
    "ceramic": 0.12,
    "lining": 0.55,
    "fascia": 0.58,
    "costal": 0.61,
    "rubber": 0.08,
    "alloy": 0.29,
    "seal": 0.18,
    "panel": 0.15,
    "undercoat": 0.15,
    "solar": 0.29,
    "electrode": 0.18,
}


def mix(a, b, t):
    return a + (b - a) * t


def signed_power(x, p):
    return abs(x) ** p if x >= 0 else -(abs(x) ** p)


def interpolate(stations, t):
    """Linear interpolation between authored cross sections."""
    t = max(0, min(1, t)) * (len(stations) - 1)
    i = min(int(t), len(stations) - 2)
    return [mix(a, b, t - i) for a, b in zip(stations[i], stations[i + 1])]


class Skin:
    def __init__(self, name, livery):
        self.name = name
        self.palette = dict(
            COMMON, **dict(zip(("paint", "stripe", "light", "glass"), LIVERIES[livery]))
        )
        self.palette["jet"] = self.palette["light"]
        self.vertices, self.faces, self.finishes, self.smooth = [], [], [], []
        self.jet_coordinates = {}

    def face(self, ids, finish, smooth=True):
        self.faces.append(tuple(ids))
        self.finishes.append(finish)
        self.smooth.append(smooth)

    def rows(self, rows, finish, closed=True, caps=True, reverse=False, smooth=True):
        start = len(self.vertices)
        width = len(rows[0])
        for row in rows:
            self.vertices.extend(row)
        for i in range(len(rows) - 1):
            for j in range(width if closed else width - 1):
                a = start + i * width + j
                b = start + i * width + (j + 1) % width
                ids = (a, b, b + width, a + width)
                self.face(ids[::-1] if reverse else ids, finish, smooth)
        if caps and closed:
            front = list(range(start, start + width))
            back = [idx + (len(rows) - 1) * width for idx in front]
            self.face(front if reverse else front[::-1], finish, False)
            self.face(back[::-1] if reverse else back, finish, False)

    def patch(self, point, us, vs, finish, reverse=False):
        self.rows([[point(u, v) for v in vs] for u in us], finish, False, False, reverse)

    def tube(self, points, radii, finish, sides=12):
        points = [Vector(p) for p in points]
        rows = []
        for i, p in enumerate(points):
            axis = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
            seed = Vector((1, 0, 0)) if abs(axis.x) < 0.85 else Vector((0, 1, 0))
            a = axis.cross(seed).normalized()
            b = axis.cross(a)
            rows.append(
                [
                    p + radii[i] * (a * cos(tau * j / sides) + b * sin(tau * j / sides))
                    for j in range(sides)
                ]
            )
        self.rows(rows, finish)

    def pod(self, at, size, finish, rings=10, sides=24):
        x, y, z = at
        w, l, h = size
        rows = []
        for i in range(rings + 1):
            a = mix(-pi / 2 + 0.014, pi / 2 - 0.014, i / rings)
            rows.append(
                [
                    (
                        x + w * cos(a) * cos(tau * j / sides),
                        y + l * sin(a),
                        z + h * cos(a) * sin(tau * j / sides),
                    )
                    for j in range(sides)
                ]
            )
        self.rows(rows, finish, reverse=True)

    def shell(self, at, stations, finish="paint", plated=True, power=0.77, sectors=24):
        """Armored loft with individual conformal plates over a dark pressure hull.
        Sections run stern to bow as (fore, half-beam, half-height, rise).
        """
        x, y, z = at

        def point(t, a, offset=0):
            fore, w, h, rise = interpolate(stations, t)
            return (
                x + (w + offset) * signed_power(cos(a), power),
                y + fore,
                z + rise + (h + offset) * signed_power(sin(a), power),
            )

        steps = len(stations) - 1
        self.rows(
            [
                [point(i / steps, tau * j / sectors) for j in range(sectors)]
                for i in range(steps + 1)
            ],
            "frame" if plated else finish,
            reverse=True,
        )
        if plated:
            lift = max(s[2] for s in stations) * 0.042
            for i in range(steps):
                for j in range(8):
                    # Separate panels have a bevel lip and a visible recessed gasket.
                    u0, u1 = (i + 0.018) / steps, (i + 0.982) / steps
                    v0, v1 = tau * (j + 0.014) / 8, tau * (j + 0.986) / 8
                    us = [u0, mix(u0, u1, 0.042), mix(u0, u1, 0.96), u1]
                    vs = [mix(v0, v1, k / 4) for k in range(5)]
                    rows = [
                        [
                            point(u, v, lift * (0.18 if p in (0, 3) or q in (0, 4) else 1))
                            for q, v in enumerate(vs)
                        ]
                        for p, u in enumerate(us)
                    ]
                    self.rows(rows, finish, False, False, True)
        return point

    def applique(self, point, u0, u1, a0, a1, mat, lift):
        self.patch(
            lambda u, a: point(u, a, lift),
            [mix(u0, u1, i / 4) for i in range(5)],
            [mix(a0, a1, j / 4) for j in range(5)],
            mat,
            True,
        )


def all_ships():
    from capital_ships import capitals
    from command_fleet import convoy
    from living_carrier import carriers
    from organic_flight import eggs, swarm
    from patrol_fleet import patrol
    from pilot_ships import players
    from regional_fleet import regional

    yield from players()
    yield from convoy()
    yield from patrol()
    yield from regional()
    yield from capitals()
    yield from carriers()
    yield from swarm()
    yield from eggs()

def linear_color(hexcode):
    rgb = [int(hexcode[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb) + (1,)


def author_material(kind, hexcode, organic=False):
    name = ("Chitin / " if organic else "") + kind.title() + " / " + hexcode
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    color = linear_color(hexcode)
    mat.diffuse_color = color
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Metallic"].default_value = 0.72 if kind in ("copper", "steel", "frame") else 0.32
    shader.inputs["Roughness"].default_value = 0.14 if kind == "glass" else 0.34
    if organic:
        shader.inputs["Metallic"].default_value = 0.0
        shader.inputs["Roughness"].default_value = 0.48
    if FINISH[kind] > 0.70:
        shader.inputs["Emission Color"].default_value = color
        shader.inputs["Emission Strength"].default_value = 2.4
    return mat


def contact_shade(s, mesh, samples):
    """Integrate short-range visibility into linear paint before quantization.

    This costs no extra sampler, surface or vertex attribute at runtime. Use
    Blender's split normals so both sides of a crease get the correct horizon.
    Transparent glazing and light sources keep their authored color and gain.
    """
    from mathutils.bvhtree import BVHTree

    solid = [face for face, kind in zip(s.faces, s.finishes) if kind != "jet"]
    if not solid:
        return
    tree = BVHTree.FromPolygons(s.vertices, solid)
    reach = max(max(axis) - min(axis) for axis in zip(*s.vertices)) * 0.047
    if reach < 1e-6:
        return
    # Equal-area disk samples lifted to a cosine-weighted hemisphere.
    rays = []
    for i in range(16):
        r2, azimuth = (i + 0.5) / 16, i * 2.39996323
        rays.append((cos(azimuth) * r2**0.5, sin(azimuth) * r2**0.5, (1 - r2)**0.5))
    normals = mesh.corner_normals
    shade = {}
    for poly, kind in zip(mesh.polygons, s.finishes):
        if kind == "glass" or FINISH[kind] >= 0.70:
            continue
        for corner, index in zip(poly.loop_indices, poly.vertices):
            n = normals[corner].vector
            key = (index, *n)
            if key not in shade:
                origin = mesh.vertices[index].co + n * (reach * 0.0008)
                u = n.orthogonal().normalized()
                v = n.cross(u)
                blocked = 0.0
                for x, y, z in rays:
                    dist = tree.ray_cast(origin, u * x + v * y + n * z, reach)[3]
                    if dist is not None:
                        blocked += (1 - dist / reach) ** 2
                shade[key] = 1 - 0.58 * blocked / len(rays)
            for channel in range(3):
                samples[corner * 4 + channel] *= shade[key]


def bake(s, scene, game_material, output=OUTPUT, shape_keys=None, *, occlusion=False):
    mesh = bpy.data.meshes.new(s.name)
    mesh.from_pydata(s.vertices, [], s.faces)
    mesh.update()
    obj = bpy.data.objects.new(s.name, mesh)
    scene.collection.objects.link(obj)
    if shape_keys:
        obj.shape_key_add(name="Basis")
        for name, deform in shape_keys.items():
            key = obj.shape_key_add(name=name)
            for index, vertex in enumerate(key.data):
                vertex.co = deform(vertex.co.copy(), index)
    mesh.polygons.foreach_set("use_smooth", s.smooth)
    if hasattr(s, "custom_normals"):
        # The split normal layer may reallocate corner attributes. Create it
        # before retaining any references to the paint or UV data.
        mesh.normals_split_custom_set_from_vertices(s.custom_normals)
    # The runtime gets a single surface. Color is the paint swatch and UV.x
    # identifies the finish, including glazing and animated ion emitters.
    paint = mesh.color_attributes.new(name="Livery", type="BYTE_COLOR", domain="CORNER")
    mesh.color_attributes.active_color = paint
    uv = mesh.uv_layers.new(name="Finish")
    colors = {k: linear_color(v) for k, v in s.palette.items()}
    from array import array

    samples, coords = array("f"), array("f")
    pigments = getattr(s, "pigments", {})
    light_levels = getattr(s, "light_levels", {})
    for polygon, kind in zip(mesh.polygons, s.finishes):
        # Chromatic variation across a growing membrane shares the same
        # material tag as the underlying tissue, even across a moving joint.
        if kind == "light" and light_levels:
            for vertex in polygon.vertices:
                gain = light_levels.get(vertex, (1, 1, 1))
                samples.extend(channel * k for channel, k in zip(colors[kind], gain))
                samples.append(1.0)
        elif pigments and FINISH[kind] < .7:
            base = colors[kind]
            for vertex in polygon.vertices:
                if vertex in pigments:
                    name, weight = pigments[vertex]
                    samples.extend(mix(a, b, max(0, min(1, weight))) for a, b in zip(base, colors[name]))
                else:
                    samples.extend(base)
        else:
            samples.extend(colors[kind] * polygon.loop_total)
        if kind == "jet":
            for vertex in polygon.vertices:
                coords.extend((FINISH[kind], 1 - s.jet_coordinates[vertex]))
        elif hasattr(s, "pose_coordinates"):
            for vertex in polygon.vertices:
                coords.extend((FINISH[kind], 1 - s.pose_coordinates.get(vertex, 0.5)))
        else:
            coords.extend((FINISH[kind], 0.5) * polygon.loop_total)
    if occlusion:
        contact_shade(s, mesh, samples)
    paint.data.foreach_set("color", samples)
    uv.data.foreach_set("uv", coords)
    mesh.materials.append(game_material)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(output / (s.name + ".glb")),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        export_tangents=False,
        export_vertex_color="ACTIVE",
    )
    mesh.materials.clear()
    slots = list(dict.fromkeys(s.finishes))
    for kind in slots:
        mesh.materials.append(author_material(kind, s.palette[kind], getattr(s, "organic", False)))
    mesh.polygons.foreach_set("material_index", [slots.index(k) for k in s.finishes])
    return obj


def flight_material():
    game_material = bpy.data.materials.new("Flight livery")
    game_material.use_nodes = True
    nodes = game_material.node_tree
    pigment = nodes.nodes.new("ShaderNodeVertexColor")
    pigment.layer_name = "Livery"
    nodes.links.new(pigment.outputs["Color"], nodes.nodes["Principled BSDF"].inputs["Base Color"])
    return game_material


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    game_material = flight_material()
    # Build on the origin, export at gameplay scale, then arrange the editable lineup.
    positions = []
    for s in all_ships():
        obj = bake(s, scene, game_material, occlusion=True)
        positions.append(obj)
    # The native library title belongs to the lineup, not each GLB.
    scene.name = "Cosmic Conflict Fleet"
    # Keep the native library in real units with room to inspect each vessel.
    small = [obj for obj in positions if max(obj.dimensions) < 35 and obj.name != "leviathan_sealed"]
    large = [obj for obj in positions if max(obj.dimensions) >= 35 and obj.name != "leviathan_sealed"]
    for i, obj in enumerate(small):
        obj.location = ((i % 5) * 18, -(i // 5) * 20, 0)
    for i, obj in enumerate(large):
        obj.location = ((i % 3) * 142, 106 + (i // 3) * 153, 0)
    sealed = scene.objects["leviathan_sealed"]
    sealed.location = scene.objects["leviathan"].location + Vector((4, -23.3, -4))
    sealed.scale = (4.3,) * 3
    sealed.hide_viewport = True
    sealed.hide_render = True
    bpy.ops.object.select_all(action="DESELECT")
    scene.display.shading.color_type = "VERTEX"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "VERTEX"
                area.spaces.active.overlay.show_overlays = False
                area.spaces.active.region_3d.view_rotation = Vector((.32, .64, 1)).to_track_quat("Z", "Y")
                area.spaces.active.region_3d.view_location = (32, -20, 0)
                area.spaces.active.region_3d.view_distance = 108
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / "Art/Cosmic Conflict Fleet.blend"), compress=True
    )
    print(
        "FLEET_OK",
        len(positions),
        "meshes",
        sum(len(o.data.polygons) for o in positions),
        "polygons",
    )


if __name__ == "__main__":
    main()
