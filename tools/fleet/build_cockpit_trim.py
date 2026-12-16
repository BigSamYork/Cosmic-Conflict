"""Bake the five canopy paint and reflection masks with the cockpit camera.

From the repository root, run Blender 4.5 in background mode with
    blender -b -t 4 -P tools/fleet/build_cockpit_trim.py
Append -- <directory> to preview the masks in another folder.

Red follows the enamel face, green the identification paint and blue the
metal that reflects cockpit light. Untreated parts occlude all three passes.
Only the rescue skiff needs both sides of its asymmetric sill in the map.
"""

from pathlib import Path
import sys

import bpy
from mathutils import Vector


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cockpit_canopies import canopy
from cockpit_geometry import Bridge, LENS, SIZE
from cockpit_panels import instrument_panel


TRIM = {
    "Bow enamel": (1, 0, .19),
    "Bow paint": (0, 1, .18),
    "Bow bead": (0, 0, .96),
    "Pressure bow": (0, 0, .12),
    "Sill enamel": (1, 0, .61),
    "Sill bead": (0, 0, 1),
    "Canopy sill": (0, 0, .22),
    "Return enamel": (.81, 0, .31),
    "Return bead": (0, 0, .94),
    "MFD sun hood": (0, 0, .24),
    "Hood bead": (0, 0, 1),
}
# Distances along each paintable face from its first vertex. The Rook and
# lower Titan stripe already have their own separate geometry in the model.
MARKS = {
    ("hawk", "Return enamel"): [(271, 278), (285, 293)],
    ("titan", "Bow enamel"): [(262, 273), (283, 294)],
    ("bastion", "Bow enamel"): [(222, 229), (238, 245)],
    ("emergency", "Return enamel"): [(103, 118), (124, 131), (137, 144)],
}


class TrimPass(Bridge):
    def _lights(self):
        pass

    def material(self, name):
        key = "Trim / " + name
        if key in bpy.data.materials:
            return bpy.data.materials[key]
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs[0].default_value = (*TRIM.get(name, (0, 0, 0)), 1)
        node = nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(emit.outputs[0], node.inputs["Surface"])
        return mat

    def mesh(self, name, vertices, faces, paint, bevel=0, smooth=False):
        super().mesh(name, vertices, faces, name if name in TRIM else "Hardware", bevel, smooth)

    def strip(self, points, width, depth, paint, thick=4, bevel=.39, center=0, name="Strip"):
        super().strip(points, width, depth, paint, thick, bevel, center, name)
        marks = MARKS.get((self.name, name))
        if not marks:
            return
        if self.name == "titan" and points[0][1] != 590:
            return  # Only the two central posts carry the ochre identification bands.
        path = [Vector(p) for p in points]
        for start, stop in marks:
            band = []
            offset = 0
            for a, b in zip(path, path[1:]):
                length = (b - a).length
                if offset <= start < offset + length:
                    band.append(a.lerp(b, (start - offset) / length))
                if offset < stop <= offset + length:
                    band.append(a.lerp(b, (stop - offset) / length))
                    break
                offset += length
                if band:
                    band.append(b)
            assert len(band) >= 2, f"Mark outside {self.name} {name}"
            super().strip(band, width - 1.22, depth - .21, paint, thick=1.4, bevel=.08,
                          center=center, name="Bow paint")


def render(directory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Black field")
    scene.world.color = (0, 0, 0)
    scene.render.engine = "CYCLES"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 85
    scene.render.resolution_percentage = 100
    scene.render.dither_intensity = 0
    scene.cycles.samples = 16
    scene.cycles.max_bounces = 0
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.seed = 719
    scene.view_settings.view_transform = "Raw"
    directory.mkdir(parents=True, exist_ok=True)
    for ship in ("rook", "hawk", "titan", "bastion", "emergency"):
        parts = TrimPass(ship)
        instrument_panel(parts)
        canopy(parts, ship)
        parts.finish()
        scene.collection.children.link(parts.collection)
        scene.camera = parts.camera
        camera = parts.camera.data
        # Crop in camera space while keeping the exact pilot projection.
        w, h = (SIZE[0] if ship == "emergency" else 496 if ship == "titan" else 448), 640
        scene.render.resolution_x, scene.render.resolution_y = w, h
        camera.lens = camera.sensor_width * LENS / w
        camera.shift_x = (w - SIZE[0]) / (2 * w)
        camera.shift_y = (SIZE[1] - h) / (2 * w)
        scene.render.filepath = str(directory / (ship + ".png"))
        bpy.ops.render.render(write_still=True)
        parts.collection.hide_render = True
        print("TRIM_OK", ship, w, h)


if __name__ == "__main__":
    dest = HERE.parents[1] / "current_dev/assets/cockpits/trim"
    if "--" in sys.argv:
        dest = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    render(dest)
