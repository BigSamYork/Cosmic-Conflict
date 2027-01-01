"""Blender 5.3.1 photorealistic cinema & booth actor generator for Jo Sayer (Relief Pilot).

Specialist: Kenji Sato — Exoskeleton, Scale & Damaged-Fleet 3D Specialist
Reference Targets:
  - tools/sunday/textures/nano_banana/jo_nano.png (5:24 PM 3-slit V-chevron gill nasal bridge!)
  - Director Art Direction Update: Wide sleek chondrichthyan / manta-ray aquatic oral cleft (NO human Cupid's bow!)
  - Clara Lindqvist Wave 1 Spec: Grounded humanoid-manta skull (|x| <= 0.175m cranium), multi-scale copper-slate
    scales, scaled eyelids, 3-rayed battle-nicked manta cheek fins outside frayed midnight-navy storm hood &
    upturned dark espresso-leather flight collar, FreeCAD buckles, and full gloved articulated arms!

Mandatory Shared Node Hierarchy Contract (matches sunday_actor.gd + test_sunday_booth.gd):
  Blender space: -Y is FRONT, +Z is UP, +X is RIGHT.
  Top-level scene objects (imported under Godot root 'jo'):
    ├── Body      (MeshInstance3D, pivot (0, 0, 0), espresso-leather SAYER jacket, upturned collar & FreeCAD buckles)
    ├── Cloak     (MeshInstance3D, pivot (0, 0, 0), flowing tattered navy storm cape w/ Basis, Flow, Sway)
    ├── Hood      (MeshInstance3D, pivot (0, 0, 0.60), frayed navy storm hood clearing Fin0/1 w/ Basis, Flow, Sway)
    ├── Head      (MeshInstance3D, pivot (0, 0, 0.62), grounded skull + 3 V-chevron gill slits + upper manta oral arch)
    │     ├── Eye0, Eye1           (±0.096, -0.186, 0.988 world — recessed sea-turquoise eyes)
    │     ├── UpperLid0, UpperLid1 (same eye center pivot — scaled upper eyelids)
    │     ├── LowerLid0, LowerLid1 (same eye center pivot — scaled lower eyelids)
    │     ├── Fin0, Fin1           (±0.182, -0.028, 0.948 world — 3-rayed battle-nicked manta cheek fins)
    │     └── Mouth                ( 0.000, -0.135, 0.818 world — hinged chondrichthyan lower jaw & dermal margin)
    ├── Arm0 -> Forearm0 -> Hand0  (+X articulated leather sleeve & gloved pilot hand)
    └── Arm1 -> Forearm1 -> Hand1  (-X articulated leather sleeve & gloved pilot hand)
"""
from collections import defaultdict
from math import cos, exp, pi, radians as rad, sin, sqrt, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import numpy as np

# 12-tile 4x3 Atlas Indices from paint_jo.py
T_FACE_NANO = 0          # Photographic frontal projection (3 V-chevron gill bridge + chondrichthyan aquatic oral cleft!)
T_SCALES_COPPER = 1      # Fine overlapping tarnished hammered-copper & slate-bronze micro-pitted scales
T_BRASS = 2              # Salt-tarnished hammered brass & aged bronze hardware
T_ORAL_CARTILAGE = 3     # Sleek dark slate-bronze cartilaginous lip rim & serrated slate-indigo oral cavity
T_EYE_TURQUOISE = 4      # Recessed sea-turquoise veteran eye (Mat 2)
T_HOOD_NAVY = 5          # Frayed weathered midnight-navy storm hood & flowing pilot cape
T_CAPE_LINING = 6        # Dark slate-charcoal inner storm-cape lining & ribbed under-vest
T_LEATHER_JACKET = 7     # Scuffed dark espresso-leather flight jacket, upturned collar & harness
T_MANTA_FIN = 8          # Striated tarnished-copper & dark-slate manta cheek fin membrane (jo_pbr_sheet BR)
T_SAYER_PATCH = 9        # Dark espresso-leather pilot chest patch w/ stamped brass "SAYER"
T_FLIGHT_GLOVE = 10      # Worn salt-scuffed dark pilot flight gloves
T_CRANIAL_SCUTES = 11    # Interlocking hexagonal tarnished-copper & oxidized-slate cranial scutes (jo_pbr_sheet TL)

HEAD_PIVOT = Vector((0.0, 0.0, 0.62))
HOOD_PIVOT = Vector((0.0, 0.0, 0.60))
EYE_R = 0.0238

# True 1:1 square UV projection box locking squat, square 3D Head + Mouth onto Tile 0 (768x768 jo_nano.png + jo_pbr_sheet.png):
#   FACE_UV_XSPAN == FACE_UV_ZSPAN == 0.368m -> zero vertical stretching!
#   Wide-set Eyes (±0.1117, -0.155, 0.9681) -> u = 0.1964 / 0.8036, v = 0.6524!
#   Supraorbital brow crest z = 0.9937      -> v = 0.7220!
#   3 V-chevron gill slits z = 0.897..0.950 -> v = 0.460..0.603!
#   Wide aquatic mouth cleft z = 0.8340     -> v = 0.2880 (spanning ±0.120m = ~73% of 0.328m square jaw)!
#   Flat-bottomed square chin z = 0.7426    -> v = 0.0397!
FACE_UV_XSPAN = 0.3680
FACE_UV_Z0 = 0.7280
FACE_UV_ZSPAN = 0.3680

WORLD_PIVOTS = {
    "Body": Vector((0.0, 0.0, 0.0)),
    "Cloak": Vector((0.0, 0.0, 0.0)),
    "Hood": HOOD_PIVOT,
    "Head": HEAD_PIVOT,
    "Eye0": Vector((+0.1117, -0.154, 0.9681)),
    "Eye1": Vector((-0.1117, -0.154, 0.9681)),
    "UpperLid0": Vector((+0.1117, -0.154, 0.9681)),
    "UpperLid1": Vector((-0.1117, -0.154, 0.9681)),
    "LowerLid0": Vector((+0.1117, -0.154, 0.9681)),
    "LowerLid1": Vector((-0.1117, -0.154, 0.9681)),
    "Fin0": Vector((+0.192, -0.016, 0.916)),
    "Fin1": Vector((-0.192, -0.016, 0.916)),
    "Mouth": Vector((0.0, -0.142, 0.828)),
    "Arm0": Vector((+0.312, +0.012, 0.492)),
    "Forearm0": Vector((+0.392, -0.038, 0.222)),
    "Hand0": Vector((+0.252, -0.268, 0.262)),
    "Arm1": Vector((-0.312, +0.012, 0.492)),
    "Forearm1": Vector((-0.392, -0.034, 0.218)),
    "Hand1": Vector((-0.258, -0.262, 0.248)),
}

