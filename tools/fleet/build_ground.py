"""Build six planetary ground kits from the repository root.

For a standalone gallery with the saved viewport, run in a fresh process:
blender --background --factory-startup -P tools/fleet/build_ground.py -- --gallery
Inside an existing Blender session the generator writes a scene library instead.
"""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, bake, flight_material
import surface_geology as geology
import surface_machines as machines
from ground_forms import plate
from ground_tiles import bake_tiles
from surface_towers import tower

OUTPUT = ROOT / "current_dev/assets/ground"
SECTORS = {
    "ignis": "gunmetal",
    "cryo": "cryo",
    "vespera": "nyx",
    "xylo": "hive",
    "thalassa": "tide",
    "kharon": "desert",
}


def lathe(s, profile, finish, n=32, at=(0, 0), stretch=(1, 1), phase=0, smooth=True):
    """Profile is a sequence of (height, radius) stations, bottom to top."""
    s.rows(
        [
            [
                (
                    at[0] + r * stretch[0] * cos(tau * j / n + phase),
                    at[1] + r * stretch[1] * sin(tau * j / n + phase),
                    z,
                )
                for j in range(n)
            ]
            for z, r in profile
        ],
        finish,
        smooth=smooth,
    )


def pipe(s, points, radius, finish="steel", n=10):
    s.tube(points, [radius] * len(points), finish, n)





def mount(sector):
    return machines.mount(sector)


def turret_head(bio):
    return machines.spitter() if bio else machines.battery()


def landmark(sector):
    import surface_landmarks
    source = geology if sector in ("ignis", "cryo", "kharon") else surface_landmarks
    return getattr(source, "landmark_" + sector)()


def canyon_substation():
    return machines.canyon_substation()


def ruin_arch():
    return geology.ruin_arch()


def main(standalone=False):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    previous = bpy.context.scene
    if standalone and (
        bpy.data.filepath
        or len(bpy.data.scenes) != 1
        or {o.name for o in previous.objects} != {"Cube", "Light", "Camera"}
    ):
        raise RuntimeError("Standalone export requires a fresh Blender factory scene.")
    scene = bpy.data.scenes.new("Planetary installations")
    bpy.context.window.scene = scene
    material = flight_material()
    for i, sector in enumerate(SECTORS):
        for row, skin in enumerate([tower(sector), mount(sector), landmark(sector)]):
            obj = bake(skin, scene, material, OUTPUT, occlusion=True)
            if row == 2:
                obj.location = (i * 80, 115, 0)
            else:
                obj.location = (i * 10, -row * 10, 5.5 if row == 0 else 1)
    for i, bio in enumerate([False, True]):
        obj = bake(turret_head(bio), scene, material, OUTPUT, occlusion=True)
        obj.location = (30 if bio else 0, -10, 3)
    for i, skin in enumerate([canyon_substation(), ruin_arch()]):
        obj = bake(skin, scene, material, OUTPUT, occlusion=True)
        obj.location = (i * 80, 175, 0)
    bake_tiles(OUTPUT)
    bpy.ops.object.select_all(action="DESELECT")
    scene.display.shading.color_type = "MATERIAL"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.region_3d.view_location = (25, -2, 5)
                space.region_3d.view_distance = 60
                space.region_3d.view_rotation = Vector((0.19, -1, 0.44)).to_track_quat(
                    "Z", "Y"
                )
                space.region_3d.view_perspective = "ORTHO"
    path = str(ROOT / "Art/Planetary Installations.blend")
    if standalone:
        bpy.data.scenes.remove(previous)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, copy=True)
    else:
        bpy.data.libraries.write(path, {scene}, compress=True)
    print("GROUND_ART_OK", len(scene.objects), "models")


if __name__ == "__main__":
    main("--gallery" in sys.argv)
