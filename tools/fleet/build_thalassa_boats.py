"""Build Thalassa's watercraft with FreeCAD 26.3's bundled Python.

Godot coordinates in metres, +Y up. The Tempest runs toward -Z; the patrol
boats face the approaching player. Nominal waterlines: -7.65 and -1.72.
"""

from build_v1026_freecad_assets import (
    FreeCADAssembly,
    make_centered_box as box,
    make_cyl_between as rail,
    make_cyl_y as post,
    make_cyl_z as disc,
    make_loft_sections as loft,
    oct_xz,
)
from build_v1028_freecad_assets import export
from math import cos, sin, tau


def section(x, y, z, width, depth):
    # Round bilge below the waterline, slightly flattened crown under the deck.
    return [(x + width * cos(a), y + depth * min(0.91, sin(a)), z)
            for a in (tau * i / 32 for i in range(32))]


def tempest():
    boat = FreeCADAssembly("tempest_pontoons", "thalassa_naval")
    for side in (-1, 1):
        x = 13.6 * side
        y = -5.45
        boat.add(loft([section(x, y + lift, z, w, d) for z, w, d, lift in [
            (-28.0, 0.38, 1.1, 2.8), (-25.0, 3.3, 3.7, 1.45),
            (-20.0, 5.25, 4.94, 0.4), (-12.0, 5.85, 5.35, 0),
            (13.5, 5.85, 5.35, 0), (19.9, 5.66, 5.18, 0),
            (21.16, 5.35, 4.94, 0), (21.5, 4.94, 4.56, 0),
        ]]), "paint")
        for z in (-11, -1, 9, 13, 19.5):
            w, d = (5.72, 5.24) if z > 18 else (5.85, 5.35)
            boat.add(loft([section(x, y, z + dz, w + r, d + r)
                           for dz, r in [(-0.36, -0.05), (-0.24, 0.17), (0.24, 0.17), (0.36, -0.05)]]),
                     "frame" if z < 18 else "ceramic")
        # A rolled transom rim, submerged skeg and an armored socket for the
        # separate destructible ballast hatch on the aft face of each float.
        boat.add(loft([section(x, y, z, w, d) for z, w, d in [
            (20.54, 5.52, 5.10), (20.90, 5.64, 5.19), (21.59, 5.24, 4.86),
            (21.66, 4.85, 4.48)]]), "steel")
        boat.add(loft([section(x, y, 21.64, 4.82, 4.46), section(x, y, 21.74, 4.63, 4.3)]), "frame")
        boat.add(disc(3.54, 0.18, x, y, 21.72), "seam")
        boat.add(disc(3.31, 0.12, x, y, 21.88), "paint")
        boat.add(box(0.58, 2.2, 32, x, -10.53, -1.0), "frame")
        for i in range(16):
            a = tau * i / 16
            boat.add(disc(0.13, 0.16, x + 4.18 * cos(a), y + 3.9 * sin(a), 21.7), "steel")
        for sign in (-1, 1):
            boat.add(box(0.32, 0.46, 33.1, x + sign * 5.72, -5.91, 2.88), "stripe")
            boat.add(box(0.36, 0.36, 33.1, x + sign * 5.55, -6.61, 2.88), "seam")
        boat.add(box(5.7, 0.4, 34.4, x, -0.56, 2.1), "ceramic")
        boat.add(box(5.1, 0.22, 8.4, x, -0.30, 15.1), "frame")
        for z in (12.0, 15.0, 18.6):
            boat.add(post(0.10, 1.45, x + side * 2.52, -0.44, z), "steel")
        for h in (0.35, 1.0):
            boat.add(rail((x + side * 2.52, h, 12), (x + side * 2.52, h, 18.6), 0.085), "steel")
        boat.add(box(1.6, 0.48, 0.61, x + side * 1.35, -0.04, 19.2), "frame")
        boat.add(box(1.1, 0.23, 0.20, x + side * 1.35, 0.03, 19.55), "red" if side < 0 else "green")
    export(boat, 0.57)


