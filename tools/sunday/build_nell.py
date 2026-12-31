"""Blender 4.0.2 photorealistic cinema-maquette generator for Nell (Sunday Pay Timekeeper).

Team 3A — Studio Vespera (Kenji Sato):
"Integrate the compound eyes and mandibles with textured chitin. Preserve antennae and eyes;
 give the timekeeper layered workwear."

Produces:
  exports/nell.glb    -> copied to current_dev/assets/sunday/nell.glb
  exports/nell.blend  -> copied to StoryCast/nell_v2.blend

Coordinate & Hierarchy Contract (matches sunday_actor.gd to the mm):
  Standard Blender space: -Y = FRONT, +Z = UP, +X = RIGHT.
  (sunday_actor.gd loads res://assets/sunday/nell.glb and sets _actor.rotation.y = PI,
   so Blender -Y faces Godot -Z directly toward the SundayBooth camera at (0, 0.90, -3.05).)

  Root: Nell (Empty at (0, 0, 0))
    ├── Body   (pivot (0, 0, 0): bust/torso z = 0.0..0.64, layered timekeeper workwear)
    └── Head   (pivot (0, 0, 0.62): mantis carapace skull z = 0.62..1.24 + sockets + ocelli + horns + chevrons)
          ├── Eye0  (pivot (+0.24, -0.11, 0.98) world / (+0.24, -0.11, 0.36) local)
          ├── Eye1  (pivot (-0.24, -0.11, 0.98) world / (-0.24, -0.11, 0.36) local)
          ├── Feel0 (pivot (+0.067, -0.065, 1.19) world / (+0.067, -0.065, 0.57) local)
          ├── Feel1 (pivot (-0.067, -0.065, 1.19) world / (-0.067, -0.065, 0.57) local)
          ├── Jaw0  (pivot (+0.085, -0.21, 0.835) world / (+0.085, -0.21, 0.215) local)
          ├── Jaw1  (pivot (-0.085, -0.21, 0.835) world / (-0.085, -0.21, 0.215) local)
          └── Mouth (pivot (0.0, -0.19, 0.78) world / (0.0, -0.19, 0.16) local)
"""
from collections import defaultdict
from math import atan2, cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "packages"))
import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

# 12-tile 4x3 Atlas Indices from paint_nell.py
T_CHITIN_MAIN = 0      # Primary iridescent teal-jade mantis chitin
T_CHITIN_DARK = 1      # Deep emerald-obsidian chitin (sockets, scutes, oral recess, shoulder plates)
T_CHITIN_PALE = 2      # Pale-jade / seafoam calcified mandible & lateral crest-horn chitin
T_EYE_HEX = 3          # Deeply faceted hexagonal compound eye ommatidia (Mat 2)
T_GLOW_MINT = 4        # Luminous pale-mint ocelli forehead jewels & antenna sensory club tips (Mat 1)
T_WOOL_COAT = 5        # Weathered sage-slate woven wool-twill work coat
T_UNDER_VEST = 6       # Ribbed dark-charcoal pressure collar & layered inner work vest
T_LEATHER = 7          # Stitched frontier saddle-leather cross-harness straps
T_BRASS = 8            # Burnished hammered antique brass (gorget ring, buckles, chronometer, rivets)
T_ANTENNA_BRONZE = 9   # Segmented amber-bronze antennae & gold-bronze facial chevron chitin
T_TITANIUM = 10        # Brushed gunmetal / titanium hardware (dispatch clip, buckle prongs, latches)
T_DIAL_PAPER = 11      # Left half = Printed Timetable Slip; Right half = Enamel Chronometer Dial

# Exact world-space pivots matching sunday_actor.gd + pack_actors.gd
HEAD_PIVOT = Vector((0.0, 0.0, 0.62))
PART_PIVOTS = {
    "Body": Vector((0.0, 0.0, 0.0)),
    "Head": HEAD_PIVOT,
    "Eye0": Vector((+0.24, -0.11, 0.98)),
    "Eye1": Vector((-0.24, -0.11, 0.98)),
    "Feel0": Vector((+0.067, -0.065, 1.19)),
    "Feel1": Vector((-0.067, -0.065, 1.19)),
    "Jaw0": Vector((+0.085, -0.21, 0.835)),
    "Jaw1": Vector((-0.085, -0.21, 0.835)),
    "Mouth": Vector((0.0, -0.19, 0.78)),
}
HEAD_CHILDREN = ("Eye0", "Eye1", "Feel0", "Feel1", "Jaw0", "Jaw1", "Mouth")


def _tile_mat_index(tile: int) -> int:
    if tile == T_GLOW_MINT:
        return 1
    if tile == T_EYE_HEX:
        return 2
    return 0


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
    tex_dir = Path("textures")
    albedo_img = _load_image(tex_dir / "nell_albedo.png", "nell_albedo", linear=False)
    orm_img = _load_image(tex_dir / "nell_orm.png", "nell_orm", linear=True)
    normal_img = _load_image(tex_dir / "nell_normal.png", "nell_normal", linear=True)

    mats = []

    # Mat 0: Full 2K Photorealistic Chitin & Layered Workwear PBR
    m0 = bpy.data.materials.new("Nell_PBR")
    m0.use_nodes = True
    nt = m0.node_tree
    bs = nt.nodes.get("Principled BSDF")
    ta = nt.nodes.new("ShaderNodeTexImage")
    ta.image = albedo_img
    ta.location = (-740, 300)
    nt.links.new(ta.outputs[0], bs.inputs["Base Color"])

    to = nt.nodes.new("ShaderNodeTexImage")
    to.image = orm_img
    to.location = (-740, -20)
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    sep.location = (-420, -20)
    nt.links.new(to.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bs.inputs["Roughness"])
    nt.links.new(sep.outputs[2], bs.inputs["Metallic"])

    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = normal_img
    tn.location = (-740, -340)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.location = (-420, -340)
    nm.inputs["Strength"].default_value = 0.90
    nt.links.new(tn.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], bs.inputs["Normal"])
    mats.append(m0)

    # Mat 1: Luminous Pale-Mint Ocelli Jewels & Antenna Sensory Club Tips
    m1 = bpy.data.materials.new("Nell_OcelliGlow")
    m1.use_nodes = True
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    ta1 = nt1.nodes.new("ShaderNodeTexImage")
    ta1.image = albedo_img
    ta1.location = (-680, 260)
    nt1.links.new(ta1.outputs[0], bs1.inputs["Base Color"])
    nt1.links.new(ta1.outputs[0], bs1.inputs["Emission Color"])
    bs1.inputs["Emission Strength"].default_value = 0.62
    bs1.inputs["Roughness"].default_value = 0.14
    bs1.inputs["Metallic"].default_value = 0.04
    if "Coat Weight" in bs1.inputs:
        bs1.inputs["Coat Weight"].default_value = 0.80
        bs1.inputs["Coat Roughness"].default_value = 0.10
    mats.append(m1)

    # Mat 2: Iridescent Deeply Faceted Hexagonal Compound Eye Cornea
    m2 = bpy.data.materials.new("Nell_CompoundEye")
    m2.use_nodes = True
    nt2 = m2.node_tree
    bs2 = nt2.nodes.get("Principled BSDF")
    ta2 = nt2.nodes.new("ShaderNodeTexImage")
    ta2.image = albedo_img
    ta2.location = (-740, 300)
    nt2.links.new(ta2.outputs[0], bs2.inputs["Base Color"])
    nt2.links.new(ta2.outputs[0], bs2.inputs["Emission Color"])
    # Subtle warm optical inner luminance so golden ommatidia glow with biological depth, never flat!
    bs2.inputs["Emission Strength"].default_value = 0.24

    to2 = nt2.nodes.new("ShaderNodeTexImage")
    to2.image = orm_img
    to2.location = (-740, -20)
    sep2 = nt2.nodes.new("ShaderNodeSeparateColor")
    sep2.location = (-420, -20)
    nt2.links.new(to2.outputs[0], sep2.inputs[0])
    nt2.links.new(sep2.outputs[1], bs2.inputs["Roughness"])
    nt2.links.new(sep2.outputs[2], bs2.inputs["Metallic"])

    tn2 = nt2.nodes.new("ShaderNodeTexImage")
    tn2.image = normal_img
    tn2.location = (-740, -340)
    nm2 = nt2.nodes.new("ShaderNodeNormalMap")
    nm2.location = (-420, -340)
    nm2.inputs["Strength"].default_value = 1.45
    nt2.links.new(tn2.outputs[0], nm2.inputs["Color"])
    nt2.links.new(nm2.outputs[0], bs2.inputs["Normal"])

    if "Coat Weight" in bs2.inputs:
        bs2.inputs["Coat Weight"].default_value = 1.0
        bs2.inputs["Coat Roughness"].default_value = 0.05
    mats.append(m2)

    return mats


def _basis_from_dir(direction: Vector):
    z = direction.normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(z.z) < 0.92 else Vector((1.0, 0.0, 0.0))
    x = ref.cross(z).normalized()
    y = z.cross(x).normalized()
    return x, y, z


