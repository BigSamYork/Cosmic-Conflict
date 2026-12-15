"""Rebuild in-game ground meshes from the repository root without writing galleries.

blender --background --factory-startup --python-exit-code 1 \
    -P tools/fleet/build_ground_catalog.py -- [name ...]
Names are the GLB stems, for example astra_terminal or thalassa_lighthouse.
Omit the names to regenerate the catalog. Native galleries use the same
constructors. The FreeCAD studies are editable layout references.
"""

import sys
from functools import partial
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_astra_station as station
import build_surface_life as life
import station_equipment as equipment
from build_fleet import bake, flight_material
from build_ground import OUTPUT
from build_world_gardens import COLLECTIONS, garden_model


def catalog():
    models = {f"{sector}_{model.__name__}": partial(garden_model, sector, model)
              for sector, rows in COLLECTIONS.items() for model in rows}
    models["astra_terminal"] = station.terminal
    models["landing_gear"] = station.landing_gear
    for model in (equipment.astra_launch_catapult, equipment.astra_promenade_dome,
                  equipment.orbital_jump_gate, equipment.hangar_scissor_lift, equipment.hangar_crane_trolley,
                  equipment.hangar_tracked_robot, equipment.hangar_humanoid_bot):
        models[model.__name__] = model
    return models


def main():
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use a fresh Blender background session")
    models = catalog()
    skinned = {"cargo_gantry": station.cargo_gantry, "field_rover": life.rig_rover}
    requested = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    missing = set(requested) - models.keys() - skinned.keys()
    if missing:
        raise ValueError(f"Unknown ground meshes: {sorted(missing)}")
    scene = bpy.data.scenes.new("Runtime scenery")
    bpy.context.window.scene = scene
    material = flight_material()
    OUTPUT.mkdir(exist_ok=True, parents=True)
    names = requested or [*models, *skinned]
    for name in names:
        print(f"Building {name}", flush=True)
        if name in skinned:
            skinned[name](scene, material)
            continue
        skin = models[name]()
        if skin.name != name:
            raise ValueError(f"Expected {name}, got {skin.name}")
        bake(skin, scene, material, OUTPUT, shape_keys=getattr(skin, "deformations", None),
             occlusion=True)
    print("GROUND_MODELS_BUILT", len(names))


if __name__ == "__main__":
    main()