def tempest_radar():
    """Fixed mast head and independently rotating open array, at boss radar scale."""
    base = FreeCADAssembly("tempest_marine_radar_base", "thalassa_naval")
    base.add(loft([oct_xz(0, h, 0, w, d, 0.63) for h, w, d in [
        (-1.69, 0.63, 0.62), (-1.36, 0.76, 0.68), (-0.58, 0.57, 0.61),
        (-0.28, 0.48, 0.5),
    ]]), "paint")
    base.add(post(0.76, 0.12, 0, -1.69), "steel")
    base.add(post(0.56, 0.20, 0, -0.31), "ceramic")
    base.add(post(0.50, 0.14, 0, -0.12), "seam")
    # The guard hoops are fixed to the housing, below the sweep of the bar.
    for side in (-1, 1):
        bends = [(side*x, y, z) for x, y, z in [
            (0.54, -1.42, 0.3), (0.99, -1.04, 0.39), (1.16, -0.54, 0.29),
            (1.06, -0.22, 0.12), (0.73, -0.14, -0.05), (0.47, -0.23, -0.16),
        ]]
        for a, b in zip(bends, bends[1:]):
            base.add(rail(a, b, 0.042), "ceramic")
    export(base, 0.59)

    bar = FreeCADAssembly("tempest_marine_radar_bar", "thalassa_naval")
    bar.add(post(0.41, 0.24, 0, -0.01), "steel")
    bar.add(post(0.43, 0.055, 0, 0.08), "stripe")
    bar.add(box(1.26, 0.16, 0.68, 0, 0.25, 0), "frame")
    bar.add(box(6.08, 0.66, 0.54, 0, 0.65, 0), "paint")
    bar.add(box(6.12, 0.18, 0.60, 0, 0.40, 0), "ceramic")
    for side in (-1, 1):
        bar.add(box(5.98, 0.36, 0.035, 0, 0.71, side * 0.279), "glass")
        bar.add(box(6.10, 0.055, 0.07, 0, 0.95, side * 0.27), "steel")
        bar.add(box(0.105, 0.71, 0.62, side * 3.065, 0.645, 0), "ceramic")
        bar.add(box(0.055, 0.42, 0.63, side * 2.79, 0.72, 0), "stripe")
    export(bar, 0.5)


def patrol():
    boat = FreeCADAssembly("thalassa_patrol_boat", "thalassa_naval")
    # Broad transom, hard chines, and rising forward sheer with a narrow stem.
    def station(z, w, deck, keel):
        return [(-w, deck, z), (w, deck, z), (w * 0.86, -1.47, z),
                (0.36 * w, keel + 0.18, z), (0, keel, z), (-0.36 * w, keel + 0.18, z),
                (-0.86 * w, -1.47, z)]

    frames = [(-5.4, 2.73, 0.06, -2.6), (-4, 3.18, 0.08, -2.82),
              (1.8, 3.26, 0.14, -2.95), (4.4, 2.29, 0.40, -2.54),
              (5.8, 1.08, 0.63, -1.96), (6.6, 0.09, 0.82, -1.63)]
    boat.add(loft([station(*p) for p in frames]), "paint")
    for side in (-1, 1):
        for a, b in zip(frames, frames[1:]):
            for h, r, finish in [(0, 0.13, "ceramic"), (-0.24, 0.13, "seam"), (-0.54, 0.085, "stripe")]:
                boat.add(rail((side*a[1], a[2]+h, a[0]), (side*b[1], b[2]+h, b[0]), r), finish)
        for z in (-4.1, -1.8, 0.5, 2.3):
            boat.add(post(0.054, 0.81, side * 2.94, 0.08, z), "steel")
        boat.add(rail((side*2.94, 0.86, -4.1), (side*2.94, 0.86, 2.3), 0.056), "steel")
        boat.add(box(0.38, 0.22, 0.58, side*2.94, 0.87, 2.25), "green" if side < 0 else "red")
        boat.add(box(0.46, 0.88, 0.5, side*2.23, -0.65, -5.52), "frame")
        boat.add(box(0.39, 0.11, 1.42, side*1.73, 0.38, 3.63), "stripe")
    boat.add(loft([oct_xz(0, h, 0, w, d, 0.69) for h,w,d in
                   [(0.0, 2.15, 2.45), (0.43, 1.98, 2.21), (0.57, 1.72, 1.99)]]), "frame")
    for y, radius, height, finish in [(0.53, 1.56, 0.23, "steel"), (0.76, 1.29, 0.22, "frame"),
                                      (0.98, 1.10, 0.15, "stripe"), (1.13, 0.82, 0.43, "seam")]:
        boat.add(post(radius, height, 0, y, 0), finish)
    boat.add(box(2.8, 0.27, 1.63, 0, 0.24, -3.94), "ceramic")
    for i in range(7):
        boat.add(box(0.19, 0.09, 1.28, (i-3)*0.34, 0.4, -3.94), "frame")
    boat.add(box(1.18, 0.27, 1.45, 0, 0.54, 4.35), "frame")
    boat.add(post(0.41, 0.19, 0, 0.66, 4.35), "steel")
    export(boat, 0.7)


if __name__ == "__main__":
    tempest()
    tempest_radar()
    patrol()
