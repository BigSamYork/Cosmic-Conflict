"""Human settlements in the six surface regions, in metres, Blender +Z up."""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from build_ground import lathe, plate
from ground_forms import UP, X, Y, arc, beam, mark, radial, rim, sleeve, sweep, tube, turn

SIDES = (-1, 1)


def colors(s, body, trim, glass, copper, *, light="ebbd83", ceramic="c9cdbe"):
    s.palette.update(paint=body, stripe=trim, glass=glass, copper=copper,
                     light=light, ceramic=ceramic)


def windows(s, center, tangent, length, n, height=1.1, *, occupied=0.20, trim="steel"):
    """Recess windows behind projecting jambs on an arbitrary upright wall."""
    at, u = Vector(center), Vector(tangent).normalized()
    out = u.cross(UP)
    pitch = length / n
    rng = Random(str(center))
    beam(s, at - u * length/2, at + u * length/2, 0.22, height + 0.20, "seam", bevel=0)
    for i in range(n):
        p = at + out * 0.121 + u * (pitch * (i + 0.5 - n/2))
        span = u * (pitch * 0.44)
        beam(s, p - span, p + span, 0.079, height, "glass", bevel=0)
        if rng.random() < occupied:
            c = p + out * 0.044 + UP * (height * rng.uniform(-0.22, 0.23))
            beam(s, c - span * 0.86, c + span * 0.86, 0.054, height * 0.54, "light", bevel=0)
            c += out * 0.034
            beam(s, c - span * 0.94, c + span * 0.94, 0.064, height * 0.046, "frame", bevel=0)
    for i in range(n + 1):
        p = at + out * 0.12 + u * (pitch * (i - n/2))
        beam(s, p - UP * height * 0.56, p + UP * height * 0.56, 0.09, 0.29, trim, up=out, bevel=0)
    for sign in SIDES:
        p = at + out * 0.11 + UP * sign * (height * 0.5 + 0.075)
        beam(s, p - u * (length/2 + 0.1), p + u * (length/2 + 0.1), 0.42, 0.13, trim, bevel=0)


def entry(s, center, width=2.5, height=2.87, frame="steel", lamp=True, *, rear=False):
    """Recessed double doors under an overhung lintel facing -Y or +Y."""
    start = len(s.vertices)
    x, y, bottom = center
    mid = bottom + height * 0.5
    plate(s, (x, y, mid), (width + 0.4, 0.78, height), "seam")
    for i in SIDES:
        plate(s, (x + i * width * 0.25, y - 0.42, mid), (width * 0.48, 0.12, height * 0.91), "alloy")
        plate(s, (x + i * width * 0.25, y - 0.5, mid + height * 0.2),
              (width * 0.37, 0.064, height * 0.26), "glass")
        plate(s, (x + i * (width * 0.5 + 0.15), y - 0.38, mid),
              (0.28, 1.23, height + 0.34), frame)
    plate(s, (x, y - 0.49, bottom + height), (width + 0.86, 1.41, 0.35), frame)
    plate(s, (x, y - 0.39, bottom), (width + 0.84, 1.53, 0.20), "frame")
    if lamp:
        plate(s, (x, y - 0.73, bottom + height - 0.2), (width * 0.67, 0.16, 0.095), "light")
    if rear:
        s.vertices[start:] = [(2*x-u, 2*y-v, z) for u, v, z in s.vertices[start:]]


def hall(s, x, y, z, radius, length, height, *, roof="paint", frame="stripe", lit=True):
    """A barrel vault with solid end walls, foot rails and transverse ribs."""
    profile = [(radius * cos(i * pi/20), z + height * sin(i * pi/20)) for i in range(21)]
    # The contour runs counterclockwise in XZ, from -Y towards +Y.
    s.rows([[(x + dx, y + i * length/2, h) for dx, h in profile] for i in SIDES],
           roof, reverse=True)
    for i in range(5):
        run = y + length * (i/4 - 0.5)
        points = [(x + dx, run, h) for dx, h in profile]
        sweep(s, points, [0.135] * len(points), frame, 6)
    for i in SIDES:
        plate(s, (x + i * (radius - 0.09), y, z), (0.47, length + 0.27, 0.49), "frame")
        if lit:
            windows(s, (x, y + i * length/2, z + height * 0.39), -X * i, radius * 1.42,
                    max(3, round(radius)), height * 0.25)


def plinth(s, width, depth, top, finish="frame"):
    """Buried piles and a cantilevered cap keep outlying decks on the cliffs."""
    plate(s, (0, 0, top - 1.85), (width * 0.94, depth * 0.94, 3.25), finish)
    plate(s, (0, 0, top - 0.38), (width, depth, 0.76), "alloy")
    for sign in SIDES:
        x = width * 0.36 * sign
        for y in (-depth * 0.35, 0, depth * 0.35):
            plate(s, (x, y, top - 5.84), (width * 0.19, depth * 0.23, 10.5), finish)
            beam(s, (x, y, top - 4.75), (x * 1.25, y * 1.25, top - 0.48), 1.04, 1.4, finish)


def industrial(s):
    colors(s, "59616a", "bf813f", "29384a", "955d40", light="dc8139")
    s.palette.update(frame="363738", ceramic="b9b3a0", steel="878982", alloy="484849", panel="6f4a3e")


def guardrail(s, start, end, count=6):
    a, b = Vector(start), Vector(end)
    for k in range(count + 1):
        p = a.lerp(b, k/count)
        beam(s, p - UP * 0.12, p + UP * 1.13, 0.12, 0.12, "frame", bevel=0)
    for h in (0.48, 1.11):
        beam(s, a + UP*h, b + UP*h, 0.1, 0.1, "stripe", bevel=0)


