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
import build_kharon_walker as driver
import build_surface_life as life
import build_walkers as walkers
import hangar_crane as crane
import marine_walker as marine
import pursuit_hulls as pursuit
import station_equipment as equipment
import surface_geology as geology
import surface_machines as machines
import surface_scanners as scanners
import surface_towers as towers
import titan_hull as titan
from build_fleet import bake, flight_material
from build_ground import OUTPUT, landmark
from build_world_gardens import COLLECTIONS, garden_model


def catalog():
    models = {f"{sector}_{model.__name__}": partial(garden_model, sector, model)
              for sector, rows in COLLECTIONS.items() for model in rows}
    models["astra_terminal"] = station.terminal
    models["landing_gear"] = station.landing_gear
    models["gate_projector"] = life.gate_projector
    models["kharon_driver_chassis"] = driver.chassis
    models["kharon_driver_ram"] = driver.hammer
    models["kharon_driver_shoe"] = driver.foot
    models["kharon_driver_thigh"] = driver.leg
    models["kharon_driver_shin"] = partial(driver.leg, lower=True)
    models["glacier_bore"] = pursuit.bore
    models["ice_auger"] = pursuit.auger
    models["induction_carousel"] = pursuit.inducer
    models["overlord_spire"] = pursuit.overlord
    models["sunforge_colossus"] = pursuit.colossus
    models["solar_collector"] = pursuit.collector
    models["tempest_walker"] = marine.tempest
    models["tempest_leg"] = marine.tempest_leg
    models["bio_titan"] = titan.goliath
    models["bio_titan_sealed"] = partial(titan.goliath, sealed=True)
    models["titan_leg"] = titan.titan_leg
    models["brood_egg"] = walkers.brood_egg
    models["canopy_parasite"] = walkers.parasite
    for name in ("patrol_gate", "survival_pod"):
        models[name] = partial(life.instrument_marker, name)
    for sector in machines.LIVERY:
        models["mount_"+sector] = partial(machines.mount, sector)
        models["landmark_"+sector] = partial(landmark, sector)
        models["vista_"+sector] = partial(life.sector_landmark, sector)
        models["tower_"+sector] = partial(towers.tower, sector)
        for band in range(3):
            models[f"wreck_{sector}_{band}"] = partial(towers.wreck, sector, band)
    for model in (machines.battery, machines.spitter, machines.canyon_substation):
        models[model.__name__] = model
    for name in ("survey_dish", "fleet_dish", "sensory_fan"):
        models[name] = partial(scanners.reflector, name)
    models["radar_pedestal"] = scanners.radar_pedestal
    models["sensory_stalk"] = scanners.sensory_stalk
    for model in (geology.ice_calving, geology.ice_cornice, geology.ruin_arch,
                  geology.ruin_corbel, geology.ruin_keystone):
        models[model.__name__] = model
    for model in (crane.hangar_bridge_girder, crane.hangar_crane_payload,
                  equipment.astra_launch_catapult, equipment.astra_promenade_dome,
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
