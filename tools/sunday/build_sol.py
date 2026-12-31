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
from mathutils import Matrix, Vector
import numpy as np

from trunk_motion import COUNTS, FPS, quads as trunk_quads, surface as trunk_surface

# 4x3 (2048x1536) PBR Atlas Tile Indices from paint_sol.py
T_HIDE = 0       # Hero Pachyderm Head & Cheek Dermis
T_TRUNK = 1      # Hero Trunk Transverse-Fold Dermis
T_BRASS = 2      # Hammered Aged Freight-Steward Brass
T_EAR = 3        # Weathered Ear Pinna Vascular Dermis
T_EYE = 4        # Hero Soulful Amber-Gold Elephant Eye (Mat 1 - Wet Cornea)
T_STEEL = 5      # Weathered Brushed Dark Titanium / Steel
T_BROW = 6       # Heavy Weathered Brow Ridge / Eyelid / Lip-Sheath Dermis
T_LEATHER = 7    # Stitched Weathered Saddle-Leather Freight Harness
T_COAT = 8       # Tailored Dark-Charcoal Freight-Steward Work Coat Wool-Twill
T_COLLAR = 9     # Ribbed Dark-Slate Pressure Collar & Fluted Shoulder-Mantle
T_IVORY = 10     # Aged Striated Elephant Ivory Tusks
T_LEDGER = 11    # Engraved Brass Freight-Steward Manifest Plate

NECK_Z = 0.62
EYE_X = 0.158
EYE_Y = -0.238
EYE_Z = 0.985
EYE_R = 0.051

EAR_ROOT_X = 0.225
EAR_ROOT_Y = 0.020
EAR_ROOT_Z = 0.953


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


def _atlas_uv(tile: int, u: float, v: float, pad: float = 0.028):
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


