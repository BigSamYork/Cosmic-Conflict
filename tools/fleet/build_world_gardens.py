"""Build the six planetary architecture and botany collections in Blender."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, Skin, bake, flight_material
from build_ground import OUTPUT, SECTORS
from surface_botany import (
    acacia, aloe, ash_fan, barrel_bloom, bladderwrack, cycad, emberbell, frost_cushion,
    ginkgo, kelp, lotus, mangrove, pitchers, rime_spruce, shield_fern, willow, wisteria, yucca,
)
from surface_settlements import (
    arcade, borehead, canopy_clinic, caravanserai, cistern, crucible, exchange, greenhouse,
    kiln_battery, lantern_hotel, lighthouse, nursery, observatory, reed_lodge, seed_vault,
    sky_exchange, wave_station, windcatcher,
)


def garden_model(sector, model):
    skin = Skin(f"{sector}_{model.__name__}", SECTORS[sector])
    model(skin)
    return skin


# Each row matches the order of the editable objects in the gallery.
COLLECTIONS = {
    "ignis": (crucible, kiln_battery, exchange, aloe, emberbell, ash_fan),
    "cryo": (observatory, borehead, greenhouse, rime_spruce, frost_cushion, willow),
    "vespera": (arcade, lantern_hotel, sky_exchange, ginkgo, wisteria, cycad),
    "xylo": (reed_lodge, seed_vault, canopy_clinic, pitchers, shield_fern, mangrove),
    "thalassa": (wave_station, lighthouse, nursery, kelp, bladderwrack, lotus),
    "kharon": (windcatcher, cistern, caravanserai, barrel_bloom, yucca, acacia),
}


def main():
    previous = bpy.context.scene
    factory_scene = not bpy.data.filepath and {o.name for o in previous.objects} == {
        "Camera",
        "Cube",
        "Light",
    }
    scene = bpy.data.scenes.new("Settlements and flora")
    bpy.context.window.scene = scene
    mat = flight_material()
    for row, (sector, models) in enumerate(COLLECTIONS.items()):
        collection = bpy.data.collections.new(sector.title())
        scene.collection.children.link(collection)
        for col, model in enumerate(models):
            obj = bake(garden_model(sector, model), scene, mat, OUTPUT, occlusion=True)
            scene.collection.objects.unlink(obj)
            collection.objects.link(obj)
            obj.location = (col * 30, row * 36, 0)
    bpy.ops.object.select_all(action="DESELECT")
    scene.display.shading.color_type = "MATERIAL"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.overlay.show_overlays = False
                space.region_3d.view_location = (75, 90, 4)
                space.region_3d.view_distance = 262
                space.region_3d.view_rotation = Vector((0.22, -1, 0.92)).to_track_quat(
                    "Z", "Y"
                )
    path = str(ROOT / "Art/Settlements and flora.blend")
    if factory_scene:
        bpy.data.scenes.remove(previous)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    else:
        bpy.data.libraries.write(path, {scene}, compress=True)
    print("WORLD_GARDENS_BUILT", len(scene.objects))


if __name__ == "__main__":
    main()
