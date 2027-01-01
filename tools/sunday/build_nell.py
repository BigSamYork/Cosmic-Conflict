"""Blender 5.3.1 photorealistic cinema & booth actor generator for Nell (Night-Line Mantis Timekeeper).

Specialist: Kenji Sato — Exoskeleton, Scale & Damaged-Fleet 3D Specialist
Reference Target: tools/sunday/textures/nano_banana/nell_nano.png + Clara Lindqvist Wave 1 Spec

Mandatory Shared Node Hierarchy Contract (matches sunday_actor.gd + test_sunday_booth.gd):
  Blender space: -Y is FRONT, +Z is UP, +X is RIGHT.
  Top-level scene objects (imported under Godot root 'nell'):
    ├── Body      (MeshInstance3D, pivot (0, 0, 0), z = 0.0..0.64 + FreeCAD twin-D-ring collar, buckles & chronometer)
    ├── Cloak     (MeshInstance3D, pivot (0, 0, 0), flowing tattered charcoal wool cloak w/ Basis, Flow, Sway)
    ├── Hood      (MeshInstance3D, pivot (0, 0, 0.60), frayed charcoal wool hood clearing Feel0/1 w/ Basis, Flow, Sway)
    ├── Head      (MeshInstance3D, pivot (0, 0, 0.62), beveled overlapping chitin sclerites, 0 blend shapes)
    │     ├── Eye0, Eye1           (±0.212, -0.118, 0.990 world — 68+ golden-olive hex ommatidia)
    │     ├── UpperLid0, UpperLid1 (same eye center pivot — chitinous upper orbital shutters)
    │     ├── LowerLid0, LowerLid1 (same eye center pivot — chitinous lower orbital shutters)
    │     ├── Feel0, Feel1         (±0.068, -0.156, 1.118 world — swept segmented antennae)
    │     ├── Jaw0, Jaw1           (±0.084, -0.188, 0.842 world — serrated mandibles + maxillary palps)
    │     └── Mouth                ( 0.000, -0.155, 0.804 world — hinged chitinous labium + labial palps)
    ├── Arm0 -> Forearm0 -> Hand0  (+X articulated mantis-traveler arm & sculpted chitinous hand)
    └── Arm1 -> Forearm1 -> Hand1  (-X articulated mantis-traveler arm & sculpted chitinous hand)
"""
from collections import defaultdict
from math import cos, exp, pi, radians as rad, sin, sqrt, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

T_FACE_NANO = 0        # Photographic frontal chitin projection from nell_nano.png (#5a7878 -> #7b8464)
T_CHITIN_SCLERITE = 1  # Pitted & scratched slate-teal / muted-olive sclerites (roughness 0.24..0.74)
T_CHITIN_MANDIBLE = 2  # Muted-olive -> dark-obsidian serrated mandible, palp & labium chitin + inlaid slits
T_EYE_HEX = 3          # 68+ ultra-fine golden-olive & emerald hexagonal ommatidia (Mat 2)
T_OCELLI_INLAY = 4     # Flush smoked-amber / olive-jade median ocellus inlay (Mat 1)
T_CLOAK_CHARCOAL = 5   # Frayed weathered charcoal wool-twill navigator cloak & hood
T_SCARF_OLIVE = 6      # Weathered charcoal-olive ribbed under-tunic, scarf & inner hood lining
T_LEATHER = 7          # Stitched frontier saddle-leather harness straps
T_BRASS = 8            # Tarnished antique brass (twin-D-ring collar clasp, chronometer, buckles)
T_ANTENNA_SEG = 9      # Segmented dark-umber & slate-olive swept antennae
T_TITANIUM = 10        # Scratched brushed gunmetal / titanium hardware
T_DIAL_PAPER = 11      # Left half = Timetable Slip; Right half = Enamel Chronometer Dial

HEAD_PIVOT = Vector((0.0, 0.0, 0.62))
HOOD_PIVOT = Vector((0.0, 0.0, 0.60))
EYE_R_X = 0.072
EYE_R_Y = 0.068
EYE_R_Z = 0.088

WORLD_PIVOTS = {
    "Body": Vector((0.0, 0.0, 0.0)),
    "Cloak": Vector((0.0, 0.0, 0.0)),
    "Hood": HOOD_PIVOT,
    "Head": HEAD_PIVOT,
    "Eye0": Vector((+0.212, -0.118, 0.990)),
    "Eye1": Vector((-0.212, -0.118, 0.990)),
    "UpperLid0": Vector((+0.212, -0.118, 0.990)),
    "UpperLid1": Vector((-0.212, -0.118, 0.990)),
    "LowerLid0": Vector((+0.212, -0.118, 0.990)),
    "LowerLid1": Vector((-0.212, -0.118, 0.990)),
    "Feel0": Vector((+0.068, -0.156, 1.118)),
    "Feel1": Vector((-0.068, -0.156, 1.118)),
    "Jaw0": Vector((+0.084, -0.188, 0.842)),
    "Jaw1": Vector((-0.084, -0.188, 0.842)),
    "Mouth": Vector((0.0, -0.155, 0.804)),
    "Arm0": Vector((+0.308, +0.014, 0.492)),
    "Forearm0": Vector((+0.398, -0.032, 0.205)),
    "Hand0": Vector((+0.242, -0.282, 0.272)),
    "Arm1": Vector((-0.308, +0.014, 0.492)),
    "Forearm1": Vector((-0.398, -0.028, 0.200)),
    "Hand1": Vector((-0.248, -0.276, 0.252)),
}

PARENTS = {
    "Body": None,
    "Cloak": None,
    "Hood": None,
    "Head": None,
    "Eye0": "Head", "Eye1": "Head",
    "UpperLid0": "Head", "UpperLid1": "Head",
    "LowerLid0": "Head", "LowerLid1": "Head",
    "Feel0": "Head", "Feel1": "Head",
    "Jaw0": "Head", "Jaw1": "Head",
    "Mouth": "Head",
    "Arm0": None, "Forearm0": "Arm0", "Hand0": "Forearm0",
    "Arm1": None, "Forearm1": "Arm1", "Hand1": "Forearm1",
}


