"""FreeCAD 26.3 builder for the Cosmic Conflict v1.0.29 aft launch portal.

Run from the checkout root with FreeCAD 26.3's bundled Python:
  "C:\\Users\\lakdu\\AppData\\Local\\Programs\\FreeCAD 26.3\\bin\\python.exe" tools/fleet/build_v1029_launch_portal.py

An elevated launch tunnel built out from the hangar's aft wall. Portal-local coordinates (Godot, +Y up):
origin at the centre of the door aperture on the door plane, +Z toward the hangar interior, the tunnel runs
back to the aft wall at z = -TUNNEL_DEPTH. Mirrored in scripts/launch_portal.gd.

  hangar_launch_portal      tunnel, mouth frame, door pockets, guide rails, support columns
  hangar_launch_door_leaf   one sliding leaf (inner edge at x = 0, body toward +x)
"""

from __future__ import annotations

import sys
from pathlib import Path as FsPath

sys.path.insert(0, str(FsPath(__file__).resolve().parent))

import build_v1026_freecad_assets as base  # noqa: E402
from build_v1026_freecad_assets import FreeCADAssembly, make_centered_box, make_cyl_y  # noqa: E402
from build_v1028_freecad_assets import export  # noqa: E402

HALF_W = 9.0
HALF_H = 4.5
TUNNEL_DEPTH = 18.2
WALL = 0.6
LEAF_W = 9.6
LEAF_H = 9.6
LEAF_Z = 1.4
POCKET_X = (9.4, 19.4)
FLOOR_DROP = 31.32   # door centre down to the hangar deck

base.PALETTES["launch_portal"] = {
    "paint": "56636c", "ceramic": "cfd8de", "stripe": "e2b13c", "frame": "2c363d", "seam": "11161a",
    "steel": "8e9da6", "copper": "b88453", "glass": "1a3c4d", "light": "dff4ff", "jet": "dff4ff",
    "red": "ff5e4d", "green": "7ef5b0",
}


