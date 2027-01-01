"""Blender 4.0.2 photorealistic generator for Sol Brega — Freight Steward of Sunday Pay.

Team 2A — Forge Meridian (Priya Nair)

Produces:
  exports/sol.glb   -> Drop-in photorealistic Godot 4.7.2 actor (res://assets/sunday/sol.glb)
  exports/sol.blend -> Full editable Blender 4.0.2 source archive

Coordinate & Runtime Contract (matches current_dev/scripts/sunday_actor.gd & test_sunday_booth.gd):
  - Standard Blender space: -Y is FRONT, +Z is UP, +X is RIGHT (viewer's right after _actor.rotation.y = PI).
  - Hierarchy under root 'Sol':
      Body  (child of Sol,  pivot (0, 0, 0))
      Head  (child of Sol,  pivot (0, 0, 0.62))   -- rigid aged-ivory tusks + right-tusk brass ring (0 blend shapes!)
        Trunk (child of Head, pivot (0, 0, 0) local = (0, 0, 0.62) world) -- 44-pose live trunk from trunk_motion.py
        Eye0  (child of Head, pivot (-0.162, -0.250, 0.365) local = (-0.162, -0.250, 0.985) world)
        Eye1  (child of Head, pivot (+0.162, -0.250, 0.365) local = (+0.162, -0.250, 0.985) world)
        Ear0  (child of Head, pivot (-0.225, +0.020, 0.333) local = (-0.225, +0.020, 0.953) world)
        Ear1  (child of Head, pivot (+0.225, +0.020, 0.333) local = (+0.225, +0.020, 0.953) world)
"""
from collections import defaultdict
from math import acos, atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "packages"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path.cwd()))

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

from trunk_motion import COUNTS, FPS, quads as trunk_quads, surface as trunk_surface

# 4x3 (2048x1536) PBR Atlas Tile Indices from paint_sol.py
T_HIDE = 0       # Registered sol_nano.png Frontal Hide, Merged Brows & Trunk-Bridge X-Scars
T_TRUNK = 1      # Hero Trunk Transverse-Fold Dermis
T_BRASS = 2      # Tarnished Hammered Freight-Steward Brass
T_EAR = 3        # Battle-Nicked Ear Pinna Dermis (60%-thinned veins + scars)
T_EYE = 4        # Recessed Soulful Amber-Gold Elephant Eye (Mat 1 - Wet Cornea)
T_STEEL = 5      # Scratched Dark Titanium / Gunmetal Steel
T_BROW = 6       # Seamless Ash-Charcoal (#625e59) Directional Pachyderm Hide (skull back, lids, hands)
T_LEATHER = 7    # Stitched Weathered Saddle-Leather Freight Bandolier
T_COAT = 8       # Weathered Dark-Charcoal Freight-Steward Work Coat Wool-Twill
T_COLLAR = 9     # Heavy Tattered Taupe-Brown Nomad Travel Hood, Mantle & Cloak Weave
T_IVORY = 10     # Cracked Striated Aged Elephant Ivory Tusks
T_LEDGER = 11    # Stamped Brass Freight-Steward Manifest Clasp & Tally Plate

NECK_Z = 0.62
EYE_X = 0.156
EYE_Y = -0.228
EYE_Z = 0.985
EYE_R = 0.044

EAR_ROOT_X = 0.248
EAR_ROOT_Y = 0.015
EAR_ROOT_Z = 0.968


def _load_image(path: Path, label: str, linear: bool = False):
    if not path.is_file():
        raise FileNotFoundError(f"Missing Sol PBR texture: {path}")
    im = bpy.data.images.load(str(path.resolve()))
    im.name = label
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def make_sol_materials():
    tex_dir = Path("textures")
    albedo_img = _load_image(tex_dir / "sol_albedo.png", "Sol_Albedo", linear=False)
    orm_img = _load_image(tex_dir / "sol_orm.png", "Sol_ORM", linear=True)
    normal_img = _load_image(tex_dir / "sol_normal.png", "Sol_Normal", linear=True)

    # Mat 0: Full 2K Photorealistic PBR (Pachyderm Hide, Ivory, Wool, Leather, Brass, Titanium)
    m0 = bpy.data.materials.new("Sol_PBR")
    m0.use_nodes = True
    nt = m0.node_tree
    bs = nt.nodes.get("Principled BSDF")

    tex_a = nt.nodes.new("ShaderNodeTexImage")
    tex_a.image = albedo_img
    tex_a.location = (-740, 320)
    nt.links.new(tex_a.outputs[0], bs.inputs["Base Color"])

    tex_o = nt.nodes.new("ShaderNodeTexImage")
    tex_o.image = orm_img
    tex_o.location = (-740, 0)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-420, 0)
    nt.links.new(tex_o.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sep.outputs[2], bs.inputs["Metallic"])

    tex_n = nt.nodes.new("ShaderNodeTexImage")
    tex_n.image = normal_img
    tex_n.location = (-740, -320)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-420, -320)
    nmap.inputs["Strength"].default_value = 0.92
    nt.links.new(tex_n.outputs[0], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bs.inputs["Normal"])

    # Mat 1: Soulful Wet Corneal Eye Material (warm amber iris depth + glossy wet cornea)
    m1 = bpy.data.materials.new("Sol_WetEye")
    m1.use_nodes = True
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")

    t1a = nt1.nodes.new("ShaderNodeTexImage")
    t1a.image = albedo_img
    t1a.location = (-680, 220)
    nt1.links.new(t1a.outputs[0], bs1.inputs["Base Color"])
    # Very gentle warm iris sub-luminance so golden iris fibers stay readable under deep brow shade!
    nt1.links.new(t1a.outputs[0], bs1.inputs["Emission Color"])
    bs1.inputs["Emission Strength"].default_value = 0.22
    bs1.inputs["Roughness"].default_value = 0.045
    bs1.inputs["Metallic"].default_value = 0.0
    if "Specular IOR Level" in bs1.inputs:
        bs1.inputs["Specular IOR Level"].default_value = 0.72
    if "Coat Weight" in bs1.inputs:
        bs1.inputs["Coat Weight"].default_value = 1.0
        bs1.inputs["Coat Roughness"].default_value = 0.02

    return [m0, m1]


PAD_UV = 16.0 / 512.0  # Exact 480x480 seamless core alignment with paint_sol.py!


def _atlas_uv(tile: int, u: float, v: float, pad: float = PAD_UV):
    tx, ty = tile % 4, tile // 4
    span = 1.0 - 2.0 * pad
    return ((tx + pad + span * u) / 4.0, (ty + pad + span * v) / 3.0)


def _gauss(x: float, cx: float, rx: float) -> float:
    return exp(-((x - cx) / rx) ** 2)


