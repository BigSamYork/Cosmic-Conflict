"""Bake the five camera maquettes into Godot motion groups, without the saloon set."""
import struct
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from trunk_motion import COUNTS, FPS, quads, surface


# Indices in the approved production scenes. Check the landmarks before baking.
HEAD = {"jo": (186, "Cephalic shield"), "sol": (185, "Heavy brow"),
        "nell": (185, "Mantis carapace"), "rill": (230, "Head"), "ilex": (184, "Casting.082")}
EYES = {"jo": (188, 250, 42), "sol": (208, 275, 42), "nell": (330, 525, 42),
        "rill": (231, 281, 33), "ilex": (187, 196, 7)}
MOUTH = {"rill": 334, "jo": 313, "nell": 579}
PARTS = {
    "jo": {"Fin0": (233, 235), "Fin1": (295, 297)},
    "sol": {"Ear0": (199, 206), "Ear1": (266, 273)},
    "nell": {"Feel0": (373, 374), "Feel1": (568, 569), "Jaw0": (375, 375), "Jaw1": (570, 570)},
    "rill": {f"Arm{k}": (180+8*k, 187+8*k) for k in range(6)},
    "ilex": {"Token": (214, 216), **{f"Slat{k}": (205+k, 205+k) for k in range(5)}},
}


def group(key, i):
    if MOUTH.get(key) == i:
        return "Mouth"
    left, right, count = EYES[key]
    for side, first in enumerate((left, right)):
        if first <= i < first+count:
            return f"Eye{side}"
    for name, (start, end) in PARTS[key].items():
        if start <= i <= end:
            return name
    if key == "sol" and (186 <= i <= 198 or 253 <= i <= 265):
        return "Body"
    return "Head" if i >= HEAD[key][0] else "Body"


def pigment(material):
    node = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    inputs = node.inputs
    rgb = np.array(inputs["Base Color"].default_value[:3])
    # Store square-root encoded linear colour so dark leather survives 8-bit packing.
    return [*np.sqrt(rgb), min(1., inputs["Emission Strength"].default_value / 4),
            inputs["Roughness"].default_value, inputs["Metallic"].default_value]


def extract(obj, graph):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    matrix = np.array(evaluated.matrix_world)
    xyz = np.empty((len(mesh.vertices), 3), "f4")
    normals = np.empty_like(xyz)
    triangles = np.empty((len(mesh.loop_triangles), 3), "i4")
    mesh.vertices.foreach_get("co", xyz.ravel())
    mesh.vertices.foreach_get("normal", normals.ravel())
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    xyz = xyz @ matrix[:3, :3].T + matrix[:3, 3]
    normals = normals @ np.linalg.inv(matrix[:3, :3])
    attr = np.tile(pigment(mesh.materials[0]), (len(xyz), 1))
    evaluated.to_mesh_clear()
    if np.linalg.det(matrix[:3, :3]) < 0:
        triangles = triangles[:, ::-1]
    return xyz, normals, attr, triangles


def trunk(objects):
    rings, sides = 65, 20
    poses = []
    for code, count in COUNTS.items():
        for j in [*range(0, count, 4), count-1]:
            p = surface(code, j/FPS, rings, sides)
            n = np.cross(np.roll(p, -1, 1)-np.roll(p, 1, 1), np.gradient(p, axis=0))
            poses.append((p.reshape(-1, 3), n.reshape(-1, 3)))
    colors = np.array([pigment(objects[name].data.materials[0]) for name in ("Trunk", "Bead.027")])
    row = np.arange(rings+6)
    groove = (row >= rings+2) | ((row > 5) & (row < rings) & (row*20 % (rings-1) < 10))
    attr = np.repeat(colors[groove.astype(int)], sides, axis=0)
    return (*poses[0], attr, np.array(quads(rings, sides))[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)), poses[1:]