def build_portal() -> None:
    s = FreeCADAssembly("hangar_launch_portal", "launch_portal")
    d = TUNNEL_DEPTH
    zc = -d * 0.5
    # Tunnel shell (outer cladding + inner liner), back plate against the aft wall.
    for sx in (-1.0, 1.0):
        s.add(make_centered_box(WALL, 2 * HALF_H + 2 * WALL, d, sx * (HALF_W + WALL * 0.5), 0.0, zc), "paint", 0.02)
    for sy in (-1.0, 1.0):
        s.add(make_centered_box(2 * HALF_W + 2 * WALL, WALL, d, 0.0, sy * (HALF_H + WALL * 0.5), zc), "paint", 0.02)
    s.add(make_centered_box(2 * HALF_W, 2 * HALF_H, 0.6, 0.0, 0.0, -d - 0.3), "seam", 0.02)
    # Inner ribs, ceiling light strips, deck guide markings.
    for k in range(7):
        z = -1.4 - k * (d - 2.8) / 6
        for sx in (-1.0, 1.0):
            s.add(make_centered_box(0.25, 2 * HALF_H, 0.35, sx * (HALF_W - 0.12), 0.0, z), "frame", 0.01)
        s.add(make_centered_box(2 * HALF_W, 0.25, 0.35, 0.0, HALF_H - 0.12, z), "frame", 0.01)
        s.add(make_centered_box(2 * HALF_W, 0.2, 0.35, 0.0, -HALF_H + 0.1, z), "frame", 0.01)
    for sx in (-1.0, 1.0):
        s.add(make_centered_box(0.18, 0.08, d - 1.0, sx * (HALF_W - 1.2), HALF_H - 0.05, zc), "light", 0.01)
        s.add(make_centered_box(0.3, 0.03, d - 1.0, sx * 3.0, -HALF_H + 0.215, zc), "stripe", 0.01)
    s.add(make_centered_box(1.6, 0.12, 1.6, 0.0, HALF_H - 0.08, -d * 0.5), "light", 0.01)
    # Mouth frame with chevron hazard blocks on the inner lip.
    fw = 2.0
    for sx in (-1.0, 1.0):
        s.add(make_centered_box(fw, 2 * (HALF_H + fw), 1.2, sx * (HALF_W + fw * 0.5), 0.0, 0.3), "frame", 0.02)
    for sy in (-1.0, 1.0):
        s.add(make_centered_box(2 * HALF_W, fw, 1.2, 0.0, sy * (HALF_H + fw * 0.5), 0.3), "frame", 0.02)
    for k in range(18):
        x = -HALF_W + 0.5 + k * 1.0
        for sy in (-1.0, 1.0):
            s.add(make_centered_box(0.5, 0.3, 0.06, x, sy * (HALF_H + 0.15), 0.93), "stripe" if k % 2 == 0 else "seam", 0.01)
    for k in range(9):
        y = -HALF_H + 0.5 + k * 1.0
        for sx in (-1.0, 1.0):
            s.add(make_centered_box(0.3, 0.5, 0.06, sx * (HALF_W + 0.15), y, 0.93), "stripe" if k % 2 == 0 else "seam", 0.01)
    # Door pockets: hollow housings the leaves slide into, plus top and bottom guide rails across the opening.
    x0, x1 = POCKET_X
    pw = x1 - x0
    for sx in (-1.0, 1.0):
        xc = sx * (x0 + pw * 0.5)
        s.add(make_centered_box(pw, LEAF_H + 0.8, 0.35, xc, 0.0, 2.0), "paint", 0.02)
        s.add(make_centered_box(pw, LEAF_H + 0.8, 0.15, xc, 0.0, 0.92), "frame", 0.02)
        s.add(make_centered_box(pw, 0.4, 1.4, xc, LEAF_H * 0.5 + 0.2, 1.5), "frame", 0.02)
        s.add(make_centered_box(pw, 0.4, 1.4, xc, -LEAF_H * 0.5 - 0.2, 1.5), "frame", 0.02)
        s.add(make_centered_box(0.4, LEAF_H + 0.8, 1.4, sx * x1, 0.0, 1.5), "frame", 0.02)
        for k in range(5):
            s.add(make_centered_box(0.12, LEAF_H + 0.4, 0.08, sx * (x0 + 1.0 + k * (pw - 2.0) / 4), 0.0, 2.2), "stripe" if k == 0 else "frame", 0.01)
    for sy in (-1.0, 1.0):
        s.add(make_centered_box(2 * x0, 0.3, 1.2, 0.0, sy * (LEAF_H * 0.5 + 0.15), 1.5), "steel", 0.02)
    # Beacon housings on the frame top corners.
    for sx in (-1.0, 1.0):
        s.add(make_cyl_y(0.32, 0.25, sx * (HALF_W + 1.0), HALF_H + fw, 0.6), "frame", 0.01)
        s.add(make_cyl_y(0.24, 0.35, sx * (HALF_W + 1.0), HALF_H + fw + 0.25, 0.6), "stripe", 0.01)
    # Support columns and cross bracing down to the hangar deck.
    col_top = -HALF_H - WALL
    col_len = FLOOR_DROP + col_top
    for sx in (-1.0, 1.0):
        for z in (-2.5, -d + 2.5):
            s.add(make_centered_box(1.2, col_len, 1.2, sx * (HALF_W - 0.5), col_top - col_len * 0.5, z), "paint", 0.02)
            s.add(make_centered_box(2.2, 0.4, 2.2, sx * (HALF_W - 0.5), -FLOOR_DROP + 0.2, z), "frame", 0.02)
        for k in range(4):
            y = col_top - 3.0 - k * 6.0
            s.add(make_centered_box(0.5, 0.5, d - 5.0, sx * (HALF_W - 0.5), y, zc), "frame", 0.02)
    for k in range(4):
        y = col_top - 3.0 - k * 6.0
        for z in (-2.5, -d + 2.5):
            s.add(make_centered_box(2 * HALF_W - 1.0, 0.5, 0.5, 0.0, y, z), "frame", 0.02)
    export(s, 0.5)


def build_leaf() -> None:
    s = FreeCADAssembly("hangar_launch_door_leaf", "launch_portal")
    w, h, t = LEAF_W, LEAF_H, 0.4
    s.add(make_centered_box(w, h, t, w * 0.5, 0.0, 0.0), "paint", 0.02)
    for k in range(6):
        y = -h * 0.5 + 0.8 + k * (h - 1.6) / 5
        s.add(make_centered_box(w - 0.4, 0.22, t + 0.12, w * 0.5, y, 0.0), "frame", 0.01)
    for k in range(3):
        s.add(make_centered_box(0.22, h - 0.4, t + 0.1, 1.6 + k * 3.0, 0.0, 0.0), "frame", 0.01)
    # Hazard chevrons down the meeting edge and a sealing strip.
    for k in range(10):
        y = -h * 0.5 + 0.48 + k * 0.96
        s.add(make_centered_box(0.6, 0.48, t + 0.16, 0.45, y, 0.0), "stripe" if k % 2 == 0 else "seam", 0.01)
    s.add(make_centered_box(0.12, h, t + 0.04, 0.0, 0.0, 0.0), "seam", 0.01)
    # Viewports and a status lamp.
    for y in (1.6, 2.4):
        s.add(make_centered_box(1.4, 0.4, t + 0.06, 4.8, y, 0.0), "glass", 0.01)
    s.add(make_centered_box(0.3, 0.3, t + 0.2, 2.2, 3.6, 0.0), "light", 0.01)
    export(s, 0.5)


def main() -> None:
    build_portal()
    build_leaf()
    print("Launch portal assets built.")


if __name__ == "__main__":
    main()
