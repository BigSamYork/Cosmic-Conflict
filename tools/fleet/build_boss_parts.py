"""Build the removable boss modules and their editable Blender library.

Run in Blender from the repository root. The face modules are exported
in fractions of a BossPart radius. Standalone modules use world metres.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boss_hardware import fittings
from boss_optics import optics
from boss_systems import banks, moving_internals
from build_fleet import ROOT, bake, flight_material
from living_modules import living_parts


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    material = flight_material()
    models = [*fittings(), *banks(), *optics(), *living_parts()]
    # Lay out the editable source as a front elevation. The orange warning
    # lenses and the casing keep identical origins and preview together.
    small = large = 0
    for skin in models:
        shapes = {"Systole": skin.systole} if skin.name == "boss_heart" else moving_internals(skin)
        obj = bake(skin, scene, material, shape_keys=shapes, occlusion=True)
        if skin.name == "boss_launch_warning":
            obj.location = scene.objects["boss_launcher"].location
        elif max(obj.dimensions) > 3:
            obj.location = ((large - 2) * 10, 0, -8)
            large += 1
        else:
            obj.location = ((small % 7 - 3) * 4, 0, 6 - small // 7 * 3.6)
            small += 1
    scene.name = "Boss modules"
    bpy.ops.object.select_all(action="DESELECT")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.color_type = "VERTEX"
            view.region_3d.view_rotation = Vector((0.17, -1, 0.23)).to_track_quat("Z", "Y")
            view.region_3d.view_distance = 36
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "Art/Boss Modules.blend"), compress=True)
    print("FLEET_OK", len(models), "boss module meshes")


if __name__ == "__main__":
    main()
