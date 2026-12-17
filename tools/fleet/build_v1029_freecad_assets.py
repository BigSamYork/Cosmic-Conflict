"""FreeCAD 26.3 builder for the Cosmic Conflict v1.0.29 hangar cargo boxes.

Run from the checkout root with FreeCAD 26.3's bundled Python:
  "C:\\Users\\lakdu\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\python.exe" tools/fleet/build_v1029_freecad_assets.py

Steel freight boxes that bridge cranes 0 and 2 shuttle between facing repair pads. Origin at the
centre of the base (Godot coordinates, +Y up). The four lifting eyes sit at (+-BOX_LUG.x, BOX_LUG.y, +-BOX_LUG.z),
where the spreader's slings land (mirrored in scripts/crane_shuttle.gd).

  hangar_cargo_box_a   teal freight box
  hangar_cargo_box_b   signal-red freight box
"""

from __future__ import annotations

import sys
from pathlib import Path as FsPath

sys.path.insert(0, str(FsPath(__file__).resolve().parent))

import build_v1026_freecad_assets as base  # noqa: E402
from build_v1026_freecad_assets import FreeCADAssembly, Vector, make_centered_box, make_cyl_y, make_cyl_z  # noqa: E402
from build_v1028_freecad_assets import export  # noqa: E402
import Part  # noqa: E402

SIZE = (3.2, 2.3, 4.4)
BOX_LUG = (1.15, 2.42, 1.5)

base.PALETTES["cargo_teal"] = {
    "paint": "2f6f78", "ceramic": "cfd8de", "stripe": "e2b13c", "frame": "2c363d", "seam": "1b2227",
    "steel": "8e9da6", "copper": "b88453", "glass": "1a3c4d", "light": "ffd27a", "jet": "ffd27a",
    "red": "ff5e4d", "green": "7ef5b0",
}
base.PALETTES["cargo_red"] = dict(base.PALETTES["cargo_teal"], paint="9b3a2c")


def build_box(name: str, palette: str) -> None:
    sx, sy, sz = SIZE
    s = FreeCADAssembly(name, palette)
    # Corrugated side and end panels (alternating ribs proud of the skin).
    s.add(make_centered_box(sx - 0.16, sy - 0.24, sz - 0.16, 0.0, sy * 0.5, 0.0), "paint", 0.01)
    n = 13
    for k in range(n):
        z = -sz * 0.5 + 0.3 + k * (sz - 0.6) / (n - 1)
        for side in (-1.0, 1.0):
            s.add(make_centered_box(0.05, sy - 0.36, 0.14, side * (sx * 0.5 - 0.06), sy * 0.5, z), "paint", 0.01)
    for k in range(9):
        x = -sx * 0.5 + 0.3 + k * (sx - 0.6) / 8
        s.add(make_centered_box(0.14, sy - 0.36, 0.05, x, sy * 0.5, -(sz * 0.5 - 0.06)), "paint", 0.01)
    # Frame: corner posts, top and bottom rails, ISO corner castings.
    for cx in (-1.0, 1.0):
        for cz in (-1.0, 1.0):
            s.add(make_centered_box(0.16, sy, 0.16, cx * (sx * 0.5 - 0.08), sy * 0.5, cz * (sz * 0.5 - 0.08)), "frame", 0.01)
            for cy in (0.09, sy - 0.09):
                s.add(make_centered_box(0.2, 0.18, 0.2, cx * (sx * 0.5 - 0.1), cy, cz * (sz * 0.5 - 0.1)), "steel", 0.01)
    for y in (0.08, sy - 0.08):
        for cx in (-1.0, 1.0):
            s.add(make_centered_box(0.14, 0.16, sz, cx * (sx * 0.5 - 0.07), y, 0.0), "frame", 0.01)
        for cz in (-1.0, 1.0):
            s.add(make_centered_box(sx, 0.16, 0.14, 0.0, y, cz * (sz * 0.5 - 0.07)), "frame", 0.01)
    s.add(make_centered_box(sx - 0.2, 0.06, sz - 0.2, 0.0, sy - 0.03, 0.0), "paint", 0.01)
    # Forklift pockets and a hazard band low on each long side.
    for z in (-0.9, 0.9):
        s.add(make_centered_box(sx + 0.02, 0.16, 0.5, 0.0, 0.26, z), "seam", 0.01)
    for side in (-1.0, 1.0):
        s.add(make_centered_box(0.03, 0.12, sz - 0.6, side * (sx * 0.5 + 0.005), 0.55, 0.0), "stripe", 0.01)
    # Door end (+z): two leaves, four locking bars with cam keepers and handles.
    s.add(make_centered_box(0.02, sy - 0.3, 0.03, 0.0, sy * 0.5, sz * 0.5 - 0.02), "seam", 0.01)
    for x in (-1.1, -0.45, 0.45, 1.1):
        s.add(make_cyl_y(0.03, sy - 0.32, x, 0.16, sz * 0.5 + 0.03), "steel", 0.006)
        for y in (0.22, sy - 0.22):
            s.add(make_centered_box(0.1, 0.08, 0.06, x, y, sz * 0.5 + 0.03), "frame", 0.005)
        s.add(make_centered_box(0.05, 0.3, 0.05, x + 0.06, 1.0, sz * 0.5 + 0.07), "stripe", 0.005)
    # Lifting eyes: pad plate plus a ring standing across the box.
    lx, _ly, lz = BOX_LUG
    for cx in (-1.0, 1.0):
        for cz in (-1.0, 1.0):
            x, z = cx * lx, cz * lz
            s.add(make_centered_box(0.3, 0.04, 0.3, x, sy + 0.02, z), "steel", 0.005)
            eye = Part.makeTorus(0.075, 0.025, Vector(x, sy + 0.06, z), Vector(1, 0, 0))
            s.add(eye.common(make_centered_box(0.2, 0.2, 0.3, x, sy + 0.12, z)), "stripe", 0.01)
    export(s, 0.6)


def main() -> None:
    build_box("hangar_cargo_box_a", "cargo_teal")
    build_box("hangar_cargo_box_b", "cargo_red")
    print("All v1.0.29 FreeCAD cargo boxes built.")


if __name__ == "__main__":
    main()