class SolBuilder:
    """High-resolution organic & tailored costume sculptural builder for Sol Brega."""

    def __init__(self):
        self.groups = defaultdict(list)
        self.part = "Body"
        self.tusk_points = []

    def group(self, name: str):
        self.part = name

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=True, mat_idx=0, pad=0.028):
        self.groups[self.part].append((verts, faces, uvs, tile, smooth, recalc, mat_idx, pad))

    def rings(self, rows, tile, smooth=True, cap_bottom=True, cap_top=True, closed_u=True,
              u_repeat=1.0, v_repeat=1.0, mat_idx=0, pad=0.028):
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
            rr = r0 + (r1 - r0) * t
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

        # Reinforced Shoulder Yoke Mantle Bolsters (base anchor for the fluted shoulder-mantle lapels!)
        for s in (-1.0, 1.0):
            bolster_pts = [
                (s * 0.195, -0.085, 0.545),
                (s * 0.305, -0.055, 0.518),
                (s * 0.418, -0.015, 0.478),
                (s * 0.495,  0.045, 0.432),
            ]
            self.tube(bolster_pts, 0.034, T_COLLAR, 0.028, segs=16, rx_scale=1.15, ry_scale=0.85)
            # Riveted hammered-brass trim bar along shoulder bolster base
            brass_pts = [(p[0], p[1] - 0.026, p[2] + 0.008) for p in bolster_pts]
            self.tube(brass_pts, 0.0085, T_BRASS, 0.007, segs=12)

        # --- B. Cohesive Layered Fluted Dark-Leather & Brushed-Steel Shoulder-Mantle Lapels ---
        # Honors Sol's iconic fanned wing-like shoulder silhouette from sol.png as a continuous sculpted
        # accordion-pleated dark-slate freight-steward mantle with brushed-steel structural spine ribs!
        for s in (-1.0, 1.0):
            n_u_fan = 45   # 9 deep pleated flutes across the wing width (zero gaps!)
            n_v_fan = 12   # bottom bolster anchor -> sweeping upper crest
            fan_front, fan_back, fan_uv = [], [], []
            for iv in range(n_v_fan):
                v = iv / float(n_v_fan - 1)  # 0 = anchored in shoulder bolster, 1 = upper scalloped wing crest
                f_row, b_row, uv_row = [], [], []
                for iu in range(n_u_fan):
                    u = iu / float(n_u_fan - 1)  # 0 = inner near collar, 1 = outer shoulder tip
                    # Base anchor sweeps along top of shoulder bolster
                    bx = s * (0.205 + 0.245 * u)
                    by = 0.020 + 0.048 * u - 0.015 * sin(u * pi)
                    bz = 0.532 - 0.080 * u
                    # Scalloped wing crest sweeping proudly upward & outward (z ~ 0.66..0.77, x ~ 0.30..0.57)
                    pleat_wave = cos(u * 8.0 * tau)  # 9 crisp sculptural flutes!
                    scallop = 0.014 * (0.5 + 0.5 * pleat_wave) * (v ** 1.4)
                    tx = s * (0.298 + 0.275 * u)
                    ty = 0.070 + 0.060 * u
                    tz = 0.658 + 0.106 * (u ** 0.72) - 0.016 * max(0.0, u - 0.85) * 5.5 + scallop
                    # Quadratic curve sweeping gracefully outward & slightly back
                    mx = 0.5 * (bx + tx) + s * 0.012 * sin(u * pi)
                    my = 0.5 * (by + ty) - 0.020
                    mz = 0.5 * (bz + tz) + 0.016

                    p0, p1, p2 = Vector((bx, by, bz)), Vector((mx, my, mz)), Vector((tx, ty, tz))
                    c = (1 - v) ** 2 * p0 + 2 * (1 - v) * v * p1 + v ** 2 * p2
                    # Accordion pleat relief perpendicular to wing surface
                    pleat_depth = 0.016 * pleat_wave * (0.35 + 0.65 * v)
                    half_th = 0.011 * (1.0 - 0.45 * v)
                    fwd = Vector((-s * 0.18, -0.96, 0.20)).normalized()
                    pf = c + fwd * (pleat_depth + half_th)
                    pb = c + fwd * (pleat_depth - half_th)
                    f_row.append((pf.x, pf.y, pf.z))
                    b_row.append((pb.x, pb.y, pb.z))
                    uv_row.append((u, v))
                fan_front.append(f_row)
                fan_back.append(b_row)
                fan_uv.append(uv_row)

            # Stitch watertight solid pleated mantle wing
            n_pts = n_v_fan * n_u_fan
            v_fan = [pt for row in fan_front for pt in row] + [pt for row in fan_back for pt in row]
            f_fan, u_fan = [], []
            def ff(iv, iu): return iv * n_u_fan + iu
            def fb(iv, iu): return n_pts + iv * n_u_fan + iu
            for iv in range(n_v_fan - 1):
                for iu in range(n_u_fan - 1):
                    f_fan.append((ff(iv, iu), ff(iv, iu + 1), ff(iv + 1, iu + 1), ff(iv + 1, iu)))
                    u_fan.extend([fan_uv[iv][iu], fan_uv[iv][iu + 1], fan_uv[iv + 1][iu + 1], fan_uv[iv + 1][iu]])
                    f_fan.append((fb(iv, iu), fb(iv + 1, iu), fb(iv + 1, iu + 1), fb(iv, iu + 1)))
                    u_fan.extend([fan_uv[iv][iu], fan_uv[iv + 1][iu], fan_uv[iv + 1][iu + 1], fan_uv[iv][iu + 1]])
            # Perimeter edges (top crest, bottom base, inner & outer edges)
            for iu in range(n_u_fan - 1):
                f_fan.append((ff(n_v_fan - 1, iu), ff(n_v_fan - 1, iu + 1), fb(n_v_fan - 1, iu + 1), fb(n_v_fan - 1, iu)))
                u_fan.extend([fan_uv[n_v_fan - 1][iu], fan_uv[n_v_fan - 1][iu + 1], fan_uv[n_v_fan - 1][iu + 1], fan_uv[n_v_fan - 1][iu]])
                f_fan.append((ff(0, iu + 1), ff(0, iu), fb(0, iu), fb(0, iu + 1)))
                u_fan.extend([fan_uv[0][iu + 1], fan_uv[0][iu], fan_uv[0][iu], fan_uv[0][iu + 1]])
            for iv in range(n_v_fan - 1):
                f_fan.append((ff(iv + 1, 0), ff(iv, 0), fb(iv, 0), fb(iv + 1, 0)))
                u_fan.extend([fan_uv[iv + 1][0], fan_uv[iv][0], fan_uv[iv][0], fan_uv[iv + 1][0]])
                f_fan.append((ff(iv, n_u_fan - 1), ff(iv + 1, n_u_fan - 1), fb(iv + 1, n_u_fan - 1), fb(iv, n_u_fan - 1)))
                u_fan.extend([fan_uv[iv][n_u_fan - 1], fan_uv[iv + 1][n_u_fan - 1], fan_uv[iv + 1][n_u_fan - 1], fan_uv[iv][n_u_fan - 1]])
            self._add(v_fan, f_fan, u_fan, T_COLLAR, smooth=True, recalc=True)

            # Slim brushed-titanium reinforcement ribs running cleanly along the 9 raised flute crests + brass base rivets
            for k in range(9):
                iu_crest = int(round(k * (n_u_fan - 1) / 8.0))
                rib_pts = [fan_front[iv][iu_crest] for iv in range(0, n_v_fan, 2)]
                self.tube(rib_pts, 0.0042, T_STEEL, 0.0022, segs=8)
                p_riv = fan_front[1][iu_crest]
                self.orb((p_riv[0], p_riv[1] - 0.006, p_riv[2]), (0.0065, 0.005, 0.0065), T_BRASS, segs=10, rings_n=6)

        # --- C. Thick Ribbed Pressure Neck-Collar with Hammered-Brass Ring (z = 0.535 .. 0.688) ---
        # Lower ribbed slate collar flange
        self.lathe([
            (0.530, 0.232, 0.215, 0.005),
            (0.548, 0.228, 0.210, 0.002),
            (0.562, 0.212, 0.198, 0.000),
            (0.576, 0.218, 0.204, 0.000),
            (0.592, 0.204, 0.192, 0.000),
        ], T_COLLAR, segs=48, u_repeat=2.0)
        # Sculpted rubberized/leather lower collar rib torus
        self.torus((0.0, 0.000, 0.574), (0.0, 0.0, 1.0), 0.209, 0.017, T_COLLAR, segs=48, tube_segs=14, sx=1.03, sy=0.96)

        # Signature Central Hammered-Brass Neck-Collar Ring (z = 0.594 .. 0.630)
        self.lathe([
            (0.590, 0.198, 0.188, -0.002),
            (0.598, 0.214, 0.202, -0.002),
            (0.612, 0.218, 0.206, -0.002),
            (0.624, 0.214, 0.202, -0.002),
            (0.632, 0.196, 0.186, -0.002),
        ], T_BRASS, segs=48, u_repeat=2.0)
        # Recessed brushed-titanium clamp bolts around the brass pressure ring
        for b_i in range(12):
            ba = tau * (b_i + 0.5) / 12.0
            bx = 0.218 * cos(ba)
            by = -0.002 + 0.206 * sin(ba)
            self.orb((bx, by, 0.612), (0.0075, 0.0075, 0.0075), T_STEEL, segs=10, rings_n=6)

        # Upper ribbed dark-slate pressure gasket collar tucking cleanly under Sol's jaw & throat folds
        self.torus((0.0, -0.002, 0.646), (0.0, 0.0, 1.0), 0.194, 0.016, T_COLLAR, segs=48, tube_segs=14, sx=1.03, sy=0.96)
        self.torus((0.0, -0.002, 0.672), (0.0, 0.0, 1.0), 0.184, 0.014, T_COLLAR, segs=48, tube_segs=14, sx=1.03, sy=0.96)
        self.lathe([
            (0.630, 0.186, 0.178, -0.002),
            (0.688, 0.172, 0.166, -0.002),
        ], T_COLLAR, segs=44)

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

        # --- E. Engraved Hammered-Brass Freight-Steward Ledger / Manifest Clasp (Center Chest) ---
        self.box((0.0, -0.348, 0.422), (0.056, 0.012, 0.044), T_LEATHER, bevel=0.004, rot_euler=(0.14, 0.0, 0.0))
        self.box((0.0, -0.356, 0.422), (0.046, 0.008, 0.034), T_LEDGER, bevel=0.003, rot_euler=(0.14, 0.0, 0.0))
        # Top brass clasp hinge bar + corner brass rivets
        self.box((0.0, -0.360, 0.454), (0.036, 0.009, 0.008), T_BRASS, bevel=0.003, rot_euler=(0.14, 0.0, 0.0))
        for rx in (-0.037, 0.037):
            for rz in (0.396, 0.446):
                self.orb((rx, -0.362, rz), (0.005, 0.004, 0.005), T_BRASS, segs=8, rings_n=6)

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

                # 7. Seamless Muscular Temporal Ear-Root Collars at (x = +-0.225, y = +0.02, z = 0.953)
                # Broadens gently around the ear-root hinge so flapping ears NEVER expose a seam or gap!
                ear_root = _gauss2(y, zw, EAR_ROOT_Y, EAR_ROOT_Z, 0.085, 0.165) * _smoothstep(0.14, 0.24, abs_x)
                x += (1.0 if x >= 0 else -1.0) * 0.026 * ear_root
                # Subtle concentric vertical skin folds right in front of the ear root (temple-to-ear softening!)
                pre_ear_fold = 0.0055 * sin((y + 0.05) * 95.0) * _gauss2(y, zw, -0.055, 0.94, 0.048, 0.135) * _smoothstep(0.18, 0.25, abs_x)
                x += (1.0 if x >= 0 else -1.0) * pre_ear_fold

                # 8. Sculpted Lower Throat / Chin Dewlap Folds tapering smoothly into pressure collar
                if zw < 0.77 and front > 0.15:
                    chin_fold = 0.0065 * sin((zw - 0.64) * 145.0) * _smoothstep(0.77, 0.72, zw) * _smoothstep(0.63, 0.67, zw) * front
                    y -= chin_fold

                # Store in Head-local coords (subtract NECK_Z)
                row.append((x, y, z - NECK_Z))
            rows.append(row)

        # Build cranium mesh with per-face tile assignment:
        # Brow ridge crest faces use T_BROW (darker heavy charcoal-plum hide) smoothly contoured along the brow arch,
        # while the rest of the head uses T_HIDE!
        verts_h = [pt for row in rows for pt in row]
        faces_hide, uvs_hide = [], []
        faces_brow, uvs_brow = [], []
        m_h = n_v - 1
        for r in range(m_h):
            v0, v1 = r / float(m_h), (r + 1) / float(m_h)
            for j in range(n_u):
                jn = (j + 1) % n_u
                u0 = (j / float(n_u)) * 2.0
                u1 = ((j + 1) / float(n_u)) * 2.0
                u0w = u0 % 1.0
                u1w = u1 % 1.0
                if u1w <= u0w and u1 > u0:
                    u1w = 1.0
                a, b = r * n_u + j, r * n_u + jn
                c, d = (r + 1) * n_u + jn, (r + 1) * n_u + j
                faces_hide.append((a, b, c, d))
                uvs_hide.extend([(u0w, v0), (u1w, v0), (u1w, v1), (u0w, v1)])
        # Top and bottom caps
        bot = list(reversed(range(n_u)))
        faces_hide.append(tuple(bot))
        uvs_hide.extend([(0.5 + 0.42 * cos(tau * j / n_u), 0.5 + 0.42 * sin(tau * j / n_u)) for j in bot])
        top = list(range(m_h * n_u, (m_h + 1) * n_u))
        faces_hide.append(tuple(top))
        uvs_hide.extend([(0.5 + 0.42 * cos(tau * j / n_u), 0.5 + 0.42 * sin(tau * j / n_u)) for j in top])
        self._add(verts_h, faces_hide, uvs_hide, T_HIDE, smooth=True, recalc=True)

        # --- B. Organic Sculpted Heavy Brow Ridge Cushion Folds (seamlessly hugging supraorbital bone!) ---
        # Gives Sol his unmistakable warm expressive dark brow contour from sol.png seamlessly blended into the forehead!
        for s in (-1.0, 1.0):
            brow_rows = []
            n_bl = 24
            n_bc = 18
            for il in range(n_bl):
                t = il / float(n_bl - 1)  # 0 = inner glabella beside trunk root, 1 = outer lateral temporal brow
                bx = s * (0.068 + 0.168 * t)
                # Curves cleanly around the sculpted forehead contour so it embeds deeply into the skull!
                by = -0.268 + 0.104 * (t ** 1.85) - 0.016 * sin(t * pi)
                bz = 1.050 + 0.028 * sin(t * pi * 0.90) - 0.016 * (t ** 2.2) - NECK_Z
                env = sin(t * pi) ** 0.65
                r_z = 0.011 + 0.016 * env
                r_y = 0.018 + 0.018 * env
                t_next = min(1.0, t + 0.02)
                nx_b = s * (0.068 + 0.168 * t_next)
                ny_b = -0.268 + 0.104 * (t_next ** 1.85) - 0.016 * sin(t_next * pi)
                nz_b = 1.050 + 0.028 * sin(t_next * pi * 0.90) - 0.016 * (t_next ** 2.2) - NECK_Z
                tang = Vector((nx_b - bx, ny_b - by, nz_b - bz))
                if tang.length < 1e-6:
                    tang = Vector((s, 0.0, 0.0))
                tang.normalize()
                up = Vector((0.0, 0.18, 1.0)).normalized()
                up = (up - tang * up.dot(tang)).normalized()
                fwd = tang.cross(up).normalized()
                if fwd.y > 0:
                    fwd = -fwd
                row = []
                for jc in range(n_bc):
                    ang = tau * jc / n_bc
                    wrink = 1.0 + 0.04 * sin(t * 18.0 + ang * 2.0) * env
                    q = Vector((bx, by, bz)) + fwd * (r_y * wrink * cos(ang)) + up * (r_z * wrink * sin(ang))
                    row.append((q.x, q.y, q.z))
                brow_rows.append(row)
            self.rings(brow_rows, T_BROW, smooth=True, cap_bottom=True, cap_top=True)

        # --- C. Sculpted Warm Hooded Upper & Lower Eyelid Folds (calm, soulful, wise gaze!) ---
        for s in (-1.0, 1.0):
            ex, ey, ez = s * EYE_X, EYE_Y, EYE_Z - NECK_Z
            # Recessed deep orbital backing behind eyeball (zero gap during blinks!)
            self.orb((ex, ey + 0.020, ez), (EYE_R * 1.18, EYE_R * 0.78, EYE_R * 1.14), T_BROW, segs=22, rings_n=12)

            # Skin-colored (T_HIDE!) attentive hooded upper eyelid draping warmly over top ~12% of iris + soft wrinkled lower lid pouch!
            for lid_sign, z_off, thick, tile_lid in [
                ( 1.0,  0.0305, 0.0160, T_HIDE),   # Attentive, kindly hooded upper elephant eyelid
                (-1.0, -0.0335, 0.0140, T_HIDE),   # Soft wrinkled lower eyelid pouch
            ]:
                lid_pts = []
                for k in range(15):
                    u = (k / 14.0) * 2.0 - 1.0  # -1 = inner corner, +1 = outer corner
                    lx = ex + s * (EYE_R * 1.16) * u
                    arc = max(0.0, 1.0 - 0.86 * u * u) ** 0.65
                    ly = ey - EYE_R * 0.95 * arc + 0.016 * (u * u)
                    lz = ez + z_off * arc + lid_sign * 0.004 * (1.0 - u * u) - 0.004 * u
                    lid_pts.append((lx, ly, lz))
                self.tube(lid_pts, thick * 0.56, tile_lid, thick * 0.56, segs=12, rx_scale=1.15, ry_scale=0.88)
                mid_lid = lid_pts[2:-2]
                mid_lid_shifted = [(p[0], p[1] - 0.005, p[2] + lid_sign * 0.0085) for p in mid_lid]
                self.tube(mid_lid_shifted, thick * 0.85, tile_lid, thick * 0.85, segs=12, rx_scale=1.08, ry_scale=0.76)

            # Delicate thin dark lash-line margin tucked right at upper lid edge
            lash_pts = []
            for k in range(13):
                u = (k / 12.0) * 2.0 - 1.0
                lx = ex + s * (EYE_R * 1.04) * u
                arc = max(0.0, 1.0 - 0.88 * u * u) ** 0.65
                ly = ey - EYE_R * 1.00 * arc + 0.014 * (u * u)
                lz = ez + 0.0225 * arc - 0.003 * u
                lash_pts.append((lx, ly, lz))
            self.tube(lash_pts, 0.0040, T_BROW, 0.0036, segs=10)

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
            n_tr = 36
            n_ts = 28
            ts = np.linspace(0.0, 1.0, n_tr)
            # Smooth quadratic-interpolated spline via np.poly1d / Savitzky-smooth blending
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
                    # Subtle realistic oval ivory cross-section + micro longitudinal fluting
                    flute = 1.0 + 0.018 * cos(5.0 * a) * (1.0 - 0.7 * ts[i])
                    q = p + right * (rr * 0.94 * flute * cos(a)) + up * (rr * 1.06 * flute * sin(a))
                    row.append((q.x, q.y, q.z))
                    if i >= 6:  # outside lip sheath -> track for trunk clearance check!
                        self.tusk_points.append((q.x, q.y, q.z + NECK_Z))
                tusk_rows.append(row)
            self.rings(tusk_rows, T_IVORY, smooth=True, cap_bottom=True, cap_top=True)

            # Seamless Skin-Colored (T_HIDE!) Fleshy Upper-Lip Tusk Pouch flowing organically out of the cheek!
            sheath_rows = []
            for k in range(10):
                u = k / 9.0
                idx_s = int(round(u * 8))
                p = spine_pts[idx_s]
                tang = (spine_pts[idx_s + 1] - spine_pts[max(idx_s - 1, 0)]).normalized()
                right = Vector((1.0, 0.0, 0.0))
                right = (right - tang * right.dot(tang)).normalized()
                up = tang.cross(right).normalized()
                # Broadly flared into the malar cheek at top (u=0), hugging tusk snugly at lip edge (u=1)
                r_sh = float(pr_s[idx_s]) + 0.007 + 0.044 * ((1.0 - u) ** 1.45) + 0.003 * sin(u * pi)
                row = []
                for j in range(24):
                    a = tau * j / 24
                    fold = 1.0 + 0.03 * sin(5.0 * a + u * 3.0) * sin(u * pi)
                    q = p + right * (r_sh * fold * cos(a)) + up * (r_sh * 1.06 * fold * sin(a))
                    row.append((q.x, q.y, q.z))
                sheath_rows.append(row)
            self.rings(sheath_rows, T_HIDE, smooth=True, cap_bottom=True, cap_top=True)
            # Subtle thin recessed dark gum-margin ring right where ivory exits the lip pouch
            p_gum = spine_pts[8]
            t_gum = (spine_pts[9] - spine_pts[7]).normalized()
            self.torus((p_gum.x, p_gum.y, p_gum.z), (t_gum.x, t_gum.y, t_gum.z),
                       float(pr_s[8]) + 0.003, 0.0055, T_BROW, segs=24, tube_segs=10)

            # Sol's Iconic Hammered-Brass Band Ring around his Right Tusk (+X / viewer's right matching sol.png!)
            if s > 0:
                idx_mid = 20  # t ~ 0.57, z_world ~ 0.70m (matches sol.png!)
                p_ring = spine_pts[idx_mid]
                tang_r = (spine_pts[idx_mid + 1] - spine_pts[idx_mid - 1]).normalized()
                r_tusk_mid = float(pr_s[idx_mid])
                # Sculpted beveled hammered-brass band sleeve + upper & lower raised bead rims!
                right_r = Vector((1.0, 0.0, 0.0))
                right_r = (right_r - tang_r * right_r.dot(tang_r)).normalized()
                up_r = tang_r.cross(right_r).normalized()
                ring_prof = [
                    (-0.014, r_tusk_mid + 0.001),
                    (-0.011, r_tusk_mid + 0.0075),
                    (-0.006, r_tusk_mid + 0.0055),
                    ( 0.000, r_tusk_mid + 0.0068),
                    ( 0.006, r_tusk_mid + 0.0055),
                    ( 0.011, r_tusk_mid + 0.0075),
                    ( 0.014, r_tusk_mid + 0.001),
                ]
                band_rows = []
                for dz_r, rad_b in ring_prof:
                    c_r = p_ring + tang_r * dz_r
                    row = []
                    for j in range(32):
                        a = tau * j / 32
                        q = c_r + right_r * (rad_b * 0.96 * cos(a)) + up_r * (rad_b * 1.07 * sin(a))
                        row.append((q.x, q.y, q.z))
                    band_rows.append(row)
                self.rings(band_rows, T_BRASS, smooth=True, cap_bottom=True, cap_top=True)
                # Micro-rivet clasp seam on outer side of brass tusk band
                rivet_p = p_ring + right_r * (r_tusk_mid + 0.008)
                self.orb((rivet_p.x, rivet_p.y, rivet_p.z), (0.0045, 0.0045, 0.0045), T_BRASS, segs=10, rings_n=6)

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
                    # Organic elephant ear outline profile matching sol.png's iconic broad scalloped silhouette:
                    # Top crest rises proudly to +0.325m, bottom lobe tapers cleanly to -0.295m, outer reach ~0.365m!
                    v_centered = v * 2.0 - 1.0  # -1 .. +1
                    # Outer vertical span widens smoothly from root (0.15m) out to broad pinna (0.31m)
                    z_top = 0.165 + 0.165 * sin(u * pi * 0.62) ** 0.72
                    z_bot = -0.145 - 0.155 * sin(u * pi * 0.56) ** 0.85
                    # Organic subtle upper ear fold arch & lower lobe sweep
                    z_span = z_bot + (z_top - z_bot) * v

                    # Lateral reach shaped like a real African/forest elephant ear (broad upper-mid flap, graceful lower taper)
                    # Subtle asymmetric weathering notch along outer margin!
                    notch = (
                        -0.014 * _gauss(v, 0.34 if s > 0 else 0.72, 0.042)
                        - 0.009 * _gauss(v, 0.68 if s > 0 else 0.28, 0.036)
                    ) * (u ** 2.5)
                    lobe_shape = (
                        0.68 + 0.32 * sin(v * pi) ** 0.55
                        + 0.10 * _gauss(v, 0.74, 0.24)
                        - 0.16 * ((1.0 - v) ** 2.2)
                    )
                    max_reach = (0.358 * lobe_shape + notch)
                    # Start slightly embedded inside head (-0.042m) so ear NEVER detaches during flapping!
                    x_local = s * (-0.042 + (max_reach + 0.042) * (u ** 0.92))

                    # Natural forward cup (gentle organic S-dish curving slightly toward viewer, then curling softly at edge)
                    cup_y = (
                        0.018 * (1.0 - u)
                        - 0.072 * sin(u * pi * 0.78) * (0.65 + 0.35 * sin(v * pi))
                        + 0.024 * (u ** 3.0) * _gauss(v, 0.85, 0.28)  # subtle rolled top helix curl back
                        + 0.018 * (v_centered ** 2) * u
                    )

                    # 3D Sculpted Branching Vascular Vein Ridges on the inner (front) face (aligning with Tile 3 veins!)
                    du_v = u - 0.02
                    dv_v = v - 0.52
                    rad_v = sqrt(du_v * du_v + dv_v * dv_v + 1e-6)
                    ang_v = atan2(dv_v, max(du_v, 0.01))
                    vein_h = 0.0
                    for k, b_ang in enumerate((-0.92, -0.58, -0.26, 0.02, 0.30, 0.62, 0.96)):
                        wig = 0.055 * sin(rad_v * 11.0 + k * 1.9)
                        w_ang = (0.022 + 0.012 * (1.0 - min(rad_v, 1.0))) / max(rad_v + 0.18, 0.18)
                        vein_h = max(vein_h, exp(-(((ang_v - (b_ang + wig)) / max(w_ang, 0.016)) ** 2)))
                    vein_env = _smoothstep(0.08, 0.20, rad_v) * _smoothstep(0.94, 0.78, u) * sin(v * pi) ** 0.35
                    vein_relief = 0.0068 * vein_h * vein_env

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

            # Soft thickened fleshy ear-root concha bolster blending ear seamlessly into the temporal side of Head
            self.orb((-s * 0.005, -0.015, 0.005), (0.056, 0.058, 0.145), T_HIDE, segs=20, rings_n=12)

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
                _atlas_uv(T_TRUNK, u0, v0, pad=0.022),
                _atlas_uv(T_TRUNK, u1, v0, pad=0.022),
                _atlas_uv(T_TRUNK, u1, v1, pad=0.022),
                _atlas_uv(T_TRUNK, u0, v1, pad=0.022),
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
        bpy.context.scene["credit"] = "Team 2A — Forge Meridian (Priya Nair)"

        # Place Body & Head directly at scene root so Godot imports sol/Body and sol/Head
        # (matching BOTH sunday_actor.gd AND test_sunday_booth.gd's actor.get_node("sol/Head/Trunk")!)
        total_tris = 0
        body_obj, t = self._build_group_object("Body", None, (0.0, 0.0, 0.0), mats)
        total_tris += t
        head_obj, t = self._build_group_object("Head", None, (0.0, 0.0, NECK_Z), mats)
        total_tris += t

        # Trunk (child of Head, pivot (0, 0, 0) local = (0, 0, 0.62) world)
        trunk_obj = self.build_trunk_object(head_obj, mats)
        total_tris += len(trunk_obj.data.polygons) * 2

        # Eyes (children of Head, pivoted at eyeball centers!)
        for idx, s in enumerate((-1.0, 1.0)):
            _, t = self._build_group_object(
                f"Eye{idx}", head_obj, (s * EYE_X, EYE_Y, EYE_Z - NECK_Z), mats
            )
            total_tris += t

        # Ears (children of Head, pivoted at ear roots!)
        for idx, s in enumerate((-1.0, 1.0)):
            _, t = self._build_group_object(
                f"Ear{idx}", head_obj, (s * EAR_ROOT_X, EAR_ROOT_Y, EAR_ROOT_Z - NECK_Z), mats
            )
            total_tris += t

        assert head_obj.data.shape_keys is None, "Head (and tusks) must have 0 shape keys!"
        assert trunk_obj.data.shape_keys is not None and len(trunk_obj.data.shape_keys.key_blocks) == 44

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
    builder.build_eyes()
    builder.build_ears()
    builder.save()


if __name__ == "__main__":
    main()
