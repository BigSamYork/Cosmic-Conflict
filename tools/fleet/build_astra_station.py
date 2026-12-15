"""Author Astra's open docking ring, hangar and landing gear in Blender."""

import sys
from math import cos, sin
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, Skin, bake, flight_material
from build_astra_hangar_glb import build_expanded_terminal
from build_ground import OUTPUT, pipe, plate
from build_surface_life import rigid_assembly
from ground_forms import UP, X, Y, beam, rim, sleeve, sweep, tube, turn


def terminal():
    return build_expanded_terminal(Skin)


def landing_gear():
    """Common four-pad undercarriage. The socket bridge is fitted per hull."""
    s = Skin("landing_gear", "patrol")
    s.palette.update(paint="414a4c", stripe="9f7643", frame="34383c", steel="869195",
                     copper="80573d", rubber="1d2123", seal="24282b")
    plate(s, (0, 0, -0.824), (0.77, 2.73, 0.18), "frame")
    for direction in (-1, 1):
        y = 1.142 * direction
        plate(s, (0, y, -0.827), (2.24, 0.42, 0.24), "frame")
        for side in (-1, 1):
            root = Vector((side * 0.96, y, -0.924))
            ankle = Vector((side * 1.26, y * 1.29, -2.054))
            axis = (ankle - root).normalized()
            plate(s, root + UP * 0.043, (0.51, 0.51, 0.31), "paint")
            sleeve(s, root, X, 0.194, 0.573, "alloy", 14)
            sleeve(s, root, X, 0.104, 0.60, "steel", 12)
            # A polished ram enters the dark bellows above the foot joint.
            sleeve(s, root.lerp(ankle, 0.38), axis, 0.151, 0.74, "paint", 14)
            sleeve(s, root.lerp(ankle, 0.64), axis, 0.17, 0.119, "seal", 14)
            sleeve(s, root.lerp(ankle, 0.82), axis, 0.097, 0.51, "steel", 14)
            sleeve(s, root.lerp(ankle, 0.24), axis, 0.159, 0.058, "stripe", 14)
            # Triangulated torque link with both ends inside the same clevis.
            a = Vector((side * 0.41, y * 0.94, -0.92))
            b = root.lerp(ankle, 0.56)
            hinge = a.lerp(ankle, 0.59) + Y * (-0.34 * direction)
            beam(s, a, hinge, 0.099, 0.15, "frame")
            beam(s, hinge, b, 0.099, 0.12, "alloy")
            beam(s, hinge, ankle, 0.10, 0.107, "frame")
            sleeve(s, hinge, X, 0.089, 0.23, "steel", 12)
            sleeve(s, a, X, 0.098, 0.26, "alloy", 12)
            sleeve(s, ankle, X, 0.16, 0.51, "frame", 16)
            sleeve(s, ankle, X, 0.094, 0.57, "steel", 12)
            x1, y1 = ankle.xy
            for sign in (-1, 1):
                plate(s, (x1 + sign*0.221, y1, -2.136), (0.109, 0.32, 0.34), "alloy", 0.28)
            plate(s, (x1, y1, -2.268), (0.79, 0.98, 0.19), "paint", 0.42)
            plate(s, (x1, y1, -2.368), (0.86, 1.07, 0.114), "rubber", 0.46)
            for n in (-1, 1):
                plate(s, (x1, y1 + n * 0.37, -2.174), (0.40, 0.096, 0.021), "alloy")
            plate(s, (x1 + side*0.39, y1, -2.241), (0.034, 0.29, 0.052), "stripe")
    return s