def crucible(s):
    industrial(s)
    plinth(s, 18.1, 15, 2.4)
    lathe(s, [(2, 4.06), (4, 4.36), (9.8, 4.58), (11.8, 4.45),
              (14.8, 3.09), (16.6, 3.07), (16.6, 2.57), (13.75, 2.39)], "copper", 40)
    for z, radius in [(3.8, 4.49), (6.1, 4.64), (10.1, 4.73), (12.0, 4.59), (15.0, 3.26)]:
        rim(s, (0, 0, z), UP, radius, 0.44, 0.39, "frame", 36)
    rim(s, (0, 0, 16.61), UP, 3.26, 0.78, 0.54, "seal", 36)
    lathe(s, [(13.74, 2.42), (13.85, 2.42)], "light", 32)
    for i in range(14):
        a = tau * i / 14
        d = radial(a)
        beam(s, d * 4.47 + UP * 11.85, d * 3.06 + UP * 15.1, 0.25, 0.18, "panel")
    for side in SIDES:
        hall(s, side * 6.8, 0.1, 2.38, 2.14, 11.98, 3.32, frame="steel")
        guardrail(s, (side * 8.79, -5.91, 2.4), (side * 8.79, 6.02, 2.4))
        for i in range(3):
            x, y, h = side * 6.3, (i - 1) * 2.57, 7.22 + i * 0.91
            tube(s, [(x, y, 5.0), (x, y, h), (side * 3.25, y, h)], 0.36, "steel")
            sleeve(s, (x, y, 5.65), UP, 0.50, 0.54, "frame", 12)
            sleeve(s, (side * 4.97, y, h), X, 0.47, 0.34, "alloy", 12)
        for sign in SIDES:
            x, y = 5.1 * side, 5.17 * sign
            plate(s, (x, y, 6.43), (0.63, 0.72, 8.35), "alloy")
            beam(s, (x, y, 7.03), (x * 0.64, y * 0.64, 10.08), 0.48, 0.54, "steel")
    # Square inspection gallery around a round vessel, tied into the uprights.
    rim(s, (0, 0, 10.20), UP, 5.59, 1.17, 0.28, "steel", 36)
    rim(s, (0, 0, 11.46), UP, 5.51, 0.11, 0.11, "stripe", 36)
    for side in SIDES:
        plate(s, (0, side * 5.16, 10.18), (10.92, 0.86, 0.47), "frame")
        guardrail(s, (-4.71, side * 5.42, 10.36), (4.71, side * 5.42, 10.36), 5)
    for x in (-0.52, 0.52):
        beam(s, (x, -5.66, 2.28), (x, -5.66, 10.38), 0.13, 0.31, "steel")
    for i in range(16):
        beam(s, (-0.57, -5.69, 2.93 + i*0.47), (0.57, -5.69, 2.93 + i*0.47),
             0.12, 0.09, "steel", bevel=0)
    for i in range(16):
        p = radial(tau * i / 16) * 5.44
        beam(s, p + UP * 10.27, p + UP * 11.5, 0.10, 0.11, "steel", bevel=0)


def kiln_battery(s):
    industrial(s)
    plinth(s, 19.0, 17.0, 2.02)
    for side in SIDES:
        guardrail(s, (side * 9.12, -6.84, 2.01), (side * 9.12, 6.93, 2.01))
    guardrail(s, (-7.96, 8.01, 2.01), (7.96, 8.01, 2.01))
    # Individual kilns share the same gas header and two branch lines.
    kilns = [(-4.95, -3.18, 9.0), (4.62, -2.82, 11.41), (-1, 4.28, 15.0)]
    tube(s, [(-5.28, 0.18, 2.1), (-5.28, 0.18, 4.38), (5.45, 0.18, 4.38),
             (5.45, 0.18, 2.1)], 0.49, "frame", 12)
    for x, y, h in kilns:
        tube(s, [(x, 0.18, 4.38), (x, y, 4.38)], 0.38, "steel")
        sleeve(s, (x, 0.18, 4.38), X, 0.58, 0.39, "stripe", 12)
        lathe(s, [(1.84, 3.21), (3.47, 3.41), (h * 0.63, 2.66),
                  (h - 1.4, 1.82), (h, 1.68), (h, 1.25), (h - 1.8, 1.21)],
              "panel", 32, (x, y))
        for z, radius in [(3.04, 3.49), (h * 0.63, 2.81), (h - 1.38, 1.97)]:
            rim(s, (x, y, z), UP, radius, 0.37, 0.37, "alloy")
        rim(s, (x, y, h), UP, 1.89, 0.69, 0.78, "seal", 28)
        lathe(s, [(h - 1.84, 1.21), (h - 1.72, 1.21)], "light", 24, (x, y))
        for i in range(8):
            p = Vector((x, y, 0))
            a = (i + 0.5) * tau / 8
            sweep(s, [p + radial(a) * r + UP * z for z, r in
                      [(2, 3.64), (3.41, 3.42), (h * 0.63, 2.67), (h - 1.35, 1.84)]],
                  [0.21, 0.18, 0.12, 0.086], "copper", 7, smooth=False)
        plate(s, (x, y - 3.25, 3.29), (2.45, 1.08, 2.81), "seal")
        for side in SIDES:
            plate(s, (x + side * 1.09, y - 3.59, 3.27), (0.29, 0.93, 2.65), "steel")
        plate(s, (x, y - 3.6, 4.44), (2.64, 1.15, 0.44), "frame")
        for i in range(3):
            plate(s, (x, y - 3.8, 2.78 + i * 0.48), (1.58, 0.09, 0.099), "light")


def exchange(s):
    industrial(s)
    plinth(s, 16, 17.5, 2.25)
    plate(s, (0, 0, 4.14), (14.9, 16.3, 4.62), "paint")
    for sign in SIDES:
        windows(s, (0, sign * 8.15, 4.37), -sign * X, 13.1, 9)
        y = sign * 5.66
        sleeve(s, (0, y, 6.91), X, 1.03, 15.36, "frame", 20)
        for x in (-7.47, -3.6, 3.6, 7.47):
            sleeve(s, (x, y, 6.91), X, 1.11, 0.26, "steel", 16)
        for z in (6.48, 11.27):
            plate(s, (0, sign * 3.82, z), (14.18, 0.53, 0.56), "alloy")
        for x in (-6.82, 0, 6.82):
            plate(s, (x, sign * 3.82, 8.98), (0.53, 0.55, 5.16), "stripe")
        for z in (7.31, 8.11, 8.91, 9.71, 10.51):
            plate(s, (sign * 6.78, 0, z), (0.54, 7.51, 0.25), "alloy")
        # Common crosshead at the exposed return ends.
        plate(s, (0, sign * 5.61, 10.21), (13.73, 0.96, 0.52), "frame")
    for i in range(14):
        x = i - 6.5
        plate(s, (x, 0, 8.94), (0.19, 7.41, 4.89), "steel")
    for i in (-2, 2):
        beam(s, (-6.86, i, 12.51 + 0.20*i), (6.86, i, 12.51 + 0.20*i),
             0.54, 1.09, "alloy")
    for i in range(6):
        x = (i - 2.5) * 2.31
        tube(s, [(x, -5.66, 7.26), (x, -5.66, 11.79), (x, -3.13, 12.12),
                 (x, 3.34, 13.46), (x, 5.66, 13.14), (x, 5.66, 7.26)],
             0.43, "copper", 12, bend=1.4)
        for sign in SIDES:
            sleeve(s, (x, sign * 5.66, 7.96), UP, 0.63, 0.52, "steel", 14)
            beam(s, (x, sign * 5.66, 10.24), (x, sign * 3.77, 10.24),
                 0.31, 0.37, "frame", bevel=0)
            sleeve(s, (x, sign * 5.66, 10.24), UP, 0.53, 0.28, "alloy", 14)


