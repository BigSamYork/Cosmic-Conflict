"""Render all campaign awards as a transparent 4 × 2 atlas using Blender 4.5.

    blender --background --factory-startup -P tools/fleet/build_campaign_medals.py

The camera is orthographic, with three samples per logical UI pixel in each
axis. To try a lower sample count without touching the game or editable source,
append -- --preview .tools/fleet/medals --samples 8. --optix is optional.
"""

import argparse
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/fleet"))
from build_cockpits_and_guns import configure
from cockpit_geometry import Bridge, oval, pigment, stepped

# In CampaignHonors.MEDALS order. One unit in display space is half a millimetre.
# Name, main casting, relief, recessed enamel, ribbon, stripe.
AWARDS = (
    ("Surviving Hardware", "bronze", "copper", "252a2d", "36555d", "bf6637"),
    ("First Light", "bronze", "gilt", "342531", "713935", "e2b770"),
    ("Orbital Pathfinder", "nickel", "silver", "152e44", "295672", "78abc1"),
    ("Four-World Star", "brass", "gilt", "163733", "2a6359", "dfb460"),
    ("Void Compass", "nickel", "silver", "18202d", "24384c", "cb6650"),
    ("Stellar Crest", "brass", "gilt", "48222d", "682b37", "e0b36b"),
    ("Nova Laureate", "brass", "silver", "183a40", "1c505c", "bd9b52"),
    ("Cosmic Apex", "gilt", "silver", "28233e", "443264", "e4ba60"),
)
METALS = {
    "bronze": ("885841", .35), "brass": ("c19052", .31),
    "nickel": ("84919c", .32), "silver": ("e3e4dc", .24),
    "copper": ("df9663", .28), "gilt": ("ffd07e", .25),
    "tarnish": ("49392f", .49), "gunmetal": ("343b40", .4),
}
ATLAS = "campaign_medals.png"
ART = "Campaign honors.blend"
CY = 100


def radial(angle, radius, x=0, y=CY):
    return x + sin(angle) * radius, y - cos(angle) * radius