PARENTS = {
    "Body": None,
    "Cloak": None,
    "Hood": None,
    "Head": None,
    "Eye0": "Head", "Eye1": "Head",
    "UpperLid0": "Head", "UpperLid1": "Head",
    "LowerLid0": "Head", "LowerLid1": "Head",
    "Fin0": "Head", "Fin1": "Head",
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
    if tile == T_EYE_TURQUOISE:
        return 2
    if tile in (T_BRASS, T_HOOD_NAVY, T_CAPE_LINING, T_LEATHER_JACKET, T_SAYER_PATCH, T_FLIGHT_GLOVE):
        return 1
    return 0


def _find_asset_dir(sub: str) -> Path:
    for base in (Path.cwd(), Path(__file__).resolve().parent):
        cand = base / sub
        if cand.is_dir():
            return cand
    return Path(sub)


def _load_image(path: Path, label: str, linear: bool = False):
    if not path.is_file():
        raise FileNotFoundError(f"Missing Jo PBR texture: {path}")
    im = bpy.data.images.load(str(path.resolve()))
    im.name = label
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def make_jo_materials():
    tex_dir = _find_asset_dir("textures")
    albedo_img = _load_image(tex_dir / "jo_albedo.png", "jo_albedo", linear=False)
    orm_img = _load_image(tex_dir / "jo_orm.png", "jo_orm", linear=True)
    normal_img = _load_image(tex_dir / "jo_normal.png", "jo_normal", linear=True)

    mats = []

    # Mat 0: Organic Tarnished-Copper & Slate-Bronze Scales, Fins & Chondrichthyan Oral Cartilage
    m0 = bpy.data.materials.new("Jo_Organic_PBR")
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
    nm.inputs["Strength"].default_value = 0.98
    nt.links.new(tn.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.42
    mats.append(m0)

    # Mat 1: Pilot Storm Cape, Espresso Leather Flight Jacket, SAYER Patch & FreeCAD Buckles
    m1 = bpy.data.materials.new("Jo_Gear_PBR")
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    t1a = nt1.nodes.new("ShaderNodeTexImage")
    t1a.image = albedo_img
    nt1.links.new(t1a.outputs[0], bs1.inputs["Base Color"])

    t1o = nt1.nodes.new("ShaderNodeTexImage")
    t1o.image = orm_img
    sep1 = nt1.nodes.new("ShaderNodeSeparateColor")
    nt1.links.new(t1o.outputs[0], sep1.inputs[0])
    nt1.links.new(sep1.outputs[1], bs1.inputs["Roughness"])
    nt1.links.new(sep1.outputs[2], bs1.inputs["Metallic"])

    t1n = nt1.nodes.new("ShaderNodeTexImage")
    t1n.image = normal_img
    nm1 = nt1.nodes.new("ShaderNodeNormalMap")
    nm1.inputs["Strength"].default_value = 0.95
    nt1.links.new(t1n.outputs[0], nm1.inputs["Color"])
    nt1.links.new(nm1.outputs[0], bs1.inputs["Normal"])
    mats.append(m1)

    # Mat 2: Recessed Wet Sea-Turquoise Marine Eye
    m2 = bpy.data.materials.new("Jo_Marine_Eye")
    nt2 = m2.node_tree
    bs2 = nt2.nodes.get("Principled BSDF")
    t2a = nt2.nodes.new("ShaderNodeTexImage")
    t2a.image = albedo_img
    nt2.links.new(t2a.outputs[0], bs2.inputs["Base Color"])
    nt2.links.new(t2a.outputs[0], bs2.inputs["Emission Color"])
    bs2.inputs["Emission Strength"].default_value = 0.06

    t2o = nt2.nodes.new("ShaderNodeTexImage")
    t2o.image = orm_img
    sep2 = nt2.nodes.new("ShaderNodeSeparateColor")
    nt2.links.new(t2o.outputs[0], sep2.inputs[0])
    nt2.links.new(sep2.outputs[1], bs2.inputs["Roughness"])
    bs2.inputs["Metallic"].default_value = 0.0

    t2n = nt2.nodes.new("ShaderNodeTexImage")
    t2n.image = normal_img
    nm2 = nt2.nodes.new("ShaderNodeNormalMap")
    nm2.inputs["Strength"].default_value = 0.30
    nt2.links.new(t2n.outputs[0], nm2.inputs["Color"])
    nt2.links.new(nm2.outputs[0], bs2.inputs["Normal"])
    if "Specular IOR Level" in bs2.inputs:
        bs2.inputs["Specular IOR Level"].default_value = 0.32
    if "Coat Weight" in bs2.inputs:
        bs2.inputs["Coat Weight"].default_value = 0.65
        bs2.inputs["Coat Roughness"].default_value = 0.08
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
        # Subtle aft-only billow so inner hood NEVER moves toward skull or Fin0/1!
        z_min, z_max = float(z.min()), float(z.max())
        span = max(z_max - z_min, 0.10)
        up_t = np.clip((z - (z_min + 0.05)) / span, 0.0, 1.0)
        aft_t = np.clip((y - 0.04) / 0.18, 0.0, 1.0)
        pin = (up_t ** 1.2) * aft_t
        dy_flow = 0.018 * pin + 0.004 * np.sin(x * 14.0) * pin
        dz_flow = 0.006 * pin
        dx_flow = 0.005 * np.sign(x) * pin

        dx_sway = 0.014 * pin * (0.75 + 0.25 * np.cos(z * 8.0))
        dy_sway = 0.006 * np.abs(np.sin(x * 11.0)) * pin
        dz_sway = 0.003 * pin
    else:
        z_top, z_bot = float(z.max()), float(z.min())
        span = max(z_top - z_bot, 0.10)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = t * t * (3.0 - 2.0 * t)
        ripple = np.sin(x * 15.0 + t * 5.2) * 0.014 * pin
        dy_flow = 0.110 * pin + ripple
        dz_flow = 0.030 * pin * t
        dx_flow = 0.022 * np.sign(x) * (np.abs(x) / max(float(np.abs(x).max()), 0.08)) * pin

        dx_sway = 0.090 * pin * (0.75 + 0.25 * np.cos(t * 4.5))
        dy_sway = 0.022 * pin * np.sin(x * 11.0 + t * 5.0)
        dz_sway = 0.012 * pin * np.abs(np.sin(t * pi))

    obj.shape_key_add(name="Basis")
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.slider_min = -1.0
    k_flow.slider_max = 1.5
    k_flow.data.foreach_set("co", (rest + np.column_stack((dx_flow, dy_flow, dz_flow))).astype(np.float32).ravel())

    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.slider_min = -1.2
    k_sway.slider_max = 1.2
    k_sway.data.foreach_set("co", (rest + np.column_stack((dx_sway, dy_sway, dz_sway))).astype(np.float32).ravel())


class JoBuilder:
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

    def add_sheet(self, outer_rows, inner_rows, outer_tile, inner_tile, smooth=True, u_scale=1.0, v_scale=1.0):
        nr = len(outer_rows)
        nc = len(outer_rows[0])
        n_half = nr * nc
        pts = [tuple(p) for r in outer_rows for p in r] + [tuple(p) for r in inner_rows for p in r]
        faces, uvs, ftiles = [], [], []

        def uv_at(ir, ic):
            return ((ic / float(max(nc - 1, 1))) * u_scale, (ir / float(max(nr - 1, 1))) * v_scale)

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

    # =========================================================================
    # 1. BODY: Broad-Shouldered Espresso-Leather SAYER Flight Jacket, Upturned Collar & FreeCAD Buckles
    # =========================================================================
    def build_body(self):
        self.group("Body")
        # Athletic V-tapered veteran pilot torso (broad structured shoulders, tapered waist — NO cylinder barrel!)
        prof = [
            (0.000, 0.252, 0.175, 0.010),
            (0.095, 0.258, 0.180, 0.008),
            (0.225, 0.278, 0.190, 0.005),
            (0.355, 0.312, 0.204, 0.004),
            (0.475, 0.348, 0.210, 0.006),
            (0.545, 0.238, 0.166, 0.008),
            (0.595, 0.152, 0.136, 0.006),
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
                sh_pad = 0.018 * _gauss(z, 0.485, 0.045) * (abs(ca) ** 1.6)
                seam = 0.004 * sin(4.0 * a + 4.0 * t) * sin(pi * t)
                v_lapel = -0.012 * _gauss(ca, 0.0, 0.18) * front * _smoothstep(0.45, 1.0, t)
                row.append(((wx + sh_pad + seam) * ca, yo + (wy + seam + v_lapel) * sa, z))
            torso_rows.append(row)
        self.add_grid(torso_rows, T_LEATHER_JACKET, closed_u=True, cap_bot=True, cap_top=True)

        # Low dark storm-gasket collar seal at jacket base + broad muscular copper-slate manta neck!
        gasket_rows = []
        for idx, z in enumerate(np.linspace(0.558, 0.612, 7)):
            vf_g = idx / 6.0
            rx_g = 0.162 - 0.018 * vf_g
            ry_g = 0.140 - 0.016 * vf_g
            gasket_rows.append([
                (rx_g * cos(tau * k / 36), -0.008 + ry_g * sin(tau * k / 36), z - 0.012 * max(0.0, -sin(tau * k / 36)) * vf_g)
                for k in range(36)
            ])
        self.add_grid(gasket_rows, T_CAPE_LINING, closed_u=True, cap_bot=False, cap_top=True)

        neck_front, neck_back = [], []
        for idx, z in enumerate(np.linspace(0.598, 0.782, 18)):
            t = idx / 17.0
            trap = 0.034 * ((1.0 - t) ** 1.35)
            top_in = 1.0 - 0.04 * _smoothstep(0.78, 1.0, t)
            rx = (0.136 + trap - 0.004 * sin(t * pi)) * top_in
            ry = (0.112 + trap * 0.72 - 0.004 * sin(t * pi)) * top_in
            yo = -0.032 * min(1.0, t * 1.15)
            # Split into front (pi..tau) & back (0..pi) 0..1 UV spans so copper neck scales have crisp 1:1 aspect!
            neck_front.append([(rx * cos(a), yo + ry * sin(a), z) for a in np.linspace(pi, tau, 20)])
            neck_back.append([(rx * cos(a), yo + ry * sin(a), z) for a in np.linspace(0.0, pi, 20)])
        self.add_grid(neck_front, T_SCALES_COPPER, closed_u=False, smooth=True)
        self.add_grid(neck_back, T_SCALES_COPPER, closed_u=False, smooth=True)

        # Iconic High Upturned Dark Espresso-Leather Flight Jacket Collar (wrapping cleanly OUTSIDE the ±0.224m hood curtains!)
        col_o, col_i = [], []
        nc_v, nc_u = 14, 44
        for iv in range(nc_v):
            vf = iv / float(nc_v - 1)
            o_r, i_r = [], []
            for iu in range(nc_u):
                uf = iu / float(nc_u - 1)
                ang = -1.22 + uf * (pi + 2.44)
                ca, sa = cos(ang), sin(ang)
                side_flare = (abs(ca) ** 1.12) * (vf ** 1.05)
                rx = 0.246 + 0.084 * vf + 0.024 * side_flare
                ry = 0.226 + 0.086 * vf + 0.018 * max(0.0, sa)
                z_c = 0.558 + (0.258 - 0.042 * max(0.0, -sa)) * vf
                thick = 0.014
                o_r.append((rx * ca, ry * sa - 0.004, z_c))
                i_r.append(((rx - thick) * ca, (ry - thick) * sa - 0.004, z_c + 0.003))
            col_o.append(o_r)
            col_i.append(i_r)
        self.add_sheet(col_o, col_i, T_LEATHER_JACKET, T_LEATHER_JACKET, smooth=True)

        # Crossed Pilot Flight-Harness Straps + FreeCAD Aerospace Quick-Release Buckles (jo_buckles.obj)!
        for sx in (-1.0, 1.0):
            strap_pts = [
                (sx * 0.245, +0.155, 0.445),
                (sx * 0.228, +0.018, 0.538),
                (sx * 0.185, -0.145, 0.508),
                (sx * 0.136, -0.208, 0.382),
                (sx * 0.086, -0.202, 0.215),
                (sx * 0.056, -0.184, 0.065),
            ]
            self.add_strap(strap_pts, half_w=0.027, half_t=0.006, tile=T_LEATHER_JACKET)
            b_mat = (
                Matrix.Translation((sx * 0.138, -0.214, 0.386))
                @ Euler((rad(-10.0), rad(sx * 16.0), rad(-sx * 12.0)), "XYZ").to_matrix().to_4x4()
            )
            self.add_cad_obj("jo_buckles.obj", b_mat, T_BRASS)

        chest_strap = [(0.142 * sin(a), -0.208 * cos(a * 0.62), 0.268) for a in np.linspace(-1.0, 1.0, 14)]
        self.add_strap(chest_strap, half_w=0.022, half_t=0.005, tile=T_LEATHER_JACKET)

        # Stitched Dark-Leather & Stamped Brass "SAYER" Pilot Nameplate Patch centered cleanly on chest cross-strap!
        patch_c = Vector((0.0, -0.214, 0.272))
        patch_r = Euler((rad(-6.0), 0.0, 0.0), "XYZ").to_matrix()
        pw, ph = 0.055, 0.023
        p_pts = [
            tuple(patch_c + patch_r @ Vector((-pw, 0.0, -ph))),
            tuple(patch_c + patch_r @ Vector((+pw, 0.0, -ph))),
            tuple(patch_c + patch_r @ Vector((+pw, 0.0, +ph))),
            tuple(patch_c + patch_r @ Vector((-pw, 0.0, +ph))),
        ]
        self.add_raw(
            p_pts, [(0, 1, 2, 3)],
            [(0.04, 0.22), (0.96, 0.22), (0.96, 0.78), (0.04, 0.78)],
            T_SAYER_PATCH, smooth=False, recalc=False, pad=0.01
        )

    # =========================================================================
    # 2. CLOAK & HOOD: Broadened Shoulder-Draped Storm Cape + Low-Crowned Vertical-Curtain Closed Storm Hood
    # =========================================================================
    def _hood_surface_pair(self, alpha: float, phi: float, sf: float = 0.0):
        """Evaluate inner & outer 3D world points of Jo's closed manifold midnight-navy storm hood
        around C_h = (0, -0.012, 0.892) with pole alpha=0 at BACK (+Y):
          - Low, broad tactical crown (z_in = 1.116m, z_out = 1.136m -> >=32mm inner clearance everywhere around squat skull!)
          - Spacious lateral/rear shell (rx_in = 0.228m, ry_in = 0.242m -> >=32mm clearance across ±22 deg head turns!)
          - Straight vertical front side curtains (|x|_inner ≈ ±0.204m, |x|_outer ≈ ±0.224m) dropping straight down
            alongside Jo's broad square jaw all the way into the upturned espresso-leather collar (z = 0.562m)!
        """
        c_h = Vector((0.0, -0.012, 0.892))
        cp, sp = cos(phi), sin(phi)
        top_w = max(0.0, sp)
        bot_w = max(0.0, -sp)
        side_w = abs(cp)

        a_top = 0.778 * pi
        a_side = 0.695 * pi
        a_bot = 0.355 * pi
        a_max = ((top_w ** 1.35) * a_top + (side_w ** 1.35) * a_side + (bot_w ** 1.35) * a_bot) / max(
            (top_w ** 1.35) + (side_w ** 1.35) + (bot_w ** 1.35), 1e-6
        )
        front_lapel = _gauss(sp, -0.44, 0.22) * (side_w ** 0.75)
        a_max += 0.035 * pi * front_lapel

        rx_in = 0.231
        ry_in = 0.245 + 0.020 * _smoothstep(0.46 * pi, 0.78 * pi, alpha) * (top_w ** 1.1)
        rz_up = 0.227 - 0.014 * _smoothstep(0.62 * pi, 0.79 * pi, alpha)
        rz_dn = 0.390
        rz_in = rz_up if sp >= 0.0 else (rz_up + (rz_dn - rz_up) * (bot_w ** 0.85))

        dx_u = sin(alpha) * cp
        dy_u = cos(alpha)
        dz_u = sin(alpha) * sp
        inv_r2 = (dx_u / rx_in) ** 2 + (dy_u / ry_in) ** 2 + (dz_u / rz_in) ** 2
        r_in = 1.0 / sqrt(max(inv_r2, 1e-6))

        drape = (0.0050 * (1.0 + sin(5.0 * phi + 3.0 * alpha)) + 0.0025 * (1.0 + cos(9.0 * phi))) * sin(min(pi, alpha * 1.25))
        r_in += drape
        d_vec = Vector((dx_u, dy_u, dz_u))

        p_in = c_h + d_vec * r_in
        p_out = c_h + d_vec * (r_in + 0.020)

        # Straighten the forward side curtains (alpha > 0.52*pi) so they drop straight vertically down at |x|_out ≈ ±0.224m
        # AND extend their lower-front tips smoothly down into the upturned espresso-leather collar (z = 0.562m)!
        fwd_t = _smoothstep(0.52 * pi, 0.74 * pi, alpha)
        curtain_w = _smoothstep(0.18, 0.58, side_w) * _smoothstep(0.95, 0.58, top_w)
        blend_c = fwd_t * curtain_w
        if blend_c > 1e-5:
            sx_c = 1.0 if cp >= 0.0 else -1.0
            x_curt_in = sx_c * (0.204 + 0.0025 * sin(6.0 * p_in.z))
            x_curt_out = sx_c * (0.224 + 0.0025 * sin(6.0 * p_out.z))
            p_in.x = p_in.x + (x_curt_in - p_in.x) * blend_c
            p_out.x = p_out.x + (x_curt_out - p_out.x) * blend_c

        # Drop lower-front side curtain corners down INSIDE the upturned leather collar with >=25mm inward clearance
        # behind the curved front leather collar wall (zero blue hood poke-through on collar!)
        low_curtain = fwd_t * _smoothstep(0.02, 0.62, bot_w) * _smoothstep(0.22, 0.60, side_w)
        if low_curtain > 1e-5:
            sx_l = 1.0 if cp >= 0.0 else -1.0
            p_in.z = p_in.z + (0.572 - p_in.z) * (low_curtain * 0.84)
            p_out.z = p_out.z + (0.572 - p_out.z) * (low_curtain * 0.84)
            # Once z drops below the collar's upper rim (z < 0.79m), tuck y aft (behind y = -0.075m) & x inward (<= 0.195m)!
            in_collar = _smoothstep(0.805, 0.685, p_out.z) * low_curtain
            p_in.x = p_in.x + (sx_l * 0.176 - p_in.x) * in_collar
            p_out.x = p_out.x + (sx_l * 0.194 - p_out.x) * in_collar
            p_in.y = p_in.y + (-0.068 - p_in.y) * in_collar
            p_out.y = p_out.y + (-0.082 - p_out.y) * in_collar

        # Frayed storm-cloth edge micro-jags right along the front brow & vertical side curtains!
        if sf > 0.0:
            is_front_brim = max(0.0, -d_vec.y) * (sf ** 4.2)
            fray_d = (0.0075 * sin(phi * 31.0) + 0.0050 * cos(phi * 53.0) + 0.0030 * sin(phi * 89.0)) * is_front_brim
            p_in += Vector((0.0, -abs(fray_d) * 0.45, fray_d * 0.80))
            p_out += Vector((0.0, -abs(fray_d) * 0.55, fray_d * 0.95))

        if p_in.z < 0.558:
            p_in.z = 0.558
        if p_out.z < 0.556:
            p_out.z = 0.556
        return p_in, p_out, a_max

    def build_cloak_and_hood(self):
        # --- A. Broadened Shoulder-Draped Weathered Storm Cape (wraps over BOTH shoulders!) ---
        self.group("Cloak")
        outer_c, inner_c = [], []
        n_v, n_u = 26, 52
        for iv in range(n_v):
            vf = iv / float(n_v - 1)  # 0 = tattered bottom hem, 1 = broad draped collar/shoulder mantle
            o_row, i_row = [], []
            for iu in range(n_u):
                uf = iu / float(n_u - 1)
                # Wraps from right front shoulder yoke (-1.24) around sides & back to left front shoulder yoke (pi + 1.24)!
                ang = -1.24 + uf * (pi + 2.48)
                ca, sa = cos(ang), sin(ang)
                back_w = max(0.0, sa)
                front_edge = max(0.0, -sa)
                pleat = (0.020 * sin(9.0 * ang + 2.2 * (1.0 - vf)) + 0.009 * cos(17.0 * ang)) * ((1.0 - vf) ** 0.72)
                tatter = (0.032 * sin(21.0 * uf + 1.1) + 0.016 * cos(35.0 * uf)) * ((1.0 - vf) ** 2.4)

                # Shoulder cap arch sits proudly over Arm0/1 mounts (z = 0.56..0.59 at shoulders!)
                sh_arch = 0.026 * (abs(ca) ** 1.5) * (vf ** 1.4)
                z_top = 0.576 + sh_arch + 0.016 * back_w - 0.035 * front_edge
                z_bot = 0.012 + max(0.0, tatter) + 0.045 * front_edge
                z = z_bot + (z_top - z_bot) * vf

                sh_broad = 0.108 * exp(-(((vf - 0.74) / 0.26) ** 2)) * (abs(ca) ** 1.25)
                rx = (0.245 + 0.145 * vf) * (0.85 + 0.15 * abs(ca)) + 0.115 * (1.0 - vf) + sh_broad + pleat
                # At vf=1 (collar neck seam), cinch cleanly around leather collar base while keeping broad shoulder drape at vf=0.65..0.92!
                collar_cinch = _smoothstep(0.84, 1.0, vf)
                rx = rx * (1.0 - 0.34 * collar_cinch) + 0.215 * 0.34 * collar_cinch
                ry = (0.215 + 0.085 * (1.0 - vf) * (0.35 + 0.65 * back_w) + pleat) * (1.0 - 0.18 * collar_cinch) + 0.185 * 0.18 * collar_cinch
                thick = 0.010
                o_row.append((rx * ca, ry * sa + 0.014, z))
                i_row.append(((rx - thick) * ca, (ry - thick) * sa + 0.014, z + 0.002))
            outer_c.append(o_row)
            inner_c.append(i_row)
        self.add_sheet(outer_c, inner_c, T_HOOD_NAVY, T_CAPE_LINING, smooth=True)

        # --- B. 100% Closed, Low-Crowned, Straight-Curtain Midnight-Navy Storm Hood ---
        # Closed manifold centered at C_h = (0, -0.012, 0.888) with closed pole at BACK (+Y),
        # vertical side curtains (|x| ≈ ±0.225m), and TWO smooth stitched lateral fin archways ONLY at Fin0/1!
        self.group("Hood")
        nr, np_ang = 34, 80

        def fin_ellipse_val(al: float, ph: float) -> float:
            """Signed elliptical distance (< 1.0 inside lateral Fin0/1 archway, >= 1.0 on solid hood)."""
            best = 99.0
            for ph_c in (+0.135, pi - 0.135):
                dph = (ph - ph_c + pi) % tau - pi
                val = (dph / 0.245) ** 2 + ((al - 0.505 * pi) / (0.096 * pi)) ** 2
                if val < best:
                    best = val
            return best

        # Compute raw (alpha, phi) grid and smoothly snap vertices just inside fin ellipses onto boundary E=1.0
        al_grid = np.zeros((nr, np_ang), dtype=np.float64)
        ph_grid = np.zeros((nr, np_ang), dtype=np.float64)
        for ir in range(nr):
            sf = 0.028 + 0.972 * (ir / float(nr - 1))
            for ip in range(np_ang):
                ph = tau * ip / float(np_ang)
                _, _, amax = self._hood_surface_pair(0.5 * pi, ph, 0.0)
                al_grid[ir, ip] = sf * amax
                ph_grid[ir, ip] = ph

        # Identify cut quads (strictly inside lateral fin archways, never touching pole ir=0 or front rim ir=nr-1)
        cut_quad = np.zeros((nr - 1, np_ang), dtype=bool)
        for ir in range(2, nr - 3):
            for ip in range(np_ang):
                ipn = (ip + 1) % np_ang
                al_m = 0.25 * (al_grid[ir, ip] + al_grid[ir, ipn] + al_grid[ir + 1, ipn] + al_grid[ir + 1, ip])
                sx_p = 0.25 * sum(sin(ph_grid[r0, p0]) for r0, p0 in ((ir, ip), (ir, ipn), (ir + 1, ipn), (ir + 1, ip)))
                cx_p = 0.25 * sum(cos(ph_grid[r0, p0]) for r0, p0 in ((ir, ip), (ir, ipn), (ir + 1, ipn), (ir + 1, ip)))
                ph_m = (np.arctan2(sx_p, cx_p)) % tau
                if fin_ellipse_val(al_m, ph_m) < 1.0:
                    cut_quad[ir, ip] = True

        # Smoothly project archway border vertices onto exact ellipse E=1.0 so side archways are silky curves!
        for ir in range(1, nr - 1):
            for ip in range(np_ang):
                ip_prev = (ip - 1) % np_ang
                adj = [cut_quad[ir - 1, ip_prev], cut_quad[ir - 1, ip], cut_quad[ir, ip_prev], cut_quad[ir, ip]]
                if any(adj) and not all(adj):
                    al0, ph0 = al_grid[ir, ip], ph_grid[ir, ip]
                    for ph_c in (+0.135, pi - 0.135):
                        dph = (ph0 - ph_c + pi) % tau - pi
                        dal = al0 - 0.505 * pi
                        rad_e = sqrt((dph / 0.245) ** 2 + (dal / (0.096 * pi)) ** 2)
                        if 0.25 < rad_e < 1.45:
                            al_grid[ir, ip] = 0.505 * pi + dal / rad_e
                            ph_grid[ir, ip] = (ph_c + dph / rad_e) % tau

        outer_pts, inner_pts, uvs_grid = [], [], []
        for ir in range(nr):
            sf = ir / float(nr - 1)
            for ip in range(np_ang):
                al = al_grid[ir, ip]
                ph = ph_grid[ir, ip]
                p_in, p_out, _ = self._hood_surface_pair(al, ph, sf)

                outer_pts.append((p_out.x, p_out.y, p_out.z))
                inner_pts.append((p_in.x, p_in.y, p_in.z))
                uvs_grid.append((_clamp(0.50 + 0.42 * sin(al) * cos(ph), 0.08, 0.92), _clamp(0.50 + 0.42 * sin(al) * sin(ph), 0.08, 0.92)))

        # Pole apex vertices (+Y back-occiput center — 100% sealing the back of the hood!)
        p_in0, p_out0, _ = self._hood_surface_pair(0.0, 0.0, 0.0)
        self._hood_inner_pts = inner_pts + [(p_in0.x, p_in0.y, p_in0.z)]
        self._hood_outer_pts = outer_pts + [(p_out0.x, p_out0.y, p_out0.z)]
        pole_out_idx = len(outer_pts) * 2
        pole_in_idx = pole_out_idx + 1
        n_ring = nr * np_ang
        all_pts = (
            outer_pts
            + inner_pts
            + [
                (p_out0.x, p_out0.y, p_out0.z),
                (p_in0.x, p_in0.y, p_in0.z),
            ]
        )

        faces_hd, uvs_hd, ftiles_hd = [], [], []
        # 1) Back-occiput pole triangle fans (outer + inner) -> ZERO rear hole & seamless center UV (0.5, 0.5)!
        for ip in range(np_ang):
            ipn = (ip + 1) % np_ang
            faces_hd.append((pole_out_idx, ipn, ip))
            uvs_hd.extend([(0.50, 0.50), uvs_grid[ipn], uvs_grid[ip]])
            ftiles_hd.append(T_HOOD_NAVY)

            faces_hd.append((pole_in_idx, n_ring + ip, n_ring + ipn))
            uvs_hd.extend([(0.50, 0.50), uvs_grid[ip], uvs_grid[ipn]])
            ftiles_hd.append(T_CAPE_LINING)

        # 2) Solid outer & inner storm-hood shells + stitched rims along front brim AND lateral fin archways!
        for ir in range(nr - 1):
            for ip in range(np_ang):
                if cut_quad[ir, ip]:
                    continue
                ipn = (ip + 1) % np_ang
                a, b = ir * np_ang + ip, ir * np_ang + ipn
                c, d = (ir + 1) * np_ang + ipn, (ir + 1) * np_ang + ip
                faces_hd.append((a, b, c, d))
                uvs_hd.extend([uvs_grid[a], uvs_grid[b], uvs_grid[c], uvs_grid[d]])
                ftiles_hd.append(T_HOOD_NAVY)

                ai, bi, ci, di = n_ring + a, n_ring + b, n_ring + c, n_ring + d
                faces_hd.append((bi, ai, di, ci))
                uvs_hd.extend([uvs_grid[b], uvs_grid[a], uvs_grid[d], uvs_grid[c]])
                ftiles_hd.append(T_CAPE_LINING)

                # Bridge outer-to-inner along every boundary edge (front brim ir==nr-2 OR adjacent fin archway)!
                if ir == nr - 2 or cut_quad[ir + 1, ip]:
                    faces_hd.append((d, c, ci, di))
                    uvs_hd.extend([uvs_grid[d], uvs_grid[c], uvs_grid[c], uvs_grid[d]])
                    ftiles_hd.append(T_HOOD_NAVY)
                if ir > 0 and cut_quad[ir - 1, ip]:
                    faces_hd.append((b, a, ai, bi))
                    uvs_hd.extend([uvs_grid[b], uvs_grid[a], uvs_grid[a], uvs_grid[b]])
                    ftiles_hd.append(T_HOOD_NAVY)
                if cut_quad[ir, (ip - 1) % np_ang]:
                    faces_hd.append((a, d, di, ai))
                    uvs_hd.extend([uvs_grid[a], uvs_grid[d], uvs_grid[d], uvs_grid[a]])
                    ftiles_hd.append(T_HOOD_NAVY)
                if cut_quad[ir, ipn]:
                    faces_hd.append((c, b, bi, ci))
                    uvs_hd.extend([uvs_grid[c], uvs_grid[b], uvs_grid[b], uvs_grid[c]])
                    ftiles_hd.append(T_HOOD_NAVY)

        self.add_raw(all_pts, faces_hd, uvs_hd, T_HOOD_NAVY, smooth=True, recalc=True, face_tiles=ftiles_hd)

    # =========================================================================
    # 3. HEAD & MOUTH: Squat, Wide, Blocky Square Manta Skull + 3-Chevron Gill Bridge + Wide Aquatic Mouth!
    # =========================================================================
    def _skull_point(self, z: float, a: float):
        """Evaluate squat, wide, blocky square manta-pilot skull surface at z in [0.742..1.054], angle a in [0..tau):
          - Vertical height compressed ~21.5% vs old [0.728..1.125]
          - Broad cheekbones (|x| = ±0.181m) AND heavy square mandibular/gonial jaw corners (|x| = ±0.161m -> 89.0% of cheekbones!)
          - Flat-bottomed square chin (NO tapered V-chin!)
        """
        z_lo, z_hi = 0.742, 1.054
        tz = _clamp((z - z_lo) / (z_hi - z_lo), 0.0, 1.0)
        ca, sa = cos(a), sin(a)
        front = max(0.0, -sa)

        # Rounded upper cranial dome above z = 0.985 (tz > 0.78) so skull keeps >=32mm clearance inside low storm hood!
        dome_t = max(0.0, (tz - 0.78) / 0.22)
        crown_dome = sqrt(max(0.08, 1.0 - 0.88 * (dome_t ** 1.80)))

        # Blocky flat-bottomed square mandible: rises immediately from flat square chin base (0.132m) to heavy gonial corners (0.161m)!
        chin_rise = _smoothstep(0.0, 0.11, tz)
        cheek_flare = 0.019 * _gauss(tz, 0.58, 0.18)
        gonial_flare = 0.015 * _gauss(tz, 0.22, 0.15) * (0.45 + 0.55 * front)
        # Superellipse square-jaw corner fill at |ca| ~ 0.65..0.88 so jaw reads distinctly SQUARE, not cylindrical/oval!
        square_corner = 0.014 * ((abs(ca) * front) ** 0.85) * _smoothstep(0.86, 0.58, tz)
        wx = (0.132 + 0.029 * (chin_rise ** 0.55) + cheek_flare + gonial_flare) * crown_dome + square_corner * crown_dome

        wy_back = 0.136 * sin(min(1.0, tz * 0.90 + 0.08) * pi * 0.84) * crown_dome
        # Boxy forward jaw & midface projection keeping gonial corners forward in -Y!
        jaw_box_y = 0.016 * (abs(ca) ** 1.4) * front * _smoothstep(0.68, 0.18, tz)
        wy_front = (0.106 + 0.056 * sin(min(1.0, tz * 1.04 + 0.06) * pi * 0.76) + jaw_box_y) * crown_dome
        wy = wy_back if sa >= 0.0 else wy_front
        y_cen = (-0.022 - 0.014 * (1.0 - tz) * 0.5) * (1.0 - 0.55 * (dome_t ** 1.5))

        # 1) Heavy overhanging scaled supraorbital brow ridge (z = 0.994 -> tz = 0.807)
        brow = +0.020 * _gauss(tz, 0.807, 0.055) * _gauss(ca, 0.0, 0.82) * (front ** 1.5)
        # Raised scaled zygomatic/infraorbital cheek rim under wide-set Eye0/1 (z = 0.938 -> tz = 0.628, |ca| ~ 0.66)
        cheek_rim = +0.011 * _gauss(tz, 0.628, 0.046) * _gauss(abs(ca), 0.66, 0.19) * (front ** 1.5)
        # Deeply recessed orbital socket around wide-set Eye0/1 (z = 0.968 -> tz = 0.725, |ca| ~ 0.66)
        eye_recess = -0.025 * _gauss(tz, 0.725, 0.056) * _gauss(abs(ca), 0.66, 0.16) * (front ** 1.4)

        # 2) Flattened Nasal Bridge + 3 V-Chevron Gill-Vent Slits (z = 0.950, 0.921, 0.897) + Vertical Nostrils (z = 0.883)!
        bridge_env = _gauss(ca, 0.0, 0.21) * _smoothstep(0.34, 0.44, tz) * _smoothstep(0.82, 0.70, tz) * (front ** 2.0)
        nasal_ridge = +0.014 * bridge_env
        v_shift = 0.17 * abs(ca)
        gill_relief = 0.0
        for gz in (0.950, 0.921, 0.897):
            gtz = (gz - z_lo) / (z_hi - z_lo)
            dz_v = (tz - v_shift * 0.44) - gtz
            gill_relief += (
                +0.0046 * _gauss(dz_v, +0.013, 0.011)
                -0.0070 * _gauss(dz_v, -0.010, 0.009)
            ) * _gauss(ca, 0.0, 0.18) * (front ** 2.0)
        nostril_pit = -0.0062 * _gauss(tz, 0.451, 0.032) * _gauss(abs(ca), 0.255, 0.048) * (front ** 2.0)

        # 3) Wide Sleek Aquatic Manta Oral Arch + Heavy Square Mandibular Jowl Corners (ZERO human lips!)
        rostral_shelf = +0.014 * _gauss(tz, 0.325, 0.070) * _gauss(ca, 0.0, 0.74) * (front ** 1.6)
        commissure_fold = -0.011 * _gauss(tz, 0.255, 0.048) * _gauss(abs(ca), 0.75, 0.11) * (front ** 1.5)
        commissure_ridge = +0.007 * _gauss(tz, 0.235, 0.055) * _gauss(abs(ca), 0.84, 0.09) * (front ** 1.5)
        # Broad flat-fronted square chin shelf spanning wide across |ca| <= 0.68
        chin_pad = +0.012 * _gauss(tz, 0.095, 0.065) * _gauss(ca, 0.0, 0.65) * (front ** 1.6)

        total_front_push = (
            brow + cheek_rim + eye_recess + nasal_ridge + gill_relief + nostril_pit
            + rostral_shelf + commissure_fold + commissure_ridge + chin_pad
        )
        px = wx * ca
        py = y_cen + wy * sa - total_front_push
        return (px, py, z)

    def _cleft_z_at_x(self, x: float) -> float:
        """Exact 3D height of Jo's wide horizontal aquatic mouth cleft (~73% of broad square jaw!) matching jo_nano.png."""
        du = _clamp(x / FACE_UV_XSPAN, -0.44, 0.44)
        cleft_v = 0.2881 - 0.0232 * (_clamp(abs(du) / 0.335, 0.0, 1.25) ** 2.0)
        return FACE_UV_Z0 + FACE_UV_ZSPAN * cleft_v

    def build_head_and_mouth(self):
        na = 72

        # --- A. HEAD: Squat Square Skull + Hexagonal Forehead Scutes + 3-Chevron Gill Bridge + Upper Oral Rim ---
        self.group("Head")
        nz_u = 34
        head_rows = []
        for iz in range(nz_u):
            ft = iz / float(nz_u - 1)
            row = []
            for ia in range(na):
                a = tau * ia / na
                ca, sa = cos(a), sin(a)
                x_approx = 0.168 * ca
                z_cleft = self._cleft_z_at_x(x_approx) + 0.0016
                # Wide front mouth cleft blend spanning |x| <= 0.123m (~73% of the 0.326m square jaw!)
                front_blend = _smoothstep(-0.16, -0.48, sa) * _smoothstep(0.142, 0.114, abs(x_approx))
                z_bot = 0.746 * (1.0 - front_blend) + z_cleft * front_blend
                z = z_bot + (1.054 - z_bot) * ft
                row.append(self._skull_point(z, a))
            head_rows.append(row)

        pts_h = [p for r in head_rows for p in r]
        faces_h, uvs_h, ftiles_h = [], [], []
        for iz in range(nz_u - 1):
            for ia in range(na):
                ian = (ia + 1) % na
                a, b = iz * na + ia, iz * na + ian
                c, d = (iz + 1) * na + ian, (iz + 1) * na + ia
                pa, pb, pc, pd = pts_h[a], pts_h[b], pts_h[c], pts_h[d]
                xmid = 0.25 * (pa[0] + pb[0] + pc[0] + pd[0])
                ymid = 0.25 * (pa[1] + pb[1] + pc[1] + pd[1])
                zmid = 0.25 * (pa[2] + pb[2] + pc[2] + pd[2])
                faces_h.append((a, b, c, d))
                if ymid < -0.082 and abs(xmid) < 0.172 and zmid < 1.042:
                    ftiles_h.append(T_FACE_NANO)
                    for px, _, pz in (pa, pb, pc, pd):
                        uvs_h.append((0.5 + px / FACE_UV_XSPAN, (pz - FACE_UV_Z0) / FACE_UV_ZSPAN))
                elif zmid >= 0.968:
                    # Upper crown & upper-temple dome -> interlocking hexagonal copper cranial scutes (jo_pbr_sheet TL)!
                    ftiles_h.append(T_CRANIAL_SCUTES)
                    u0, u1 = ia / float(na), (ia + 1) / float(na)
                    v0, v1 = iz / float(nz_u - 1), (iz + 1) / float(nz_u - 1)
                    uvs_h.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                else:
                    # Sides of square jaw, cheeks & back of head -> Bottom-Left copper-slate scales!
                    ftiles_h.append(T_SCALES_COPPER)
                    u0, u1 = ia / float(na), (ia + 1) / float(na)
                    v0, v1 = iz / float(nz_u - 1), (iz + 1) / float(nz_u - 1)
                    uvs_h.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

        top_c = list(range((nz_u - 1) * na, nz_u * na))
        faces_h.append(tuple(top_c))
        uvs_h.extend([(0.5 + 0.42 * cos(tau * k / na), 0.5 + 0.42 * sin(tau * k / na)) for k in range(na)])
        ftiles_h.append(T_CRANIAL_SCUTES)

        # Sculpted 3D Upper Interlocking Cartilaginous Oral Plate Bevel & Oral Roof closing bottom of Head!
        roof_start = len(pts_h)
        for ia in range(na):
            px0, py0, pz0 = pts_h[ia]
            a_ang = tau * ia / na
            in_front = max(0.0, -sin(a_ang))
            pts_h.append((px0 * (1.0 - 0.16 * in_front), py0 + 0.024 * in_front, pz0 + 0.0025 * in_front))
        for ia in range(na):
            ian = (ia + 1) % na
            faces_h.append((ian, ia, roof_start + ia, roof_start + ian))
            u0, u1 = ia / float(na), (ia + 1) / float(na)
            uvs_h.extend([(u1, 0.92), (u0, 0.92), (u0, 0.48), (u1, 0.48)])
            ftiles_h.append(T_ORAL_CARTILAGE)
        bot_c = list(reversed(range(roof_start, roof_start + na)))
        faces_h.append(tuple(bot_c))
        uvs_h.extend([(0.5 + 0.38 * cos(tau * k / na), 0.22) for k in range(na)])
        ftiles_h.append(T_ORAL_CARTILAGE)
        self.add_raw(pts_h, faces_h, uvs_h, T_FACE_NANO, smooth=True, recalc=True, face_tiles=ftiles_h)

        # Deep pelagic segmented manta oral cavity wall tucked strictly INSIDE Head behind Mouth!
        cav_rows = [
            [(-0.078, -0.118, 0.802), (0.0, -0.128, 0.802), (+0.078, -0.118, 0.802)],
            [(-0.096, -0.126, 0.840), (0.0, -0.136, 0.842), (+0.096, -0.126, 0.840)],
        ]
        self.add_grid(cav_rows, T_ORAL_CARTILAGE, v_range=(0.06, 0.42), smooth=True)

        # --- B. MOUTH: Heavy, Boxy, Flat-Bottomed Square Lower Jaw + Wide Aquatic Cartilaginous Oral Plates! ---
        self.group("Mouth")
        nz_m = 15
        na_m = 48
        mouth_rows = []
        for iz in range(nz_m):
            ft = iz / float(nz_m - 1)  # 0 = flat-bottomed square chin base (0.742), 1 = wide aquatic lower oral plate!
            row = []
            for ia in range(na_m):
                uf = ia / float(na_m - 1)
                # Sweeps across the broad square mandible (a from pi+0.30 to tau-0.30 -> ~88.5% of cheekbone width!)
                a = (pi + 0.30) + uf * (pi - 0.60)
                ca = cos(a)
                x_ap = 0.152 * ca
                part_gap = 0.0022 * max(0.0, 1.0 - (x_ap / 0.118) ** 2)
                z_top = self._cleft_z_at_x(x_ap) - part_gap
                # Flat-bottomed square chin base: NO narrow V-cone taper! Only tuck underside bottom edge cleanly back into throat!
                z_chin_flat = 0.742 + 0.010 * (abs(ca) ** 2.4)
                z = z_chin_flat + (z_top - z_chin_flat) * ft
                px, py, pz = self._skull_point(z, a)
                under_tuck = _smoothstep(0.0, 0.16, ft)
                px_sq = px * (0.85 + 0.12 * under_tuck)
                py_sq = (-0.112 + 0.018 * ca * ca) * (1.0 - under_tuck) + py * under_tuck
                row.append((px_sq, py_sq, pz))
            mouth_rows.append(row)

        pts_m = [p for r in mouth_rows for p in r]
        # Underside chin closure cap so square jaw has solid volume from low angles too!
        chin_back_start = len(pts_m)
        for ia in range(na_m):
            px0, py0, pz0 = mouth_rows[0][ia]
            pts_m.append((px0 * 0.62, -0.088, pz0 + 0.004))

        # Sculpted 3D inner interlocking cartilaginous lip rim + oral floor closing lower jaw cleanly!
        rim_in_start = len(pts_m)
        for ia in range(na_m):
            px0, py0, pz0 = mouth_rows[-1][ia]
            pts_m.append((px0 * 0.90, py0 + 0.013, pz0 + 0.0010))
        floor_start = len(pts_m)
        for ia in range(na_m):
            uf = ia / float(na_m - 1)
            a = (pi + 0.24) + uf * (pi - 0.48)
            x_ap = 0.112 * cos(a)
            pts_m.append((x_ap, -0.128, self._cleft_z_at_x(x_ap) - 0.014))

        faces_m, uvs_m, ftiles_m = [], [], []
        for ia in range(na_m - 1):
            u0, u1 = ia / float(na_m - 1), (ia + 1) / float(na_m - 1)
            faces_m.append((ia + 1, ia, chin_back_start + ia, chin_back_start + ia + 1))
            ftiles_m.append(T_SCALES_COPPER)
            uvs_m.extend([(u1, 0.25), (u0, 0.25), (u0, 0.05), (u1, 0.05)])

        for iz in range(nz_m - 1):
            for ia in range(na_m - 1):
                a, b = iz * na_m + ia, iz * na_m + ia + 1
                c, d = (iz + 1) * na_m + ia + 1, (iz + 1) * na_m + ia
                pa, pb, pc, pd = pts_m[a], pts_m[b], pts_m[c], pts_m[d]
                xmid_m = 0.25 * (pa[0] + pb[0] + pc[0] + pd[0])
                ymid_m = 0.25 * (pa[1] + pb[1] + pc[1] + pd[1])
                faces_m.append((a, b, c, d))
                if ymid_m < -0.092 and abs(xmid_m) < 0.168:
                    ftiles_m.append(T_FACE_NANO)
                    for vi in (a, b, c, d):
                        px, _, pz = pts_m[vi]
                        uvs_m.append((0.5 + px / FACE_UV_XSPAN, (pz - FACE_UV_Z0) / FACE_UV_ZSPAN))
                else:
                    ftiles_m.append(T_SCALES_COPPER)
                    u0, u1 = ia / float(na_m - 1), (ia + 1) / float(na_m - 1)
                    v0, v1 = iz / float(nz_m - 1), (iz + 1) / float(nz_m - 1)
                    uvs_m.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

        top_row0 = (nz_m - 1) * na_m
        for ia in range(na_m - 1):
            u0, u1 = ia / float(na_m - 1), (ia + 1) / float(na_m - 1)
            # Outer-to-inner dark slate-bronze cartilaginous oral plate bevel (jo_pbr_sheet TR!)
            faces_m.append((top_row0 + ia, top_row0 + ia + 1, rim_in_start + ia + 1, rim_in_start + ia))
            ftiles_m.append(T_ORAL_CARTILAGE)
            uvs_m.extend([(u0, 0.94), (u1, 0.94), (u1, 0.50), (u0, 0.50)])
            # Inner oral plate bevel down to segmented oral floor
            faces_m.append((rim_in_start + ia, rim_in_start + ia + 1, floor_start + ia + 1, floor_start + ia))
            ftiles_m.append(T_ORAL_CARTILAGE)
            uvs_m.extend([(u0, 0.50), (u1, 0.50), (u1, 0.12), (u0, 0.12)])

        self.add_raw(pts_m, faces_m, uvs_m, T_FACE_NANO, smooth=True, recalc=True, face_tiles=ftiles_m)

    # =========================================================================
    # 4. HOODED VERTICAL-SLIT EYES, SCALED EYELIDS & 3-RAYED MANTA CHEEK FINS
    # =========================================================================
    def build_eyes_lids_and_fins(self):
        for idx, sx in enumerate((+1.0, -1.0)):
            ec = WORLD_PIVOTS[f"Eye{idx}"]
            self.group(f"Eye{idx}")
            n_r, n_s = 24, 32
            verts, faces, uvs = [], [], []
            thetas = np.linspace(0.015, pi - 0.015, n_r)
            for th in thetas:
                st, ct = sin(th), cos(th)
                for j in range(n_s):
                    ph = tau * j / n_s
                    verts.append((ec.x + EYE_R * st * cos(ph), ec.y - EYE_R * ct, ec.z + EYE_R * st * sin(ph)))

            def eye_uv(th, ph):
                r_uv = min(0.492, (th / (pi * 0.44)) * 0.48)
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
            self.add_raw(verts, faces, uvs, T_EYE_TURQUOISE, smooth=True, recalc=True, pad=0.015)

            # Hooded Scaled Eyelids: BOTH UpperLid & LowerLid use T_SCALES_COPPER on outer shell (reverse az on LowerLid
            # instead of swapping outer/inner so outer lid is ALWAYS copper-scaled, never dark oral cartilage!)
            for is_upper in (True, False):
                self.group(f"{'Upper' if is_upper else 'Lower'}Lid{idx}")
                o_lid, i_lid = [], []
                ang_start = rad(18.0 if is_upper else -21.0)
                ang_end = rad(116.0 if is_upper else -104.0)
                az_vals = np.linspace(-0.46 * pi, +0.46 * pi, 20) if is_upper else np.linspace(+0.46 * pi, -0.46 * pi, 20)
                for af in np.linspace(0.0, 1.0, 9):
                    o_r, i_r = [], []
                    for az in az_vals:
                        medial_slant = (-rad(4.5) * (-sx * sin(az)) * (1.0 - af)) if is_upper else (rad(2.0) * cos(az) * (1.0 - af))
                        el = ang_start + medial_slant + (ang_end - ang_start) * af
                        dx = sin(az) * cos(el * 0.62)
                        dy = -cos(el) * cos(az)
                        dz = sin(el)
                        dn = Vector((dx, dy, dz)).normalized()
                        rim_sw = 0.0018 * (1.0 - af) ** 2
                        o_r.append(tuple(ec + dn * (EYE_R + 0.0046 + rim_sw)))
                        i_r.append(tuple(ec + dn * (EYE_R + 0.0009)))
                    o_lid.append(o_r)
                    i_lid.append(i_r)
                self.add_sheet(o_lid, i_lid, T_SCALES_COPPER, T_ORAL_CARTILAGE, smooth=True)

            # 3-Rayed Battle-Nicked Manta Cheek/Ear Fins (emerging cleanly OUTSIDE vertical ±0.225m storm-hood curtains!)
            self.group(f"Fin{idx}")
            fp = WORLD_PIVOTS[f"Fin{idx}"]
            # Muscular copper-slate dermal fin-pedicle cuff sealing the lateral hood archway cleanly!
            ped_pts = [
                fp + Vector((-sx * 0.032, +0.004, -0.006)),
                fp + Vector((+sx * 0.016, +0.006, -0.002)),
                fp + Vector((+sx * 0.044, +0.010, +0.008)),
            ]
            self.add_tube(ped_pts, [0.056, 0.050, 0.036], T_SCALES_COPPER, segs=16, flatten=0.62)

            n_u, n_v = 18, 28
            f_front, f_back = [], []
            for iv in range(n_v):
                vf = iv / float(n_v - 1)
                rf_row, rb_row = [], []
                for iu in range(n_u):
                    uf = iu / float(n_u - 1)
                    ray_scallop = (
                        +0.022 * _gauss(vf, 0.96, 0.08)
                        +0.016 * _gauss(vf, 0.56, 0.09)
                        +0.012 * _gauss(vf, 0.22, 0.08)
                        -0.014 * _gauss(vf, 0.74, 0.06)
                        -0.012 * _gauss(vf, 0.38, 0.06)
                    ) * (uf ** 1.4)
                    battle_nick = (
                        -0.019 * _gauss(vf, 0.66 if sx > 0 else 0.44, 0.024)
                        -0.014 * _gauss(vf, 0.31 if sx > 0 else 0.78, 0.020)
                    ) * _smoothstep(0.62, 1.0, uf)

                    span_out = (0.080 + 0.118 * (vf ** 1.20)) * (0.38 + 0.62 * sin(min(1.0, vf * 0.92 + 0.08) * pi * 0.58))
                    reach = max(0.018, (span_out + ray_scallop + battle_nick) * uf)

                    lx = fp.x + sx * (+0.006 + reach)
                    lz_root = fp.z - 0.058 + 0.116 * vf
                    lz_tip = fp.z - 0.068 + 0.258 * (vf ** 1.05)
                    lz = lz_root + (lz_tip - lz_root) * (uf ** 0.88)
                    ly = fp.y + 0.006 * (1.0 - uf) + 0.046 * (uf ** 1.35) - 0.012 * sin(vf * pi) * uf

                    ray_bump = 0.0046 * (
                        _gauss(vf, 0.22, 0.045) + _gauss(vf, 0.56, 0.050) + _gauss(vf, 0.92, 0.055)
                    ) * (1.0 - 0.45 * uf)
                    half_t = 0.0070 * ((1.0 - uf) ** 0.85) + 0.0016 + ray_bump

                    rf_row.append((lx, ly - half_t, lz))
                    rb_row.append((lx, ly + half_t, lz))
                if sx < 0:
                    rf_row, rb_row = rb_row, rf_row
                f_front.append(rf_row)
                f_back.append(rb_row)
            self.add_sheet(f_front, f_back, T_MANTA_FIN, T_MANTA_FIN, smooth=True)

    # =========================================================================
    # 5. NATURAL PILOT SHOULDERS & ARTICULATED ARMS IN LEATHER SLEEVES & FLIGHT GLOVES
    # =========================================================================
    def build_arms(self):
        for idx, sx in enumerate((+1.0, -1.0)):
            p_sh = WORLD_PIVOTS[f"Arm{idx}"]
            p_el = WORLD_PIVOTS[f"Forearm{idx}"]
            p_wr = WORLD_PIVOTS[f"Hand{idx}"]

            self.group(f"Arm{idx}")
            u_pts = [
                p_sh + Vector((-sx * 0.032, 0.012, +0.036)),
                p_sh.lerp(p_el, 0.34) + Vector((sx * 0.014, 0.0, +0.004)),
                p_sh.lerp(p_el, 0.72) + Vector((sx * 0.008, -0.004, 0.0)),
                p_el + Vector((0.0, 0.004, -0.016)),
            ]
            self.add_tube(u_pts, [0.084, 0.076, 0.066, 0.058], T_LEATHER_JACKET, segs=18)

            self.group(f"Forearm{idx}")
            f_pts = [
                p_el + Vector((0.0, 0.010, +0.014)),
                p_el.lerp(p_wr, 0.36),
                p_el.lerp(p_wr, 0.74),
                p_wr + Vector((0.0, -0.005, 0.0)),
            ]
            self.add_tube(f_pts, [0.060, 0.056, 0.049, 0.042], T_LEATHER_JACKET, segs=18)
            # Heavy flared leather flight-glove gauntlet cuff
            cuff_pts = [p_el.lerp(p_wr, 0.64), p_el.lerp(p_wr, 0.84), p_wr]
            self.add_tube(cuff_pts, [0.057, 0.051, 0.044], T_FLIGHT_GLOVE, segs=18)

            self.group(f"Hand{idx}")
            palm_dir = Vector((-sx * 0.38, -0.90, +0.14)).normalized()
            up_h = Vector((0.0, -0.16, 1.0)).normalized()
            lat_h = palm_dir.cross(up_h).normalized()

            palm_pts = [p_wr - palm_dir * 0.010, p_wr + palm_dir * 0.038, p_wr + palm_dir * 0.082]
            self.add_tube(palm_pts, [0.040, 0.048, 0.043], T_FLIGHT_GLOVE, segs=14, flatten=0.52, ref_hint=up_h)

            for lat_o, up_o, flen, curl in [
                (-0.031 * sx, +0.010, 0.078, 0.52),
                (-0.010 * sx, +0.008, 0.086, 0.58),
                (+0.011 * sx, +0.004, 0.080, 0.64),
                (+0.030 * sx, -0.002, 0.068, 0.70),
            ]:
                knuckle = p_wr + palm_dir * 0.078 + lat_h * lat_o + up_h * up_o
                j1 = knuckle + palm_dir * (flen * 0.44) + up_h * 0.003
                j2 = j1 + (palm_dir * cos(curl * 0.56) - up_h * sin(curl * 0.56)) * (flen * 0.34)
                tip = j2 + (palm_dir * cos(curl * 1.10) - up_h * sin(curl * 1.10)) * (flen * 0.25)
                self.add_tube([knuckle, j1, j2, tip], [0.0125, 0.0110, 0.0094, 0.0064], T_FLIGHT_GLOVE, segs=8)

            th_root = p_wr + palm_dir * 0.030 - lat_h * (sx * 0.036) + up_h * 0.016
            th_mid = th_root + palm_dir * 0.034 - lat_h * (sx * 0.014) + up_h * 0.009
            th_tip = th_mid + palm_dir * 0.028 + lat_h * (sx * 0.008) - up_h * 0.005
            self.add_tube([th_root, th_mid, th_tip], [0.0140, 0.0115, 0.0078], T_FLIGHT_GLOVE, segs=8)

    def export(self):
        mats = make_jo_materials()
        bpy.context.scene["credit"] = "Kenji Sato — Exoskeleton, Scale & Damaged-Fleet 3D Specialist"

        created = {}
        total_tris = 0
        order = [
            "Body", "Cloak", "Hood", "Head",
            "Eye0", "Eye1", "UpperLid0", "UpperLid1", "LowerLid0", "LowerLid1",
            "Fin0", "Fin1", "Mouth",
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

        # Verify 100% closed Hood manifold, >=30mm skull clearance across ±22 deg head turns, & squat-square proportions!
        c_h = Vector((0.0, -0.012, 0.892))
        head_obj = created["Head"]
        mouth_obj = created["Mouth"]
        hood_obj = created["Hood"]
        bm_chk = bmesh.new()
        bm_chk.from_mesh(hood_obj.data)
        non_manifold = sum(1 for e in bm_chk.edges if not e.is_manifold)
        bm_chk.free()
        # Exact 3D Euclidean distance from enclosed crown/occiput/temple skull vertices to inner hood shell!
        inner_hood_pts = np.asarray(self._hood_inner_pts, dtype=np.float64)
        outer_hood_pts = np.asarray(self._hood_outer_pts, dtype=np.float64)
        min_in_clr, min_out_clr = 99.0, 99.0
        for yaw_deg in (-22.0, 0.0, +22.0):
            rel_rot = Euler((0.0, 0.0, rad(yaw_deg * 0.44)), "XYZ").to_matrix()
            for v in head_obj.data.vertices:
                pw = HEAD_PIVOT + rel_rot @ v.co
                # Check enclosed back, crown & lateral skull (excluding open front face window y < -0.105m)
                if pw.y > -0.105 and pw.z > 0.780:
                    p_arr = np.array([pw.x, pw.y, pw.z], dtype=np.float64)
                    d_in = float(np.sqrt(np.min(np.sum((inner_hood_pts - p_arr) ** 2, axis=1))))
                    d_out = float(np.sqrt(np.min(np.sum((outer_hood_pts - p_arr) ** 2, axis=1))))
                    min_in_clr = min(min_in_clr, d_in)
                    min_out_clr = min(min_out_clr, d_out)
        h_xs = [HEAD_PIVOT.x + v.co.x for v in head_obj.data.vertices]
        m_xs = [WORLD_PIVOTS["Mouth"].x + v.co.x for v in mouth_obj.data.vertices]
        cheek_w = max(h_xs) - min(h_xs)
        jaw_w = max(m_xs) - min(m_xs)
        print(
            f"JO_HOOD_VERIFY non_manifold_edges={non_manifold} "
            f"min_inner_clr={min_in_clr * 1000:.1f}mm min_outer_clr={min_out_clr * 1000:.1f}mm "
            f"cheek_w={cheek_w * 1000:.1f}mm jaw_w={jaw_w * 1000:.1f}mm jaw_ratio={jaw_w / cheek_w:.3f}",
            flush=True,
        )

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        blend_p = out_dir / "jo_v2.blend"
        glb_p = out_dir / "jo.glb"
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
            raise RuntimeError("glTF export failed for Jo")
        print(f"JO_V2_OK nodes={len(created)} tris={total_tris} glb={glb_p.stat().st_size // 1024}KB", flush=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    b = JoBuilder()
    b.build_body()
    b.build_cloak_and_hood()
    b.build_head_and_mouth()
    b.build_eyes_lids_and_fins()
    b.build_arms()
    b.export()


if __name__ == "__main__":
    main()
