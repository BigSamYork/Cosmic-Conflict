"""Build the editable Astra Equipment gallery from the repository root.

blender --background --factory-startup --python-exit-code 1 -P tools/fleet/build_astra_equipment.py

Use build_ground_catalog.py to regenerate the corresponding game meshes.
"""

import sys
from math import sin
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

import hangar_crane as crane
import station_equipment as equipment
from build_fleet import ROOT, author_material, bake, flight_material


def rig_crane(scene, bridge, carriage, load):
    """Preview the runtime travel with the wire falls fixed to the lifting points."""
    carriage.parent = bridge
    carriage.location.z = crane.RAIL_TOP - crane.CARRIAGE_TREAD
    load.parent = carriage
    curve = bpy.data.curves.new("Steel wire falls", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.041
    curve.bevel_resolution = 2
    curve.materials.append(author_material("steel", "6d7476"))
    for x in (-1.15, 1.15):
        for y in (-0.45, 0.45):
            line = curve.splines.new("POLY")
            line.points.add(1)
            line.points[0].co = (x, y, 0, 1)
            line.points[1].co = (x, y, -1, 1)
    falls = bpy.data.objects.new(curve.name, curve)
    scene.collection.objects.link(falls)
    falls.parent = carriage
    scene.render.fps = 24
    scene.frame_end = 481
    for frame in range(1, scene.frame_end + 1, 6):
        age = (frame - 1) / scene.render.fps
        bridge.location.y = -21.0 * sin(age * 0.24)
        carriage.location.x = 26.0 * sin(age * 0.38)
        load.location.z = -5.87 + 1.35 * sin(age * 0.62)
        falls.scale.z = -load.location.z - crane.ROPE_PICKUP
        for obj, prop, index in ((bridge, "location", 1), (carriage, "location", 0),
                                 (load, "location", 2), (falls, "scale", 2)):
            obj.keyframe_insert(data_path=prop, index=index, frame=frame)
    scene.frame_set(1)


def main():
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use a fresh Blender background session")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    window = bpy.context.window
    bridge_scene = window.scene
    bridge_scene.name = "Traveling bridge crane"
    material = flight_material()

    # bake() produces a GLB before assigning editable materials. Keep that
    # intermediate export isolated from the live game and its import cache.
    with TemporaryDirectory(prefix="astra-equipment-") as folder:
        def model(make):
            skin = make()
            return bake(skin, window.scene, material, Path(folder),
                        shape_keys=getattr(skin, "deformations", None), occlusion=True)

        rig_crane(bridge_scene, model(crane.hangar_bridge_girder),
                  model(equipment.hangar_crane_trolley), model(crane.hangar_crane_payload))
        window.scene = bpy.data.scenes.new("Maintenance equipment")
        model(equipment.hangar_tracked_robot).location.x = -4.0
        model(equipment.hangar_scissor_lift)
        model(equipment.hangar_humanoid_bot).location.x = 3.8
        window.scene = bpy.data.scenes.new("Astra launch catapult")
        model(equipment.astra_launch_catapult)
        window.scene = bpy.data.scenes.new("Promenade dome")
        model(equipment.astra_promenade_dome)
        window.scene = bridge_scene

    # Preserve the independent scene galleries when only one scene is open.
    for scene in bpy.data.scenes:
        scene.use_fake_user = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.region_3d.view_location = (0, 0, -1.9)
                space.region_3d.view_distance = 12.5
                space.region_3d.view_rotation = Vector((0.52, -1, 0.17)).to_track_quat("Z", "Y")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Art/Astra Equipment.blend"),
                               compress=True, copy=True)


if __name__ == "__main__":
    main()
