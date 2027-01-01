"""Blender 5.3.1 photorealistic character sculptor & cloth/rigging builder for Rill
(Ex-Navy Six-Armed Cook & Kharon Orchard Keeper — Cosmic Conflict: Sunday Pay).

Credit: Elena Vance — Character Sculptor, Cloth & Rigging Specialist

Coordinate & Runtime Hierarchy Contract (matches sunday_actor.gd, sunday_booth.gd, cantina_room.gd):
  Blender space: -Y is FRONT, +Z is UP, +X is viewer's RIGHT (after _actor.rotation.y = PI).
  Top-level objects have parent=None so Godot 4.7.2 imports root 'rill' with direct child 'rill/Head':
    - Body           pivot (0, 0, 0)         Battle-stained linen tunic, ASTRA rust apron, Scarf, FreeCAD buckles
    - Cloak          pivot (0, 0, 0)         Draped weathered olive-brown traveler shawl-robe (Flow + Sway morphs)
    - Hood           pivot (0, 0, 0.62)      Collar-anchored frayed olive traveler hood (Flow + Sway morphs)
    - Head           pivot (0, 0, 0.62)      Chiseled scarred olive-jade amphibious-humanoid skull (rill_nano.png UV)
        - Eye0/1     pivot (±0.098, -0.158, 0.975)  Spherical wet-cornea weary amber-gold eyes
        - UpperLid0/1 pivot (±0.098, -0.158, 0.975) Concentric scarred olive-jade upper eyelids
        - LowerLid0/1 pivot (±0.098, -0.158, 0.975) Concentric weathered lower eyelids
        - Mouth      pivot (0.0, -0.155, 0.752)     Hinged chapped dark-plum lower lip & mandible pad
    - Arm0..Arm5     staggered Y shoulder pivots (+0.02, +0.07, +0.12 across tiers 0..2), asymmetric poses
        - Forearm0..5 (child of Arm{i})      Muscular scarred forearm, rolled cuff, hammered brass bangles
            - Hand0..5 (child of Forearm{i}) Sculpted 4-fingered + thumb hand gripping FreeCAD galley tools
"""
from collections import defaultdict
from math import atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

# 12-tile 4x3 PBR Atlas indices from paint_rill.py
T_SKIN_FACE = 0      # Registered rill_nano.png weathered face portrait (brow scar, pores, gill ridges, plum lips)
T_SKIN_LIMB = 1      # Scarred olive-jade amphibious-humanoid dermis (arms, forearms, hands, eyelids, neck)
T_LINEN = 2          # Battle-stained smoke-weathered oatmeal/ash linen chef tunic
T_APRON = 3          # Oil-stained weathered rust-umber canvas apron
T_APRON_BADGE = 4    # Distressed stitched rust-umber apron bib with cream-ochre ASTRA
T_LEATHER = 5        # Scuffed cognac frontier saddle leather straps & cleaver grip
T_SCARF_DARK = 6     # Soot-charcoal/dark-plum woven neck scarf, inner cloak lining & oral cavity
T_BRASS = 7          # Tarnished hammered salvage brass (bangles, FreeCAD buckles, cloak brooch)
T_STEEL = 8          # Scratched forged galley steel (FreeCAD cleaver, spatula, spoon, fork)
T_COPPER = 9         # Fire-patinated hammered galley copper (FreeCAD soup ladle, spice canister)
T_EYE_IRIS = 10      # Deep-set weary amber-gold eye with dusky sclera (Mat 1 wet cornea)
T_CLOAK_HOOD = 11    # Frayed dust-weathered coarse olive-brown woven traveler hood & shawl-cloak

EYE_X = 0.098
EYE_Y = -0.158
EYE_Z = 0.975
EYE_R = 0.043


def _tile_mat_index(tile: int) -> int:
    return 1 if tile == T_EYE_IRIS else 0


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss(x: float, mu: float, sig: float) -> float:
    d = (x - mu) / sig
    return exp(-0.5 * d * d)


def _load_image(path: Path, label: str, linear: bool = False):
    if not path.is_file():
        raise FileNotFoundError(f"Missing PBR texture: {path}")
    im = bpy.data.images.load(str(path.resolve()))
    im.name = label
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def make_rill_materials():
    tex_dir = Path("textures")
    albedo_img = _load_image(tex_dir / "rill_albedo.png", "rill_albedo", linear=False)
    orm_img = _load_image(tex_dir / "rill_orm.png", "rill_orm", linear=True)
    normal_img = _load_image(tex_dir / "rill_normal.png", "rill_normal", linear=True)

    mats = []

    # Mat 0: Full 2K Albedo + Normal + ORM Gritty Frontier PBR
    m0 = bpy.data.materials.new("Rill_PBR")
    m0.use_nodes = True
    nt = m0.node_tree
    bs = nt.nodes.get("Principled BSDF")

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = albedo_img
    tex_a.location = (-720, 300)
    nt.links.new(tex_a.outputs[0], bs.inputs["Base Color"])

    tex_o = nt.nodes.new("ShaderNodeTexImage")
    tex_o.image = orm_img
    tex_o.location = (-720, -20)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-400, -20)
    nt.links.new(tex_o.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sep.outputs[2], bs.inputs["Metallic"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = normal_img
    tex_n.location = (-720, -340)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-400, -340)
    nmap.inputs["Strength"].default_value = 0.95
    nt.links.new(tex_n.outputs[0], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bs.inputs["Normal"])
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.34
    mats.append(m0)

    # Mat 1: Living Wet Corneal Eye Material (weary amber-gold iris, controlled corneal sheen)
    m1 = bpy.data.materials.new("Rill_EyeCornea")
    m1.use_nodes = True
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    t1 = nt1.nodes.new("ShaderNodeTexImage")
    t1.image = albedo_img
    t1.location = (-600, 220)
    nt1.links.new(t1.outputs[0], bs1.inputs["Base Color"])
    if "Emission Color" in bs1.inputs:
        nt1.links.new(t1.outputs[0], bs1.inputs["Emission Color"])
        bs1.inputs["Emission Strength"].default_value = 0.08
    bs1.inputs["Roughness"].default_value = 0.07
    bs1.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bs1.inputs:
        bs1.inputs["Specular IOR Level"].default_value = 0.45
    if "Coat Weight" in bs1.inputs:
        bs1.inputs["Coat Weight"].default_value = 0.72
        bs1.inputs["Coat Roughness"].default_value = 0.04
    tex_n1 = nt1.nodes.new("ShaderNodeTexImage")
    tex_n1.image = normal_img
    tex_n1.location = (-600, -180)
    nmap1 = nt1.nodes.new("ShaderNodeNormalMap")
    nmap1.location = (-320, -180)
    nmap1.inputs["Strength"].default_value = 0.35
    nt1.links.new(tex_n1.outputs[0], nmap1.inputs["Color"])
    nt1.links.new(nmap1.outputs[0], bs1.inputs["Normal"])
    mats.append(m1)

    return mats


def _attach_cloth_keys(obj, is_hood: bool = False):
    """Attach 'Flow' (billow/trail) and 'Sway' (lateral turn-lag wave) shape keys to Cloak or Hood."""
    n_v = len(obj.data.vertices)
    if n_v == 0:
        return
    rest = np.empty((n_v, 3), dtype=np.float64)
    obj.data.vertices.foreach_get("co", rest.ravel())

    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    if is_hood:
        # Drape/sway ONLY the lower collar skirt (z_loc < 0.16) gently outward so the upper dome
        # & side walls maintain >= 28 mm clearance around Rill's skull across all head turns!
        skirt = np.clip((0.18 - z) / 0.18, 0.0, 1.0)
        pin = skirt * skirt * (3.0 - 2.0 * skirt)
        ripple = np.sin(x * 16.0 + y * 12.0) * 0.004 * pin
        flow_d = np.column_stack((
            0.006 * np.sign(x) * pin,
            0.018 * np.maximum(0.0, y / 0.24) * pin + ripple,
            0.004 * pin,
        ))
        sway_d = np.column_stack((
            0.010 * pin,
            0.006 * pin * np.sin(x * 9.0),
            np.zeros_like(z),
        ))
    else:
        z_top, z_bot = float(np.max(z)), float(np.min(z))
        t = np.clip((z_top - z) / max(z_top - z_bot, 0.08), 0.0, 1.0)
        pin = t * t * (3.0 - 2.0 * t)
        ripple = np.sin(x * 15.0 + t * 5.0) * 0.014 * pin
        flow_d = np.column_stack((
            0.024 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.1)) * pin,
            0.068 * pin * (0.45 + 0.55 * np.maximum(0.0, y / 0.25)) + ripple,
            0.020 * pin * t,
        ))
        sway_d = np.column_stack((
            0.058 * pin * (0.75 + 0.25 * np.cos(t * 4.2)),
            0.020 * pin * np.sin(x * 10.0 + t * 4.5),
            0.010 * pin * np.abs(np.sin(t * pi)),
        ))

    obj.shape_key_add(name="Basis")
    fk = obj.shape_key_add(name="Flow", from_mix=False)
    fk.slider_min = -1.0
    fk.slider_max = 1.5
    fk.data.foreach_set("co", (rest + flow_d).astype("f4").ravel())

    sk = obj.shape_key_add(name="Sway", from_mix=False)
    sk.slider_min = -1.2
    sk.slider_max = 1.2
    sk.data.foreach_set("co", (rest + sway_d).astype("f4").ravel())


