"""Bake the modular player guns. Run in Blender from the repository root."""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, SIDES, bake, flight_material
from flight_geometry import Airframe, CHINE, OCTAGON
from flight_panels import Surface


def receiver(name):
    s = Airframe(name, "gunmetal")
    s.palette.update(paint="3f505a", stripe="547781", light="59a7ba", ceramic="a9b1ac")
    # The broad, tapered foot intersects the mounting ledge on the host.
    s.loft([(-.68, .138, .126, -.108), (-.51, .216, .178, -.119),
            (-.16, .233, .188, -.135), (.27, .205, .181, -.127),
            (.48, .156, .124, -.091), (.59, .086, .077, -.069)],
           ["alloy", "frame", "seal", "frame", "alloy"],
           profile=OCTAGON, joints=(2, 3))
    return s


def pulse():
    s = receiver("twin_pulse")
    # Rolled steel lip around a deep, smaller cyan aperture. The coloured
    # waist runs continuously from the receiver into the muzzle shroud.
    profile = [(-.727, .114), (-.67, .188), (-.56, .238), (-.33, .245),
               (-.302, .235), (-.276, .242), (.06, .241), (.109, .231),
               (.121, .212), (.145, .21), (.168, .223), (.46, .204),
               (.472, .193), (.49, .20), (.736, .18), (.92, .154),
               (1.12, .15), (1.136, .158), (1.36, .161), (1.397, .168),
               (1.448, .167), (1.462, .146), (1.462, .102), (1.432, .091),
               (1.341, .079), (1.331, .072), (1.343, .059), (1.357, .027)]
    finish = ["alloy", "frame", "paint", "seal", "alloy", "paint", "stripe",
              "alloy", "rubber", "frame", "paint", "seal", "frame", "paint",
              "paint", "alloy", "seal", "frame", "alloy", "alloy", "steel",
              "alloy", "frame", "rubber", "frame", "light", "light"]

    def sleeve(i, j):
        if i in (5, 10, 13) and j in (0, 11):
            return "seal"
        if i == 6 and j in (1, 10):
            return "light"
        return finish[i]

    housing = s.barrel((0, 0, .136), profile, sleeve, count=24, ends=("seal", "glass"))
    for side in SIDES:
        j = 0 if side > 0 else 12
        housing.cover((5.14, 5.91, j + side * .18, j + side * 2.37),
                      "undercoat", .009, slots=3)
    s.loft([(-.39, .109, .062, .324), (-.26, .131, .067, .347),
            (.32, .123, .068, .328), (.92, .060, .041, .275)],
           ["alloy", "frame", "alloy"], profile=OCTAGON)
    return s


def plasma():
    s = receiver("quad_plasma")
    housing = s.loft([(-.77, .163, .162, .128), (-.59, .277, .224, .138),
            (-.43, .307, .248, .14), (.19, .315, .251, .138),
            (.41, .308, .246, .14), (.615, .259, .214, .14)],
           ["alloy", "frame", "paint", "paint", "alloy"], joints=(2, 3))
    for j in (0, 16):
        housing.cover((2.09, 2.90, j - 1.55, j + 1.55), "panel", .007, catches=True)
    s.grille((0, -.052, .378), (.17, .287, .043), 4)
    s.barrel((0, 0, .14), [(.41, .240), (.50, .290), (.536, .316),
               (.607, .316), (.633, .305), (.75, .306), (.767, .320),
               (.829, .322), (.85, .312), (1.20, .303), (1.247, .312),
               (1.387, .312), (1.43, .302), (1.441, .259), (1.41, .24),
               (1.26, .239), (1.197, .223)],
             ["frame", "alloy", "copper", "frame", "seal", "steel", "alloy",
              "frame", "paint", "seal", "ceramic", "ceramic", "steel",
              "frame", "seal", "rubber"], count=32, ends=("frame", "rubber"))
    for i in range(6):
        x, z = .150 * cos(i * tau / 6), .140 + .150 * sin(i * tau / 6)
        s.barrel((x, 0, z), [(1.188, .072), (1.307, .071), (1.354, .074),
                 (1.373, .061), (1.373, .047), (1.292, .041)],
                 ["alloy", "frame", "alloy", "steel", "rubber"],
                 count=12, ends=("frame", "glass"))
    s.barrel((0, 0, .14), [(1.173, .061), (1.32, .065), (1.367, .05), (1.386, .029)],
             ["rubber", "copper", "steel"], count=16, ends=("frame", "light"))
    return s


def tachyon():
    s = receiver("tachyon_beam")
    # Both channels are recessed into the surface of the same solid spine.
    rows = [(-.77, .14, .133, .104), (-.56, .229, .208, .119),
            (-.42, .268, .222, .13), (-.21, .271, .224, .132),
            (.18, .255, .198, .141), (.38, .241, .189, .145),
            (.476, .232, .159, .15), (.51, .214, .133, .16),
            (.62, .215, .131, .165), (1.27, .179, .104, .175),
            (1.71, .148, .082, .193), (1.914, .122, .072, .194),
            (1.962, .109, .066, .196), (1.962, .079, .046, .196),
            (1.929, .069, .043, .196)]
    grid = []
    for i, (y, w, h, z) in enumerate(rows):
        groove = .18 if 7 <= i <= 11 else 0
        grid.append([(x * w, y, z + h * (v - (groove if j in (5, 6, 10, 11) else 0)))
                     for j, (x, v) in enumerate(CHINE)])

    def coating(i, j):
        if i < 7:
            return ["alloy", "paint", "frame", "paint", "paint", "steel", "frame"][i]
        if i >= 11:
            return ["alloy", "steel", "rubber"][i - 11]
        if j in (5, 10):
            return "light"
        if j in (4, 6, 9, 11):
            return "seal"
        return "frame" if j >= 16 else "alloy"

    s.bands(grid, coating, ends=("seal", "glass"))
    spine = Surface(s, grid)
    for j in (0, 16):
        spine.cover((3.05, 4.61, j - 1.19, j + 1.19), "undercoat", .007, slots=5)
    s.block((0, -.09, .318), (.129, .275, .044), "frame", rim="alloy")
    for side in SIDES:
        s.block((side * .107, -.072, .347), (.013, .201, .019), "stripe")
    return s


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material = flight_material()
    output = ROOT / "current_dev/assets/guns"
    for i, weapon in enumerate((pulse(), plasma(), tachyon())):
        obj = bake(weapon, bpy.context.scene, material, output, occlusion=True)
        obj.location.x = 1.35 * (i - 1)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"
            space.region_3d.view_rotation = Vector((0.42, 1, 0.76)).to_track_quat("Z", "Y")
            space.region_3d.view_distance = 7
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Art/Player gun mounts.blend"), compress=True)
