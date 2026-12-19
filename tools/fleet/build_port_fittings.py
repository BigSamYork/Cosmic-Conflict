"""High-detail station fittings. Run with FreeCAD's bundled Python.

Y is up, Z faces the approaching pilot. The laser pivots around the origin;
the front of the painted registration strip is at Z = 2.4 m.
"""

from math import cos, sin, tau

from build_v1026_freecad_assets import (
    FreeCADAssembly, Part, Vector, make_centered_box as box,
    make_cone_z as cone, make_cyl_between as pipe, make_cyl_y as post,
    make_cyl_z as disc, make_loft_sections as loft, oct_xy, oct_xz,
)
from build_v1028_freecad_assets import export


def assembly(name):
    result = FreeCADAssembly("port_" + name, "thalassa_naval")
    result.palette = dict(result.palette, paint="586775", frame="29343c",
                          seam="101820", ceramic="b6bdbb", stripe="c8883e")
    return result


def flange(a, x, y, z, radius, bolts):
    a.add(disc(radius, 0.8, x, y, z), "steel")
    a.add(disc(radius * 0.68, 0.95, x, y, z), "seam")
    for i in range(bolts):
        angle = tau * i / bolts
        a.add(disc(0.19, 0.25, x + cos(angle) * radius * 0.83,
                   y + sin(angle) * radius * 0.83, z + 0.78), "frame")


def brow():
    a = assembly("brow")
    a.add(loft([oct_xy(0, 0, z, w, h, 0.88) for z, w, h in [
        (-3.8, 86, 9), (-1.4, 88, 10.5), (0.8, 88, 10.5), (1.9, 85, 9.5)]]), "frame")
    a.add(box(139, 16.6, 0.6, 0, 0, 2.1), "seam")
    for side in (-1, 1):
        x = 77.5 * side
        a.add(box(14, 17, 3.4, x, 0, 2), "paint")
        flange(a, x, 0, 3.65, 6.2, 12)
        a.add(disc(3.4, 0.58, x, 0, 4.6), "glass")
        a.add(disc(1.8, 0.67, x, 0, 4.6), "red" if side < 0 else "green")
        y = 8.98 * side
        a.add(pipe((-70, y, 2.2), (70, y, 2.2), 0.57), "steel")
        for i in range(-9, 10):
            a.add(box(1.2, 2.2, 2.0, i * 7.55, y, 2.22), "paint")
            a.add(disc(0.35, 0.24, i * 7.55, y, 3.22), "steel")
            if i % 3 == 0:
                a.add(box(5.1, 0.78, 1.0, i * 7.55 + 3.65, y, 2.6), "light")
    export(a, 0.44)


def laser():
    a = assembly("twin_laser")
    a.add(loft([oct_xy(0, 0, z, w, h, 0.68) for z, w, h in [
        (-14, 8, 6), (-10, 12, 8), (3, 12, 8), (8, 10, 5.8)]]), "paint")
    a.add(pipe((-13, 0, 0), (13, 0, 0), 5.7), "frame")
    for i in range(9):
        a.add(box(0.86, 1.1, 10.5, 1.58 * (i - 4), 8, -3), "steel")
    for side in (-1, 1):
        x = 5.4 * side
        for radius, length, z, finish in [(4.5, 5.5, 6, "frame"), (3.7, 9, 11, "steel"),
                                           (2.4, 15, 20, "frame"), (2.95, 4, 35, "steel")]:
            a.add(disc(radius, length, x, 0, z), finish)
        a.add(cone(3.55, 2.8, 3, x, 0, 32), "paint")
        for k in range(7):
            a.add(disc(4.2, 0.45, x, 0, 12.2 + k * 1.15), "copper" if k == 4 else "frame")
        for k in range(6):
            angle = tau * k / 6
            a.add(disc(0.32, 13, x + 2.5 * cos(angle), 2.5 * sin(angle), 20), "steel")
        flange(a, x, 0, 38.8, 3.3, 10)
        a.add(disc(1.7, 0.24, x, 0, 39.73), "red")
        a.add(disc(0.79, 0.29, x, 0, 39.73), "light")
        a.add(box(3, 2.1, 12, 11.5 * side, 4.8, -1), "ceramic")
        a.add(disc(0.92, 0.4, 11.5 * side, 4.8, 5), "green")
    export(a, 0.3)


def exchanger():
    """A vented 38 x 24 m cassette with two coolant returns and an inspection well."""
    a = assembly("exchanger")
    a.add(loft([oct_xz(0, h, 0, w, d, 0.85) for h, w, d in [
        (-3, 18, 11), (1, 19, 12), (2.4, 18.2, 11.2)]]), "frame")
    a.add(box(17, 0.4, 19, -8, 2.45, 0), "seam")
    for j in range(12):
        vane = box(15.3, 1.38, 0.56, -8, 3.15, 1.48 * (j - 5.5))
        vane.rotate(Vector(-8, 3.15, 1.48 * (j - 5.5)), Vector(1, 0, 0), 29)
        a.add(vane, "steel")
    for side in (-1, 1):
        a.add(disc(1.63, 20, 8 + 6 * side, 3.25, -10), "steel")
        for z in (-9, -6, 5, 8):
            a.add(disc(1.96, 0.82, 8 + 6 * side, 3.25, z), "copper")
        a.add(box(30, 0.7, 0.75, 0, 2.7, 10.3 * side), "ceramic")
    for r, y, finish in [(5.2, 2.2, "paint"), (4.8, 3.8, "steel"), (4.0, 4.1, "seam")]:
        a.add(post(r, 1.7, 8, y, 0), finish)
    for k in range(8):
        a.add(post(0.32, 0.4, 8 + 4.4 * cos(k * tau / 8), 5.4, 4.4 * sin(k * tau / 8)), "frame")
    a.add(box(5, 0.78, 0.58, 8, 5.91, 0), "stripe")
    export(a, 0.46)


def knuckle():
    a = assembly("knuckle")
    for r, z, depth, finish in [(14, -7, 12, "frame"), (12.7, 4, 4, "steel"),
                                (9.8, 7, 4, "copper"), (8.2, 10, 3, "paint")]:
        a.add(disc(r, depth, 0, 0, z), finish)
    for i in range(14):
        fin = box(2.4, 4.2, 11, 0, 13.9, 1.1)
        fin.rotate(Vector(), Vector(0, 0, 1), i * 360 / 14)
        a.add(fin, "ceramic" if i % 3 else "stripe")
    flange(a, 0, 0, 13, 7.4, 16)
    a.add(Part.makeSphere(4.4, Vector(0, 0, 13)), "glass")
    export(a, 0.32)


def conduit():
    """A flanged, vacuum-jacketed 32 m conduit; centre axis is local Y."""
    a = assembly("conduit")
    a.add(post(5.5, 32, 0, -16, 0), "seam")
    for side in (-1, 1):
        for radius, y, height, material in [(7.6, 15, 2, "steel"), (6.2, 12.9, 2.2, "paint"),
                                             (6.45, 10.4, 1.2, "copper"), (6.35, 8.4, 1, "stripe")]:
            a.add(post(radius, height, 0, side * y - height / 2, 0), material)
    for k in range(12):
        t = tau * k / 12
        x, z = 5.75 * cos(t), 5.75 * sin(t)
        a.add(post(0.51, 26, x, -13, z), "steel" if k % 3 else "light")
        for sign in (-1, 1):
            a.add(post(0.41, 1.24, x * 1.18, sign * 13.9 - 0.62, z * 1.18), "frame")
    export(a, 0.42)


if __name__ == "__main__":
    brow()
    laser()
    exchanger()
    knuckle()
    conduit()