def _gauss2(x: float, y: float, cx: float, cy: float, rx: float, ry: float) -> float:
    return exp(-((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2)


def _smoothstep(a: float, b: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - a) / max(b - a, 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def _attach_sol_cloth_keys(obj, is_hood: bool = False):
    """Attach 'Flow' and 'Sway' shape keys to Cloak or Hood while keeping Hood strictly <= 0.205 m lateral X!"""
    n_v = len(obj.data.vertices)
    if n_v == 0:
        return
    rest = np.empty((n_v, 3), dtype=np.float64)
    obj.data.vertices.foreach_get("co", rest.ravel())
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    if is_hood:
        # Only billow/sway the lower rear nape drape (y > 0.14, z_loc < 0.26) OUTWARD (+Y) so
        # Hood NEVER approaches Ear0/Ear1 or the skull dome!
        rear_nape = np.clip((y - 0.14) / 0.12, 0.0, 1.0) * np.clip((0.28 - z) / 0.24, 0.0, 1.0)
        pin = rear_nape * rear_nape * (3.0 - 2.0 * rear_nape)
        flow_d = np.column_stack((0.004 * np.sign(x) * pin, 0.020 * pin, 0.004 * pin))
        sway_d = np.column_stack((0.018 * pin, 0.008 * pin * np.sin(x * 8.0), np.zeros_like(z)))
    else:
        z_top, z_bot = float(np.max(z)), float(np.min(z))
        t = np.clip((z_top - z) / max(z_top - z_bot, 0.08), 0.0, 1.0)
        pin = t * t * (3.0 - 2.0 * t)
        ripple = np.sin(x * 14.0 + t * 5.0) * 0.014 * pin
        flow_d = np.column_stack((
            0.022 * np.sign(x) * pin,
            0.062 * pin * (0.45 + 0.55 * np.maximum(0.0, y / 0.28)) + ripple,
            0.014 * pin * t,
        ))
        sway_d = np.column_stack((
            0.052 * pin,
            0.018 * pin * np.sin(x * 9.0 + t * 4.0),
            0.008 * pin * t,
        ))
    obj.shape_key_add(name="Basis")
    fk = obj.shape_key_add(name="Flow", from_mix=False)
    fk.slider_min, fk.slider_max = -1.0, 1.5
    fk.data.foreach_set("co", (rest + flow_d).astype("f4").ravel())
    sk = obj.shape_key_add(name="Sway", from_mix=False)
    sk.slider_min, sk.slider_max = -1.2, 1.2
    sk.data.foreach_set("co", (rest + sway_d).astype("f4").ravel())


def _attach_sol_ear_keys(obj, side_sign: float):
    """Attach 'Flare' (forward attentive pinna cup) and 'Fold' (relaxed outer margin curl) to Ear0/Ear1."""
    n_v = len(obj.data.vertices)
    if n_v == 0:
        return
    rest = np.empty((n_v, 3), dtype=np.float64)
    obj.data.vertices.foreach_get("co", rest.ravel())
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    reach = np.clip(np.abs(x) / 0.34, 0.0, 1.0)
    pin = reach * reach * (3.0 - 2.0 * reach)
    # Flare cups outer pinna forward (-Y in Blender) & lifts upper crest slightly
    flare_d = np.column_stack((
        side_sign * 0.012 * pin,
        -0.048 * pin * (0.65 + 0.35 * np.clip((z + 0.20) / 0.45, 0.0, 1.0)),
        0.018 * pin,
    ))
    fold_d = np.column_stack((
        -side_sign * 0.010 * pin,
        0.022 * pin,
        -0.006 * pin,
    ))
    obj.shape_key_add(name="Basis")
    fl = obj.shape_key_add(name="Flare", from_mix=False)
    fl.slider_min, fl.slider_max = 0.0, 1.2
    fl.data.foreach_set("co", (rest + flare_d).astype("f4").ravel())
    fo = obj.shape_key_add(name="Fold", from_mix=False)
    fo.slider_min, fo.slider_max = 0.0, 1.0
    fo.data.foreach_set("co", (rest + fold_d).astype("f4").ravel())


class SolBuilder:
    """High-resolution organic, nomad-cloth & FreeCAD hard-surface sculptural builder for Sol Brega."""

    def __init__(self):
        self.groups = defaultdict(list)
        self.part = "Body"
        self.origin = Vector((0.0, 0.0, 0.0))
        self.tusk_points = []
        self.skull_verts_world = []
        self._cad_cache = {}

    def group(self, name: str, origin=(0.0, 0.0, 0.0)):
        self.part = name
        self.origin = Vector(origin)

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=True, mat_idx=0, pad=PAD_UV):
        ox, oy, oz = self.origin.x, self.origin.y, self.origin.z
        if abs(ox) > 1e-7 or abs(oy) > 1e-7 or abs(oz) > 1e-7:
            verts = [(p[0] - ox, p[1] - oy, p[2] - oz) for p in verts]
        self.groups[self.part].append((verts, faces, uvs, tile, smooth, recalc, mat_idx, pad))

    def add_cad_obj(self, filename: str, pos, rot_euler=(0.0, 0.0, 0.0), scale=1.0, tile=T_BRASS, smooth=True, track_tusk_z_offset=None):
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
                    fs.append(tuple(int(tok.split("/")[0]) - 1 for tok in line.split()[1:]))
            self._cad_cache[filename] = (vs, fs)

        raw_v, raw_f = self._cad_cache[filename]
        rot = Euler(rot_euler, "XYZ").to_matrix() if isinstance(rot_euler, tuple) else rot_euler
        sc = Vector(scale) if isinstance(scale, (tuple, list)) else Vector((scale, scale, scale))
        tr = Vector(pos)

        verts = []
        min_v, max_v = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
        for v in raw_v:
            lv = Vector((v.x * sc.x, v.y * sc.y, v.z * sc.z))
            min_v = Vector((min(min_v.x, lv.x), min(min_v.y, lv.y), min(min_v.z, lv.z)))
            max_v = Vector((max(max_v.x, lv.x), max(max_v.y, lv.y), max(max_v.z, lv.z)))
            wp = tr + (rot @ lv)
            verts.append((wp.x, wp.y, wp.z))
            if track_tusk_z_offset is not None:
                self.tusk_points.append((wp.x, wp.y, wp.z + track_tusk_z_offset))

        span = Vector((max(max_v.x - min_v.x, 1e-4), max(max_v.y - min_v.y, 1e-4), max(max_v.z - min_v.z, 1e-4)))
        uvs = []
        for poly in raw_f:
            p0, p1, p2 = raw_v[poly[0]], raw_v[poly[1]], raw_v[poly[2]]
            nrm = (p1 - p0).cross(p2 - p0)
            ax, ay, az = abs(nrm.x), abs(nrm.y), abs(nrm.z)
            for idx in poly:
                lv = Vector((raw_v[idx].x * sc.x, raw_v[idx].y * sc.y, raw_v[idx].z * sc.z))
                ux, uy, uz = (lv.x - min_v.x) / span.x, (lv.y - min_v.y) / span.y, (lv.z - min_v.z) / span.z
                uvs.append((ux, uz) if ay >= ax and ay >= az else ((uy, uz) if ax >= az else (ux, uy)))
        self._add(verts, list(raw_f), uvs, tile, smooth=smooth, recalc=False)

    def sheet(self, outer_rows, inner_rows, outer_tile, inner_tile):
        nr, nc = len(outer_rows), len(outer_rows[0])
        verts_o = [tuple(p) for row in outer_rows for p in row]
        verts_i = [tuple(p) for row in inner_rows for p in row]
        fo, uo, fi, ui = [], [], [], []
        for r in range(nr - 1):
            v0, v1 = r / float(nr - 1), (r + 1) / float(nr - 1)
            for c in range(nc - 1):
                u0, u1 = c / float(nc - 1), (c + 1) / float(nc - 1)
                a, b = r * nc + c, r * nc + c + 1
                d, e = (r + 1) * nc + c + 1, (r + 1) * nc + c
                fo.append((a, b, d, e))
                uo.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                fi.append((a, e, d, b))
                ui.extend([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
        self._add(verts_o, fo, uo, outer_tile, smooth=True, recalc=True)
        self._add(verts_i, fi, ui, inner_tile, smooth=True, recalc=True)

    def rings(self, rows, tile, smooth=True, cap_bottom=True, cap_top=True, closed_u=True,
              u_repeat=1.0, v_repeat=1.0, mat_idx=0, pad=PAD_UV):
        m = len(rows) - 1
        n = len(rows[0])
        verts = [tuple(p) for row in rows for p in row]
        faces, uvs = [], []
        col_count = n if closed_u else (n - 1)
        for r in range(m):
            v0 = (r / float(m)) * v_repeat
            v1 = ((r + 1) / float(m)) * v_repeat
            # Wrap within [0, 1] per-face safely to stay inside atlas tile
            v0w = v0 % 1.0
            v1w = v1 % 1.0
            if v1w <= v0w and v1 > v0:
                v1w = 1.0
            for j in range(col_count):
                jn = (j + 1) % n
                u0 = (j / float(col_count)) * u_repeat
                u1 = ((j + 1) / float(col_count)) * u_repeat
                u0w = u0 % 1.0
                u1w = u1 % 1.0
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
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True, mat_idx=mat_idx, pad=pad)

    def lathe(self, profile, tile, segs=40, smooth=True, cx=0.0, cy=0.0,
              cap_bottom=True, cap_top=True, u_repeat=1.0, v_repeat=1.0):
        rows = []
        for item in profile:
            if len(item) == 3:
                z, rx, ry = item
                dy = 0.0
            else:
                z, rx, ry, dy = item
            row = []
            for j in range(segs):
                a = tau * j / segs
                row.append((cx + rx * cos(a), cy + dy + ry * sin(a), z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top,
                   u_repeat=u_repeat, v_repeat=v_repeat)

    def tube(self, pts, r0, tile, r1=None, segs=18, smooth=True, cap=True, rx_scale=1.0, ry_scale=1.0):
        if r1 is None:
            r1 = r0
        vecs = [Vector(p) for p in pts]
        m = len(vecs)
        rows = []
        prev_right = Vector((1.0, 0.0, 0.0))
        for i, p in enumerate(vecs):
            t = i / float(max(m - 1, 1))
            if i == 0:
                tang = (vecs[1] - vecs[0]).normalized()
            elif i == m - 1:
                tang = (vecs[-1] - vecs[-2]).normalized()
            else:
                tang = (vecs[i + 1] - vecs[i - 1]).normalized()
            right = prev_right - tang * prev_right.dot(tang)
            if right.length < 1e-4:
                ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.9 else Vector((1.0, 0.0, 0.0))
                right = ref.cross(tang)
            right.normalize()
            prev_right = right
            up = tang.cross(right).normalized()
            rr = float(r0[i]) if isinstance(r0, (list, tuple)) else (r0 + (r1 - r0) * t)
            row = []
            for j in range(segs):
                a = tau * j / segs
                q = p + right * (rr * rx_scale * cos(a)) + up * (rr * ry_scale * sin(a))
                row.append((q.x, q.y, q.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap, cap_top=cap)

    def box(self, center, half_size, tile, bevel=0.005, rot_euler=(0.0, 0.0, 0.0), smooth=False):
        cx, cy, cz = center
        hx, hy, hz = half_size
        b = min(bevel, hx * 0.42, hy * 0.42, hz * 0.42)
        rot = Matrix.Identity(3)
        if any(abs(r) > 1e-6 for r in rot_euler):
            rot = (
                Matrix.Rotation(rot_euler[2], 3, "Z")
                @ Matrix.Rotation(rot_euler[1], 3, "Y")
                @ Matrix.Rotation(rot_euler[0], 3, "X")
            )
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        for v in bm.verts:
            v.co.x *= hx
            v.co.y *= hy
            v.co.z *= hz
        if b > 1e-4:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=2, affect="EDGES", clamp_overlap=True)
        for v in bm.verts:
            p = rot @ v.co
            v.co = Vector((cx + p.x, cy + p.y, cz + p.z))
        bm.normal_update()
        verts = [(v.co.x, v.co.y, v.co.z) for v in bm.verts]
        faces, uvs = [], []
        for f in bm.faces:
            faces.append(tuple(v.index for v in f.verts))
            n = f.normal
            # Planar box UV projection
            for v in f.verts:
                p = v.co - Vector(center)
                if abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z):
                    u = 0.5 + p.x / max(2.2 * hx, 1e-4)
                    vv = 0.5 + p.z / max(2.2 * hz, 1e-4)
                elif abs(n.x) >= abs(n.z):
                    u = 0.5 + p.y / max(2.2 * hy, 1e-4)
                    vv = 0.5 + p.z / max(2.2 * hz, 1e-4)
                else:
                    u = 0.5 + p.x / max(2.2 * hx, 1e-4)
                    vv = 0.5 + p.y / max(2.2 * hy, 1e-4)
                uvs.append((max(0.0, min(1.0, u)), max(0.0, min(1.0, vv))))
        bm.free()
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True)

    def orb(self, center, radii, tile, segs=24, rings_n=14, rot_euler=(0.0, 0.0, 0.0), smooth=True):
        cx, cy, cz = center
        rx, ry, rz = radii
        rot = Matrix.Identity(3)
        if any(abs(r) > 1e-6 for r in rot_euler):
            rot = (
                Matrix.Rotation(rot_euler[2], 3, "Z")
                @ Matrix.Rotation(rot_euler[1], 3, "Y")
                @ Matrix.Rotation(rot_euler[0], 3, "X")
            )
        rows = []
        for r in range(rings_n + 1):
            phi = -pi * 0.5 + pi * r / float(rings_n)
            cp, sp = cos(phi), sin(phi)
            rs = max(cp, 0.008)
            row = []
            for j in range(segs):
                th = tau * j / segs
                v = rot @ Vector((rx * rs * cos(th), ry * rs * sin(th), rz * sp))
                row.append((cx + v.x, cy + v.y, cz + v.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True)

    def torus(self, center, normal, major_r, minor_r, tile, segs=36, tube_segs=14, smooth=True,
              sx=1.0, sy=1.0):
        c = Vector(center)
        nz = Vector(normal).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(nz.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        nx = ref.cross(nz).normalized()
        ny = nz.cross(nx).normalized()
        verts, faces, uvs = [], [], []
        for i in range(segs):
            a = tau * i / segs
            rad = nx * (sx * cos(a)) + ny * (sy * sin(a))
            ring_c = c + rad * major_r
            rad_u = rad.normalized()
            for j in range(tube_segs):
                b = tau * j / tube_segs
                p = ring_c + rad_u * (minor_r * cos(b)) + nz * (minor_r * sin(b))
                verts.append((p.x, p.y, p.z))
        for i in range(segs):
            inext = (i + 1) % segs
            u0, u1 = i / float(segs), (i + 1) / float(segs)
            for j in range(tube_segs):
                jnext = (j + 1) % tube_segs
                v0, v1 = j / float(tube_segs), (j + 1) / float(tube_segs)
                faces.append((i * tube_segs + j, inext * tube_segs + j,
                              inext * tube_segs + jnext, i * tube_segs + jnext))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True)

    # =========================================================================
    # 1. BODY: Tailored Charcoal Freight-Steward Work Coat + Ribbed Pressure
    #          Collar w/ Brass Ring + Layered Fluted Mantle + Stitched Leather
    #          Harness w/ Triple Brass Buckles + Brass Manifest Clasp
    # =========================================================================
    def build_body(self):
        self.group("Body")

        # --- A. Broad Tailored Freight-Steward Work Coat Torso (z = 0.00 .. 0.565) ---
        # Organic broad pachyderm shoulders with tailored cloth drape folds (NO balloon gloss!)
        z_levels = np.linspace(0.00, 0.565, 36)
        n_ang = 72
        # (z, rx, ry, y_shift)
        torso_prof = [
            (0.000, 0.495, 0.315, 0.015),
            (0.140, 0.515, 0.335, 0.010),
            (0.280, 0.535, 0.348, 0.005),
            (0.365, 0.542, 0.342, 0.000),
            (0.435, 0.505, 0.322, 0.005),
            (0.492, 0.395, 0.278, 0.012),
            (0.535, 0.265, 0.228, 0.012),
            (0.565, 0.205, 0.195, 0.010),
        ]
        zp, rxp, ryp, dyp = zip(*torso_prof)
        rows = []
        for z in z_levels:
            rx = float(np.interp(z, zp, rxp))
            ry = float(np.interp(z, zp, ryp))
            dy = float(np.interp(z, zp, dyp))
            t_z = (z - 0.0) / 0.565
            row = []
            for j in range(n_ang):
                a = tau * j / n_ang
                ca, sa = cos(a), sin(a)
                # Subtle tailored work-coat drape & shoulder fullness (front = -Y where sa < 0)
                front = max(0.0, -sa)
                side = abs(ca)
                drape = (
                    0.007 * sin(a * 6.0 + z * 14.0) * sin(t_z * pi)
                    + 0.005 * cos(a * 11.0 - z * 18.0) * sin(t_z * pi)
                )
                # Broad pectoral chest fullness + subtle center buttoned placket channel
                chest = 0.018 * front * _gauss(z, 0.38, 0.12) * (1.0 - 0.55 * _gauss(ca, 0.0, 0.14))
                # Sturdy rounded deltoid/shoulder swell around z = 0.32..0.46
                shoulder = 0.022 * (side ** 3) * _gauss(z, 0.385, 0.095)
                px = (rx + shoulder + drape) * ca
                py = dy + (ry + chest + drape) * sa
                row.append((px, py, float(z)))
            rows.append(row)
        self.rings(rows, T_COAT, smooth=True, cap_bottom=True, cap_top=True, u_repeat=2.0, v_repeat=1.0)

        # Tailored coat center placket + lapel welt + shoulder yoke piping
        self.box((0.0, -0.342, 0.31), (0.032, 0.012, 0.185), T_COAT, bevel=0.004)
        for s in (-1.0, 1.0):
            # Subtle dark-leather tailored yoke seam sweeping from collar out over shoulders
            yoke_pts = [
                (s * 0.145, -0.220, 0.530),
                (s * 0.255, -0.242, 0.502),
                (s * 0.385, -0.195, 0.468),
                (s * 0.495, -0.065, 0.425),
                (s * 0.518,  0.095, 0.415),
            ]
            self.tube(yoke_pts, 0.010, T_COLLAR, 0.009, segs=10)
            # Subtle coat front lapel V-seam flanking the center placket
            lapel_pts = [
                (s * 0.120, -0.225, 0.532),
                (s * 0.155, -0.305, 0.455),
                (s * 0.095, -0.345, 0.365),
                (s * 0.036, -0.352, 0.265),
            ]
            self.tube(lapel_pts, 0.008, T_COLLAR, 0.006, segs=10)

        # --- B. Heavy Nomad Collar Scarf & Throat Stem (outer shoulder crest strictly z <= 0.600 m!) ---
        # Replaces old 0.77m sci-fi accordion wings so Ear0/1 (z_world >= 0.728 m) have >120 mm vertical clearance!
        self.lathe([
            (0.515, 0.218, 0.202, 0.004),
            (0.562, 0.196, 0.184, 0.002),
            (0.610, 0.178, 0.168, 0.000),
            (0.658, 0.164, 0.156, -0.002),
        ], T_BROW, segs=44)
        for j in range(2):
            sc_rows = []
            for t in np.linspace(0.0, 1.0, 9):
                bulge = sin(pi * t)
                ring = []
                for k in range(48):
                    a = tau * k / 48
                    ca, sa = cos(a), sin(a)
                    front = max(0.0, -sa)
                    rx = 0.232 - 0.016 * j + 0.010 * bulge
                    ry = 0.214 - 0.014 * j + 0.010 * bulge
                    zh = min(0.600, 0.508 + 0.032 * j + 0.045 * t - 0.036 * (front ** 1.3) * (1.0 - 0.4 * t))
                    ring.append((rx * ca, ry * sa - 0.005 * front, zh))
                sc_rows.append(ring)
            self.rings(sc_rows, T_COLLAR if j == 0 else T_COAT, smooth=True, cap_bottom=True, cap_top=True, u_repeat=2.0)

        # Tarnished brass collar seal ring at z = 0.568 (strictly <= 0.600 m!)
        self.torus((0.0, 0.000, 0.568), (0.0, 0.0, 1.0), 0.214, 0.012, T_BRASS, segs=48, tube_segs=12, sx=1.03, sy=0.96)

        # --- D. Stitched Saddle-Leather Freight Harness Straps w/ Triple Brass Buckles ---
        # Matches sol.png's iconic twin chest harness straps + triple brass horizontal buckle bars + outer steel clasps!
        for s in (-1.0, 1.0):
            # Sculpted flat-beveled vertical stitched saddle-leather strap curving naturally over the tailored coat!
            strap_spine = [
                (s * 0.258, -0.312, 0.160),
                (s * 0.264, -0.332, 0.260),
                (s * 0.270, -0.336, 0.345),
                (s * 0.272, -0.320, 0.420),
                (s * 0.272, -0.272, 0.482),
                (s * 0.266, -0.182, 0.518),
                (s * 0.258, -0.055, 0.525),
                (s * 0.252,  0.110, 0.502),
                (s * 0.248,  0.255, 0.410),
                (s * 0.244,  0.318, 0.220),
            ]
            strap_rows = []
            # Cross-section profile around strap (width = 0.098m, thickness = 0.024m, beveled edges)
            # Ordered so u=0..1 spans across the front face (putting Tile 7's double stitching cleanly along strap edges!)
            prof_uv = [
                (-0.50,  0.00, 0.00),
                (-0.46,  0.48, 0.06),
                (-0.34,  0.54, 0.16),
                ( 0.00,  0.58, 0.50),
                ( 0.34,  0.54, 0.84),
                ( 0.46,  0.48, 0.94),
                ( 0.50,  0.00, 1.00),
                ( 0.44, -0.46, 0.94),
                ( 0.00, -0.48, 0.50),
                (-0.44, -0.46, 0.06),
            ]
            w_strap = 0.096
            t_strap = 0.026
            svecs = [Vector(p) for p in strap_spine]
            for idx_s, p in enumerate(svecs):
                if idx_s == 0:
                    tang = (svecs[1] - svecs[0]).normalized()
                elif idx_s == len(svecs) - 1:
                    tang = (svecs[-1] - svecs[-2]).normalized()
                else:
                    tang = (svecs[idx_s + 1] - svecs[idx_s - 1]).normalized()
                # Width axis stays mostly along +X (slightly following chest contour)
                right = Vector((1.0, s * 0.18, 0.0)).normalized()
                right = (right - tang * right.dot(tang)).normalized()
                out_n = right.cross(tang).normalized()
                # Ensure out_n points outward (front -Y on front of chest)
                if idx_s < 5 and out_n.y > 0:
                    out_n = -out_n
                row = []
                for ux, oy, _ in prof_uv:
                    q = p + right * (ux * w_strap) + out_n * (oy * t_strap)
                    row.append((q.x, q.y, q.z))
                strap_rows.append(row)

            # Build strap mesh with custom UV mapping so stitching runs cleanly along front edges!
            verts_s = [pt for row in strap_rows for pt in row]
            m_s = len(strap_rows) - 1
            n_s = len(prof_uv)
            faces_s, uvs_s = [], []
            for r in range(m_s):
                v0, v1 = r / float(m_s), (r + 1) / float(m_s)
                for j in range(n_s):
                    jn = (j + 1) % n_s
                    u0, u1 = prof_uv[j][2], prof_uv[jn][2]
                    a, b = r * n_s + j, r * n_s + jn
                    c, d = (r + 1) * n_s + jn, (r + 1) * n_s + j
                    faces_s.append((a, b, c, d))
                    uvs_s.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            self._add(verts_s, faces_s, uvs_s, T_LEATHER, smooth=True, recalc=True)

            # Upper beveled stitched leather strap-head cuff & hammered-brass grommet rivet (matching top of straps in sol.png!)
            self.box((s * 0.272, -0.292, 0.468), (0.052, 0.020, 0.032), T_LEATHER,
                     bevel=0.006, rot_euler=(0.48, 0.0, s * 0.16), smooth=True)
            self.orb((s * 0.272, -0.312, 0.468), (0.011, 0.008, 0.011), T_BRASS, segs=14, rings_n=8)

            # TRIPLE HAMMERED-BRASS CARGO-CINCH BUCKLE BARS wrapping cleanly around each front harness strap!
            for b_k, (bz, by, tilt_x) in enumerate([
                (0.415, -0.332, 0.22),
                (0.372, -0.344, 0.10),
                (0.328, -0.348, 0.02),
            ]):
                # Main horizontal hammered-brass buckle bar
                self.box((s * 0.271, by, bz), (0.060, 0.016, 0.0125), T_BRASS,
                         bevel=0.0045, rot_euler=(tilt_x, 0.0, s * 0.18), smooth=True)
                # Brushed-titanium center buckle tongue pin & end-rivets
                self.box((s * 0.271, by - 0.014, bz), (0.010, 0.005, 0.014), T_STEEL,
                         bevel=0.002, rot_euler=(tilt_x, 0.0, s * 0.18), smooth=True)
                for es in (-1.0, 1.0):
                    self.orb((s * 0.271 + es * 0.049, by - 0.011, bz), (0.006, 0.005, 0.006),
                             T_BRASS, segs=10, rings_n=6)

            # Diagonal Brushed-Titanium Quick-Release Harness Tension Clasp off outer strap edge (honoring sol.png pins!)
            p_in = (s * 0.318, -0.302, 0.448)
            p_out = (s * 0.432, -0.242, 0.398)
            self.tube([p_in, p_out], 0.0105, T_STEEL, 0.0068, segs=12)
            self.orb(p_in, (0.014, 0.014, 0.014), T_BRASS, segs=12, rings_n=8)
            self.orb(p_out, (0.010, 0.010, 0.010), T_STEEL, segs=10, rings_n=6)
            # Secondary lower outer brass tension lug
            self.orb((s * 0.465, -0.228, 0.320), (0.011, 0.008, 0.011), T_STEEL, segs=10, rings_n=6)

        # --- E. Diagonal Freight-Ledger Bandolier + FreeCAD Manifest Clasp ---
        band_pts = [
            (-0.335, -0.255, 0.145),
            (-0.185, -0.345, 0.275),
            ( 0.000, -0.362, 0.398),
            ( 0.175, -0.315, 0.495),
            ( 0.255, -0.145, 0.535),
        ]
        self.tube(band_pts, 0.022, T_LEATHER, 0.020, segs=12, rx_scale=1.6, ry_scale=0.55)
        self.add_cad_obj(
            "principal_sol_manifest_clasp.obj",
            pos=(0.0, -0.365, 0.402),
            rot_euler=(0.14, 0.0, -0.46),
            scale=0.88,
            tile=T_BRASS,
            smooth=False,
        )

    def build_cloak_and_hood(self):
        """Heavy tattered taupe-brown nomad travel Cloak (shoulder crest <= 0.595 m) + narrow vertical
        inboard Hood (|x| <= 0.198 m, strictly inside Ear0/1 roots so ears have >= 40 mm full clearance!)."""
        # 1. Cloak (pivot (0, 0, 0)): heavy tattered nomad travel cloak & shoulder mantle
        self.group("Cloak", origin=(0.0, 0.0, 0.0))
        co_o, co_i = [], []
        n_v, n_u = 22, 46
        for iv in range(n_v):
            v = iv / float(n_v - 1)  # 0 = lower tattered hem, 1 = shoulder/collar seam (<= 0.585 m!)
            ro, ri = [], []
            for iu in range(n_u):
                u = iu / float(n_u - 1)
                a = -0.34 * pi + u * (1.68 * pi)
                ca, sa = cos(a), sin(a)
                back_w = max(0.0, sa)
                flank_w = abs(ca)

                arm_arch = 0.22 * (max(0.0, flank_w - 0.65) / 0.35) ** 1.5 * (1.0 - 0.65 * back_w)
                tatter = 0.018 * sin(u * 31.0 + 0.7) * ((1.0 - v) ** 1.7)
                z_bot = 0.015 + arm_arch + 0.08 * max(0.0, -sa) + tatter
                # Strictly clamp shoulder mantle outer crest <= 0.585 m (well below 0.615 m limit!)
                z_top = min(0.585, 0.555 + 0.022 * back_w - 0.038 * flank_w)
                z_pt = z_bot + (z_top - z_bot) * v

                pleat = (0.015 * sin(u * 20.0 + v * 1.4) + 0.008 * cos(u * 35.0)) * ((1.0 - 0.55 * v) ** 0.8)
                rx = (0.245 + 0.325 * (1.0 - 0.42 * v)) * (0.85 + 0.15 * flank_w) + pleat
                ry = (0.225 + 0.155 * (1.0 - 0.38 * v)) + pleat
                px = rx * ca
                py = ry * sa + 0.032 * back_w * (1.0 - 0.25 * v)
                ro.append((px, py, z_pt))
                ri.append((px * 0.975, py - 0.008 * (1.0 if sa >= 0 else -1.0), z_pt + 0.002))
            co_o.append(ro)
            co_i.append(ri)
        self.sheet(co_o, co_i, T_COLLAR, T_COAT)

        # Front vertical tattered nomad cloak panels draping down Sol's outer chest (|x| = 0.175..0.385, z <= 0.580 m!)
        # Matches sol_nano.png's iconic vertical brown cloak folds framing his tusks & trunk!
        for s in (-1.0, 1.0):
            fo_o, fo_i = [], []
            for iv in range(16):
                v = iv / 15.0  # 0 = bottom hem (z=0.02), 1 = collar/temple join (z=0.575)
                ro, ri = [], []
                for iu in range(12):
                    u = iu / 11.0  # 0 = inner frayed edge (|x|~0.175), 1 = outer shoulder drape (|x|~0.365)
                    px = s * (0.172 + u * (0.195 - 0.045 * v))
                    zh = 0.020 + v * (0.560 - 0.035 * u)
                    pleat = 0.010 * sin(u * pi * 3.0 + v * 2.0)
                    py = -0.345 + 0.065 * (u ** 1.3) + 0.095 * (v ** 1.6) + pleat
                    ro.append((px, py, zh))
                    ri.append((px, py + 0.010, zh + 0.002))
                fo_o.append(ro)
                fo_i.append(ri)
            self.sheet(fo_o, fo_i, T_COLLAR, T_COAT)

        # 2. Hood (pivot (0, 0, NECK_Z)): 100% Closed Top & Rear Nomad Cowl w/ Wide Open Lateral Ear Archways!
        # Covers crown & rear occiput cleanly down into Cloak nape (r_inner >= r_skull + 0.028 m, r_outer >= r_skull + 0.046 m)
        # while arching >= 55 mm clear around Ear0 & Ear1 so ears sit 100% outside and flap freely!
        self.group("Hood", origin=(0.0, 0.0, NECK_Z))

        # Build rotated skull envelope (rest + relative head turns since Hood tracks ~55% of Head in sunday_actor.gd)
        base_sk = np.asarray(self.skull_verts_world[::2], dtype=np.float64)
        env_clouds = [base_sk]
        piv_np = np.array([0.0, 0.0, NECK_Z], dtype=np.float64)
        rel = base_sk - piv_np
        for dyaw in (-0.20, 0.20):
            cy_r, sy_r = cos(dyaw), sin(dyaw)
            rx = rel[:, 0] * cy_r - rel[:, 1] * sy_r
            ry = rel[:, 0] * sy_r + rel[:, 1] * cy_r
            env_clouds.append(piv_np + np.column_stack((rx, ry, rel[:, 2])))
        for dpitch in (-0.11, 0.11):
            cp_r, sp_r = cos(dpitch), sin(dpitch)
            ry = rel[:, 1] * cp_r - rel[:, 2] * sp_r
            rz = rel[:, 1] * sp_r + rel[:, 2] * cp_r
            env_clouds.append(piv_np + np.column_stack((rel[:, 0], ry, rz)))
        skull_env = np.vstack(env_clouds)[::2]

        ns, naz = 26, 84
        z_apex_in = 1.340
        y_apex = 0.010
        wall_th = 0.0195

        inner_grid = np.zeros((ns, naz, 3), dtype=np.float64)
        outer_grid = np.zeros((ns, naz, 3), dtype=np.float64)

        for j in range(naz):
            az = tau * j / float(naz)
            ca, sa = cos(az), sin(az)

            # Rear cowl sweep (sa > 0.22 -> y > +0.08 m, >= 52 mm behind Ear0/1!) drops smoothly to z=0.545 m
            # so by sa >= 0.42 (y >= +0.135 m) the ENTIRE rear occiput & neck are 100% covered down into Cloak nape!
            back_w = _smoothstep(0.22, 0.43, sa)
            front_w = max(0.0, -sa)
            temple_flap = 0.215 * (front_w ** 1.65) * _gauss(abs(ca), 0.52, 0.22)
            center_brow = 0.088 * (front_w ** 1.80) * _gauss(ca, 0.0, 0.36)
            z_rim_open = 1.284 - center_brow - temple_flap
            tatter_back = 0.008 * sin(az * 13.0 + 0.6) * back_w
            z_hem = z_rim_open * (1.0 - back_w) + (0.545 + tatter_back) * back_w

            # Base target horizontal radii at hem (before exact 3D skull clearance enforcement)
            rx_hem = 0.215 * (1.0 - back_w) + 0.308 * back_w
            ry_hem = (0.268 if sa < 0 else 0.265) * (1.0 - back_w) + 0.278 * back_w

            for ir in range(ns):
                s = ir / float(ns - 1)
                if ir == 0:
                    p_in = np.array([0.0, y_apex, z_apex_in], dtype=np.float64)
                    n_out = np.array([0.0, 0.0, 1.0], dtype=np.float64)
                else:
                    r_frac = sin(s * pi * 0.5)
                    # Dome stays high across top crown before curving down rear occiput / brow
                    z_pow = 1.55 * (1.0 - 0.25 * back_w)
                    pz = z_apex_in - (z_apex_in - z_hem) * (s ** z_pow)
                    # Gentle outward rear drape flare near collar nape
                    nape_flare = 1.0 + 0.10 * back_w * (_smoothstep(0.76, 0.55, pz))
                    px = rx_hem * r_frac * ca * nape_flare
                    py = y_apex * (1.0 - r_frac) + (ry_hem * r_frac * sa * nape_flare) + 0.026 * back_w * (s ** 1.4)
                    p_in = np.array([px, py, pz], dtype=np.float64)

                    c_ref = np.array([0.0, -0.008, min(1.065, max(0.635, pz))], dtype=np.float64)
                    diff = p_in - c_ref
                    n_len = float(np.linalg.norm(diff))
                    n_out = diff / max(n_len, 1e-6)

                inner_grid[ir, j] = p_in
                outer_grid[ir, j] = p_in + n_out * wall_th

        # Enforce strict 3D ray-cone clearance: r_hood_inner >= r_skull + 0.029 m and r_hood_outer >= r_skull + 0.0485 m!
        c_sk_all = np.column_stack((np.zeros(len(skull_env)), np.full(len(skull_env), -0.008), np.clip(skull_env[:, 2], 0.64, 0.96)))
        r_sk_all = np.linalg.norm(skull_env - c_sk_all, axis=1)
        u_sk_all = (skull_env - c_sk_all) / np.maximum(r_sk_all[:, None], 1e-6)

        def _clamp_sol_hood_inner(grid_3d, min_margin):
            flat = grid_3d.reshape(-1, 3)
            dists_e = np.sqrt(((flat[:, None, :] - skull_env[None, :, :]) ** 2).sum(axis=2))
            min_de = dists_e.min(axis=1)
            for k in range(len(flat)):
                cz = min(0.96, max(0.64, float(flat[k, 2])))
                c_ref = np.array([0.0, -0.008, cz], dtype=np.float64)
                diff = flat[k] - c_ref
                r_cur = float(np.linalg.norm(diff))
                n_dir = diff / max(r_cur, 1e-6) if r_cur > 1e-5 else np.array([0.0, 0.0, 1.0])
                cone = (u_sk_all @ n_dir > 0.972) & (np.abs(c_sk_all[:, 2] - cz) < 0.045)
                r_req = (float(r_sk_all[cone].max()) + min_margin) if np.any(cone) else 0.0
                push = max(0.0, min_margin - float(min_de[k]), r_req - r_cur)
                if push > 0.0:
                    flat[k] = flat[k] + n_dir * push

        _clamp_sol_hood_inner(inner_grid, 0.0300)
        for _ in range(2):
            inner_grid[1:-1] = 0.60 * inner_grid[1:-1] + 0.20 * np.roll(inner_grid[1:-1], 1, axis=1) + 0.20 * np.roll(inner_grid[1:-1], -1, axis=1)
            inner_grid[0] = inner_grid[0].mean(axis=0)
        _clamp_sol_hood_inner(inner_grid, 0.0285)

        flat_in = inner_grid.reshape(-1, 3)
        for k in range(len(flat_in)):
            cz = min(0.96, max(0.64, float(flat_in[k, 2])))
            c_ref = np.array([0.0, -0.008, cz], dtype=np.float64)
            diff = flat_in[k] - c_ref
            nl = float(np.linalg.norm(diff))
            n_dir = diff / max(nl, 1e-6) if nl > 1e-5 else np.array([0.0, 0.0, 1.0])
            az_k = tau * (k % naz) / float(naz)
            ir_k = k // naz
            s_k = ir_k / float(ns - 1)
            pleat = (0.0055 * sin(az_k * 9.0 + s_k * 3.0) + 0.003 * cos(az_k * 17.0)) * sin(s_k * pi) * max(0.25, sin(az_k))
            outer_grid[ir_k, k % naz] = flat_in[k] + n_dir * (wall_th + max(0.0, pleat))
        outer_grid[0] = outer_grid[0].mean(axis=0)

        # Stitch closed watertight manifold: single apex vertex + rings 1..ns-1 for outer & inner + rolled hem!
        verts_hood = [tuple(outer_grid[0, 0])]
        for ir in range(1, ns):
            for j in range(naz):
                verts_hood.append(tuple(outer_grid[ir, j]))
        in_apex_idx = len(verts_hood)
        verts_hood.append(tuple(inner_grid[0, 0]))
        for ir in range(1, ns):
            for j in range(naz):
                verts_hood.append(tuple(inner_grid[ir, j]))

        def _h_out(ir, j):
            return 0 if ir == 0 else 1 + (ir - 1) * naz + (j % naz)

        def _h_in(ir, j):
            return in_apex_idx if ir == 0 else in_apex_idx + 1 + (ir - 1) * naz + (j % naz)

        def _dome_uv(ir, j):
            r_uv = 0.46 * (ir / float(ns - 1))
            a_uv = tau * (j % naz) / float(naz)
            return (0.5 + r_uv * cos(a_uv), 0.5 + r_uv * sin(a_uv))

        faces_out, uvs_out = [], []
        faces_in, uvs_in = [], []
        for j in range(naz):
            jn = (j + 1) % naz
            faces_out.append((_h_out(0, 0), _h_out(1, j), _h_out(1, jn)))
            uvs_out.extend([(0.5, 0.5), _dome_uv(1, j), _dome_uv(1, jn)])
            faces_in.append((_h_in(0, 0), _h_in(1, jn), _h_in(1, j)))
            uvs_in.extend([(0.5, 0.5), _dome_uv(1, jn), _dome_uv(1, j)])

        for ir in range(1, ns - 1):
            for j in range(naz):
                jn = (j + 1) % naz
                faces_out.append((_h_out(ir, j), _h_out(ir + 1, j), _h_out(ir + 1, jn), _h_out(ir, jn)))
                uvs_out.extend([_dome_uv(ir, j), _dome_uv(ir + 1, j), _dome_uv(ir + 1, jn), _dome_uv(ir, jn)])
                faces_in.append((_h_in(ir, j), _h_in(ir, jn), _h_in(ir + 1, jn), _h_in(ir + 1, j)))
                uvs_in.extend([_dome_uv(ir, j), _dome_uv(ir, jn), _dome_uv(ir + 1, jn), _dome_uv(ir + 1, j)])

        # Stitch outer-to-inner hem around s=1 (ir = ns - 1)
        for j in range(naz):
            jn = (j + 1) % naz
            u0, u1 = j / float(naz), (j + 1) / float(naz)
            faces_out.append((_h_out(ns - 1, j), _h_in(ns - 1, j), _h_in(ns - 1, jn), _h_out(ns - 1, jn)))
            uvs_out.extend([(u0, 0.04), (u0, 0.08), (u1, 0.08), (u1, 0.04)])

        self._add(verts_hood, faces_out, uvs_out, T_COLLAR, smooth=True, recalc=True)
        self._add(verts_hood, faces_in, uvs_in, T_COAT, smooth=True, recalc=True)

        # Rolled frayed cloth rim along the entire perimeter hem (closed loop)
        hem_loop = [tuple(0.55 * outer_grid[ns - 1, j] + 0.45 * inner_grid[ns - 1, j]) for j in range(naz)]
        hem_loop.append(hem_loop[0])
        self.tube(hem_loop, 0.0085, T_COLLAR, 0.0085, segs=10, cap=False)

    # =========================================================================
    # 2. HEAD: Sculpted Weathered Pachyderm Cranium + Integrated Brow Ridges +
    #          Deep Recessed Orbits & Wrinkled Eyelids + Seamless Trunk-Root &
    #          Ear-Root Folds + Rigid Striated Aged-Ivory Tusks + Brass Ring
    # =========================================================================
    def build_head(self):
        self.group("Head")

        # --- A. Continuous Sculpted Pachyderm Cranium & Face (z = 0.625 .. 1.292 world) ---
        # Stored in Head-local coords (z_local = z_world - NECK_Z)
        n_v = 72
        n_u = 96
        z_world_vals = np.linspace(0.628, 1.292, n_v)

        # Base profile (z_world, rx, ry, y_center) — organically rounded elephant cranium & warm full cheeks!
        head_prof = [
            (0.628, 0.168, 0.162,  0.002),  # neck base entering pressure collar
            (0.695, 0.194, 0.186, -0.006),  # throat / lower jaw
            (0.765, 0.236, 0.218, -0.022),  # broad warm jowls
            (0.845, 0.268, 0.244, -0.030),  # full lower cheek / tusk pouch level
            (0.915, 0.276, 0.252, -0.034),  # broad sculpted malar cheeks (honors sol.png!)
            (0.985, 0.256, 0.245, -0.030),  # orbital / eye socket level
            (1.065, 0.244, 0.242, -0.026),  # heavy supraorbital brow ridge level
            (1.135, 0.232, 0.226, -0.016),  # softly curved temples & forehead
            (1.192, 0.208, 0.200, -0.006),  # gentle organic cranial dome transition
            (1.238, 0.166, 0.160,  0.002),  # rounded upper dome curve
            (1.274, 0.104, 0.100,  0.006),
            (1.296, 0.044, 0.042,  0.008),
            (1.304, 0.014, 0.014,  0.008),  # crown apex
        ]
        zhp, rxhp, ryhp, dyhp = zip(*head_prof)

        rows = []
        brow_face_flags = []
        for iv, zw in enumerate(z_world_vals):
            rx = float(np.interp(zw, zhp, rxhp))
            ry = float(np.interp(zw, zhp, ryhp))
            dy = float(np.interp(zw, zhp, dyhp))
            row = []
            for iu in range(n_u):
                a = tau * iu / n_u
                ca, sa = cos(a), sin(a)
                # Base point on ellipsoid cross-section (-Y is FRONT where sa < 0)
                x = rx * ca
                y = dy + ry * sa
                z = zw

                front = max(0.0, -sa)
                abs_x = abs(x)

                # 1. Twin broad pachyderm cranial parietal bosses (honors Sol's noble flat-topped dome!)
                if zw > 1.15:
                    boss = 0.020 * _gauss2(abs_x, zw, 0.115, 1.245, 0.085, 0.048)
                    z += boss * (0.5 + 0.5 * _smoothstep(1.16, 1.24, zw))

                # 2. Deeply sculpted horizontal forehead wisdom wrinkles (replaces 3 painted black lines!)
                if front > 0.25 and 1.105 < zw < 1.265:
                    env_f = front * _gauss(abs_x, 0.0, 0.175) * _smoothstep(1.105, 1.135, zw) * _smoothstep(1.265, 1.235, zw)
                    # Gentle organic downward arch in the middle of each furrow
                    z_eff = zw + 0.008 * _gauss(abs_x, 0.0, 0.075)
                    furrow = 0.0
                    for fz in (1.148, 1.178, 1.208, 1.235):
                        # Recessed groove + slightly puffed dermal cushion right above & below
                        furrow -= 0.0095 * _gauss(z_eff, fz, 0.0068)
                        furrow += 0.0038 * _gauss(z_eff, fz + 0.011, 0.0075)
                    y -= furrow * env_f  # negative furrow pushes groove inward (+Y)

                # 3. Integrated Heavy Organic Supraorbital Brow Ridges (NO floating rubber sausages!)
                # Sweeps seamlessly from glabella over both eyes out to the lateral temporal bone
                brow_arch_z = 1.072 + 0.012 * _gauss(abs_x, 0.145, 0.075) - 0.024 * _smoothstep(0.175, 0.245, abs_x)
                brow_bump = (
                    0.056 * _gauss2(abs_x, zw, 0.145, brow_arch_z, 0.092, 0.036)
                    + 0.022 * _gauss2(abs_x, zw, 0.065, 1.088, 0.065, 0.032)
                ) * (front ** 1.2)
                y -= brow_bump
                # Subtle organic vertical corrugation along the brow ridge
                y += 0.0032 * sin(abs_x * 68.0) * _gauss2(abs_x, zw, 0.145, brow_arch_z, 0.080, 0.026) * front

                # 4. Deeply Recessed Orbital Eye Sockets (cradling Eye0 & Eye1 organically!)
                # Center at (EYE_X, EYE_Z) = (0.162, 0.985)
                eye_d2 = ((abs_x - EYE_X) / 0.068) ** 2 + ((zw - EYE_Z) / 0.058) ** 2
                if front > 0.2 and eye_d2 < 3.5:
                    socket_carve = 0.068 * exp(-eye_d2 * 1.15) * (front ** 1.1)
                    y += socket_carve  # push inward (+Y) to form a true deep orbital cavity!

                # 5. Sculpted Broad Cheek / Malar Pads softening seamlessly into BOTH Trunk & Ears!
                cheek_pad = 0.040 * _gauss2(abs_x, zw, 0.195, 0.895, 0.078, 0.062) * (front ** 0.75)
                y -= cheek_pad * 0.65
                x += (1.0 if x >= 0 else -1.0) * cheek_pad * 0.62
                # Under-eye tear-trough bag & crow's-feet softening ridge below the orbital socket
                lower_lid_bag = 0.015 * _gauss2(abs_x, zw, EYE_X + 0.010, EYE_Z - 0.066, 0.062, 0.020) * front
                y -= lower_lid_bag

                # 6. Seamless Muscular Nasal Bridge & Trunk-Root Flare (embracing trunk_motion Ring 0 at (0,-0.228,1.104)!)
                # Projects forward seamlessly around x in [-0.115, +0.115], z in [0.96, 1.16]
                trunk_flare = (
                    0.068 * _gauss2(abs_x, zw, 0.0, 1.075, 0.118, 0.088)
                    + 0.036 * _gauss2(abs_x, zw, 0.0, 0.965, 0.105, 0.075)
                ) * (front ** 1.35)
                y -= trunk_flare

                # 6b. Sculpted Trunk-Bridge X-Scars matching sol_nano.png!
                if front > 0.45 and 0.88 < zw < 1.02 and abs_x < 0.085:
                    d_x1 = abs((x - 0.005) * 0.72 + (zw - 0.945) * 0.69)
                    d_x2 = abs((x + 0.008) * 0.68 - (zw - 0.938) * 0.73)
                    x_scar = (exp(-((d_x1 / 0.0055) ** 2)) + exp(-((d_x2 / 0.0055) ** 2))) * _gauss2(x, zw, 0.0, 0.942, 0.048, 0.042)
                    y += 0.0055 * x_scar * front

                # 7. Seamless Muscular Temporal Ear-Root Collars at (x = +-EAR_ROOT_X, y = EAR_ROOT_Y, z = EAR_ROOT_Z)
                ear_root = _gauss2(y, zw, EAR_ROOT_Y, EAR_ROOT_Z, 0.085, 0.155) * _smoothstep(0.14, 0.24, abs_x)
                x += (1.0 if x >= 0 else -1.0) * 0.026 * ear_root
                # 7. Seamless Muscular Temporal Ear-Root Collars at (x = +-EAR_ROOT_X, y = EAR_ROOT_Y, z = EAR_ROOT_Z)
                ear_root = _gauss2(y, zw, EAR_ROOT_Y, EAR_ROOT_Z, 0.085, 0.155) * _smoothstep(0.14, 0.24, abs_x)
                x += (1.0 if x >= 0 else -1.0) * 0.026 * ear_root

                row.append((x, y, z - NECK_Z))
                self.skull_verts_world.append((x, y, z))
            rows.append(row)

        # Map central facial window (brows, eye sockets, X-scars, nasal bridge) 1:1 onto registered Tile 0
        # (where outer 90px border IS already pure TL elephant hide!), and map cranium, outer cheeks, neck
        # & occiput seamlessly onto Tile 6 (identical TL elephant hide) — ZERO brow/cheek seam!
        sx_uv = EYE_X / 0.3515          # 0.4438 m
        sz_uv = 0.4450
        z0_uv = EYE_Z - 0.5556 * sz_uv  # 0.7378 m

        verts_h = [pt for row in rows for pt in row]
        faces_front, uvs_front = [], []
        faces_back, uvs_back = [], []
        m_h = n_v - 1
        for r in range(m_h):
            v0 = (r / float(m_h)) * 2.0 % 1.0
            v1 = ((r + 1) / float(m_h)) * 2.0 % 1.0
            if v1 <= v0:
                v1 = 1.0
            for j in range(n_u):
                jn = (j + 1) % n_u
                a, b = r * n_u + j, r * n_u + jn
                c, d = (r + 1) * n_u + jn, (r + 1) * n_u + j
                q = [verts_h[a], verts_h[b], verts_h[c], verts_h[d]]
                cx = 0.25 * sum(p[0] for p in q)
                cy = 0.25 * sum(p[1] for p in q)
                cz_w = 0.25 * sum(p[2] for p in q) + NECK_Z
                if cy < -0.105 and 0.770 <= cz_w <= 1.150 and abs(cx) <= 0.195:
                    faces_front.append((a, b, c, d))
                    for vx, vy, vz_loc in q:
                        zw_q = vz_loc + NECK_Z
                        uf = max(0.02, min(0.98, 0.5 + vx / sx_uv))
                        vf = max(0.02, min(0.98, (zw_q - z0_uv) / sz_uv))
                        uvs_front.append((uf, vf))
                elif cz_w > 1.245:
                    # Planar top-dome projection onto seamless Tile 6 so crown has zero polar pinching!
                    faces_back.append((a, b, c, d))
                    for vx, vy, _ in q:
                        uvs_back.append((max(0.02, min(0.98, 0.5 + vx * 2.1)), max(0.02, min(0.98, 0.5 + vy * 2.1))))
                else:
                    u0 = (j / float(n_u)) * 2.0 % 1.0
                    u1 = ((j + 1) / float(n_u)) * 2.0 % 1.0
                    if u1 <= u0:
                        u1 = 1.0
                    faces_back.append((a, b, c, d))
                    uvs_back.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        bot = list(reversed(range(n_u)))
        faces_back.append(tuple(bot))
        uvs_back.extend([(0.5 + 0.35 * cos(tau * j / n_u), 0.5 + 0.35 * sin(tau * j / n_u)) for j in bot])
        top = list(range(m_h * n_u, (m_h + 1) * n_u))
        faces_back.append(tuple(top))
        uvs_back.extend([(0.5 + verts_h[k][0] * 2.1, 0.5 + verts_h[k][1] * 2.1) for k in top])
        self._add(verts_h, faces_front, uvs_front, T_HIDE, smooth=True, recalc=True, pad=PAD_UV)
        self._add(verts_h, faces_back, uvs_back, T_BROW, smooth=True, recalc=True, pad=PAD_UV)

        # Deep shadowed orbital backing cups behind eyeballs (zero light leaks during blinks!)
        for s in (-1.0, 1.0):
            ex, ey, ez = s * EYE_X, EYE_Y, EYE_Z - NECK_Z
            self.orb((ex, ey + 0.016, ez), (EYE_R * 1.15, EYE_R * 0.80, EYE_R * 1.12), T_BROW, segs=20, rings_n=12)

        # --- D. Seamless Sculpted Trunk-Root Bridge Transition Collar (recedes horizontally into nasal bridge!) ---
        rest_trunk = trunk_surface("C1", 0.0, rings=65, sides=24) - np.array([0.0, 0.0, NECK_Z])
        collar_rows = []
        n_cr = 12
        n_cs = 24
        base_ring = rest_trunk[1]
        c_ring = base_ring.mean(axis=0)
        # Recede horizontally (+Y into skull) with gentle slight upward blend (+Z) so ZERO collar ever rides up the forehead!
        recede_dir = np.array([0.0, 0.115, 0.018], dtype=np.float64)
        for ir in range(n_cr):
            f = ir / float(n_cr - 1)  # 0 = deep inside sculpted skull nasal bridge, 1 = flush with trunk Ring 1!
            expand_x = 1.0 + 0.34 * ((1.0 - f) ** 1.35)
            expand_z = 1.0 + 0.06 * ((1.0 - f) ** 1.5)
            row = []
            for j in range(n_cs):
                rad_v = base_ring[j] - c_ring
                pt = c_ring + recede_dir * (1.0 - f) + np.array([
                    rad_v[0] * expand_x,
                    rad_v[1] * (0.92 + 0.08 * f),
                    rad_v[2] * expand_z,
                ])
                if ir == n_cr - 1:
                    pt = c_ring + rad_v * 0.992
                row.append((float(pt[0]), float(pt[1]), float(pt[2])))
            collar_rows.append(row)
        self.rings(collar_rows, T_HIDE, smooth=True, cap_bottom=True, cap_top=False)

        # --- E. Sculpted Fleshy Tusk Lip-Sheaths + Two Rigid Striated Aged-Ivory Tusks + Right-Tusk Brass Ring ---
        for s in (-1.0, 1.0):
            # Tusk spine curve in Head-local coords (z_local = z_world - NECK_Z)
            # Engineered to match sol.png silhouette AND stay 100% clear of trunk_motion across ALL 44 poses!
            tusk_ctrl = [
                (s * 0.138, -0.188, 0.868 - NECK_Z, 0.046),
                (s * 0.152, -0.220, 0.822 - NECK_Z, 0.041),
                (s * 0.163, -0.252, 0.758 - NECK_Z, 0.036),
                (s * 0.162, -0.270, 0.698 - NECK_Z, 0.030),
                (s * 0.151, -0.280, 0.630 - NECK_Z, 0.020),
                (s * 0.136, -0.284, 0.568 - NECK_Z, 0.0045),
            ]
            # Resample smoothly with Catmull-Rom / cubic-like interpolation into 36 rings!
            ts_ctrl = np.linspace(0.0, 1.0, len(tusk_ctrl))
            xs_c, ys_c, zs_c, rs_c = zip(*tusk_ctrl)
            # Asymmetric tusks matching sol_nano.png:
            # -X (viewer left): full curved tusk to tip; +X (viewer right): chipped/broken blunted ivory tip at t=0.84!
            n_tr = 31 if s > 0 else 36
            n_ts = 28
            ts = np.linspace(0.0, 0.84 if s > 0 else 1.0, n_tr)
            px_s = np.poly1d(np.polyfit(ts_ctrl, xs_c, 3))(ts)
            py_s = np.poly1d(np.polyfit(ts_ctrl, ys_c, 3))(ts)
            pz_s = np.poly1d(np.polyfit(ts_ctrl, zs_c, 3))(ts)
            pr_s = np.interp(ts, ts_ctrl, rs_c)

            spine_pts = [Vector((float(px_s[i]), float(py_s[i]), float(pz_s[i]))) for i in range(n_tr)]
            tusk_rows = []
            prev_right = Vector((1.0, 0.0, 0.0))
            for i in range(n_tr):
                p = spine_pts[i]
                tang = (spine_pts[min(i + 1, n_tr - 1)] - spine_pts[max(i - 1, 0)]).normalized()
                right = prev_right - tang * prev_right.dot(tang)
                right.normalize()
                prev_right = right
                up = tang.cross(right).normalized()
                rr = float(pr_s[i])
                row = []
                for j in range(n_ts):
                    a = tau * j / n_ts
                    flute = 1.0 + 0.018 * cos(5.0 * a) * (1.0 - 0.7 * ts[i])
                    chip = (1.0 - 0.24 * max(0.0, cos(a * 2.0 + 0.7))) if (s > 0 and i == n_tr - 1) else 1.0
                    dz_chip = (0.008 * sin(a * 3.0)) if (s > 0 and i == n_tr - 1) else 0.0
                    q = p + right * (rr * 0.94 * flute * chip * cos(a)) + up * (rr * 1.06 * flute * chip * sin(a)) + tang * dz_chip
                    row.append((q.x, q.y, q.z))
                    if i >= 6:
                        self.tusk_points.append((q.x, q.y, q.z + NECK_Z))
                tusk_rows.append(row)
            # Custom tusk UV mapping: u wraps seamlessly around circumference (480px BR ivory core),
            # v runs from amber-stained root socket (0.0) to worn pale-ivory tip (ts[-1]), with pale dentin tip cap!
            verts_tk = [pt for row in tusk_rows for pt in row]
            m_tk = len(tusk_rows) - 1
            faces_tk, uvs_tk = [], []
            for r_i in range(m_tk):
                v0_t = float(ts[r_i])
                v1_t = float(ts[r_i + 1])
                for j_i in range(n_ts):
                    jn_i = (j_i + 1) % n_ts
                    u0_t = j_i / float(n_ts)
                    u1_t = (j_i + 1) / float(n_ts)
                    a_i, b_i = r_i * n_ts + j_i, r_i * n_ts + jn_i
                    c_i, d_i = (r_i + 1) * n_ts + jn_i, (r_i + 1) * n_ts + j_i
                    faces_tk.append((a_i, b_i, c_i, d_i))
                    uvs_tk.extend([(u0_t, v0_t), (u1_t, v0_t), (u1_t, v1_t), (u0_t, v1_t)])
            bot_tk = list(reversed(range(n_ts)))
            faces_tk.append(tuple(bot_tk))
            uvs_tk.extend([(0.5 + 0.25 * cos(tau * j_i / n_ts), 0.08 + 0.05 * sin(tau * j_i / n_ts)) for j_i in bot_tk])
            top_tk = list(range(m_tk * n_ts, (m_tk + 1) * n_ts))
            faces_tk.append(tuple(top_tk))
            uvs_tk.extend([(0.5 + 0.20 * cos(tau * j_i / n_ts), 0.90 + 0.06 * sin(tau * j_i / n_ts)) for j_i in range(n_ts)])
            self._add(verts_tk, faces_tk, uvs_tk, T_IVORY, smooth=True, recalc=True, pad=PAD_UV)

            sheath_rows = []
            for k in range(10):
                u = k / 9.0
                idx_s = int(round(u * 8))
                p = spine_pts[idx_s]
                tang = (spine_pts[idx_s + 1] - spine_pts[max(idx_s - 1, 0)]).normalized()
                right = Vector((1.0, 0.0, 0.0))
                right = (right - tang * right.dot(tang)).normalized()
                up = tang.cross(right).normalized()
                r_sh = float(pr_s[idx_s]) + 0.007 + 0.040 * ((1.0 - u) ** 1.45) + 0.003 * sin(u * pi)
                row = []
                for j in range(24):
                    a = tau * j / 24
                    fold = 1.0 + 0.03 * sin(5.0 * a + u * 3.0) * sin(u * pi)
                    q = p + right * (r_sh * fold * cos(a)) + up * (r_sh * 1.06 * fold * sin(a))
                    row.append((q.x, q.y, q.z))
                sheath_rows.append(row)
            self.rings(sheath_rows, T_BROW, smooth=True, cap_bottom=True, cap_top=True)
            p_gum = spine_pts[8]
            t_gum = (spine_pts[9] - spine_pts[7]).normalized()
            self.torus((p_gum.x, p_gum.y, p_gum.z), (t_gum.x, t_gum.y, t_gum.z),
                       float(pr_s[8]) + 0.003, 0.0050, T_BROW, segs=24, tube_segs=10)

            # FreeCAD 26.3 Wide Hammered-Brass Tusk Repair Ferrule around Right Tusk (+X, matching sol_nano.png!)
            if s > 0:
                idx_mid = 19
                p_ring = spine_pts[idx_mid]
                tang_r = (spine_pts[idx_mid + 1] - spine_pts[idx_mid - 1]).normalized()
                right_r = Vector((1.0, 0.0, 0.0))
                right_r = (right_r - tang_r * right_r.dot(tang_r)).normalized()
                up_r = tang_r.cross(right_r).normalized()
                rot_m = Matrix((
                    (right_r.x, up_r.x, tang_r.x),
                    (right_r.y, up_r.y, tang_r.y),
                    (right_r.z, up_r.z, tang_r.z),
                ))
                ferrule_scale = (float(pr_s[idx_mid]) / 0.0285, float(pr_s[idx_mid]) * 1.06 / 0.0285, 1.35)
                self.add_cad_obj(
                    "principal_sol_tusk_ferrule.obj",
                    pos=(p_ring.x, p_ring.y, p_ring.z),
                    rot_euler=rot_m,
                    scale=ferrule_scale,
                    tile=T_BRASS,
                    smooth=True,
                    track_tusk_z_offset=NECK_Z,
                )

    # =========================================================================
    # 3. EYES: Soulful Wet Amber-Gold Elephantine Eyes (Eye0, Eye1)
    # =========================================================================
    def build_eyes(self):
        for side_idx, s in enumerate((-1.0, 1.0)):
            self.group(f"Eye{side_idx}")
            # High-res sphere centered at local (0, 0, 0), front is -Y!
            n_rings = 24
            n_segs = 32
            verts, faces, uvs = [], [], []
            # Build latitude rings along the FRONT (-Y) axis so iris concentric circles have ZERO polar pinching!
            # theta = 0 at front pole (0, -R, 0), theta = pi at back pole (0, +R, 0)
            ring_thetas = np.linspace(0.012, pi - 0.012, n_rings)
            for th in ring_thetas:
                st, ct = sin(th), cos(th)
                for j in range(n_segs):
                    ph = tau * j / n_segs
                    vx = EYE_R * st * cos(ph)
                    vy = -EYE_R * ct  # -Y is front!
                    vz = EYE_R * st * sin(ph)
                    verts.append((vx, vy, vz))

            def eye_uv(th, ph):
                # Map front hemisphere (th in [0, 0.42*pi]) cleanly onto Tile 4 iris & sclera!
                rad_uv = min(0.495, (th / (pi * 0.40)) * 0.48)
                u = 0.5 + rad_uv * cos(ph)
                v = 0.5 + rad_uv * sin(ph)
                return (max(0.01, min(0.99, u)), max(0.01, min(0.99, v)))

            for r in range(n_rings - 1):
                th0, th1 = ring_thetas[r], ring_thetas[r + 1]
                for j in range(n_segs):
                    jn = (j + 1) % n_segs
                    ph0, ph1 = tau * j / n_segs, tau * jn / n_segs
                    a, b = r * n_segs + j, r * n_segs + jn
                    c, d = (r + 1) * n_segs + jn, (r + 1) * n_segs + j
                    faces.append((a, b, c, d))
                    uvs.extend([eye_uv(th0, ph0), eye_uv(th0, ph1), eye_uv(th1, ph1), eye_uv(th1, ph0)])
            # Front pupil center cap & back cap
            front_cap = list(reversed(range(n_segs)))
            faces.append(tuple(front_cap))
            uvs.extend([(0.5, 0.5) for _ in front_cap])
            back_cap = list(range((n_rings - 1) * n_segs, n_rings * n_segs))
            faces.append(tuple(back_cap))
            uvs.extend([(0.96, 0.5) for _ in back_cap])

            self._add(verts, faces, uvs, T_EYE, smooth=True, recalc=True, mat_idx=1, pad=0.018)

            # Concentric Wrinkled Pachyderm Eyelids (UpperLid0/1 & LowerLid0/1, local to eye center (0,0,0)!)
            # Keeps sol/Head at 0 blend shapes while giving Sol lifelike wrinkled eyelid blinks & weary squints!
            self.group(f"UpperLid{side_idx}", origin=(0.0, 0.0, 0.0))
            ul_o, ul_i = [], []
            for ir in range(9):
                v = ir / 8.0
                phi = 0.22 + 1.25 * v  # +12.6 deg rest margin hooding upper cornea!
                ro, ri = [], []
                for ic in range(21):
                    u = (ic / 20.0) * 2.0 - 1.0
                    az = u * (0.54 * pi)
                    wrink = 0.0022 * sin(v * pi * 4.0)
                    phi_eff = phi + 0.05 * (1.0 - u * u) * (1.0 - v) - 0.04 * s * u * (1.0 - v)
                    r_out = EYE_R * (1.16 + 0.05 * sin(v * pi)) + wrink
                    r_in = EYE_R * 1.04
                    cp, sp = cos(phi_eff), sin(phi_eff)
                    ro.append((r_out * cp * sin(az), -r_out * cp * cos(az), r_out * sp))
                    ri.append((r_in * cp * sin(az), -r_in * cp * cos(az), r_in * sp))
                ul_o.append(ro)
                ul_i.append(ri)
            self.sheet(ul_o, ul_i, T_BROW, T_COAT)
            self.tube(ul_o[0], 0.0034, T_BROW, 0.0034, segs=8)

            self.group(f"LowerLid{side_idx}", origin=(0.0, 0.0, 0.0))
            ll_o, ll_i = [], []
            for ir in range(7):
                v = ir / 6.0
                phi = -(0.34 + 0.95 * v)
                ro, ri = [], []
                for ic in range(21):
                    u = (ic / 20.0) * 2.0 - 1.0
                    az = u * (0.52 * pi)
                    phi_eff = phi - 0.04 * (1.0 - u * u) * (1.0 - v)
                    r_out = EYE_R * (1.15 + 0.04 * sin(v * pi))
                    r_in = EYE_R * 1.04
                    cp, sp = cos(phi_eff), sin(phi_eff)
                    ro.append((r_out * cp * sin(az), -r_out * cp * cos(az), r_out * sp))
                    ri.append((r_in * cp * sin(az), -r_in * cp * cos(az), r_in * sp))
                ll_o.append(ro)
                ll_i.append(ri)
            self.sheet(ll_o, ll_i, T_BROW, T_COAT)
            self.tube(ll_o[0], 0.0028, T_BROW, 0.0028, segs=8)

    # =========================================================================
    # 4. EARS: Broad Weathered Elephantine Pinnae w/ Rolled Cartilaginous Rims,
    #          3D Sculpted Branching Vascular Veins & Seamless Root Collars
    # =========================================================================
    def build_ears(self):
        for side_idx, s in enumerate((-1.0, 1.0)):
            self.group(f"Ear{side_idx}")
            # Local coords relative to ear root pivot (s*EAR_ROOT_X, EAR_ROOT_Y, EAR_ROOT_Z)
            # We loft a closed, thickened, organically cupped elephant pinna shell from inner root (u=0)
            # out to the rolled cartilaginous outer helical margin (u=1) across 48 perimeter angles around the lobe!
            n_rad = 26   # radial stations from ear root (0) to outer rolled margin (1)
            n_v = 40     # vertical stations from bottom lobe (0) to upper crest (1)

            # Build front and back surfaces of the sculpted pinna, then stitch cleanly around the rolled helical rim!
            front_grid = []
            back_grid = []
            uv_grid = []

            for ir in range(n_rad):
                u = ir / float(n_rad - 1)  # 0 = embedded root inside head, 1 = outer helical ear edge
                f_row, b_row, uv_row = [], [], []
                for iv in range(n_v):
                    v = iv / float(n_v - 1)  # 0 = bottom ear lobe, 1 = top ear crest
                    v_centered = v * 2.0 - 1.0
                    # Lower ear lobe strictly z_world >= 0.728 m (>= 0.705 m audit target!) -> >140 mm above mantle!
                    z_top = 0.168 + 0.165 * sin(u * pi * 0.62) ** 0.72
                    z_bot = -0.135 - 0.098 * sin(u * pi * 0.56) ** 0.85
                    z_span = z_bot + (z_top - z_bot) * v

                    # Jagged battle-nicked outer scalloped notches matching sol_nano.png!
                    notch = (
                        -0.028 * _gauss(v, 0.24 if s > 0 else 0.30, 0.032)
                        -0.034 * _gauss(v, 0.44 if s > 0 else 0.50, 0.030)
                        -0.024 * _gauss(v, 0.64 if s > 0 else 0.72, 0.028)
                    ) * (u ** 2.6)
                    lobe_shape = (
                        0.68 + 0.34 * sin(v * pi) ** 0.55
                        + 0.12 * _gauss(v, 0.76, 0.24)
                        - 0.14 * ((1.0 - v) ** 2.2)
                    )
                    max_reach = (0.352 * lobe_shape + notch)
                    x_local = s * (-0.035 + (max_reach + 0.035) * (u ** 0.92))

                    # Forward-cupped attentive pinna dish (-Y) keeping >= 45 mm clearance from Hood & Cloak!
                    cup_y = (
                        -0.012 * (1.0 - u)
                        - 0.082 * sin(u * pi * 0.78) * (0.65 + 0.35 * sin(v * pi))
                        + 0.018 * (u ** 3.0) * _gauss(v, 0.85, 0.28)
                        + 0.014 * (v_centered ** 2) * u
                    )

                    # 60%-thinned vascular vein relief (0.0026 m instead of 0.0068 m per Clara's audit!)
                    du_v = u - 0.02
                    dv_v = v - 0.52
                    rad_v = sqrt(du_v * du_v + dv_v * dv_v + 1e-6)
                    ang_v = atan2(dv_v, max(du_v, 0.01))
                    vein_h = 0.0
                    for k, b_ang in enumerate((-0.92, -0.58, -0.26, 0.02, 0.30, 0.62, 0.96)):
                        wig = 0.055 * sin(rad_v * 11.0 + k * 1.9)
                        w_ang = (0.020 + 0.010 * (1.0 - min(rad_v, 1.0))) / max(rad_v + 0.18, 0.18)
                        vein_h = max(vein_h, exp(-(((ang_v - (b_ang + wig)) / max(w_ang, 0.015)) ** 2)))
                    vein_env = _smoothstep(0.08, 0.20, rad_v) * _smoothstep(0.94, 0.78, u) * sin(v * pi) ** 0.35
                    vein_relief = 0.0008 * vein_h * vein_env

                    # Organic cartilaginous helical rim roll thickening along outer margin (u > 0.84) & top/bottom edges
                    rim_u = _smoothstep(0.76, 1.0, u)
                    rim_v = max(_smoothstep(0.84, 1.0, v), _smoothstep(0.16, 0.0, v))
                    rim_bulge = 0.010 * max(rim_u, rim_v * 0.85) * (1.0 - 0.35 * (u ** 4))

                    # Thickness tapers organically from muscular fleshy ear root (0.048m) to thin leather pinna (0.015m) + rolled rim
                    half_th = 0.036 * ((1.0 - u) ** 1.35) + 0.0095 + rim_bulge * 0.75
                    # Pinna edge pinches cleanly to rounded helical tube at very outer perimeter
                    edge_pinch = sin(min(1.0, max(0.0, v)) * pi) ** 0.25 * (1.0 - 0.45 * (u ** 5))
                    half_th *= max(0.28, edge_pinch)

                    # Gentle organic surface ripple / leathery undulation
                    ripple = 0.0045 * sin(u * 13.0 + v * 9.0 + side_idx * 1.4) * sin(u * pi) * sin(v * pi)

                    yf = cup_y - half_th - vein_relief - rim_bulge * 0.65 + ripple
                    yb = cup_y + half_th + ripple * 0.6

                    f_row.append((x_local, yf, z_span))
                    b_row.append((x_local, yb, z_span))
                    uv_row.append((u, v))
                front_grid.append(f_row)
                back_grid.append(b_row)
                uv_grid.append(uv_row)

            # Stitch front grid, back grid, and all 4 perimeter edges into one watertight smooth organic ear mesh!
            n_f = n_rad * n_v
            verts_e = [pt for row in front_grid for pt in row] + [pt for row in back_grid for pt in row]
            faces_e, uvs_e = [], []

            def idx_f(ir, iv):
                return ir * n_v + iv

            def idx_b(ir, iv):
                return n_f + ir * n_v + iv

            for ir in range(n_rad - 1):
                for iv in range(n_v - 1):
                    # Front face
                    a, b, c, d = idx_f(ir, iv), idx_f(ir + 1, iv), idx_f(ir + 1, iv + 1), idx_f(ir, iv + 1)
                    faces_e.append((a, b, c, d))
                    uvs_e.extend([uv_grid[ir][iv], uv_grid[ir + 1][iv], uv_grid[ir + 1][iv + 1], uv_grid[ir][iv + 1]])
                    # Back face (reversed winding)
                    a2, b2, c2, d2 = idx_b(ir, iv), idx_b(ir, iv + 1), idx_b(ir + 1, iv + 1), idx_b(ir + 1, iv)
                    faces_e.append((a2, b2, c2, d2))
                    uvs_e.extend([uv_grid[ir][iv], uv_grid[ir][iv + 1], uv_grid[ir + 1][iv + 1], uv_grid[ir + 1][iv]])

            # Outer helical rim (ir = n_rad - 1) & root cap (ir = 0)
            for iv in range(n_v - 1):
                faces_e.append((idx_f(n_rad - 1, iv), idx_b(n_rad - 1, iv), idx_b(n_rad - 1, iv + 1), idx_f(n_rad - 1, iv + 1)))
                uvs_e.extend([uv_grid[n_rad - 1][iv], uv_grid[n_rad - 1][iv], uv_grid[n_rad - 1][iv + 1], uv_grid[n_rad - 1][iv + 1]])
                faces_e.append((idx_f(0, iv + 1), idx_b(0, iv + 1), idx_b(0, iv), idx_f(0, iv)))
                uvs_e.extend([uv_grid[0][iv + 1], uv_grid[0][iv + 1], uv_grid[0][iv], uv_grid[0][iv]])

            # Top crest edge (iv = n_v - 1) & bottom lobe edge (iv = 0)
            for ir in range(n_rad - 1):
                faces_e.append((idx_f(ir, n_v - 1), idx_f(ir + 1, n_v - 1), idx_b(ir + 1, n_v - 1), idx_b(ir, n_v - 1)))
                uvs_e.extend([uv_grid[ir][n_v - 1], uv_grid[ir + 1][n_v - 1], uv_grid[ir + 1][n_v - 1], uv_grid[ir][n_v - 1]])
                faces_e.append((idx_f(ir + 1, 0), idx_f(ir, 0), idx_b(ir, 0), idx_b(ir + 1, 0)))
                uvs_e.extend([uv_grid[ir + 1][0], uv_grid[ir][0], uv_grid[ir][0], uv_grid[ir + 1][0]])

            self._add(verts_e, faces_e, uvs_e, T_EAR, smooth=True, recalc=True)
            self.orb((-s * 0.005, -0.015, 0.010), (0.052, 0.054, 0.125), T_BROW, segs=20, rings_n=12)

    # =========================================================================
    # 4B. TWO FULL ARTICULATED VETERAN ARMS (Arm0/1 -> Forearm0/1 -> Hand0/1)
    # =========================================================================
    def build_arms(self):
        arm_specs = [
            # i=0 (+X right): holds FreeCAD stamped freight manifest tally slate
            (0, +1.0, (0.445, 0.030, 0.405), (0.548, -0.055, 0.245), (0.472, -0.285, 0.382)),
            # i=1 (-X left): poised veteran hand gesturing naturally above counter
            (1, -1.0, (-0.445, 0.030, 0.405), (-0.558, -0.045, 0.238), (-0.462, -0.275, 0.358)),
        ]
        for idx, side, sh_t, el_t, wr_t in arm_specs:
            sh, el, wr = Vector(sh_t), Vector(el_t), Vector(wr_t)

            # Arm{idx}: heavy nomad cloak/coat upper sleeve
            self.group(f"Arm{idx}", origin=sh_t)
            u_dir = (el - sh).normalized()
            self.tube(
                [tuple(sh - u_dir * 0.025), tuple(sh), tuple(sh.lerp(el, 0.52)), tuple(sh.lerp(el, 0.88)), tuple(el)],
                [0.068, 0.070, 0.064, 0.058, 0.052],
                T_COAT, 0.052, segs=22,
            )
            self.torus(tuple(sh.lerp(el, 0.44)), tuple(u_dir), 0.066, 0.007, T_LEATHER, segs=22, tube_segs=8)

            # Forearm{idx}: rolled heavy wool cuff + leather wrist guard + wrinkled ash-charcoal forearm
            self.group(f"Forearm{idx}", origin=el_t)
            f_dir = (wr - el).normalized()
            cuff_p = el.lerp(wr, 0.22)
            self.torus(tuple(cuff_p), tuple(f_dir), 0.056, 0.012, T_COLLAR, segs=22, tube_segs=10)
            self.tube(
                [tuple(el), tuple(el.lerp(wr, 0.35)), tuple(el.lerp(wr, 0.72)), tuple(wr)],
                [0.050, 0.052, 0.044, 0.038],
                T_BROW, 0.038, segs=20,
            )
            self.torus(tuple(el.lerp(wr, 0.82)), tuple(f_dir), 0.043, 0.0065, T_LEATHER, segs=20, tube_segs=8)
            self.torus(tuple(el.lerp(wr, 0.88)), tuple(f_dir), 0.042, 0.0045, T_BRASS, segs=20, tube_segs=8)

            # Hand{idx}: broad wrinkled 4-fingered pachyderm veteran hand + keratin nails
            self.group(f"Hand{idx}", origin=wr_t)
            ha = wr + Vector((-side * 0.008, -0.022, 0.052))
            hx, hy, hz = ha.x, ha.y, ha.z
            self.orb((hx, hy, hz), (0.042, 0.030, 0.046), T_BROW, segs=20, rings_n=12, rot_euler=(0.15, side * 0.14, 0.0))

            for f_i, fz_off in enumerate((0.028, 0.010, -0.008, -0.026)):
                fz = hz + fz_off
                if idx == 0:
                    f_pts = [
                        (hx + side * 0.028, hy + 0.004, fz),
                        (hx + side * 0.024, hy - 0.018, fz + 0.002),
                        (hx - side * 0.008, hy - 0.024, fz),
                        (hx - side * 0.022, hy - 0.012, fz - 0.002),
                    ]
                else:
                    f_pts = [
                        (hx + side * 0.028, hy + 0.004, fz),
                        (hx + side * 0.018, hy - 0.024, fz + 0.004),
                        (hx - side * 0.010, hy - 0.032, fz + 0.006),
                        (hx - side * 0.028, hy - 0.024, fz + 0.004),
                    ]
                self.tube(f_pts, 0.0115, T_BROW, 0.0082, segs=12)
                self.orb(f_pts[-1], (0.0065, 0.0055, 0.0065), T_IVORY, segs=10, rings_n=6)

            t_pts = [
                (hx - side * 0.024, hy + 0.006, hz - 0.012),
                (hx - side * 0.034, hy - 0.016, hz + 0.012),
                (hx - side * 0.014, hy - 0.026, hz + 0.030),
            ]
            self.tube(t_pts, 0.0135, T_BROW, 0.0098, segs=12)
            self.orb(t_pts[-1], (0.007, 0.006, 0.007), T_IVORY, segs=10, rings_n=6)

            if idx == 0:
                self.add_cad_obj(
                    "principal_sol_tally_tag.obj",
                    pos=(hx - side * 0.010, hy - 0.016, hz + 0.018),
                    rot_euler=(0.24, -0.22, -0.28),
                    scale=0.92,
                    tile=T_LEDGER,
                    smooth=False,
                )

    # =========================================================================
    # 5. LIVE 44-POSE ANIMATED TRUNK (from trunk_motion.py, child of Head!)
    # =========================================================================
    def build_trunk_object(self, parent_head, mats):
        rings, sides = 65, 24
        offset = np.array([0.0, 0.0, NECK_Z], dtype=np.float64)

        poses = []
        for code, count in COUNTS.items():
            for j in [*range(0, count, 4), count - 1]:
                p = trunk_surface(code, j / FPS, rings=rings, sides=sides)
                poses.append((code, j, p))

        assert len(poses) == 44, f"Expected 44 trunk poses (Basis + 43 shape keys), got {len(poses)}"

        # Automated Tusk-vs-Trunk clearance check across ALL 44 poses!
        tusk_arr = np.asarray(self.tusk_points, dtype=np.float64)
        min_clear = 1e9
        for code, j, p in poses:
            # Check trunk rings in the tusk height band (z in [0.54, 0.88])
            pts = p.reshape(-1, 3)
            band = pts[(pts[:, 2] >= 0.54) & (pts[:, 2] <= 0.88) & (np.abs(pts[:, 0]) >= 0.095)]
            if len(band) and len(tusk_arr):
                # Vectorized min distance (subsample tusk points slightly for speed)
                t_sub = tusk_arr[::2]
                dists = np.sqrt(((band[:, None, :] - t_sub[None, :, :]) ** 2).sum(axis=2))
                min_clear = min(min_clear, float(dists.min()))
        print(f"SOL_TRUNK_TUSK_CLEARANCE min_dist={min_clear:.4f}m across {len(poses)} poses", flush=True)

        # Build Base Mesh from poses[0] (C1, j=0) in Head-local coords!
        rest_grid = poses[0][2] - offset
        verts = rest_grid.reshape(-1, 3).tolist()
        faces = trunk_quads(rings=rings, sides=sides)

        # Verify outward normal winding on rest mesh!
        n_rows = rings + 6  # 71 rows, 70 quad strips
        dot_sum = 0.0
        for i in range(1, rings - 1):
            rc = rest_grid[i].mean(axis=0)
            for j in range(sides):
                a, b, c, d = faces[i * sides + j]
                va, vb, vc = np.array(verts[a]), np.array(verts[b]), np.array(verts[c])
                fn = np.cross(vb - va, vc - va)
                fc = 0.25 * (va + vb + vc + np.array(verts[d]))
                dot_sum += float(np.dot(fn, fc - rc))
        if dot_sum < 0.0:
            faces = [tuple(reversed(f)) for f in faces]
            print("SOL_TRUNK flipped face winding to guarantee outward normals", flush=True)
        else:
            print(f"SOL_TRUNK outward normals verified (dot_sum={dot_sum:.2f})", flush=True)

        mesh = bpy.data.meshes.new("Trunk")
        mesh.from_pydata(verts, [], faces)

        # UV-map seamlessly onto Tile 1 (Hero Trunk Transverse-Fold Dermis):
        # u wraps 0..1 around circumference, v runs 0 (root) -> 1 (nostril tip) matching the 20 transverse folds!
        uv_layer = mesh.uv_layers.new(name="UVMap")
        uv_coords = []
        n_strips = n_rows - 1  # 70
        for f_idx, poly in enumerate(mesh.polygons):
            i = f_idx // sides
            j = f_idx % sides
            v0 = i / float(n_strips)
            v1 = (i + 1) / float(n_strips)
            u0 = j / float(sides)
            u1 = (j + 1) / float(sides)
            # Match quad corner order (a=(i,j), b=(i,j+1), c=(i+1,j+1), d=(i+1,j)) or reversed
            corner_uvs = [
                _atlas_uv(T_TRUNK, u0, v0, pad=PAD_UV),
                _atlas_uv(T_TRUNK, u1, v0, pad=PAD_UV),
                _atlas_uv(T_TRUNK, u1, v1, pad=PAD_UV),
                _atlas_uv(T_TRUNK, u0, v1, pad=PAD_UV),
            ]
            if dot_sum < 0.0:
                corner_uvs = list(reversed(corner_uvs))
            uv_coords.extend(corner_uvs)
        flat_uv = [c for pair in uv_coords for c in pair]
        uv_layer.data.foreach_set("uv", flat_uv)

        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", [0] * len(mesh.polygons))
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        mesh.update()

        obj = bpy.data.objects.new("Trunk", mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = parent_head
        obj.location = (0.0, 0.0, 0.0)

        # Attach Basis + 43 live shape keys (Pose1 .. Pose43 -> 44 total poses matching sunday_actor.gd!)
        obj.shape_key_add(name="Basis")
        for pose_idx, (code, j, p) in enumerate(poses[1:], start=1):
            key = obj.shape_key_add(name=f"Pose{pose_idx}", from_mix=False)
            key.slider_min = 0.0
            key.slider_max = 1.0
            pts_local = (p - offset).reshape(-1, 3).astype("f4")
            key.data.foreach_set("co", pts_local.ravel())

        print(f"SOL_TRUNK built: verts={len(verts)} quads={len(faces)} shape_keys={len(obj.data.shape_keys.key_blocks) - 1} (+Basis)", flush=True)
        return obj

    # =========================================================================
    # ASSEMBLY & EXPORT (sol.blend + sol.glb)
    # =========================================================================
    def _build_group_object(self, group_name: str, parent, location, mats):
        parts = self.groups[group_name]
        vertices, faces, uv_coords, mat_idx, smooth_flags = [], [], [], [], []
        total_tris = 0

        for pts, polys, coords, tile, soft, do_recalc, mi, pad in parts:
            if do_recalc:
                bm = bmesh.new()
                bm_verts = [bm.verts.new(p) for p in pts]
                bm_faces = []
                uv_layer = bm.loops.layers.uv.new("UVMap")
                c_cursor = 0
                for poly in polys:
                    try:
                        f = bm.faces.new([bm_verts[k] for k in poly])
                    except ValueError:
                        c_cursor += len(poly)
                        continue
                    for loop in f.loops:
                        loop[uv_layer].uv = coords[c_cursor]
                        c_cursor += 1
                    bm_faces.append(f)
                bmesh.ops.recalc_face_normals(bm, faces=bm_faces)
                bm.verts.index_update()
                start = len(vertices)
                vertices.extend((v.co.x, v.co.y, v.co.z) for v in bm.verts)
                for f in bm.faces:
                    faces.append(tuple(start + loop.vert.index for loop in f.loops))
                    for loop in f.loops:
                        u, v = loop[uv_layer].uv
                        uv_coords.append(_atlas_uv(tile, u, v, pad=pad))
                    mat_idx.append(mi)
                    smooth_flags.append(soft)
                    total_tris += max(1, len(f.loops) - 2)
                bm.free()
            else:
                start = len(vertices)
                vertices.extend(pts)
                for poly in polys:
                    faces.append(tuple(start + k for k in poly))
                    mat_idx.append(mi)
                    smooth_flags.append(soft)
                    total_tris += max(1, len(poly) - 2)
                for u, v in coords:
                    uv_coords.append(_atlas_uv(tile, u, v, pad=pad))

        mesh = bpy.data.meshes.new(group_name)
        mesh.from_pydata(vertices, [], faces)
        mesh.uv_layers.new(name="UVMap")
        flat_uv = [c for pair in uv_coords for c in pair]
        mesh.uv_layers.active.data.foreach_set("uv", flat_uv)
        for mat in mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", mat_idx)
        mesh.polygons.foreach_set("use_smooth", smooth_flags)
        mesh.update()

        obj = bpy.data.objects.new(group_name, mesh)
        bpy.context.collection.objects.link(obj)
        obj.parent = parent
        obj.location = location
        return obj, total_tris

    def save(self):
        mats = make_sol_materials()
        bpy.context.scene["credit"] = "Elena Vance — Character Sculptor, Cloth & Rigging Specialist"

        total_tris = 0
        body_obj, t = self._build_group_object("Body", None, (0.0, 0.0, 0.0), mats)
        total_tris += t
        cloak_obj, t = self._build_group_object("Cloak", None, (0.0, 0.0, 0.0), mats)
        total_tris += t
        _attach_sol_cloth_keys(cloak_obj, is_hood=False)

        hood_obj, t = self._build_group_object("Hood", None, (0.0, 0.0, NECK_Z), mats)
        total_tris += t
        _attach_sol_cloth_keys(hood_obj, is_hood=True)

        head_obj, t = self._build_group_object("Head", None, (0.0, 0.0, NECK_Z), mats)
        total_tris += t

        trunk_obj = self.build_trunk_object(head_obj, mats)
        total_tris += len(trunk_obj.data.polygons) * 2

        for idx, s in enumerate((-1.0, 1.0)):
            epos = (s * EYE_X, EYE_Y, EYE_Z - NECK_Z)
            _, t = self._build_group_object(f"Eye{idx}", head_obj, epos, mats)
            total_tris += t
            _, t = self._build_group_object(f"UpperLid{idx}", head_obj, epos, mats)
            total_tris += t
            _, t = self._build_group_object(f"LowerLid{idx}", head_obj, epos, mats)
            total_tris += t

        ear_objs = []
        for idx, s in enumerate((-1.0, 1.0)):
            e_obj, t = self._build_group_object(
                f"Ear{idx}", head_obj, (s * EAR_ROOT_X, EAR_ROOT_Y, EAR_ROOT_Z - NECK_Z), mats
            )
            _attach_sol_ear_keys(e_obj, s)
            ear_objs.append((idx, s, e_obj))
            total_tris += t

        arm_specs_loc = [
            (0, (0.445, 0.030, 0.405), (0.548, -0.055, 0.245), (0.472, -0.285, 0.382)),
            (1, (-0.445, 0.030, 0.405), (-0.558, -0.045, 0.238), (-0.462, -0.275, 0.358)),
        ]
        for idx, sh_p, el_p, wr_p in arm_specs_loc:
            a_obj, t = self._build_group_object(f"Arm{idx}", None, sh_p, mats)
            total_tris += t
            f_obj, t = self._build_group_object(f"Forearm{idx}", a_obj, tuple(Vector(el_p) - Vector(sh_p)), mats)
            total_tris += t
            _, t = self._build_group_object(f"Hand{idx}", f_obj, tuple(Vector(wr_p) - Vector(el_p)), mats)
            total_tris += t

        assert head_obj.data.shape_keys is None, "Head (and tusks) must have 0 shape keys!"
        assert trunk_obj.data.shape_keys is not None and len(trunk_obj.data.shape_keys.key_blocks) == 44

        # Automated 3D Ear-to-Hood/Cloak/Body Clearance Audit across forward-biased flap range [-0.04 .. +0.28 rad]!
        bpy.context.view_layer.update()
        garment_pts = []
        for g_obj in (hood_obj, cloak_obj, body_obj):
            mw = g_obj.matrix_world
            garment_pts.extend((mw @ v.co) for v in g_obj.data.vertices)
        g_arr = np.asarray([(p.x, p.y, p.z) for p in garment_pts[::2]], dtype=np.float64)

        min_ear_mm = 1e9
        for idx, s, e_obj in ear_objs:
            piv_w = np.array([s * EAR_ROOT_X, EAR_ROOT_Y, EAR_ROOT_Z], dtype=np.float64)
            # Check outward exposed ear pinna outside skull root bolster (s * v.co.x > 0.015 m)
            loc_pts = np.asarray([(v.co.x, v.co.y, v.co.z) for v in e_obj.data.vertices if s * v.co.x > 0.015][::2], dtype=np.float64)
            for flap_rad in (-0.04, 0.0, 0.14, 0.28):
                # Rotate around vertical Z axis in Blender (+flap_rad flares forward toward -Y)
                ang = (-s) * flap_rad
                ca, sa = cos(ang), sin(ang)
                rx = loc_pts[:, 0] * ca - loc_pts[:, 1] * sa
                ry = loc_pts[:, 0] * sa + loc_pts[:, 1] * ca
                w_pts = piv_w + np.column_stack((rx, ry, loc_pts[:, 2]))
                dists = np.sqrt(((w_pts[:, None, :] - g_arr[None, :, :]) ** 2).sum(axis=2))
                min_ear_mm = min(min_ear_mm, float(dists.min()) * 1000.0)
        print(f"SOL_EAR_CLEARANCE_MM={min_ear_mm:.1f}", flush=True)
        assert min_ear_mm >= 50.0, f"Sol ear clearance {min_ear_mm:.1f}mm < 50.0mm!"

        # Automated 3D Rear Occiput & Crown Hood Coverage Audit!
        hood_mw = hood_obj.matrix_world
        hood_w = np.asarray([(hood_mw @ v.co)[:] for v in hood_obj.data.vertices], dtype=np.float64)
        sk_arr = np.asarray(self.skull_verts_world, dtype=np.float64)
        # Check every rear occiput & top crown skull vertex (y > 0.14 & z > 0.65, OR crown z > 1.24 & y > -0.10) is strictly inside Hood!
        rear_crown_sk = sk_arr[((sk_arr[:, 1] > 0.14) & (sk_arr[:, 2] > 0.65)) | ((sk_arr[:, 2] > 1.24) & (sk_arr[:, 1] > -0.10))]
        c_chk = np.column_stack((np.zeros(len(rear_crown_sk)), np.full(len(rear_crown_sk), -0.008), np.clip(rear_crown_sk[:, 2], 0.64, 0.96)))
        r_sk_rc = np.linalg.norm(rear_crown_sk - c_chk, axis=1)
        u_rc = (rear_crown_sk - c_chk) / np.maximum(r_sk_rc[:, None], 1e-6)
        c_hood_all = np.column_stack((np.zeros(len(hood_w)), np.full(len(hood_w), -0.008), np.clip(hood_w[:, 2], 0.64, 0.96)))
        r_hood_all = np.linalg.norm(hood_w - c_hood_all, axis=1)
        u_hood_all = (hood_w - c_hood_all) / np.maximum(r_hood_all[:, None], 1e-6)
        dots = u_rc @ u_hood_all.T
        min_outer_margin_mm = 1e9
        for i_rc in range(len(rear_crown_sk)):
            near_mask = dots[i_rc] > 0.985
            if np.any(near_mask):
                max_rh = float(r_hood_all[near_mask].max())
                min_outer_margin_mm = min(min_outer_margin_mm, (max_rh - float(r_sk_rc[i_rc])) * 1000.0)
            else:
                min_outer_margin_mm = -999.0
        print(f"SOL_HOOD_OUTER_MARGIN_MM={min_outer_margin_mm:.1f}", flush=True)
        assert min_outer_margin_mm >= 40.0, f"Sol hood outer skull margin {min_outer_margin_mm:.1f}mm < 40.0mm!"

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        dst = out_dir / "sol"
        bpy.ops.wm.save_as_mainfile(filepath=str(dst.with_suffix(".blend").resolve()), compress=True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(dst.with_suffix(".glb").resolve()),
            export_format="GLB",
            export_extras=True,
            export_animations=False,
            export_morph=True,
            export_morph_normal=True,
        )
        if res != {"FINISHED"}:
            raise RuntimeError("glTF export failed for Sol")
        print(f"SOL_BUILT tris={total_tris} glb={dst.with_suffix('.glb').stat().st_size:,} bytes", flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    builder = SolBuilder()
    builder.build_body()
    builder.build_head()
    builder.build_cloak_and_hood()
    builder.build_eyes()
    builder.build_ears()
    builder.build_arms()
    builder.save()


if __name__ == "__main__":
    main()
