"""Blender 4.0.2 sculptural generator for Photorealistic Rill (Six-Armed Cook — Sunday Pay).

Credit: Atelier Solaris — Elena Vance (Team 1A)

Coordinate & Hierarchy Contract (matches sunday_actor.gd + sunday_booth.gd + cantina_room.gd):
  Blender space: -Y is FRONT, +Z is UP, +X is RIGHT.
  glTF Y-up export maps Blender (bx, by, bz) -> Godot (bx, bz, -by);
  sunday_actor.gd sets _actor.rotation.y = PI, scales by 0.85, lifts y = 0.14,
  so Blender -Y faces -Z cleanly toward BOTH the SundayBooth camera AND the cantina runner!

  Node hierarchy under imported root `rill` (Rill):
    - Body           pivot (0, 0, 0)                      z = 0.0 .. 0.64, |x| <= 0.46
    - Head           pivot (0, 0, 0.62)                   z = 0.62 .. 1.30 (eyes at z = 0.96)
        - Eye0       pivot (+0.125, -0.175, 0.34) local   world (+0.125, -0.175, 0.96)
        - Eye1       pivot (-0.125, -0.175, 0.34) local   world (-0.125, -0.175, 0.96)
        - Mouth      pivot (0.0,   -0.200, 0.16) local    world (0.0,   -0.200, 0.78)
    - Arm0..Arm5     pivot (side * 0.40, 0.08, 0.22 + (i // 2) * 0.094)
                     where side = 1 if i % 2 == 0 else -1; overall silhouette |x| <= 0.82
"""
from collections import defaultdict
from math import atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "packages"))
import bmesh
import bpy
from mathutils import Matrix, Vector

# 12-tile 4x3 PBR Atlas indices from paint_rill.py
T_SKIN_FACE = 0      # Organic mottled jade-sage face/head dermis (matte-satin)
T_SKIN_LIMB = 1      # Organic mottled jade-sage muscular arm/hand/gill dermis
T_LINEN = 2          # Weathered cream-linen chef's jacket & pleated toque
T_APRON = 3          # Weathered rust-terracotta woven canvas apron & toque band
T_APRON_BADGE = 4    # Stitched rust-terracotta apron bib with embroidered cream ASTRA
T_LEATHER = 5        # Stitched cognac saddle-leather apron straps
T_COLLAR = 6         # Dark plum-indigo ribbed under-collar & neckerchief
T_BRASS = 7          # Hammered aged brass (bangles, collar clasp, buttons, pin)
T_STEEL = 8          # Hammered brushed stainless steel (galley spoons, thermometer)
T_COPPER = 9         # Burnished hammered galley copper (tasting ladles, towel trim)
T_EYE_IRIS = 10      # Photorealistic warm amber-gold alien iris + pupil (Mat 1)
T_LIPS = 11          # Sculpted warm dark-plum alien lips & orbital shadow


def _tile_mat_index(tile: int) -> int:
    return 1 if tile == T_EYE_IRIS else 0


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

    # Mat 0: Full 2K Albedo + Normal + ORM Photorealistic Organic/Fabric/Metal PBR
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
    nmap.inputs["Strength"].default_value = 0.90
    nt.links.new(tex_n.outputs[0], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bs.inputs["Normal"])

    # Soft sheen for organic skin & woven chef linen (zero plastic specular!)
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.36
    mats.append(m0)

    # Mat 1: Living Wet Corneal Eye Material (warm amber-gold alien iris with corneal catchlight)
    m1 = bpy.data.materials.new("Rill_EyeCornea")
    m1.use_nodes = True
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    t1 = nt1.nodes.new("ShaderNodeTexImage")
    t1.image = albedo_img
    t1.location = (-600, 220)
    nt1.links.new(t1.outputs[0], bs1.inputs["Base Color"])
    nt1.links.new(t1.outputs[0], bs1.inputs["Emission Color"])
    bs1.inputs["Emission Strength"].default_value = 0.08
    bs1.inputs["Roughness"].default_value = 0.07
    bs1.inputs["Metallic"].default_value = 0.0
    if "Coat Weight" in bs1.inputs:
        bs1.inputs["Coat Weight"].default_value = 0.95
        bs1.inputs["Coat Roughness"].default_value = 0.03
    tex_n1 = nt1.nodes.new("ShaderNodeTexImage")
    tex_n1.image = normal_img
    tex_n1.location = (-600, -180)
    nmap1 = nt1.nodes.new("ShaderNodeNormalMap")
    nmap1.location = (-320, -180)
    nmap1.inputs["Strength"].default_value = 0.45
    nt1.links.new(tex_n1.outputs[0], nmap1.inputs["Color"])
    nt1.links.new(nmap1.outputs[0], bs1.inputs["Normal"])
    mats.append(m1)

    return mats


def _smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _gauss(x: float, mu: float, sig: float) -> float:
    d = (x - mu) / sig
    return exp(-0.5 * d * d)