def polar(s):
    colors(s, "bccacc", "50728b", "2d4959", "946547", light="e8c299", ceramic="d1dcd8")


def observatory(s):
    polar(s)
    z, r = 5.72, 6.88
    lathe(s, [(-6.23, 5.95), (1.1, 6.93), (3.77, 6.93), (4.92, 7.32),
              (5.43, 7.32), (5.51, 6.64), (5.86, 6.64)], "paint", 40)
    rim(s, (0, 0, z - 0.41), UP, 7.48, 0.91, 0.31, "stripe", 40)
    rim(s, (0, 0, z), UP, 7.09, 0.76, 0.55, "frame", 40)
    for i in range(10):
        a = (i + 0.5) * tau / 10
        d = radial(a)
        windows(s, d * 6.92 + UP * 3.16, UP.cross(d), 3.8, 3, 0.88)
    # Cut an actual meridional slot in the shell. Its sides are returned
    # radially to a recessed dark liner, framing the sliding optical saddle.
    def dome(phi, lat, radius=r):
        return Vector((radius * sin(lat), -radius * cos(lat) * cos(phi),
                       z + radius * cos(lat) * sin(phi)))

    lathe(s, [(z + 5.91 * sin(i*pi/30), 5.91 * cos(i*pi/30) + 0.01)
              for i in range(16)], "seal", 32)
    gap, low, high = 0.348, 0.29, 1.94
    for l0, l1, t0, t1, nx, ny in [(-pi/2 + 0.006, -gap, 0, pi, 11, 25),
                                   (gap, pi/2 - 0.006, 0, pi, 11, 25),
                                   (-gap, gap, 0, low, 8, 4), (-gap, gap, high, pi, 8, 11)]:
        s.rows([[dome(t0 + (t1-t0) * j/ny, l0 + (l1-l0) * i/nx) for i in range(nx + 1)]
                for j in range(ny + 1)], "ceramic", closed=False, caps=False)
    for sign in SIDES:
        for lat in (gap, 0.78, 1.18):
            points = [dome(i*pi/28, sign * lat, r + 0.01) for i in range(29)]
            sweep(s, points, [0.15 if lat == gap else 0.076] * 29,
                  "stripe" if lat == gap else "steel", 7)
        s.rows([[dome(low + (high-low)*i/20, sign * gap, radius) for radius in (5.82, r)]
                for i in range(21)], "frame", closed=False, caps=False, reverse=sign < 0)
    for angle in [low, high]:
        plate(s, dome(angle, 0, 6.51), (4.72, 0.93, 0.66), "stripe")
    pivot = Vector((0, -2.72, 9.54))
    line = Vector((0, -0.72, 0.70)).normalized()
    sleeve(s, pivot, X, 1.55, 5.14, "frame", 24)
    turn(s, pivot, line, [(-0.95, 1.37), (0.61, 1.46), (1.07, 1.64),
                          (5.82, 1.71), (6.47, 1.94), (6.95, 1.94),
                          (6.95, 1.67), (6.53, 1.61)], "steel", 36)
    sleeve(s, pivot + line * 6.6, line, 1.63, 0.12, "glass", 32)
    for along, width in [(2.32, 1.81), (5.62, 1.84), (6.94, 1.99)]:
        rim(s, pivot + line * along, line, width, 0.38, 0.26, "frame", 32)
    plate(s, (7.17, 0, -2.11), (6.2, 8.47, 5.62), "stripe")
    hall(s, 7.17, 0, 0.64, 3.12, 8.56, 3.82, lit=False)
    entry(s, (7.17, -4.16, 0.48), 2.08, 2.47)


def borehead(s):
    polar(s)
    plinth(s, 17.5, 13.48, 2.54)
    for sign in SIDES:
        hall(s, sign * 5.08, 0, 2.54, 3.32, 10.52, 4.6)
    # Every diagonal ends on the same corner line as the adjacent uprights.
    def leg(i, j, z):
        t = (z - 2.4) / 16.7
        return Vector((i * (4.66 - 2.94 * t), j * (3.78 - 2.21 * t), z))

    levels = [2.4, 6.77, 10.81, 14.23, 16.89, 19.1]
    for i in SIDES:
        for j in SIDES:
            beam(s, leg(i, j, 2.4), leg(i, j, 19.1), 0.73, 0.74, "ceramic", taper=0.59)
        for k, h in enumerate(levels[1:]):
            a, b = levels[k], h
            beam(s, leg(i, -1, h), leg(i, 1, h), 0.32, 0.35, "alloy")
            beam(s, leg(-1, i, h), leg(1, i, h), 0.31, 0.34, "alloy")
            side = i if k % 2 else -i
            beam(s, leg(i, side, a), leg(i, -side, b), 0.27, 0.30, "steel")
            beam(s, leg(side, i, a), leg(-side, i, b), 0.29, 0.29, "stripe")
    lathe(s, [(2.2, 1.52), (3.2, 1.68), (3.74, 1.28), (8.6, 1.19),
              (9.28, 0.83), (19.21, 0.83)], "frame", 24)
    for h, r in [(3.35, 1.73), (6.77, 1.31), (10.81, 1.14), (16.89, 1.07)]:
        sleeve(s, (0, 0, h), UP, r, 0.57, "copper")
        if h < 3.6:
            continue
        for sign in SIDES:
            beam(s, (0, 0, h), leg(sign, -1, h) * 0.5 + leg(sign, 1, h) * 0.5,
                 0.29, 0.27, "steel")
    plate(s, (0, 0, 19.44), (5.31, 4.91, 1.20), "stripe")
    plate(s, (0, 0, 20.01), (5.53, 5.11, 0.32), "paint")
    for i in SIDES:
        sleeve(s, (i * 1.85, 0, 19.49), Y, 0.59, 5.09, "alloy")
        sleeve(s, (i * 1.85, 0, 19.49), Y, 0.25, 5.31, "ceramic")


