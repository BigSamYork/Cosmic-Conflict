"""Geometry and light rig for the calibrated, transparent bridge renders.

Coordinates supplied by the screens and control rails are in artwork pixels
and millimetres of distance from the pilot. Unprojection builds the actual
mesh in metres. The nearer chamfers, bracket returns and glass seats are
physical faces, so contact shadows and perspective survive a camera change.
"""

from math import cos, pi, sin, tau

import bmesh
import bpy
from mathutils import Vector


SIZE = (1376, 768)
LENS = 657.0
SIDES = (-1, 1)
# Pigment, metallic fraction and roughness of the cabin finishes.
FINISHES = {
    "hood": ("232830", .09, .67),
    "rubber": ("161a1f", .01, .71),
    "seal": ("0c1014", .04, .66),
    "carbon": ("14181c", .13, .51),
    "frame": ("393f46", .43, .44),
    "graphite": ("282f36", .48, .39),
    "blue": ("374855", .52, .38),
    "grey": ("596471", .49, .35),
    "steel": ("778491", .69, .31),
    "alloy": ("aeb7b9", .78, .28),
    "rivets": ("777f86", .86, .29),
    "edge": ("bbc5c5", .63, .33),
    "ivory": ("aab4b4", .32, .43),
    "red": ("af3b28", .29, .42),
    "ochre": ("d49a39", .35, .38),
    "amber": ("b57835", .22, .39),
    "aubergine": ("534b60", .38, .43),
    "plum": ("766d83", .36, .39),
    "rescue": ("b96432", .22, .44),
    "tan": ("856349", .38, .48),
    "ink": ("d3dbd5", .11, .51),
    "dial": ("0a181d", .18, .32),
    "filter": ("0f222b", .3, .26),
    "blue glass": ("125161", .38, .18),
    "smoke": ("131f25", .52, .15),
    "brass": ("b08758", .84, .34),
    "lamp": ("8cdee4", .09, .24),
    "guide": ("4d9aa7", .15, .19),
    "pilot": ("f6ae58", .09, .24),
}
EMISSION = {"lamp": 1.71, "guide": .74, "pilot": 1.54, "blue glass": .31, "dial": .12}


