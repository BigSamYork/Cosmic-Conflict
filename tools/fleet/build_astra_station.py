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


def _landing_shoe(s, axle):
    """Sprung sole, curved toe pressing and two integral sloping cheeks."""
    # Keep the flat patch between the rockers exactly on the deck datum.
    def tread(profile, finish):
        rows = []
        for y, w, height, depth in profile:
            lip = min(depth * 0.26, 0.016)
            section = [(-w + lip, 0), (w - lip, 0), (w, -lip), (w, lip - depth),
                       (w - lip, -depth), (lip - w, -depth), (-w, lip - depth), (-w, -lip)]
            rows.append([axle + Vector((x, y, height + z)) for x, z in section])
        if finish == "alloy":
            # Burnish only the exposed rim and let dirt settle into the return.
            for i in range(len(rows)):
                start = len(s.vertices) + i * 8
                s.pigments[start + 2] = s.pigments[start + 7] = ("steel", 0.30)
                s.pigments[start + 3] = s.pigments[start + 6] = ("seal", 0.64)
        s.rows(rows, finish, smooth=False)

    tread([(-0.41, 0.161, -0.16, 0.041), (-0.316, 0.257, -0.186, 0.054),
           (0.316, 0.257, -0.186, 0.054), (0.41, 0.161, -0.16, 0.041)], "rubber")
    tread([(-0.47, 0.142, -0.115, 0.031), (-0.386, 0.235, -0.127, 0.052),
           (-0.272, 0.291, -0.136, 0.064), (0.272, 0.291, -0.136, 0.064),
           (0.386, 0.235, -0.127, 0.052), (0.47, 0.142, -0.115, 0.031)], "alloy")
    cheek = [(-0.369, -0.145), (0.369, -0.145), (0.308, -0.107), (0.163, -0.065),
             (0.082, 0.046), (0.035, 0.083), (-0.035, 0.083), (-0.082, 0.046),
             (-0.163, -0.065), (-0.308, -0.107)]
    for side in (-1, 1):
        x = side * 0.142
        s.rows([[axle + Vector((x + dx, y * size, (z + 0.131) * size - 0.131))
                 for y, z in cheek]
                for dx, size in [(-0.031, 0.90), (-0.022, 1), (0.022, 1), (0.031, 0.90)]],
               "paint", smooth=False)
        for toe in (-1, 1):
            p = axle + Vector((0.222 * side, 0.227 * toe, -0.142))
            turn(s, p, UP, [(0, 0.027), (0.019, 0.027)], "steel", 6)
    turn(s, axle, X, [(-0.189, 0.073), (0.189, 0.073)], "frame", 12)
    for side in (-1, 1):
        turn(s, axle, X * side, [(0.18, 0.066), (0.195, 0.066)], "steel", 12)
        turn(s, axle, X * side, [(0.19, 0.046), (0.207, 0.046)], "frame", 6, smooth=False)