def greenhouse(s):
    polar(s)
    homes = [(-4.73, 0, 4.35), (4.61, 3.91, 3.91), (3.45, -5.07, 3.11)]
    for x, y, r in homes:
        lathe(s, [(-5.6, r * 0.78), (0.0, r * 0.92), (0.32, r),
                  (2.09, r), (2.21, r * 1.03)], "paint", 32, (x, y))
        for z in (0.42, 2.23):
            rim(s, (x, y, z), UP, r * 1.054, 0.48, 0.29, "stripe", 32)
        # Set each pressure pane between a radial frame and two purlins.
        def point(a, theta):
            return Vector((x, y, 2.23 + r * 0.84 * sin(theta))) + radial(a) * (r * cos(theta))

        lathe(s, [(2.23 + r * 0.84 * sin(i*pi/24), r * cos(i*pi/24))
                  for i in range(12)], "glass", 36, (x, y))
        for i in range(12):
            a = tau * i/12
            path = [point(a, j * pi/24) for j in range(12)]
            sweep(s, path, [0.094] * 12, "steel", 6)
            tube(s, [(x + r * cos(a), y + r * sin(a), 0.4), path[0]], 0.14, "ceramic", 6)
        for i in (4, 8):
            p = point(0, i*pi/24)
            rim(s, (x, y, p.z), UP, (p.x - x) + 0.08, 0.19, 0.14, "steel", 36)
        sleeve(s, (x, y, 2.21 + r * 0.84), UP, r * 0.16, 0.29, "ceramic", 16)
    # A continuous three-way pressure vestibule spans the gaps between drums.
    for x, y, r in homes:
        d = Vector((x, y, 0)).normalized()
        p = Vector((0, 0, 1.55))
        end = Vector((x, y, 1.55)) - d * (r * 0.7)
        beam(s, p, end, 2.53, 2.98, "frame", bevel=0.36)
        run = (end - p).length
        for k in range(4):
            c = p.lerp(end, (k + 0.5) / 4)
            beam(s, c - d * (0.112 * run), c + d * (0.112 * run),
                 2.74, 3.21, "paint" if k < 3 else "stripe", bevel=0.42)
    sleeve(s, (0, 0, 1.21), UP, 2.07, 4.15, "stripe")
    entry(s, (-4.73, -4.27, 0.09), 2.5, 2.41, "stripe")


def desert(s):
    colors(s, "bd8b57", "527676", "234245", "956042", light="deb780", ceramic="d9b989")
    s.palette.update(panel="a27149", frame="5c4335", alloy="855c3b")


def masonry(s, center, dimensions, finish="paint", cut=0.13):
    start = len(s.vertices)
    plate(s, center, dimensions, finish, cut)
    mark(s, start, "plaster")


def windcatcher(s):
    desert(s)
    for z, w, d, h, finish in [(-1.5, 17.6, 15.2, 6.91, "panel"), (3.01, 16.41, 14.26, 2.92, "paint"),
                                (4.44, 16.91, 14.76, 0.42, "ceramic")]:
        masonry(s, (0, 0, z), (w, d, h), finish)
    windows(s, (0, -7.1, 3.19), X, 13.84, 8, 1.12, trim="frame")
    for x, y, h in [(-4.73, -3.46, 14.88), (4.17, 1.35, 19.1), (-3.36, 3.7, 10.21)]:
        masonry(s, (x, y, 4.26), (5.62, 5.6, 2.15), "panel")
        masonry(s, (x, y, h * 0.5), (4.46, 4.46, h - 7.72), "ceramic")
        masonry(s, (x, y, h - 4.19), (4.88, 4.88, 0.62))
        masonry(s, (x, y, h - 0.16), (4.9, 4.9, 0.59), "ceramic")
        plate(s, (x, y, h + 0.25), (5.25, 5.25, 0.36), "copper")
        plate(s, (x, y, h + 0.41), (4.58, 4.58, 0.23), "stripe")
        # Four deep wind slots share a central baffle, shaded by the cap.
        plate(s, (x, y, h - 2.25), (3.11, 3.11, 4.01), "seam")
        for j in range(4):
            a = j * pi/2
            n, u = radial(a), radial(a + pi/2)
            pos = Vector((x, y, h - 2.17))
            masonry(s, pos + (n + u) * 1.96, (0.61, 0.61, 4.57), "ceramic")
            foot = Vector((x, y, 4.15)) + (n + u) * 2.41
            top = pos + (n + u) * 2.11 - UP * 2.08
            start = len(s.vertices)
            beam(s, foot, top, 0.67, 0.82, "paint", up=n, taper=0.58)
            mark(s, start, "plaster")
            for k in range(4):
                mid = pos + n * 1.94 + UP * (0.76 * k - 1.12)
                beam(s, mid - u * 1.79, mid + u * 1.79, 0.82, 0.18,
                     "frame", up=(UP + n * 0.66).normalized())
            beam(s, pos + n * 2.12 - UP * 1.77, pos + n * 2.12 + UP * 1.75,
                 0.16, 0.23, "alloy", up=n)


def cistern(s):
    desert(s)
    start = len(s.vertices)
    lathe(s, [(-5.67, 7.85), (0.62, 8.74), (0.68, 8.26), (1.08, 8.2),
              (1.11, 7.74), (1.51, 7.7), (1.57, 7.16), (1.97, 7.12), (2.01, 6.69),
              (2.41, 6.62), (2.41, 4.12), (1.13, 3.97)], "paint", 44)
    rim(s, (0, 0, 2.53), UP, 4.31, 0.57, 0.57, "ceramic", 40)
    mark(s, start, "plaster")
    sleeve(s, (0, 0, 1.79), UP, 4.14, 0.16, "glass", 40)
    # The canopy drains toward its oculus and a hanging central rain chain.
    profile = [(9.17, 1.0), (11.73, 2.32), (12.31, 4.22), (10.38, 6.72),
               (9.46, 7.26), (8.96, 6.94), (9.81, 6.20), (11.53, 4.06),
               (11.04, 2.91), (8.77, 1.53), (8.77, 1.0), (9.17, 1.0)]
    turn(s, (0, 0, 0), UP, profile[::-1], "copper", 40, caps=False)
    for z, r in [(9.04, 7.16), (12.31, 4.36), (8.71, 1.62)]:
        rim(s, (0, 0, z), UP, r, 0.54, 0.29, "stripe", 40)
    for j in range(10):
        d = radial((j + 0.5) * tau/10)
        p = d * 5.45
        start = len(s.vertices)
        turn(s, p, UP, [(2.17, 0.69), (2.82, 0.76), (3.16, 0.48),
                       (8.01, 0.39), (8.62, 0.64), (9.21, 0.81)], "ceramic", 12)
        mark(s, start, "plaster")
        for z, r in [(3.15, 0.54), (8.27, 0.63)]:
            sleeve(s, p + UP * z, UP, r, 0.48, "stripe", 12)
        beam(s, p + UP * 8.57, d * 4.46 + UP * 11.48, 0.35, 0.41, "frame")
        beam(s, p + UP * 8.68, d * 6.76 + UP * 9.49, 0.36, 0.44, "frame")
        sweep(s, [d * r + UP * z for z, r in profile[:5]],
              [0.12, 0.11, 0.13, 0.13, 0.17], "alloy", 6)
    for sign in SIDES:
        tube(s, [(sign * 1.27, 0, 8.81), (sign * 0.44, 0, 8.01), (sign * 0.44, 0, 1.81)],
             0.12, "stripe", 9)


