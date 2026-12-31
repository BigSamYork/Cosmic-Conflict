"""Blender 4.0.2 generator for the Three Glammed-Up Photorealistic Art-Deco / Sci-Fi
Hospitality Bar Robots in Cosmic Conflict.

Credit: Atelier Solaris — Marcus Korr (Team 1)

Produces three distinct luxury hospitality automatons:
  1. bar_bot_galley.glb  (Galley Chef Automaton — Job.GALLEY)
  2. bar_bot_bar.glb     (Bar Mixologist Automaton — Job.BAR)
  3. bar_bot_hatch.glb   (Dish-Hatch Steward Automaton — Job.HATCH)
plus archived .blend source files under exports/.

Coordinate Convention (matches cantina_attendant.gd + HumanoidCrew.pose_arm to the mm):
  Blender (bx, by, bz) exports via glTF Y-up as Godot (bx, bz, -by):
  - Pedestal, Torso, Head, Optics: Blender +Y = FRONT (Godot -Z -> World +Z facing player),
    Blender +Z = UP (Godot +Y), Blender +X = local +X.
  - Upper, Fore, Hand: Pivot (0,0,0), extends along Blender -Y (Godot +Z):
      Upper: y = 0 .. -0.30  (Godot z = 0 .. +0.30)
      Fore:  y = 0 .. -0.26  (Godot z = 0 .. +0.26)
      Hand:  y = 0 .. -0.097 (Godot z = 0 .. +0.097, suction pad facing +Z)
  - Piston: Pivot (0,0,0), extends along Blender +Z (Godot +Y): z = 0 .. +1.0.
"""
from collections import defaultdict
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "packages"))
import bmesh
import bpy
from mathutils import Matrix, Vector

# Tile indices in the 4x3 (2048x1536) PBR atlas from paint_bar_robots.py
T_ENAMEL = 0     # Primary glazed porcelain / obsidian lacquer / seafoam ceramic
T_CHROME = 1     # Brushed titanium / mirror-satin chrome
T_BRASS = 2      # Hammered brass / brushed rose-copper-gold
T_DARK = 3       # Dark fluted obsidian-bronze / gunmetal / bolted steel
T_GLOW1 = 4      # Primary luminous cyan / mint-emerald glow (Mat 1)
T_FABRIC = 5     # Cream linen / crimson velvet / riveted splash-apron
T_LEATHER = 6    # Stitched saddle leather / dark gasket trim
T_GLASS = 7      # Smoked optical lens glass (Mat 4)
T_GLOW2 = 8      # Secondary luminous warm amber glow (Mat 2)
T_CREST = 9      # Bespoke Art-Deco emblem / sunburst / pressure telemetry dial
T_KNURL = 10     # Diamond-knurled brass / copper rings
T_GLINT = 11     # White-hot optical catchlight glint (Mat 3)


def _tile_mat_index(tile: int) -> int:
    if tile == T_GLOW1:
        return 1
    if tile == T_GLOW2:
        return 2
    if tile == T_GLINT:
        return 3
    if tile == T_GLASS:
        return 4
    return 0


def _load_image(path: Path, label: str, linear: bool = False):
    if not path.is_file():
        raise FileNotFoundError(f"Missing PBR texture: {path}")
    im = bpy.data.images.load(str(path.resolve()))
    im.name = label
    if linear:
        im.colorspace_settings.name = "Non-Color"
    im.pack()
    return im


def make_robot_materials(bot_name: str):
    tex_dir = Path("textures")
    albedo_img = _load_image(tex_dir / f"{bot_name}_albedo.png", f"{bot_name}_albedo", linear=False)
    orm_img = _load_image(tex_dir / f"{bot_name}_orm.png", f"{bot_name}_orm", linear=True)
    normal_img = _load_image(tex_dir / f"{bot_name}_normal.png", f"{bot_name}_normal", linear=True)

    mats = []

    # Mat 0: Full 2K Albedo + Normal + ORM PBR Chassis
    m0 = bpy.data.materials.new(f"{bot_name}_PBR")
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
    nmap.inputs["Strength"].default_value = 0.85
    nt.links.new(tex_n.outputs[0], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bs.inputs["Normal"])
    mats.append(m0)

    # Mat 1: Primary Emissive Glow (Cyan / Mint-Emerald Optics & Suction Rings)
    m1 = bpy.data.materials.new(f"{bot_name}_GlowPrimary")
    m1.use_nodes = True
    nt1 = m1.node_tree
    bs1 = nt1.nodes.get("Principled BSDF")
    t1 = nt1.nodes.new("ShaderNodeTexImage")
    t1.image = albedo_img
    nt1.links.new(t1.outputs[0], bs1.inputs["Base Color"])
    nt1.links.new(t1.outputs[0], bs1.inputs["Emission Color"])
    bs1.inputs["Emission Strength"].default_value = 2.45
    bs1.inputs["Roughness"].default_value = 0.14
    bs1.inputs["Metallic"].default_value = 0.05
    mats.append(m1)

    # Mat 2: Warm Amber Emissive Glow (Cocktail Decanter / Culinary Pilot / Telemetry Dial)
    m2 = bpy.data.materials.new(f"{bot_name}_GlowAmber")
    m2.use_nodes = True
    nt2 = m2.node_tree
    bs2 = nt2.nodes.get("Principled BSDF")
    t2 = nt2.nodes.new("ShaderNodeTexImage")
    t2.image = albedo_img
    nt2.links.new(t2.outputs[0], bs2.inputs["Base Color"])
    nt2.links.new(t2.outputs[0], bs2.inputs["Emission Color"])
    bs2.inputs["Emission Strength"].default_value = 2.15
    bs2.inputs["Roughness"].default_value = 0.14
    bs2.inputs["Metallic"].default_value = 0.05
    mats.append(m2)

    # Mat 3: Crisp Pearl Specular Optical Catchlight
    m3 = bpy.data.materials.new(f"{bot_name}_Catchlight")
    m3.use_nodes = True
    nt3 = m3.node_tree
    bs3 = nt3.nodes.get("Principled BSDF")
    t3 = nt3.nodes.new("ShaderNodeTexImage")
    t3.image = albedo_img
    nt3.links.new(t3.outputs[0], bs3.inputs["Base Color"])
    nt3.links.new(t3.outputs[0], bs3.inputs["Emission Color"])
    bs3.inputs["Emission Strength"].default_value = 3.4
    bs3.inputs["Roughness"].default_value = 0.08
    mats.append(m3)

    # Mat 4: Smoked Gloss Optical Lens Glass
    m4 = bpy.data.materials.new(f"{bot_name}_LensGlass")
    m4.use_nodes = True
    nt4 = m4.node_tree
    bs4 = nt4.nodes.get("Principled BSDF")
    t4 = nt4.nodes.new("ShaderNodeTexImage")
    t4.image = albedo_img
    nt4.links.new(t4.outputs[0], bs4.inputs["Base Color"])
    bs4.inputs["Roughness"].default_value = 0.05
    bs4.inputs["Metallic"].default_value = 0.28
    if "Coat Weight" in bs4.inputs:
        bs4.inputs["Coat Weight"].default_value = 1.0
        bs4.inputs["Coat Roughness"].default_value = 0.03
    mats.append(m4)

    return mats


