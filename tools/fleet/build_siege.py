"""Author the three remaining siege hulls, their rigid animation rigs and tower wrecks.

Run in a factory-startup Blender from the repository root.
"""

import sys
from math import tau
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, bake, flight_material
from build_ground import OUTPUT, SECTORS
from pursuit_hulls import CAROUSEL_HEIGHTS, auger, bore, collector, colossus, inducer, overlord
from surface_towers import wreck


def rig(scene, name, chassis, attachments):
    data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, data)
    scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    root = data.edit_bones.new("Chassis")
    root.head = (0, 0, 0)
    root.tail = (0, 0, 4)
    for joint, _, offset, _ in attachments:
        bone = data.edit_bones.new(joint)
        bone.head = offset
        bone.tail = Vector(offset) + Vector((0, 0, 2))
        bone.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")
    chassis.parent = arm
    for joint, obj, offset, speed in attachments:
        obj.parent = arm
        obj.parent_type = "BONE"
        obj.parent_bone = joint
        bpy.context.view_layer.update()
        obj.matrix_world = Matrix.Translation(Vector(offset))
        # In Blender a bone's local Y follows its length (+Z in the model).
        bone = arm.pose.bones[joint]
        bone.rotation_mode = "XYZ"
        axis = 2 if joint == "Auger" else 1
        for frame, value in ((1, 0), (121, speed * tau)):
            bone.rotation_euler[axis] = value
            bone.keyframe_insert(data_path="rotation_euler", frame=frame)
    arm.animation_data.action.name = name + " | operating cycle"
    for curve in arm.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = "LINEAR"
    arm.show_in_front = False
    data.display_type = "STICK"
    return arm


def main():
    scene = bpy.context.scene
    if bpy.data.filepath or {o.name for o in scene.objects} != {
        "Cube",
        "Camera",
        "Light",
    }:
        raise RuntimeError("Use --factory-startup for the siege gallery.")
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    material = flight_material()

    def make(skin):
        return bake(skin, scene, material, OUTPUT, occlusion=True)

    for sector in SECTORS:
        for i in range(3):
            part = make(wreck(sector, i))
            bpy.data.objects.remove(part, do_unlink=True)
    glacier = rig(
        scene, "Glacier drive", make(bore()), [("Auger", make(auger()), (0, -14, 8), 4)]
    )
    glacier.location.x = -85
    spire = make(overlord())
    ring = make(inducer())
    rings = [ring, ring.copy(), ring.copy()]
    for obj in rings[1:]:
        scene.collection.objects.link(obj)
    rig(
        scene,
        "Induction carousel",
        spire,
        [
            (f"Ring{i + 1}", obj, (0, 4, CAROUSEL_HEIGHTS[i]), 1 if i % 2 == 0 else -1)
            for i, obj in enumerate(rings)
        ],
    )
    fortress = make(colossus())
    lens = make(collector())
    other = lens.copy()
    scene.collection.objects.link(other)
    solar = rig(
        scene,
        "Solar concentrators",
        fortress,
        [("Port", lens, (-11.3, 11, 10), 1), ("Starboard", other, (11.3, 11, 10), -1)],
    )
    solar.location.x = 85
    scene.name = "Siege works"
    scene.frame_end = 120
    scene.frame_set(1)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.region_3d.view_location = (0, 0, 7)
                space.region_3d.view_distance = 210
                space.region_3d.view_rotation = Vector((0.18, -1, 0.44)).to_track_quat(
                    "Z", "Y"
                )
                space.region_3d.view_perspective = "ORTHO"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / "Art/Siege Works.blend"), compress=True
    )


if __name__ == "__main__":
    main()