class RillSculptor:
    """High-resolution procedural organic, flowing-cloth & FreeCAD gear builder for Rill."""

    def __init__(self):
        self.groups = defaultdict(list)
        self.pivots = {}
        self.parents = {}
        self.part = "Body"
        self.origin = Vector((0.0, 0.0, 0.0))
        self.head_verts_world = []
        self._cad_cache = {}

    def group(self, name: str, pivot=(0.0, 0.0, 0.0), parent=None):
        self.part = name
        self.origin = Vector(pivot)
        if name not in self.pivots:
            self.pivots[name] = Vector(pivot)
            self.parents[name] = parent

    def _to_local(self, p):
        o = self.origin
        return (p[0] - o.x, p[1] - o.y, p[2] - o.z)

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=True, tile_per_face=None):
        if self.part == "Head":
            self.head_verts_world.extend((float(p[0]), float(p[1]), float(p[2])) for p in verts)
        local_v = [self._to_local(p) for p in verts]
        self.groups[self.part].append((local_v, faces, uvs, tile, smooth, recalc, tile_per_face))

    def add_cad_obj(self, filename: str, pos, rot_euler=(0.0, 0.0, 0.0), scale=1.0, tile=T_STEEL, smooth=True):
        if filename not in self._cad_cache:
            candidates = [Path("cad") / filename, Path(__file__).resolve().parent / "cad" / filename]
            obj_path = next((p for p in candidates if p.is_file()), None)
            if obj_path is None:
                raise FileNotFoundError(f"Missing FreeCAD OBJ: {filename}")
            vs, fs = [], []
            for line in obj_path.read_text(encoding="utf-8").splitlines():
                if line.startswith("v "):
                    _, xs, ys, zs = line.split()[:4]
                    vs.append(Vector((float(xs), float(ys), float(zs))))
                elif line.startswith("f "):
                    idx = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
                    fs.append(tuple(idx))
            self._cad_cache[filename] = (vs, fs)

        raw_v, raw_f = self._cad_cache[filename]
        rot = Euler(rot_euler, "XYZ").to_matrix()
        sc = Vector(scale) if isinstance(scale, (tuple, list)) else Vector((scale, scale, scale))
        tr = Vector(pos)

        verts = []
        min_v = Vector((1e9, 1e9, 1e9))
        max_v = Vector((-1e9, -1e9, -1e9))
        for v in raw_v:
            lv = Vector((v.x * sc.x, v.y * sc.y, v.z * sc.z))
            min_v = Vector((min(min_v.x, lv.x), min(min_v.y, lv.y), min(min_v.z, lv.z)))
            max_v = Vector((max(max_v.x, lv.x), max(max_v.y, lv.y), max(max_v.z, lv.z)))
            wp = tr + (rot @ lv)
            verts.append((wp.x, wp.y, wp.z))

        span = Vector((max(max_v.x - min_v.x, 1e-4), max(max_v.y - min_v.y, 1e-4), max(max_v.z - min_v.z, 1e-4)))
        uvs = []
        for poly in raw_f:
            p0, p1, p2 = raw_v[poly[0]], raw_v[poly[1]], raw_v[poly[2]]
            nrm = (p1 - p0).cross(p2 - p0)
            ax, ay, az = abs(nrm.x), abs(nrm.y), abs(nrm.z)
            for idx in poly:
                lv = Vector((raw_v[idx].x * sc.x, raw_v[idx].y * sc.y, raw_v[idx].z * sc.z))
                ux = (lv.x - min_v.x) / span.x
                uy = (lv.y - min_v.y) / span.y
                uz = (lv.z - min_v.z) / span.z
                if ay >= ax and ay >= az:
                    uvs.append((ux, uz))
                elif ax >= az:
                    uvs.append((uy, uz))
                else:
                    uvs.append((ux, uy))
        self._add(verts, list(raw_f), uvs, tile, smooth=smooth, recalc=False)

    def rings(self, rows, tile, smooth=True, cap_bottom=True, cap_top=True, closed_u=True, uv_scale=(1.0, 1.0)):
        m = len(rows) - 1
        n = len(rows[0])
        verts = [tuple(p) for row in rows for p in row]
        faces, uvs = [], []
        col_count = n if closed_u else (n - 1)
        su, sv = uv_scale
        for r in range(m):
            v0 = (r / float(m)) * sv
            v1 = ((r + 1) / float(m)) * sv
            v0w, v1w = v0 % 1.0, v1 % 1.0
            if v1w <= v0w and v1 > v0:
                v1w = 1.0
            for j in range(col_count):
                jn = (j + 1) % n
                u0 = (j / float(col_count)) * su
                u1 = ((j + 1) / float(col_count)) * su
                u0w, u1w = u0 % 1.0, u1 % 1.0
                if u1w <= u0w and u1 > u0:
                    u1w = 1.0
                a, b = r * n + j, r * n + jn
                c, d = (r + 1) * n + jn, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0w, v0w), (u1w, v0w), (u1w, v1w), (u0w, v1w)])
        if closed_u and cap_bottom:
            bot = list(reversed(range(n)))
            faces.append(tuple(bot))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in bot])
        if closed_u and cap_top:
            top = list(range(m * n, (m + 1) * n))
            faces.append(tuple(top))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in top])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def sheet(self, outer_rows, inner_rows, outer_tile, inner_tile, smooth=True):
        nr = len(outer_rows)
        nc = len(outer_rows[0])
        verts = [tuple(p) for row in outer_rows for p in row] + [tuple(p) for row in inner_rows for p in row]
        off = nr * nc
        faces, uvs, f_tiles = [], [], []
        for r in range(nr - 1):
            v0, v1 = r / float(nr - 1), (r + 1) / float(nr - 1)
            for c in range(nc - 1):
                u0, u1 = c / float(nc - 1), (c + 1) / float(nc - 1)
                a, b = r * nc + c, r * nc + c + 1
                d, e = (r + 1) * nc + c + 1, (r + 1) * nc + c
                faces.append((a, b, d, e))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                f_tiles.append(outer_tile)
                faces.append((off + a, off + e, off + d, off + b))
                uvs.extend([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
                f_tiles.append(inner_tile)
        for c in range(nc - 1):
            u0, u1 = c / float(nc - 1), (c + 1) / float(nc - 1)
            faces.append((c, off + c, off + c + 1, c + 1))
            uvs.extend([(u0, 0.02), (u0, 0.05), (u1, 0.05), (u1, 0.02)])
            f_tiles.append(outer_tile)
            t0 = (nr - 1) * nc + c
            faces.append((t0 + 1, off + t0 + 1, off + t0, t0))
            uvs.extend([(u1, 0.98), (u1, 0.95), (u0, 0.95), (u0, 0.98)])
            f_tiles.append(outer_tile)
        for r in range(nr - 1):
            v0, v1 = r / float(nr - 1), (r + 1) / float(nr - 1)
            l0, l1 = r * nc, (r + 1) * nc
            faces.append((l1, off + l1, off + l0, l0))
            uvs.extend([(0.02, v1), (0.05, v1), (0.05, v0), (0.02, v0)])
            f_tiles.append(outer_tile)
            r0, r1 = r * nc + (nc - 1), (r + 1) * nc + (nc - 1)
            faces.append((r0, off + r0, off + r1, r1))
            uvs.extend([(0.98, v0), (0.95, v0), (0.95, v1), (0.98, v1)])
            f_tiles.append(outer_tile)
        self._add(verts, faces, uvs, outer_tile, smooth=smooth, recalc=True, tile_per_face=f_tiles)

    def curved_panel_front(self, rows, thickness, tile, smooth=True, flip_u=False):
        m = len(rows) - 1
        n = len(rows[0])
        front = [tuple(p) for row in rows for p in row]
        back = [(p[0], p[1] + thickness, p[2]) for p in front]
        off = len(front)
        verts = front + back
        faces, uvs = [], []
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            for j in range(n - 1):
                u0 = j / float(n - 1)
                u1 = (j + 1) / float(n - 1)
                if flip_u:
                    u0, u1 = 1.0 - u0, 1.0 - u1
                a, b = r * n + j, r * n + j + 1
                c, d = (r + 1) * n + j + 1, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                faces.append((off + d, off + c, off + b, off + a))
                uvs.extend([(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        for j in range(n - 1):
            u0, u1 = j / float(n - 1), (j + 1) / float(n - 1)
            faces.append((j, off + j, off + j + 1, j + 1))
            uvs.extend([(u0, 0.0), (u0, 0.03), (u1, 0.03), (u1, 0.0)])
            t0, t1 = m * n + j, m * n + j + 1
            faces.append((t1, off + t1, off + t0, t0))
            uvs.extend([(u1, 0.97), (u1, 1.0), (u0, 1.0), (u0, 0.97)])
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            l0, l1 = r * n, (r + 1) * n
            faces.append((l1, off + l1, off + l0, l0))
            uvs.extend([(0.0, v1), (0.03, v1), (0.03, v0), (0.0, v0)])
            r0, r1 = r * n + (n - 1), (r + 1) * n + (n - 1)
            faces.append((r0, off + r0, off + r1, r1))
            uvs.extend([(0.97, v0), (1.0, v0), (1.0, v1), (0.97, v1)])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def lathe(self, profile, tile, segs=40, smooth=True, cx=0.0, cy=0.0, cap_bottom=True, cap_top=True):
        rows = []
        for item in profile:
            z, rx, ry = item[0], item[1], item[2]
            dy = item[3] if len(item) > 3 else 0.0
            rows.append([(cx + rx * cos(tau * j / segs), cy + dy + ry * sin(tau * j / segs), z) for j in range(segs)])
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def cylinder(self, p0, p1, r0, tile, r1=None, segs=22, smooth=True, cap_bottom=True, cap_top=True):
        r1 = r0 if r1 is None else r1
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        if axis.length < 1e-6:
            return
        z_dir = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
        x_dir = ref.cross(z_dir).normalized()
        y_dir = z_dir.cross(x_dir).normalized()
        rows = [
            [tuple(pt + (x_dir * cos(tau * j / segs) + y_dir * sin(tau * j / segs)) * rr) for j in range(segs)]
            for pt, rr in ((a, r0), (b, r1))
        ]
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def torus(self, center, normal, major_r, minor_r, tile, segs=32, tube_segs=12, smooth=True):
        c = Vector(center)
        nz = Vector(normal).normalized()
        ref = Vector((0, 0, 1)) if abs(nz.z) < 0.92 else Vector((1, 0, 0))
        nx = ref.cross(nz).normalized()
        ny = nz.cross(nx).normalized()
        verts, faces, uvs = [], [], []
        for i in range(segs):
            a = tau * i / segs
            rad = nx * cos(a) + ny * sin(a)
            ring_c = c + rad * major_r
            for j in range(tube_segs):
                b = tau * j / tube_segs
                p = ring_c + rad * (minor_r * cos(b)) + nz * (minor_r * sin(b))
                verts.append((p.x, p.y, p.z))
        for i in range(segs):
            inext = (i + 1) % segs
            u0, u1 = i / float(segs), (i + 1) / float(segs)
            for j in range(tube_segs):
                jnext = (j + 1) % tube_segs
                v0, v1 = j / float(tube_segs), (j + 1) / float(tube_segs)
                p00 = i * tube_segs + j
                p10 = inext * tube_segs + j
                p11 = inext * tube_segs + jnext
                p01 = i * tube_segs + jnext
                faces.append((p00, p10, p11, p01))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def orb(self, center, radii, tile, segs=24, rings_n=14, rot_euler=(0.0, 0.0, 0.0), smooth=True):
        cx, cy, cz = center
        rx, ry, rz = radii
        rot = Euler(rot_euler, "XYZ").to_matrix()
        rows = []
        for r in range(rings_n + 1):
            phi = -pi * 0.5 + pi * r / float(rings_n)
            cp, sp = max(cos(phi), 0.008), sin(phi)
            rows.append([
                tuple(Vector((cx, cy, cz)) + (rot @ Vector((rx * cp * cos(tau * j / segs), ry * cp * sin(tau * j / segs), rz * sp))))
                for j in range(segs)
            ])
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True)

    def tube(self, points, radii, tile, segs=16, smooth=True, cap_bottom=True, cap_top=True):
        pts = [Vector(p) for p in points]
        n_pts = len(pts)
        if n_pts < 2:
            return
        rads = [float(radii)] * n_pts if isinstance(radii, (int, float)) else list(radii)
        rows = []
        prev_x = None
        for i, pt in enumerate(pts):
            t = (pts[min(i + 1, n_pts - 1)] - pts[max(i - 1, 0)]).normalized()
            if prev_x is None:
                ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                x_dir = ref.cross(t).normalized()
            else:
                x_dir = prev_x - t * prev_x.dot(t)
                if x_dir.length < 1e-5:
                    ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                    x_dir = ref.cross(t)
                x_dir = x_dir.normalized()
            y_dir = t.cross(x_dir).normalized()
            prev_x = x_dir
            rr = rads[i]
            rx, ry = rr if isinstance(rr, tuple) else (rr, rr)
            rows.append([tuple(pt + x_dir * (rx * cos(tau * j / segs)) + y_dir * (ry * sin(tau * j / segs))) for j in range(segs)])
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    # =========================================================================
    # 1. BATTLE-STAINED CHEF TUNIC, LAYERED SCARF, ASTRA APRON & FREECAD BUCKLES
    # =========================================================================
    def build_body(self):
        self.group("Body", pivot=(0.0, 0.0, 0.0), parent=None)

        torso_rows = []
        n_rings, n_segs = 28, 56
        for r in range(n_rings + 1):
            t = r / float(n_rings)
            z = t * 0.555
            if t < 0.72:
                u = t / 0.72
                rx = 0.328 + 0.062 * sin(u * pi * 0.85)
                ry = 0.218 + 0.034 * sin(u * pi * 0.88)
            else:
                s = _smoothstep(0.0, 1.0, (t - 0.72) / 0.28)
                rx = 0.388 * (1.0 - s) + 0.158 * s
                ry = 0.246 * (1.0 - s) + 0.148 * s
            row = []
            for j in range(n_segs):
                a = tau * j / n_segs
                ca, sa = cos(a), sin(a)
                drape = 1.0 + 0.015 * sin(7.0 * a + t * 3.0) * (1.0 - t * 0.45)
                front_full = 1.0 + 0.042 * max(0.0, -sa) * sin(t * pi)
                row.append((rx * ca * drape, ry * sa * drape * front_full + 0.012, z))
            torso_rows.append(row)
        self.rings(torso_rows, T_LINEN, smooth=True, cap_bottom=True, cap_top=True, uv_scale=(2.0, 1.5))

        self.tube([
            (0.158, -0.188, 0.480),
            (0.196, -0.228, 0.408),
            (0.204, -0.236, 0.298),
            (0.194, -0.232, 0.165),
            (0.182, -0.222, 0.040),
        ], 0.0065, T_LEATHER, segs=10)

        tier_ys = (-0.005, 0.065, 0.135)
        tier_zs = (0.190, 0.320, 0.450)
        for s in (-1.0, 1.0):
            for b_i, zb in enumerate((0.458, 0.384, 0.310, 0.236)):
                bx, by = s * (0.218 + b_i * 0.003), -0.228 + b_i * 0.003
                self.orb((bx, by, zb), (0.011, 0.006, 0.011), T_BRASS, segs=14, rings_n=8)
            for tier in range(3):
                sy_g, sz_g = tier_ys[tier], tier_zs[tier]
                self.cylinder((s * 0.285, sy_g - 0.004, sz_g + 0.003), (s * 0.368, sy_g, sz_g), 0.046, T_LINEN, 0.042, segs=22)
                self.torus((s * 0.328, sy_g - 0.002, sz_g + 0.002), (s * 0.96, 0.12, -0.04), 0.045, 0.0045, T_SCARF_DARK, segs=22, tube_segs=8)

        # Neck dermis stem + layered soot-charcoal gaiter & olive traveler scarf (z = 0.50 .. 0.67)
        self.lathe([
            (0.515, 0.162, 0.154, 0.004),
            (0.568, 0.142, 0.136, 0.002),
            (0.628, 0.118, 0.116, 0.000),
            (0.675, 0.106, 0.106, -0.004),
        ], T_SKIN_LIMB, segs=36)
        for j in range(3):
            scarf_rows = []
            for t in np.linspace(0.0, 1.0, 10):
                bulge = sin(pi * t)
                ring = []
                for k in range(48):
                    a = tau * k / 48
                    ca, sa = cos(a), sin(a)
                    front = max(0.0, -sa)
                    pleat = 0.0045 * sin(6.0 * a + j * 1.7 + t * 2.5) * bulge
                    rx = 0.190 - 0.014 * j + 0.012 * bulge + pleat
                    ry = 0.174 - 0.012 * j + 0.011 * bulge + pleat
                    zh = 0.498 + 0.036 * j + 0.048 * t - (0.042 - 0.010 * j) * (front ** 1.4) * (1.0 - 0.35 * t)
                    ring.append((rx * ca, ry * sa - 0.006 * front, zh))
                scarf_rows.append(ring)
            self.rings(scarf_rows, T_SCARF_DARK if j == 1 else T_CLOAK_HOOD, smooth=True, cap_bottom=True, cap_top=True, uv_scale=(2.0, 1.0))

        # Stitched Oil-Stained Rust-Umber Canvas Chef Apron + Distressed ASTRA Bib
        apron_rows = []
        for r in range(15):
            t = r / 14.0
            zh = 0.012 + t * 0.448
            half_w = 0.205 - 0.024 * _smoothstep(0.65, 1.0, t)
            chest_y = -(0.232 + 0.034 * sin(_clamp(zh / 0.52, 0.0, 1.0) * pi * 0.88))
            row = []
            for j in range(19):
                u = (j / 18.0) * 2.0 - 1.0
                ang = u * 0.65
                ripple = 0.004 * sin(u * pi * 3.0 + t * 2.4) * (1.0 - t * 0.5)
                row.append((half_w * u, chest_y * (0.86 + 0.14 * cos(ang * 1.35)) - 0.006 + ripple, zh))
            apron_rows.append(row)
        self.curved_panel_front(apron_rows, 0.010, T_APRON, smooth=True)

        bib_rows = []
        for r in range(11):
            t = r / 10.0
            zh = 0.242 + t * 0.205
            half_w = 0.160 - 0.006 * t
            chest_y = -(0.232 + 0.034 * sin(_clamp(zh / 0.52, 0.0, 1.0) * pi * 0.88))
            row = [
                (half_w * ((j / 16.0) * 2.0 - 1.0), chest_y * (0.86 + 0.14 * cos(((j / 16.0) * 2.0 - 1.0) * 0.55 * 1.35)) - 0.012, zh)
                for j in range(17)
            ]
            bib_rows.append(row)
        self.curved_panel_front(bib_rows, 0.005, T_APRON_BADGE, smooth=True, flip_u=False)

        self.tube(apron_rows[-1], 0.0062, T_LEATHER, segs=10)
        for edge in (0, -1):
            self.tube([row[edge] for row in apron_rows], 0.0052, T_LEATHER, segs=10)

        for s in (-1.0, 1.0):
            self.tube([
                (s * 0.164, -0.232, 0.452),
                (s * 0.176, -0.198, 0.504),
                (s * 0.168, -0.095, 0.538),
                (s * 0.152, 0.045, 0.542),
                (s * 0.130, 0.162, 0.498),
            ], 0.013, T_LEATHER, segs=12)
            self.add_cad_obj(
                "principal_rill_buckle.obj",
                pos=(s * 0.166, -0.242, 0.452),
                rot_euler=(0.24, 0.0, -s * 0.16),
                scale=0.68,
                tile=T_BRASS,
                smooth=False,
            )

        waist_pts = [(0.352 * sin(a), -0.256 * cos(a) + 0.010, 0.086) for a in np.linspace(-pi * 0.85, pi * 0.85, 33)]
        self.tube(waist_pts, 0.012, T_LEATHER, segs=10)
        self.torus((0.230, -0.206, 0.138), (0.45, -0.88, 0.0), 0.019, 0.0046, T_BRASS, segs=18, tube_segs=8)
        towel_rows = [
            [(0.235 + ((j / 10.0) * 2.0 - 1.0) * (0.040 + 0.010 * (1.0 - r / 8.0)),
              -0.212 - 0.014 * (1.0 - r / 16.0) + 0.004 * sin(((j / 10.0) * 2.0 - 1.0) * pi * 2.5),
              0.018 + (r / 8.0) * 0.120) for j in range(11)]
            for r in range(9)
        ]
        self.curved_panel_front(towel_rows, 0.012, T_LINEN, smooth=True)

    # =========================================================================
    # 2. FLOWING DRAPED TRAVELER SHAWL-CLOAK & COLLAR-ANCHORED FRAYED HOOD
    # =========================================================================
    def build_cloak_and_hood(self):
        self.group("Cloak", pivot=(0.0, 0.0, 0.0), parent=None)

        outer_c, inner_c = [], []
        n_v, n_u = 22, 44
        for iv in range(n_v):
            v = iv / float(n_v - 1)
            o_row, i_row = [], []
            for iu in range(n_u):
                u = iu / float(n_u - 1)
                a = -0.30 * pi + u * (1.60 * pi)
                ca, sa = cos(a), sin(a)
                back_w = max(0.0, sa)
                flank_w = abs(ca)

                arm_arch = 0.36 * (max(0.0, flank_w - 0.55) / 0.45) ** 1.45 * (1.0 - 0.65 * back_w)
                tatter = 0.014 * sin(u * 29.0 + 0.8) * ((1.0 - v) ** 1.8)
                z_bot = 0.025 + arm_arch + 0.12 * max(0.0, -sa) + tatter
                z_top = 0.535 + 0.022 * back_w - 0.025 * flank_w
                z_pt = z_bot + (z_top - z_bot) * v

                pleat = (0.012 * sin(u * 22.0 + v * 1.5) + 0.006 * cos(u * 37.0)) * ((1.0 - 0.65 * v) ** 0.8)
                rx = (0.215 + 0.235 * (1.0 - 0.55 * v)) * (0.82 + 0.18 * flank_w) + pleat
                ry = (0.195 + 0.115 * (1.0 - 0.45 * v)) + pleat
                px = rx * ca
                py = ry * sa + 0.038 * back_w * (1.0 - 0.25 * v)
                o_row.append((px, py, z_pt))
                i_row.append((px * 0.972, py - 0.007 * (1.0 if sa >= 0 else -1.0), z_pt + 0.002))
            outer_c.append(o_row)
            inner_c.append(i_row)
        self.sheet(outer_c, inner_c, T_CLOAK_HOOD, T_SCARF_DARK, smooth=True)

        for s in (-1.0, 1.0):
            sh_o, sh_i = [], []
            for iv in range(10):
                v = iv / 9.0
                ro, ri = [], []
                for iu in range(14):
                    u = iu / 13.0
                    px = s * (0.042 + u * 0.275)
                    zh = 0.458 + 0.086 * v + 0.026 * u - 0.030 * sin(u * pi) * (1.0 - v)
                    py = -0.244 + 0.075 * (u ** 1.5) + 0.024 * v - 0.005 * sin(u * pi * 3.0)
                    ro.append((px, py, zh))
                    ri.append((px, py + 0.008, zh + 0.002))
                sh_o.append(ro)
                sh_i.append(ri)
            self.sheet(sh_o, sh_i, T_CLOAK_HOOD, T_SCARF_DARK, smooth=True)

        self.torus((0.0, -0.248, 0.492), (0.0, -0.96, 0.28), 0.024, 0.0052, T_BRASS, segs=24, tube_segs=10)
        self.orb((0.0, -0.252, 0.492), (0.013, 0.007, 0.013), T_COPPER, segs=16, rings_n=10)
        self.tube([(-0.042, -0.246, 0.494), (0.0, -0.254, 0.490), (0.042, -0.246, 0.494)], 0.0045, T_LEATHER, segs=8)

        # Hood (pivot (0, 0, 0.62)): 100% Closed, Thick-Walled, Draped Manifold Traveler Hood!
        # Enforces r_hood_inner >= r_head_max + 0.030 m and r_hood_outer >= r_head_max + 0.049 m
        # across full +-22 deg yaw and +-10 deg pitch at EVERY height z and angle around crown, sides & occiput!
        self.group("Hood", pivot=(0.0, 0.0, 0.62), parent=None)

        base_hd = np.asarray(self.head_verts_world[::2], dtype=np.float64)
        piv_h = np.array([0.0, 0.0, 0.62], dtype=np.float64)
        rel_h = base_hd - piv_h
        env_list = [base_hd]
        # Full +-22 deg (0.384 rad) yaw + +-10 deg (0.175 rad) pitch envelope!
        for dyaw in (-0.384, -0.192, 0.0, 0.192, 0.384):
            cy_r, sy_r = cos(dyaw), sin(dyaw)
            rx_y = rel_h[:, 0] * cy_r - rel_h[:, 1] * sy_r
            ry_y = rel_h[:, 0] * sy_r + rel_h[:, 1] * cy_r
            for dpitch in (-0.175, 0.0, 0.175):
                if dyaw == 0.0 and dpitch == 0.0:
                    continue
                cp_r, sp_r = cos(dpitch), sin(dpitch)
                ry_p = ry_y * cp_r - rel_h[:, 2] * sp_r
                rz_p = ry_y * sp_r + rel_h[:, 2] * cp_r
                env_list.append(piv_h + np.column_stack((rx_y, ry_p, rz_p)))
        head_env = np.vstack(env_list)[::3]

        ns, naz = 28, 84
        z_apex_in = 1.186
        y_apex = 0.008
        wall_th = 0.0195

        inner_grid = np.zeros((ns, naz, 3), dtype=np.float64)
        outer_grid = np.zeros((ns, naz, 3), dtype=np.float64)

        for j in range(naz):
            az = tau * j / float(naz)
            ca, sa = cos(az), sin(az)

            # Closed 360-deg draped hood: wraps down to z=0.532 m around back, nape & sides,
            # and arches smoothly up over Rill's forehead (z=1.142 m at dead-center front sa=-1.0)!
            front_open = _smoothstep(-0.46, -0.995, sa)
            fray_back = 0.007 * sin(az * 13.0 + 0.5) * max(0.0, sa)
            z_hem = (0.532 + fray_back) * (1.0 - front_open) + 1.142 * front_open

            rx_hem = 0.246 - 0.016 * front_open
            ry_hem = 0.238 if sa >= 0.0 else (0.222 + 0.010 * front_open)

            for ir in range(ns):
                s = ir / float(ns - 1)
                if ir == 0:
                    p_in = np.array([0.0, y_apex, z_apex_in], dtype=np.float64)
                    n_out = np.array([0.0, 0.0, 1.0], dtype=np.float64)
                else:
                    r_frac = sin(s * pi * 0.5)
                    z_pow = 1.48 * (1.0 - 0.18 * max(0.0, sa))
                    pz = z_apex_in - (z_apex_in - z_hem) * (s ** z_pow)
                    nape_drape = 1.0 + 0.08 * max(0.0, sa) * _smoothstep(0.72, 0.53, pz)
                    px = rx_hem * r_frac * ca * nape_drape
                    py = y_apex * (1.0 - r_frac) + ry_hem * r_frac * sa * nape_drape + 0.022 * max(0.0, sa) * (s ** 1.35)
                    p_in = np.array([px, py, pz], dtype=np.float64)

                    c_ref = np.array([0.0, -0.005, _clamp(pz, 0.625, 0.965)], dtype=np.float64)
                    diff = p_in - c_ref
                    n_out = diff / max(float(np.linalg.norm(diff)), 1e-6)

                inner_grid[ir, j] = p_in
                outer_grid[ir, j] = p_in + n_out * wall_th

        # Enforce strict 3D ray-cone clearance: r_hood_inner >= r_head_max + 0.0305 m, r_hood_outer >= r_head_max + 0.050 m!
        c_hd_all = np.column_stack((np.zeros(len(head_env)), np.full(len(head_env), -0.005), np.clip(head_env[:, 2], 0.625, 0.90)))
        r_hd_all = np.linalg.norm(head_env - c_hd_all, axis=1)
        u_hd_all = (head_env - c_hd_all) / np.maximum(r_hd_all[:, None], 1e-6)

        def _clamp_rill_hood_inner(grid_3d, min_margin):
            flat = grid_3d.reshape(-1, 3)
            dists_e = np.sqrt(((flat[:, None, :] - head_env[None, :, :]) ** 2).sum(axis=2))
            min_de = dists_e.min(axis=1)
            for k in range(len(flat)):
                cz = _clamp(float(flat[k, 2]), 0.625, 0.90)
                c_ref = np.array([0.0, -0.005, cz], dtype=np.float64)
                diff = flat[k] - c_ref
                r_cur = float(np.linalg.norm(diff))
                n_dir = diff / max(r_cur, 1e-6) if r_cur > 1e-5 else np.array([0.0, 0.0, 1.0])
                cone = (u_hd_all @ n_dir > 0.972) & (np.abs(c_hd_all[:, 2] - cz) < 0.045)
                r_req = (float(r_hd_all[cone].max()) + min_margin) if np.any(cone) else 0.0
                push = max(0.0, min_margin - float(min_de[k]), r_req - r_cur)
                if push > 0.0:
                    flat[k] = flat[k] + n_dir * push

        _clamp_rill_hood_inner(inner_grid, 0.0320)
        for _ in range(2):
            inner_grid[1:-1] = 0.60 * inner_grid[1:-1] + 0.20 * np.roll(inner_grid[1:-1], 1, axis=1) + 0.20 * np.roll(inner_grid[1:-1], -1, axis=1)
            inner_grid[0] = inner_grid[0].mean(axis=0)
        _clamp_rill_hood_inner(inner_grid, 0.0305)

        flat_in = inner_grid.reshape(-1, 3)
        for k in range(len(flat_in)):
            cz = _clamp(float(flat_in[k, 2]), 0.625, 0.90)
            c_ref = np.array([0.0, -0.005, cz], dtype=np.float64)
            diff = flat_in[k] - c_ref
            nl = float(np.linalg.norm(diff))
            n_dir = diff / max(nl, 1e-6) if nl > 1e-5 else np.array([0.0, 0.0, 1.0])
            az_k = tau * (k % naz) / float(naz)
            ir_k = k // naz
            s_k = ir_k / float(ns - 1)
            pleat = (0.0055 * sin(az_k * 10.0 + s_k * 3.5) + 0.003 * cos(az_k * 19.0)) * sin(s_k * pi)
            outer_grid[ir_k, k % naz] = flat_in[k] + n_dir * (wall_th + max(0.0, pleat))
        outer_grid[0] = outer_grid[0].mean(axis=0)

        verts_hood = [tuple(outer_grid[0, 0])]
        for ir in range(1, ns):
            for j in range(naz):
                verts_hood.append(tuple(outer_grid[ir, j]))
        in_apex_idx = len(verts_hood)
        verts_hood.append(tuple(inner_grid[0, 0]))
        for ir in range(1, ns):
            for j in range(naz):
                verts_hood.append(tuple(inner_grid[ir, j]))

        def _r_out(ir, j):
            return 0 if ir == 0 else 1 + (ir - 1) * naz + (j % naz)

        def _r_in(ir, j):
            return in_apex_idx if ir == 0 else in_apex_idx + 1 + (ir - 1) * naz + (j % naz)

        def _r_uv(ir, j):
            r_u = 0.46 * (ir / float(ns - 1))
            a_u = tau * (j % naz) / float(naz)
            return (0.5 + r_u * cos(a_u), 0.5 + r_u * sin(a_u))

        faces_hood, uvs_hood, tiles_hood = [], [], []
        for j in range(naz):
            jn = (j + 1) % naz
            faces_hood.append((_r_out(0, 0), _r_out(1, j), _r_out(1, jn)))
            uvs_hood.extend([(0.5, 0.5), _r_uv(1, j), _r_uv(1, jn)])
            tiles_hood.append(T_CLOAK_HOOD)
            faces_hood.append((_r_in(0, 0), _r_in(1, jn), _r_in(1, j)))
            uvs_hood.extend([(0.5, 0.5), _r_uv(1, jn), _r_uv(1, j)])
            tiles_hood.append(T_SCARF_DARK)

        for ir in range(1, ns - 1):
            for j in range(naz):
                jn = (j + 1) % naz
                faces_hood.append((_r_out(ir, j), _r_out(ir + 1, j), _r_out(ir + 1, jn), _r_out(ir, jn)))
                uvs_hood.extend([_r_uv(ir, j), _r_uv(ir + 1, j), _r_uv(ir + 1, jn), _r_uv(ir, jn)])
                tiles_hood.append(T_CLOAK_HOOD)
                faces_hood.append((_r_in(ir, j), _r_in(ir, jn), _r_in(ir + 1, jn), _r_in(ir + 1, j)))
                uvs_hood.extend([_r_uv(ir, j), _r_uv(ir, jn), _r_uv(ir + 1, jn), _r_uv(ir + 1, j)])
                tiles_hood.append(T_SCARF_DARK)

        for j in range(naz):
            jn = (j + 1) % naz
            u0, u1 = j / float(naz), (j + 1) / float(naz)
            faces_hood.append((_r_out(ns - 1, j), _r_in(ns - 1, j), _r_in(ns - 1, jn), _r_out(ns - 1, jn)))
            uvs_hood.extend([(u0, 0.04), (u0, 0.08), (u1, 0.08), (u1, 0.04)])
            tiles_hood.append(T_CLOAK_HOOD)

        self._add(verts_hood, faces_hood, uvs_hood, T_CLOAK_HOOD, smooth=True, recalc=True, tile_per_face=tiles_hood)

        # Rolled frayed olive cloth hem along the full continuous perimeter + frayed threads around face arch
        hem_pts = [tuple(0.55 * outer_grid[ns - 1, j] + 0.45 * inner_grid[ns - 1, j]) for j in range(naz)]
        hem_pts.append(hem_pts[0])
        self.tube(hem_pts, 0.0072, T_CLOAK_HOOD, segs=10, cap_bottom=False, cap_top=False)
        for j in range(0, naz, 3):
            az_j = tau * j / float(naz)
            if sin(az_j) < -0.48:
                p_rim = Vector(outer_grid[ns - 1, j])
                s_dir = 1.0 if p_rim.x >= 0 else -1.0
                fray_len = 0.013 + 0.007 * ((j * 7) % 3) * 0.5
                self.tube(
                    [tuple(p_rim), tuple(p_rim + Vector((s_dir * 0.005, -0.005, -fray_len)))],
                    [0.0017, 0.0005],
                    T_CLOAK_HOOD,
                    segs=5,
                )

    # =========================================================================
    # 3. CHISELED AMPHIBIOUS-HUMANOID SKULL, SCARS, TEMPLE GILLS & FACE UV
    # =========================================================================
    def build_head(self):
        self.group("Head", pivot=(0.0, 0.0, 0.62), parent=None)

        # Grounded masculine gaunt humanoid-amphibian skull matching rill_nano.png (NO potato sphere, NO toque!)
        # 1:1 orthographic front UV projection onto Tile 0 (rill_nano.png):
        #   Eye centers at (±0.098, -0.158, 0.975) -> Tile 0 u = 0.5 ± 0.2292, v = 0.6944
        #   Mouth seam at (0.0, -0.198, 0.742)     -> Tile 0 u = 0.5, v = 0.1639
        sx_uv = 0.098 / 0.2292   # 0.4276 m
        sz_uv = 0.4396           # (0.975 - 0.742) / (0.6944 - 0.1639) = 0.4392 m
        z0_uv = EYE_Z - 0.6944 * sz_uv  # 0.6697 m

        n_rows, n_segs = 60, 76
        pts, polys, uvs, f_tiles = [], [], [], []
        for r in range(n_rows + 1):
            t = r / float(n_rows)
            z = 0.610 + t * 0.535  # world Z: 0.610 -> 1.145 (tucked inside frayed olive hood!)

            if z < 0.675:
                s = _smoothstep(0.610, 0.675, z)
                rx = 0.112 * (1.0 - s) + 0.136 * s
                ry = 0.110 * (1.0 - s) + 0.158 * s
            elif z < 0.865:
                # Strong square jaw -> hollow sub-malar cheeks -> prominent zygomatic cheekbones
                s = (z - 0.675) / 0.190
                rx = 0.136 + 0.038 * (s ** 0.78) - 0.008 * sin(s * pi)
                ry = 0.158 + 0.032 * sin(s * pi * 0.65)
            elif z < 1.035:
                # Cheekbones -> deep orbital sockets -> heavy scarred supraorbital brow -> temples
                s = (z - 0.865) / 0.170
                rx = 0.174 - 0.008 * s
                ry = 0.186 + 0.006 * sin(s * pi)
            else:
                # Forehead tapering cleanly into cranial dome under traveler hood
                s = _smoothstep(1.035, 1.145, z)
                rx = 0.166 * (1.0 - 0.58 * (s ** 1.6))
                ry = 0.184 * (1.0 - 0.56 * (s ** 1.6))

            for j in range(n_segs):
                a = tau * j / n_segs
                ca, sa = cos(a), sin(a)
                px = rx * ca
                py = ry * sa

                if sa < 0.25:
                    fw = _smoothstep(0.25, -0.35, sa)

                    # 1. Deeply recessed orbital sockets centered at (±EYE_X, EYE_Z) = (±0.098, 0.975)
                    for side in (-1.0, 1.0):
                        ex = side * EYE_X
                        d_eye = sqrt(((px - ex) / 0.056) ** 2 + ((z - EYE_Z) / 0.046) ** 2)
                        py += 0.054 * exp(-0.5 * (d_eye / 0.85) ** 2) * fw

                        # 2. Heavy weathered supraorbital brow ridge & glabellar frown furrow
                        brow_z = 1.022 - 0.014 * ((abs(px) - 0.075) / 0.09) ** 2
                        brow = _gauss(px, side * 0.088, 0.056) * _gauss(z, brow_z, 0.022) * fw
                        py -= 0.026 * brow

                        # 3. High chiseled zygomatic cheekbones + gaunt sub-malar hollow beneath!
                        zyg = _gauss(px, side * 0.132, 0.046) * _gauss(z, 0.878, 0.042) * fw
                        py -= 0.020 * zyg
                        px += side * 0.012 * zyg
                        hollow = _gauss(px, side * 0.118, 0.042) * _gauss(z, 0.785, 0.044) * fw
                        py += 0.013 * hollow

                        # 4. Nasolabial fold crease running from alar wing past mouth corner
                        nl_x = side * (0.036 + 0.048 * _clamp((0.835 - z) / 0.11, 0.0, 1.0))
                        nl = _gauss(px, nl_x, 0.011) * _gauss(z, 0.782, 0.046) * fw
                        py += 0.007 * nl

                    # Glabellar frown groove between eyebrows
                    py += 0.008 * _gauss(px, 0.0, 0.012) * _gauss(z, 1.015, 0.028) * fw

                    # Viewer-left vertical brow scar (-X in Blender) + viewer-right lip scar (+X in Blender)!
                    scar_brow = _gauss(px - (-0.076 + 0.014 * ((z - 1.025) / 0.04)), 0.0, 0.0045) * _gauss(z, 1.028, 0.032) * fw
                    scar_lip = _gauss(px - (0.038 - 0.008 * ((z - 0.752) / 0.03)), 0.0, 0.0038) * _gauss(z, 0.756, 0.022) * fw
                    py += (0.0045 * scar_brow + 0.0035 * scar_lip)

                    # 5. Grounded humanoid-amphibious nasal bridge, dorsum, tip & nostril wings
                    bridge = _gauss(px, 0.0, 0.020) * _gauss(z, 0.915, 0.055) * fw
                    tip = _gauss(px, 0.0, 0.028) * _gauss(z, 0.836, 0.028) * fw
                    alae = (_gauss(px, -0.024, 0.015) + _gauss(px, 0.024, 0.015)) * _gauss(z, 0.828, 0.018) * fw
                    py -= (0.026 * bridge + 0.040 * tip + 0.018 * alae)
                    for side in (-1.0, 1.0):
                        nostril = _gauss(px, side * 0.018, 0.008) * _gauss(z, 0.818, 0.008) * fw
                        py += 0.012 * nostril

                    # 6. Sculpted upper lip fullness, recessed oral pocket behind Mouth & chiseled square chin mound
                    up_swell = _gauss(px, 0.0, 0.044) * _gauss(z, 0.750, 0.0075) * fw
                    py -= 0.0085 * up_swell
                    rec_z = _gauss(z, 0.728, 0.010) * _smoothstep(0.742, 0.737, z)
                    oral_rec = _gauss(px, 0.0, 0.040) * rec_z * fw
                    py += 0.026 * oral_rec
                    chin = _gauss(px, 0.0, 0.052) * _gauss(z, 0.688, 0.024) * fw
                    py -= 0.016 * chin

                pts.append((px, py, z))

        for r in range(n_rows):
            for j in range(n_segs):
                jn = (j + 1) % n_segs
                i00 = r * n_segs + j
                i01 = r * n_segs + jn
                i11 = (r + 1) * n_segs + jn
                i10 = (r + 1) * n_segs + j
                q = [pts[i00], pts[i01], pts[i11], pts[i10]]
                cx = 0.25 * sum(p[0] for p in q)
                cy = 0.25 * sum(p[1] for p in q)
                cz = 0.25 * sum(p[2] for p in q)
                polys.append((i00, i01, i11, i10))
                if cy < -0.025 and 0.715 <= cz <= 0.739 and abs(cx) < 0.042 and cy > -0.170:
                    f_tiles.append(T_SCARF_DARK)
                    uvs.extend([(0.35, 0.35), (0.65, 0.35), (0.65, 0.65), (0.35, 0.65)])
                elif cy < -0.025:
                    f_tiles.append(T_SKIN_FACE)
                    for vx, vy, vz in q:
                        u_f = _clamp(0.5 + vx / sx_uv, 0.01, 0.99)
                        v_f = _clamp((vz - z0_uv) / sz_uv, 0.01, 0.99)
                        uvs.append((u_f, v_f))
                else:
                    f_tiles.append(T_SKIN_LIMB)
                    va, vb = r / float(n_rows), (r + 1) / float(n_rows)
                    ua, ub = (j / float(n_segs)) * 2.0 % 1.0, ((j + 1) / float(n_segs)) * 2.0 % 1.0
                    if ub <= ua:
                        ub = 1.0
                    uvs.extend([(ua, va), (ub, va), (ub, vb), (ua, vb)])

        # Cap neck bottom & crown apex cleanly
        for cap_r, is_top in ((0, False), (n_rows, True)):
            base = cap_r * n_segs
            cx_c = sum(pts[base + c][0] for c in range(n_segs)) / n_segs
            cy_c = sum(pts[base + c][1] for c in range(n_segs)) / n_segs
            cz_c = sum(pts[base + c][2] for c in range(n_segs)) / n_segs
            ci = len(pts)
            pts.append((cx_c, cy_c, cz_c))
            for c in range(n_segs):
                cn = (c + 1) % n_segs
                polys.append((ci, base + c, base + cn) if is_top else (ci, base + cn, base + c))
                uvs.extend([(0.5, 0.5), (0.55, 0.5), (0.5, 0.55)])
                f_tiles.append(T_SKIN_LIMB)
        self._add(pts, polys, uvs, T_SKIN_FACE, smooth=True, recalc=True, tile_per_face=f_tiles)

        # Dark shadowed orbital socket cups & oral recess backing (zero light-leaks during blinks/speech!)
        for side in (-1.0, 1.0):
            self.orb((side * EYE_X, EYE_Y + 0.014, EYE_Z), (EYE_R * 1.12, EYE_R * 0.85, EYE_R * 1.10), T_SCARF_DARK, segs=20, rings_n=12)

            # 4 Sleek Flush-Tucked Lateral Temple/Cheek Gill Ridges (|x| <= 0.188 m, >= 40 mm inside Hood at 0.232 m!)
            for g_i in range(4):
                gz = 0.858 + g_i * 0.034
                g_pts = [
                    (side * 0.156, -0.068, gz),
                    (side * 0.174, -0.036, gz + 0.006),
                    (side * 0.185, -0.002, gz + 0.011),
                    (side * 0.182, +0.028, gz + 0.013),
                ]
                self.tube(g_pts, [(0.009, 0.007), (0.010, 0.008), (0.008, 0.006), (0.004, 0.003)], T_SKIN_LIMB, segs=12)
                self.tube(
                    [(side * 0.162, -0.056, gz - 0.007), (side * 0.180, -0.012, gz - 0.001)],
                    0.0032, T_SCARF_DARK, segs=8,
                )

        # Tucked interior dark oral cavity backing strictly behind Mouth (zero poke-through at rest, zero light-leaks when speaking!)
        self.orb((0.0, -0.150, 0.731), (0.042, 0.010, 0.013), T_SCARF_DARK, segs=18, rings_n=10)

    # =========================================================================
    # 4. SPHERICAL WET-CORNEA EYES & CONCENTRIC ANIMATED EYELIDS (UpperLid/LowerLid)
    # =========================================================================
    def build_eyes_and_lids(self):
        for idx, side in ((0, 1.0), (1, -1.0)):
            wc = (side * EYE_X, EYE_Y, EYE_Z)

            # A. Spherical Eyeball (NEVER squashed in scale.y!)
            self.group(f"Eye{idx}", pivot=wc, parent="Head")
            segs, rings_n = 36, 24
            yaw = side * 0.06
            cyaw, syaw = cos(yaw), sin(yaw)
            verts = []
            for r in range(rings_n + 1):
                phi = -pi * 0.5 + pi * r / float(rings_n)
                cp, sp = max(cos(phi), 0.008), sin(phi)
                for j in range(segs):
                    th = tau * j / segs
                    lx, ly, lz = EYE_R * cp * cos(th), EYE_R * cp * sin(th), EYE_R * sp
                    verts.append((wc[0] + lx * cyaw - ly * syaw, wc[1] + lx * syaw + ly * cyaw, wc[2] + lz))
            faces, uvs = [], []
            for r in range(rings_n):
                for j in range(segs):
                    jn = (j + 1) % segs
                    a, b = r * segs + j, r * segs + jn
                    c, d = (r + 1) * segs + jn, (r + 1) * segs + j
                    faces.append((a, b, c, d))
                    for vi in (a, b, c, d):
                        vx, vy, vz = verts[vi]
                        dx, dy, dz = vx - wc[0], vy - wc[1], vz - wc[2]
                        elx = dx * cyaw + dy * syaw
                        ely = -dx * syaw + dy * cyaw
                        if ely < 0.010:
                            u = _clamp(0.5 + elx / (EYE_R * 1.05), 0.02, 0.98)
                            v = _clamp(0.5 + dz / (EYE_R * 1.05), 0.02, 0.98)
                            uvs.append((u, v))
                        else:
                            uvs.append((0.04, 0.50))
            self._add(verts, faces, uvs, T_EYE_IRIS, smooth=True, recalc=True)

            # B. Concentric Upper Eyelid (UpperLid0/1, pivoted at exact eyeball center wc!)
            # Rest margin sits at +14 deg (weary hooded veteran gaze); +0.62 rad blink sweeps down to -21 deg!
            self.group(f"UpperLid{idx}", pivot=wc, parent="Head")
            ul_o, ul_i = [], []
            for ir in range(9):
                v = ir / 8.0  # 0 = lower tarsal lash margin (+14 deg), 1 = deep supraorbital fold (+86 deg)
                phi = (0.24 + 1.26 * v)  # radians above horizontal
                ro, ri = [], []
                for ic in range(21):
                    u = (ic / 20.0) * 2.0 - 1.0  # -1..+1 across horizontal front arc
                    az = u * (0.54 * pi)
                    # Gentle natural arch at center of upper lid
                    phi_eff = phi + 0.06 * (1.0 - u * u) * (1.0 - v) - 0.04 * side * u * (1.0 - v)
                    r_out = EYE_R * (1.13 + 0.04 * sin(v * pi))
                    r_in = EYE_R * 1.03
                    cp, sp = cos(phi_eff), sin(phi_eff)
                    lx_o, ly_o, lz_o = r_out * cp * sin(az), -r_out * cp * cos(az), r_out * sp
                    lx_i, ly_i, lz_i = r_in * cp * sin(az), -r_in * cp * cos(az), r_in * sp
                    ro.append((wc[0] + lx_o, wc[1] + ly_o, wc[2] + lz_o))
                    ri.append((wc[0] + lx_i, wc[1] + ly_i, wc[2] + lz_i))
                ul_o.append(ro)
                ul_i.append(ri)
            self.sheet(ul_o, ul_i, T_SKIN_LIMB, T_SCARF_DARK, smooth=True)
            self.tube(ul_o[0], 0.0032, T_SCARF_DARK, segs=8)

            # C. Concentric Lower Eyelid (LowerLid0/1, pivoted at exact eyeball center wc!)
            # Rest margin sits at -20 deg; -0.28 rad blink sweeps UP to -4 deg, meeting UpperLid cleanly!
            self.group(f"LowerLid{idx}", pivot=wc, parent="Head")
            ll_o, ll_i = [], []
            for ir in range(7):
                v = ir / 6.0
                phi = -(0.35 + 0.95 * v)
                ro, ri = [], []
                for ic in range(21):
                    u = (ic / 20.0) * 2.0 - 1.0
                    az = u * (0.52 * pi)
                    phi_eff = phi - 0.04 * (1.0 - u * u) * (1.0 - v)
                    r_out = EYE_R * (1.12 + 0.03 * sin(v * pi))
                    r_in = EYE_R * 1.03
                    cp, sp = cos(phi_eff), sin(phi_eff)
                    ro.append((wc[0] + r_out * cp * sin(az), wc[1] - r_out * cp * cos(az), wc[2] + r_out * sp))
                    ri.append((wc[0] + r_in * cp * sin(az), wc[1] - r_in * cp * cos(az), wc[2] + r_in * sp))
                ll_o.append(ro)
                ll_i.append(ri)
            self.sheet(ll_o, ll_i, T_SKIN_LIMB, T_SCARF_DARK, smooth=True)
            self.tube(ll_o[0], 0.0026, T_SCARF_DARK, segs=8)

    # =========================================================================
    # 5. HINGED CHAPPED DARK-PLUM LOWER LIP & JAW PAD (child of Head — zero O-ring stretch!)
    # =========================================================================
    def _unrecessed_face_y(self, px: float, z: float) -> float:
        """Exact frontal surface Y of Head without the oral pocket recess so Mouth blends seamlessly."""
        if z < 0.675:
            s = _smoothstep(0.610, 0.675, z)
            rx = 0.112 * (1.0 - s) + 0.136 * s
            ry = 0.110 * (1.0 - s) + 0.158 * s
        else:
            s = (z - 0.675) / 0.190
            rx = 0.136 + 0.038 * (s ** 0.78) - 0.008 * sin(s * pi)
            ry = 0.158 + 0.032 * sin(s * pi * 0.65)
        ca = _clamp(px / max(rx, 1e-4), -0.99, 0.99)
        sa = -sqrt(max(0.0, 1.0 - ca * ca))
        py = ry * sa
        for side in (-1.0, 1.0):
            ex = side * EYE_X
            d_eye = sqrt(((px - ex) / 0.056) ** 2 + ((z - EYE_Z) / 0.046) ** 2)
            py += 0.054 * exp(-0.5 * (d_eye / 0.85) ** 2)
            py -= 0.020 * _gauss(px, side * 0.132, 0.046) * _gauss(z, 0.878, 0.042)
            py += 0.013 * _gauss(px, side * 0.118, 0.042) * _gauss(z, 0.785, 0.044)
            nl_x = side * (0.036 + 0.048 * _clamp((0.835 - z) / 0.11, 0.0, 1.0))
            py += 0.007 * _gauss(px, nl_x, 0.011) * _gauss(z, 0.782, 0.046)
        scar_lip = _gauss(px - (0.038 - 0.008 * ((z - 0.752) / 0.03)), 0.0, 0.0038) * _gauss(z, 0.756, 0.022)
        py += 0.0035 * scar_lip
        py -= 0.0085 * _gauss(px, 0.0, 0.044) * _gauss(z, 0.750, 0.0075)
        py -= 0.016 * _gauss(px, 0.0, 0.052) * _gauss(z, 0.688, 0.024)
        return py

    def build_mouth(self):
        # Pivoted slightly inside jaw at (0.0, -0.155, 0.752) so +rotation.x drops lower lip naturally!
        # Frontal-UV projected 1:1 onto T_SKIN_FACE (Tile 0) matching Head & rill_nano.png's weathered plum lips.
        self.group("Mouth", pivot=(0.0, -0.155, 0.752), parent="Head")
        sx_uv = 0.098 / 0.2292
        sz_uv = 0.4396
        z0_uv = EYE_Z - 0.6944 * sz_uv

        nz_m, na_m = 14, 35
        mouth_rows = []
        for iz in range(nz_m):
            ft = iz / float(nz_m - 1)  # 0 = mentolabial chin crease (0.706), 1 = plum lip parting seam
            row = []
            for ia in range(na_m):
                uf = ia / float(na_m - 1)
                u = uf * 2.0 - 1.0
                px = 0.060 * u
                z_seam = 0.7405 - 0.0042 * (u * u)
                z_bot = 0.706 + 0.006 * (u * u)
                pz = z_bot + (z_seam - z_bot) * ft
                lat_env = sin(uf * pi) ** 0.85
                lip_out = (-0.0062 * sin(ft * pi * 0.88) + 0.0022 * ((1.0 - ft) ** 3)) * lat_env
                tuck_edge = 0.0012 * ((1.0 - lat_env) ** 2)
                py = self._unrecessed_face_y(px, pz) + lip_out + tuck_edge
                row.append((px, py, pz))
            mouth_rows.append(row)

        pts_m = [p for r in mouth_rows for p in r]
        # Sculpted 3D inner lip bevel & dark oral floor tucked cleanly behind top margin (like build_jo.py:920)
        rim_in_start = len(pts_m)
        for ia in range(na_m):
            px0, py0, pz0 = mouth_rows[-1][ia]
            pts_m.append((px0 * 0.90, py0 + 0.009, pz0 - 0.0006))
        floor_start = len(pts_m)
        for ia in range(na_m):
            px0, py0, pz0 = mouth_rows[-1][ia]
            pts_m.append((px0 * 0.76, max(py0 + 0.022, -0.158), pz0 - 0.010))

        faces_m, uvs_m, ftiles_m = [], [], []
        for iz in range(nz_m - 1):
            for ia in range(na_m - 1):
                a, b = iz * na_m + ia, iz * na_m + ia + 1
                c, d = (iz + 1) * na_m + ia + 1, (iz + 1) * na_m + ia
                faces_m.append((a, b, c, d))
                ftiles_m.append(T_SKIN_FACE)
                for vi in (a, b, c, d):
                    vx, _, vz = pts_m[vi]
                    u_f = _clamp(0.5 + vx / sx_uv, 0.01, 0.99)
                    v_f = _clamp((vz - z0_uv) / sz_uv, 0.01, 0.99)
                    uvs_m.append((u_f, v_f))

        top_row0 = (nz_m - 1) * na_m
        for ia in range(na_m - 1):
            u0, u1 = ia / float(na_m - 1), (ia + 1) / float(na_m - 1)
            faces_m.append((top_row0 + ia, top_row0 + ia + 1, rim_in_start + ia + 1, rim_in_start + ia))
            ftiles_m.append(T_SCARF_DARK)
            uvs_m.extend([(u0, 0.85), (u1, 0.85), (u1, 0.55), (u0, 0.55)])
            faces_m.append((rim_in_start + ia, rim_in_start + ia + 1, floor_start + ia + 1, floor_start + ia))
            ftiles_m.append(T_SCARF_DARK)
            uvs_m.extend([(u0, 0.55), (u1, 0.55), (u1, 0.20), (u0, 0.20)])

        self._add(pts_m, faces_m, uvs_m, T_SKIN_FACE, smooth=True, recalc=True, tile_per_face=ftiles_m)

    # =========================================================================
    # 6. SIX STAGGERED ASYMMETRIC MULTI-JOINT ARMS (Arm -> Forearm -> Hand + FreeCAD Tools!)
    # =========================================================================
    def _build_hand_and_cad_tool(self, wr: Vector, side: float, arm_idx: int):
        """Sculpt an anatomical 4-fingered + opposable-thumb hand gripping a FreeCAD galley tool."""
        self.group(f"Hand{arm_idx}", pivot=tuple(wr), parent=f"Forearm{arm_idx}")
        ha = wr + Vector((side * 0.006, -0.018, 0.048))
        hx, hy, hz = ha.x, ha.y, ha.z

        # Calloused olive-jade palm & metacarpal pad
        self.orb((hx, hy, hz), (0.030, 0.024, 0.036), T_SKIN_LIMB, segs=20, rings_n=12, rot_euler=(0.14, side * 0.12, 0.0))
        self.orb((wr.x, wr.y, wr.z + 0.012), (0.025, 0.022, 0.018), T_SKIN_LIMB, segs=16, rings_n=10)

        ux = hx - side * 0.007
        uy = hy - 0.016

        # Four articulated multi-joint fingers curled firmly around tool handle
        for f_i, fz_off in enumerate((0.024, 0.008, -0.008, -0.023)):
            f_len = 1.0 - 0.07 * abs(f_i - 1.2)
            fz = hz + fz_off
            f_pts = [
                (hx + side * 0.022, hy + 0.003, fz),
                (hx + side * 0.026 * f_len, hy - 0.013, fz + 0.002),
                (ux + side * 0.015, uy - 0.014, fz + 0.001),
                (ux - side * 0.011, uy - 0.011, fz - 0.001),
                (ux - side * 0.019, uy + 0.002, fz - 0.002),
            ]
            self.tube(f_pts, [0.0082, 0.0078, 0.0072, 0.0064, 0.0054], T_SKIN_LIMB, segs=10)
            self.orb((ux - side * 0.018, uy - 0.001, fz - 0.002), (0.0038, 0.0040, 0.0042), T_SCARF_DARK, segs=8, rings_n=6)

        # Articulated opposable thumb locking grip across front
        t_pts = [
            (hx - side * 0.020, hy + 0.004, hz - 0.010),
            (hx - side * 0.028, hy - 0.012, hz + 0.008),
            (ux - side * 0.012, uy - 0.017, hz + 0.022),
            (ux + side * 0.008, uy - 0.015, hz + 0.026),
        ]
        self.tube(t_pts, [0.0105, 0.0094, 0.0082, 0.0068], T_SKIN_LIMB, segs=10)

        # Import & mount 6 distinct FreeCAD-modeled hard-surface galley tools oriented cleanly inside each tier's corridor!
        grip_pos = (ux, uy, hz)
        if arm_idx == 0:
            # Lower +X: forged carving fork angled forward toward low counter pass (never pointing up into Mid tier!)
            self.add_cad_obj("principal_rill_fork.obj", grip_pos, rot_euler=(1.16, side * 0.16, 0.10), scale=0.90, tile=T_STEEL, smooth=True)
        elif arm_idx == 1:
            # Lower -X: ex-Navy butcher cleaver angled forward toward low chopping block
            self.add_cad_obj("principal_rill_cleaver.obj", grip_pos, rot_euler=(1.18, side * 0.14, pi * 0.90), scale=0.88, tile=T_STEEL, smooth=False)
        elif arm_idx == 2:
            # Middle +X: hammered copper soup ladle angled forward/outward at chest level
            self.add_cad_obj("principal_rill_ladle.obj", grip_pos, rot_euler=(0.94, side * 0.28, -0.14), scale=0.92, tile=T_COPPER, smooth=True)
        elif arm_idx == 3:
            # Middle -X: long tasting spoon angled forward/outward at chest level
            self.add_cad_obj("principal_rill_spoon.obj", grip_pos, rot_euler=(0.96, side * 0.28, 0.16), scale=0.92, tile=T_STEEL, smooth=True)
        elif arm_idx == 4:
            # Upper +X: compact hammered copper spice canister held high and clear
            self.add_cad_obj("principal_rill_canister.obj", grip_pos, rot_euler=(0.24, side * 0.18, -0.12), scale=0.95, tile=T_COPPER, smooth=True)
        else:
            # Upper -X: slotted galley skimmer/spatula held high and clear in upper outboard corridor
            self.add_cad_obj("principal_rill_spatula.obj", grip_pos, rot_euler=(0.30, side * 0.12, 0.14), scale=0.90, tile=T_STEEL, smooth=False)

    def build_arms(self):
        # 3 Strictly Disjoint Spatial Corridors per side (z = 0.19, 0.32, 0.45; staggered Y = -0.005, +0.065, +0.135)!
        arm_layout = [
            # Lower pair (z=0.190): low downward-forward counter corridor
            (+1.0, (0.358, -0.005, 0.190), (0.445, -0.138, 0.142), (0.358, -0.308, 0.188)),
            (-1.0, (-0.358, -0.005, 0.190), (-0.455, -0.128, 0.136), (-0.368, -0.298, 0.182)),
            # Middle pair (z=0.320): mid-level lateral-forward chest corridor
            (+1.0, (0.372,  0.065, 0.320), (0.552, -0.035, 0.342), (0.520, -0.235, 0.442)),
            (-1.0, (-0.372, 0.065, 0.320), (-0.562, -0.025, 0.334), (-0.535, -0.225, 0.432)),
            # Upper pair (z=0.450): elevated outboard spice/skimmer corridor
            (+1.0, (0.384,  0.135, 0.450), (0.590,  0.078, 0.556), (0.630, -0.062, 0.742)),
            (-1.0, (-0.384, 0.135, 0.450), (-0.600, 0.086, 0.546), (-0.642, -0.052, 0.728)),
        ]

        cuff_centers = []
        for i, (side, sh_t, el_t, wr_t) in enumerate(arm_layout):
            sh, el, wr = Vector(sh_t), Vector(el_t), Vector(wr_t)

            # 1. Arm{i} (shoulder -> elbow): weathered linen sleeve + shoulder wrap
            self.group(f"Arm{i}", pivot=sh_t, parent=None)
            u_dir = (el - sh).normalized()
            self.tube(
                [tuple(sh - u_dir * 0.018), tuple(sh), tuple(sh.lerp(el, 0.50)), tuple(sh.lerp(el, 0.86)), tuple(el)],
                [0.041, 0.043, 0.041, 0.038, 0.035],
                T_LINEN, segs=20,
            )
            # Weathered leather upper-arm strap wrap on select arms for rugged asymmetry
            if i in (0, 3, 4):
                self.torus(tuple(sh.lerp(el, 0.46)), tuple(u_dir), 0.042, 0.0048, T_LEATHER, segs=20, tube_segs=8)
            self.orb(tuple(el), (0.035, 0.034, 0.035), T_SKIN_LIMB, segs=16, rings_n=10)

            # 2. Forearm{i} (elbow -> wrist): rolled cuff + scarred muscular forearm + hammered brass bangles
            self.group(f"Forearm{i}", pivot=el_t, parent=f"Arm{i}")
            f_dir = (wr - el).normalized()
            cuff_p = el.lerp(wr, 0.16)
            cuff_centers.append((side, i // 2, cuff_p))
            self.torus(tuple(cuff_p), tuple(f_dir), 0.039, 0.0085, T_LINEN, segs=22, tube_segs=10)
            self.torus(tuple(cuff_p - f_dir * 0.012), tuple(f_dir), 0.041, 0.0070, T_LINEN, segs=22, tube_segs=8)

            self.tube([
                tuple(el),
                tuple(el.lerp(wr, 0.28) + Vector((side * 0.007, -0.004, 0.0))),
                tuple(el.lerp(wr, 0.62)),
                tuple(wr),
            ], [0.033, 0.035, 0.030, 0.025], T_SKIN_LIMB, segs=20)

            for b_i, b_off in enumerate((0.78, 0.86, 0.93)):
                bc = el.lerp(wr, b_off)
                bn = (f_dir + Vector((side * 0.07 * (b_i - 1), 0.05 * ((b_i % 2) * 2 - 1), 0.0))).normalized()
                self.torus(tuple(bc), tuple(bn), 0.031 - b_i * 0.0008, 0.0048, T_BRASS, segs=22, tube_segs=8)

            # 3. Hand{i} (wrist -> fingers + FreeCAD tool)
            self._build_hand_and_cad_tool(wr, side, i)

        # Verify >= 25 mm center-to-surface cuff clearance across adjacent tiers on each side!
        min_cuff_gap_mm = 1e9
        for s_chk in (-1.0, 1.0):
            side_cuffs = [p for s_v, _, p in cuff_centers if s_v == s_chk]
            for a_idx in range(len(side_cuffs)):
                for b_idx in range(a_idx + 1, len(side_cuffs)):
                    gap_mm = ((side_cuffs[a_idx] - side_cuffs[b_idx]).length - 2.0 * 0.046) * 1000.0
                    min_cuff_gap_mm = min(min_cuff_gap_mm, gap_mm)
        print(f"RILL_CUFF_CLEARANCE min_gap_mm={min_cuff_gap_mm:.1f}", flush=True)
        assert min_cuff_gap_mm >= 25.0, f"Arm cuff clearance {min_cuff_gap_mm:.1f}mm < 25mm!"

    # =========================================================================
    # BLENDER MESH ASSEMBLY, CLOTH MORPH TARGETS & GLB + BLEND EXPORT
    # =========================================================================
    def save(self):
        mats = make_rill_materials()
        created = {}
        total_tris = 0

        order = [
            "Body", "Cloak", "Hood",
            "Head", "Eye0", "Eye1", "UpperLid0", "UpperLid1", "LowerLid0", "LowerLid1", "Mouth",
        ]
        for i in range(6):
            order.extend([f"Arm{i}", f"Forearm{i}", f"Hand{i}"])

        for group_name in order:
            parts = self.groups[group_name]
            vertices, faces, uv_coords, mat_idx, smooth_flags = [], [], [], [], []
            for pts, polys, coords, tile, soft, do_recalc, tile_per_face in parts:
                def _uv_pack(ft, u, v):
                    tx, ty = ft % 4, ft // 4
                    pad = 0.005 if ft == T_SKIN_FACE else 0.022
                    span = 1.0 - 2.0 * pad
                    return ((tx + pad + span * _clamp(u, 0.0, 1.0)) / 4.0, (ty + pad + span * _clamp(v, 0.0, 1.0)) / 3.0)

                if do_recalc:
                    bm = bmesh.new()
                    bm_verts = [bm.verts.new(p) for p in pts]
                    bm_faces, face_tiles = [], []
                    uv_layer = bm.loops.layers.uv.new("UVMap")
                    c_cursor = 0
                    for p_i, poly in enumerate(polys):
                        try:
                            f = bm.faces.new([bm_verts[k] for k in poly])
                        except ValueError:
                            c_cursor += len(poly)
                            continue
                        for loop in f.loops:
                            loop[uv_layer].uv = coords[c_cursor]
                            c_cursor += 1
                        bm_faces.append(f)
                        face_tiles.append(tile_per_face[p_i] if tile_per_face is not None else tile)
                    bmesh.ops.recalc_face_normals(bm, faces=bm_faces)
                    bm.verts.index_update()
                    start = len(vertices)
                    vertices.extend((v.co.x, v.co.y, v.co.z) for v in bm.verts)
                    for f, ft in zip(bm_faces, face_tiles):
                        mi = _tile_mat_index(ft)
                        faces.append(tuple(start + loop.vert.index for loop in f.loops))
                        for loop in f.loops:
                            u, v = loop[uv_layer].uv
                            uv_coords.append(_uv_pack(ft, u, v))
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(f.loops) - 2)
                    bm.free()
                else:
                    start = len(vertices)
                    vertices.extend(pts)
                    c_cursor = 0
                    for p_i, poly in enumerate(polys):
                        ft = tile_per_face[p_i] if tile_per_face is not None else tile
                        mi = _tile_mat_index(ft)
                        faces.append(tuple(start + k for k in poly))
                        for u, v in coords[c_cursor:c_cursor + len(poly)]:
                            uv_coords.append(_uv_pack(ft, u, v))
                        c_cursor += len(poly)
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(poly) - 2)

            mesh = bpy.data.meshes.new(group_name)
            mesh.from_pydata(vertices, [], faces)
            mesh.uv_layers.new(name="UVMap")
            mesh.uv_layers.active.data.foreach_set("uv", [c for pair in uv_coords for c in pair])
            for mat in mats:
                mesh.materials.append(mat)
            mesh.polygons.foreach_set("material_index", mat_idx)
            mesh.polygons.foreach_set("use_smooth", smooth_flags)
            mesh.update()

            obj = bpy.data.objects.new(group_name, mesh)
            obj["credit"] = "Elena Vance — Character Sculptor, Cloth & Rigging Specialist"
            bpy.context.collection.objects.link(obj)
            parent_name = self.parents[group_name]
            piv = self.pivots[group_name]
            if parent_name is not None:
                obj.parent = created[parent_name]
                parent_piv = self.pivots[parent_name]
                obj.location = (piv.x - parent_piv.x, piv.y - parent_piv.y, piv.z - parent_piv.z)
            else:
                obj.location = (piv.x, piv.y, piv.z)

            if group_name == "Cloak":
                _attach_cloth_keys(obj, is_hood=False)
            elif group_name == "Hood":
                _attach_cloth_keys(obj, is_hood=True)
            created[group_name] = obj

        assert created["Head"].data.shape_keys is None, "Head must have 0 shape keys!"
        bpy.context.view_layer.update()
        min_x = min_y = min_z = 1e9
        max_x = max_y = max_z = -1e9
        for obj in created.values():
            mw = obj.matrix_world
            for v in obj.data.vertices:
                wp = mw @ v.co
                min_x, max_x = min(min_x, wp.x), max(max_x, wp.x)
                min_y, max_y = min(min_y, wp.y), max(max_y, wp.y)
                min_z, max_z = min(min_z, wp.z), max(max_z, wp.z)

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        dst_glb = out_dir / "rill.glb"
        dst_blend = out_dir / "rill_v2.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(dst_blend.resolve()), compress=True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(dst_glb.resolve()),
            export_format="GLB",
            export_extras=True,
            export_animations=False,
            export_morph=True,
            export_morph_normal=True,
        )
        if res != {"FINISHED"}:
            raise RuntimeError("glTF export failed for rill")
        print(
            f"RILL_BUILT tris={total_tris} glb={dst_glb.stat().st_size // 1024}KB "
            f"bbox_x=[{min_x:.3f},{max_x:.3f}] bbox_y=[{min_y:.3f},{max_y:.3f}] bbox_z=[{min_z:.3f},{max_z:.3f}]",
            flush=True,
        )


def build_rill():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sculptor = RillSculptor()
    sculptor.build_body()
    sculptor.build_head()
    sculptor.build_cloak_and_hood()
    sculptor.build_eyes_and_lids()
    sculptor.build_mouth()
    sculptor.build_arms()
    sculptor.save()


if __name__ == "__main__":
    build_rill()