def _landing_pose(stroke):
    """Axial travel of each piston and folding motion of its anti-twist links."""
    s = Skin("landing_gear", "patrol")
    s.palette.update(paint="505b61", stripe="96602d", frame="263035", steel="a4afb0",
                     alloy="414b50", rubber="202123", seal="171c21")
    s.pigments = {}
    for direction in (-1, 1):
        for side in (-1, 1):
            # The upper pivot and four sole centers are shared with StageArt.
            root = Vector((side * 0.84, direction * 1.01, -1.05))
            ankle = Vector((side * 1.26, direction * 1.473, -2.185))
            axis = (ankle - root).normalized()
            ankle -= axis * stroke
            run = (ankle - root).length
            outside = X * side
            fwd = Y * direction
            fwd = (fwd - fwd.dot(axis) * axis).normalized()
            _landing_shoe(s, ankle)
            # Short trunnion in the saddle, tapered cylinder, gland and scraper.
            turn(s, root, outside, [(-0.176, 0.123), (-0.154, 0.147),
                                     (0.151, 0.147), (0.174, 0.124)], "alloy", 14)
            turn(s, root, outside, [(0.168, 0.104), (0.186, 0.104)], "seal", 12)
            turn(s, root, outside, [(0.181, 0.068), (0.202, 0.068)], "steel", 12)
            turn(s, root, outside, [(0.199, 0.047), (0.218, 0.047)], "frame", 6, smooth=False)
            turn(s, root, axis, [(0.041, 0.108), (0.178, 0.137), (0.23, 0.117),
                                 (0.59, 0.105), (0.63, 0.113)], "paint", 16, caps=False)
            turn(s, root, axis, [(0.164, 0.139), (0.196, 0.139)], "stripe", 16, caps=False)
            turn(s, root, axis, [(0.198, 0.134), (0.213, 0.134)], "seal", 16, caps=False)
            turn(s, root, axis, [(0.574, 0.107), (0.598, 0.133), (0.687, 0.133),
                                 (0.712, 0.097)], "frame", 16)
            turn(s, root, axis, [(0.649, 0.136), (0.663, 0.136)], "alloy", 16, caps=False)
            # A dark wiper line follows the moving ram into the gland.
            for i in range(14):
                s.pigments[len(s.vertices) + i] = ("seal", 0.89)
                s.pigments[len(s.vertices) + 28 + i] = ("frame", 0.57)
            turn(s, root, axis, [(0.70, 0.077), (0.756, 0.077), (run - 0.113, 0.077)],
                 "steel", 14, caps=False)
            turn(s, ankle, -axis, [(0, 0.093), (0.081, 0.106), (0.149, 0.099),
                                   (0.171, 0.083)], "frame", 14)
            # Torque scissors pivot at the fixed collar and sliding axle collar.
            # Both links keep the same pin-to-pin length at either end of travel.
            a = root + axis * 0.63 + fwd * 0.103
            b = ankle - axis * 0.115 + fwd * 0.091
            normal = (b - a).normalized()
            rise = (fwd - normal * fwd.dot(normal)).normalized()
            knee = a.lerp(b, 0.5) + rise * (0.341 ** 2 - (b - a).length_squared / 4) ** 0.5
            pin = axis.cross(fwd).normalized()
            for p, width in [(a, 0.168), (b, 0.155), (knee, 0.159)]:
                turn(s, p, pin, [(-width / 2, 0.044), (width / 2, 0.044)], "frame", 9)
                turn(s, p, pin, [(-0.092, 0.023), (0.092, 0.023)], "steel", 6)
            for k in (-1, 1):
                offset = pin * (k * 0.054)
                beam(s, a + offset, knee + offset, 0.062, 0.027, "paint", up=pin, bevel=0, taper=0.79)
            beam(s, b, knee, 0.064, 0.059, "alloy", up=pin, bevel=0, taper=0.77)
            # Protected pressure line follows the back of the barrel.
            sweep(s, [root + axis * t - fwd * r for t, r in
                      [(0.11, 0.095), (0.165, 0.171), (0.231, 0.176),
                       (0.538, 0.157), (0.603, 0.111)]], [0.018] * 5, "seal", 7)
    return s


def landing_gear():
    carriage = _landing_pose(0.0)
    folded = _landing_pose(0.346)
    carriage.deformations = {"Compression": lambda p, i: folded.vertices[i]}
    return carriage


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
    objects = {o.name for o in bpy.context.scene.objects}
    if bpy.data.filepath or not bpy.app.background or objects != {"Cube", "Camera", "Light"}:
        raise RuntimeError("Use a fresh Blender background session")
    # Start without the factory scene's installation-specific brush library.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    # Match the scene metadata from build_ground_catalog during GLB export.
    scene.name = "Runtime scenery"
    material = flight_material()
    bake(terminal(), scene, material, OUTPUT, occlusion=True)
    carriage = landing_gear()
    gear = bake(carriage, scene, material, OUTPUT, shape_keys=carriage.deformations, occlusion=True)
    gear.location = (0, 12, 0)
    hoist = cargo_gantry(scene, material)
    hoist.location = (30, 30, 22.5)
    scene.name = "Astra station"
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