class NellSculptor:
    """High-resolution sculptural & hard-surface builder for Nell in world space (-Y front, +Z up, +X right)."""

    def __init__(self):
        self.groups = defaultdict(list)
        self.part = "Body"

    def group(self, name: str):
        self.part = name

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=True, uv_box=(0.0, 0.0, 1.0, 1.0)):
        self.groups[self.part].append((verts, faces, uvs, tile, smooth, recalc, uv_box))

    def rings(self, rows, tile, smooth=True, cap_bottom=True, cap_top=True, closed_u=True,
              recalc=True, uv_box=(0.0, 0.0, 1.0, 1.0), v_repeat=1.0, u_repeat=1.0):
        m = len(rows) - 1
        n = len(rows[0])
        verts = [tuple(p) for row in rows for p in row]
        faces, uvs = [], []
        col_count = n if closed_u else (n - 1)
        for r in range(m):
            v0 = (r / float(m)) * v_repeat
            v1 = ((r + 1) / float(m)) * v_repeat
            v0_m = v0 % 1.0 if v_repeat > 1.0 else v0
            v1_m = v1 % 1.0 if v_repeat > 1.0 else v1
            if v1_m < v0_m:
                v1_m = 1.0
            for j in range(col_count):
                jn = (j + 1) % n
                u0 = (j / float(col_count)) * u_repeat
                u1 = ((j + 1) / float(col_count)) * u_repeat
                u0_m = u0 % 1.0 if u_repeat > 1.0 else u0
                u1_m = u1 % 1.0 if u_repeat > 1.0 else u1
                if u1_m < u0_m:
                    u1_m = 1.0
                a, b = r * n + j, r * n + jn
                c, d = (r + 1) * n + jn, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0_m, v0_m), (u1_m, v0_m), (u1_m, v1_m), (u0_m, v1_m)])
        if closed_u and cap_bottom:
            bot = list(reversed(range(n)))
            faces.append(tuple(bot))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in bot])
        if closed_u and cap_top:
            top = [m * n + j for j in range(n)]
            faces.append(tuple(top))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in range(n)])
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=recalc, uv_box=uv_box)

    def lathe(self, profile, tile, segs=36, smooth=True, cap_bottom=True, cap_top=True,
              center_xy=(0.0, 0.0), uv_box=(0.0, 0.0, 1.0, 1.0)):
        """Profile rows: (z, rx, ry) or (z, rx, ry, y_off)."""
        cx, cy = center_xy
        rows = []
        for spec in profile:
            z, rx, ry = spec[0], spec[1], spec[2]
            yo = spec[3] if len(spec) > 3 else 0.0
            row = []
            for j in range(segs):
                a = tau * j / segs
                row.append((cx + rx * cos(a), cy + yo + ry * sin(a), z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top, uv_box=uv_box)

    def orb(self, center, radii, tile, segs=24, rings_n=14, rot_euler=(0.0, 0.0, 0.0),
            smooth=True, uv_box=(0.0, 0.0, 1.0, 1.0)):
        cx, cy, cz = center
        rx, ry, rz = radii if isinstance(radii, (tuple, list)) else (radii, radii, radii)
        rot = Euler(rot_euler, "XYZ").to_matrix()
        rows = []
        for r in range(rings_n + 1):
            phi = -pi * 0.5 + pi * r / rings_n
            cp, sp = cos(phi), sin(phi)
            # Avoid exact degenerate poles by clamping cp slightly
            cp_s = max(cp, 0.015)
            row = []
            for j in range(segs):
                th = tau * j / segs
                p = rot @ Vector((rx * cp_s * cos(th), ry * cp_s * sin(th), rz * sp))
                row.append((cx + p.x, cy + p.y, cz + p.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True, uv_box=uv_box)

    def cylinder(self, p0, p1, r0, tile, r1=None, segs=20, cap_bottom=True, cap_top=True,
                 smooth=True, uv_box=(0.0, 0.0, 1.0, 1.0)):
        r1 = r0 if r1 is None else r1
        v0, v1 = Vector(p0), Vector(p1)
        d = v1 - v0
        if d.length < 1e-6:
            return
        bx, by, _ = _basis_from_dir(d)
        rows = []
        for t, rr in ((0.0, r0), (1.0, r1)):
            c = v0.lerp(v1, t)
            rows.append([tuple(c + (bx * cos(tau * j / segs) + by * sin(tau * j / segs)) * rr) for j in range(segs)])
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top, uv_box=uv_box)

    def torus(self, center, axis, major_r, minor_r, tile, maj_segs=36, min_segs=14,
              rx_scale=1.0, ry_scale=1.0, smooth=True, uv_box=(0.0, 0.0, 1.0, 1.0)):
        c = Vector(center)
        bx, by, bz = _basis_from_dir(Vector(axis))
        verts, faces, uvs = [], [], []
        for i in range(maj_segs):
            a = tau * i / maj_segs
            ca, sa = cos(a), sin(a)
            radial = (bx * (ca * rx_scale) + by * (sa * ry_scale)).normalized()
            ring_center = c + bx * (major_r * rx_scale * ca) + by * (major_r * ry_scale * sa)
            for j in range(min_segs):
                b = tau * j / min_segs
                p = ring_center + radial * (minor_r * cos(b)) + bz * (minor_r * sin(b))
                verts.append(tuple(p))
        for i in range(maj_segs):
            inext = (i + 1) % maj_segs
            u0, u1 = i / maj_segs, (i + 1) / maj_segs
            for j in range(min_segs):
                jnext = (j + 1) % min_segs
                v0, v1 = j / min_segs, (j + 1) / min_segs
                a_i = i * min_segs + j
                b_i = inext * min_segs + j
                c_i = inext * min_segs + jnext
                d_i = i * min_segs + jnext
                faces.append((a_i, b_i, c_i, d_i))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True, uv_box=uv_box)

    def tube(self, pts, r0, tile, r1=None, segs=14, radii=None, smooth=True,
             cap_bottom=True, cap_top=True, uv_box=(0.0, 0.0, 1.0, 1.0),
             aspect=(1.0, 1.0), twist=0.0, u_repeat=1.0, v_repeat=1.0):
        """Swept circular/elliptical tube along polyline with parallel-transport framing (zero twist jumps!)."""
        r1 = r0 if r1 is None else r1
        vecs = [Vector(p) for p in pts]
        m = len(vecs)
        if m < 2:
            return
        tangents = []
        for i in range(m):
            if i == 0:
                t = (vecs[1] - vecs[0]).normalized()
            elif i == m - 1:
                t = (vecs[-1] - vecs[-2]).normalized()
            else:
                t = (vecs[i + 1] - vecs[i - 1]).normalized()
            tangents.append(t)
        bx, by, _ = _basis_from_dir(tangents[0])
        rows = []
        for i, (pt, tvec) in enumerate(zip(vecs, tangents)):
            if i > 0:
                # Parallel transport previous frame onto new tangent
                bx = (bx - tvec * bx.dot(tvec))
                if bx.length < 1e-5:
                    bx, by, _ = _basis_from_dir(tvec)
                else:
                    bx.normalize()
                    by = tvec.cross(bx).normalized()
            frac = i / float(m - 1)
            rr = radii[i] if radii is not None else (r0 + (r1 - r0) * frac)
            tw = twist * frac
            ct, st = cos(tw), sin(tw)
            ax = bx * ct + by * st
            ay = -bx * st + by * ct
            row = []
            for j in range(segs):
                a = tau * j / segs
                p = pt + ax * (rr * aspect[0] * cos(a)) + ay * (rr * aspect[1] * sin(a))
                row.append(tuple(p))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top,
                   uv_box=uv_box, u_repeat=u_repeat, v_repeat=v_repeat)

    def strap(self, pts, half_w, thickness, tile, smooth=True, uv_box=(0.0, 0.0, 1.0, 1.0),
              normal_hint=None):
        """Sculpted thick beveled leather/fabric strap swept cleanly along 3D surface curve."""
        vecs = [Vector(p) for p in pts]
        m = len(vecs)
        if m < 2:
            return
        # 8-point chamfered rectangular cross-section so leather straps catch crisp edge highlights!
        hw = half_w
        ht = thickness * 0.5
        bev = min(hw * 0.16, ht * 0.36)
        # Cross section in (width_axis, out_axis) with U mapped cleanly across strap width (0..1)
        profile = [
            (-hw + bev, +ht, 0.06),
            (+hw - bev, +ht, 0.94),
            (+hw, +ht - bev, 0.99),
            (+hw, -ht + bev, 0.99),
            (+hw - bev, -ht, 0.94),
            (-hw + bev, -ht, 0.06),
            (-hw, -ht + bev, 0.01),
            (-hw, +ht - bev, 0.01),
        ]
        n = len(profile)
        rows = []
        for i in range(m):
            if i == 0:
                tang = (vecs[1] - vecs[0]).normalized()
            elif i == m - 1:
                tang = (vecs[-1] - vecs[-2]).normalized()
            else:
                tang = (vecs[i + 1] - vecs[i - 1]).normalized()
            if normal_hint is not None:
                out = Vector(normal_hint[i]).normalized()
            else:
                # Radial outward from spine centerline (0, 0, z)
                out = Vector((vecs[i].x, vecs[i].y, 0.0))
                if out.length < 1e-4:
                    out = Vector((0.0, -1.0, 0.0))
                else:
                    out.normalize()
            # Project out orthogonal to tangent
            out = (out - tang * out.dot(tang))
            if out.length < 1e-4:
                out = Vector((0.0, -1.0, 0.0))
            out.normalize()
            side = tang.cross(out).normalized()
            row = []
            for sx, sy, _ in profile:
                p = vecs[i] + side * sx + out * sy
                row.append(tuple(p))
            rows.append(row)

        verts = [tuple(p) for row in rows for p in row]
        faces, uvs = [], []
        for r in range(m - 1):
            v0, v1 = r / float(m - 1), (r + 1) / float(m - 1)
            for j in range(n):
                jn = (j + 1) % n
                u0, u1 = profile[j][2], profile[jn][2]
                a, b = r * n + j, r * n + jn
                c, d = (r + 1) * n + jn, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        # End caps
        faces.append(tuple(reversed(range(n))))
        uvs.extend([(0.5, 0.0) for _ in range(n)])
        faces.append(tuple((m - 1) * n + j for j in range(n)))
        uvs.extend([(0.5, 1.0) for _ in range(n)])
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True, uv_box=uv_box)

    def box(self, center, half_ext, tile, bevel=0.004, rot_euler=(0.0, 0.0, 0.0),
            smooth=False, uv_box=(0.0, 0.0, 1.0, 1.0)):
        """Beveled box using bmesh so metallic buckles, timetable pad & clips have crisp specular edges."""
        hx, hy, hz = half_ext
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2.0)
        for v in bm.verts:
            v.co.x *= hx
            v.co.y *= hy
            v.co.z *= hz
        if bevel > 0.0:
            b = min(bevel, hx * 0.45, hy * 0.45, hz * 0.45)
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=2, affect="EDGES", clamp_overlap=True)
        rot = Euler(rot_euler, "XYZ").to_matrix()
        c = Vector(center)
        for v in bm.verts:
            v.co = c + (rot @ v.co)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.verts.index_update()
        verts = [(v.co.x, v.co.y, v.co.z) for v in bm.verts]
        faces, uvs = [], []
        inv_rot = rot.inverted()
        for f in bm.faces:
            faces.append(tuple(l.vert.index for l in f.loops))
            n_loc = inv_rot @ f.normal
            ax = abs(n_loc.x)
            ay = abs(n_loc.y)
            az = abs(n_loc.z)
            for l in f.loops:
                p_loc = inv_rot @ (l.vert.co - c)
                if ay >= ax and ay >= az:
                    # Front/back face (-Y/+Y): map X -> U, Z -> V cleanly (ideal for timetable card!)
                    u = 0.5 + p_loc.x / max(2.0 * hx, 1e-5)
                    v = 0.5 + p_loc.z / max(2.0 * hz, 1e-5)
                elif ax >= ay and ax >= az:
                    u = 0.5 + p_loc.y / max(2.0 * hy, 1e-5)
                    v = 0.5 + p_loc.z / max(2.0 * hz, 1e-5)
                else:
                    u = 0.5 + p_loc.x / max(2.0 * hx, 1e-5)
                    v = 0.5 + p_loc.y / max(2.0 * hy, 1e-5)
                uvs.append((max(0.0, min(1.0, u)), max(0.0, min(1.0, v))))
        bm.free()
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=False, uv_box=uv_box)

    def disc_face(self, center, normal, radius, thickness, tile, segs=32,
                  uv_box=(0.0, 0.0, 1.0, 1.0), smooth=True):
        """Thin circular coin/dial disc with front face planar-UV mapped upright (ideal for pocket-watch dial!)."""
        c = Vector(center)
        nvec = Vector(normal).normalized()
        # Keep +Z up on the front disc face!
        up = Vector((0.0, 0.0, 1.0))
        right = nvec.cross(up)
        if right.length < 1e-4:
            right = Vector((1.0, 0.0, 0.0))
        else:
            right.normalize()
        up = right.cross(nvec).normalized()
        # Flip right so when facing -Y (viewer looking +Y), screen-right (+X) is +U
        if right.x < 0.0:
            right = -right

        ht = thickness * 0.5
        verts = []
        # Front ring (0..segs-1), back ring (segs..2*segs-1), front center (2*segs), back center (2*segs+1)
        for j in range(segs):
            a = tau * j / segs
            off = right * (radius * cos(a)) + up * (radius * sin(a))
            verts.append(tuple(c + nvec * ht + off))
        for j in range(segs):
            a = tau * j / segs
            off = right * (radius * cos(a)) + up * (radius * sin(a))
            verts.append(tuple(c - nvec * ht + off))
        fc_idx = 2 * segs
        bc_idx = 2 * segs + 1
        verts.append(tuple(c + nvec * ht))
        verts.append(tuple(c - nvec * ht))

        faces, uvs = [], []
        for j in range(segs):
            jn = (j + 1) % segs
            a0, a1 = tau * j / segs, tau * jn / segs
            # Front fan triangle
            faces.append((fc_idx, j, jn))
            uvs.extend([
                (0.5, 0.5),
                (0.5 + 0.5 * cos(a0), 0.5 + 0.5 * sin(a0)),
                (0.5 + 0.5 * cos(a1), 0.5 + 0.5 * sin(a1)),
            ])
            # Back fan triangle
            faces.append((bc_idx, segs + jn, segs + j))
            uvs.extend([(0.5, 0.5), (0.5, 0.5), (0.5, 0.5)])
            # Side rim quad
            faces.append((j, segs + j, segs + jn, jn))
            uvs.extend([(0.02, 0.02), (0.02, 0.08), (0.08, 0.08), (0.08, 0.02)])
        self._add(verts, faces, uvs, tile, smooth=smooth, recalc=True, uv_box=uv_box)

    # =========================================================================
    # 1. BODY: LAYERED FRONTIER TIMEKEEPER WORKWEAR (z = 0.0 .. 0.65)
    # =========================================================================
    def build_body(self):
        self.group("Body")

        # --- A. Sculpted Tailored Sage-Slate Woven Wool Work Coat Torso & Shoulders ---
        # Anatomically shaped torso bust (z = 0.0 .. 0.585) with graceful natural shoulder slope,
        # tailored chest volume, subtle fabric drape folds, and fine worsted wool weave!
        coat_rows = []
        z_levels = [
            # (z, half_x, front_y, back_y, y_shift)
            (0.00, 0.36, 0.195, 0.185, 0.00),
            (0.08, 0.38, 0.205, 0.190, -0.004),
            (0.18, 0.41, 0.218, 0.195, -0.006),
            (0.28, 0.44, 0.228, 0.198, -0.008),
            (0.36, 0.465, 0.230, 0.198, -0.008),
            (0.43, 0.455, 0.218, 0.190, -0.006),
            (0.49, 0.395, 0.198, 0.178, -0.004),
            (0.54, 0.295, 0.176, 0.162, 0.00),
            (0.585, 0.178, 0.158, 0.150, 0.00),
        ]
        segs = 48
        for k, (zh, rx, fy, by, ysh) in enumerate(z_levels):
            row = []
            for j in range(segs):
                a = tau * j / segs
                ca, sa = cos(a), sin(a)
                sx = (1.0 if ca >= 0 else -1.0) * (abs(ca) ** 0.88)
                sy = (1.0 if sa >= 0 else -1.0) * (abs(sa) ** 0.90)
                ry = fy if sa < 0 else by
                drape = 0.004 * sin(a * 7.0 + zh * 5.0) * max(0.0, 1.0 - abs(zh - 0.34) / 0.26)
                px = rx * sx * (1.0 + drape)
                py = ysh + ry * sy * (1.0 + drape)
                # Graceful sloping raglan shoulder curve dropping cleanly toward outer ±X
                pz = zh - 0.044 * (sx * sx) * max(0.0, (zh - 0.38) / 0.20)
                row.append((px, py, pz))
            coat_rows.append(row)
        self.rings(coat_rows, T_WOOL_COAT, smooth=True, cap_bottom=True, cap_top=True, u_repeat=2.0, v_repeat=2.0)

        # --- B. Smooth Tailored Upper-Arm Sleeves & Segmented Chitin Shoulder-Seam Detail ---
        # Tucked seamlessly INSIDE the natural shoulder slope (no puffy football-pad humps!)
        for s in (-1.0, 1.0):
            sleeve_pts = [
                (s * 0.355, 0.004, 0.432),
                (s * 0.425, 0.004, 0.402),
                (s * 0.478, 0.003, 0.342),
                (s * 0.506, 0.002, 0.255),
                (s * 0.518, 0.000, 0.145),
                (s * 0.522, 0.000, 0.020),
            ]
            sleeve_r = [0.098, 0.108, 0.108, 0.104, 0.100, 0.096]
            self.tube(sleeve_pts, 0.105, T_WOOL_COAT, radii=sleeve_r, segs=28, aspect=(0.94, 1.04), u_repeat=1.6, v_repeat=1.6)

            # Subtle dark-charcoal raglan shoulder seam welt piping following natural shoulder curve
            welt_pts = []
            for k in range(15):
                t = k / 14.0
                ang = -pi * 0.48 + pi * 0.96 * t
                wx = s * (0.375 + 0.030 * cos(ang))
                wy = 0.158 * sin(ang) - 0.006
                wz = 0.360 + 0.115 * cos(ang)
                welt_pts.append((wx, wy, wz))
            self.tube(welt_pts, 0.009, T_UNDER_VEST, 0.009, segs=10)

            # Segmented Chitin Shoulder-Seam Venting Plates integrated cleanly along the sloping shoulder line
            for idx in range(3):
                t = idx / 2.0
                cx = s * (0.315 + t * 0.068)
                cz = 0.506 - t * 0.036
                self.orb(
                    (cx, -0.008, cz),
                    (0.038, 0.078 - t * 0.008, 0.018),
                    T_CHITIN_DARK if idx != 1 else T_CHITIN_MAIN,
                    segs=18, rings_n=10,
                    rot_euler=(0.0, s * (0.42 + t * 0.14), 0.0),
                )
                self.orb((cx - s * 0.010, -0.068 + t * 0.006, cz + 0.008), (0.0075, 0.0055, 0.0075), T_BRASS, 12, 8)

            # Tailored Shoulder Epaulette Tab with brass button on upper clavicle
            self.strap(
                [
                    (s * 0.185, -0.014, 0.562),
                    (s * 0.248, -0.012, 0.548),
                    (s * 0.308, -0.010, 0.526),
                    (s * 0.352, -0.008, 0.504),
                ],
                half_w=0.025, thickness=0.009, tile=T_WOOL_COAT,
                normal_hint=[(s * 0.28, -0.1, 0.95)] * 4,
            )
            self.orb((s * 0.205, -0.018, 0.564), (0.010, 0.010, 0.0065), T_BRASS, 14, 8)

        # --- C. Layered Inner Ribbed Dark-Charcoal Work Vest & Tailored Coat Lapels ---
        # Front V-panel dark ribbed under-vest peeking cleanly beneath the coat lapels (z = 0.24 .. 0.57)
        vest_rows = []
        for k in range(10):
            t = k / 9.0
            zh = 0.20 + t * 0.365
            hw = 0.055 + 0.095 * sin(t * pi * 0.78)
            yb = -0.222 - 0.014 * sin(t * pi) + 0.052 * (t ** 2.2)
            row = []
            for j in range(15):
                u = (j / 14.0) * 2.0 - 1.0
                px = hw * u
                py = yb + 0.018 * (u * u)
                row.append((px, py, zh))
            vest_rows.append(row)
        # Thicken vest panel cleanly into a closed slab
        self._curved_slab(vest_rows, 0.012, T_UNDER_VEST)

        # Center brass zip/placket seam & brass coat studs down the inner vest
        self.cylinder((0.0, -0.228, 0.22), (0.0, -0.188, 0.545), 0.0045, T_BRASS, 0.0045, segs=10)
        for zb, yb in ((0.495, -0.206), (0.435, -0.224), (0.370, -0.233), (0.305, -0.232)):
            self.orb((0.0, yb, zb), (0.009, 0.006, 0.009), T_BRASS, 14, 8)

        # Sculpted Layered Sage-Slate Work Coat Storm Lapels flanking the inner vest!
        for s in (-1.0, 1.0):
            lapel_pts = [
                (s * 0.145, -0.165, 0.558),
                (s * 0.155, -0.206, 0.492),
                (s * 0.135, -0.228, 0.415),
                (s * 0.092, -0.235, 0.325),
                (s * 0.052, -0.228, 0.220),
            ]
            self.strap(
                lapel_pts, half_w=0.036, thickness=0.014, tile=T_WOOL_COAT,
                normal_hint=[(s * 0.22, -0.96, 0.14)] * len(lapel_pts),
            )
            # Subtle dark-leather collar lapel trim piping along inner edge
            pip_pts = [(p[0] - s * 0.028, p[1] - 0.006, p[2]) for p in lapel_pts]
            self.tube(pip_pts, 0.0055, T_LEATHER, 0.0055, segs=8)

        # --- D. Ribbed Dark-Charcoal Pressure Collar with Burnished Brass Gorget Ring (z = 0.55 .. 0.67) ---
        # Preserves Nell's iconic 3-tier black-gold-black collar silhouette cradling the chin cleanly!
        self.torus((0.0, -0.004, 0.572), (0.0, 0.0, 1.0), 0.168, 0.028, T_UNDER_VEST, 44, 16, rx_scale=1.04, ry_scale=0.96)
        self.torus((0.0, -0.004, 0.594), (0.0, 0.0, 1.0), 0.156, 0.017, T_UNDER_VEST, 44, 14, rx_scale=1.03, ry_scale=0.96)
        # Central HERO burnished hammered-brass gorget seal ring!
        self.torus((0.0, -0.004, 0.620), (0.0, 0.0, 1.0), 0.156, 0.022, T_BRASS, 48, 16, rx_scale=1.03, ry_scale=0.96)
        self.torus((0.0, -0.004, 0.602), (0.0, 0.0, 1.0), 0.164, 0.005, T_TITANIUM, 44, 10, rx_scale=1.03, ry_scale=0.96)
        self.torus((0.0, -0.004, 0.638), (0.0, 0.0, 1.0), 0.160, 0.005, T_TITANIUM, 44, 10, rx_scale=1.03, ry_scale=0.96)
        # Upper ribbed dark-charcoal pressure gasket ring cradling the mantis neck scutes
        self.torus((0.0, -0.004, 0.658), (0.0, 0.0, 1.0), 0.142, 0.022, T_UNDER_VEST, 44, 14, rx_scale=1.02, ry_scale=0.96)
        for s in (-1.0, 1.0):
            ang = s * 0.85
            cx = 0.173 * sin(ang)
            cy = -0.004 - 0.166 * cos(ang)
            self.box((cx, cy, 0.620), (0.018, 0.014, 0.022), T_TITANIUM, bevel=0.004, rot_euler=(0.0, 0.0, ang))
            self.orb((cx * 1.06, cy * 1.06, 0.620), (0.007, 0.007, 0.007), T_BRASS, 10, 6)
        self.box((0.0, -0.172, 0.620), (0.028, 0.009, 0.014), T_TITANIUM, bevel=0.003)
        self.orb((0.0, -0.180, 0.620), (0.006, 0.004, 0.006), T_BRASS, 10, 6)

        # --- E. Stitched Saddle-Leather Cross-Harness Straps with Triple Hammered-Brass Buckles ---
        # Replaces the boxy brown blocks & sharp pins in nell.png with real contoured frontier leather harness!
        for s in (-1.0, 1.0):
            # Main over-the-shoulder vertical saddle-leather harness strap (front chest -> over shoulder -> back)
            harness_pts = [
                (s * 0.228, -0.214, 0.06),
                (s * 0.232, -0.224, 0.18),
                (s * 0.234, -0.232, 0.30),
                (s * 0.232, -0.228, 0.40),
                (s * 0.226, -0.205, 0.48),
                (s * 0.214, -0.135, 0.542),
                (s * 0.206, -0.020, 0.562),
                (s * 0.208, +0.100, 0.540),
                (s * 0.222, +0.182, 0.460),
                (s * 0.232, +0.198, 0.330),
                (s * 0.228, +0.188, 0.160),
                (s * 0.222, +0.178, 0.060),
            ]
            norms = [
                (s * 0.18, -0.98, 0.00),
                (s * 0.20, -0.98, 0.00),
                (s * 0.22, -0.97, 0.05),
                (s * 0.22, -0.95, 0.22),
                (s * 0.20, -0.82, 0.54),
                (s * 0.16, -0.45, 0.88),
                (s * 0.14, 0.00, 0.99),
                (s * 0.16, +0.48, 0.86),
                (s * 0.20, +0.86, 0.46),
                (s * 0.22, +0.97, 0.10),
                (s * 0.20, +0.98, 0.00),
                (s * 0.18, +0.98, 0.00),
            ]
            self.strap(harness_pts, half_w=0.044, thickness=0.016, tile=T_LEATHER, normal_hint=norms)

            # Sculpted Triple Hammered-Brass Cinch Buckles on each front harness strap (z = 0.31, 0.355, 0.40)!
            # Directly honors Nell's signature triple brass bars on each strap in nell.png!
            for b_idx, zb in enumerate((0.308, 0.352, 0.396)):
                yb = -0.238 - (0.002 if b_idx == 1 else 0.0) + (0.004 if b_idx == 2 else 0.0)
                xb = s * 0.233
                tilt_x = 0.08 if b_idx == 2 else 0.02
                yaw_z = -s * 0.20
                # Chamfered outer brass buckle frame bar
                self.box((xb, yb - 0.006, zb), (0.052, 0.009, 0.011), T_BRASS, bevel=0.0035, rot_euler=(tilt_x, 0.0, yaw_z))
                # Twin vertical hammered-brass buckle side rails
                for side_b in (-1.0, 1.0):
                    rx_off = side_b * 0.046 * cos(yaw_z)
                    ry_off = side_b * 0.046 * sin(yaw_z)
                    self.box((xb + rx_off, yb - 0.004 + ry_off, zb), (0.007, 0.012, 0.015), T_BRASS, bevel=0.0025, rot_euler=(tilt_x, 0.0, yaw_z))
                # Central brushed-titanium buckle prong tongue
                self.box((xb, yb - 0.013, zb), (0.0055, 0.005, 0.013), T_TITANIUM, bevel=0.002, rot_euler=(tilt_x, 0.0, yaw_z))
            # Brass harness dome rivets above and below the triple buckle cluster
            for zr, yr in ((0.448, -0.222), (0.268, -0.236)):
                self.orb((s * 0.232, yr, zr), (0.010, 0.007, 0.010), T_BRASS, 14, 8)
            # Upper clavicle hammered-brass D-ring hardware loop (cleanly seated on leather tab!)
            self.torus((s * 0.226, -0.214, 0.480), (s * 0.20, -0.92, 0.34), 0.022, 0.0055, T_BRASS, 22, 10)
            self.box((s * 0.226, -0.206, 0.494), (0.030, 0.009, 0.010), T_LEATHER, bevel=0.003, rot_euler=(0.35, 0.0, -s * 0.20))

            # Diagonal lower-side leather cinch strap wrapping neatly under armhole to back harness
            self.strap(
                [
                    (s * 0.245, -0.226, 0.315),
                    (s * 0.355, -0.175, 0.300),
                    (s * 0.435, -0.055, 0.285),
                    (s * 0.420, +0.095, 0.285),
                    (s * 0.260, +0.195, 0.300),
                ],
                half_w=0.022, thickness=0.012, tile=T_LEATHER,
            )

        # Horizontal Cross-Chest Leather Cinch Belt connecting left & right harness straps (z = 0.285)
        self.strap(
            [
                (-0.230, -0.230, 0.285),
                (-0.120, -0.242, 0.282),
                (0.000, -0.246, 0.280),
                (+0.120, -0.242, 0.282),
                (+0.230, -0.230, 0.285),
            ],
            half_w=0.020, thickness=0.012, tile=T_LEATHER,
            normal_hint=[(0.0, -1.0, 0.0)] * 5,
        )
        # Center cross-chest hammered-brass cinch clasp
        self.box((0.0, -0.252, 0.280), (0.028, 0.009, 0.024), T_BRASS, bevel=0.004)
        self.box((0.0, -0.258, 0.280), (0.014, 0.005, 0.014), T_TITANIUM, bevel=0.002)

        # Back X-cross leather harness straps for crisp 360° turnaround fidelity
        for s in (-1.0, 1.0):
            self.strap(
                [
                    (s * 0.218, +0.186, 0.460),
                    (s * 0.110, +0.202, 0.370),
                    (0.000, +0.206, 0.300),
                    (-s * 0.110, +0.200, 0.220),
                    (-s * 0.222, +0.186, 0.140),
                ],
                half_w=0.024, thickness=0.011, tile=T_LEATHER,
                normal_hint=[(0.0, +1.0, 0.0)] * 5,
            )
        self.orb((0.0, +0.214, 0.300), (0.024, 0.010, 0.024), T_BRASS, 18, 10)

        # --- F. HERO TIMEKEEPER PROPS: Brass Chronometer Pocket-Watch & Stamped Timetable Clip! ---
        # Seated cleanly PROUD of the wool chest curve (y = -0.252) with zero fabric clipping!
        # 1) Antique Brass Railway Chronometer Pocket-Watch on Nell's left chest (+X = screen right)
        cw = Vector((+0.106, -0.252, 0.412))
        watch_n = Vector((0.08, -0.99, 0.10)).normalized()
        self.cylinder(cw - watch_n * 0.015, cw + watch_n * 0.005, 0.045, T_BRASS, 0.047, segs=36)
        self.torus(cw + watch_n * 0.006, watch_n, 0.045, 0.0068, T_BRASS, 36, 12)
        self.disc_face(
            cw + watch_n * 0.0065, watch_n, 0.040, 0.004, T_DIAL_PAPER, segs=32,
            uv_box=(0.75 - 0.226, 0.50 - 0.226, 0.75 + 0.226, 0.50 + 0.226),
        )
        self.cylinder(cw + Vector((0.0, 0.0, 0.045)), cw + Vector((0.0, 0.0, 0.062)), 0.0085, T_TITANIUM, 0.0095, segs=16)
        self.orb(cw + Vector((0.0, 0.0, 0.065)), (0.012, 0.010, 0.007), T_BRASS, 16, 10)
        self.torus(cw + Vector((0.0, -0.002, 0.070)), watch_n, 0.014, 0.0032, T_BRASS, 20, 8)
        fob_pts = []
        p_a = cw + Vector((0.012, -0.004, 0.070))
        p_b = Vector((+0.214, -0.224, 0.478))
        for k in range(11):
            t = k / 10.0
            p = p_a.lerp(p_b, t)
            p.z -= 0.022 * sin(t * pi)
            p.y -= 0.008 * sin(t * pi)
            fob_pts.append(tuple(p))
        self.tube(fob_pts, 0.0036, T_BRASS, 0.0036, segs=8)
        for k in range(1, 10, 2):
            self.orb(fob_pts[k], (0.0055, 0.0055, 0.0055), T_BRASS, 10, 6)

        # 2) Stamped Space-Rail Timetable Slip & Brushed-Steel Dispatch Clip on Nell's right chest (-X = screen left)
        tc = Vector((-0.106, -0.252, 0.408))
        tc_rot = (-0.11, -0.06, 0.12)  # Tilted backward at top to follow chest slope cleanly with ZERO clipping!
        self.box(tc + Vector((0.0, 0.007, 0.0)), (0.047, 0.006, 0.065), T_LEATHER, bevel=0.0025, rot_euler=tc_rot)
        self.box(
            tc, (0.042, 0.0035, 0.059), T_DIAL_PAPER, bevel=0.001, rot_euler=tc_rot,
            uv_box=(0.030, 0.040, 0.470, 0.960),
        )
        self.box(tc + Vector((-0.004, -0.006, 0.056)), (0.029, 0.0075, 0.011), T_TITANIUM, bevel=0.0025, rot_euler=tc_rot)
        self.box(tc + Vector((-0.005, -0.010, 0.063)), (0.016, 0.0055, 0.009), T_BRASS, bevel=0.002, rot_euler=tc_rot)
        self.cylinder(
            tc + Vector((-0.049, -0.004, -0.050)),
            tc + Vector((-0.039, -0.007, 0.066)),
            0.0042, T_BRASS, 0.0042, segs=12,
        )
        self.cylinder(
            tc + Vector((-0.039, -0.007, 0.066)),
            tc + Vector((-0.0375, -0.007, 0.079)),
            0.0042, T_TITANIUM, 0.0010, segs=10,
        )

    def _curved_slab(self, front_rows, thickness, tile):
        """Turn a 2D grid of front surface points into a clean closed solid curved panel."""
        nr = len(front_rows)
        nc = len(front_rows[0])
        verts = []
        # Front vertices (0..nr*nc-1), back vertices shifted +Y by thickness
        for r in range(nr):
            for c in range(nc):
                verts.append(tuple(front_rows[r][c]))
        for r in range(nr):
            for c in range(nc):
                p = front_rows[r][c]
                verts.append((p[0], p[1] + thickness, p[2]))
        off = nr * nc
        faces, uvs = [], []
        for r in range(nr - 1):
            v0, v1 = r / float(nr - 1), (r + 1) / float(nr - 1)
            for c in range(nc - 1):
                u0, u1 = c / float(nc - 1), (c + 1) / float(nc - 1)
                a, b = r * nc + c, r * nc + c + 1
                d, e = (r + 1) * nc + c + 1, (r + 1) * nc + c
                faces.append((a, b, d, e))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                faces.append((off + a, off + e, off + d, off + b))
                uvs.extend([(u0, v0), (u0, v1), (u1, v1), (u1, v0)])
        # Stitch perimeter edges
        for c in range(nc - 1):
            faces.append((c, c + 1, off + c + 1, off + c))
            uvs.extend([(0.05, 0.05)] * 4)
            r = nr - 1
            faces.append((r * nc + c, off + r * nc + c, off + r * nc + c + 1, r * nc + c + 1))
            uvs.extend([(0.05, 0.95)] * 4)
        for r in range(nr - 1):
            faces.append((r * nc, off + r * nc, off + (r + 1) * nc, (r + 1) * nc))
            uvs.extend([(0.05, 0.5)] * 4)
            c = nc - 1
            faces.append((r * nc + c, (r + 1) * nc + c, off + (r + 1) * nc + c, off + r * nc + c))
            uvs.extend([(0.95, 0.5)] * 4)
        self._add(verts, faces, uvs, tile, smooth=True, recalc=True)

    # =========================================================================
    # 2. HEAD: ORGANIC MANTIS CARAPACE SKULL + INTEGRATED SOCKETS + HORNS + OCELLI
    # =========================================================================
    def build_head(self):
        self.group("Head")

        # --- A. Segmented Mantis Neck-Scute Throat Stem (z = 0.59 .. 0.77) ---
        # Extends slightly down inside the Body's pressure collar (0.59) so head bob/nod NEVER leaves a gap!
        self.lathe([
            (0.585, 0.094, 0.090, 0.004),
            (0.625, 0.088, 0.086, 0.002),
            (0.675, 0.084, 0.084, -0.004),
            (0.725, 0.080, 0.084, -0.012),
            (0.770, 0.078, 0.086, -0.020),
        ], T_CHITIN_DARK, segs=32)
        # 3 overlapping ventral/lateral cervical chitin neck scute bands
        for zh, rx, ry in ((0.652, 0.093, 0.090), (0.692, 0.088, 0.088), (0.730, 0.084, 0.087)):
            self.torus((0.0, -0.008, zh), (0.0, 0.08, 1.0), rx, 0.012, T_CHITIN_MAIN, 32, 10, rx_scale=1.0, ry_scale=ry / rx)

        # --- B. HERO Sculpted Triangular Praying-Mantis Carapace Skull (z = 0.674 .. 1.235) ---
        head_rows = []
        n_rings = 30
        n_segs = 48
        for r in range(n_rings + 1):
            t = r / float(n_rings)  # 0 = chin tip (z=0.674), 1 = crown apex (z=1.235)
            zh = 0.674 + t * 0.561

            if t < 0.06:
                u_s = t / 0.06
                rx = 0.020 + 0.058 * sqrt(max(u_s, 1e-4))
                ry_f = 0.026 + 0.094 * sqrt(max(u_s, 1e-4))
                ry_b = 0.022 + 0.068 * sqrt(max(u_s, 1e-4))
            elif t < 0.74:
                u_s = (t - 0.06) / 0.68
                rx = 0.078 + 0.144 * (u_s ** 0.90)
                ry_f = 0.120 + 0.102 * sin(u_s * pi * 0.68)
                ry_b = 0.090 + 0.098 * (u_s ** 0.85)
            else:
                u_s = (t - 0.74) / 0.26
                dome = cos(u_s * pi * 0.5)
                rx = 0.222 * (dome ** 0.78)
                ry_f = 0.196 * (dome ** 0.82)
                ry_b = 0.188 * (dome ** 0.82)

            rx = max(rx, 0.010)
            ry_f = max(ry_f, 0.010)
            ry_b = max(ry_b, 0.010)

            y_center = -0.095 + 0.078 * (t ** 1.15) - 0.028 * sin(t * pi)

            row = []
            for j in range(n_segs):
                a = tau * j / n_segs
                ca, sa = cos(a), sin(a)

                front_w = max(0.0, -sa) ** 2.0
                mid_w = exp_bump(ca, 0.0, 0.26)
                frons_ridge = 0.011 * front_w * mid_w * sin(max(0.0, min(1.0, (t - 0.20) / 0.62)) * pi)

                cheek_w = exp_bump(abs(ca), 0.58, 0.20) * max(0.0, -sa + 0.25)
                cheek_ridge = 0.0085 * cheek_w * sin(max(0.0, min(1.0, (t - 0.12) / 0.60)) * pi)

                # Clean concave oral recess centered right around Mouth (z ≈ 0.772) so warm smile reads crisply!
                mouth_recess = -0.024 * front_w * exp_bump(ca, 0.0, 0.42) * exp_bump(zh, 0.772, 0.038)

                orb_cradle = -0.014 * (abs(ca) ** 2.4) * exp_bump(zh, 0.98, 0.115) * max(0.0, 0.7 - sa)
                crown_groove = -0.004 * exp_bump(ca, 0.0, 0.16) * exp_bump(zh, 1.19, 0.05)

                ry = ry_f if sa < 0.0 else ry_b
                px = (rx + cheek_ridge + orb_cradle) * ca
                py = y_center + (ry + frons_ridge + mouth_recess + crown_groove) * sa
                pz = zh + 0.008 * front_w * exp_bump(zh, 1.14, 0.08)
                row.append((px, py, pz))
            head_rows.append(row)
        self.rings(head_rows, T_CHITIN_MAIN, smooth=True, cap_bottom=True, cap_top=True)

        # --- C. Seamlessly Integrated Sculpted Chitin Eye-Rim Sockets (ZERO peeking lower loops!) ---
        for s in (-1.0, 1.0):
            self.orb(
                (s * 0.218, -0.098, 0.982),
                (0.078, 0.080, 0.148),
                T_CHITIN_DARK, segs=24, rings_n=14,
                rot_euler=(0.04, s * -0.22, -s * 0.12),
            )
            # Sculpted upper brow hood & seamless temporal/zygomatic chitin cuff hugging the eye root tightly!
            rim_pts = []
            rim_r = []
            for k in range(33):
                ang = tau * k / 32.0
                ca, sa = cos(ang), sin(ang)
                w_loc = 0.056 * (1.0 + 0.12 * sa)
                h_loc = 0.128
                lx = w_loc * ca
                lz = h_loc * sa
                tilt = s * -0.22
                rx_p = lx * cos(tilt) - lz * sin(tilt)
                rz_p = lx * sin(tilt) + lz * cos(tilt)
                # Tucked snugly along the skull-to-eye seam so it cradles the eye cleanly with ZERO dangling rim!
                px = s * 0.208 + rx_p * 0.34
                py = -0.094 - rx_p * s * 0.36 - 0.008 * (1.0 - abs(sa))
                pz = 0.990 + rz_p
                rim_pts.append((px, py, pz))
                rim_r.append(0.013 + 0.008 * max(0.0, sa) + 0.003 * max(0.0, -s * ca))
            self.tube(rim_pts, 0.014, T_CHITIN_MAIN, radii=rim_r, segs=12, cap_bottom=False, cap_top=False)

            inner_rim = [(p[0] + s * 0.008, p[1] - 0.006, p[2]) for p in rim_pts]
            self.tube(inner_rim, 0.009, T_CHITIN_DARK, 0.009, segs=10, cap_bottom=False, cap_top=False)

        # --- D. 5 Sculpted Gold-Bronze Chevron Facial Ridge Bands (z = 0.875 .. 0.995) ---
        for k in range(5):
            zc = 0.878 + k * 0.0265
            half_span = 0.072 + k * 0.0135
            drop = 0.022 + k * 0.002
            pts_chev = []
            pts_sulcus = []
            for j in range(17):
                u = (j / 16.0) * 2.0 - 1.0
                au = abs(u)
                px = u * half_span
                pz = zc + drop * au
                t_z = (pz - 0.674) / 0.561
                u_s = max(0.0, min(1.0, (t_z - 0.06) / 0.68))
                ry_f = 0.120 + 0.102 * sin(u_s * pi * 0.68)
                y_c = -0.095 + 0.078 * (t_z ** 1.15) - 0.028 * sin(t_z * pi)
                rx_h = 0.078 + 0.144 * (u_s ** 0.90)
                sin_th = sqrt(max(0.05, 1.0 - min(0.95, (px / max(rx_h, 0.05)) ** 2)))
                frons_bump = 0.011 * exp_bump(px / max(rx_h, 0.05), 0.0, 0.26)
                py_surf = y_c - (ry_f + frons_bump) * sin_th
                pts_chev.append((px, py_surf - 0.0038, pz))
                pts_sulcus.append((px, py_surf - 0.0012, pz - 0.0055))
            self.tube(pts_chev, 0.0044, T_ANTENNA_BRONZE, 0.0044, segs=10, aspect=(1.15, 0.72))
            self.tube(pts_sulcus, 0.0032, T_CHITIN_DARK, 0.0032, segs=8)

        # --- E. 3 Luminous Pale-Mint Ocelli Forehead Jewels (z = 1.068, 1.116, 1.164) ---
        for idx, (zo, ro) in enumerate(((1.068, 0.0165), (1.118, 0.0180), (1.166, 0.0160))):
            t_z = (zo - 0.674) / 0.561
            if t_z < 0.74:
                u_s = (t_z - 0.06) / 0.68
                ry_f = 0.120 + 0.102 * sin(u_s * pi * 0.68)
            else:
                u_s = (t_z - 0.74) / 0.26
                ry_f = 0.196 * (cos(u_s * pi * 0.5) ** 0.82)
            y_c = -0.095 + 0.078 * (t_z ** 1.15) - 0.028 * sin(t_z * pi)
            py_f = y_c - ry_f - 0.006
            self.torus((0.0, py_f + 0.002, zo), (0.0, -0.96, 0.28), ro * 1.12, 0.0048, T_CHITIN_DARK, 20, 8)
            self.orb((0.0, py_f - 0.003, zo), (ro, ro * 0.65, ro * 1.05), T_GLOW_MINT, segs=18, rings_n=10)

        # --- F. 2 Swept-Back Sculpted Lateral Mantis Crest-Horns ---
        for s in (-1.0, 1.0):
            self.torus((s * 0.155, -0.052, 1.125), (s * 0.68, 0.24, 0.69), 0.026, 0.008, T_CHITIN_DARK, 20, 8)
            horn_pts = []
            horn_r = []
            for k in range(17):
                t = k / 16.0
                # Organic gracefully curved swept-back lateral mantis crest-horn!
                hx = s * (0.145 + 0.220 * t - 0.018 * (t ** 2.2) + 0.014 * sin(t * pi))
                hy = -0.058 + 0.118 * (t ** 1.25)
                hz = 1.122 + 0.190 * t + 0.028 * sin(t * pi * 0.90)
                horn_pts.append((hx, hy, hz))
                rr = (0.025 * (1.0 - 0.76 * (t ** 0.85)) + 0.0040) * (1.0 + 0.04 * sin(t * pi * 8.0))
                horn_r.append(rr)
            self.tube(horn_pts, 0.025, T_CHITIN_PALE, radii=horn_r, segs=16, aspect=(0.82, 1.18))
            keel_pts = [(p[0] - s * 0.004, p[1] + 0.010, p[2] - 0.006) for p in horn_pts[:9]]
            self.tube(keel_pts, 0.009, T_CHITIN_DARK, 0.003, segs=8)

        # --- G. 2 Sculpted Antennal Scape Sockets (Toruli) at (±0.067, -0.065, 1.19) ---
        for s in (-1.0, 1.0):
            self.torus((s * 0.067, -0.065, 1.185), (s * 0.25, -0.18, 0.95), 0.022, 0.0075, T_CHITIN_DARK, 20, 8)
            self.torus((s * 0.067, -0.065, 1.192), (s * 0.25, -0.18, 0.95), 0.016, 0.0050, T_CHITIN_MAIN, 18, 8)

        # --- H. Integrated Sculpted Oral Cheek Sockets & Recessed Dark-Chitin Oral Cavity ---
        for s in (-1.0, 1.0):
            self.orb((s * 0.085, -0.198, 0.838), (0.030, 0.025, 0.032), T_CHITIN_DARK, segs=16, rings_n=10)
            self.torus((s * 0.088, -0.206, 0.838), (s * 0.35, -0.92, -0.12), 0.028, 0.0085, T_CHITIN_MAIN, 20, 10)

        # Deep shadowed dark-chitin oral cavity behind Mouth (clearly visible even at rest!)
        self.orb((0.0, -0.198, 0.772), (0.048, 0.018, 0.024), T_CHITIN_DARK, segs=20, rings_n=10)
        labrum_pts = []
        for k in range(13):
            u = (k / 12.0) * 2.0 - 1.0
            labrum_pts.append((0.050 * u, -0.214 + 0.016 * (u * u), 0.800 - 0.010 * (u * u)))
        self.tube(labrum_pts, 0.008, T_CHITIN_MAIN, 0.008, segs=10)

    # =========================================================================
    # 3. EYE0 & EYE1: SLEEK INTEGRATED HEXAGONAL COMPOUND EYE DOMES
    # =========================================================================
    def build_eyes(self):
        for side_idx, s in ((0, +1.0), (1, -1.0)):
            part_name = f"Eye{side_idx}"
            self.group(part_name)
            pivot = PART_PIVOTS[part_name]  # (±0.24, -0.11, 0.98)

            n_u = 36
            n_v = 28
            verts = []
            uv_lookup = []
            tilt = s * -0.24    # Flared gracefully outward at top, tapered inward at bottom just like nell.png!
            yaw = -s * 0.12     # Turned slightly INWARD-FORWARD so warm amber ommatidia & pseudopupil lock onto viewer!
            rot_eye = Euler((0.04, tilt, yaw), "XYZ").to_matrix()

            for iv in range(n_v + 1):
                fv = iv / float(n_v)
                phi = -pi * 0.48 + pi * 0.96 * fv
                sp, cp = sin(phi), cos(phi)
                upper_flare = 1.0 + 0.15 * sp
                for iu in range(n_u + 1):
                    fu = iu / float(n_u)
                    th = (-0.62 + 1.24 * fu) * pi
                    st, ct = sin(th), cos(th)

                    # Generous iconic mantis compound-eye dome dimensions matching nell.png!
                    rx = 0.098 * upper_flare
                    ry = 0.098
                    rz = 0.172
                    inner_indent = -0.010 * max(0.0, -s * st) * exp_bump(sp, -0.05, 0.55)
                    lx = (rx * cp * st) + s * inner_indent
                    ly = -ry * cp * ct
                    lz = rz * sp

                    p_world = pivot + (rot_eye @ Vector((lx, ly, lz)))
                    verts.append(tuple(p_world))

                    # Center the golden amber ommatidia cluster & obsidian pseudopupil on the INNER-FRONT
                    # of each eye dome so Nell's warm, intelligent gaze connects directly with the player!
                    u_shift = +0.10 * s
                    u_tex = 0.50 + u_shift + (cp * st) * 0.44
                    v_tex = 0.50 + sp * 0.45
                    uv_lookup.append((max(0.02, min(0.98, u_tex)), max(0.02, min(0.98, v_tex))))

            faces, uvs = [], []
            stride = n_u + 1
            for iv in range(n_v):
                for iu in range(n_u):
                    a = iv * stride + iu
                    b = iv * stride + iu + 1
                    c = (iv + 1) * stride + iu + 1
                    d = (iv + 1) * stride + iu
                    faces.append((a, b, c, d))
                    uvs.extend([uv_lookup[a], uv_lookup[b], uv_lookup[c], uv_lookup[d]])

            self._add(verts, faces, uvs, T_EYE_HEX, smooth=True, recalc=True)

            # Seamless dark-chitin corneal back-cap tucked cleanly into Head's orbital socket
            back_verts = []
            for iv in range(n_v + 1):
                fv = iv / float(n_v)
                phi = -pi * 0.48 + pi * 0.96 * fv
                sp, cp = sin(phi), cos(phi)
                upper_flare = 1.0 + 0.15 * sp
                for iu in range(n_u + 1):
                    fu = iu / float(n_u)
                    th = (0.62 + 0.76 * fu) * pi
                    st, ct = sin(th), cos(th)
                    lx = 0.094 * upper_flare * cp * st
                    ly = -0.062 * cp * ct
                    lz = 0.168 * sp
                    p_world = pivot + (rot_eye @ Vector((lx, ly, lz)))
                    back_verts.append(tuple(p_world))
            b_faces, b_uvs = [], []
            for iv in range(n_v):
                for iu in range(n_u):
                    a = iv * stride + iu
                    b = iv * stride + iu + 1
                    c = (iv + 1) * stride + iu + 1
                    d = (iv + 1) * stride + iu
                    b_faces.append((a, b, c, d))
                    b_uvs.extend([
                        (iu / n_u, iv / n_v), ((iu + 1) / n_u, iv / n_v),
                        ((iu + 1) / n_u, (iv + 1) / n_v), (iu / n_u, (iv + 1) / n_v),
                    ])
            self._add(back_verts, b_faces, b_uvs, T_CHITIN_DARK, smooth=True, recalc=True)

    # =========================================================================
    # 4. FEEL0 & FEEL1: FINELY SEGMENTED AMBER-BRONZE SENSORY ANTENNAE + MINT CLUB TIPS
    # =========================================================================
    def build_feelers(self):
        for side_idx, s in ((0, +1.0), (1, -1.0)):
            part_name = f"Feel{side_idx}"
            self.group(part_name)
            piv = PART_PIVOTS[part_name]  # (±0.067, -0.065, 1.19)

            p_scape_end = piv + Vector((s * 0.018, -0.008, 0.044))
            self.cylinder(piv - Vector((0.0, 0.0, 0.010)), p_scape_end, 0.0135, T_ANTENNA_BRONZE, 0.0110, segs=16)
            self.torus(p_scape_end, (s * 0.38, -0.18, 0.90), 0.0115, 0.0032, T_CHITIN_DARK, 16, 8)

            # High, graceful double-arch sensory antennae matching nell.png's beloved silhouette!
            n_pts = 37
            ant_pts = []
            ant_r = []
            for k in range(n_pts):
                t = k / float(n_pts - 1)
                p0 = p_scape_end
                p1 = Vector((s * 0.120, -0.088, 1.385))
                p2 = Vector((s * 0.275, -0.096, 1.430))
                p3 = Vector((s * 0.445, -0.094, 1.398))
                mt = 1.0 - t
                p = (mt ** 3) * p0 + 3.0 * (mt ** 2) * t * p1 + 3.0 * mt * (t ** 2) * p2 + (t ** 3) * p3
                ant_pts.append(tuple(p))
                base_r = 0.0106 * (1.0 - 0.36 * t)
                seg_swell = 1.0 + 0.11 * sin(t * pi * 26.0)
                ant_r.append(base_r * seg_swell)
            self.tube(ant_pts, 0.0105, T_ANTENNA_BRONZE, radii=ant_r, segs=14)

            tip_base = Vector(ant_pts[-1])
            tip_dir = (tip_base - Vector(ant_pts[-2])).normalized()
            self.torus(tip_base, tip_dir, 0.0085, 0.0032, T_CHITIN_DARK, 16, 8)
            club_center = tip_base + tip_dir * 0.022
            yaw_tip = atan2(tip_dir.y, tip_dir.x)
            self.orb(
                tuple(club_center),
                (0.029, 0.0145, 0.0155),
                T_GLOW_MINT, segs=20, rings_n=12,
                rot_euler=(0.0, 0.08 * s, yaw_tip),
            )

    # =========================================================================
    # 5. JAW0 & JAW1: ARTICULATED SERRATED PALE-JADE & DARK-CHITIN MANTIS MANDIBLES
    # =========================================================================
    def build_jaws(self):
        for side_idx, s in ((0, +1.0), (1, -1.0)):
            part_name = f"Jaw{side_idx}"
            self.group(part_name)
            piv = PART_PIVOTS[part_name]  # (±0.085, -0.21, 0.835)

            self.orb(tuple(piv + Vector((0.0, 0.004, 0.005))), (0.025, 0.022, 0.027), T_CHITIN_DARK, 16, 10)

            # Fuller, bolder, organically curved pale-jade mantis mandible blade with refined inner serrations!
            n_m = 19
            m_rows = []
            segs_m = 16
            for k in range(n_m):
                t = k / float(n_m - 1)
                cx = s * (0.088 + 0.018 * sin(t * pi * 0.84) - 0.026 * (t ** 1.60))
                cy = -0.212 - 0.022 * sin(t * pi * 0.85) + 0.006 * (t ** 2.0)
                cz = 0.842 - 0.178 * t

                w_out = 0.025 * (1.0 - 0.84 * (t ** 1.12)) + 0.0024
                d_fb = 0.023 * (1.0 - 0.82 * (t ** 1.08)) + 0.0024
                serr = 0.0
                if 0.24 < t < 0.80:
                    serr = 0.0065 * (max(0.0, sin((t - 0.24) / 0.56 * pi * 6.0)) ** 1.4) * sin((t - 0.24) / 0.56 * pi)

                row = []
                for j in range(segs_m):
                    a = tau * j / segs_m
                    ca, sa = cos(a), sin(a)
                    is_inner = max(0.0, -s * ca)
                    lx = ca * w_out - s * is_inner * (0.004 * (1.0 - t) + serr)
                    ly = sa * d_fb * (1.0 - 0.30 * is_inner)
                    row.append((cx + lx, cy + ly, cz))
                m_rows.append(row)
            self.rings(m_rows, T_CHITIN_PALE, smooth=True, cap_bottom=True, cap_top=True)

            ridge_pts = [
                (s * (0.098 + 0.014 * sin(t * pi * 0.8)), -0.218 - 0.014 * sin(t * pi * 0.8), 0.840 - 0.095 * t)
                for t in (0.0, 0.25, 0.50, 0.75, 1.0)
            ]
            self.tube(ridge_pts, 0.0085, T_CHITIN_DARK, 0.0028, segs=10)

    # =========================================================================
    # 6. MOUTH: SCULPTED RECESSED DARK-CHITIN INSECTOID ORAL PALPS & LABIUM
    # =========================================================================
    def build_mouth(self):
        self.group("Mouth")
        piv = PART_PIVOTS["Mouth"]  # (0.0, -0.19, 0.78)

        # Warm smiling insectoid dark-chitin lower labium crescent seated cleanly on the front oral recess!
        # (Scales smoothly in Y up to 2.35x during speech in sunday_actor.gd!)
        smile_pts = []
        smile_r = []
        for k in range(15):
            u = (k / 14.0) * 2.0 - 1.0
            px = 0.048 * u
            py = piv.y - 0.036 + 0.018 * (u * u)
            pz = piv.z - 0.018 + 0.021 * (u * u)  # Expressive friendly smile crescent matching nell.png!
            smile_pts.append((px, py, pz))
            smile_r.append(0.0105 * (1.0 - 0.34 * (u * u)))
        self.tube(smile_pts, 0.010, T_CHITIN_DARK, radii=smile_r, segs=12)

        # Dark oral inner crescent backing plate behind the smile arch so speaking reveals authentic depth
        self.orb((0.0, piv.y - 0.026, piv.z - 0.009), (0.040, 0.010, 0.014), T_CHITIN_DARK, segs=18, rings_n=10)

        # Paired miniature dark-chitin labial palps nestled delicately at lower corners
        for s in (-1.0, 1.0):
            self.tube(
                [
                    (s * 0.038, piv.y - 0.026, piv.z - 0.001),
                    (s * 0.026, piv.y - 0.034, piv.z - 0.013),
                    (s * 0.010, piv.y - 0.037, piv.z - 0.018),
                ],
                0.0058, T_CHITIN_DARK, 0.0035, segs=10,
            )

    # =========================================================================
    # BLENDER SCENE ASSEMBLY, EXACT PIVOTS & GLB + BLEND EXPORT
    # =========================================================================
    def save(self):
        mats = make_nell_materials()
        root = bpy.data.objects.new("Nell", None)
        root["credit"] = "Studio Vespera — Kenji Sato (Team 3A)"
        bpy.context.collection.objects.link(root)

        created_objs = {}
        total_tris = 0

        # Create Body and Head first so Head children can parent directly to Head
        build_order = ["Body", "Head"] + list(HEAD_CHILDREN)
        for group_name in build_order:
            parts = self.groups.get(group_name, [])
            if not parts:
                raise RuntimeError(f"Missing geometry for required Nell group: {group_name}")

            world_pivot = PART_PIVOTS[group_name]
            vertices, faces, uv_coords, mat_idx, smooth_flags = [], [], [], [], []

            for pts, polys, coords, tile, soft, do_recalc, uv_box in parts:
                u0_b, v0_b, u1_b, v1_b = uv_box
                tx, ty = tile % 4, tile // 4

                def _map_uv(u, v):
                    uu = u0_b + (u1_b - u0_b) * u
                    vv = v0_b + (v1_b - v0_b) * v
                    return ((tx + 0.015 + 0.97 * uu) / 4.0, (ty + 0.015 + 0.97 * vv) / 3.0)

                if do_recalc:
                    bm = bmesh.new()
                    bm_verts = [
                        bm.verts.new((p[0] - world_pivot.x, p[1] - world_pivot.y, p[2] - world_pivot.z))
                        for p in pts
                    ]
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
                    mi = _tile_mat_index(tile)
                    for f in bm.faces:
                        faces.append(tuple(start + loop.vert.index for loop in f.loops))
                        for loop in f.loops:
                            u, v = loop[uv_layer].uv
                            uv_coords.append(_map_uv(u, v))
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(f.loops) - 2)
                    bm.free()
                else:
                    start = len(vertices)
                    vertices.extend(
                        (p[0] - world_pivot.x, p[1] - world_pivot.y, p[2] - world_pivot.z)
                        for p in pts
                    )
                    mi = _tile_mat_index(tile)
                    for poly in polys:
                        faces.append(tuple(start + k for k in poly))
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(poly) - 2)
                    for u, v in coords:
                        uv_coords.append(_map_uv(u, v))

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
            bpy.context.collection.objects.link(obj)
            if group_name in HEAD_CHILDREN:
                obj.parent = created_objs["Head"]
                local_piv = world_pivot - HEAD_PIVOT
                obj.location = (local_piv.x, local_piv.y, local_piv.z)
            else:
                obj.parent = root
                obj.location = (world_pivot.x, world_pivot.y, world_pivot.z)
            created_objs[group_name] = obj

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        dst = out_dir / "nell"
        bpy.ops.wm.save_as_mainfile(filepath=str(dst.with_suffix(".blend").resolve()), compress=True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(dst.with_suffix(".glb").resolve()),
            export_format="GLB",
            export_extras=True,
            export_animations=False,
        )
        if res != {"FINISHED"}:
            raise RuntimeError("glTF export failed for Nell")
        print(f"NELL_BUILD_OK nodes={list(created_objs.keys())} tris={total_tris}", flush=True)


def exp_bump(val: float, center: float, width: float) -> float:
    d = (val - center) / max(width, 1e-6)
    return 2.718281828459045 ** (-d * d)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sculpt = NellSculptor()
    sculpt.build_body()
    sculpt.build_head()
    sculpt.build_eyes()
    sculpt.build_feelers()
    sculpt.build_jaws()
    sculpt.build_mouth()
    sculpt.save()


if __name__ == "__main__":
    main()
