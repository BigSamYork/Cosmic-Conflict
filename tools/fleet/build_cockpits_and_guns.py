"""Render the instrument panel, canopy frames and equipment using Blender 4.5.

From the repository root, run
    python tools/fleet/build_cockpits_and_guns.py --assets-dir current_dev/assets

BLENDER_BIN may point to an installation outside .tools/fleet or PATH.
Use --only rook --samples 8 for a quick single-frame review. The default
render uses Cycles on CPU. --optix enables an available NVIDIA device.
"""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "Art" / "Pilot stations.blend"
PILOTS = ("rook", "hawk", "titan", "bastion", "emergency", "overlay")
GEAR = ("plasma", "tachyon", "rotor")


def launch():
    choices = sorted((ROOT / ".tools/fleet").glob("blender-*/blender.exe"), reverse=True)
    blender = os.environ.get("BLENDER_BIN") or shutil.which("blender") or next(iter(choices), None)
    if not blender:
        raise SystemExit("Set BLENDER_BIN to the Blender 4.5 executable")
    command = [str(blender), "--background", "--factory-startup", "--python-exit-code", "1",
               "-P", str(Path(__file__).resolve()), "--", *sys.argv[1:]]
    return subprocess.run(command, check=False).returncode


def configure(args):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Pilot stations"
    scene.render.engine = "CYCLES"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 70
    scene.render.resolution_percentage = 100
    scene.render.dither_intensity = .38
    scene.cycles.samples = args.samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .018
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.seed = 719
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Cabin bounce")
    scene.world.color = (.12, .148, .182)
    if args.optix:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        found = False
        for dev in prefs.get_devices_for_type("OPTIX"):
            dev.use = dev.type == "OPTIX"
            found |= dev.use
        if not found:
            raise RuntimeError("No OptiX device is available")
        scene.cycles.device = "GPU"
    return scene


def build(name, maps):
    from cockpit_geometry import Bridge
    from cockpit_panels import instrument_panel
    from cockpit_canopies import canopy
    if name in PILOTS:
        bridge = Bridge(name, maps=maps)
        instrument_panel(bridge)
        canopy(bridge, name)
        dest = "cockpit_overlay.png" if name == "overlay" else f"cockpits/{name}.png"
    else:
        from cockpit_equipment import equipment
        bridge, dest = equipment(name, maps)
    bridge.finish()
    return bridge, dest


def main():
    import bpy
    sys.path.insert(0, str(ROOT / "tools/fleet"))
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", type=Path, required=True)
    parser.add_argument("--gimp-dir", type=Path)
    parser.add_argument("--samples", type=int, default=72)
    parser.add_argument("--only", nargs="+", choices=PILOTS + GEAR)
    parser.add_argument("--optix", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    scene = configure(args)
    for name in args.only or PILOTS + GEAR:
        item, file = build(name, args.gimp_dir)
        scene.collection.children.link(item.collection)
        scene.render.resolution_x, scene.render.resolution_y = item.size
        scene.camera = item.camera
        filename = (args.assets_dir / file).resolve()
        filename.parent.mkdir(exist_ok=True, parents=True)
        scene.render.filepath = str(filename)
        bpy.ops.render.render(write_still=True)
        print("STATION_OK", name, filename, flush=True)
        item.collection.hide_render = True
        item.collection.hide_viewport = True
    if args.only:
        return
    # Save all the working geometry. Enable one station at a time so users
    # can render a new design at the same calibrated pilot position.
    base = bpy.data.collections["rook"]
    base.hide_render = False
    base.hide_viewport = False
    scene.camera = next(o for o in base.objects if o.type == "CAMERA")
    scene.render.resolution_x, scene.render.resolution_y = 1376, 768
    scene.render.filepath = "//../current_dev/assets/cockpits/rook.png"
    scene.cycles.device = "CPU"
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ART), compress=True)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        main()
    else:
        raise SystemExit(launch())