def caravanserai(s):
    desert(s)
    for side in SIDES:
        x = side * 7.31
        masonry(s, (x, 0, 1.37), (3.8, 17.43, 11.2))
        masonry(s, (x, 0, 6.85), (4.2, 17.78, 0.59), "ceramic")
        start = len(s.vertices)
        hall(s, x, 0, 6.93, 1.94, 16.98, 1.93, roof="ceramic", frame="panel", lit=False)
        mark(s, start, "plaster")
        for j in range(5):
            y = (j - 2) * 3.86
            start = len(s.vertices)
            for sign in SIDES:
                beam(s, (x + sign * 2.21, y, -3.81), (x + sign * 1.83, y, 7.05),
                     1.35, 0.94, "panel", up=X, taper=0.61)
            mark(s, start, "plaster")
            if j < 4:
                windows(s, (x + side*1.89, y + 1.92, 4.59), Y * side, 2.62, 2, 1.51, trim="frame")
    masonry(s, (0, 7.01, 1.53), (12.6, 3.46, 10.86))
    start = len(s.vertices)
    hall(s, 0, 7.01, 6.63, 5.53, 3.41, 2.79, roof="ceramic", frame="panel", lit=False)
    mark(s, start, "plaster")
    entry(s, (0, 5.35, -0.13), 3.04, 4.78, "frame")
    # Recess the court behind a masonry arch of alternating voussoirs.
    start = len(s.vertices)
    for side in SIDES:
        masonry(s, (side * 4.32, -7, 0.66), (2.81, 4.11, 10.96), "panel")
        masonry(s, (side * 4.32, -7, 5.94), (3.13, 4.36, 0.69), "ceramic")
    for k in range(15):
        # Revolving about -Y gives an arch in XZ, from +X to -X.
        a, b = k * pi/15, (k + 1) * pi/15
        arc(s, (0, -7, 6.21), a, b, 4.15 + (0.29 if k == 7 else 0.0),
            1.13, 4.17 if k % 3 else 4.38, "ceramic" if k % 3 else "paint", 2, axis=-Y)
    mark(s, start, "plaster")
    for side in SIDES:
        plate(s, (side * 3.45, -9.06, 4.62), (0.64, 0.46, 1.24), "frame")
        plate(s, (side * 3.45, -9.26, 4.65), (0.38, 0.21, 0.77), "light")


def metropolis(s):
    colors(s, "67647b", "a98782", "453c68", "937056", light="a88361", ceramic="a6a5a7")
    s.palette.update(frame="333449", seal="202133", alloy="484854", steel="83818e")


def arcade(s):
    metropolis(s)
    for side in SIDES:
        x = side * 6.34
        # Recess the street-side shops into two continuous stone arcades.
        plate(s, (x, 0, 5.71), (4.04, 19.46, 14.16), "paint")
        plate(s, (x, 0, 0.14), (4.32, 19.86, 0.42), "alloy")
        for z in (2.47, 6.67, 10.86):
            windows(s, (x, -9.69, z), X, 3.38, 3, 2.31)
            windows(s, (x, 9.69, z), -X, 3.38, 3, 2.31)
            windows(s, (x - side * 1.97, 0, z), -Y * side, 17.53, 14, 2.77, occupied=0.32)
            windows(s, (x + side * 1.97, 0, z + 0.56), Y * side, 17.73, 9, 1.23)
            plate(s, (x, 0, z + 1.88), (4.54, 19.93, 0.37), "steel")
        for i in range(5):
            y = -9.04 + i * 4.52
            plate(s, (x - side * 2.11, y, 6.4), (0.74, 0.58, 13.07), "alloy")
            plate(s, (x - side * 2.23, y, 12.97), (0.85, 0.88, 1.74), "stripe")
        plate(s, (x, 0, 12.88), (4.47, 19.86, 0.51), "frame")
    # The glass follows the actual Gothic roof curve. Multiple steel frames
    # and three longitudinal purlins carry its edges to the side piers.
    for side in SIDES:
        def arch(t):
            return (side * 4.14 * (1 - t**1.61), 13.16 + 6.22 * t**0.91)
        roof = [arch(k/14) for k in range(15)]
        s.rows([[(x, y, z) for x, z in roof] for y in [-9.46, 9.46]],
               "glass", closed=False, caps=False, reverse=side > 0)
        for i in range(5):
            y = -9.04 + i * 4.52
            pts = [(x, y, z) for x, z in roof]
            sweep(s, pts, [0.34 - 0.013*k for k in range(15)], "steel", 8, smooth=False)
        for j in (4, 9):
            x, z = roof[j]
            beam(s, (x, -9.43, z), (x, 9.43, z), 0.14, 0.21, "frame")
    plate(s, (0, 0, 19.41), (0.71, 19.31, 0.49), "stripe")


def lantern_hotel(s):
    metropolis(s)
    sleeve(s, (0, 0, 15.51), UP, 2.91, 34.06, "frame", 16)
    sleeve(s, (0, 0, 2.72), UP, 4.35, 7.5, "paint", 24)
    entry(s, (0, -4.22, 0.21), 3.06, 4.01, "stripe")
    for i, (r, z) in enumerate([(6.43, 6.52), (7.37, 13.39), (5.73, 20.32), (4.21, 27.17)]):
        lathe(s, [(z - 1.08, min(3.3, r * 0.70)), (z - 0.59, r * 0.83),
                  (z, r), (z + 0.51, r), (z + 0.67, r * 0.91),
                  (z + 4.38, r * 0.87), (z + 4.61, r * 0.92), (z + 5.12, r * 0.92),
                  (z + 5.56, r * 0.62)], "alloy", 20, phase=pi/20, smooth=False)
        rim(s, (0, 0, z + 0.55), UP, r * 1.01, 0.82, 0.28, "stripe", 20)
        rim(s, (0, 0, z + 4.77), UP, r * 0.94, 0.61, 0.29, "steel", 20)
        # Two guest floors per tier. Leave the central riser and eaves visible.
        for j in range(20):
            a = (j + 0.5) * tau/20
            root = radial(a) * (r * 0.937)
            top = radial(a) * (r * 0.907)
            beam(s, root + UP * (z + 0.47), top + UP * (z + 4.88), 0.17, 0.29,
                 "steel", up=radial(a), bevel=0)
            a0, a1 = a + 0.009, a + tau/20 - 0.009
            for k in range(2):
                occupied = (3 * j + 4 * i + 7 * k) % 13 in (0, 5)
                arc(s, (0, 0, z + 1.51 + k * 1.93), a0, a1, r * (0.941 - k * 0.021),
                    0.48, 1.61, "glass", 1)
                if occupied:
                    for rise in (0.29, -0.26):
                        arc(s, (0, 0, z + 1.51 + k * 1.93 + rise), a0 + 0.011, a1 - 0.011,
                            r * (0.946 - k * 0.021), 0.19, 0.43, "light", 1)
    sleeve(s, (0, 0, 32.63), UP, 2.73, 0.98, "paint", 20)
    sleeve(s, (0, 0, 33.25), UP, 1.16, 0.88, "steel", 16)
    sweep(s, [(0, 0, 33.5), (0, 0, 36.12), (0, 0, 37.23)], [0.22, 0.13, 0.06], "copper", 10)