class RillSculptor:
    """High-resolution procedural organic & tailored culinary maquette builder."""

    def __init__(self):
        self.groups = defaultdict(list)
        self.pivots = {}
        self.parents = {}
        self.part = "Body"
        self.origin = Vector((0.0, 0.0, 0.0))

    def group(self, name: str, pivot=(0.0, 0.0, 0.0), parent=None):
        self.part = name
        self.origin = Vector(pivot)
        if name not in self.pivots:
            self.pivots[name] = Vector(pivot)
            self.parents[name] = parent

    def _to_local(self, p):
        o = self.origin
        return (p[0] - o.x, p[1] - o.y, p[2] - o.z)

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=True):
        local_v = [self._to_local(p) for p in verts]
        self.groups[self.part].append((local_v, faces, uvs, tile, smooth, recalc))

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
            for j in range(col_count):
                jn = (j + 1) % n
                u0 = (j / float(col_count)) * su
                u1 = ((j + 1) / float(col_count)) * su
                a, b = r * n + j, r * n + jn
                c, d = (r + 1) * n + jn, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0 % 1.0 if u0 > 1.0 else u0, v0 % 1.0 if v0 > 1.0 else v0),
                            (1.0 if u1 >= 1.0 and su == 1.0 else u1 % 1.0, v0 % 1.0 if v0 > 1.0 else v0),
                            (1.0 if u1 >= 1.0 and su == 1.0 else u1 % 1.0, 1.0 if v1 >= 1.0 and sv == 1.0 else v1 % 1.0),
                            (u0 % 1.0 if u0 > 1.0 else u0, 1.0 if v1 >= 1.0 and sv == 1.0 else v1 % 1.0)])
        if closed_u and cap_bottom:
            bot = list(reversed(range(n)))
            faces.append(tuple(bot))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in bot])
        if closed_u and cap_top:
            top = list(range(m * n, (m + 1) * n))
            faces.append(tuple(top))
            uvs.extend([(0.5 + 0.42 * cos(tau * j / n), 0.5 + 0.42 * sin(tau * j / n)) for j in top])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def curved_panel_front(self, rows, thickness, tile, smooth=True, flip_u=False):
        """Watertight thick curved panel on -Y front, extruded inward along +Y.
        Preserves exact [0..1] planar UVs on front face (u=0 at -X left, u=1 at +X right -> readable text!)."""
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
                # Front face normal toward -Y: with j increasing +X and r increasing +Z,
                # (a->b) is +X, (a->d) is +Z, (+X) x (+Z) = -Y (OUTWARD!)
                faces.append((a, b, c, d))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                # Back face
                faces.append((off + d, off + c, off + b, off + a))
                uvs.extend([(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        # Bottom & top rims
        for j in range(n - 1):
            u0, u1 = j / float(n - 1), (j + 1) / float(n - 1)
            faces.append((j, off + j, off + j + 1, j + 1))
            uvs.extend([(u0, 0.0), (u0, 0.03), (u1, 0.03), (u1, 0.0)])
            t0, t1 = m * n + j, m * n + j + 1
            faces.append((t1, off + t1, off + t0, t0))
            uvs.extend([(u1, 0.97), (u1, 1.0), (u0, 1.0), (u0, 0.97)])
        # Left & right rims
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            l0, l1 = r * n, (r + 1) * n
            faces.append((l1, off + l1, off + l0, l0))
            uvs.extend([(0.0, v1), (0.03, v1), (0.03, v0), (0.0, v0)])
            r0, r1 = r * n + (n - 1), (r + 1) * n + (n - 1)
            faces.append((r0, off + r0, off + r1, r1))
            uvs.extend([(0.97, v0), (1.0, v0), (1.0, v1), (0.97, v1)])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def lathe(self, profile, tile, segs=40, smooth=True, cx=0.0, cy=0.0, flute_n=0, flute_amp=0.0, cap_bottom=True, cap_top=True):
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
                fl = 1.0 + flute_amp * cos(flute_n * a) if flute_n > 0 else 1.0
                row.append((cx + rx * fl * cos(a), cy + dy + ry * fl * sin(a), z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def cylinder(self, p0, p1, r0, tile, r1=None, segs=24, smooth=True, cap_bottom=True, cap_top=True):
        if r1 is None:
            r1 = r0
        a, b = Vector(p0), Vector(p1)
        axis = b - a
        if axis.length < 1e-6:
            return
        z_dir = axis.normalized()
        ref = Vector((0, 0, 1)) if abs(z_dir.z) < 0.92 else Vector((1, 0, 0))
        x_dir = ref.cross(z_dir).normalized()
        y_dir = z_dir.cross(x_dir).normalized()
        rows = []
        for pt, rr in ((a, r0), (b, r1)):
            row = []
            for j in range(segs):
                ang = tau * j / segs
                p = pt + (x_dir * cos(ang) + y_dir * sin(ang)) * rr
                row.append((p.x, p.y, p.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def torus(self, center, normal, major_r, minor_r, tile, segs=32, tube_segs=14, smooth=True):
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

    def orb(self, center, radii, tile, segs=26, rings_n=16, rot_euler=(0.0, 0.0, 0.0), smooth=True):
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
            rad_scale = max(cp, 0.008)
            row = []
            for j in range(segs):
                th = tau * j / segs
                v = rot @ Vector((rx * rad_scale * cos(th), ry * rad_scale * sin(th), rz * sp))
                row.append((cx + v.x, cy + v.y, cz + v.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True)

    def tube(self, points, radii, tile, segs=18, smooth=True, cap_bottom=True, cap_top=True):
        """Swept organic limb / strap / fold tube with per-control-point radius (scalar or list)."""
        pts = [Vector(p) for p in points]
        n_pts = len(pts)
        if n_pts < 2:
            return
        if isinstance(radii, (int, float)):
            rads = [float(radii)] * n_pts
        else:
            rads = list(radii)
        rows = []
        prev_x = None
        for i, pt in enumerate(pts):
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n_pts - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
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
            row = []
            for j in range(segs):
                a = tau * j / segs
                p = pt + x_dir * (rx * cos(a)) + y_dir * (ry * sin(a))
                row.append((p.x, p.y, p.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def box(self, center, half_size, tile, bevel=0.004, rot_euler=(0.0, 0.0, 0.0), smooth=False):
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
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for v in f.verts:
                lx = (v.co.x - cx) / max(2.0 * hx, 1e-4) + 0.5
                ly = (v.co.y - cy) / max(2.0 * hy, 1e-4) + 0.5
                lz = (v.co.z - cz) / max(2.0 * hz, 1e-4) + 0.5
                if az >= ax and az >= ay:
                    uvs.append((max(0.0, min(1.0, lx)), max(0.0, min(1.0, ly))))
                elif ay >= ax:
                    uvs.append((max(0.0, min(1.0, lx)), max(0.0, min(1.0, lz))))
                else:
                    uvs.append((max(0.0, min(1.0, ly)), max(0.0, min(1.0, lz))))
        bm.free()
        self._add(verts, faces, uvs, tile, smooth, recalc=False)

    # =========================================================================
    # 1. TAILORED DOUBLE-BREASTED CHEF'S JACKET, SIX-SHOULDER GUSSETS & APRON
    # =========================================================================
    def build_body(self):
        self.group("Body", pivot=(0.0, 0.0, 0.0), parent=None)

        # Tailored cream-linen torso (z = 0.00 .. 0.56, width within |x| <= 0.42)
        # NO plastic balloon spheres — smooth tailored broad chest sloping cleanly into 6 shoulder gussets!
        torso_rows = []
        n_rings = 28
        n_segs = 56
        for r in range(n_rings + 1):
            t = r / float(n_rings)
            z = 0.00 + t * 0.555
            # Broad, tailored double-breasted culinary chest profile
            if t < 0.72:
                u = t / 0.72
                rx = 0.340 + 0.068 * sin(u * pi * 0.85)
                ry = 0.228 + 0.036 * sin(u * pi * 0.88)
            else:
                u = (t - 0.72) / 0.28
                # Natural tailored shoulder slope inward to standing Mandarin chef collar
                s = _smoothstep(0.0, 1.0, u)
                rx = 0.405 * (1.0 - s) + 0.165 * s
                ry = 0.256 * (1.0 - s) + 0.155 * s
            row = []
            for j in range(n_segs):
                a = tau * j / n_segs
                ca, sa = cos(a), sin(a)
                # Subtle organic cloth drape folds & tailored side-seam shaping
                drape = 1.0 + 0.012 * sin(6.0 * a + t * 2.5) * (1.0 - t * 0.5)
                # Slight chest fullness on front (-Y, sa < 0) and gentle back shoulder contour (+Y)
                front_full = 1.0 + 0.045 * max(0.0, -sa) * sin(t * pi)
                px = rx * ca * drape
                py = ry * sa * drape * front_full + 0.015
                row.append((px, py, z))
            torso_rows.append(row)
        self.rings(torso_rows, T_LINEN, smooth=True, cap_bottom=True, cap_top=True)

        # Double-breasted overlapping chef's coat front lapel seam hugging torso contour cleanly
        self.tube([
            (0.168, -0.195, 0.482),
            (0.205, -0.238, 0.415),
            (0.214, -0.246, 0.310),
            (0.206, -0.244, 0.180),
            (0.192, -0.232, 0.050),
        ], [0.006, 0.007, 0.007, 0.006, 0.006], T_LINEN, segs=12)

        # Tailored vertical princess seams + shoulder yoke piping on both sides
        for s in (-1.0, 1.0):
            # Upper shoulder seam curving from collar to outer shoulder gussets
            self.tube([
                (s * 0.155, -0.055, 0.548),
                (s * 0.265, -0.020, 0.515),
                (s * 0.365, 0.030, 0.455),
            ], [0.007, 0.008, 0.007], T_LINEN, segs=10)
            # Signature triple chef-rank shoulder stripes (tailored metallic-stitched brushed steel braid!)
            for k in range(3):
                off = k * 0.017
                self.tube([
                    (s * (0.215 + off * 0.55), -0.152 + off * 0.28, 0.506 - off * 0.35),
                    (s * (0.278 + off * 0.45), -0.125 + off * 0.24, 0.474 - off * 0.35),
                    (s * (0.332 + off * 0.35), -0.085 + off * 0.22, 0.435 - off * 0.35),
                ], 0.0038, T_STEEL if k != 1 else T_BRASS, segs=8)

            # Double-breasted hammered-brass chef coat buttons along outer chest flanks (visible beside apron!)
            for b_i, zb in enumerate((0.465, 0.390, 0.315, 0.240)):
                bx = s * (0.228 + b_i * 0.004)
                by = -0.238 + b_i * 0.003
                self.orb((bx, by, zb), (0.012, 0.007, 0.012), T_BRASS, segs=16, rings_n=10)
                self.torus((bx, by + 0.002, zb), (0, -1, 0), 0.013, 0.0026, T_COLLAR, segs=16, tube_segs=8)

            # Fitted 3-tier tailored six-shoulder linen gussets anchoring Arm0..Arm5 cleanly!
            for tier in range(3):
                sz = 0.22 + tier * 0.094
                # Gusset collar sits seamlessly around arm exit (side * 0.38..0.43, y = 0.08, sz)
                self.cylinder(
                    (s * 0.325, 0.068, sz + 0.006),
                    (s * 0.415, 0.078, sz + 0.002),
                    0.062, T_LINEN, 0.056, segs=24,
                )
                # Subtle plum-indigo reinforced armhole piping ring around each gusset seam
                self.torus((s * 0.358, 0.072, sz + 0.005), (s * 0.96, 0.14, -0.05), 0.061, 0.0055, T_COLLAR, segs=24, tube_segs=8)

        # Standing Mandarin Cream-Linen Chef Collar + Dark Plum-Indigo Ribbed Under-Collar + Brass Clasp!
        # Cream linen standing outer collar (z = 0.515 .. 0.578)
        self.lathe([
            (0.512, 0.186, 0.172, 0.008),
            (0.542, 0.174, 0.162, 0.006),
            (0.576, 0.168, 0.158, 0.004),
        ], T_LINEN, segs=44)
        # Hammered-brass chef collar band & engraved front clasp medallion (z = 0.558)
        self.torus((0.0, 0.004, 0.556), (0, 0, 1), 0.166, 0.0085, T_BRASS, segs=44, tube_segs=12)
        self.orb((0.0, -0.164, 0.556), (0.022, 0.011, 0.018), T_BRASS, segs=20, rings_n=12)
        self.torus((0.0, -0.171, 0.556), (0, -1, 0), 0.017, 0.0038, T_COPPER, segs=20, tube_segs=8)

        # Dark plum-indigo ribbed under-collar / neckerchief rising smoothly to Head pivot (z = 0.56 .. 0.625)
        self.lathe([
            (0.558, 0.160, 0.152, 0.003),
            (0.592, 0.152, 0.146, 0.002),
            (0.625, 0.144, 0.140, 0.000),
        ], T_COLLAR, segs=44)
        self.torus((0.0, 0.002, 0.590), (0, 0, 1), 0.151, 0.0065, T_COLLAR, segs=40, tube_segs=10)
        # Organic jade-sage lower neck stub rising cleanly inside Head base (z = 0.59 .. 0.66)
        self.lathe([
            (0.595, 0.132, 0.128, 0.0),
            (0.655, 0.124, 0.122, 0.0),
        ], T_SKIN_FACE, segs=36)

        # =====================================================================
        # WEATHERED RUST-TERRACOTTA WOVEN CANVAS CHEF'S APRON (z = 0.01 .. 0.478)
        # =====================================================================
        # Full curved apron body hugging the chest with soft organic fabric drapery
        apron_rows = []
        for r in range(15):
            t = r / 14.0
            zh = 0.015 + t * 0.455
            # Graceful chef bib width tapering subtly toward chest corners
            half_w = 0.215 - 0.025 * _smoothstep(0.65, 1.0, t)
            # Match torso chest front contour (-Y) + 0.016m cloth stand-off
            chest_y = -(0.242 + 0.036 * sin(max(0.0, min(1.0, zh / 0.52)) * pi * 0.88))
            row = []
            for j in range(19):
                u = (j / 18.0) * 2.0 - 1.0  # -1 (left, -X) to +1 (right, +X)
                ang = u * 0.68
                px = half_w * u
                # Gentle curved wrap + subtle natural canvas drape ripple
                ripple = 0.0035 * sin(u * pi * 3.0 + t * 2.2) * (1.0 - t * 0.6)
                py = chest_y * (0.86 + 0.14 * cos(ang * 1.35)) - 0.006 + ripple
                row.append((px, py, zh))
            apron_rows.append(row)
        self.curved_panel_front(apron_rows, 0.011, T_APRON, smooth=True)

        # Embroidered "ASTRA" upper chest bib patch sitting flush on apron front (z = 0.245 .. 0.460)
        # Mapped cleanly u=0 (-X, viewer LEFT) -> u=1 (+X, viewer RIGHT) so ASTRA reads left-to-right!
        bib_rows = []
        for r in range(11):
            t = r / 10.0
            zh = 0.248 + t * 0.210
            half_w = 0.168 - 0.006 * t
            chest_y = -(0.242 + 0.036 * sin(max(0.0, min(1.0, zh / 0.52)) * pi * 0.88))
            row = []
            for j in range(17):
                u = (j / 16.0) * 2.0 - 1.0
                ang = u * 0.55
                px = half_w * u
                py = chest_y * (0.86 + 0.14 * cos(ang * 1.35)) - 0.013
                row.append((px, py, zh))
            bib_rows.append(row)
        self.curved_panel_front(bib_rows, 0.005, T_APRON_BADGE, smooth=True, flip_u=False)

        # Stitched cognac saddle-leather hem binding along top & sides of apron bib
        self.tube(apron_rows[-1], 0.0065, T_LEATHER, segs=10)
        for edge in (0, -1):
            self.tube([row[edge] for row in apron_rows], 0.0055, T_LEATHER, segs=10)

        # Stitched Chest Utility Pocket below ASTRA (z = 0.095 .. 0.228) holding tasting thermometer & pen!
        pkt_rows = []
        for r in range(7):
            t = r / 6.0
            zh = 0.100 + t * 0.126
            chest_y = -(0.242 + 0.036 * sin(max(0.0, min(1.0, zh / 0.52)) * pi * 0.88))
            row = []
            for j in range(13):
                u = (j / 12.0) * 2.0 - 1.0
                px = 0.135 * u
                py = chest_y * (0.88 + 0.12 * cos(u * 0.52)) - 0.018 - 0.004 * sin(t * pi)
                row.append((px, py, zh))
            pkt_rows.append(row)
        self.curved_panel_front(pkt_rows, 0.007, T_APRON, smooth=True)
        # Leather reinforced pocket lip + brass corner rivets
        self.tube(pkt_rows[-1], 0.0055, T_LEATHER, segs=10)
        for s in (-1.0, 1.0):
            self.orb((s * 0.126, -0.278, 0.222), (0.007, 0.005, 0.007), T_BRASS, segs=12, rings_n=8)

        # Culinary instant-read stainless-steel thermometer & brass tasting pen tucked inside pocket!
        # Thermometer dial & probe clipped on right pocket edge (x = +0.072)
        self.cylinder((0.072, -0.281, 0.185), (0.080, -0.283, 0.264), 0.0045, T_STEEL, 0.0042, segs=12)
        self.cylinder((0.080, -0.284, 0.262), (0.080, -0.292, 0.262), 0.016, T_STEEL, 0.015, segs=20)
        self.torus((0.080, -0.291, 0.262), (0, -1, 0), 0.015, 0.0032, T_BRASS, segs=20, tube_segs=8)
        # Brass chef's tasting pen / stylus tucked beside it (x = +0.036)
        self.cylinder((0.036, -0.282, 0.185), (0.042, -0.284, 0.258), 0.0055, T_BRASS, 0.0048, segs=12)
        self.orb((0.042, -0.284, 0.261), (0.0052, 0.0052, 0.006), T_COLLAR, segs=12, rings_n=8)
        # Pocket clip bar
        self.cylinder((0.042, -0.290, 0.254), (0.040, -0.291, 0.224), 0.0022, T_STEEL, 0.0020, segs=8)

        # Stitched Cognac Saddle-Leather Neck Straps + Brass Grommets & D-Ring Buckles + Waist Strap!
        for s in (-1.0, 1.0):
            self.tube([
                (s * 0.172, -0.238, 0.466),
                (s * 0.182, -0.205, 0.510),
                (s * 0.165, -0.105, 0.542),
                (s * 0.145, 0.045, 0.548),
                (s * 0.115, 0.155, 0.515),
            ], 0.0125, T_LEATHER, segs=12)
            # Hammered-brass grommet ring & D-ring buckle where strap meets apron bib
            self.torus((s * 0.172, -0.244, 0.462), (0, -1, 0), 0.016, 0.0045, T_BRASS, segs=18, tube_segs=8)
            self.orb((s * 0.172, -0.247, 0.462), (0.008, 0.005, 0.008), T_BRASS, segs=12, rings_n=8)

        # Cognac leather waist cinch strap wrapping around lower torso (z = 0.095)
        waist_pts = []
        for j in range(33):
            a = -pi * 0.85 + (j / 32.0) * (pi * 1.70)
            waist_pts.append((0.365 * sin(a), -0.268 * cos(a) + 0.012, 0.088))
        self.tube(waist_pts, 0.011, T_LEATHER, segs=10)

        # Folded Cream-Linen & Rust-Bordered Kitchen Towel tucked into brass waist loop (x = +0.235)!
        self.torus((0.238, -0.212, 0.142), (0.45, -0.88, 0.0), 0.020, 0.0048, T_BRASS, segs=18, tube_segs=8)
        towel_rows = []
        for r in range(9):
            t = r / 8.0
            zh = 0.022 + t * 0.125
            # Natural hanging folded cloth drape tucked over the brass ring
            w = 0.044 + 0.012 * (1.0 - t)
            row = []
            for j in range(11):
                u = (j / 10.0) * 2.0 - 1.0
                px = 0.242 + u * w * 0.82
                py = -0.216 - 0.016 * (1.0 - t * 0.4) + 0.012 * u * 0.6 + 0.004 * sin(u * pi * 2.5)
                row.append((px, py, zh))
            towel_rows.append(row)
        self.curved_panel_front(towel_rows, 0.014, T_LINEN, smooth=True)
        # Rust-terracotta woven stripe band near bottom of hanging kitchen towel
        stripe_rows = [
            [(p[0], p[1] - 0.003, 0.042) for p in towel_rows[1]],
            [(p[0], p[1] - 0.003, 0.056) for p in towel_rows[2]],
        ]
        self.curved_panel_front(stripe_rows, 0.004, T_APRON, smooth=True)

    # =========================================================================
    # 2. ORGANIC JADE-SAGE HEAD, EXPRESSIVE FACE, GILL-FRILLS & PLEATED TOQUE
    # =========================================================================
    def build_head(self):
        # Head pivot at world (0, 0, 0.62) — sunday_actor.gd drives _head.position.y = 0.62 + bob!
        self.group("Head", pivot=(0.0, 0.0, 0.62), parent=None)

        # Parametric Sculpted Organic Alien Chef Head (world z = 0.60 .. 1.12, local z = -0.02 .. 0.50)
        # Warmer, rounder, friendlier pear-oval head matching rill.png with zero forehead-shelf step!
        n_rows = 56
        n_segs = 72
        head_rows = []
        for r in range(n_rows + 1):
            t = r / float(n_rows)
            z = 0.60 + t * 0.515  # world Z: 0.60 -> 1.115 (tucks smoothly inside toque band at z=1.062!)
            lz = z - 0.62         # head-local Z: -0.02 -> 0.495

            if lz < 0.070:
                # Short natural neck tucking cleanly into plum collar, flaring rapidly into rounded chin/jaw!
                u = (lz + 0.02) / 0.090
                s = _smoothstep(0.0, 1.0, u)
                rx = 0.128 * (1.0 - s) + 0.168 * s
                ry = 0.125 * (1.0 - s) + 0.174 * s
            elif lz < 0.425:
                # Full, warm, rounded smiling cheeks -> broad expressive temple/brow (matches rill.png!)
                u = (lz - 0.070) / 0.355
                rx = 0.168 + 0.080 * sin(u * pi * 0.72) ** 0.78
                ry = 0.174 + 0.062 * sin(u * pi * 0.76) ** 0.80
            else:
                # Smoothly meet toque headband radius (~0.236) with ZERO sharp horizontal step!
                u = (lz - 0.425) / 0.070
                s = _smoothstep(0.0, 1.0, u)
                rx = 0.244 * (1.0 - s * 0.08)
                ry = 0.230 * (1.0 - s * 0.09)

            row = []
            for j in range(n_segs):
                a = tau * j / n_segs
                ca, sa = cos(a), sin(a)
                px = rx * ca
                py = ry * sa

                if sa < 0.25:
                    front_w = _smoothstep(0.25, -0.35, sa)
                    # 1. Deeply recessed orbital eye sockets centered at (x = ±0.125, lz = 0.34)
                    for side in (-1.0, 1.0):
                        ex = side * 0.125
                        ez = 0.340
                        d_eye = sqrt(((px - ex) / 0.072) ** 2 + ((lz - ez) / 0.064) ** 2)
                        socket = exp(-0.5 * (d_eye / 0.88) ** 2) * front_w
                        py += 0.064 * socket

                        # 2. Expressive arched organic brow ridge above each eye socket (warm gentle lift!)
                        brow_z = 0.412 + 0.012 * (1.0 - abs(px - ex) / 0.09) - 0.010 * ((abs(px) - 0.125) / 0.08)
                        brow = _gauss(px, side * 0.120, 0.060) * _gauss(lz, brow_z, 0.025) * front_w
                        py -= 0.024 * brow

                        # 3. Full warm smiling cheek-apples beneath eyes (Duchenne smile fullness!)
                        cheek = _gauss(px, side * 0.136, 0.060) * _gauss(lz, 0.235, 0.048) * front_w
                        py -= 0.022 * cheek
                        px += side * 0.010 * cheek

                    # 4. Signature broad friendly amphibious nose mound & sculpted snout-tip (matching rill.png!)
                    nose_tip = _gauss(px, 0.0, 0.044) * _gauss(lz, 0.258, 0.028) * front_w
                    nose_bridge = _gauss(px, 0.0, 0.026) * _gauss(lz, 0.315, 0.040) * front_w
                    py -= (0.048 * nose_tip + 0.015 * nose_bridge)

                    # Carve two clear sculpted nostrils on the broad amphibious nose front!
                    for side in (-1.0, 1.0):
                        nostril = _gauss(px, side * 0.022, 0.010) * _gauss(lz, 0.252, 0.009) * front_w
                        py += 0.018 * nostril

                    # 5. Gentle philtrum & mouth recess around (0, lz = 0.160)
                    mouth_rec = _gauss(px, 0.0, 0.072) * _gauss(lz, 0.160, 0.020) * front_w
                    py += 0.014 * mouth_rec

                    # 6. Soft rounded friendly chin mound below mouth (lz = 0.105)
                    chin = _gauss(px, 0.0, 0.060) * _gauss(lz, 0.108, 0.030) * front_w
                    py -= 0.016 * chin

                if sa > 0.2:
                    py += 0.012 * _smoothstep(0.2, 0.9, sa) * _gauss(lz, 0.30, 0.14)

                row.append((px, py, z))
            head_rows.append(row)
        self.rings(head_rows, T_SKIN_FACE, smooth=True, cap_bottom=True, cap_top=True)

        # Clearly readable sculpted amphibious nostrils (organic dark-plum recessed pores + soft skin alae!)
        for side in (-1.0, 1.0):
            # Soft rounded nostril wing arch above each nostril
            self.orb((side * 0.026, -0.246, 0.878), (0.016, 0.012, 0.011), T_SKIN_FACE, segs=16, rings_n=10)
            # Crisp dark recessed nostril opening clearly visible from front & 3/4 views!
            self.orb((side * 0.023, -0.254, 0.872), (0.0095, 0.0055, 0.0072), T_LIPS, segs=14, rings_n=8, rot_euler=(0.0, side * 0.22, -side * 0.18))

        # Sculpted Warm Hooded Organic Upper & Lower Eyelids around Eye0/Eye1!
        # Gently hooded upper lid + warm smiling lower lid cushion -> eliminates startled stare!
        for side in (-1.0, 1.0):
            ex, ey, ez = side * 0.125, -0.175, 0.960
            up_pts, up_rads = [], []
            lo_pts, lo_rads = [], []
            rim_up_pts, rim_lo_pts = [], []
            for k in range(17):
                u = (k / 16.0) * 2.0 - 1.0  # -1 inner -> +1 outer
                ang = u * 1.16
                lx = ex + side * (0.072 * sin(ang))
                ly = ey - 0.047 * cos(ang * 0.90)
                # Gently lowered warm upper lid hood (hugs top ~16% of iris for affectionate, relaxed gaze!)
                lz_up = ez + 0.039 * cos(ang * 0.92) + 0.004 * (1.0 - u * u) - 0.003 * u
                # Gently raised smiling lower lid cushion!
                lz_lo = ez - 0.044 * cos(ang * 0.92) - 0.002 * (1.0 - u * u)
                up_pts.append((lx, ly - 0.005, lz_up + 0.008))
                up_rads.append((0.0155 * (0.55 + 0.45 * cos(ang * 0.85)), 0.0135 * (0.55 + 0.45 * cos(ang * 0.85))))
                lo_pts.append((lx, ly - 0.003, lz_lo - 0.006))
                lo_rads.append((0.0125 * (0.55 + 0.45 * cos(ang * 0.85)), 0.0110 * (0.55 + 0.45 * cos(ang * 0.85))))
                # Subtle organic dark slate-plum orbital rim lash crease (refined, not thick pipe!)
                rim_up_pts.append((lx, ly - 0.007, lz_up - 0.003))
                rim_lo_pts.append((lx, ly - 0.005, lz_lo + 0.002))
            self.tube(up_pts, up_rads, T_SKIN_FACE, segs=14)
            self.tube(lo_pts, lo_rads, T_SKIN_FACE, segs=14)
            self.tube(rim_up_pts, 0.0044, T_LIPS, segs=10)
            self.tube(rim_lo_pts, 0.0036, T_LIPS, segs=10)

            # Soft expressive arched brow fold above hooded upper lid
            brow_pts = [
                (side * 0.046, -0.222, 1.026),
                (side * 0.098, -0.228, 1.038),
                (side * 0.156, -0.208, 1.028),
                (side * 0.202, -0.162, 1.006),
            ]
            self.tube(brow_pts, [0.0085, 0.0105, 0.0095, 0.0065], T_SKIN_FACE, segs=12)

            # Delicate biological cheek freckle-dots arching under each eye (just like rill.png!)
            for f_i in range(7):
                ft = f_i / 6.0
                fx = side * (0.068 + ft * 0.090)
                fy = -0.228 + 0.036 * ft * ft
                fz = 0.880 + 0.014 * sin(ft * pi * 0.8)
                self.orb((fx, fy, fz), (0.0030, 0.0020, 0.0028), T_BRASS, segs=10, rings_n=6)

            # 4 Pairs of Sculpted Organic Ribbed Lateral Cheek Gill-Frills (smoothly integrated into fuller cheeks!)
            self.tube([
                (side * 0.232, -0.020, 0.870),
                (side * 0.242, -0.012, 0.925),
                (side * 0.244, -0.010, 0.980),
                (side * 0.238, -0.016, 1.030),
            ], [0.013, 0.016, 0.016, 0.013], T_SKIN_LIMB, segs=12)

            for g_i in range(4):
                gz = 0.882 + g_i * 0.044
                reach = 0.052 + 0.008 * sin((g_i / 3.0) * pi)
                g_pts = [
                    (side * 0.228, -0.016, gz),
                    (side * (0.228 + reach * 0.55), 0.002, gz + 0.004),
                    (side * (0.228 + reach * 0.95), 0.024, gz + 0.007),
                    (side * (0.228 + reach * 1.10), 0.036, gz + 0.005),
                ]
                g_rads = [
                    (0.014, 0.012),
                    (0.015, 0.012),
                    (0.010, 0.0085),
                    (0.0045, 0.004),
                ]
                self.tube(g_pts, g_rads, T_SKIN_LIMB, segs=14)
                self.tube([
                    (side * 0.236, -0.010, gz - 0.011),
                    (side * (0.236 + reach * 0.42), 0.008, gz - 0.008),
                ], 0.0040, T_COLLAR, segs=8)

        # =====================================================================
        # REAL WOVEN, SOFTLY PLEATED CREAM-LINEN CHEF'S TOQUE (world z = 1.058 .. 1.30)
        # =====================================================================
        # 1. Fitted woven cream-linen toque headband sitting snugly on Rill's brow (ZERO shelf gap!)
        self.lathe([
            (1.056, 0.238, 0.226, 0.002),
            (1.092, 0.242, 0.230, 0.001),
            (1.132, 0.246, 0.234, 0.000),
            (1.164, 0.254, 0.240, -0.002),
        ], T_LINEN, segs=56)

        # 2. Stitched rust-terracotta woven canvas toque ribbon band (z = 1.062 .. 1.108)
        self.lathe([
            (1.060, 0.246, 0.234, 0.002),
            (1.076, 0.252, 0.240, 0.001),
            (1.094, 0.252, 0.240, 0.001),
            (1.110, 0.247, 0.235, 0.001),
        ], T_APRON, segs=56)
        self.torus((0.0, 0.002, 1.066), (0, 0, 1), 0.246, 0.0042, T_BRASS, segs=56, tube_segs=8)
        self.torus((0.0, 0.002, 1.105), (0, 0, 1), 0.247, 0.0042, T_BRASS, segs=56, tube_segs=8)
        self.box((0.166, -0.186, 1.086), (0.022, 0.008, 0.017), T_BRASS, bevel=0.003, rot_euler=(0.0, 0.0, -0.72))
        self.orb((0.171, -0.192, 1.086), (0.006, 0.005, 0.006), T_COPPER, segs=12, rings_n=8)

        # 3. Softly Pleated Billowing Cream-Linen Toque Crown (z = 1.154 .. 1.300)
        toque_rows = []
        toque_prof = [
            (1.154, 0.246, 0.234, 0.000, 0.016),
            (1.186, 0.284, 0.268, -0.004, 0.050),
            (1.224, 0.300, 0.282, -0.006, 0.064),
            (1.258, 0.282, 0.266, -0.003, 0.052),
            (1.284, 0.230, 0.218, 0.002, 0.030),
            (1.296, 0.128, 0.122, 0.004, 0.014),
            (1.300, 0.028, 0.028, 0.004, 0.004),
        ]
        n_tseg = 80
        for z, rx, ry, dy, fl_amp in toque_prof:
            row = []
            for j in range(n_tseg):
                a = tau * j / n_tseg
                pleat = 1.0 + fl_amp * (0.78 * cos(20.0 * a) + 0.22 * sin(10.0 * a + 0.6))
                slouch_z = 0.009 * cos(a - 0.7) * max(0.0, (z - 1.155) / 0.145)
                row.append((rx * pleat * cos(a), dy + ry * pleat * sin(a), min(1.300, z + slouch_z)))
            toque_rows.append(row)
        self.rings(toque_rows, T_LINEN, smooth=True, cap_bottom=True, cap_top=True)

    # =========================================================================
    # 3. LIFELIKE AMBER-GOLD IRIDESCENT EYES (Eye0, Eye1 — children of Head!)
    # =========================================================================
    def build_eyes(self):
        # Exact pivots relative to Head (0, 0, 0.62):
        # Eye0: world (+0.125, -0.175, 0.96) -> local (+0.125, -0.175, 0.34)
        # Eye1: world (-0.125, -0.175, 0.96) -> local (-0.125, -0.175, 0.34)
        for idx, side in ((0, 1.0), (1, -1.0)):
            world_c = (side * 0.125, -0.175, 0.960)
            self.group(f"Eye{idx}", pivot=world_c, parent="Head")

            # Build high-resolution organic eyeball with planar front-hemisphere UV mapping to T_EYE_IRIS!
            rx, ry, rz = 0.066, 0.056, 0.061
            segs, rings_n = 36, 22
            # Subtle natural outward gaze cant (7 deg) so eyes sit harmoniously in Rill's broad orbits
            yaw = side * 0.11
            cyaw, syaw = cos(yaw), sin(yaw)

            verts = []
            for r in range(rings_n + 1):
                phi = -pi * 0.5 + pi * r / float(rings_n)
                cp, sp = cos(phi), sin(phi)
                rad_s = max(cp, 0.008)
                for j in range(segs):
                    th = tau * j / segs
                    lx = rx * rad_s * cos(th)
                    ly = ry * rad_s * sin(th)
                    lz = rz * sp
                    # Rotate slightly around Z
                    wx = world_c[0] + (lx * cyaw - ly * syaw)
                    wy = world_c[1] + (lx * syaw + ly * cyaw)
                    wz = world_c[2] + lz
                    verts.append((wx, wy, wz))

            faces, uvs = [], []
            for r in range(rings_n):
                for j in range(segs):
                    jn = (j + 1) % segs
                    a = r * segs + j
                    b = r * segs + jn
                    c = (r + 1) * segs + jn
                    d = (r + 1) * segs + j
                    faces.append((a, b, c, d))
                    for vi in (a, b, c, d):
                        vx, vy, vz = verts[vi]
                        # Back-rotate to eye-local for crisp planar front iris UV projection!
                        dx = vx - world_c[0]
                        dy = vy - world_c[1]
                        dz = vz - world_c[2]
                        elx = dx * cyaw + dy * syaw
                        ely = -dx * syaw + dy * cyaw
                        if ely < 0.015:
                            # Front hemisphere: map cleanly so expansive warm amber-gold iris fills the orbit!
                            u = 0.5 + (elx / (rx * 1.16))
                            v = 0.5 + (dz / (rz * 1.16))
                            uvs.append((max(0.02, min(0.98, u)), max(0.02, min(0.98, v))))
                        else:
                            uvs.append((0.04, 0.04))
            self._add(verts, faces, uvs, T_EYE_IRIS, smooth=True, recalc=True)

    # =========================================================================
    # 4. SCULPTED EXPRESSIVE WARM DARK-PLUM LIPS & MOUTH (child of Head!)
    # =========================================================================
    def build_mouth(self):
        # Exact pivot: world (0.0, -0.200, 0.780) -> local to Head (0.0, -0.200, 0.160)
        mc = (0.0, -0.200, 0.780)
        self.group("Mouth", pivot=mc, parent="Head")

        # Recessed dark mouth interior backing (visible when mouth.scale.y opens during speech!)
        self.orb((0.0, -0.208, 0.780), (0.056, 0.012, 0.011), T_COLLAR, segs=20, rings_n=10)

        # Warm, wider, gentle alien chef's smile (refined organic muted-plum lip line — zero lipstick look!)
        up_pts, up_rads = [], []
        lo_pts, lo_rads = [], []
        for k in range(19):
            u = (k / 18.0) * 2.0 - 1.0
            x = 0.068 * u
            # Hug the fuller curved lower face contour cleanly (-0.220 center)
            y = -0.220 + 0.022 * (u * u)
            smile = 0.0115 * (u * u) + 0.0014 * u
            bow = -0.0015 * _gauss(u, 0.0, 0.24) + 0.0018 * _gauss(abs(u), 0.30, 0.20)
            taper = max(0.28, cos(u * pi * 0.46))
            up_pts.append((x, y, 0.7832 + smile + bow))
            up_rads.append((0.0052 * taper, 0.0046 * taper))
            lo_pts.append((x, y + 0.001, 0.7768 + smile * 0.88 - 0.0018 * (1.0 - u * u)))
            lo_rads.append((0.0058 * taper, 0.0050 * taper))
        self.tube(up_pts, up_rads, T_LIPS, segs=14)
        self.tube(lo_pts, lo_rads, T_LIPS, segs=14)

    # =========================================================================
    # 5. SIX SCULPTED MUSCULAR ARMS, ROLLED SLEEVES, BANGLES, 4-FINGERED HANDS & SPOONS
    # =========================================================================
    def _build_hand_and_utensil(self, hand_c, side: float, tier: int):
        """Sculpt an anatomical 4-fingered alien chef hand gripping a realistic working galley utensil."""
        hx, hy, hz = hand_c

        # 1. Anatomical palm & heel of hand (matte-satin jade-sage dermis)
        self.orb((hx, hy, hz), (0.032, 0.026, 0.038), T_SKIN_LIMB, segs=20, rings_n=12, rot_euler=(0.12, side * 0.14, 0.0))
        # Subtle wrist transition bulge
        self.orb((hx, hy + 0.004, hz - 0.030), (0.027, 0.024, 0.020), T_SKIN_LIMB, segs=18, rings_n=10)

        # Utensil shaft center sits cleanly inside the curled grip (slightly forward -Y and inward)
        ux = hx - side * 0.008
        uy = hy - 0.018

        # 2. Three Articulated Curled Fingers (index, middle, ring — each with 3 organic phalange joints!)
        for f_i, fz_off in enumerate((0.022, 0.002, -0.018)):
            f_len = 1.0 - 0.06 * abs(f_i - 1)
            fz = hz + fz_off
            # Knuckle -> proximal -> middle -> curled fingertip wrapping around front of utensil shaft!
            f_pts = [
                (hx + side * 0.024, hy + 0.004, fz),
                (hx + side * 0.028 * f_len, hy - 0.014, fz + 0.002),
                (ux + side * 0.016, uy - 0.014, fz + 0.002),
                (ux - side * 0.012, uy - 0.012, fz - 0.001),
                (ux - side * 0.020, uy + 0.002, fz - 0.003),
            ]
            f_rads = [0.0095, 0.0092, 0.0084, 0.0076, 0.0064]
            self.tube(f_pts, f_rads, T_SKIN_LIMB, segs=12)
            # Subtle organic dark-plum fingernail cap on fingertip
            self.orb((ux - side * 0.019, uy - 0.002, fz - 0.002), (0.0042, 0.0045, 0.0048), T_LIPS, segs=10, rings_n=6)

        # 3. Articulated Opposable Thumb wrapping from inner palm across front of shaft!
        t_pts = [
            (hx - side * 0.022, hy + 0.004, hz - 0.012),
            (hx - side * 0.030, hy - 0.012, hz + 0.008),
            (ux - side * 0.014, uy - 0.018, hz + 0.024),
            (ux + side * 0.008, uy - 0.016, hz + 0.028),
        ]
        self.tube(t_pts, [0.0115, 0.0102, 0.0090, 0.0075], T_SKIN_LIMB, segs=12)
        self.orb((ux + side * 0.009, uy - 0.017, hz + 0.029), (0.0048, 0.0048, 0.0052), T_LIPS, segs=10, rings_n=6)

        # 4. Working Galley Utensil (3 distinct culinary types across the 3 tiers, gleaming metal!)
        shaft_bot = hz - 0.072
        shaft_top = hz + 0.225
        # Subtle outward flare angle (3 deg) echoing Rill's proud celebratory spoon fan!
        dx_top = side * 0.012

        if tier == 2:
            # OUTER TOP TIER: Long-handled Hammered Stainless-Steel Galley Basting Spoon
            self.cylinder((ux, uy, shaft_bot), (ux + dx_top, uy, shaft_top), 0.0068, T_STEEL, 0.0052, segs=14)
            # Brass hanging-eye pommel at bottom handle & decorative grip ferrule
            self.torus((ux, uy, shaft_bot - 0.008), (0, -1, 0), 0.011, 0.0032, T_BRASS, segs=16, tube_segs=8)
            self.torus((ux + dx_top * 0.35, uy, hz + 0.045), (0, 0, 1), 0.0085, 0.0035, T_BRASS, segs=16, tube_segs=8)
            # Forged concave oval stainless-steel spoon bowl (facing slightly forward/inward!)
            bx, by, bz = ux + dx_top * 1.18, uy, shaft_top + 0.056
            bowl_rows = []
            for r in range(11):
                u = (r / 10.0) * 2.0 - 1.0  # -1 bottom .. +1 tip
                half_w = 0.036 * sqrt(max(0.02, 1.0 - u * u)) * (1.0 - 0.14 * max(0.0, u))
                pz = bz + u * 0.062
                row = []
                for j in range(13):
                    s_u = (j / 12.0) * 2.0 - 1.0
                    px = bx + s_u * half_w
                    # Concave spoon scoop curving back (+Y) in the center
                    depth = 0.018 * (1.0 - s_u * s_u) * (1.0 - u * u)
                    py = by + depth
                    row.append((px, py, pz))
                bowl_rows.append(row)
            self.curved_panel_front(bowl_rows, 0.0045, T_STEEL, smooth=True)
            # Smooth spoon neck fillet linking shaft to bowl base
            self.cylinder((ux + dx_top, uy, shaft_top - 0.012), (bx, by + 0.004, bz - 0.054), 0.006, T_STEEL, 0.011, segs=12)

        elif tier == 1:
            # MIDDLE TIER: Burnished Hammered Copper Tasting Ladle with Pouring Lip & Brass Rivet!
            self.cylinder((ux, uy, shaft_bot), (ux + dx_top, uy, shaft_top - 0.005), 0.0065, T_STEEL, 0.0054, segs=14)
            # Riveted brass collar joining steel handle to hammered copper ladle cup
            self.cylinder((ux + dx_top * 0.92, uy, shaft_top - 0.022), (ux + dx_top * 1.05, uy, shaft_top + 0.014), 0.0095, T_BRASS, 0.011, segs=16)
            self.torus((ux, uy, shaft_bot - 0.008), (0, -1, 0), 0.010, 0.0032, T_COPPER, segs=16, tube_segs=8)
            # Deep sculpted hemispherical copper ladle bowl (open side facing front-up!)
            lx, ly, lz = ux + dx_top * 1.15, uy - 0.004, shaft_top + 0.046
            # Thick-walled cupped copper ladle built as sculpted double-surface dome
            ladle_rows = []
            for r in range(11):
                u = (r / 10.0) * 2.0 - 1.0
                hw = 0.040 * sqrt(max(0.02, 1.0 - u * u))
                pz = lz + u * 0.046
                row = []
                for j in range(13):
                    su = (j / 12.0) * 2.0 - 1.0
                    px = lx + su * hw
                    cup = 0.028 * max(0.0, 1.0 - su * su - 0.65 * u * u)
                    row.append((px, ly + cup, pz))
                ladle_rows.append(row)
            self.curved_panel_front(ladle_rows, 0.0052, T_COPPER, smooth=True)
            # Rolled brass ladle rim ring
            self.torus((lx, ly - 0.001, lz), (0, -1, 0), 0.039, 0.0038, T_BRASS, segs=26, tube_segs=8)

        else:
            # INNER LOWER TIER: Hammered Stainless-Steel Slotted Chef Skimming Spoon + Copper Ferrule!
            self.cylinder((ux, uy, shaft_bot), (ux + dx_top, uy, shaft_top - 0.010), 0.0064, T_STEEL, 0.0052, segs=14)
            self.torus((ux, uy, shaft_bot - 0.007), (0, -1, 0), 0.010, 0.0030, T_BRASS, segs=16, tube_segs=8)
            self.cylinder((ux + dx_top * 0.45, uy, hz + 0.048), (ux + dx_top * 0.55, uy, hz + 0.078), 0.0082, T_COPPER, 0.0078, segs=14)
            sx, sy, sz = ux + dx_top * 1.15, uy, shaft_top + 0.044
            # Broad oval skimming spoon head with recessed dark slot bars
            skim_rows = []
            for r in range(11):
                u = (r / 10.0) * 2.0 - 1.0
                hw = 0.038 * sqrt(max(0.02, 1.0 - u * u))
                pz = sz + u * 0.056
                row = []
                for j in range(13):
                    su = (j / 12.0) * 2.0 - 1.0
                    px = sx + su * hw
                    depth = 0.014 * (1.0 - su * su) * (1.0 - u * u)
                    row.append((px, sy + depth, pz))
                skim_rows.append(row)
            self.curved_panel_front(skim_rows, 0.0044, T_STEEL, smooth=True)
            # 3 dark slotted skimmer grooves across bowl face (clearly readable as a chef's slotted spoon!)
            for k in (-1, 0, 1):
                self.cylinder(
                    (sx + k * 0.013, sy + 0.008, sz - 0.028),
                    (sx + k * 0.013, sy + 0.008, sz + 0.028),
                    0.0032, T_COLLAR, 0.0032, segs=8,
                )
            self.cylinder((ux + dx_top, uy, shaft_top - 0.016), (sx, sy + 0.003, sz - 0.048), 0.0058, T_STEEL, 0.010, segs=12)

    def build_arms(self):
        # Exact pivots specified by contract:
        #   side = 1 if i % 2 == 0 else -1
        #   pivot = (side * 0.40, 0.08, 0.22 + (i // 2) * 0.094)
        # Keep overall silhouette cleanly within |x| <= 0.85!
        tier_specs = {
            # tier: (elbow_xyz_pos_x, wrist_xyz_pos_x, hand_xyz_pos_x)
            # Tier 0 (bottom shoulder z=0.220) -> INNERMOST foreground hand & slotted spoon
            0: ((0.500, -0.090, 0.260), (0.505, -0.205, 0.455), (0.500, -0.215, 0.515)),
            # Tier 1 (middle shoulder z=0.314) -> MIDDLE hand & copper ladle
            1: ((0.570, -0.035, 0.375), (0.610, -0.140, 0.585), (0.610, -0.150, 0.648)),
            # Tier 2 (top shoulder    z=0.408) -> OUTERMOST high hand & basting spoon
            2: ((0.640, 0.015, 0.490), (0.725, -0.080, 0.715), (0.732, -0.090, 0.778)),
        }

        for i in range(6):
            side = 1.0 if i % 2 == 0 else -1.0
            tier = i // 2
            pivot = (side * 0.40, 0.08, 0.22 + tier * 0.094)
            self.group(f"Arm{i}", pivot=pivot, parent=None)

            e_raw, w_raw, h_raw = tier_specs[tier]
            sh = Vector(pivot)
            el = Vector((side * e_raw[0], e_raw[1], e_raw[2]))
            wr = Vector((side * w_raw[0], w_raw[1], w_raw[2]))
            ha = Vector((side * h_raw[0], h_raw[1], h_raw[2]))

            # 1. Tailored Cream-Linen Upper Sleeve emerging from shoulder gusset -> Rolled-Up Chef Cuff!
            sl_mid = sh.lerp(el, 0.38)
            sl_end = sh.lerp(el, 0.68)
            sl_dir = (sl_end - sh).normalized()
            self.tube([
                tuple(sh - sl_dir * 0.025),
                tuple(sh),
                tuple(sl_mid),
                tuple(sl_end),
            ], [0.052, 0.054, 0.052, 0.049], T_LINEN, segs=22)
            # Double-folded rolled cream-linen sleeve cuff + dark-plum inner lining peek!
            self.torus(tuple(sl_end), tuple(sl_dir), 0.048, 0.0115, T_LINEN, segs=24, tube_segs=10)
            self.torus(tuple(sl_end - sl_dir * 0.014), tuple(sl_dir), 0.050, 0.0085, T_LINEN, segs=24, tube_segs=10)
            self.torus(tuple(sl_end + sl_dir * 0.008), tuple(sl_dir), 0.044, 0.0045, T_COLLAR, segs=22, tube_segs=8)

            # 2. Sculpted Muscular Organic Jade-Sage Arm (upper arm -> elbow -> tapered forearm -> wrist!)
            arm_pts = [
                tuple(sh.lerp(el, 0.56)),
                tuple(sh.lerp(el, 0.84)),
                tuple(el),
                tuple(el.lerp(wr, 0.25) + Vector((side * 0.012, -0.008, -0.006))),
                tuple(el.lerp(wr, 0.55) + Vector((side * 0.008, -0.005, 0.0))),
                tuple(el.lerp(wr, 0.82)),
                tuple(wr),
                tuple(wr.lerp(ha, 0.65)),
            ]
            # Natural muscular anatomy: fuller bicep/brachioradialis tapering to graceful wrist!
            arm_rads = [0.040, 0.038, 0.036, 0.039, 0.036, 0.031, 0.028, 0.026]
            self.tube(arm_pts, arm_rads, T_SKIN_LIMB, segs=22)

            # 3. Triple Hammered-Brass Wrist Bangles (iconic Rill detail, slightly organically canted!)
            w_dir = (ha - wr).normalized()
            for b_i, b_off in enumerate((-0.026, -0.009, 0.008)):
                bc = wr + w_dir * b_off
                # Subtle organic tilt per bangle so they look like real forged bracelets, not CAD stacks!
                tilt = Vector((side * 0.08 * (b_i - 1), 0.06 * ((b_i % 2) * 2 - 1), 0.0))
                bn = (w_dir + tilt).normalized()
                self.torus(tuple(bc), tuple(bn), 0.0335 - b_i * 0.0008, 0.0058, T_BRASS, segs=26, tube_segs=10)

            # 4. Sculpted Articulated 4-Fingered Alien Chef Hand + Working Galley Spoon/Ladle!
            self._build_hand_and_utensil(tuple(ha), side, tier)

    # =========================================================================
    # BLENDER MESH ASSEMBLY & GLB + BLEND EXPORT
    # =========================================================================
    def save(self):
        mats = make_rill_materials()
        created = {}
        total_tris = 0

        # Ensure parent nodes (Body, Head, Arm0..Arm5) are created before children (Eye0, Eye1, Mouth)
        order = ["Body", "Head", "Eye0", "Eye1", "Mouth", "Arm0", "Arm1", "Arm2", "Arm3", "Arm4", "Arm5"]
        for group_name in order:
            parts = self.groups[group_name]
            vertices, faces, uv_coords, mat_idx, smooth_flags = [], [], [], [], []
            for pts, polys, coords, tile, soft, do_recalc in parts:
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
                    mi = _tile_mat_index(tile)
                    tx, ty = tile % 4, tile // 4
                    for f in bm.faces:
                        faces.append(tuple(start + loop.vert.index for loop in f.loops))
                        for loop in f.loops:
                            u, v = loop[uv_layer].uv
                            uv_coords.append(((tx + 0.025 + 0.95 * u) / 4.0, (ty + 0.025 + 0.95 * v) / 3.0))
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(f.loops) - 2)
                    bm.free()
                else:
                    start = len(vertices)
                    vertices.extend(pts)
                    mi = _tile_mat_index(tile)
                    tx, ty = tile % 4, tile // 4
                    for poly in polys:
                        faces.append(tuple(start + k for k in poly))
                        mat_idx.append(mi)
                        smooth_flags.append(soft)
                        total_tris += max(1, len(poly) - 2)
                    for u, v in coords:
                        uv_coords.append(((tx + 0.025 + 0.95 * u) / 4.0, (ty + 0.025 + 0.95 * v) / 3.0))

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
            obj["credit"] = "Atelier Solaris — Elena Vance (Team 1A)"
            bpy.context.collection.objects.link(obj)
            parent_name = self.parents[group_name]
            piv = self.pivots[group_name]
            if parent_name is not None:
                obj.parent = created[parent_name]
                parent_piv = self.pivots[parent_name]
                obj.location = (piv.x - parent_piv.x, piv.y - parent_piv.y, piv.z - parent_piv.z)
            else:
                obj.location = (piv.x, piv.y, piv.z)
            created[group_name] = obj

        # Print exact world bounding box check so we verify |x| <= 0.85 and Z = 0.0..1.30!
        bpy.context.view_layer.update()
        min_x = min_y = min_z = 1e9
        max_x = max_y = max_z = -1e9
        for name, obj in created.items():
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
        )
        if res != {"FINISHED"}:
            raise RuntimeError("glTF export failed for rill")
        print(
            f"RILL_BUILT tris={total_tris} "
            f"bbox_x=[{min_x:.3f},{max_x:.3f}] bbox_y=[{min_y:.3f},{max_y:.3f}] bbox_z=[{min_z:.3f},{max_z:.3f}]",
            flush=True,
        )


def build_rill():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    sculptor = RillSculptor()
    sculptor.build_body()
    sculptor.build_head()
    sculptor.build_eyes()
    sculptor.build_mouth()
    sculptor.build_arms()
    sculptor.save()


if __name__ == "__main__":
    build_rill()