def pigment(hexcode):
    channels = [int(hexcode[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v < .04045 else ((v + .055) / 1.055)**2.4 for v in channels) + (1,)


def stepped(cx, cy, width, height, cut=0, angle=0):
    """A chamfered rectangle with a clockwise angle in display space."""
    w, h = width / 2, height / 2
    d = min(cut, .94 * w, .94 * h)
    if d <= 0:
        corners = [(-w, -h), (w, -h), (w, h), (-w, h)]
    else:
        corners = [(-w + d, -h), (w - d, -h), (w, -h + d), (w, h - d),
                   (w - d, h), (-w + d, h), (-w, h - d), (-w, -h + d)]
    return [(cx + x * cos(angle) - y * sin(angle), cy + x * sin(angle) + y * cos(angle))
            for x, y in corners]


def oval(x, y, w, h, sides=32, angle=0):
    return [(x + w * cos(tau * j / sides + angle), y + h * sin(tau * j / sides + angle))
            for j in range(sides)]


def port(x, y, sign):
    return (x if sign == -1 else SIZE[0] - x), y


def reflect(points, sign):
    return [port(x, y, sign) for x, y in points]


def cubic(points, steps=20):
    a, b, c, d = (Vector(pt) for pt in points)
    rows = []
    for i in range(steps + 1):
        t = i / steps
        s = 1 - t
        rows.append(a * s**3 + 3 * b * s * s * t + 3 * c * s * t * t + d * t**3)
    return rows


def station(size, x, y, depth, flat):
    if flat:
        return Vector(((x - size[0] / 2) * .001, (size[1] / 2 - y) * .001, -depth * .001))
    return Vector(((x - size[0] / 2) * depth / LENS, (size[1] / 2 - y) * depth / LENS, -depth)) * .001


class Bridge:
    def __init__(self, name, size=SIZE, maps=None, flat=False):
        self.collection = bpy.data.collections.new(name)
        self.name = name
        self.size = size
        self.maps = maps
        self.flat = flat
        self.parts = {}
        self._camera()
        self._lights()

    def _camera(self):
        data = bpy.data.cameras.new(self.name)
        data.sensor_fit = "HORIZONTAL"
        data.sensor_width = 36
        data.lens = 36 * LENS / self.size[0]
        data.clip_start = .06
        data.clip_end = 20
        if self.flat:
            data.type = "ORTHO"
            data.ortho_scale = self.size[0] * .001
        self.camera = bpy.data.objects.new(self.name + " station", data)
        self.collection.objects.link(self.camera)

    def _lights(self):
        # Broad reflected sky, warm service light and two narrow reflections
        # in the curved canopy stiles. No emissive line around the glass.
        def softbox(name, at, aim, width, height, color, power):
            lamp = bpy.data.lights.new(name, type="AREA")
            lamp.shape = "RECTANGLE"
            lamp.size, lamp.size_y = width, height
            lamp.energy = power * (.204 if self.name == "rotor" else 1)
            lamp.color = color
            source = bpy.data.objects.new(name, lamp)
            self.collection.objects.link(source)
            source.location = at
            source.rotation_euler = (Vector(aim) - source.location).to_track_quat("-Z", "Y").to_euler()

        softbox("Dock bounce", (-.34, .8, .12), (0, -.07, -.68), 1.46, .43, (.72, .84, 1), 43)
        softbox("Work light", (1.4, .07, .01), (.3, -.12, -.64), .19, .98, (1, .81, .67), 21)
        softbox("Sky", (.26, .92, -1.51), (0, -.21, -.61), 1.67, .65, (.64, .81, 1), 116)
        softbox("Port reflection", (-1.11, .05, -.77), (-.43, .12, -.69), .26, .81, (.81, .89, 1), 20)
        softbox("Panel bounce", (0, -.57, -.28), (0, -.19, -.74), .92, .08, (.4, .69, .85), 1.68)

    def material(self, name):
        key = "Bridge / " + name
        if key in bpy.data.materials:
            return bpy.data.materials[key]
        hexcode, metal, roughness = FINISHES[name]
        color = pigment(hexcode)
        material = bpy.data.materials.new(key)
        material.diffuse_color = color
        material.use_nodes = True
        nodes = material.node_tree.nodes
        connect = material.node_tree.links.new
        shader = nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = roughness
        if name in ("filter", "dial"):
            shader.inputs["Specular IOR Level"].default_value = .147
            shader.inputs["Metallic"].default_value = .11
        if name in EMISSION:
            shader.inputs["Emission Color"].default_value = color
            shader.inputs["Emission Strength"].default_value = EMISSION[name]
        if name in ("lamp", "guide", "pilot", "dial", "filter", "smoke", "ink", "blue glass"):
            return material
        # Fine directional abrasion in the alloy and larger stipple on the
        # anti-glare hood. Optional workshop maps replace the procedural grain.
        rubber = name in ("hood", "rubber", "seal")
        coords = nodes.new("ShaderNodeTexCoord")
        mapping = nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        mapping.inputs[1].default_value = (1, 1, 1) if rubber else (.35, 2.8, 2.4)
        connect(coords.outputs["Object"], mapping.inputs[0])
        filename = "pebbled_elastomer.png" if rubber else "brushed_titanium.png"
        if self.maps and (self.maps / filename).is_file():
            texture = nodes.new("ShaderNodeTexImage")
            texture.image = bpy.data.images.load(str(self.maps / filename), check_existing=True)
            texture.image.colorspace_settings.name = "Non-Color"
            texture.projection = "BOX"
            texture.projection_blend = .27
            connect(mapping.outputs[0], texture.inputs["Vector"])
            grain = texture.outputs["Color"]
        else:
            noise = nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 522 if rubber else 247
            noise.inputs["Detail"].default_value = 2.3
            connect(mapping.outputs[0], noise.inputs["Vector"])
            grain = noise.outputs["Fac"]
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .303 if rubber else .159
        bump.inputs["Distance"].default_value = .00037 if rubber else .00018
        connect(grain, bump.inputs["Height"])
        connect(bump.outputs["Normal"], shader.inputs["Normal"])
        scuff = nodes.new("ShaderNodeMapRange")
        scuff.inputs["To Min"].default_value = roughness - .129
        scuff.inputs["To Max"].default_value = roughness + .128
        connect(grain, scuff.inputs["Value"])
        connect(scuff.outputs["Result"], shader.inputs["Roughness"])
        return material

    def place(self, pixel, depth):
        return station(self.size, pixel[0], pixel[1], depth, self.flat)

    def mesh(self, name, vertices, faces, paint, bevel=0, smooth=False):
        """Collect related parts by finish, keeping the editable mesh count low."""
        key = (name, tuple(paint) if isinstance(paint, list) else paint, bevel, smooth)
        slots = self.parts.setdefault(key, [[], []])
        offset = len(slots[0])
        slots[0].extend(vertices)
        slots[1].extend(tuple(i + offset for i in f) for f in faces)

    def finish(self):
        for (name, paint, bevel, smooth), (points, faces) in self.parts.items():
            data = bpy.data.meshes.new(name)
            data.from_pydata(points, [], faces)
            data.update()
            if isinstance(paint, str):
                data.materials.append(self.material(paint))
            else:
                kinds = list(dict.fromkeys(paint))
                for key in kinds:
                    data.materials.append(self.material(key))
                data.polygons.foreach_set("material_index", [kinds.index(paint[i % len(paint)])
                                                            for i in range(len(faces))])
            # Mirrored fittings share a profile. Orient both sides outwards.
            edit = bmesh.new()
            edit.from_mesh(data)
            bmesh.ops.recalc_face_normals(edit, faces=edit.faces)
            edit.to_mesh(data)
            edit.free()
            data.update()
            if smooth:
                for face in data.polygons:
                    face.use_smooth = len(face.vertices) <= 4
            obj = bpy.data.objects.new(name, data)
            self.collection.objects.link(obj)
            if bevel:
                edge = obj.modifiers.new("Rolled edges", "BEVEL")
                edge.width = bevel * .001
                edge.limit_method = "ANGLE"
                edge.angle_limit = .41
                edge.segments = 3
                edge.harden_normals = True
                normals = obj.modifiers.new("Edge reflections", "WEIGHTED_NORMAL")
                normals.keep_sharp = True
        self.parts.clear()

    def bands(self, name, rows, paint, bevel=0, circular=False, smooth=False):
        """Loft a row of sections. With circular=True the first and last meet."""
        n, count = len(rows[0]), len(rows)
        faces = []
        for i in range(count if circular else count - 1):
            a = i * n
            b = (i + 1) % count * n
            for j in range(n):
                k = (j + 1) % n
                faces.append((a + j, a + k, b + k, b + j))
        if not circular:
            faces.extend([tuple(reversed(range(n))), tuple(range((count - 1) * n, count * n))])
            if isinstance(paint, list):
                # Two cap faces would advance the finish offset for each
                # subsequent vane in the combined animation mesh.
                assert len(paint) == n
                paint = paint * (count - 1) + [paint[0], paint[-1]]
        self.mesh(name, [v for row in rows for v in row], faces, paint, bevel, smooth)

    def plate(self, name, corners, depth, thick, paint, bevel=0):
        front = [self.place(pt, depth) for pt in corners]
        # Deep housings flare outwards with the cockpit shell. A short
        # straight web remains behind the face for the bevel to roll into.
        web = min(12, thick)
        back = [self.place(pt, depth + thick - web) - Vector((0, 0, web * .001)) for pt in corners]
        self.bands(name, [front, back], paint, bevel)

    def block(self, cx, cy, w, h, depth, paint, bevel=.83, cut=1.9, angle=0, thick=7, name="Panel"):
        self.plate(name, stepped(cx, cy, w, h, cut, angle), depth, thick, paint, bevel)

    def button(self, x, y, r, depth, paint, h=None, sides=24, bevel=.42, thick=3, angle=0):
        self.plate("Control", oval(x, y, r, h or r, sides, angle), depth, thick, paint, bevel)

    def screw(self, x, y, r, depth, cap="rivets"):
        self.button(x, y, r, depth, "seal", sides=16, bevel=.27, thick=3.7)
        self.button(x, y, .74 * r, depth - .74, cap, sides=16, bevel=.38)
        self.button(x, y, .346 * r, depth - .809, "carbon", sides=6, bevel=0,
                    angle=sin(.76 * x + y))

    def border(self, outer, inner, depth, thick, paint, bevel=.56, inset=0, name="Bezel"):
        """An open, bevelled ring. The flat inner edge follows the live screen."""
        a = [self.place(p, depth) for p in outer]
        b = [self.place(p, depth + inset) for p in inner]
        c = [p - Vector((0, 0, thick * .001)) for p in b]
        d = [p - Vector((0, 0, thick * .001)) for p in a]
        self.bands(name, [a, b, c, d], paint, bevel, circular=True)

    def rail(self, name, points, section, paint, bevel=.28, smooth=False):
        """Sweep a depth-varying channel through pixel-space guide points."""
        path = [Vector(p) for p in points]
        rows = []
        for k, p in enumerate(path):
            tangent = (path[min(len(path) - 1, k + 1)] - path[max(k - 1, 0)]).normalized()
            normal = Vector((-tangent.y, tangent.x))
            rows.append([self.place(p + normal * delta, depth) for delta, depth in section])
        self.bands(name, rows, paint, bevel, smooth=smooth)

    def strip(self, points, width, depth, paint, thick=4, bevel=.39, center=0, name="Strip"):
        r = width * .5
        self.rail(name, points, [(center - r, depth), (center + r, depth),
                                 (center + r, depth + thick), (center - r, depth + thick)],
                  paint, bevel)