class ArtDecoBot:
    """High-resolution procedural hard-surface & Art-Deco sculptural builder."""

    def __init__(self, name: str):
        self.name = name
        self.groups = defaultdict(list)
        self.part = "Torso"

    def group(self, name: str):
        self.part = name

    def _add(self, verts, faces, uvs, tile, smooth=True, recalc=False):
        self.groups[self.part].append((verts, faces, uvs, tile, smooth, recalc))

    def rings(self, rows, tile, smooth=True, cap_bottom=True, cap_top=True, closed_u=True):
        """Loft a surface through rows of 3D points (outward normals assumed CCW when viewed from outside)."""
        m = len(rows) - 1
        n = len(rows[0])
        verts = [tuple(p) for row in rows for p in row]
        faces, uvs = [], []
        col_count = n if closed_u else (n - 1)
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            for j in range(col_count):
                jn = (j + 1) % n
                u0, u1 = j / float(col_count), (j + 1) / float(col_count)
                a, b = r * n + j, r * n + jn
                c, d = (r + 1) * n + jn, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
        if closed_u and cap_bottom:
            bot = list(reversed(range(n)))
            faces.append(tuple(bot))
            uvs.extend([(0.5 + 0.44 * cos(tau * j / n), 0.5 + 0.44 * sin(tau * j / n)) for j in bot])
        if closed_u and cap_top:
            top = list(range(m * n, (m + 1) * n))
            faces.append(tuple(top))
            uvs.extend([(0.5 + 0.44 * cos(tau * j / n), 0.5 + 0.44 * sin(tau * j / n)) for j in top])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def curved_panel(self, rows, thickness, tile, smooth=True):
        """Watertight thick curved garment/apron panel extruded inward along -Y (guaranteed outward normals!)."""
        m = len(rows) - 1
        n = len(rows[0])
        front = [tuple(p) for row in rows for p in row]
        back = [(p[0], p[1] - thickness, p[2]) for p in front]
        off = len(front)
        verts = front + back
        faces, uvs = [], []
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            for j in range(n - 1):
                u0, u1 = j / float(n - 1), (j + 1) / float(n - 1)
                a, b = r * n + j, r * n + j + 1
                c, d = (r + 1) * n + j + 1, (r + 1) * n + j
                faces.append((a, b, c, d))
                uvs.extend([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                faces.append((off + d, off + c, off + b, off + a))
                uvs.extend([(u0, v1), (u1, v1), (u1, v0), (u0, v0)])
        for j in range(n - 1):
            u0, u1 = j / float(n - 1), (j + 1) / float(n - 1)
            faces.append((j, off + j, off + j + 1, j + 1))
            uvs.extend([(u0, 0.0), (u0, 0.04), (u1, 0.04), (u1, 0.0)])
            t0, t1 = m * n + j, m * n + j + 1
            faces.append((t1, off + t1, off + t0, t0))
            uvs.extend([(u1, 0.96), (u1, 1.0), (u0, 1.0), (u0, 0.96)])
        for r in range(m):
            v0, v1 = r / float(m), (r + 1) / float(m)
            l0, l1 = r * n, (r + 1) * n
            faces.append((l1, off + l1, off + l0, l0))
            uvs.extend([(0.0, v1), (0.04, v1), (0.04, v0), (0.0, v0)])
            r0, r1 = r * n + (n - 1), (r + 1) * n + (n - 1)
            faces.append((r0, off + r0, off + r1, r1))
            uvs.extend([(0.96, v0), (1.0, v0), (1.0, v1), (0.96, v1)])
        self._add(verts, faces, uvs, tile, smooth, recalc=True)

    def lathe(self, profile, tile, segs=36, smooth=True, cx=0.0, cy=0.0, flute_n=0, flute_amp=0.0, sx=1.0, sy=1.0, cap_bottom=True, cap_top=True):
        """Revolved Art-Deco profile along +Z: profile = [(z, rx, ry[, dy]), ...]."""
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
                row.append((cx + rx * sx * fl * cos(a), cy + dy + ry * sy * fl * sin(a), z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def cylinder(self, p0, p1, r0, tile, r1=None, segs=28, smooth=True, cap_bottom=True, cap_top=True, flute_n=0, flute_amp=0.0):
        """Arbitrary-axis tapered cylinder / fluted rod from p0 to p1."""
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
                fl = 1.0 + flute_amp * cos(flute_n * ang) if flute_n > 0 else 1.0
                p = pt + (x_dir * cos(ang) + y_dir * sin(ang)) * (rr * fl)
                row.append((p.x, p.y, p.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=cap_bottom, cap_top=cap_top)

    def torus(self, center, normal, major_r, minor_r, tile, segs=36, tube_segs=14, smooth=True):
        """High-resolution torus ring around center with given normal axis."""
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

    def orb(self, center, radii, tile, segs=28, rings_n=16, rot_euler=(0.0, 0.0, 0.0), smooth=True):
        """Smooth ellipsoid with optional Euler rotation."""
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
            # tiny non-zero pole radius keeps clean quads
            rad_scale = max(cp, 0.008)
            row = []
            for j in range(segs):
                th = tau * j / segs
                v = rot @ Vector((rx * rad_scale * cos(th), ry * rad_scale * sin(th), rz * sp))
                row.append((cx + v.x, cy + v.y, cz + v.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True)

    def box(self, center, half_size, tile, bevel=0.006, rot_euler=(0.0, 0.0, 0.0), smooth=False):
        """Chamfered / beveled hard-surface Art-Deco plate or block."""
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
            idx = [v.index for v in f.verts]
            faces.append(tuple(idx))
            # Planar box-projected UVs in [0, 1]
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

    def tube(self, points, r0, tile, r1=None, segs=14, smooth=True):
        """Swept braided cable / brass conduit / curved trim rail along a polyline."""
        if r1 is None:
            r1 = r0
        pts = [Vector(p) for p in points]
        if len(pts) < 2:
            return
        rows = []
        n_pts = len(pts)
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
                x_dir = (prev_x - t * prev_x.dot(t))
                if x_dir.length < 1e-5:
                    ref = Vector((0, 0, 1)) if abs(t.z) < 0.92 else Vector((1, 0, 0))
                    x_dir = ref.cross(t)
                x_dir = x_dir.normalized()
            y_dir = t.cross(x_dir).normalized()
            prev_x = x_dir
            rr = r0 + (r1 - r0) * (i / float(n_pts - 1))
            row = []
            for j in range(segs):
                a = tau * j / segs
                p = pt + (x_dir * cos(a) + y_dir * sin(a)) * rr
                row.append((p.x, p.y, p.z))
            rows.append(row)
        self.rings(rows, tile, smooth=smooth, cap_bottom=True, cap_top=True)

    def disc_emblem(self, center, normal, radius, thickness, tile, segs=32):
        """Circular disc emblem with planar front UV mapping [0..1] (ideal for Tile 9 crests & dials!)."""
        c = Vector(center)
        nz = Vector(normal).normalized()
        ref = Vector((0, 0, 1)) if abs(nz.z) < 0.92 else Vector((0, 1, 0))
        # Ensure U is horizontal (+X) and V is vertical (+Z) when normal is +Y
        if abs(nz.y) > 0.85:
            nx = Vector((1, 0, 0))
            ny = Vector((0, 0, 1))
        else:
            nx = ref.cross(nz).normalized()
            ny = nz.cross(nx).normalized()
        p_back = c - nz * (thickness * 0.5)
        p_front = c + nz * (thickness * 0.5)
        verts = []
        for base in (p_back, p_front):
            for j in range(segs):
                a = tau * j / segs
                p = base + (nx * cos(a) + ny * sin(a)) * radius
                verts.append((p.x, p.y, p.z))
        faces, uvs = [], []
        for j in range(segs):
            jn = (j + 1) % segs
            faces.append((j, jn, segs + jn, segs + j))
            u0, u1 = j / float(segs), (j + 1) / float(segs)
            uvs.extend([(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])
        # Front cap (mapped cleanly 0..1)
        front_idx = tuple(range(segs, 2 * segs))
        faces.append(front_idx)
        for j in range(segs):
            a = tau * j / segs
            uvs.append((0.5 + 0.46 * cos(a), 0.5 + 0.46 * sin(a)))
        back_idx = tuple(reversed(range(segs)))
        faces.append(back_idx)
        for j in reversed(range(segs)):
            a = tau * j / segs
            uvs.append((0.5 + 0.46 * cos(a), 0.5 + 0.46 * sin(a)))
        self._add(verts, faces, uvs, tile, smooth=True, recalc=True)

    # =========================================================================
    # SHARED ART-DECO ARCHITECTURAL PEDESTAL, ARMS, AND PRECISION HANDS
    # =========================================================================
    def build_pedestal(self, variant: str):
        """Fluted counter-mounted Art-Deco pedestal: sits flush on deck Z=0.114 up to waist Z=1.155."""
        self.group("Pedestal")
        col_tile = T_DARK if variant != "hatch" else T_DARK
        trim_tile = T_BRASS
        metal_tile = T_CHROME if variant != "galley" else T_BRASS

        # Bolted anchor plinth (Z = 0.114 .. 0.22) — fits well behind counter rear edge (0.175m)
        self.lathe([
            (0.114, 0.154, 0.154),
            (0.138, 0.154, 0.154),
            (0.156, 0.136, 0.136),
            (0.195, 0.124, 0.124),
            (0.215, 0.112, 0.112),
        ], col_tile, segs=36)
        self.torus((0, 0, 0.145), (0, 0, 1), 0.146, 0.011, trim_tile, 36, 12)
        self.torus((0, 0, 0.205), (0, 0, 1), 0.118, 0.009, trim_tile, 36, 12)
        # 8 perimeter anchor hex bolts
        for k in range(8):
            a = tau * k / 8.0
            self.cylinder((0.142 * cos(a), 0.142 * sin(a), 0.136), (0.142 * cos(a), 0.142 * sin(a), 0.154), 0.009, trim_tile, segs=6, smooth=False)

        # Tall 12-flute Art-Deco column shaft (Z = 0.21 .. 0.94)
        self.lathe([
            (0.210, 0.106, 0.106),
            (0.320, 0.100, 0.100),
            (0.620, 0.096, 0.096),
            (0.880, 0.104, 0.104),
            (0.940, 0.114, 0.114),
        ], col_tile, segs=48, flute_n=12, flute_amp=0.055)
        # Vertical inlaid brass ribs around column
        for k in range(6):
            a = tau * k / 6.0
            self.cylinder((0.101 * cos(a), 0.101 * sin(a), 0.22), (0.103 * cos(a), 0.103 * sin(a), 0.93), 0.007, trim_tile, segs=8)
        for zh in (0.46, 0.72):
            self.torus((0, 0, zh), (0, 0, 1), 0.104, 0.011, trim_tile, 36, 12)

        # Prominent Counter-Line Art-Deco Bearing Turret (Z = 0.94 .. 1.155 — visible right above counter y=1.055!)
        self.lathe([
            (0.935, 0.116, 0.116),
            (0.960, 0.134, 0.134),
            (1.005, 0.134, 0.134),
            (1.028, 0.120, 0.120),
            (1.062, 0.126, 0.126),
            (1.095, 0.108, 0.108),
            (1.132, 0.092, 0.092),
            (1.158, 0.084, 0.084),
        ], col_tile, segs=40)
        self.torus((0, 0, 0.965), (0, 0, 1), 0.134, 0.012, trim_tile, 40, 14)
        self.torus((0, 0, 1.012), (0, 0, 1), 0.132, 0.010, T_KNURL, 40, 14)
        self.torus((0, 0, 1.068), (0, 0, 1), 0.126, 0.013, trim_tile, 40, 14)
        self.torus((0, 0, 1.116), (0, 0, 1), 0.102, 0.011, metal_tile, 36, 12)

        # Twin side hydraulic waist-stabilizer pistons + curved brass conduits
        for s in (-1.0, 1.0):
            self.cylinder((s * 0.126, -0.02, 0.96), (s * 0.104, -0.01, 1.12), 0.015, metal_tile, 0.012, segs=16)
            self.cylinder((s * 0.126, -0.02, 0.96), (s * 0.118, -0.016, 1.045), 0.021, trim_tile, 0.020, segs=16)
            self.tube([
                (s * 0.118, 0.045, 0.95),
                (s * 0.132, 0.068, 1.03),
                (s * 0.112, 0.055, 1.10),
                (s * 0.088, 0.032, 1.14),
            ], 0.007, T_LEATHER if variant == "galley" else trim_tile, segs=10)

    def build_arms_and_hands(self, variant: str):
        """Precision articulated Art-Deco service arms (Upper, Fore, Hand, Piston).
        Upper/Fore/Hand extend along Blender -Y (which exports to Godot +Z for HumanoidCrew.pose_arm!).
        Piston extends along Blender +Z (which exports to Godot +Y!).
        """
        shell_tile = T_ENAMEL if variant == "galley" else T_CHROME if variant == "bar" else T_CHROME
        accent_tile = T_ENAMEL if variant == "hatch" else T_BRASS
        joint_tile = T_BRASS if variant != "bar" else T_BRASS
        dark_tile = T_DARK

        # --- UPPER ARM (y = 0 .. -0.30) ---
        self.group("Upper")
        # Spherical brass shoulder gimbal ball at origin (0, 0, 0)
        self.orb((0, 0, 0), (0.062, 0.062, 0.062), joint_tile, segs=28, rings_n=16)
        self.torus((0, 0, 0), (0, 1, 0), 0.062, 0.007, dark_tile, 28, 10)
        self.torus((0, 0, 0), (1, 0, 0), 0.063, 0.006, T_KNURL, 28, 10)

        # Sculpted tapered upper-arm Art-Deco cowling (y = -0.045 .. -0.265)
        rows = []
        upper_prof = [
            (-0.042, 0.052, 0.052),
            (-0.072, 0.058, 0.059),
            (-0.145, 0.054, 0.056),
            (-0.225, 0.047, 0.049),
            (-0.258, 0.043, 0.044),
        ]
        for yy, rx, rz in upper_prof:
            row = []
            for j in range(28):
                a = tau * j / 28.0
                fl = 1.0 + 0.035 * cos(8 * a)
                row.append((rx * fl * cos(a), yy, rz * fl * sin(a)))
            rows.append(row)
        self.rings(rows, shell_tile, smooth=True, cap_bottom=True, cap_top=True)

        # Metallic shoulder & lower-bicep trim rings
        self.torus((0, -0.062, 0), (0, 1, 0), 0.058, 0.008, joint_tile, 28, 12)
        self.torus((0, -0.242, 0), (0, 1, 0), 0.046, 0.007, T_KNURL, 28, 12)
        # Elbow clevis yoke (y = -0.255 .. -0.302)
        self.cylinder((0, -0.245, 0), (0, -0.295, 0), 0.036, dark_tile, 0.032, segs=22)
        for sx in (-1.0, 1.0):
            self.box((sx * 0.036, -0.278, 0), (0.010, 0.028, 0.024), joint_tile, bevel=0.004)
            # Art-Deco dorsal fin rib along upper arm
            self.cylinder((sx * 0.052, -0.08, 0), (sx * 0.044, -0.23, 0), 0.006, accent_tile, 0.005, segs=10)

        # --- TELESCOPING HYDRAULIC PISTON (z = 0 .. +1.0 -> Godot +Y) ---
        self.group("Piston")
        self.cylinder((0, 0, 0.0), (0, 0, 1.0), 0.026, T_CHROME, 0.024, segs=22)
        for pz in (0.08, 0.34, 0.66, 0.92):
            self.torus((0, 0, pz), (0, 0, 1), 0.028, 0.005, T_KNURL, 22, 10)
        for sx in (-1.0, 1.0):
            self.cylinder((sx * 0.031, 0, 0.04), (sx * 0.031, 0, 0.96), 0.005, joint_tile, 0.005, segs=8)

        # --- FOREARM GAUNTLET (y = 0 .. -0.26) ---
        self.group("Fore")
        # Spherical brass elbow joint at origin (0, 0, 0)
        self.orb((0, 0, 0), (0.047, 0.047, 0.047), joint_tile, segs=26, rings_n=14)
        for sx in (-1.0, 1.0):
            self.cylinder((sx * 0.042, 0, 0), (sx * 0.054, 0, 0), 0.028, dark_tile, 0.024, segs=20)
            self.cylinder((sx * 0.053, 0, 0), (sx * 0.058, 0, 0), 0.017, T_KNURL, 0.015, segs=16)

        # Streamlined tapered Art-Deco forearm cowling (y = -0.028 .. -0.242)
        f_rows = []
        fore_prof = [
            (-0.026, 0.043, 0.043),
            (-0.068, 0.051, 0.053),
            (-0.135, 0.048, 0.050),
            (-0.205, 0.039, 0.041),
            (-0.238, 0.036, 0.037),
        ]
        for yy, rx, rz in fore_prof:
            row = []
            for j in range(28):
                a = tau * j / 28.0
                row.append((rx * cos(a), yy, rz * sin(a)))
            f_rows.append(row)
        self.rings(f_rows, shell_tile, smooth=True, cap_bottom=True, cap_top=True)

        # Forearm brass cuffs, accent collar & braided hydraulic flex-hose
        self.torus((0, -0.058, 0), (0, 1, 0), 0.051, 0.006, accent_tile, 28, 12)
        self.torus((0, -0.195, 0), (0, 1, 0), 0.041, 0.007, joint_tile, 28, 12)
        self.torus((0, -0.234, 0), (0, 1, 0), 0.039, 0.008, T_KNURL, 28, 12)
        self.cylinder((0, -0.235, 0), (0, -0.262, 0), 0.029, dark_tile, 0.026, segs=20)
        # Subtle glowing cyan telemetry bar on dorsal forearm
        self.box((0, -0.13, 0.051), (0.008, 0.048, 0.005), T_GLOW1, bevel=0.002)
        self.box((0, -0.13, 0.049), (0.013, 0.054, 0.004), dark_tile, bevel=0.002)
        for sx in (-1.0, 1.0):
            self.tube([
                (sx * 0.042, -0.035, -0.015),
                (sx * 0.054, -0.105, -0.018),
                (sx * 0.046, -0.185, -0.014),
                (sx * 0.034, -0.232, -0.008),
            ], 0.005, joint_tile, segs=10)

        # --- PRECISION VACUUM-SUCTION TRAY GRIPPER HAND (y = 0 .. -0.097) ---
        self.group("Hand")
        # Wrist gimbal ball at origin (0, 0, 0)
        self.orb((0, 0, 0), (0.034, 0.034, 0.034), joint_tile, segs=24, rings_n=14)
        # Flared Art-Deco bell housing tapering outward to vacuum tray rim at y = -0.093
        h_rows = []
        hand_prof = [
            (-0.018, 0.033, 0.033),
            (-0.036, 0.044, 0.044),
            (-0.064, 0.059, 0.059),
            (-0.086, 0.067, 0.067),
            (-0.093, 0.064, 0.064),
        ]
        for yy, rx, rz in hand_prof:
            row = []
            for j in range(32):
                a = tau * j / 32.0
                row.append((rx * cos(a), yy, rz * sin(a)))
            h_rows.append(row)
        self.rings(h_rows, dark_tile, smooth=True, cap_bottom=True, cap_top=True)

        # 4 sculpted brass Art-Deco stabilizer petals clasping the bell housing
        for k in range(4):
            a = pi * 0.25 + k * pi * 0.5
            ca, sa = cos(a), sin(a)
            self.tube([
                (ca * 0.036, -0.022, sa * 0.036),
                (ca * 0.055, -0.052, sa * 0.055),
                (ca * 0.069, -0.084, sa * 0.069),
            ], 0.0085, joint_tile, 0.0065, segs=10)

        # Outer brass vacuum rim, glowing cyan vacuum pressure ring, dark gasket & stainless nozzle at y = -0.097!
        self.torus((0, -0.090, 0), (0, 1, 0), 0.065, 0.0065, joint_tile, 36, 12)
        self.torus((0, -0.095, 0), (0, 1, 0), 0.050, 0.0045, T_GLOW1, 36, 12)
        self.torus((0, -0.094, 0), (0, 1, 0), 0.038, 0.0045, T_LEATHER, 28, 10)
        self.cylinder((0, -0.088, 0), (0, -0.097, 0), 0.026, T_CHROME, 0.022, segs=24)
        self.torus((0, -0.097, 0), (0, 1, 0), 0.015, 0.003, T_GLOW1, 24, 10)

    # =========================================================================
    # SHARED ART-DECO TORSO CORE, SHOULDERS, NECK, AND BINOCULAR OPTICS HELPER
    # =========================================================================
    def _build_torso_core(self, shell_tile, trim_tile, dark_tile, back_tile):
        """Heroic tapered Art-Deco hospitality torso (local Z = -0.04..+0.42, shoulders at x=+-0.26, z=0.32)."""
        self.group("Torso")
        # Sculpted main chest carapace
        self.lathe([
            (-0.040, 0.096, 0.088, 0.0),
            (0.015, 0.132, 0.112, 0.006),
            (0.095, 0.168, 0.136, 0.012),
            (0.195, 0.212, 0.156, 0.014),
            (0.295, 0.238, 0.154, 0.010),
            (0.355, 0.218, 0.136, 0.004),
            (0.392, 0.140, 0.112, 0.0),
            (0.412, 0.098, 0.094, 0.0),
        ], shell_tile, segs=44)

        # Waist Art-Deco stepped brass belt ring & ribbed collar
        self.torus((0, 0.004, 0.018), (0, 0, 1), 0.136, 0.014, trim_tile, 40, 14)
        self.torus((0, 0.006, 0.048), (0, 0, 1), 0.148, 0.009, dark_tile, 40, 12)
        self.torus((0, 0.0, 0.392), (0, 0, 1), 0.128, 0.014, trim_tile, 40, 14)

        # Articulated ribbed neck column extending cleanly up to Z = 0.455 (inside Head pivot at 0.42!)
        self.lathe([
            (0.385, 0.094, 0.090),
            (0.415, 0.072, 0.072),
            (0.455, 0.068, 0.068),
        ], dark_tile, segs=32)
        for zh in (0.402, 0.420, 0.438):
            self.torus((0, 0, zh), (0, 0, 1), 0.076, 0.006, trim_tile, 32, 10)

        # Back Art-Deco turbine / condenser housing with vertical cooling louvers
        self.box((0, -0.155, 0.225), (0.126, 0.048, 0.132), back_tile, bevel=0.018)
        self.box((0, -0.185, 0.225), (0.104, 0.022, 0.108), dark_tile, bevel=0.010)
        for k in range(5):
            zh = 0.148 + k * 0.038
            self.box((0, -0.204, zh), (0.088, 0.009, 0.008), trim_tile, bevel=0.003)

        # Sculpted Shoulder Socket Bells & Layered Art-Deco Pauldrons at (+-0.255, 0, 0.32)
        for s in (-1.0, 1.0):
            # Socket bell receiving arm shoulder ball at (+-0.275, 0, 0.32)
            self.cylinder((s * 0.205, 0, 0.318), (s * 0.268, 0, 0.318), 0.084, dark_tile, 0.074, segs=28)
            self.torus((s * 0.260, 0, 0.318), (s, 0, 0), 0.076, 0.010, trim_tile, 28, 12)
            # Sweeping upper shoulder pauldron shell arching gracefully over shoulder joint
            self.orb((s * 0.246, 0.0, 0.362), (0.086, 0.098, 0.044), shell_tile, segs=24, rings_n=12, rot_euler=(0.0, s * 0.28, 0.0))
            self.torus((s * 0.248, 0.0, 0.342), (s * 0.26, 0, 0.96), 0.082, 0.007, trim_tile, 26, 10)

    def _build_head_base(self, shell_tile, trim_tile, dark_tile, cheek_tile, eye_x=0.048, eye_z=0.168):
        """Sleek Art-Deco sculpted automaton head cranium (local Z = 0..0.285, front = +Y)."""
        self.group("Head")
        # Sculpted contoured cranium & tapered jawline
        self.lathe([
            (0.005, 0.058, 0.058, -0.004),
            (0.036, 0.082, 0.094, 0.010),
            (0.082, 0.098, 0.118, 0.018),
            (0.140, 0.114, 0.132, 0.016),
            (0.195, 0.116, 0.130, 0.010),
            (0.245, 0.102, 0.114, 0.002),
            (0.276, 0.072, 0.082, -0.006),
            (0.292, 0.030, 0.034, -0.008),
        ], shell_tile, segs=44)

        # Refined Art-Deco recessed face bezel & chin vocal grille
        self.box((0, 0.128, 0.074), (0.048, 0.018, 0.026), dark_tile, bevel=0.006)
        self.box((0, 0.138, 0.074), (0.052, 0.008, 0.030), trim_tile, bevel=0.004)
        for k in range(-2, 3):
            self.box((k * 0.015, 0.144, 0.074), (0.004, 0.007, 0.018), dark_tile, bevel=0.001)
        # Sculpted cheek trim fins
        for s in (-1.0, 1.0):
            self.tube([
                (s * 0.058, 0.132, 0.068),
                (s * 0.096, 0.102, 0.095),
                (s * 0.116, 0.045, 0.138),
                (s * 0.118, -0.015, 0.158),
            ], 0.0075, trim_tile, 0.0055, segs=10)

        # Recessed dark visor mask housing behind the binocular optical lenses
        self.box((0, 0.138, eye_z), (0.104, 0.026, 0.046), dark_tile, bevel=0.011)
        self.box((0, 0.144, eye_z + 0.044), (0.096, 0.016, 0.008), trim_tile, bevel=0.004)

        # Twin precision binocular lens barrels with recessed smoked optical glass
        for s in (-1.0, 1.0):
            ex = s * eye_x
            self.cylinder((ex, 0.132, eye_z), (ex, 0.168, eye_z), 0.042, trim_tile, 0.040, segs=32)
            self.torus((ex, 0.168, eye_z), (0, 1, 0), 0.039, 0.0055, T_KNURL, 32, 12)
            self.cylinder((ex, 0.136, eye_z), (ex, 0.162, eye_z), 0.034, T_GLASS, 0.034, segs=28)
            # Subtle expressive sculpted brow ridge above each eye
            self.tube([
                (s * 0.014, 0.154, eye_z + 0.044),
                (s * 0.050, 0.158, eye_z + 0.050),
                (s * 0.096, 0.128, eye_z + 0.038),
            ], 0.0075, cheek_tile, 0.005, segs=10)

    def _build_tracking_optics(self, iris_tile, inner_tile, eye_x=0.048, eye_z=0.168):
        """Optics group mounted on `_optics` (Rangefinder) for silky smooth eye-tracking!"""
        self.group("Optics")
        for s in (-1.0, 1.0):
            ex = s * eye_x
            # Outer luminous iris ring (radius 0.022 inside 0.034 lens cup -> vivid color & smooth tracking travel!)
            self.torus((ex, 0.167, eye_z), (0, 1, 0), 0.021, 0.0052, iris_tile, 30, 12)
            # Inner glowing secondary focus ring
            self.torus((ex, 0.169, eye_z), (0, 1, 0), 0.010, 0.0028, inner_tile, 24, 10)
            # Center dark optical aperture pupil
            self.orb((ex, 0.166, eye_z), (0.007, 0.003, 0.007), T_DARK, segs=16, rings_n=8)
            # White-hot specular cinema catchlight dot (offset slightly up-right for life!)
            self.orb((ex + 0.008, 0.172, eye_z + 0.008), (0.0044, 0.0026, 0.0044), T_GLINT, segs=12, rings_n=8)

    # =========================================================================
    # 1. GALLEY CHEF AUTOMATON (bar_bot_galley.glb)
    # =========================================================================
    def build_galley(self):
        self.build_pedestal("galley")
        self._build_torso_core(T_ENAMEL, T_BRASS, T_DARK, T_ENAMEL)

        # Galley Chef Torso: Double-breasted culinary porcelain ribs + Stitched Cream-Linen & Saddle-Leather Apron!
        self.group("Torso")
        # Art-Deco cream-linen bib apron contoured over front chest (Z = -0.05 .. +0.34)
        apron_rows = []
        for k in range(11):
            t = k / 10.0
            zh = -0.055 + t * 0.385
            w = 0.132 + 0.048 * sin(t * pi * 0.85) - 0.028 * max(0.0, t - 0.72)
            # Contour snugly over chest curvature
            y_base = 0.118 + 0.060 * sin(max(0.0, min(1.0, (zh + 0.02) / 0.38)) * pi * 0.72)
            row = []
            for j in range(17):
                u = (j / 16.0) * 2.0 - 1.0
                ang = u * 1.08
                px = w * sin(ang)
                py = y_base * cos(ang * 0.62) + 0.012
                row.append((px, py, zh))
            apron_rows.append(row)
        self.curved_panel(apron_rows, 0.008, T_FABRIC, smooth=True)
        # Solidify apron front rim with stitched leather hem border along sides & top
        self.tube(apron_rows[-1], 0.0065, T_LEATHER, segs=10)
        self.tube(apron_rows[0], 0.006, T_BRASS, segs=10)
        for edge in (0, -1):
            self.tube([r[edge] for r in apron_rows], 0.006, T_LEATHER, segs=10)

        # Stitched cognac saddle-leather apron neck straps & waist cinch with brass D-ring buckles
        for s in (-1.0, 1.0):
            self.tube([
                (s * 0.095, 0.165, 0.328),
                (s * 0.125, 0.135, 0.372),
                (s * 0.115, 0.040, 0.402),
                (s * 0.088, -0.075, 0.392),
            ], 0.011, T_LEATHER, segs=10)
            # Brass grommet & D-ring clasp where leather strap meets apron bib
            self.torus((s * 0.095, 0.172, 0.324), (0, 1, 0), 0.014, 0.004, T_BRASS, 18, 8)
            self.orb((s * 0.095, 0.174, 0.324), (0.007, 0.005, 0.007), T_KNURL, 12, 8)
            # Double-breasted brass culinary buttons along chest lapel
            for b_i in range(3):
                self.orb((s * 0.145, 0.152 - b_i * 0.006, 0.285 - b_i * 0.055), (0.010, 0.006, 0.010), T_BRASS, 14, 8)

        # Horizontal hammered-brass culinary tool rail & Art-Deco culinary emblem across chest
        self.cylinder((-0.125, 0.184, 0.145), (0.125, 0.184, 0.145), 0.0085, T_BRASS, segs=14)
        for s in (-1.0, 1.0):
            self.orb((s * 0.125, 0.184, 0.145), (0.013, 0.013, 0.013), T_KNURL, 14, 8)
        self.disc_emblem((0.0, 0.185, 0.242), (0, 1, 0), 0.042, 0.010, T_CREST, segs=32)
        self.torus((0.0, 0.188, 0.242), (0, 1, 0), 0.044, 0.0055, T_BRASS, 32, 10)
        # Warm hearth-amber status jewel right below crest
        self.orb((0.0, 0.190, 0.178), (0.011, 0.007, 0.011), T_GLOW2, 16, 10)
        self.torus((0.0, 0.188, 0.178), (0, 1, 0), 0.014, 0.0035, T_BRASS, 20, 8)

        # Miniature gleaming brass ladle & culinary tongs tucked on left chest/collar rail!
        # Ladle (hanging at x = -0.075 from rail)
        self.cylinder((-0.076, 0.192, 0.155), (-0.070, 0.190, 0.032), 0.0045, T_BRASS, 0.004, segs=10)
        self.orb((-0.068, 0.194, 0.024), (0.020, 0.015, 0.016), T_BRASS, 18, 10)
        self.torus((-0.076, 0.192, 0.158), (0, 1, 0), 0.009, 0.0028, T_KNURL, 14, 8)
        # Culinary Tongs (hanging at x = +0.078 from rail)
        self.torus((0.078, 0.192, 0.156), (0, 1, 0), 0.008, 0.003, T_BRASS, 14, 8)
        self.tube([(0.078, 0.192, 0.154), (0.068, 0.193, 0.088), (0.062, 0.194, 0.035)], 0.0038, T_CHROME, 0.0048, segs=8)
        self.tube([(0.078, 0.192, 0.154), (0.088, 0.193, 0.088), (0.094, 0.194, 0.035)], 0.0038, T_CHROME, 0.0048, segs=8)

        # Galley Chef Head + Sculpted Pleated Chef's Toque Crown + Culinary Star Badge!
        self._build_head_base(T_ENAMEL, T_BRASS, T_DARK, T_BRASS)
        self.group("Head")
        # Ear-side porcelain & brass culinary timer knobs
        for s in (-1.0, 1.0):
            self.cylinder((s * 0.106, 0.005, 0.160), (s * 0.132, 0.005, 0.160), 0.032, T_BRASS, 0.028, segs=22)
            self.cylinder((s * 0.131, 0.005, 0.160), (s * 0.138, 0.005, 0.160), 0.020, T_ENAMEL, 0.018, segs=18)

        # Crisp starched toque headband (Z = 0.242 .. 0.345) with inlaid hammered-brass band
        self.lathe([
            (0.240, 0.116, 0.126, 0.004),
            (0.275, 0.120, 0.128, 0.004),
            (0.325, 0.124, 0.130, 0.002),
            (0.352, 0.138, 0.142, 0.002),
        ], T_FABRIC, segs=40)
        self.torus((0, 0.004, 0.268), (0, 0, 1), 0.126, 0.011, T_BRASS, 40, 12)
        self.torus((0, 0.004, 0.290), (0, 0, 1), 0.125, 0.005, T_KNURL, 40, 10)

        # Culinary Star Badge dead-center on forehead band (3D raised brass 5-point culinary star!)
        self.disc_emblem((0.0, 0.135, 0.285), (0, 1, 0), 0.029, 0.009, T_CREST, segs=28)
        self.torus((0.0, 0.138, 0.285), (0, 1, 0), 0.030, 0.0048, T_BRASS, 28, 10)
        for k in range(5):
            a = pi * 0.5 + k * tau / 5.0
            self.cylinder((0.0, 0.141, 0.285), (0.022 * cos(a), 0.140, 0.285 + 0.022 * sin(a)), 0.005, T_BRASS, 0.0012, segs=8)
        self.orb((0.0, 0.144, 0.285), (0.0065, 0.004, 0.0065), T_GLOW2, 14, 8)

        # Sculpted 16-pleat billowing Chef's Toque Crown (Z = 0.335 .. 0.458 -> world 2.02m, clear of 2.26m sign!)
        self.lathe([
            (0.335, 0.122, 0.128, 0.002),
            (0.370, 0.158, 0.162, 0.002),
            (0.415, 0.166, 0.168, 0.0),
            (0.446, 0.138, 0.140, 0.0),
            (0.460, 0.068, 0.070, 0.0),
        ], T_FABRIC, segs=64, flute_n=16, flute_amp=0.075)
        # Crown top puff dome
        self.orb((0, 0.0, 0.445), (0.118, 0.120, 0.032), T_FABRIC, segs=32, rings_n=12)

        # Tracking Optics: Sapphire-cyan outer rings + warm amber inner focus arcs!
        self._build_tracking_optics(T_GLOW1, T_GLOW2)
        self.build_arms_and_hands("galley")

    # =========================================================================
    # 2. BAR MIXOLOGIST AUTOMATON (bar_bot_bar.glb)
    # =========================================================================
    def build_bar(self):
        self.build_pedestal("bar")
        self._build_torso_core(T_ENAMEL, T_BRASS, T_DARK, T_DARK)

        # Bar Mixologist Torso: Midnight-Obsidian Tuxedo + Sculpted Crimson Velvet Bow-Tie + Glowing Amber Cocktail Decanter Gauge!
        self.group("Torso")
        # Sculpted Art-Deco tuxedo lapels & copper-gold piping framing the chest V
        for s in (-1.0, 1.0):
            # Wide satin-obsidian & copper-edged tuxedo lapel sweeping from collar to waist
            self.tube([
                (s * 0.088, 0.135, 0.390),
                (s * 0.148, 0.165, 0.312),
                (s * 0.132, 0.178, 0.215),
                (s * 0.075, 0.165, 0.105),
                (s * 0.025, 0.145, 0.038),
            ], 0.024, T_ENAMEL, 0.015, segs=12)
            # Gleaming brushed rose-copper lapel trim edge
            self.tube([
                (s * 0.098, 0.145, 0.390),
                (s * 0.164, 0.172, 0.312),
                (s * 0.148, 0.184, 0.215),
                (s * 0.088, 0.172, 0.105),
                (s * 0.032, 0.152, 0.036),
            ], 0.0065, T_BRASS, 0.0055, segs=10)
            # Crimson velvet inner vest lining strip peeking beneath lapels
            self.tube([
                (s * 0.058, 0.166, 0.335),
                (s * 0.095, 0.180, 0.245),
                (s * 0.068, 0.172, 0.135),
            ], 0.011, T_FABRIC, 0.009, segs=10)

        # Crisp crimson velvet pocket square tucked into left chest lapel (x = +0.135)
        self.box((0.128, 0.176, 0.296), (0.024, 0.007, 0.018), T_FABRIC, bevel=0.003, rot_euler=(0.0, 0.22, -0.35))
        self.box((0.130, 0.178, 0.281), (0.028, 0.007, 0.006), T_BRASS, bevel=0.002, rot_euler=(0.0, 0.0, -0.35))

        # Sculpted Luxury Crimson Velvet Bow-Tie with Burnished Brass Center Knot (Z = 0.362, Y = +0.168)
        for s in (-1.0, 1.0):
            # Sculpted pleated bowtie wing flaring gracefully outward (full & dashing from wide view!)
            self.cylinder((s * 0.014, 0.170, 0.362), (s * 0.098, 0.156, 0.365), 0.018, T_FABRIC, 0.048, segs=20)
            # Subtle brass wing-edge stitch highlight
            self.torus((s * 0.096, 0.156, 0.365), (s * 0.96, -0.25, 0), 0.047, 0.0038, T_BRASS, 20, 8)
        # Faceted burnished-brass Art-Deco bowtie knot
        self.box((0.0, 0.176, 0.362), (0.021, 0.018, 0.026), T_BRASS, bevel=0.006)
        self.box((0.0, 0.192, 0.362), (0.012, 0.006, 0.016), T_KNURL, bevel=0.003)

        # Illuminated Glowing Amber Cocktail-Decanter Chest Level Gauge (Z = 0.115 .. 0.295)!
        # Recessed Art-Deco stepped copper-gold bezel frame
        self.box((0.0, 0.172, 0.205), (0.070, 0.022, 0.097), T_CREST, bevel=0.009)
        self.box((0.0, 0.180, 0.205), (0.058, 0.018, 0.086), T_DARK, bevel=0.006)
        # Glowing rich amber cocktail decanter fluid cylinder + tapered crystal decanter neck!
        self.cylinder((0.0, 0.188, 0.132), (0.0, 0.188, 0.238), 0.033, T_GLOW2, 0.031, segs=24)
        self.cylinder((0.0, 0.188, 0.238), (0.0, 0.188, 0.264), 0.031, T_GLASS, 0.015, segs=24)
        self.cylinder((0.0, 0.188, 0.264), (0.0, 0.188, 0.282), 0.015, T_GLASS, 0.017, segs=20)
        # Copper graduated Art-Deco fill-level tick bars & top/bottom brass end-caps
        self.torus((0.0, 0.188, 0.132), (0, 0, 1), 0.035, 0.007, T_BRASS, 24, 10)
        self.torus((0.0, 0.188, 0.278), (0, 0, 1), 0.021, 0.006, T_BRASS, 24, 10)
        for k in range(5):
            zh = 0.150 + k * 0.023
            self.box((0.0, 0.220, zh), (0.028 if k % 2 == 0 else 0.018, 0.004, 0.003), T_BRASS, bevel=0.001)
        # Twin emerald-mint mixology status pips flanking the decanter gauge
        for s in (-1.0, 1.0):
            self.orb((s * 0.048, 0.197, 0.258), (0.009, 0.006, 0.009), T_GLOW1, 14, 8)
            self.torus((s * 0.048, 0.195, 0.258), (0, 1, 0), 0.012, 0.003, T_CHROME, 18, 8)
            self.orb((s * 0.048, 0.197, 0.152), (0.008, 0.005, 0.008), T_GLOW1, 14, 8)

        # Cummerbund-style Art-Deco ribbed leather & copper waist sash
        self.torus((0.0, 0.008, 0.072), (0, 0, 1), 0.154, 0.013, T_LEATHER, 40, 12)
        self.box((0.0, 0.168, 0.068), (0.034, 0.012, 0.022), T_BRASS, bevel=0.004)

        # Bar Mixologist Head: Sleek Midnight-Obsidian Teardrop Cranium + Chrome Dual-Lens Visor + Copper Art-Deco Fin!
        self._build_head_base(T_ENAMEL, T_CHROME, T_DARK, T_BRASS)
        self.group("Head")
        # Streamlined swept-back Art-Deco brushed copper-gold dorsal crest fin (Z = 0.25..0.355)
        fin_rows = []
        for k in range(11):
            t = k / 10.0
            ang = -0.35 + t * 2.55
            py = 0.125 * cos(ang) - 0.015
            pz = 0.215 + 0.132 * sin(ang)
            ht = 0.036 * sin(t * pi) ** 0.7
            w = 0.008 + 0.006 * (1.0 - sin(t * pi))
            fin_rows.append([
                (-w, py, pz),
                (0.0, py - 0.012 * cos(ang), pz + ht),
                (w, py, pz),
                (0.0, py, pz - 0.006),
            ])
        self.rings(fin_rows, T_BRASS, smooth=False, cap_bottom=True, cap_top=True)
        # Sleek Art-Deco chrome temple discs & copper swept speed-wings at ears
        for s in (-1.0, 1.0):
            self.cylinder((s * 0.106, 0.005, 0.164), (s * 0.134, 0.005, 0.164), 0.036, T_CHROME, 0.030, segs=26)
            self.torus((s * 0.132, 0.005, 0.164), (s, 0, 0), 0.024, 0.004, T_GLOW1, 22, 8)
            for k in range(3):
                zh = 0.150 + k * 0.016
                self.box((s * 0.128, -0.028 - k * 0.006, zh), (0.008, 0.038 - k * 0.005, 0.0045), T_BRASS, bevel=0.0015)
        # Chrome-rimmed wraparound visor bridge connecting the twin optical barrels
        self.box((0.0, 0.158, 0.168), (0.098, 0.012, 0.044), T_CHROME, bevel=0.006)
        self.box((0.0, 0.161, 0.168), (0.090, 0.012, 0.036), T_GLASS, bevel=0.005)
        # Re-accentuate twin crisp chrome optical bezels slightly proud of visor bridge
        for s in (-1.0, 1.0):
            self.torus((s * 0.048, 0.170, 0.168), (0, 1, 0), 0.036, 0.0055, T_CHROME, 32, 10)
            # Sleek Art-Deco brushed copper-gold temple chevron gleam
            self.tube([
                (s * 0.015, 0.132, 0.236),
                (s * 0.068, 0.114, 0.228),
                (s * 0.112, 0.048, 0.205),
            ], 0.0055, T_BRASS, 0.004, segs=10)

        # Tracking Optics: Luminous mint-emerald outer rings + warm champagne-gold inner irises!
        self._build_tracking_optics(T_GLOW1, T_GLOW2)
        self.build_arms_and_hands("bar")

    # =========================================================================
    # 3. DISH-HATCH STEWARD AUTOMATON (bar_bot_hatch.glb)
    # =========================================================================
    def build_hatch(self):
        self.build_pedestal("hatch")
        self._build_torso_core(T_ENAMEL, T_BRASS, T_DARK, T_CHROME)

        # Dish-Hatch Steward Torso: Seafoam Ceramic + Titanium Shoulder Bumpers + Waterproof Riveted Dark-Teal Splash-Apron + Pressure Telemetry Dial!
        self.group("Torso")
        # Heavy brushed-titanium utility collar yoke & copper steam-vent manifold
        self.torus((0, 0.0, 0.378), (0, 0, 1), 0.152, 0.018, T_CHROME, 36, 14)
        for s in (-1.0, 1.0):
            # Copper high-pressure steam/wash manifold pipes arching over shoulders
            self.tube([
                (s * 0.165, -0.145, 0.320),
                (s * 0.195, -0.055, 0.402),
                (s * 0.175, 0.075, 0.388),
                (s * 0.132, 0.145, 0.340),
            ], 0.013, T_BRASS, 0.011, segs=12)
            for zh in (0.355, 0.385):
                self.orb((s * 0.188, 0.015, zh), (0.018, 0.018, 0.018), T_KNURL, 14, 8)

        # Heavy Waterproof Riveted Dark-Teal Splash-Apron front shield (Z = -0.055 .. +0.34)
        apron_rows = []
        for k in range(11):
            t = k / 10.0
            zh = -0.055 + t * 0.390
            w = 0.148 + 0.044 * sin(t * pi * 0.85) - 0.018 * max(0.0, t - 0.78)
            y_base = 0.122 + 0.058 * sin(max(0.0, min(1.0, (zh + 0.02) / 0.38)) * pi * 0.72)
            row = []
            for j in range(17):
                u = (j / 16.0) * 2.0 - 1.0
                ang = u * 1.12
                row.append((w * sin(ang), y_base * cos(ang * 0.60) + 0.014, zh))
            apron_rows.append(row)
        self.curved_panel(apron_rows, 0.010, T_FABRIC, smooth=True)
        self.tube(apron_rows[-1], 0.008, T_LEATHER, segs=10)
        self.tube(apron_rows[0], 0.008, T_CHROME, segs=10)
        for edge in (0, -1):
            self.tube([r[edge] for r in apron_rows], 0.008, T_LEATHER, segs=10)
        # Riveted brass perimeter bolts along splash-apron edges
        for s in (-1.0, 1.0):
            for k in range(5):
                zh = 0.015 + k * 0.072
                self.orb((s * 0.132, 0.168, zh), (0.008, 0.006, 0.008), T_BRASS, 10, 6)
            # Heavy rubberized shoulder apron harness straps & copper clasps
            self.tube([
                (s * 0.105, 0.168, 0.332),
                (s * 0.135, 0.138, 0.376),
                (s * 0.122, 0.035, 0.404),
                (s * 0.095, -0.095, 0.385),
            ], 0.013, T_LEATHER, segs=10)
            self.box((s * 0.105, 0.178, 0.328), (0.016, 0.009, 0.018), T_BRASS, bevel=0.004)

        # Horizontal reinforced copper dish-tray bumper bar across lower splash-apron
        self.cylinder((-0.145, 0.194, 0.095), (0.145, 0.194, 0.095), 0.011, T_BRASS, segs=16)
        for s in (-1.0, 1.0):
            self.cylinder((s * 0.128, 0.165, 0.095), (s * 0.128, 0.196, 0.095), 0.013, T_CHROME, segs=14)

        # Illuminated Pressure / Sanitation Telemetry Dial on upper-center splash-apron (Z = 0.228)!
        self.cylinder((0.0, 0.175, 0.228), (0.0, 0.198, 0.228), 0.062, T_CHROME, 0.058, segs=36)
        self.torus((0.0, 0.198, 0.228), (0, 1, 0), 0.057, 0.008, T_BRASS, 36, 12)
        self.disc_emblem((0.0, 0.198, 0.228), (0, 1, 0), 0.049, 0.006, T_CREST, segs=32)
        # Luminous cyan & amber telemetry ring segments + 3D sculpted brass indicator needle!
        self.torus((0.0, 0.203, 0.228), (0, 1, 0), 0.044, 0.0042, T_GLOW1, 32, 10)
        self.cylinder((0.0, 0.205, 0.228), (0.028, 0.205, 0.246), 0.0036, T_BRASS, 0.0016, segs=10)
        self.orb((0.0, 0.206, 0.228), (0.009, 0.005, 0.009), T_GLOW2, 14, 8)
        # Twin sanitation pressure LEDs beside dial
        for s in (-1.0, 1.0):
            self.orb((s * 0.080, 0.190, 0.228), (0.009, 0.006, 0.009), T_GLOW1 if s < 0 else T_GLOW2, 14, 8)
            self.torus((s * 0.080, 0.188, 0.228), (0, 1, 0), 0.012, 0.003, T_DARK, 16, 8)

        # Dish-Hatch Steward Head: Brushed Titanium + Seafoam Helmet + Twin Glowing Cyan Acoustic Ear-Comm Domes + Brass Antenna Mast!
        self._build_head_base(T_ENAMEL, T_CHROME, T_DARK, T_CHROME)
        self.group("Head")
        # Brushed-titanium domed top brow-guard cap & riveted ridge
        self.orb((0.0, -0.005, 0.228), (0.118, 0.128, 0.068), T_CHROME, segs=36, rings_n=14)
        self.box((0.0, 0.002, 0.285), (0.024, 0.115, 0.016), T_BRASS, bevel=0.006)
        self.box((0.0, 0.112, 0.236), (0.072, 0.024, 0.016), T_BRASS, bevel=0.005)
        self.box((0.0, 0.130, 0.236), (0.036, 0.008, 0.006), T_GLOW1, bevel=0.002)

        # Twin Glowing Cyan Acoustic Ear-Comm Domes with Dual Concentric Signal Rings!
        for s in (-1.0, 1.0):
            self.cylinder((s * 0.104, 0.002, 0.158), (s * 0.148, 0.002, 0.158), 0.056, T_DARK, 0.052, segs=30)
            self.torus((s * 0.126, 0.002, 0.158), (s, 0, 0), 0.056, 0.008, T_BRASS, 30, 12)
            self.orb((s * 0.148, 0.002, 0.158), (0.024, 0.048, 0.048), T_CHROME, segs=24, rings_n=12)
            # Dual concentric luminous cyan acoustic signal rings on each ear dome!
            self.torus((s * 0.162, 0.002, 0.158), (s, 0, 0), 0.042, 0.0055, T_GLOW1, 28, 10)
            self.torus((s * 0.171, 0.002, 0.158), (s, 0, 0), 0.024, 0.0045, T_GLOW1, 24, 10)
            self.orb((s * 0.174, 0.002, 0.158), (0.008, 0.011, 0.011), T_BRASS, 14, 8)

        # Gleaming Tapered Brass Comms Antenna Mast rising from right ear hub (x = +0.142, z = 0.20 .. 0.435)!
        self.cylinder((0.142, -0.010, 0.195), (0.146, -0.015, 0.242), 0.014, T_KNURL, 0.011, segs=18)
        self.cylinder((0.146, -0.015, 0.242), (0.158, -0.024, 0.422), 0.0075, T_BRASS, 0.0038, segs=16)
        for zh, rr in ((0.275, 0.012), (0.335, 0.010), (0.388, 0.008)):
            t = (zh - 0.242) / 0.180
            ax = 0.146 + 0.012 * t
            ay = -0.015 - 0.009 * t
            self.torus((ax, ay, zh), (0.06, -0.05, 1.0), rr, 0.0032, T_CHROME, 18, 8)
        # Luminous cyan antenna beacon orb at tip
        self.orb((0.159, -0.025, 0.432), (0.015, 0.015, 0.015), T_GLOW1, 20, 12)
        self.torus((0.159, -0.025, 0.420), (0, 0, 1), 0.012, 0.003, T_BRASS, 16, 8)

        # Tracking Optics: Crisp aqua-cyan scanner rings + warm amber inner telemetry ring!
        self._build_tracking_optics(T_GLOW1, T_GLOW2)
        self.build_arms_and_hands("hatch")

    # =========================================================================
    # BLENDER MESH ASSEMBLY & GLB + BLEND EXPORT
    # =========================================================================
    def save(self):
        mats = make_robot_materials(self.name)
        root = bpy.data.objects.new(self.name, None)
        root["credit"] = "Atelier Solaris — Marcus Korr (Team 1)"
        bpy.context.collection.objects.link(root)

        total_tris = 0
        for group_name, parts in self.groups.items():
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
                            uv_coords.append(((tx + 0.03 + 0.94 * u) / 4.0, (ty + 0.03 + 0.94 * v) / 3.0))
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
                        uv_coords.append(((tx + 0.03 + 0.94 * u) / 4.0, (ty + 0.03 + 0.94 * v) / 3.0))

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
            obj.parent = root
            obj.location = (0.0, 0.0, 0.0)

        out_dir = Path("exports")
        out_dir.mkdir(exist_ok=True)
        dst = out_dir / self.name
        bpy.ops.wm.save_as_mainfile(filepath=str(dst.with_suffix(".blend").resolve()), compress=True)
        res = bpy.ops.export_scene.gltf(
            filepath=str(dst.with_suffix(".glb").resolve()),
            export_format="GLB",
            export_extras=True,
            export_animations=False,
        )
        if res != {"FINISHED"}:
            raise RuntimeError(f"glTF export failed for {self.name}")
        print(f"BAR_ROBOT {self.name} groups={list(self.groups.keys())} tris={total_tris}", flush=True)


def build_variant(variant: str):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bot = ArtDecoBot(f"bar_bot_{variant}")
    if variant == "galley":
        bot.build_galley()
    elif variant == "bar":
        bot.build_bar()
    elif variant == "hatch":
        bot.build_hatch()
    else:
        raise ValueError(f"Unknown bar robot variant: {variant}")
    bot.save()


if __name__ == "__main__":
    argv = sys.argv
    selected = argv[argv.index("--") + 1:] if "--" in argv else ["galley", "bar", "hatch"]
    for v in selected:
        build_variant(v)