def _clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = _clamp((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _gauss(x: float, mu: float, sig: float) -> float:
    d = (x - mu) / max(sig, 1e-6)
    return exp(-0.5 * d * d)


def _atlas_uv(tile: int, u: float, v: float, pad: float = 0.022):
    tx, ty = tile % 4, tile // 4
    uw = _clamp(u, 0.0, 1.0)
    vw = _clamp(v, 0.0, 1.0)
    span = 1.0 - 2.0 * pad
    return ((tx + pad + span * uw) / 4.0, (ty + pad + span * vw) / 3.0)


def _tile_mat_index(tile: int) -> int:
    if tile == T_OCELLI_INLAY:
        return 1
    if tile == T_EYE_HEX:
        return 2
    return 0


def _find_asset_dir(sub: str) -> Path:
    for base in (Path.cwd(), Path(__file__).resolve().parent):
        cand = base / sub
        if cand.is_dir():
            return cand
    return Path(sub)


def _load_image(path: Path, label: str, linear: bool = False):
    if not path.is_file():
        raise FileNotFoundError(f"Missing Nell PBR texture: {path}")
    im = bpy.data.images.load(str(path.resolve()))
    im.name = label
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def make_nell_materials():
    tex_dir = _find_asset_dir("textures")
    albedo_img = _load_image(tex_dir / "nell_albedo.png", "nell_albedo", linear=False)
    orm_img = _load_image(tex_dir / "nell_orm.png", "nell_orm", linear=True)
    normal_img = _load_image(tex_dir / "nell_normal.png", "nell_normal", linear=True)

    mats = []

    m0 = bpy.data.materials.new("Nell_PBR")
    nt = m0.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = albedo_img
    nt.links.new(ta.outputs[0], bs.inputs["Base Color"])

    to = nt.nodes.new("ShaderNodeTexImage")
    to.image = orm_img
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(to.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sep.outputs[2], bs.inputs["Metallic"])

    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = normal_img
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.95
    nt.links.new(tn.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.38
    mats.append(m0)

    m1 = bpy.data.materials.new("Nell_Ocellus")
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    ta1 = nt1.nodes.new("ShaderNodeTexImage")
    ta1.image = albedo_img
    nt1.links.new(ta1.outputs[0], bs1.inputs["Base Color"])
    nt1.links.new(ta1.outputs[0], bs1.inputs["Emission Color"])
    bs1.inputs["Emission Strength"].default_value = 0.14
    bs1.inputs["Roughness"].default_value = 0.16
    bs1.inputs["Metallic"].default_value = 0.04
    if "Coat Weight" in bs1.inputs:
        bs1.inputs["Coat Weight"].default_value = 0.65
        bs1.inputs["Coat Roughness"].default_value = 0.10
    mats.append(m1)

    m2 = bpy.data.materials.new("Nell_CompoundEye")
    nt2 = m2.node_tree
    bs2 = nt2.nodes.get("Principled BSDF")
    ta2 = nt2.nodes.new("ShaderNodeTexImage")
    ta2.image = albedo_img
    nt2.links.new(ta2.outputs[0], bs2.inputs["Base Color"])
    nt2.links.new(ta2.outputs[0], bs2.inputs["Emission Color"])
    bs2.inputs["Emission Strength"].default_value = 0.12

    to2 = nt2.nodes.new("ShaderNodeTexImage")
    to2.image = orm_img
    sep2 = nt2.nodes.new("ShaderNodeSeparateColor")
    nt2.links.new(to2.outputs[0], sep2.inputs[0])
    nt2.links.new(sep2.outputs[1], bs2.inputs["Roughness"])
    nt2.links.new(sep2.outputs[2], bs2.inputs["Metallic"])

    tn2 = nt2.nodes.new("ShaderNodeTexImage")
    tn2.image = normal_img
    nm2 = nt2.nodes.new("ShaderNodeNormalMap")
    nm2.inputs["Strength"].default_value = 1.45
    nt2.links.new(tn2.outputs[0], nm2.inputs["Color"])
    nt2.links.new(nm2.outputs[0], bs2.inputs["Normal"])
    if "Coat Weight" in bs2.inputs:
        bs2.inputs["Coat Weight"].default_value = 0.85
        bs2.inputs["Coat Roughness"].default_value = 0.06
    mats.append(m2)

    return mats


def attach_cloth_blend_shapes(obj, is_hood: bool = False):
    n_v = len(obj.data.vertices)
    if n_v == 0:
        return
    rest = np.empty(n_v * 3, dtype=np.float64)
    obj.data.vertices.foreach_get("co", rest)
    rest = rest.reshape(-1, 3)
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]

    if is_hood:
        # Gentle aft-only billow so inner navigator hood NEVER moves toward Nell's cranium or Feel0/1!
        z_min, z_max = float(z.min()), float(z.max())
        span = max(z_max - z_min, 0.10)
        up_t = np.clip((z - (z_min + 0.05)) / span, 0.0, 1.0)
        aft_t = np.clip((y - 0.03) / 0.20, 0.0, 1.0)
        pin = (up_t ** 1.3) * aft_t
        dy_flow = 0.018 * pin + 0.005 * np.sin(x * 14.0 + z * 9.0) * pin
        dz_flow = 0.007 * pin * aft_t
        dx_flow = 0.006 * np.sign(x) * pin

        dx_sway = 0.016 * pin * (0.75 + 0.25 * np.cos(z * 8.0))
        dy_sway = 0.006 * np.abs(np.sin(x * 11.0)) * pin
        dz_sway = 0.004 * pin * np.abs(np.sin(x * 7.0))
    else:
        z_top, z_bot = float(z.max()), float(z.min())
        span = max(z_top - z_bot, 0.10)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = t * t * (3.0 - 2.0 * t)
        ripple = np.sin(x * 15.0 + t * 5.0) * 0.014 * pin
        dy_flow = 0.115 * pin + ripple
        dz_flow = 0.032 * pin * t
        dx_flow = 0.024 * np.sign(x) * (np.abs(x) / max(float(np.abs(x).max()), 0.08)) * pin

        dx_sway = 0.095 * pin * (0.75 + 0.25 * np.cos(t * 4.5))
        dy_sway = 0.024 * pin * np.sin(x * 11.0 + t * 5.0)
        dz_sway = 0.014 * pin * np.abs(np.sin(t * pi))

    obj.shape_key_add(name="Basis")
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.slider_min = -1.0
    k_flow.slider_max = 1.5
    k_flow.data.foreach_set("co", (rest + np.column_stack((dx_flow, dy_flow, dz_flow))).astype(np.float32).ravel())

    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.slider_min = -1.2
    k_sway.slider_max = 1.2
    k_sway.data.foreach_set("co", (rest + np.column_stack((dx_sway, dy_sway, dz_sway))).astype(np.float32).ravel())


class NellBuilder:
    def __init__(self):
        self.groups = defaultdict(list)
        self.part = "Body"

    def group(self, name: str):
        self.part = name

    def _to_local(self, pts):
        piv = WORLD_PIVOTS[self.part]
        return [(p[0] - piv.x, p[1] - piv.y, p[2] - piv.z) for p in pts]

    def add_raw(self, world_pts, faces, uvs, tile, smooth=True, recalc=True, pad=0.022, face_tiles=None):
        self.groups[self.part].append((self._to_local(world_pts), faces, uvs, tile, smooth, recalc, pad, face_tiles))

    def add_grid(self, rows, tile, closed_u=False, cap_bot=False, cap_top=False, smooth=True,
                 u_range=(0.0, 1.0), v_range=(0.0, 1.0), pad=0.022, face_tile_fn=None):
        nr = len(rows)
        nc = len(rows[0])
        pts = [tuple(p) for r in rows for p in r]
        faces, uvs = [], []
        ftiles = [] if face_tile_fn is not None else None
        col_lim = nc if closed_u else (nc - 1)
        u0_b, u1_b = u_range
        v0_b, v1_b = v_range
        for ir in range(nr - 1):
            vf0 = v0_b + (v1_b - v0_b) * (ir / float(nr - 1))
            vf1 = v0_b + (v1_b - v0_b) * ((ir + 1) / float(nr - 1))
            for ic in range(col_lim):
                icn = (ic + 1) % nc
                uf0 = u0_b + (u1_b - u0_b) * (ic / float(col_lim))
                uf1 = u0_b + (u1_b - u0_b) * ((ic + 1) / float(col_lim))
                a, b = ir * nc + ic, ir * nc + icn
                c, d = (ir + 1) * nc + icn, (ir + 1) * nc + ic
                faces.append((a, b, c, d))
                uvs.extend([(uf0, vf0), (uf1, vf0), (uf1, vf1), (uf0, vf1)])
                if ftiles is not None:
                    ftiles.append(face_tile_fn(ir, ic, nr - 1, col_lim))
        if closed_u and cap_bot:
            bot = list(reversed(range(nc)))
            faces.append(tuple(bot))
            uvs.extend([(0.5 + 0.4 * cos(tau * k / nc), 0.5 + 0.4 * sin(tau * k / nc)) for k in bot])
            if ftiles is not None:
                ftiles.append(tile)
        if closed_u and cap_top:
            top = list(range((nr - 1) * nc, nr * nc))
            faces.append(tuple(top))
            uvs.extend([(0.5 + 0.4 * cos(tau * k / nc), 0.5 + 0.4 * sin(tau * k / nc)) for k in top])
            if ftiles is not None:
                ftiles.append(tile)
        self.add_raw(pts, faces, uvs, tile, smooth=smooth, recalc=True, pad=pad, face_tiles=ftiles)

    def add_sheet(self, outer_rows, inner_rows, outer_tile, inner_tile, smooth=True):
        nr = len(outer_rows)
        nc = len(outer_rows[0])
        n_half = nr * nc
        pts = [tuple(p) for r in outer_rows for p in r] + [tuple(p) for r in inner_rows for p in r]
        faces, uvs, ftiles = [], [], []

        def uv_at(ir, ic):
            return (ic / float(max(nc - 1, 1)), ir / float(max(nr - 1, 1)))

        for ir in range(nr - 1):
            for ic in range(nc - 1):
                a, b = ir * nc + ic, ir * nc + ic + 1
                c, d = (ir + 1) * nc + ic + 1, (ir + 1) * nc + ic
                faces.append((a, b, c, d))
                uvs.extend([uv_at(ir, ic), uv_at(ir, ic + 1), uv_at(ir + 1, ic + 1), uv_at(ir + 1, ic)])
                ftiles.append(outer_tile)

                ai, bi = n_half + a, n_half + b
                ci, di = n_half + c, n_half + d
                faces.append((bi, ai, di, ci))
                uvs.extend([uv_at(ir, ic + 1), uv_at(ir, ic), uv_at(ir + 1, ic), uv_at(ir + 1, ic + 1)])
                ftiles.append(inner_tile)

        for ic in range(nc - 1):
            faces.append((ic + 1, ic, n_half + ic, n_half + ic + 1))
            uvs.extend([uv_at(0, ic + 1), uv_at(0, ic), uv_at(0, ic), uv_at(0, ic + 1)])
            ftiles.append(outer_tile)
            t0 = (nr - 1) * nc + ic
            faces.append((t0, t0 + 1, n_half + t0 + 1, n_half + t0))
            uvs.extend([uv_at(nr - 1, ic), uv_at(nr - 1, ic + 1), uv_at(nr - 1, ic + 1), uv_at(nr - 1, ic)])
            ftiles.append(outer_tile)
        for ir in range(nr - 1):
            l0, l1 = ir * nc, (ir + 1) * nc
            faces.append((l0, l1, n_half + l1, n_half + l0))
            uvs.extend([uv_at(ir, 0), uv_at(ir + 1, 0), uv_at(ir + 1, 0), uv_at(ir, 0)])
            ftiles.append(outer_tile)
            r0, r1 = ir * nc + nc - 1, (ir + 1) * nc + nc - 1
            faces.append((r1, r0, n_half + r0, n_half + r1))
            uvs.extend([uv_at(ir + 1, nc - 1), uv_at(ir, nc - 1), uv_at(ir, nc - 1), uv_at(ir + 1, nc - 1)])
            ftiles.append(outer_tile)

        self.add_raw(pts, faces, uvs, outer_tile, smooth=smooth, recalc=True, face_tiles=ftiles)

    def add_tube(self, pts, radii, tile, segs=14, cap_ends=True, smooth=True, flatten=1.0, ref_hint=(0, 0, 1)):
        vecs = [Vector(p) for p in pts]
        m = len(vecs)
        tang0 = (vecs[1] - vecs[0]).normalized()
        ref = Vector(ref_hint)
        if abs(tang0.dot(ref)) > 0.90:
            ref = Vector((1.0, 0.0, 0.0))
        u_ax = (ref - tang0 * ref.dot(tang0)).normalized()
        rows = []
        for idx, p in enumerate(vecs):
            tang = (vecs[min(idx + 1, m - 1)] - vecs[max(idx - 1, 0)]).normalized()
            u_ax = (u_ax - tang * u_ax.dot(tang)).normalized()
            v_ax = tang.cross(u_ax).normalized()
            rx = radii[idx] if isinstance(radii, (list, tuple)) else radii
            ry = rx * flatten
            rows.append([tuple(p + u_ax * (rx * cos(tau * k / segs)) + v_ax * (ry * sin(tau * k / segs))) for k in range(segs)])
        self.add_grid(rows, tile, closed_u=True, cap_bot=cap_ends, cap_top=cap_ends, smooth=smooth)

    def add_strap(self, pts, half_w, half_t, tile):
        vecs = [Vector(p) for p in pts]
        rows = []
        for j, p in enumerate(vecs):
            tang = (vecs[min(j + 1, len(vecs) - 1)] - vecs[max(0, j - 1)]).normalized()
            out = Vector((p.x, p.y, 0.0))
            out = Vector((0.0, -1.0, 0.0)) if out.length < 1e-4 else out.normalized()
            out = (out - tang * out.dot(tang)).normalized()
            acr = tang.cross(out).normalized()
            sec = [
                tuple(p + acr * (u * half_w) + out * (v * half_t))
                for u, v in ((-1.0, -0.6), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.6),
                             (1.0, 0.6), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.6))
            ]
            rows.append(sec)
        self.add_grid(rows, tile, closed_u=True, cap_bot=True, cap_top=True, smooth=True)

    def add_cad_obj(self, filename: str, transform: Matrix, tile: int, smooth=True):
        cad_dir = _find_asset_dir("cad")
        p = cad_dir / filename
        if not p.is_file():
            raise FileNotFoundError(f"Missing FreeCAD asset: {p}")
        verts, faces = [], []
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.startswith("v "):
                _, x, y, z = line.split()[:4]
                v_w = transform @ Vector((float(x), float(y), float(z)))
                verts.append((v_w.x, v_w.y, v_w.z))
            elif line.startswith("f "):
                idx = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
                faces.append(tuple(idx))
        arr = np.asarray(verts, dtype=np.float64)
        span = np.maximum(arr.max(axis=0) - arr.min(axis=0), 1e-4)
        norm_c = (arr - arr.min(axis=0)) / span
        uvs = [(float(norm_c[vi, 0]), float(norm_c[vi, 2])) for f in faces for vi in f]
        self.add_raw(verts, faces, uvs, tile, smooth=smooth, recalc=False)

    def build_body(self):
        self.group("Body")
        # Tailored V-tapered navigator wool work-coat torso (slender mantis waist -> broad shoulders, ZERO striped barrel!)
        prof = [
            (0.000, 0.236, 0.168, 0.012),
            (0.090, 0.242, 0.174, 0.010),
            (0.215, 0.262, 0.184, 0.006),
            (0.345, 0.298, 0.198, 0.004),
            (0.470, 0.340, 0.204, 0.006),
            (0.545, 0.232, 0.164, 0.008),
            (0.600, 0.155, 0.136, 0.005),
        ]
        zs, wxs, wys, yoffs = zip(*prof)
        torso_rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = zs[0] + (zs[-1] - zs[0]) * t
            wx = float(np.interp(z, zs, wxs))
            wy = float(np.interp(z, zs, wys))
            yo = float(np.interp(z, zs, yoffs))
            row = []
            for k in range(48):
                a = tau * k / 48.0
                ca, sa = cos(a), sin(a)
                front = max(0.0, -sa)
                sh_pad = 0.016 * _gauss(z, 0.480, 0.045) * (abs(ca) ** 1.5)
                fold = 0.0045 * sin(6.0 * a + 3.5 * t) * sin(pi * t)
                sternum = -0.009 * exp(-((ca / 0.20) ** 2)) * front * sin(pi * t)
                row.append(((wx + sh_pad + fold) * ca, yo + (wy + fold + sternum) * sa, z))
            torso_rows.append(row)
        self.add_grid(torso_rows, T_CLOAK_CHARCOAL, closed_u=True, cap_bot=True, cap_top=True)

        # Inner chitin neck core (completely wrapped by the high weathered woven neck-scarf & cowl folds below!)
        neck_rows = []
        for idx, z in enumerate(np.linspace(0.580, 0.805, 12)):
            t = idx / 11.0
            rx = 0.088 - 0.010 * sin(t * pi)
            ry = 0.082 - 0.008 * sin(t * pi)
            neck_rows.append([(rx * cos(tau * k / 28), -0.016 * t + ry * sin(tau * k / 28), z) for k in range(28)])
        self.add_grid(neck_rows, T_CHITIN_SCLERITE, closed_u=True, cap_bot=False, cap_top=True)

        # 1) High Weathered Woven Neck-Wrap ABOVE & INSIDE the FreeCAD Twin-D-Ring Brass Collar (z = 0.708..0.812m)
        #    Covers 100% of the former stovepipe neck gap while staying aft of Jaw0/1, Mouth & palps (y >= -0.132m)!
        for wrap_i in range(2):
            nw_rows = []
            z_lo = 0.702 + 0.042 * wrap_i
            z_hi = 0.768 + 0.042 * wrap_i
            for v in np.linspace(0.0, 1.0, 12):
                ring = []
                for k in range(48):
                    a = tau * k / 48.0
                    ca, sa = cos(a), sin(a)
                    front = max(0.0, -sa)
                    bulge = sin(pi * v)
                    twist_fold = 0.0055 * sin(4.0 * a + 2.8 * v + 1.7 * wrap_i)
                    rx = 0.126 - 0.006 * wrap_i + 0.010 * bulge + twist_fold
                    ry = 0.114 - 0.005 * wrap_i + 0.009 * bulge + twist_fold
                    # Dip slightly in center-front under hinged labium so speech articulation has ample clearance!
                    front_dip = -0.018 * (front ** 1.8) * (1.0 - 0.35 * v)
                    z_w = z_lo + (z_hi - z_lo) * v + front_dip
                    ring.append((rx * ca, -0.012 + ry * sa, z_w))
                nw_rows.append(ring)
            self.add_grid(nw_rows, T_SCARF_OLIVE, closed_u=True, cap_bot=True, cap_top=True)

        # 2) FreeCAD Twin-D-Ring Tarnished-Brass Collar Clasp raised high beneath mandibles (matching nell_nano.png!)
        m_collar = (
            Matrix.Translation((0.0, -0.012, 0.706))
            @ Euler((rad(8.5), 0.0, 0.0), "XYZ").to_matrix().to_4x4()
            @ Matrix.Scale(1.04, 4)
        )
        self.add_cad_obj("nell_collar_clasp.obj", m_collar, T_BRASS)

        # 3) Heavy Layered Charcoal Wool-Twill & Woven Olive Cowl Folds BELOW Brass Collar onto Broad Shoulders (z = 0.525..0.698m)
        for layer_i in range(3):
            sc_rows = []
            for v in np.linspace(0.0, 1.0, 12):
                ring = []
                for k in range(52):
                    a = tau * k / 52.0
                    ca, sa = cos(a), sin(a)
                    front = max(0.0, -sa)
                    bulge = sin(pi * v)
                    pleat = 0.006 * sin(6.0 * a + 2.1 * layer_i) * bulge
                    # Cascade from wide shoulder cowl (layer 0, z=0.525..0.605) up to snug collar seat (layer 2, z=0.625..0.696)
                    rx = (0.242 - 0.042 * layer_i) + 0.016 * bulge + pleat
                    ry = (0.192 - 0.026 * layer_i) + 0.014 * bulge + pleat
                    z_base = 0.528 + 0.048 * layer_i
                    z_span = 0.072 - 0.004 * layer_i
                    z_s = z_base + z_span * v - 0.024 * (front ** 1.5) * (1.0 - 0.5 * v)
                    ring.append((rx * ca, -0.008 + ry * sa, z_s))
                sc_rows.append(ring)
            tile_cowl = T_CLOAK_CHARCOAL if layer_i != 1 else T_SCARF_OLIVE
            self.add_grid(sc_rows, tile_cowl, closed_u=True, cap_bot=True, cap_top=True)

        for sx in (-1.0, 1.0):
            strap_pts = [
                (sx * 0.235, +0.148, 0.440),
                (sx * 0.222, +0.020, 0.532),
                (sx * 0.180, -0.138, 0.505),
                (sx * 0.120, -0.200, 0.385),
                (sx * 0.045, -0.198, 0.235),
                (-sx * 0.052, -0.182, 0.085),
            ]
            self.add_strap(strap_pts, half_w=0.026, half_t=0.0055, tile=T_LEATHER)
            b_mat = (
                Matrix.Translation((sx * 0.124, -0.206, 0.392))
                @ Euler((rad(-12.0), rad(sx * 18.0), rad(-sx * 24.0)), "XYZ").to_matrix().to_4x4()
            )
            self.add_cad_obj("nell_buckle.obj", b_mat, T_BRASS)

        belt_pts = [(0.262 * sin(a), -0.188 * cos(a), 0.150) for a in np.linspace(-1.25, 1.25, 22)]
        self.add_strap(belt_pts, half_w=0.028, half_t=0.006, tile=T_LEATHER)

        chrono_pos = Vector((0.098, -0.206, 0.312))
        chrono_rot = Euler((rad(-10.0), rad(14.0), rad(-8.0)), "XYZ").to_matrix().to_4x4()
        m_chrono = Matrix.Translation(chrono_pos) @ chrono_rot
        self.add_cad_obj("nell_chronometer.obj", m_chrono, T_BRASS)

        dial_n = 28
        r_dial = 0.036
        d_verts = [tuple(m_chrono @ Vector((0.0, -0.0085, 0.0)))]
        for k in range(dial_n):
            ang = tau * k / dial_n
            d_verts.append(tuple(m_chrono @ Vector((r_dial * cos(ang), -0.0085, r_dial * sin(ang)))))
        d_faces, d_uvs = [], []
        for k in range(dial_n):
            kn = (k + 1) % dial_n
            d_faces.append((0, 1 + kn, 1 + k))
            a0, a1 = tau * kn / dial_n, tau * k / dial_n
            d_uvs.extend([
                (0.75, 0.50),
                (0.75 + 0.22 * cos(a0), 0.50 + 0.44 * sin(a0)),
                (0.75 + 0.22 * cos(a1), 0.50 + 0.44 * sin(a1)),
            ])
        self.add_raw(d_verts, d_faces, d_uvs, T_DIAL_PAPER, smooth=False, recalc=False, pad=0.01)

        card_c = Vector((-0.158, -0.198, 0.305))
        card_r = Euler((rad(-10.0), rad(-22.0), rad(9.0)), "XYZ").to_matrix()
        cw, ch = 0.042, 0.064
        c_corners = [
            tuple(card_c + card_r @ Vector((-cw, 0.0, -ch))),
            tuple(card_c + card_r @ Vector((+cw, 0.0, -ch))),
            tuple(card_c + card_r @ Vector((+cw, 0.0, +ch))),
            tuple(card_c + card_r @ Vector((-cw, 0.0, +ch))),
        ]
        self.add_raw(
            c_corners, [(0, 1, 2, 3)],
            [(0.04, 0.06), (0.46, 0.06), (0.46, 0.94), (0.04, 0.94)],
            T_DIAL_PAPER, smooth=False, recalc=False, pad=0.01
        )

    def _hood_radii_and_amax(self, alpha: float, phi: float):
        """100% Closed Spherical Charcoal Wool-Twill Navigator Hood around C_h = (0, -0.025, 0.955)
        with pole alpha=0 at BACK (+Y):
          - Guarantees r_hood_inner >= r_cranium + 0.035m across entire back occiput, crown & compound eyes!
          - Keeps generous front-brow clearance behind Feel0/1 (±0.068, -0.156, 1.118)!
          - Tapers cleanly into the high draped cowl & cloak shoulders (ZERO vertical slit in back!).
        """
        cp, sp = cos(phi), sin(phi)
        top_w = max(0.0, sp)
        bot_w = max(0.0, -sp)
        side_w = abs(cp)

        # Front opening rim angle alpha_max(phi) from +Y back pole:
        #   phi = +pi/2 (top navigator peak): 0.635*pi -> y = -0.125, z = 1.258 (well behind Feel0/1 at y=-0.156..-0.205!)
        #   phi = 0, pi (±X wide eye arch)  : 0.625*pi -> x = ±0.312, y = -0.115 (framing outer compound eyes like nell_nano.png!)
        #   phi = -pi/2 (back nape hem)     : 0.345*pi -> y = +0.205, z = 0.562 (draped smoothly behind neck into cloak!)
        a_top = 0.635 * pi
        a_side = 0.625 * pi
        a_bot = 0.345 * pi
        a_max = (top_w ** 1.35) * a_top + (side_w ** 1.35) * a_side + (bot_w ** 1.35) * a_bot
        a_max /= max((top_w ** 1.35) + (side_w ** 1.35) + (bot_w ** 1.35), 1e-6)
        # Extend lower-front cowl lapels forward around the brass twin-D-ring collar sides (just like nell_nano.png!)
        front_lapel = _gauss(sp, -0.48, 0.25) * (side_w ** 0.75)
        a_max += 0.14 * pi * front_lapel

        # Wide lateral clearance around compound eyes (sp ~ 0.08), tapering gracefully toward crown & collar!
        eye_band = _gauss(sp, 0.08, 0.36) * _smoothstep(0.28 * pi, 0.52 * pi, alpha)
        collar_taper = _smoothstep(-0.15, -0.85, sp)
        rx_in = 0.296 + 0.068 * eye_band - 0.052 * collar_taper
        ry_in = 0.268 + 0.018 * top_w
        rz_up = 0.344 + 0.024 * _gauss(cp, 0.0, 0.32) * _smoothstep(0.35 * pi, 0.64 * pi, alpha)  # Pointed navigator peak!
        rz_dn = 0.435
        rz_in = rz_up if sp >= 0.0 else (rz_up + (rz_dn - rz_up) * (bot_w ** 0.85))

        dx_u = sin(alpha) * cp
        dy_u = cos(alpha)
        dz_u = sin(alpha) * sp
        inv_r2 = (dx_u / rx_in) ** 2 + (dy_u / ry_in) ** 2 + (dz_u / rz_in) ** 2
        r_in = 1.0 / sqrt(max(inv_r2, 1e-6))

        drape = (0.0065 * (1.0 + sin(6.0 * phi + 3.2 * alpha)) + 0.0035 * (1.0 + cos(11.0 * phi))) * sin(min(pi, alpha * 1.25))
        r_in += drape
        r_out = r_in + 0.020  # 20 mm thick heavy weathered charcoal wool-twill hood wall!
        return r_in, r_out, a_max

    def build_cloak_and_hood(self):
        # --- A. Broadened Shoulder-Draped Charcoal Wool-Twill Navigator Cloak ---
        self.group("Cloak")
        outer_c, inner_c = [], []
        n_v, n_u = 26, 52
        for iv in range(n_v):
            vf = iv / float(n_v - 1)
            o_row, i_row = [], []
            for iu in range(n_u):
                uf = iu / float(n_u - 1)
                # Wraps forward over BOTH shoulders & outer chest (matching nell_nano.png's broad wool shoulders!)
                ang = -1.24 + uf * (pi + 2.48)
                ca, sa = cos(ang), sin(ang)
                back_w = max(0.0, sa)
                front_edge = max(0.0, -sa)
                pleat = (0.020 * sin(9.0 * ang + 2.0 * (1.0 - vf)) + 0.009 * cos(17.0 * ang)) * ((1.0 - vf) ** 0.72)
                tatter = (0.030 * sin(23.0 * uf + 0.7) + 0.016 * cos(37.0 * uf)) * ((1.0 - vf) ** 2.5)

                sh_arch = 0.028 * (abs(ca) ** 1.45) * (vf ** 1.35)
                z_top = 0.585 + sh_arch + 0.020 * back_w - 0.032 * front_edge
                z_bot = 0.012 + max(0.0, tatter) + 0.042 * front_edge
                z = z_bot + (z_top - z_bot) * vf

                sh_broad = 0.112 * exp(-(((vf - 0.74) / 0.26) ** 2)) * (abs(ca) ** 1.25)
                rx = (0.242 + 0.148 * vf) * (0.85 + 0.15 * abs(ca)) + 0.110 * (1.0 - vf) + sh_broad + pleat
                collar_cinch = _smoothstep(0.84, 1.0, vf)
                rx = rx * (1.0 - 0.34 * collar_cinch) + 0.228 * 0.34 * collar_cinch
                ry = (0.212 + 0.085 * (1.0 - vf) * (0.35 + 0.65 * back_w) + pleat) * (1.0 - 0.18 * collar_cinch) + 0.188 * 0.18 * collar_cinch
                thick = 0.010
                o_row.append((rx * ca, ry * sa + 0.012, z))
                i_row.append(((rx - thick) * ca, (ry - thick) * sa + 0.012, z + 0.002))
            outer_c.append(o_row)
            inner_c.append(i_row)
        self.add_sheet(outer_c, inner_c, T_CLOAK_CHARCOAL, T_SCARF_OLIVE, smooth=True)

        # --- B. 100% Closed, Thick-Walled Charcoal Wool-Twill Navigator Hood (ZERO Rear Slit!) ---
        self.group("Hood")
        c_h = Vector((0.0, -0.025, 0.955))
        nr, np_ang = 32, 72
        outer_pts, inner_pts, uvs_grid = [], [], []
        for ir in range(nr):
            sf = 0.028 + 0.972 * (ir / float(nr - 1))
            for ip in range(np_ang):
                ph = tau * ip / float(np_ang)
                _, _, amax = self._hood_radii_and_amax(0.5 * pi, ph)
                al = sf * amax
                r_in, r_out, _ = self._hood_radii_and_amax(al, ph)
                d_vec = Vector((sin(al) * cos(ph), cos(al), sin(al) * sin(ph)))

                # Organic frayed wool threads along front rim (matching nell_nano.png!)
                is_front_brim = max(0.0, -d_vec.y) * ((ir / float(nr - 1)) ** 4.0)
                fray_d = (0.010 * sin(ph * 29.0) + 0.0065 * cos(ph * 51.0) + 0.004 * sin(ph * 83.0)) * is_front_brim

                p_in = c_h + d_vec * r_in + Vector((0.0, -abs(fray_d) * 0.4, fray_d * 0.85))
                p_out = c_h + d_vec * r_out + Vector((0.0, -abs(fray_d) * 0.5, fray_d))
                if p_in.z < 0.562:
                    p_in.z = 0.562
                if p_out.z < 0.560:
                    p_out.z = 0.560

                outer_pts.append((p_out.x, p_out.y, p_out.z))
                inner_pts.append((p_in.x, p_in.y, p_in.z))
                # Seamless tangent-plane UV keeping away from Tile 5 border stitch line so rear hood is 100% continuous!
                uvs_grid.append((_clamp(0.50 + 0.40 * sin(al) * cos(ph), 0.10, 0.90), _clamp(0.50 + 0.40 * sin(al) * sin(ph), 0.10, 0.90)))

        r_in0, r_out0, _ = self._hood_radii_and_amax(0.0, 0.0)
        n_ring = nr * np_ang
        pole_out_idx = n_ring * 2
        pole_in_idx = pole_out_idx + 1
        all_pts = (
            outer_pts
            + inner_pts
            + [
                (c_h.x, c_h.y + r_out0, c_h.z),
                (c_h.x, c_h.y + r_in0, c_h.z),
            ]
        )

        faces_hd, uvs_hd, ftiles_hd = [], [], []
        # Closed back-occiput pole caps (outer + inner) -> 100% solid seamless rear hood!
        for ip in range(np_ang):
            ipn = (ip + 1) % np_ang
            faces_hd.append((pole_out_idx, ipn, ip))
            uvs_hd.extend([(0.50, 0.50), uvs_grid[ipn], uvs_grid[ip]])
            ftiles_hd.append(T_CLOAK_CHARCOAL)

            faces_hd.append((pole_in_idx, n_ring + ip, n_ring + ipn))
            uvs_hd.extend([(0.50, 0.50), uvs_grid[ip], uvs_grid[ipn]])
            ftiles_hd.append(T_SCARF_OLIVE)

        for ir in range(nr - 1):
            for ip in range(np_ang):
                ipn = (ip + 1) % np_ang
                a, b = ir * np_ang + ip, ir * np_ang + ipn
                c, d = (ir + 1) * np_ang + ipn, (ir + 1) * np_ang + ip
                faces_hd.append((a, b, c, d))
                uvs_hd.extend([uvs_grid[a], uvs_grid[b], uvs_grid[c], uvs_grid[d]])
                ftiles_hd.append(T_CLOAK_CHARCOAL)

                ai, bi, ci, di = n_ring + a, n_ring + b, n_ring + c, n_ring + d
                faces_hd.append((bi, ai, di, ci))
                uvs_hd.extend([uvs_grid[b], uvs_grid[a], uvs_grid[d], uvs_grid[c]])
                ftiles_hd.append(T_SCARF_OLIVE)

                if ir == nr - 2:
                    faces_hd.append((d, c, ci, di))
                    uvs_hd.extend([uvs_grid[d], uvs_grid[c], uvs_grid[c], uvs_grid[d]])
                    ftiles_hd.append(T_CLOAK_CHARCOAL)

        self.add_raw(all_pts, faces_hd, uvs_hd, T_CLOAK_CHARCOAL, smooth=True, recalc=True, face_tiles=ftiles_hd)

    def build_head(self):
        self.group("Head")
        nz, na = 34, 56
        rows = []
        for iz in range(nz):
            tz = iz / float(nz - 1)
            z = 0.785 + 0.415 * tz
            dome_t = max(0.0, (tz - 0.72) / 0.28)
            crown_dome = sqrt(max(0.10, 1.0 - 0.84 * (dome_t ** 1.8)))
            wx = (
                0.068
                + 0.146 * (sin(min(1.0, tz * 1.06) * pi * 0.78) ** 0.82)
                + 0.024 * _gauss(tz, 0.56, 0.18)
            ) * crown_dome
            wy_back = (0.082 + 0.080 * sin(tz * pi * 0.86)) * crown_dome
            wy_front = (0.088 + 0.092 * sin(tz * pi * 0.84)) * (0.35 + 0.65 * crown_dome)
            y_cen = (-0.056 - 0.038 * (1.0 - tz) * 0.6) * (1.0 - 0.45 * (dome_t ** 1.5))
            epistomal = -0.0075 * _gauss(tz, 0.36, 0.022) - 0.0055 * _gauss(tz, 0.19, 0.018)

            row = []
            for ia in range(na):
                a = tau * ia / na
                ca, sa = cos(a), sin(a)
                wy = wy_back if sa >= 0.0 else wy_front
                front = max(0.0, -sa)
                shield_flat = 1.0 - 0.16 * (front ** 2.0)
                sulcus = -0.008 * _gauss(ca, 0.0, 0.11) * front * _smoothstep(0.38, 0.65, tz)
                crown_dip = -0.016 * _gauss(ca, 0.0, 0.18) * _smoothstep(0.84, 1.0, tz)
                inlay_slit = -0.0045 * _gauss(abs(ca), 0.44, 0.045) * _gauss(tz, 0.52, 0.14) * front

                px = wx * ca
                py = y_cen + (wy * shield_flat + epistomal * front + sulcus + inlay_slit) * sa
                pz = z + crown_dip
                row.append((px, py, pz))
            rows.append(row)

        pts = [p for r in rows for p in r]
        faces, uvs, ftiles = [], [], []
        for iz in range(nz - 1):
            for ia in range(na):
                ian = (ia + 1) % na
                a, b = iz * na + ia, iz * na + ian
                c, d = (iz + 1) * na + ian, (iz + 1) * na + ia
                pa, pb, pc, pd = pts[a], pts[b], pts[c], pts[d]
                ymid = 0.25 * (pa[1] + pb[1] + pc[1] + pd[1])
                faces.append((a, b, c, d))
                if ymid < -0.085:
                    ftiles.append(T_FACE_NANO)
                    for px, _, pz in (pa, pb, pc, pd):
                        uvs.append((0.5 + px / 0.43, (pz - 0.785) / 0.430))
                else:
                    ftiles.append(T_CHITIN_SCLERITE)
                    u0, u1 = ia / float(na), (ia + 1) / float(na)
                    v0, v1 = iz / float(nz - 1), (iz + 1) / float(nz - 1)
                    uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        top_c = list(range((nz - 1) * na, nz * na))
        faces.append(tuple(top_c))
        uvs.extend([(0.5 + 0.4 * cos(tau * k / na), 0.5 + 0.4 * sin(tau * k / na)) for k in range(na)])
        ftiles.append(T_CHITIN_SCLERITE)
        bot_c = list(reversed(range(na)))
        faces.append(tuple(bot_c))
        uvs.extend([(0.5 + 0.4 * cos(tau * k / na), 0.5 + 0.4 * sin(tau * k / na)) for k in range(na)])
        ftiles.append(T_CHITIN_MANDIBLE)
        self.add_raw(pts, faces, uvs, T_FACE_NANO, smooth=True, recalc=True, face_tiles=ftiles)

        for sx in (+1.0, -1.0):
            ec = Vector((sx * 0.212, -0.118, 0.990))
            sock_rows = []
            for ir, rf in enumerate((0.82, 0.96, 1.07, 1.14)):
                ring = []
                for k in range(32):
                    ang = tau * k / 32.0
                    dx = sx * (0.018 - 0.032 * ir * 0.33) + 0.048 * rf * cos(ang) * 0.45
                    dy = 0.028 - 0.012 * ir + (EYE_R_Y * rf) * sin(ang) * 0.85
                    dz = (EYE_R_Z * rf) * cos(ang)
                    ring.append((ec.x + dx - sx * 0.025, ec.y + dy + 0.020, ec.z + dz))
                sock_rows.append(ring)
            self.add_grid(sock_rows, T_CHITIN_SCLERITE, closed_u=True, smooth=True)

            cheek_pts = [
                (sx * 0.188, -0.118, 0.935),
                (sx * 0.165, -0.152, 0.895),
                (sx * 0.128, -0.178, 0.860),
                (sx * 0.095, -0.188, 0.842),
            ]
            self.add_tube(cheek_pts, [0.034, 0.038, 0.032, 0.024], T_CHITIN_SCLERITE, segs=12, flatten=0.52)

            tc = Vector((sx * 0.068, -0.156, 1.118))
            self.add_tube(
                [tc + Vector((0.0, 0.016, -0.012)), tc + Vector((sx * 0.006, -0.010, 0.008))],
                [0.022, 0.018], T_CHITIN_SCLERITE, segs=16
            )

            palp_pts = [
                (sx * 0.072, -0.172, 0.822),
                (sx * 0.084, -0.204, 0.798),
                (sx * 0.078, -0.222, 0.768),
                (sx * 0.062, -0.228, 0.742),
                (sx * 0.046, -0.220, 0.724),
            ]
            self.add_tube(palp_pts, [0.010, 0.0085, 0.0072, 0.0058, 0.0032], T_CHITIN_MANDIBLE, segs=10)

        for ox, oy, oz, rx, rz in [
            (0.0, -0.178, 1.052, 0.014, 0.018),
            (+0.044, -0.170, 1.092, 0.010, 0.012),
            (-0.044, -0.170, 1.092, 0.010, 0.012),
        ]:
            oc_rows = []
            for th in np.linspace(0.08, pi * 0.52, 6):
                oc_rows.append([
                    (ox + rx * sin(th) * cos(tau * k / 16), oy - 0.006 * cos(th), oz + rz * sin(th) * sin(tau * k / 16))
                    for k in range(16)
                ])
            self.add_grid(oc_rows, T_OCELLI_INLAY, closed_u=True, cap_bot=True, smooth=True)

        lab_pts = [(-0.046, -0.192, 0.836), (0.0, -0.204, 0.832), (+0.046, -0.192, 0.836)]
        self.add_tube(lab_pts, [0.016, 0.020, 0.016], T_CHITIN_MANDIBLE, segs=12, flatten=0.55)
        cav_rows = [
            [(-0.055, -0.158, 0.775), (0.0, -0.152, 0.775), (+0.055, -0.158, 0.775)],
            [(-0.062, -0.158, 0.835), (0.0, -0.150, 0.835), (+0.062, -0.158, 0.835)],
        ]
        self.add_grid(cav_rows, T_CHITIN_MANDIBLE, smooth=True)

    def build_eyes_and_lids(self):
        for idx, sx in enumerate((+1.0, -1.0)):
            ec = WORLD_PIVOTS[f"Eye{idx}"]
            self.group(f"Eye{idx}")
            n_r, n_s = 28, 36
            verts, faces, uvs = [], [], []
            fwd = Vector((sx * 0.30, -0.954, 0.0)).normalized()
            up_v = Vector((0.0, 0.0, 1.0))
            rt_v = fwd.cross(up_v).normalized()

            thetas = np.linspace(0.015, pi - 0.015, n_r)
            for th in thetas:
                st, ct = sin(th), cos(th)
                for j in range(n_s):
                    ph = tau * j / n_s
                    local_dir = fwd * ct + rt_v * (st * cos(ph)) + up_v * (st * sin(ph))
                    wp = Vector((ec.x + local_dir.x * EYE_R_X, ec.y + local_dir.y * EYE_R_Y, ec.z + local_dir.z * EYE_R_Z))
                    verts.append((wp.x, wp.y, wp.z))

            def eye_uv(th, ph):
                r_uv = min(0.492, (th / (pi * 0.58)) * 0.48)
                return (0.5 + r_uv * cos(ph), 0.5 + r_uv * sin(ph))

            for r in range(n_r - 1):
                th0, th1 = thetas[r], thetas[r + 1]
                for j in range(n_s):
                    jn = (j + 1) % n_s
                    ph0, ph1 = tau * j / n_s, tau * jn / n_s
                    a, b = r * n_s + j, r * n_s + jn
                    c, d = (r + 1) * n_s + jn, (r + 1) * n_s + j
                    faces.append((a, b, c, d))
                    uvs.extend([eye_uv(th0, ph0), eye_uv(th0, ph1), eye_uv(th1, ph1), eye_uv(th1, ph0)])
            fc = list(reversed(range(n_s)))
            faces.append(tuple(fc))
            uvs.extend([(0.5, 0.5) for _ in fc])
            bc = list(range((n_r - 1) * n_s, n_r * n_s))
            faces.append(tuple(bc))
            uvs.extend([(0.95, 0.5) for _ in bc])
            self.add_raw(verts, faces, uvs, T_EYE_HEX, smooth=True, recalc=True, pad=0.015)

            for is_upper in (True, False):
                self.group(f"{'Upper' if is_upper else 'Lower'}Lid{idx}")
                o_lid, i_lid = [], []
                ang_start = rad(42.0 if is_upper else -38.0)
                ang_end = rad(128.0 if is_upper else -118.0)
                for af in np.linspace(0.0, 1.0, 9):
                    el = ang_start + (ang_end - ang_start) * af
                    o_r, i_r = [], []
                    for az in np.linspace(-0.42 * pi, +0.46 * pi, 18):
                        dir_x = sx * sin(az + 0.35) * cos(el * 0.55)
                        dir_y = -cos(el) * cos(az * 0.65)
                        dir_z = sin(el)
                        d_norm = Vector((dir_x, dir_y, dir_z)).normalized()
                        ro = Vector((d_norm.x * (EYE_R_X + 0.0055), d_norm.y * (EYE_R_Y + 0.0055), d_norm.z * (EYE_R_Z + 0.0055)))
                        ri = Vector((d_norm.x * (EYE_R_X + 0.0012), d_norm.y * (EYE_R_Y + 0.0012), d_norm.z * (EYE_R_Z + 0.0012)))
                        o_r.append(tuple(ec + ro))
                        i_r.append(tuple(ec + ri))
                    if not is_upper:
                        o_r, i_r = i_r, o_r
                    o_lid.append(o_r)
                    i_lid.append(i_r)
                self.add_sheet(o_lid, i_lid, T_CHITIN_SCLERITE, T_CHITIN_MANDIBLE, smooth=True)

    def build_jaws_mouth_feelers(self):
        for idx, sx in enumerate((+1.0, -1.0)):
            self.group(f"Jaw{idx}")
            jp = WORLD_PIVOTS[f"Jaw{idx}"]
            spine = [
                jp + Vector((sx * 0.006, 0.008, +0.012)),
                jp + Vector((sx * 0.002, -0.014, -0.016)),
                jp + Vector((-sx * 0.022, -0.026, -0.048)),
                jp + Vector((-sx * 0.054, -0.032, -0.072)),
                jp + Vector((-sx * 0.074, -0.028, -0.082)),
            ]
            self.add_tube(spine, [0.024, 0.026, 0.020, 0.013, 0.004], T_CHITIN_MANDIBLE, segs=12, flatten=0.62)
            for ti, tf in enumerate((0.42, 0.62, 0.80)):
                i0 = int(tf * 3)
                base_t = spine[i0].lerp(spine[i0 + 1], (tf * 3) - i0)
                tip_t = base_t + Vector((-sx * (0.018 - 0.003 * ti), -0.008, 0.004))
                self.add_tube([base_t, tip_t], [0.0065, 0.0012], T_CHITIN_MANDIBLE, segs=7)

        self.group("Mouth")
        mp = WORLD_PIVOTS["Mouth"]
        labium_pts = [
            mp + Vector((0.0, +0.005, -0.004)),
            mp + Vector((0.0, -0.032, -0.022)),
            mp + Vector((0.0, -0.052, -0.046)),
        ]
        self.add_tube(labium_pts, [0.032, 0.028, 0.018], T_CHITIN_MANDIBLE, segs=12, flatten=0.48)
        for sx in (+1.0, -1.0):
            lp_pts = [
                mp + Vector((sx * 0.024, -0.038, -0.032)),
                mp + Vector((sx * 0.032, -0.054, -0.052)),
                mp + Vector((sx * 0.022, -0.058, -0.070)),
            ]
            self.add_tube(lp_pts, [0.0075, 0.0055, 0.0025], T_CHITIN_MANDIBLE, segs=8)

        for idx, sx in enumerate((+1.0, -1.0)):
            self.group(f"Feel{idx}")
            fp = WORLD_PIVOTS[f"Feel{idx}"]
            pts, rads = [], []
            n_seg = 26
            for k in range(n_seg):
                t = k / float(n_seg - 1)
                px = fp.x + sx * (0.015 * t + 0.145 * (t ** 1.65))
                py = fp.y - 0.055 * sin(min(1.0, t * 1.6) * pi * 0.65) + 0.065 * (t ** 2.2)
                pz = fp.z + 0.255 * (t ** 0.88) - 0.028 * (t ** 2.6)
                pts.append(Vector((px, py, pz)))
                bead = 1.0 + 0.10 * sin(k * pi)
                rads.append((0.0125 * ((1.0 - t) ** 0.72) + 0.0022) * bead)
            self.add_tube(pts, rads, T_ANTENNA_SEG, segs=10)

    def build_arms(self):
        for idx, sx in enumerate((+1.0, -1.0)):
            p_sh = WORLD_PIVOTS[f"Arm{idx}"]
            p_el = WORLD_PIVOTS[f"Forearm{idx}"]
            p_wr = WORLD_PIVOTS[f"Hand{idx}"]

            # Elongated natural mantis-navigator upper arm emerging smoothly under draped wool cloak shoulder!
            self.group(f"Arm{idx}")
            u_pts = [
                p_sh + Vector((-sx * 0.032, 0.012, +0.038)),
                p_sh.lerp(p_el, 0.34) + Vector((sx * 0.014, 0.0, +0.004)),
                p_sh.lerp(p_el, 0.72) + Vector((sx * 0.009, -0.004, 0.0)),
                p_el + Vector((0.0, 0.005, -0.016)),
            ]
            self.add_tube(u_pts, [0.078, 0.070, 0.060, 0.052], T_CLOAK_CHARCOAL, segs=18)
            scute_pts = [
                p_sh + Vector((sx * 0.034, -0.005, +0.024)),
                p_sh.lerp(p_el, 0.46) + Vector((sx * 0.048, -0.008, 0.0)),
                p_sh.lerp(p_el, 0.80) + Vector((sx * 0.038, -0.006, 0.0)),
            ]
            self.add_tube(scute_pts, [0.040, 0.044, 0.028], T_CHITIN_SCLERITE, segs=10, flatten=0.45)

            # Lengthened chitin-plated mantis forearm w/ subtle tibial spines & woven cuff
            self.group(f"Forearm{idx}")
            f_pts = [
                p_el + Vector((0.0, 0.009, +0.014)),
                p_el.lerp(p_wr, 0.36),
                p_el.lerp(p_wr, 0.74),
                p_wr + Vector((0.0, -0.006, 0.0)),
            ]
            self.add_tube(f_pts, [0.054, 0.050, 0.043, 0.036], T_SCARF_OLIVE, segs=18)
            vam_pts = [
                p_el.lerp(p_wr, 0.12) + Vector((sx * 0.020, -0.006, +0.018)),
                p_el.lerp(p_wr, 0.54) + Vector((sx * 0.016, -0.008, +0.016)),
                p_el.lerp(p_wr, 0.94) + Vector((sx * 0.009, -0.006, +0.012)),
            ]
            self.add_tube(vam_pts, [0.038, 0.040, 0.031], T_CHITIN_SCLERITE, segs=12, flatten=0.48)
            for sp_t in (0.30, 0.50, 0.70, 0.86):
                sb = p_el.lerp(p_wr, sp_t) + Vector((sx * 0.030, 0.006, -0.018))
                st = sb + Vector((sx * 0.022, 0.020, -0.024))
                self.add_tube([sb, st], [0.0070, 0.0016], T_CHITIN_MANDIBLE, segs=6)

            # Elongated graceful 3-fingered + opposable-thumb chitinous mantis timekeeper hand!
            self.group(f"Hand{idx}")
            palm_dir = Vector((-sx * 0.40, -0.88, +0.16)).normalized()
            up_h = Vector((0.0, -0.18, 1.0)).normalized()
            lat_h = palm_dir.cross(up_h).normalized()

            palm_pts = [p_wr - palm_dir * 0.012, p_wr + palm_dir * 0.038, p_wr + palm_dir * 0.080]
            self.add_tube(palm_pts, [0.035, 0.042, 0.037], T_CHITIN_SCLERITE, segs=14, flatten=0.50, ref_hint=up_h)

            for lat_o, up_o, flen, curl in [
                (-0.027 * sx, +0.010, 0.094, 0.50),
                ( 0.000,      +0.006, 0.104, 0.56),
                (+0.027 * sx, -0.002, 0.090, 0.62),
            ]:
                knuckle = p_wr + palm_dir * 0.078 + lat_h * lat_o + up_h * up_o
                j1 = knuckle + palm_dir * (flen * 0.42) + up_h * 0.004
                j2 = j1 + (palm_dir * cos(curl * 0.55) - up_h * sin(curl * 0.55)) * (flen * 0.34)
                tip = j2 + (palm_dir * cos(curl * 1.12) - up_h * sin(curl * 1.12)) * (flen * 0.28)
                self.add_tube([knuckle, j1, j2, tip], [0.0125, 0.0102, 0.0078, 0.0026], T_CHITIN_SCLERITE, segs=8)

            th_root = p_wr + palm_dir * 0.032 - lat_h * (sx * 0.032) + up_h * 0.016
            th_mid = th_root + palm_dir * 0.038 - lat_h * (sx * 0.015) + up_h * 0.010
            th_tip = th_mid + palm_dir * 0.030 + lat_h * (sx * 0.009) - up_h * 0.006
            self.add_tube([th_root, th_mid, th_tip], [0.0120, 0.0090, 0.0030], T_CHITIN_MANDIBLE, segs=8)

    def export(self):
        mats = make_nell_materials()
        bpy.context.scene["credit"] = "Kenji Sato — Exoskeleton, Scale & Damaged-Fleet 3D Specialist"

        created = {}
        total_tris = 0
        order = [
            "Body", "Cloak", "Hood", "Head",
            "Eye0", "Eye1", "UpperLid0", "UpperLid1", "LowerLid0", "LowerLid1",
            "Feel0", "Feel1", "Jaw0", "Jaw1", "Mouth",
            "Arm0", "Forearm0", "Hand0", "Arm1", "Forearm1", "Hand1",
        ]

        for gname in order:
            vertices, faces, uv_coords, mat_idx, smooth_flags = [], [], [], [], []
            for pts, polys, coords, tile, soft, do_recalc, pad, ftiles in self.groups[gname]:
                if do_recalc:
                    bm = bmesh.new()
                    bm_v = [bm.verts.new(p) for p in pts]
                    uv_lay = bm.loops.layers.uv.new("UVMap")
                    t_lay = bm.faces.layers.int.new("TileID")
                    cur = 0
                    bm_f = []
                    for pi_f, poly in enumerate(polys):
                        try:
                            f = bm.faces.new([bm_v[k] for k in poly])
                        except ValueError:
                            cur += len(poly)
                            continue
                        f[t_lay] = ftiles[pi_f] if ftiles is not None else tile
                        for lp in f.loops:
                            lp[uv_lay].uv = coords[cur]
                            cur += 1
                        bm_f.append(f)
                    bmesh.ops.recalc_face_normals(bm, faces=bm_f)
                    bm.verts.index_update()
                    start = len(vertices)
                    vertices.extend((v.co.x, v.co.y, v.co.z) for v in bm.verts)
                    for f in bm.faces:
                        ft = f[t_lay]
                        faces.append(tuple(start + lp.vert.index for lp in f.loops))
                        for lp in f.loops:
                            u, v = lp[uv_lay].uv
                            uv_coords.append(_atlas_uv(ft, u, v, pad=pad))
                        mat_idx.append(_tile_mat_index(ft))
                        smooth_flags.append(soft)
                        total_tris += max(1, len(f.loops) - 2)
                    bm.free()
                else:
                    start = len(vertices)
                    vertices.extend(pts)
                    cur = 0
                    for pi_f, poly in enumerate(polys):
                        ft = ftiles[pi_f] if ftiles is not None else tile
                        faces.append(tuple(start + k for k in poly))
                        for _ in poly:
                            u, v = coords[cur]
                            cur += 1
                            uv_coords.append(_atlas_uv(ft, u, v, pad=pad))
                        mat_idx.append(_tile_mat_index(ft))
                        smooth_flags.append(soft)
                        total_tris += max(1, len(poly) - 2)

            mesh = bpy.data.meshes.new(gname)
            mesh.from_pydata(vertices, [], faces)
            mesh.uv_layers.new(name="UVMap")
            mesh.uv_layers.active.data.foreach_set("uv", [c for pair in uv_coords for c in pair])
            for mat in mats:
                mesh.materials.append(mat)
            mesh.polygons.foreach_set("material_index", mat_idx)
            mesh.polygons.foreach_set("use_smooth", smooth_flags)
            mesh.update()

            obj = bpy.data.objects.new(gname, mesh)
            bpy.context.collection.objects.link(obj)
            par_name = PARENTS[gname]
            wp = WORLD_PIVOTS[gname]
            if par_name is None:
                obj.parent = None
                obj.location = (wp.x, wp.y, wp.z)
            else:
                obj.parent = created[par_name]
                pp = WORLD_PIVOTS[par_name]
                obj.location = (wp.x - pp.x, wp.y - pp.y, wp.z - pp.z)

            if gname in ("Cloak", "Hood"):
                attach_cloth_blend_shapes(obj, is_hood=(gname == "Hood"))
            created[gname] = obj

        # Verify 100% closed Hood manifold & >=30mm cranium clearance across back occiput & crown!
        c_h = Vector((0.0, -0.025, 0.955))
        head_obj = created["Head"]
        hood_obj = created["Hood"]
        bm_chk = bmesh.new()
        bm_chk.from_mesh(hood_obj.data)
        non_manifold = sum(1 for e in bm_chk.edges if not e.is_manifold)
        bm_chk.free()
        min_in_clr, min_out_clr = 99.0, 99.0
        for yaw_deg in (-22.0, 0.0, +22.0):
            rel_rot = Euler((0.0, 0.0, rad(yaw_deg * 0.44)), "XYZ").to_matrix()
            for v in head_obj.data.vertices:
                pw = HEAD_PIVOT + rel_rot @ v.co
                dv = pw - c_h
                r_cr = dv.length
                if r_cr < 1e-5:
                    continue
                du = dv / r_cr
                al = np.arccos(_clamp(du.y, -1.0, 1.0))
                ph = float(np.arctan2(du.z, du.x)) % tau
                r_in, r_out, a_max = self._hood_radii_and_amax(al, ph)
                if al < a_max - 0.08 and pw.y > -0.065:
                    min_in_clr = min(min_in_clr, r_in - r_cr)
                    min_out_clr = min(min_out_clr, r_out - r_cr)
        print(
            f"NELL_HOOD_VERIFY non_manifold_edges={non_manifold} "
            f"min_inner_clr={min_in_clr * 1000:.1f}mm min_outer_clr={min_out_clr * 1000:.1f}mm",
            flush=True,
        )

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        blend_p = out_dir / "nell_v2.blend"
        glb_p = out_dir / "nell.glb"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_p.resolve()), compress=True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(glb_p.resolve()),
            export_format="GLB",
            export_yup=True,
            export_apply=False,
            export_morph=True,
            export_morph_normal=True,
            export_extras=True,
            export_animations=False,
        )
        if res != {"FINISHED"}:
            raise RuntimeError("glTF export failed for Nell")
        print(f"NELL_V2_OK nodes={len(created)} tris={total_tris} glb={glb_p.stat().st_size // 1024}KB", flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    b = NellBuilder()
    b.build_body()
    b.build_cloak_and_hood()
    b.build_head()
    b.build_eyes_and_lids()
    b.build_jaws_mouth_feelers()
    b.build_arms()
    b.export()


if __name__ == "__main__":
    main()