def cargo_gantry(scene, material):
    s = Skin("cargo_gantry", "rescue")
    s.palette.update(paint="a86731", stripe="c09045", frame="333b41", steel="777e80",
                     green="7daf96", alloy="505960", copper="8e5e43")
    joints = []
    # Two boxed chords with a web of diagonal shear braces overhead. Leave
    # continuous flat running faces beneath the carriage rollers.
    for side in (-1, 1):
        for z, width, height in ((0.09, 0.48, 0.21), (0.81, 0.36, 0.18)):
            beam(s, (-9.1, side, z), (9.1, side, z), width, height, "steel")
        for j in range(18):
            x = j - 9
            a, b = (0.12, 0.81) if j % 2 else (0.81, 0.12)
            beam(s, (x, side, a), (x + 1, side, b), 0.14, 0.125, "alloy", bevel=0)
        for x in (-7.8, 7.8):
            plate(s, (x, side, 0.64), (1.32, 0.61, 0.62), "frame")
            plate(s, (x, side, 0.84), (1.04, 0.69, 0.12), "stripe")
    for x in range(-9, 10, 3):
        beam(s, (x, -1.08, 0.8), (x, 1.08, 0.8), 0.21, 0.2, "frame")
    joints.append(("Rail", (0, 0, 0), (0, 1, 0), 0, len(s.vertices), None))
    start = len(s.vertices)
    plate(s, (0, 0, -0.49), (2.77, 2.82, 0.41), "alloy")
    for y in (-1, 1):
        for x in (-0.91, 0.91):
            sleeve(s, (x, y, -0.146), Y, 0.154, 0.46, "steel", 14)
            plate(s, (x, y * 1.31, -0.29), (0.47, 0.19, 0.52), "paint")
            sleeve(s, (x, y * 1.36, -0.146), Y, 0.089, 0.31, "frame", 12)
        plate(s, (0, y * 1.38, -0.47), (1.21, 0.14, 0.26), "frame")
        plate(s, (0, y * 1.45, -0.47), (0.29, 0.06, 0.09), "green")
    sleeve(s, (0, 0, -1.0), X, 0.46, 2.49, "steel", 20)
    for x in (-1.28, -1.03, -0.69, 0.69, 1.03, 1.28):
        sleeve(s, (x, 0, -1), X, 0.54, 0.113, "frame", 16)
    for side in (-1, 1):
        plate(s, (side * 1.29, 0, -0.83), (0.28, 1.09, 0.91), "stripe")
        sleeve(s, (side * 1.38, 0, -0.99), X, 0.31, 0.29, "alloy", 16)
        sleeve(s, (side * 0.86, 0, -1.49), UP, 0.16, 0.42, "copper", 12)
    joints.append(("Carriage", (0, 0, 0), (0, 1, 0), start, len(s.vertices), "Rail"))
    start = len(s.vertices)
    for x in (-0.86, 0.86):
        tube(s, [(x, 0, -1.0), (x, 0, -5.0)], 0.066, "alloy", 9)
    joints.append(("Cable", (0, 0, -1), (0, 1, -1), start, len(s.vertices), "Carriage"))
    start = len(s.vertices)
    beam(s, (-1.86, 0, -5.03), (1.86, 0, -5.03), 0.41, 0.39, "frame")
    plate(s, (0, 0, -6.76), (3.49, 2.72, 2.54), "paint")
    for side in (-1, 1):
        x = side * 1.63
        sleeve(s, (side * 0.86, 0, -4.84), UP, 0.14, 0.48, "steel", 12)
        beam(s, (x, -1.52, -5.39), (x, 1.52, -5.39), 0.37, 0.39, "alloy")
        for y in (-1.32, 1.32):
            beam(s, (x, 0, -5), (x, y, -5.36), 0.17, 0.25, "stripe")
            plate(s, (x, y, -6.73), (0.31, 0.32, 2.84), "frame")
            for z in (-5.56, -7.86):
                plate(s, (x, y, z), (0.44, 0.41, 0.41), "steel")
        for h in (-5.67, -7.79):
            plate(s, (0, side * 1.37, h), (3.41, 0.16, 0.16), "frame")
        for k in range(6):
            plate(s, ((k - 2.5) * 0.46, side * 1.36, -6.74), (0.15, 0.13, 1.91), "copper")
        plate(s, (side * 1.74, 0, -6.72), (0.17, 1.96, 2.20), "frame")
        for y in (-0.45, 0.45):
            plate(s, (side * 1.83, y, -6.72), (0.11, 0.84, 2.08), "paint")
            plate(s, (side * 1.91, y, -6.72), (0.08, 0.068, 1.75), "steel")
    joints.append(("Container", (0, 0, -5), (0, 1, -5), start, len(s.vertices), "Carriage"))

    def transfer(pose, name, phase, frame):
        travel = sin(phase) * 6.8
        payout = (1 - cos(phase * 2)) * 0.95
        if name == "Carriage":
            pose.location.x = travel
            pose.keyframe_insert(data_path="location", frame=frame)
        elif name == "Cable":
            pose.scale.z = 1 + payout / 4
            pose.keyframe_insert(data_path="scale", frame=frame)
        else:
            pose.location.z = -payout
            pose.keyframe_insert(data_path="location", frame=frame)

    return rigid_assembly(scene, material, s, joints, "Transfer", 193, transfer)


def main():
    scene = bpy.context.scene
    if bpy.data.filepath or {o.name for o in scene.objects} != {
        "Cube",
        "Camera",
        "Light",
    }:
        raise RuntimeError("Use a fresh Blender factory scene")
    bpy.data.objects.remove(bpy.data.objects["Cube"], do_unlink=True)
    scene.name = "Astra station"
    material = flight_material()
    bake(terminal(), scene, material, OUTPUT, occlusion=True)
    gear = bake(landing_gear(), scene, material, OUTPUT, occlusion=True)
    gear.location = (0, 12, 0)
    hoist = cargo_gantry(scene, material)
    hoist.location = (30, 30, 22.5)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.region_3d.view_location = (0, -28, 3)
                space.region_3d.view_distance = 350
                space.region_3d.view_rotation = Vector((0.28, -1, 0.14)).to_track_quat(
                    "Z", "Y"
                )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / "Art/Astra Station.blend"), compress=True, copy=True
    )


if __name__ == "__main__":
    main()