def ray_scales(shield):
    """Project overlapping rows onto Jo's brow, keeping the optics and soft rostrum clear."""
    xyz, _, pigment, triangles = shield
    skin = BVHTree.FromPolygons(xyz.tolist(), triangles.tolist(), all_triangles=True)
    rng = np.random.default_rng(817)
    outline = np.array([(0, .92), (-.72, .76), (-1, .12), (-.84, -.52), (-.46, -.88),
                        (0, -1.08), (.46, -.88), (.84, -.52), (1, .12), (.72, .76)])
    # A domed centre, a light-catching bevel and a narrow embedded lower rim.
    profile = np.vstack([np.zeros((1, 2)), outline*.79, outline])
    relief = np.r_[.0036, .0024-.001*outline[:, 1], np.full(10, -.00045)]
    tiles, colors, faces = [], [], []
    for row in range(26):
        for col in range(-16, 17):
            x = (col+.5*(row % 2))*.033
            z = 1.304 - row*.021 - .43*x*x + .003*np.cos(x*21+row*.3)
            if z < .765 or (abs(x) < .235 and z < .93-.8*x*x):
                continue
            if ((abs(x)-.383)/.119)**2 + ((z-.99)/.108)**2 < 1:
                continue
            xz = profile * [.0166, .0137]
            xz[:, 1] -= .83*x*xz[:, 0]
            samples = [skin.ray_cast((u, -1., w), (0., 1., 0.)) for u, w in xz+[x, z]]
            if any(hit is None or n.y > -.29 for hit, n, _, _ in samples):
                continue
            points = np.array([list(sample[0]) for sample in samples])
            points[:, 1] -= relief
            base = 21*len(tiles)
            tiles.append(points)
            tone = rng.uniform(.84, 1.06)
            copper = np.tile(pigment[0], (21, 1))
            copper[:, :3] *= [tone, tone*rng.uniform(.96, 1.26), tone*1.14]
            copper[:, 4:] = (.335, .26)
            copper[1:11, :3] *= 1.055
            copper[11:, :3] *= .53
            colors.append(copper)
            for i in range(10):
                a, b = base+1+i, base+1+(i+1) % 10
                faces.extend(((base, a, b), (a, a+10, b+10), (a, b+10, b)))
    points = np.concatenate(tiles)
    indices = np.array(faces)
    a, b, c = points[indices].transpose(1, 0, 2)
    normals = np.zeros_like(points)
    np.add.at(normals, indices.ravel(), np.repeat(np.cross(b-a, c-a), 3, axis=0))
    print(len(tiles), "copper scales on Jo's cephalic shield")
    return points, normals, np.concatenate(colors), indices


def godot(points):
    return points[:, [0, 2, 1]] * [-1, 1, 1]


def write_part(file, name, chunks, targets):
    xyz, normal, attrs, faces = zip(*chunks)
    offsets = np.cumsum([0]+[len(v) for v in xyz[:-1]])
    indices = np.concatenate([f + start for f, start in zip(faces, offsets)])
    vertices = np.concatenate(xyz)
    file.write(struct.pack("<I", len(name)) + name.encode("ascii"))
    file.write(struct.pack("<III", len(vertices), indices.size, len(targets)))
    for p, n in [(vertices, np.concatenate(normal)), *targets]:
        assert np.isfinite(p).all() and np.max(np.abs(p)) < 1.6
        godot(p).astype("<f4").tofile(file)
        unit = n / np.maximum(1.e-10, np.linalg.norm(n, axis=1, keepdims=True))
        godot(unit).astype("<f4").tofile(file)
    np.concatenate(attrs).astype("<f4").tofile(file)
    indices[:, ::-1].astype("<i4").tofile(file)


def bake(key, studio, dest):
    base = studio.parent if key in ("ilex", "rill") else studio
    bpy.ops.wm.open_mainfile(filepath=str(base / "Scenes" / (key+".blend")))
    graph = bpy.context.evaluated_depsgraph_get()
    objects = bpy.context.scene.objects
    index, name = HEAD[key]
    assert objects[index].name == name and objects[166].name in ("Turning.056", "Flight jacket", "Field jacket")
    groups = defaultdict(list)
    targets = []
    for i, obj in enumerate(objects):
        if i < 166 or obj.type in ("LIGHT", "CAMERA") or obj.hide_render:
            continue
        if key == "sol" and 320 <= i <= 342:
            continue
        chunk = extract(obj, graph)
        groups[group(key, i)].append(chunk)
        if key == "jo" and obj.name == "Cephalic shield":
            groups["Head"].append(ray_scales(chunk))
    if key == "sol":
        rest, targets = trunk(objects)
        groups["Trunk"].append(rest)
    with (dest / (key+".bin")).open("wb") as file:
        file.write(struct.pack("<I", len(groups)))
        for part, chunks in groups.items():
            write_part(file, part, chunks, targets if part == "Trunk" else [])
    print(key, len(groups), "draw groups", len(targets), "trunk targets", flush=True)


if __name__ == "__main__":
    studio, dest = [Path(p).resolve() for p in sys.argv[1:]]
    dest.mkdir(parents=True, exist_ok=True)
    for actor in HEAD:
        bake(actor, studio, dest)