def sky_exchange(s):
    metropolis(s)
    for sign in SIDES:
        h = 24 if sign < 0 else 30
        x = sign * 5.81
        plate(s, (x, 0, h/2 - 1), (5.72, 8.97, h + 2), "alloy")
        for side in SIDES:
            for k in (-1, 0, 1):
                plate(s, (x + side * 2.86, k * 3.81, h/2), (0.45, 0.88, h + 0.94), "paint")
            for z in range(2, h, 3):
                windows(s, (x, side * 4.48, z), -X * side, 5.21, 4, 1.78, occupied=0.25)
            plate(s, (x + sign * 2.83, side * 1.85, h/2), (0.24, 2.76, h - 1.3), "glass")
        for z in range(3, h + 1, 3):
            plate(s, (x, 0, z), (6.11, 9.55, 0.32), "stripe" if z % 12 == 0 else "steel")
        plate(s, (x, 0.79, h + 1.08), (4.36, 5.96, 2.08), "frame")
        for j in range(5):
            plate(s, (x, -1.28 + j * 1.0, h + 2.07), (4.35, 0.34, 0.35), "steel")
    # A pair of glazed pedestrian trusses. Span the cores on both sides.
    for z in (11.71, 20.71):
        plate(s, (0, 0, z), (6.52, 3.78, 3.06), "glass")
        for sign in SIDES:
            plate(s, (0, 0, z + sign * 1.46), (7.51, 4.24, 0.43), "paint")
            plate(s, (0, sign * 1.93, z), (6.15, 0.16, 0.13), "stripe")
            for j in range(4):
                x = (j - 2) * 1.54
                rise = 1.39 if j % 2 else -1.39
                beam(s, (x, sign * 1.91, z + rise), (x + 1.54, sign * 1.91, z - rise),
                     0.19, 0.22, "steel", up=Y)


def marsh(s):
    colors(s, "648252", "ba9658", "273b40", "93603e", light="cd9f6d", ceramic="cab886")
    s.palette.update(panel="836139", frame="584030", alloy="746144", steel="77573a",
                     undercoat="435b38")


def timber(s, points, radii, finish="frame", sides=10):
    start = len(s.vertices)
    sweep(s, points, radii, finish, sides)
    mark(s, start, "bark")


def footbridge(s, a, b, width):
    """A timber footway, including its two load rails and handrails."""
    a, b = Vector(a), Vector(b)
    tangent = (b - a).normalized()
    wing = UP.cross(tangent).normalized() * (width * 0.48)
    start = len(s.vertices)
    beam(s, a, b, width, 0.24, "stripe")
    for side in SIDES:
        p = a + wing * side - UP * 0.17
        q = b + wing * side - UP * 0.17
        beam(s, p, q, 0.22, 0.42, "frame")
        beam(s, p + UP * 1.28, q + UP * 1.28, 0.14, 0.16, "copper")
        for j in range(5):
            at = p.lerp(q, j/4)
            beam(s, at, at + UP * 1.32, 0.13, 0.14, "frame", bevel=0)
    mark(s, start, "bark")


def canopy_clinic(s):
    marsh(s)
    pods = [Vector((-4.71, -3.13, 10.12)), Vector((4.28, -1.23, 13.41)),
            Vector((-0.45, 5.54, 8.91))]
    for i, p in enumerate(pods):
        foot = Vector((p.x * 1.27, p.y * 1.23, -1.74))
        crotch = foot.lerp(p, 0.54) + radial(i * 2.1) * 0.76
        timber(s, [foot, foot.lerp(crotch, 0.38), crotch, p - UP * 2.36, p],
               [1.35, 0.94, 0.75, 0.89, 1.48], sides=14)
        for j in range(6):
            d = radial((j + i * 0.52) * tau/6)
            tip = p + d * 2.68 - UP * 0.23
            timber(s, [crotch, crotch.lerp(tip, 0.57) + d * 0.41, tip],
                   [0.41, 0.31, 0.23], sides=8)
            timber(s, [foot + d * 2.01 + UP * 1.05, foot + d * 1.47 + UP * 2.21,
                       foot.lerp(crotch, 0.49)], [0.25, 0.36, 0.49], sides=7)
        start = len(s.vertices)
        turn(s, p, UP, [(-1.45, 1.16), (-0.77, 2.42), (-0.28, 3.44), (0.16, 3.42),
                       (0.23, 2.98), (2.13, 2.86)], "ceramic", 24)
        rim(s, p, UP, 3.53, 0.48, 0.31, "copper", 24)
        mark(s, start, "bark")
        for j in range(12):
            a = tau * j/12
            window = p + UP * 1.13
            arc(s, window, a + 0.022, a + tau/12 - 0.022, 3.066, 0.38, 1.46, "glass", 2)
            if (j + i * 2) % 7 == 0:
                arc(s, p + UP * 1.33, a + 0.041, a + tau/12 - 0.041, 3.12, 0.17, 0.61, "light", 2)
            timber(s, [p + radial(a) * 3.08 + UP * 0.14, p + radial(a) * 3.09 + UP * 2.22],
                   [0.079, 0.104], "copper", 6)
        start = len(s.vertices)
        turn(s, p, UP, [(1.89, 2.92), (2.15, 3.77), (2.49, 3.67), (3.17, 2.37),
                       (3.67, 0.82), (3.73, 0.06)], "paint", 32)
        for j in range(19):
            a = j * tau/19
            sweep(s, [p + radial(a + 0.12*f) * r + UP * z for f, (r, z) in
                      enumerate([(3.76, 2.22), (3.41, 2.66), (2.34, 3.2), (0.58, 3.67)])],
                  [0.175, 0.14, 0.096, 0.033], "undercoat", 6)
        mark(s, start, "leaf")
    for other in pods[1:]:
        footbridge(s, pods[0], other, 1.59)


