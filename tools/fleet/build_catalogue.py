"""Build the twelve market equipment portraits and their editable Blender source.

Run with Blender 4.5 from the repository root
    blender --background --factory-startup -P tools/fleet/build_catalogue.py
    <godot> --path current_dev --script <absolute path to render_catalogue.gd>

The Godot pass supplies the four ships, photographs the six arrival planets and
packs both atlases. Intermediates stay under .tools/fleet/catalogue by default.
Use -- --only shield --samples 8 for a quick preview. The default render uses
Cycles on the CPU. --optix selects an available Nvidia device.
"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/fleet"))
from build_cockpits_and_guns import configure
from cockpit_geometry import Bridge, FINISHES, EMISSION, pigment, stepped

ART = ROOT / "Art/Market equipment.blend"
STILLS = ROOT / ".tools/fleet/catalogue"
UP, RIGHT, FRONT = (0, 0, 1), (1, 0, 0), (0, -1, 0)
FINISHES.update({
    "porcelain": ("d4d2c6", .28, .38),
    "blue-grey": ("667f95", .48, .33),
    "navy": ("263741", .43, .36),
    "oxide": ("aa4f2e", .46, .38),
    "copper": ("b77945", .74, .28),
    "bronze": ("705234", .67, .37),
    "pump": ("44819a", .42, .29),
    "ore": ("8f5f37", .42, .54),
    "deposit": ("e4a65a", .6, .30),
    "rock": ("4f3c2c", .31, .53),
    "iron": ("694a39", .51, .46),
    "neon": ("51cbde", .13, .21),
    "scatter": ("f1792a", .21, .26),
    "filament": ("ffe4b2", .11, .28),
    "star": ("fee1a1", .1, .24),
    "phase": ("1c9fbf", .11, .41),
})
EMISSION.update(neon=2.76, scatter=1.19, filament=3.06, star=5.26, phase=1.36)


def plane(axis):
    n = Vector(axis).normalized()
    u = Vector(UP).cross(n).normalized() if abs(n.z) < .998 else Vector(RIGHT)
    return u, n.cross(u), n


def field_shader(name, color, energy, fade, amount):
    # Emissive shells with a physically angled falloff. Fields are brighter
    # at the limb. Cones fade along their axis and through the thinner rim.
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = pigment(color)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new

    def math(op, a, b=0):
        node = nodes.new("ShaderNodeMath")
        node.operation = op
        for i, val in enumerate((a, b)):
            if isinstance(val, (int, float)):
                node.inputs[i].default_value = val
            else:
                link(val, node.inputs[i])
        return node.outputs[0]

    normal = nodes.new("ShaderNodeNewGeometry")
    dot = nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    link(normal.outputs["Normal"], dot.inputs[0])
    link(normal.outputs["Incoming"], dot.inputs[1])
    facing = math("ABSOLUTE", dot.outputs["Value"])
    if fade == "dome":
        weight = math("ADD", .177, math("POWER", math("SUBTRACT", 1, facing), 1.62))
    else:
        coords = nodes.new("ShaderNodeTexCoord")
        xyz = nodes.new("ShaderNodeSeparateXYZ")
        link(coords.outputs["Generated"], xyz.inputs[0])
        falloff = xyz.outputs["Z"] if fade == "up" else math("SUBTRACT", 1, xyz.outputs["X"])
        toward = math("POWER", facing, 1.28 if fade == "up" else .73)
        weight = math("MULTIPLY", math("POWER", falloff, 1.45 if fade == "up" else 1.01), toward)
        if fade == "up":
            mist = nodes.new("ShaderNodeTexNoise")
            mist.inputs["Scale"].default_value = 6.61
            mist.inputs["Detail"].default_value = 2.42
            link(coords.outputs["Generated"], mist.inputs["Vector"])
            weight = math("MULTIPLY", weight, math("POWER", mist.outputs["Fac"], 1.33))
    mix = nodes.new("ShaderNodeMixShader")
    clear = nodes.new("ShaderNodeBsdfTransparent")
    emit = nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = pigment(color)
    emit.inputs["Strength"].default_value = energy
    link(math("MULTIPLY", weight, amount), mix.inputs[0])
    link(clear.outputs[0], mix.inputs[1])
    link(emit.outputs[0], mix.inputs[2])
    link(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
    return m


class Kit(Bridge):
    """Equipment-scale meshes in millimetres, lit with a shared softbox rig."""

    def _camera(self):
        super()._camera()
        self.eye = (.51, -.82, .54)

    def _lights(self):
        for title, at, color, size, height, power in [
            ("Main", (-.31, -.44, .50), (.87, .951, 1.0), .63, .23, 12.3),
            ("Work light", (.34, -.05, .18), (1., .806, .659), .23, .48, 3.1),
            ("Edge glint", (.04, .39, .36), (.65, .831, 1.0), .82, .085, 8),
            ("Floor bounce", (-.19, -.16, -.36), (.44, .615, .72), .43, .49, 2.4)]:
            data = bpy.data.lights.new(title, type="AREA")
            data.shape = "RECTANGLE"
            data.size, data.size_y = size, height
            data.color, data.energy = color, power
            source = bpy.data.objects.new(title, data)
            self.collection.objects.link(source)
            source.location = at
            source.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()

    def material(self, name):
        glow = {
            "shield field": ("498bdb", 1.23, "dome", .93),
            "induction field": ("5ec6eb", 1.01, "dome", .41),
            "beam": ("5ec4e1", 1.44, "right", .73),
            "lamp cone": ("ffd89b", 1.42, "right", .67),
            "flare gas": ("f28a23", 2.32, "up", 1.71),
        }
        if name in glow:
            key = "Field / " + name
            return bpy.data.materials.get(key) or field_shader(key, *glow[name])
        return super().material(name)

    def fit(self):
        # Fit actual vertex projections, including luminous shells. Keep a
        # transparent gutter around the artwork for filtered atlas draws.
        eye = Vector(self.eye).normalized()
        rot = (-eye).to_track_quat("-Z", "Y")
        to_screen = rot.inverted()
        points = [to_screen @ p for verts, _ in self.parts.values() for p in verts]
        lo = Vector(min(v[i] for v in points) for i in range(3))
        hi = Vector(max(v[i] for v in points) for i in range(3))
        self.camera.location = rot @ ((hi + lo) * .5) + eye * .83
        self.camera.rotation_euler = rot.to_euler()
        self.camera.data.ortho_scale = max(hi.x - lo.x, hi.y - lo.y) * 1.124

    def lamp(self, pos, rgb, power=.24, radius=11):
        bulb = bpy.data.lights.new("Glare", type="POINT")
        bulb.energy, bulb.color = power, rgb
        bulb.shadow_soft_size = radius * .001
        lamp = bpy.data.objects.new("Glare", bulb)
        lamp.location = Vector(pos) * .001
        self.collection.objects.link(lamp)

    def shell(self, name, at, sections, color, axis=UP, bevel=1.51, angle=0):
        u, v, n = plane(axis)
        rows = []
        for z, w, h, cut in sections:
            points = stepped(0, 0, w, h, cut, angle)
            rows.append([(Vector(at) + u * x + v * y + n * z) * .001 for x, y in points])
        self.bands(name, rows, color, bevel)

    def block(self, at, size, color, cut=3.2, bevel=1.31, angle=0, name="Cover"):
        w, h, z = size
        self.shell(name, at, [(-.5 * z, w, h, cut), (.5 * z, w, h, cut)],
                   color, bevel=bevel, angle=angle)

    def spin(self, name, at, profile, color, axis=UP, hollow=False, bevel=.631, sides=48, smooth=True):
        u, v, n = plane(axis)
        loop = [u * cos(tau * j / sides) + v * sin(tau * j / sides) for j in range(sides)]
        rows = [[(Vector(at) + n * z + step * r) * .001 for step in loop] for z, r in profile]
        self.bands(name, rows, color, bevel, circular=hollow, smooth=smooth)

    def disc(self, at, r, depth, color, axis=UP, bevel=.94, sides=48, name="Seat"):
        self.spin(name, at, [(-depth * .5, r), (depth * .5, r)], color, axis, bevel=bevel,
                  sides=sides, smooth=sides > 12)

    def rim(self, at, r, width, depth, color, axis=UP, bevel=.93, name="Ring"):
        self.spin(name, at, [(-depth * .5, r), (depth * .5, r),
                             (depth * .5, r - width), (-depth * .5, r - width)],
                  color, axis, hollow=True, bevel=bevel)

    def dome(self, at, radius, height, color, axis=UP, name="Lens"):
        profile = [(sin(t) * height, cos(t) * radius)
                   for t in (1.568 * i / 20 for i in range(21))]
        self.spin(name, at, profile, color, axis, bevel=0, sides=64)

    def cable(self, a, b, r, color, tip=None, name="Tube"):
        span = Vector(b) - Vector(a)
        self.spin(name, a, [(0, r), (span.length, tip if tip is not None else r)], color, span,
                  bevel=min(r * .25, .66), sides=24)

    def bolt(self, at, axis=UP, radius=3.4):
        self.disc(at, radius, 2.4, "carbon", axis, .42, 16)
        self.disc(Vector(at) + Vector(axis) * 1.07, radius * .71, 1.5, "alloy", axis, .24, 8)
        self.disc(Vector(at) + Vector(axis) * 1.76, radius * .334, .44, "navy", axis, .08, 6)


def primary(m):
    m.eye = (.8, -.61, .78)
    m.shell("Emitter case", (0, 0, -5), [(-102, 76, 56, 11), (-91, 93, 67, 15),
            (-31, 93, 67, 15), (-23, 78, 56, 11), (77, 53, 37, 8),
            (94, 47, 31, 7)], "navy", FRONT, 3.4)
    m.shell("Terminal ring", (0, 0, -5), [(69, 57, 42, 9), (91, 51, 36, 8),
            (98, 44, 31, 8)], "alloy", FRONT)
    m.shell("Emitter recess", (0, 0, -5), [(96, 36, 23, 7), (100, 32, 20, 6)],
            "rubber", FRONT, 1.1)
    m.shell("Bridge", (0, 0, -5), [(-38, 96, 71, 16), (-26, 96, 71, 16),
            (-18, 81, 64, 11)], "grey", FRONT, 2.36)
    for s in (-1, 1):
        # Paired metallic shoulders roll into the same front collar.
        m.shell("Rolled cheek", (s * 25, 0, 5), [(-25, 34, 45, 9),
                (-6, 32, 41, 9), (66, 11, 22, 4), (74, 9, 12, 3)],
                "blue-grey", FRONT, 2.36)
        m.cable((s * 21, 62, 29), (s * 11, -69, 12), 10.21, "graphite", 6.17, "Dark channel")
        m.cable((s * 21, 61, 37.6), (s * 11, -69, 17), 4.27, "phase", 3.23, "Guide")
        m.block((s * 35, 63, 19), (21, 64, 25), "blue-grey", 5, 2.1)
        m.block((s * 42, 85, -1), (10, 12, 35), "ochre", 3, 1.3)
        m.bolt((s * 34, 80, 31))
    m.block((0, 67, 26), (26, 76, 14), "alloy", 6, 1.89)
    for i in range(4):
        m.block((0, 52 + i * 11, 33), (17, 5, 3), "navy", 1, .56)
    m.lamp((0, -3, 34), (.12, .69, .99), .048)


def socket(m, x, z, front, r, accent, core):
    center = Vector((x, -front, z))
    def at(t):
        return center + Vector(FRONT) * (t * r)
    m.disc(at(-.061), r, .36 * r, "navy", FRONT)
    m.rim(at(.12), 1.05 * r, .22 * r, .41 * r, "alloy", FRONT, r * .048)
    m.disc(at(.125), .81 * r, .08 * r, "rubber", FRONT)
    m.rim(at(.194), .722 * r, .091 * r, .134 * r, accent, FRONT, r * .018)
    m.dome(at(.15), .54 * r, .075 * r, core, FRONT)


def secondary(m):
    m.eye = (.69, -.98, .58)
    m.shell("Single optical bay", (0, 0, 0), [(-76, 79, 94, 13), (-52, 112, 112, 19),
            (22, 120, 120, 18), (42, 111, 110, 18)], "porcelain", FRONT, 4.21)
    m.shell("Control bus", (0, 0, 3), [(-67, 104, 109, 19), (-41, 121, 121, 19),
            (-31, 121, 121, 19)], "grey", FRONT, 2.73)
    m.shell("Pressure fit", (0, 0, 0), [(24, 121, 121, 17), (38, 121, 121, 17),
            (47, 109, 109, 17)], "graphite", FRONT, 3.1)
    m.shell("Ceramic collar", (0, 0, 0), [(37, 122, 122, 17), (48, 117, 117, 20),
            (52, 114, 114, 20)], "ivory", FRONT, 2.1)
    socket(m, 0, 0, 50, 46, "copper", "smoke")
    for s in (-1, 1):
        for t in (-1, 1):
            m.bolt((39 * s, -52, 39 * t), FRONT)
        m.block((s * 57, 2, 0), (9, 33, 68), "navy", 3, 2)
        m.block((s * 60, -5, 5), (11, 13, 38), "ochre", 2.2, 1.7)
    m.block((0, 21, 59), (51, 61, 17), "navy", 6, 3.2)
    m.block((0, 19, 67), (39, 43, 6), "steel", 5, 1.4)
    m.block((0, 11, 71), (23, 6, 4), "grey", 1.3, .83)


def swarm(m):
    m.eye = (.35, -1, .306)
    edge = [(-91, -37), (-41, 52), (-19, 76), (19, 76), (41, 52),
            (91, -37), (84, -62), (66, -74), (-66, -74), (-84, -62)]
    def frame(profiles, color, name):
        rows = [[Vector((x * width, y, z * width)) * .001 for x, z in edge] for y, width in profiles]
        m.bands(name, rows, color, 2.4)
    frame([(64, .69), (39, .96), (7, .96), (-5, 1), (-48, 1)], "navy", "Triple fairing")
    frame([(41, .96), (18, 1.03), (12, 1.03)], "blue-grey", "Backplate")
    frame([(-31, 1.024), (-43, 1.024), (-50, .986)], "steel", "Faceplate")
    frame([(-48, .933), (-52, .93)], "pump", "Cooling jacket")
    for x, z in [(0, 32), (-39, -32), (39, -32)]:
        socket(m, x, z, 52, 31, "guide", "smoke")
    for x, z in [(-7, -56), (7, -56), (-47, 22), (47, 22)]:
        m.bolt((x, -52, z), FRONT, 3.89)
    m.block((0, -2, 75), (27, 27, 9), "blue-grey", 4, 2.31)
    m.block((0, -8, 79), (16, 7, 5), "ochre", 2, 1.1)


def emp(m):
    m.eye = (.43, -.83, .77)
    m.spin("Induction coil", (0, 0, 0), [(-66, 38), (-58, 53), (-28, 53),
           (-16, 68), (3, 68)], "graphite", sides=16, bevel=2.2, smooth=False)
    for z in (-47, -37, -27):
        m.rim((0, 0, z), 59, 11, 6, "copper")
    m.rim((0, 0, -11), 76, 16, 21, "blue", bevel=3.71)
    m.rim((0, 0, 2), 70, 17, 11, "alloy", bevel=1.91)
    m.rim((0, 0, 5), 51, 13, 9, "navy")
    m.dome((0, 0, 1), 35.1, 37, "blue glass", name="Induction lens")
    m.dome((0, 0, 22), 23, 22, "neon", name="Field origin")
    for j in range(4):
        t = (j + .125) * pi / 2
        m.block((cos(t) * 67, sin(t) * 67, 0), (25, 21, 33),
                "navy", 4, 2, t, "Coil clamp")
        m.bolt((cos(t) * 67, sin(t) * 67, 16))
    m.dome((0, 0, 10), 74, 64, "induction field", name="Induction field")
    for z, r in [(25, 72), (45, 62), (61, 43)]:
        m.rim((0, 0, z), r, 1.54, 2.36, "phase", bevel=.62)
    m.lamp((0, 0, 59), (.05, .71, 1), .58)


def shield(m):
    m.eye = (.21, -1, .25)
    m.spin("Projector base", (0, 0, 0), [(-53, 34), (-44, 47), (-26, 47),
           (-20, 62), (-8, 65), (1, 52)], "navy", bevel=2.77)
    m.rim((0, 0, -31), 51, 8, 10, "grey", bevel=2)
    m.rim((0, 0, -10), 66.4, 14, 10.5, "ivory", bevel=2.3)
    m.rim((0, 0, 0), 54, 16, 9, "blue-grey", bevel=2.4)
    m.rim((0, 0, 6), 44, 11, 8, "blue glass", bevel=2.7)
    m.dome((0, 0, 7), 34, 16, "neon", name="Field source")
    m.dome((0, 0, -8), 102, 100, "shield field", name="Shield envelope")
    m.rim((0, 0, -8), 102, 1.75, 1.8, "guide", bevel=.42)
    m.lamp((0, 0, 30), (.08, .35, .96), .48)


def armor(m):
    m.eye = (.51, -.96, .62)
    for i in range(3):
        x, y, z = (i - 1) * 9, (i - 1) * 8, (i - 1) * 33
        m.shell("Ceramic composite", (x, y, z), [(-12, 161, 113, 23), (-8, 172, 122, 23),
                (7, 172, 122, 23), (13, 155, 110, 21)],
                ("grey", "blue-grey", "ivory")[i], bevel=1.69)
        m.block((x, y, z - 14), (147, 114, 8), "navy", 19, 1.83, name="Elastic backing")
        m.block((x + 41, y - 58, z), (21, 8, 15), "copper", 2, 1.33)
    m.block((9, 8, 46), (134, 94, 3.1), "grey", 15, 1.28)
    m.block((9, 8, 48), (130, 90, 3.13), "ivory", 15, .82)
    for side in (-1, 1):
        for z in (-1, 1):
            m.bolt((9 + side * 46, 8 + z * 29, 49.6))
    m.block((-8, 5, 49.8), (14, 80, 1.2), "rescue", 2.7, .41)
    m.block((4, 5, 49.8), (4, 80, 1.2), "grey", 1.3, .41)


def cooling(m):
    m.eye = (.48, -.71, .94)
    m.block((0, 0, -15), (149, 151, 37), "navy", 18, 3.4, name="Cold plate")
    m.block((0, 0, 1), (134, 134, 17), "carbon", 12, 1.98, name="Heat exchanger")
    for i in range(-3, 4):
        m.block((i * 15, 0, 24), (7.31, 121, 39), "steel", 2.4, 1.62, name="Fin bank")
        m.block((i * 15, 0, 43), (5.93, 100, 3), "edge", 1.74, 1.04)
    for s in (-1, 1):
        m.block((63 * s, 0, 20), (19, 142, 54), "blue-grey", 5, 2.31)
        m.block((0, 68 * s, 18), (122, 18, 59), "pump", 6, 2.61)
        m.block((0, 70 * s, 43), (104, 10, 9), "blue-grey", 4, 1.97)
        m.cable((74 * s, -49, 3), (74 * s, 49, 3), 8.41, "copper", name="Coolant return")
        for t in (-1, 1):
            m.block((s * 72, t * 48, 4), (23, 13, 22), "grey", 3, 1.91)
            m.bolt((63 * s, 58 * t, 47), radius=4.48)


def countermeasures(m):
    m.eye = (.31, -.92, .51)
    m.shell("Dispenser", (0, 0, 0), [(-94, 118, 72, 13), (-78, 154, 96, 19),
            (-32, 154, 96, 19), (-26, 144, 84, 17)], "navy", bevel=3.81)
    m.block((0, 0, -42), (159, 99, 25), "oxide", 19, 3.7)
    m.block((0, 0, -24), (151, 93, 18), "grey", 18, 3.3)
    m.block((0, 0, -15), (129, 59, 12), "graphite", 11, 2.9)
    for side in (-1, 1):
        m.block((32 * side, -49, -55), (28, 12, 39), "steel", 3, 1.82)
        m.bolt((32 * side, -55, -54), FRONT, 5.2)
        m.bolt((58 * side, -31, -15), radius=4)
    # Vary the three burns and their trails while keeping the warm roots
    # aligned with the three dispenser lenses.
    for i, (x, y, z) in enumerate([(-92, -5, 68), (-7, 17, 118), (101, 5, 84)]):
        at = Vector(((i - 1) * 43, 0, -10))
        tip = Vector((x, y, z))
        direction = (tip - at).normalized()
        m.rim(at, 18.1, 5.3, 16, "alloy", bevel=1.39)
        m.disc(at, 13, 8, "filter")
        m.dome(at + Vector(UP), 8.62, 5.1, "scatter", name="Spark source")
        m.spin("Decoy %s gas" % i, tip, [(-(tip - at).length, 5.1), (-48, 8.31),
               (-19, 10.71), (-4, 11.41), (4, 9.61), (9, 6.43), (11, .24)],
               "flare gas", direction, bevel=.21, sides=24)
        m.spin("Decoy jet", tip, [(-41, .14), (-26, 1.4), (-14, 2.7), (-7, 4.2),
               (0, 5.18)], "scatter", direction, bevel=.44, sides=16)
        m.spin("Hot core", tip, [(-10, 2.19), (-7, 4.3), (0, 5.6), (3, 4.2),
               (5, 2.88), (6, .41)], "star", direction, bevel=.61, sides=24)
        m.lamp(at + direction * 14, (1, .31, .07), .047)


def mineral(m, center):
    mesh = bmesh.new()
    bmesh.ops.create_icosphere(mesh, subdivisions=5, radius=1)
    mesh.verts.index_update()
    points = []
    for v in mesh.verts:
        x, y, z = v.co
        r = (33 + 4.1 * sin(4 * x + 3 * z) - 3.8 * cos(4 * x - 2 * z - y) +
             1.92 * cos(13 * x - 11 * y + 6 * z) + .84 * sin(v.index * 4.75))
        p = Vector((x * 1.23 + z * .31, y * .87, z * .96 + y * .16)) * r
        points.append((center + p) * .001)
    faces, colors = [], []
    for face in mesh.faces:
        faces.append(tuple(v.index for v in face.verts))
        x, y, z = face.calc_center_median()
        if abs(z - x * .47 + .21 * sin(6 * y)) < .157:
            colors.append("deposit")
        else:
            colors.append(("rock", "iron", "ore")[round(1 + sin(9 * x - 4 * y + z))])
    mesh.free()
    m.mesh("Mineral specimen", points, faces, colors, smooth=True)


def tractor(m):
    m.eye = (.62, -1, .63)
    axis = Vector((.77, 0, .64)).normalized()
    at = Vector((-58, 0, -63))
    m.spin("Collector", at, [(-42, 30), (-35, 41), (-24, 47), (-9, 53),
           (10, 59), (27, 52)], "navy", axis, bevel=2.71)
    for z, r in [(-24, 47), (-12, 52), (0, 57)]:
        m.rim(at + axis * z, r + 3.8, 9.1, 6.7, "copper", axis, bevel=1.39)
    m.rim(at + axis * 19, 61, 12, 20, "blue-grey", axis, bevel=3.17)
    m.rim(at + axis * 31, 53, 9, 13, "alloy", axis, bevel=1.85)
    m.rim(at + axis * 33, 43, 14, 9.7, "blue glass", axis, bevel=1.31)
    m.dome(at + axis * 26, 32, 25, "neon", axis)
    ore = at + axis * 182
    mineral(m, ore)
    m.cable(at + axis * 33, ore, 38, "beam", 11, "Field")
    m.cable(at + axis * 45, ore, 12, "beam", 5, "Beam")
    m.lamp(at + axis * 56, (.09, .66, .96), .29)
    m.lamp(ore - axis * 50, (.16, .84, 1), .54)


def headlight(m):
    m.eye = (.67, -1, .45)
    axis = Vector((1, 0, .239)).normalized()
    at = Vector((-46, 0, -5))
    m.shell("Lamp housing", at, [(-79, 78, 78, 16), (-68, 95, 95, 17),
            (-9, 119, 119, 23), (6, 121, 121, 24)], "graphite", axis, 4.51)
    m.shell("Rim gasket", at, [(-3, 126, 126, 27), (12, 129, 129, 29),
            (18, 122, 122, 27)], "oxide", axis, 2.74)
    m.shell("Ceramic bezel", at, [(13, 126, 126, 32), (25, 126, 126, 33),
            (32, 118, 118, 29)], "ivory", axis, 2.8)
    m.rim(at + axis * 31, 55, 14, 12, "rubber", axis, bevel=1.7)
    m.rim(at + axis * 35, 49, 9, 11, "alloy", axis, bevel=2.47)
    m.dome(at + axis * 29, 42, 19, "filament", axis)
    m.block((-74, 0, -84), (83, 139, 14), "grey", 15, 2.76)
    for s in (-1, 1):
        m.block((-75, 56 * s, -46), (34, 17, 79), "blue-grey", 5, 3.48)
        m.disc((-75, 59 * s, -16), 19, 14, "alloy", FRONT, 1.72)
        m.bolt((-75, 66 * s, -16), (0, s, 0), 7)
    m.cable(at + axis * 38, at + axis * 175, 37, "lamp cone", 71, "Lamp beam")
    m.lamp(at + axis * 55, (1, .59, .18), .68)


def ammo(m):
    m.eye = (.53, -.91, .61)
    m.shell("Transit case", (0, 0, -38), [(-39, 157, 88, 15), (-31, 182, 107, 17),
            (26, 182, 107, 17), (32, 170, 97, 14)], "blue", bevel=3.11)
    m.block((0, 0, -14), (186, 111, 17), "steel", 13, 2.61)
    m.block((0, 0, -5), (166, 92, 8), "carbon", 11, 2.54, name="Gasket")
    for x in (-64, 64):
        m.block((x, -54, -43), (23, 14, 38), "rubber", 3, 2.1)
        m.block((x, -59, -35), (17, 11, 34), "alloy", 3, 1.53, name="Latch")
        m.bolt((x, -65, -44), FRONT, 4.21)
    m.block((0, -54, -40), (84, 7, 25), "navy", 2.2, 1.08)
    m.block((0, -57, -41), (59, 8, 13), "ochre", 2, 1.43)
    for row in (-1, 1):
        for x in (-60, -20, 20, 60):
            at = Vector((x, 21 * row, 0))
            # The carrier has two stepped rows for quick inspection.
            h = 35 if row < 0 else 63
            m.disc(at, 19.4, 11, "graphite")
            m.spin("Sealed cartridge", at, [(0, 16.9), (h + 6, 16.9),
                   (h + 11, 15.1)], "steel", bevel=1.33, sides=12, smooth=False)
            m.rim(at + Vector(UP) * (h - 2), 17.3, 3.4, 11.5, "ochre", bevel=.73)
            m.disc(at + Vector(UP) * (h + 11), 16.5, 8.8, "navy", bevel=1.16)
            m.disc(at + Vector(UP) * (h + 15), 14.1, 4.7, "alloy", bevel=.83)
            m.disc(at + Vector(UP) * (h + 17), 8.1, 2.7, "graphite", bevel=.39, sides=8)


def flare_reload(m):
    m.eye = (.46, -1, .68)
    m.shell("Refill carrier", (0, 0, -6), [(-46, 142, 99, 12), (-37, 172, 129, 16),
            (-7, 172, 129, 16), (3, 162, 123, 15)], "graphite", bevel=3.14)
    m.block((0, 0, -22), (174, 131, 11), "steel", 16, 1.73)
    m.block((0, 40, 19), (159, 43, 46), "blue", 11, 3.26)
    for x in (-52, 0, 52):
        at = Vector((x, 0, 11))
        m.spin("Reserve cell", at, [(-48, 17), (-39, 23.1),
               (45, 23.1), (54, 19)], "grey", FRONT, bevel=2.11)
        m.rim(at + Vector(FRONT) * 39, 24.1, 5.1, 10.4, "copper", FRONT)
        m.disc(at + Vector(FRONT) * 52, 23.1, 16, "oxide", FRONT, 1.9)
        m.rim(at + Vector(FRONT) * 59, 22.5, 3.1, 8, "brass", FRONT)
        m.disc(at + Vector(FRONT) * 60, 18.3, 8, "scatter", FRONT, 1.7)
        m.disc(at + Vector(FRONT) * 63, 11.3, 3.7, "pilot", FRONT, .82)
    for x in (-80, 80):
        m.block((x, 0, 6), (11, 92, 52), "navy", 4, 1.83)
        m.bolt((x, -32, 32))
    m.block((0, -3, 35), (165, 23, 10), "navy", 5, 2.31, name="Hold down")
    for x in (-69, 69):
        m.bolt((x, -3, 40), radius=4.7)


def main():
    designs = (primary, secondary, swarm, emp, shield, armor, cooling, countermeasures,
               tractor, headlight, ammo, flare_reload)
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=STILLS)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--only", nargs="+", choices=[item.__name__ for item in designs])
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    scene = configure(args)
    scene.name = "Market equipment"
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.cycles.transparent_max_bounces = 12
    for item in designs:
        name = item.__name__
        if args.only and name not in args.only:
            continue
        kit = Kit(name, (512, 512), flat=True)
        item(kit)
        kit.fit()
        kit.finish()
        scene.collection.children.link(kit.collection)
        scene.camera = kit.camera
        scene.render.filepath = str(args.output / (name + ".png"))
        bpy.ops.render.render(write_still=True)
        kit.collection.hide_render = True
        kit.collection.hide_viewport = True
        print("STORED", name, flush=True)
    if args.only:
        return
    base = bpy.data.collections["primary"]
    base.hide_render = False
    base.hide_viewport = False
    scene.camera = next(o for o in base.objects if o.type == "CAMERA")
    scene.render.filepath = "//../.tools/fleet/catalogue/primary.png"
    scene.cycles.device = "CPU"
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ART), compress=True)


if __name__ == "__main__":
    main()