class Awards(Bridge):
    def __init__(self):
        super().__init__("Display stand", (600, 310), flat=True)
        self.rig = self.collection

    def _lights(self):
        # A narrow strip is reflected in the burnished bevels. The larger
        # off-axis boxes pick up alternate faces of the struck relief.
        for name, at, size, tint, energy in [
            ("Upper softbox", (-1.18, .96, .47), (1.04, .39), (1, .94, .83), 40),
            ("Rim light", (1.0, .13, .03), (.35, 1.15), (.74, .87, 1), 13),
            ("Lower reflection", (.25, -.84, .11), (.95, .115), (1., .8, .56), 4.2),
            ("Fill", (.082, .51, 1.34), (1.36, .46), (.9, .96, 1), 4.2),
        ]:
            data = bpy.data.lights.new(name, type="AREA")
            data.shape = "RECTANGLE"
            data.size, data.size_y = size
            data.energy = energy
            data.color = tint
            obj = bpy.data.objects.new(name, data)
            self.collection.objects.link(obj)
            obj.location = at
            obj.rotation_euler = (Vector((0, 0, -.25)) - obj.location).to_track_quat("-Z", "Y").to_euler()

    def material(self, name):
        key = "Medallion / " + name
        if key in bpy.data.materials:
            return bpy.data.materials[key]
        metal = name in METALS
        weave = name.startswith("ribbon ")
        color, roughness = METALS[name] if metal else (name.split()[-1], .61 if weave else .29)
        material = bpy.data.materials.new(key)
        material.diffuse_color = pigment(color)
        material.use_nodes = True
        nodes, link = material.node_tree.nodes, material.node_tree.links.new
        face = nodes.get("Principled BSDF")
        face.inputs["Base Color"].default_value = material.diffuse_color
        face.inputs["Metallic"].default_value = .95 if metal else 0
        face.inputs["Roughness"].default_value = roughness
        if not (metal or weave):
            face.inputs["Coat Weight"].default_value = .14
            face.inputs["Coat Roughness"].default_value = .23
            return material
        coord = nodes.new("ShaderNodeTexCoord").outputs["Object"]
        if weave:
            face.inputs["Sheen Weight"].default_value = .24
            # The broader ribs run across the tightly spaced warp threads.
            pattern = nodes.new("ShaderNodeMath")
            pattern.operation = "MULTIPLY"
            for i, axis in enumerate("YX"):
                rib = nodes.new("ShaderNodeTexWave")
                rib.bands_direction = axis
                rib.inputs["Scale"].default_value = (476, 853)[i]
                rib.inputs["Distortion"].default_value = .48
                link(coord, rib.inputs["Vector"])
                link(rib.outputs["Fac"], pattern.inputs[i])
            height = pattern.outputs[0]
        else:
            vector = nodes.new("ShaderNodeVectorMath")
            vector.operation = "MULTIPLY"
            vector.inputs[1].default_value = (.11, 3.4, 2.5)
            link(coord, vector.inputs[0])
            grain = nodes.new("ShaderNodeTexNoise")
            grain.inputs["Scale"].default_value = 475
            grain.inputs["Detail"].default_value = 2.1
            link(vector.outputs[0], grain.inputs["Vector"])
            height = grain.outputs["Fac"]
            scuff = nodes.new("ShaderNodeMapRange")
            scuff.inputs["To Min"].default_value = roughness - .07
            scuff.inputs["To Max"].default_value = roughness + .07
            link(height, scuff.inputs["Value"])
            link(scuff.outputs["Result"], face.inputs["Roughness"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .71 if weave else .19
        bump.inputs["Distance"].default_value = .00039 if weave else .00019
        link(height, bump.inputs["Height"])
        link(bump.outputs[0], face.inputs["Normal"])
        return material

    def place(self, pixel, depth):
        return super().place(self.origin + Vector(pixel), 250 + depth)

    def roll(self, name, cy, profile, finish, bevel=0, sides=120, smooth=False):
        """Turn a closed profile about the axis of the die or the hanger."""
        rows = [[self.place(radial(tau * i / sides, radius, y=cy), depth)
                 for i in range(sides)] for radius, depth in profile]
        self.bands(name, rows, finish, bevel, circular=True, smooth=smooth)

    def ribbon(self, index, fabric, stripe):
        # Double the fabric over the suspension bar. Each leg twists into the
        # narrowing return, giving real cast shadows and a V-shaped fold.
        for side in (-1, 1):
            rows = []
            n = 36
            dyes = ["ribbon " + ("e9d7b3" if i in (5, 6, 32, 33)
                                 else stripe if 9 <= i < 15 or 27 <= i < 30 else fabric)
                    for i in range(n)]
            for step in range(13):
                t = step / 12
                front, back = [], []
                for i in range(n + 1):
                    u = i / n
                    x = side * ((1 - t) * (u * 41 - .35) + t * (u * 23 - 10))
                    y = 14.2 + t * (28.4 - u * 4.8)
                    z = 2.5 + side * 3.15 * t + 2.1 * sin(2 * pi * u + .55 * t)
                    z += .96 * sin(7 * pi * u - t) + 1.1 * cos(3 * pi * t) - .56 * t * u
                    front.append(self.place((x, y), z))
                    back.append(self.place((x, y), z + 1.3))
                rows.append(front + back[::-1])
            self.bands("Grosgrain", rows, dyes + [dyes[-1]] + dyes[::-1] + [dyes[0]], smooth=True)
        self.block(0, 11.8, 86, 14.8, -3.7, self.rim, .92, 2.4, thick=11, name="Pin bar")
        pin_width = 13 + 9.4 * index
        self.block(0, 11.8, pin_width, 11, -4, "111921", .24, 1, name="Cloisonné")
        self.border(stepped(0, 11.8, pin_width + 3, 13.6, 1.8),
                    stepped(0, 11.8, pin_width - .5, 10.7, 1),
                    -4.62, 1.87, self.relief, .36, .34, name="Burnished edge")
        if index < 7:
            for side in (-1, 1):
                # Tapered shoulders terminate the centre inlay at the pin ends.
                x = pin_width / 2 + 2.5
                outline = [(side * u, v) for u, v in (
                    (x, 7), (39.2, 7), (41.1, 9), (41.1, 14.6), (39.2, 16.6), (x, 16.6))]
                self.plate("Shoulders", outline, -4.3, 1.7, self.rim, .53)
                if index < 6:
                    self.block(side * (.5 * x + 19.7), 11.8, 37 - x, 1.2, -4.76, self.relief,
                               .24, .61, thick=1, name="Fluting")
        for i in range(index + 1):
            x = (i - index * .5) * 9.4
            pin = [(x + dx, y) for dx, y in ((-2.55, 7.52), (2.55, 7.52), (2.55, 14.56),
                                              (0, 16.19), (-2.55, 14.56))]
            self.plate("Service marks", pin, -5.82, 2.24, "e7dfc2", .72)
        self.block(0, 39.8, 27.5, 6.55, -3.5, self.rim, .81, 1.4, thick=11, name="Return clasp")
        self.block(0, 37.74, 26.1, 1.8, -4.11, self.relief, .51, .8, thick=2, name="Lip")
        self.roll("Suspension ring", 46,
                  [(6 + 1.39 * cos(tau * i / 12), -5.2 + 1.39 * sin(tau * i / 12))
                   for i in range(12)], self.relief, sides=48, smooth=True)
        # Raised saddles pass over the free ring. Each foot returns to the
        # folded clasp or to a tongue on the upper edge of the casting.
        self.block(0, 52.65, 6.4, 8.87, -1.83, self.rim, .54, 1.27, name="Tongue")
        for y, base in ((40, -2), (52, -.5)):
            strap = [(-2.08, 3.12), (2.08, 3.12), (2.08, 1.84), (-2.08, 1.84)]
            rows = [[self.place((x, y + r), base) for x, r in strap]]
            for k in range(13):
                a = pi * k / 12
                rows.append([self.place((x, y + r * cos(a)), -5.2 - r * sin(a)) for x, r in strap])
            rows.append([self.place((x, y - r), base) for x, r in strap])
            self.bands("Saddle", rows, self.rim, .21)

    def casting(self):
        self.plate("Struck blank", oval(0, CY, 48.6, 48.6, 128), 1.18, 4.5, self.rim, .72)
        self.roll("Rolled edge", CY, [(48, 3.6), (49, 2.4), (49, -.2), (47.5, -1.63),
                                      (46.4, -1.63), (45.7, -.22), (40.5, -.22),
                                      (39.9, -1.16), (38.4, -1.16), (37.5, .43), (37.5, 2.7)],
                  self.rim, .16)
        self.roll("Glint", CY, [(48.6, -.88), (47.6, -2), (46.8, -1.96), (47, .31)],
                  self.relief, .17)
        self.roll("Burnished inner rim", CY, [(39.6, -.9), (39.2, -1.52), (38.3, -1.52),
                                             (37.56, -.3), (38, .43)], self.relief, .13)
        self.plate("Recessed enamel", oval(0, CY, 38, 38, 120), .32, 2.24, self.field, .38)
        self.roll("Patina", CY, [(45.5, -.51), (43.9, -.51), (44, 1), (45.5, 1)], "tarnish", .11)
        for i in range(60):
            a = tau * i / 60
            self.block(*radial(a, 42.2), 1.26 if i % 5 else 2.26, 2.34, -.79,
                       self.relief, .21, .32, a, thick=1, name="Reeding")

    def star(self, radii, recess, paint, base=-1.3, crown=-9, valley=-2, angle=0, y=CY):
        # One continuous tipped relief. Sharp ridges split each ray and the
        # skirts sit inside the enamel or a second die under the main casting.
        n = len(radii) * 2
        profile = [radial(angle + tau * i / n, radii[i // 2] if i % 2 == 0 else recess, y=y)
                   for i in range(n)]
        points = [self.place((0, y), crown)]
        points += [self.place(p, valley if i % 2 else base) for i, p in enumerate(profile)]
        points += [self.place(p, 1.1) for p in profile]
        faces = []
        for i in range(n):
            j, k = i + 1, (i + 1) % n + 1
            faces.extend([(0, j, k), (k, j, j + n, k + n)])
        faces.append(tuple(range(n + 1, 2 * n + 1)))
        self.mesh("Star relief", points, faces, paint, .29)

    def inset(self, x, y, width, finish, sides=48, depth=-2.3, edge=None):
        self.plate("Collet", oval(x, y, width, width, sides), depth + .4, 3.5,
                   edge or self.relief, .34)
        rows = [[self.place(pt, depth + d) for pt in oval(x, y, width * k, width * k, sides)]
                for k, d in ((.68, 1.4), (.7, .17), (.62, -.5), (.43, -.88), (.21, -1.02))]
        self.bands("Cabochon", rows, finish, smooth=sides > 8)

    def wreath(self):
        # A raised midrib and two inclined facets per laurel leaf.
        for side in (-1, 1):
            branch = [radial(pi + side * i * .077, 30.6) for i in range(31)]
            self.strip(branch, 1.57, -.79, "gilt", bevel=.19, name="Laurel branch")
            for i in range(8):
                a = pi + side * (.15 + i * .264)
                for off in (-1, 1):
                    stem = radial(a, 30.6)
                    tip = radial(a + side * .35, 30.6 + off * 5.85)
                    mid = Vector(stem).lerp(Vector(tip), .5)
                    left, right = [radial(a, sign * 2.1, *mid) for sign in (-1, 1)]
                    pts = [self.place(p, -.57) for p in (stem, left, tip, right)]
                    pts += [self.place(mid, -2.54), self.place(mid, .59)]
                    faces = [(k, i, (i + 1) % 4) for k in (4, 5) for i in range(4)]
                    self.mesh("Laurel leaves", pts, faces, "gilt", .16)

    def device(self, index):
        if index == 0:
            self.star([34] * 4, 14, self.relief)
            self.inset(0, CY, 10.2, "gunmetal", 6, -11, "bronze")
            self.plate("Hub", oval(0, CY, 4.8, 4.8, 6), -12.5, 1.4, self.relief, .41)
            for i in range(8):
                self.inset(*radial((i + .5) * tau / 8, 29.8), 2.4, "gunmetal", 6)
        elif index == 1:
            for i in range(-5, 6):
                self.block(*radial(i * .28, 25.5), 1.9, 13.5, -.73, "brass",
                           .32, .5, i * .28, name="First rays")
            self.star([34, 31, 22, 31], 11.5, self.relief, y=CY + 2)
            self.strip([(-29, CY + 8), (-13, CY + 8), (13, CY + 8), (29, CY + 8)],
                       2.5, -1.73, self.relief, bevel=.39, name="Horizon")
            self.inset(0, CY + 2, 8.4, "copper", depth=-10.5)
        elif index == 2:
            self.border(oval(0, CY, 35.3, 19, 84, -.48), oval(0, CY, 32.5, 16.3, 84, -.48),
                        -.95, 2.4, "gilt", .44, name="Ecliptic")
            self.star([29] * 5, 12.1, self.relief, -2.4, -9, -3)
            self.inset(*radial(1.09, 33), 4, "gilt")
        elif index == 3:
            self.star([34, 21] * 4, 12.7, self.relief)
            for i, gem in enumerate(("c3331d", "2e92bb", "9d4ec7", "27885a")):
                self.inset(*radial((i + .5) * tau / 4, 28), 5.53, gem, edge="silver")
        elif index == 4:
            self.roll("Compass card", CY, [(28, -.44), (26, -.44), (26, 1), (28, 1)], "brass", .21)
            self.star([35, 24] * 4, 10.2, self.relief)
            self.star([35, 9, 35, 9], 6.7, "copper", -2.4, -11.5, -6.7)
            self.inset(0, CY, 6, self.field, depth=-12)
        elif index == 5:
            for side in (-1, 1):
                for k in range(3):
                    x, y = 25 - 4.5 * k, CY - 11 + 6.8 * k
                    wing = [(10, y + 3), (x + 9, y - 1), (x + 4, y + 5), (11, y + 9)]
                    self.plate("Flight crest", [(side * u, v) for u, v in wing],
                               -1.5, 3.4, "silver", .57)
            self.star([31.2, 21.5, 29.6, 29.6, 21.5], 10.9, self.relief, -2.65, -10, -3.4)
        elif index == 6:
            self.wreath()
            self.star([24.4] * 7, 11.8, self.relief)
            self.inset(0, CY, 6, self.field, depth=-10, edge="gilt")
        elif index == 7:
            self.star([32.7] * 8, 14.2, "gilt", -1.3, -7.5, -1.8, pi / 8)
            self.star([36, 26] * 4, 11.9, self.relief, -2.5, -12, -5.3)
            self.inset(0, CY, 9.4, self.field, 8, -13, "gilt")
            self.star([5.5] * 4, 2.37, "gilt", -14, -15.9, -14.5)
        else:
            raise ValueError(f"Missing die for medal {index}")

    def award(self, index, specs):
        name, self.rim, self.relief, self.field, fabric, stripe = specs
        self.collection = bpy.data.collections.new(name)
        self.rig.children.link(self.collection)
        self.origin = Vector((75 + 150 * (index % 4), 155 * (index // 4)))
        self.ribbon(index, fabric, stripe)
        self.casting()
        self.device(index)
        self.finish()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    scene = configure(args)
    scene.name = "Campaign honors"
    scene.unit_settings.scale_length = .5
    scene.world.color = (.064, .074, .089)
    matrix = Awards()
    for index, design in enumerate(AWARDS):
        matrix.award(index, design)
    scene.collection.children.link(matrix.rig)
    scene.camera = matrix.camera
    scene.render.resolution_x, scene.render.resolution_y = [value * 3 for value in matrix.size]
    dest = args.preview or ROOT / "current_dev/assets/catalogue"
    dest.mkdir(exist_ok=True, parents=True)
    scene.render.filepath = str((dest / ATLAS).resolve())
    bpy.ops.render.render(write_still=True)
    if not args.preview:
        scene.render.filepath = "//../current_dev/assets/catalogue/" + ATLAS
        scene.cycles.device = "CPU"
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Art" / ART), compress=True)
    print("MEDAL_OK", dest / ATLAS)


if __name__ == "__main__":
    main()