def reed_lodge(s):
    marsh(s)
    lodges = [Vector((-4.74, 0.28, 3.48)), Vector((3.64, 3.16, 4.76)), Vector((2.35, -4.79, 2.85))]
    rng = Random(s.name)
    for i, p in enumerate(lodges):
        for j in range(8):
            a = tau * j/8
            toe = Vector((p.x, p.y, -1.47)) + radial(a) * 3.97
            shoulder = p + radial(a) * 2.78
            timber(s, [toe, toe.lerp(shoulder, 0.75), shoulder], [0.31, 0.24, 0.39])
            timber(s, [toe.lerp(shoulder, 0.51), p + radial(a + tau/8) * 3.29],
                   [0.135, 0.17], "copper", 7)
        start = len(s.vertices)
        turn(s, p, UP, [(-0.65, 2.86), (-0.36, 3.74), (0.18, 3.77), (0.28, 2.98),
                       (2.42, 3.11)], "panel", 24)
        rim(s, p - UP * 0.13, UP, 3.81, 0.36, 0.24, "frame")
        mark(s, start, "bark")
        for j in range(10):
            a = j * tau/10
            arc(s, p + UP * 1.27, a + 0.057, a + tau/10 - 0.057, 3.12, 0.24, 1.28, "glass", 3)
            if (j + i) % 5 == 0:
                arc(s, p + UP * 1.36, a + 0.11, a + tau/10 - 0.11, 3.16, 0.21, 0.54, "light", 3)
            timber(s, [p + radial(a) * 3.21, p + radial(a) * 3.47 + UP * 2.57],
                   [0.099, 0.141], sides=6)
        # Sloping courses of bundled reeds, with slightly uneven lower edges.
        start = len(s.vertices)
        for k, (height, bottom, top) in enumerate([(2.22, 4.12, 2.61), (3.42, 3.19, 1.54),
                                                    (4.67, 2.02, 0.42), (5.86, 0.72, 0.089)]):
            rise = 1.59 if k != 3 else 0.99
            finish = ["frame", "stripe", "panel", "copper"][k]
            rows = [[], [], [], []]
            for j in range(56):
                d = radial(j * tau/56)
                r = bottom + rng.uniform(-0.14, 0.12)
                drop = height + rng.uniform(-0.11, 0.09)
                rows[0].append(p + d * (r - 0.43) + UP * (drop - 0.09))
                rows[1].append(p + d * r + UP * drop)
                rows[2].append(p + d * (top + 0.61*(r-top)) + UP * (height + rise * 0.37))
                rows[3].append(p + d * top + UP * (height + rise))
            s.rows(rows, finish, smooth=False)
        mark(s, start, "bark")
    for other in lodges[1:]:
        footbridge(s, lodges[0], other, 1.47)


def seed_vault(s):
    marsh(s)
    rng = Random(s.name)
    rows = []
    for i in range(24):
        f = i/23
        h = f*17.77 - 1.45
        center = Vector((0.61 * sin(2.7 * f), 0.32 * f, h))
        r = 0.16 + 6.51 * sin(0.36 + (pi-0.36)*f)**0.62 * (1.08 - 0.17*f)
        rows.append([center + radial(j * tau/72) * r * (1 + 0.049 * cos(j * pi/3 + 2.5*f))
                     for j in range(72)])
    start = len(s.vertices)
    s.rows(rows, "paint")
    mark(s, start, "leaf")
    for j in range(12):
        a = j*tau/12
        if j == 9:
            continue
        path = []
        for k in range(3, 24):
            t = j*6 + 72 - k * 0.13
            p = rows[k][int(t) % 72]
            q = rows[k][(int(t) + 1) % 72]
            path.append(p.lerp(q, t % 1.0))
        path[0] += radial(a) * 1.43
        foot = radial(a) * rng.uniform(7.91, 8.68) - UP * 1.23
        path.insert(0, foot.lerp(path[0], 0.69) + UP * 0.14)
        path.insert(0, foot)
        timber(s, path, [0.24, 0.58, 1.03, 0.96] + [0.81 - i*0.038 for i in range(19)],
               "stripe" if j % 4 else "copper", 9)
        for sign in SIDES:
            toe = foot + radial(a + sign * 1.24) * rng.uniform(1.11, 1.86)
            timber(s, [toe, toe.lerp(path[2], 0.67) + UP * 0.25, path[4]],
                   [0.13, 0.35, 0.49], "panel", 7)
    start = len(s.vertices)
    hall(s, 0, -5.92, -0.28, 3.16, 5.97, 5.28, roof="undercoat", frame="panel", lit=False)
    mark(s, start, "leaf")
    entry(s, (0, -8.87, 0.23), 3.04, 3.86, "copper")


def sea_deck(s, width, depth):
    colors(s, "447583", "cfbe94", "1b5559", "9c5e3d", light="bad8c6", ceramic="c4cac0")
    for sign in SIDES:
        x = sign * width * 0.34
        # Tapered semi-submerged floats sit below the deck on braced risers.
        s.shell((x, 0, -1.05), [(-depth * 0.55, 0.69, 1.21, 0.23),
                                (-depth * 0.49, 1.89, 1.67, 0.08),
                                (-depth * 0.37, 2.24, 1.84, 0),
                                (depth * 0.39, 2.23, 1.84, 0),
                                (depth * 0.48, 1.91, 1.82, 0.01),
                                (depth * 0.54, 1.09, 1.41, 0.17)],
                "frame", plated=False, power=0.56, sectors=18)
        for side in SIDES:
            y = side * depth * 0.31
            # Moored on piles. Through the deepest trough the collar can
            # emerge but each column still reaches below the moving water.
            turn(s, (x, y, 0), UP, [(-6.17, 1.196), (-3.14, 1.107),
                                     (-2.78, 1.203), (-2.32, 1.241)], "alloy", 12)
            sleeve(s, (x, y, 1.61), UP, 1.09, 4.38, "paint", 16)
            sleeve(s, (x, y, 0.58), UP, 1.26, 0.54, "copper", 16)
            sleeve(s, (x, y, 3.16), UP, 1.36, 0.74, "alloy", 16)
            for d in (X * -sign, Y * -side):
                beam(s, (x, y, 0.94), Vector((x, y, 3.68)) + d * 3.58, 0.49, 0.61, "steel")
        beam(s, (x, -depth * 0.47, 3.43), (x, depth * 0.47, 3.43), 0.94, 0.66, "frame")
        beam(s, (-width * 0.42, y, 3.42), (width * 0.42, y, 3.42), 1.03, 0.62, "alloy")
    plate(s, (0, 0, 4.17), (width, depth, 1.31), "paint")
    plate(s, (0, 0, 4.87), (width + 0.12, depth + 0.12, 0.26), "steel")
    for side in SIDES:
        x = side * (width/2 - 0.38)
        for z in (5.63, 6.19):
            tube(s, [(x, -depth * 0.44, z), (x, depth * 0.44, z)], 0.068, "stripe", 7)
        for i in range(7):
            y = (i/6 - 0.5) * depth * 0.88
            beam(s, (x, y, 4.88), (x, y, 6.21), 0.10, 0.14, "frame", bevel=0)
            plate(s, (x + side * 0.38, y, 4.13), (0.19, 0.54, 0.61), "seal")


def wave_station(s):
    sea_deck(s, 18, 20)
    hall(s, 0, 3.03, 4.99, 5.41, 9.34, 4.38)
    plate(s, (0, -7.78, 5.28), (16.4, 1.4, 0.82), "frame")
    for i in range(4):
        x = (i - 1.5) * 4.07
        # Hydraulic reaction pivots are coaxial with the tangent of each arm.
        hub = Vector((x, -7.77, 6.08))
        for sign in SIDES:
            plate(s, hub + Vector((sign * 0.73, 0, -0.21)), (0.41, 1.29, 1.41), "alloy")
            sleeve(s, hub + X * sign * 0.82, X, 0.74, 0.56, "steel")
            sleeve(s, hub + X * sign * 1.09, X, 0.44, 0.12, "seal")
        sleeve(s, hub, X, 0.59, 1.51, "copper", 20)
        toe = Vector((x, -13.86 + 0.19 * sin(i*4.2), 0.46))
        knee = hub + Vector((0, -3.36, -0.29))
        beam(s, hub, knee, 0.74, 0.83, "stripe")
        beam(s, knee + Y * 0.24 + UP * 0.17, toe, 0.79, 0.75, "stripe", taper=0.75)
        sleeve(s, knee, X, 0.55, 0.96, "frame", 14)
        sleeve(s, toe, X, 0.54, 1.61, "frame", 14)
        sleeve(s, toe - UP * 0.22, UP, 1.06, 0.54, "alloy", 20)
        s.shell(toe - UP * 1.35, [(-3.15, 0.44, 0.34, 0.39), (-2.33, 1.14, 0.74, 0.17),
                                 (-1.51, 1.41, 0.88, 0.01), (0.07, 1.55, 1.14, 0),
                                 (1.77, 1.42, 1.03, 0), (2.17, 1.31, 0.83, 0)], "copper",
                plated=False, power=0.56, sectors=20)
        for sign in SIDES:
            plate(s, toe + Y * sign * 1.04 - UP * 0.47, (2.57, 0.26, 0.61), "frame")
            beam(s, toe + Y * sign * 1.24 - UP * 0.35, toe, 0.44, 0.36, "steel")
        tube(s, [(x, -1.17, 5.54), (x, -4.72, 5.57), (x, -6.28, 6.11), hub], 0.22, "alloy", 9)


def lighthouse(s):
    sea_deck(s, 14, 15)
    s.palette.update(light="f8e0ad", copper="9f4938")
    start = len(s.vertices)
    lathe(s, [(4.81, 3.78), (5.62, 3.89), (8.01, 2.97), (19.64, 1.61), (20.86, 2.71)],
          "ceramic", 40)
    mark(s, start, "plaster")
    for z, r in [(9.29, 2.83), (14.38, 2.23), (18.76, 1.73)]:
        turn(s, (0, 0, z), UP, [(-0.62, r + 0.15), (0.62, r + 0.02)], "copper", 40)
    entry(s, (0, -3.26, 5.09), 1.57, 2.49, "frame")
    for i in range(4):
        z = 10.94 + 2.38 * i
        d = radial(i * pi/2 + pi/4)
        r = 2.97 - (z - 8.01) * 0.117
        windows(s, d * r + UP * z, UP.cross(d), 0.67, 1, 0.88, occupied=0.0)
    # Buttresses spread the lamp house load into the gallery.
    sleeve(s, (0, 0, 21.03), UP, 3.33, 0.61, "frame", 32)
    sleeve(s, (0, 0, 21.52), UP, 2.12, 0.76, "ceramic", 32)
    for i in range(12):
        d = radial(tau * i/12)
        beam(s, d * 1.67 + UP * 18.99, d * 3.02 + UP * 20.94, 0.24, 0.27, "frame")
        beam(s, d * 3.14 + UP * 21.21, d * 3.14 + UP * 22.56, 0.10, 0.12, "frame", bevel=0)
        beam(s, d * 1.94 + UP * 21.71, d * 1.94 + UP * 25.31, 0.14, 0.16, "frame")
    for z in (21.94, 22.52):
        rim(s, (0, 0, z), UP, 3.21, 0.13, 0.10, "steel", 24)
    for z in (21.97, 25.11):
        sleeve(s, (0, 0, z), UP, 2.18, 0.46, "alloy", 24)
    # The beam in offshore_platform.gd originates at this lens center.
    sleeve(s, (0, 0, 23.53), UP, 0.87, 3.49, "steel", 24)
    sleeve(s, (0, 0, 23.53), UP, 1.21, 1.96, "light", 32)
    for z in (22.61, 23.03, 24.03, 24.45):
        rim(s, (0, 0, z), UP, 1.29, 0.26, 0.078, "stripe", 32)
    lathe(s, [(25.24, 2.46), (25.51, 2.81), (27.46, 0.64), (27.54, 0.18)], "frame", 24)
    sleeve(s, (0, 0, 27.88), UP, 0.16, 1.35, "copper", 12)


def nursery(s):
    sea_deck(s, 17.3, 19.5)
    hall(s, -4.23, 0.89, 5, 3.43, 12.11, 3.72)
    for y in (-4.39, 3.28):
        x = 3.56
        lathe(s, [(4.88, 3.03), (5.32, 3.17), (7.51, 3.17), (7.66, 3.04),
                  (7.66, 2.82), (5.27, 2.76)], "paint", 36, (x, y))
        rim(s, (x, y, 7.57), UP, 3.31, 0.58, 0.32, "ceramic", 36)
        rim(s, (x, y, 5.38), UP, 3.29, 0.36, 0.38, "frame", 36)
        sleeve(s, (x, y, 6.97), UP, 2.89, 0.22, "glass", 32)
        for i in range(12):
            d = radial(i * tau/12)
            p = Vector((x, y, 0)) + d * 3.15
            beam(s, p + UP * 5.29, p + UP * 7.61, 0.16, 0.31, "steel", up=d, bevel=0)
        tube(s, [(-1.37, y, 5.88), (-0.21, y, 5.88), (-0.21, y, 9.29),
                 (x, y, 9.29), (x, y, 7.03)], 0.24, "copper", 12)
        sleeve(s, (x, y, 7.68), UP, 0.39, 0.56, "alloy", 14)
        for sign in SIDES:
            p = Vector((-0.21, y + sign * 0.67, 4.95))
            q = Vector((-0.21, y + sign * 0.29, 8.59))
            beam(s, p, q, 0.18, 0.18, "frame")
            beam(s, q - UP, Vector((1.36, y + sign * 0.21, 9.31)), 0.13, 0.17, "frame")
        sleeve(s, (-0.21, y, 8.59), UP, 0.39, 0.28, "steel")
        sleeve(s, (1.36, y, 9.29), X, 0.34, 0.28, "steel")
