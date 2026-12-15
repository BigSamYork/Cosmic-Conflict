"""Ground vegetation. Each plant is one opaque mesh with tip flexibility in UV.y.

Blender +Z is up. The frame swatch identifies load-bearing wood for Godot.
The three fleshy obstacle species use paint on their solid bodies instead.
"""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

UP = Vector((0, 0, 1))
SPIRAL = pi * (3 - 5**0.5)


def radial(a):
    return Vector((cos(a), sin(a), 0))


def pigments(s, leaf, young, blossom, wood, ochre, rib):
    s.palette.update(paint=leaf, stripe=young, ceramic=blossom, frame=wood, copper=ochre, steel=rib)
    s.pose_coordinates = {}
    return Random(s.name)


def shoot(s, points, widths, finish="frame", sides=8, flute=0.0, *, flex=None):
    """Transport a slightly fluted section along a bent trunk without twisting it."""
    points = [Vector(p) for p in points]
    if finish == "frame" and len(points) >= 3 and widths[0] > 0.14:
        # Interpolate through the fork stations rather than chamfering the
        # elbows. Child branches still intersect the same woody core.
        smooth = []
        taper = []
        for i, p in enumerate(points[:-1]):
            end = points[i + 1]
            m0 = (end - points[max(0, i - 1)]).normalized() * (end - p).length
            m1 = (points[min(len(points) - 1, i + 2)] - p).normalized() * (end - p).length
            for t in (0.0, 1/3, 2/3):
                k = t * t * (3 - 2 * t)
                smooth.append(p.lerp(end, k) + m0 * (t * (1 - t)**2) - m1 * (t*t * (1 - t)))
                taper.append(widths[i] * (1 - t) + widths[i + 1] * t)
        points, widths = smooth + [points[-1]], taper + [widths[-1]]
    rows = []
    for i, (p, r) in enumerate(zip(points, widths)):
        axis = (points[min(i + 1, len(points) - 1)] - points[max(0, i - 1)]).normalized()
        if not i:
            u = axis.orthogonal().normalized()
        else:
            u = (u - axis * u.dot(axis)).normalized()
        v = axis.cross(u)
        row = []
        for j in range(sides):
            a = j * tau / sides
            radius = r * (1 + flute * (0.71 * cos(5 * a + i * 0.22) + 0.29 * sin(3 * a)))
            row.append(p + (u * cos(a) + v * sin(a)) * radius)
        rows.append(row)
    start = len(s.vertices)
    s.rows(rows, finish)
    if flex is None:
        s.pose_coordinates.update(dict.fromkeys(range(start, len(s.vertices)), 0.0))
    else:
        # Blade ribs must flex with the blade or their tips peel away in gusts.
        for i, amount in enumerate(flex):
            row = start + i * sides
            s.pose_coordinates.update(dict.fromkeys(range(row, row + sides), amount))
    return points[-1]


def blade(s, at, a, reach, rise, width, arch=0.0, finish="paint", *,
          twist=0.0, fold=0.25, thick=0.0, steps=5, spread=1.0, roll=0.0, flex=1.0):
    """Grow a blade along a curved midrib with two sides folded toward the light."""
    at = Vector(at)
    pts = []
    for i in range(steps + 1):
        t = i / steps
        r = reach * t * (0.70 + 0.30 * t)
        pts.append(at + radial(a + twist * t) * r + UP * (rise * t + arch * sin(t * pi)))
    rows = []
    start = len(s.vertices)
    for i, p in enumerate(pts):
        t = i / steps
        wing = radial(a + twist * t + pi / 2)
        tangent = (pts[min(i + 1, steps)] - pts[max(i - 1, 0)]).normalized()
        n = tangent.cross(wing).normalized()
        u = n.cross(tangent)
        side = u * cos(roll * t) + n * sin(roll * t)
        n = tangent.cross(side)
        w = width * (0.018 + 0.16 * (1 - t) + 0.89 * sin(pi * t**spread)**0.82)
        if thick:
            # The rounded underside encloses the fleshy, water-storing core.
            row = [p - side * w, p - n * w * fold, p + side * w,
                   p + side * w * 0.60 - n * w * (thick * 0.76 + fold),
                   p - n * w * (thick + fold),
                   p - side * w * 0.60 - n * w * (thick * 0.76 + fold)]
        else:
            row = [p - side * w, p - n * w * fold, p + side * w]
        rows.append(row)
        for j in range(len(row)):
            s.pose_coordinates[start + i * len(row) + j] = flex * t
    s.rows(rows, finish, closed=bool(thick), caps=bool(thick), reverse=True)
    return pts


def floret(s, at, a, size, finish="ceramic", count=7, closed=0.5):
    """Overlapping petals and a single recessed receptacle."""
    at = Vector(at)
    for j in range(count):
        blade(s, at, a + tau * j / count, size * (0.95 - 0.50 * closed),
              size * (closed + 0.08 * sin(j * 3.3)), size * 0.31, -size * 0.07,
              finish, twist=0.12, fold=0.37, steps=4, spread=1.25)
    s.pod(at + UP * size * closed * 0.32, (size * 0.31, size * 0.31, size * closed * 0.50), "copper", 4, 8)


def root_buttresses(s, at, radius, height, count, rng):
    at = Vector(at)
    for j in range(count):
        a = tau * j / count + rng.uniform(-0.22, 0.22)
        end = at + radial(a) * radius * rng.uniform(0.74, 1.24)
        shoot(s, [end - UP * 0.59, at.lerp(end, 0.68) + UP * 0.17,
                  at.lerp(end, 0.24) + UP * height * 0.38, at + UP * height],
              [0.07 * radius, 0.13 * radius, 0.16 * radius, 0.07 * radius], sides=7)


def aloe(s):
    rng = pigments(s, "54725d", "7a865f", "c05a32", "6f4937", "ac7243", "9eab7a")
    for k, (x, y, r) in enumerate([(0, 0, 1), (-2.1, 1.3, 0.55), (2.1, -1.5, 0.43)]):
        for j in range(24):
            t = j / 24
            a = j * SPIRAL + k * 0.64 + rng.uniform(-0.12, 0.12)
            length = r * rng.uniform(0.92, 1.08)
            at = Vector((x, y, -0.36 + 0.65 * r * t)) + radial(a) * (1 - t) * r * 0.36
            blade(s, at, a, (4.1 - 3.5 * t) * length, (0.86 + 4.85 * t) * length,
                  (0.76 - 0.40 * t) * length, (1.04 - 0.61 * t) * length,
                  "stripe" if j % 5 == 0 else "paint", fold=0.22, thick=0.67,
                  steps=8, twist=rng.uniform(-0.31, 0.17), spread=0.61, flex=0.38)
    stem = [Vector(v) for v in [(0, 0, -0.52), (0.14, 0, 3.1), (0.32, 0.08, 5.65), (0.84, -0.1, 8.12)]]
    shoot(s, stem, [0.22, 0.15, 0.11, 0.042], "stripe")
    for i in range(29):
        t = i / 29
        root = stem[-2].lerp(stem[-1], t)
        a = i * SPIRAL
        knee = root + radial(a) * (0.39 - 0.21 * t) + UP * 0.10
        tip = knee + radial(a) * (0.18 - 0.13 * t) + UP * (0.78 * t - 0.42)
        shoot(s, [root, knee, knee.lerp(tip, 0.4), tip], [0.033, 0.074, 0.105, 0.048],
              "ceramic" if t < 0.80 else "copper", 7)


def emberbell(s):
    rng = pigments(s, "526543", "83915e", "b6442c", "663e2e", "cd803c", "914534")
    for i in range(9):
        a = i * SPIRAL
        h = rng.uniform(4.15, 7.35)
        apex = radial(a) * (1.12 + i * 0.26) + UP * h
        tip = apex + radial(a) * 0.77 - UP * 0.54
        pts = [radial(a) * 0.45 - UP * 0.54, apex * 0.4, apex * 0.81,
               apex, apex + radial(a) * 0.54 - UP * 0.10, tip]
        shoot(s, pts, [0.15, 0.12, 0.083, 0.073, 0.066, 0.061], "frame")
        for j in range(5):
            blade(s, pts[0].lerp(pts[1], 0.40 + j * 0.15), a + j * 2.25,
                  1.42, 0.55 + 0.07 * j, 0.31, 0.38, twist=0.5, roll=-0.55)
        r = rng.uniform(0.76, 1.13)
        for j in range(7):
            angle = a + tau * j / 7
            blade(s, tip, angle, 0.71 * r, -1.32 * r, 0.33 * r, -0.13 * r,
                  "ceramic" if j % 3 else "steel", fold=0.54, twist=0.17, steps=7, spread=1.75)
            blade(s, tip, angle, 0.36 * r, -0.40 * r, 0.095 * r, 0.05, "stripe", steps=3)
        for j in range(3):
            end = tip + radial(a + j * 2.1) * 0.17 - UP * (r * (1.22 + j * 0.11))
            shoot(s, [tip, end], [0.045, 0.014], "copper", 5)
            s.pod(end, (0.064, 0.064, 0.135), "copper", 4, 6)


def ash_fan(s):
    rng = pigments(s, "72423b", "8c5241", "a67551", "513a32", "8e613e", "b08c63")
    for k, (x, y, h) in enumerate([(0, 0, 6.6), (-1.9, 0.46, 4.7), (1.7, 0.74, 4.9)]):
        root = Vector((x, y, 0))
        fork = root + Vector((0.18, -0.25, 0.48 * h))
        shoot(s, [root - UP * 0.75, root + Vector((-0.33, 0, h * 0.31)), fork],
              [0.47, 0.29, 0.16], flute=0.17)
        for j in range(14):
            lean = (j - 6.5) * 0.16 + rng.uniform(-0.05, 0.05)
            a = 0.52 * k + (pi if lean < 0 else 0) + rng.uniform(-0.17, 0.19)
            size = h * rng.uniform(0.45, 0.67)
            seam = radial(a) * (size * abs(sin(lean))) + UP * (size * cos(lean))
            arc = radial(a + pi / 2) * rng.uniform(-0.29, 0.31)
            points = [fork + seam * t + arc * sin(pi * t) for t in [0, 0.37, 0.66, 0.86, 1]]
            shoot(s, points, [0.090, 0.069, 0.051, 0.031, 0.012], "copper", 5)
            for b in range(1, 5):
                at = points[b - 1].lerp(points[b], 0.63)
                for side in [-1, 1]:
                    blade(s, at, a + side * 0.75, 0.37, 0.64 - b * 0.053, 0.13, 0.07,
                          "stripe" if (j + b) % 4 == 0 else "paint", steps=3, roll=side * 0.52)


def rime_spruce(s):
    rng = pigments(s, "355d54", "5f806f", "a9c5c1", "584b3f", "776453", "8eada9")
    spine = [Vector((0.14 * sin(t * 5), 0.13 * t, -1.15 + 15.7 * t)) for t in (0, 0.28, 0.61, 0.84, 1)]
    shoot(s, spine, [0.71, 0.48, 0.29, 0.16, 0.047], flute=0.19)
    root_buttresses(s, (0, 0, 0), 1.65, 1.2, 6, rng)
    # Alternate downturned boughs and snowy secondary shoots break the cone.
    for i in range(51):
        t = i / 51
        a = i * SPIRAL + rng.uniform(-0.13, 0.13)
        reach = (4.1 - 3.68 * t) * rng.uniform(0.83, 1.11)
        z = 2.05 + t * 11.95
        point = Vector((0.14 * sin(5 * z / 14.55), 0.13 * z / 14.55, z))
        line = [point + radial(a) * reach * f + UP * (0.52 * f - reach * f * (1.1 - 0.78 * f))
                for f in (0.0, 0.38, 0.72, 1.0)]
        shoot(s, line, [0.125, 0.083, 0.048, 0.013], "frame", 6)
        for k in range(5):
            j = k // 2
            at = line[j].lerp(line[j + 1], 0.63 if k % 2 == 0 else 0.98)
            length = (0.34 + reach * 0.22) * (1 - 0.055 * k)
            for sign in (-1, 1):
                d = a + sign * (0.85 - 0.077 * k)
                rise = rng.uniform(-0.38, 0.24)
                blade(s, at, d, length, rise, 0.138, 0.06,
                      "stripe" if rng.random() < 0.32 else "paint", steps=3, fold=0.49)
                # A pale cap follows one side of the bough, with exposed tips.
                if rng.random() < 0.51:
                    blade(s, at, d, length * 0.81, rise * 0.75 + 0.092, 0.116,
                          0.075, "ceramic", steps=3, fold=0.18)
                blade(s, at, d + sign * 0.33, length * 0.81, rise - 0.14, 0.066,
                      0.04, "paint", steps=2)


def frost_cushion(s):
    rng = pigments(s, "4e7973", "769781", "b5cfcd", "575e54", "84998a", "9cb9aa")
    for i in range(17):
        a = i * SPIRAL
        dist = 0.72 * i**0.5
        center = radial(a) * dist
        center += radial(a + 1.14) * (0.31 * sin(i * 0.63))
        height = rng.uniform(0.86, 1.16) * (2.15 - dist * 0.37)
        rows = []
        for level, radius in [(-0.92, 0.48), (-0.25, 0.90), (0.22, 1.01), (0.68, 0.83),
                              (0.85, 0.69), (0.97, 0.42), (1.0, 0.04)]:
            row = []
            for j in range(24):
                u = j * tau / 24
                rib = 0.98 + 0.117 * cos(u * 6 + a + level * 0.64) + 0.11 * sin(u * 3 + i)
                row.append(center + radial(u) * radius * rib + UP * height * level + radial(a) * level * 0.26)
            rows.append(row)
        s.rows(rows, "paint")
        bud = rows[-1][0] - UP * 0.095
        for j in range(7):
            blade(s, bud, a + j * SPIRAL, rng.uniform(0.3, 0.68), 0.20 + 0.06 * j, 0.15,
                  0.09, "stripe", thick=0.40, steps=3)
        for j in range(3):
            tip = bud + radial(a + j * 2.1) * 0.18 + UP * rng.uniform(0.42, 0.80)
            shoot(s, [bud, tip], [0.05, 0.025], "stripe", 5)
            s.pod(tip, (0.092, 0.094, 0.165), "ceramic", 5, 7)


def willow(s):
    rng = pigments(s, "547467", "89a891", "b8c9b4", "665a4d", "79695c", "97b2a6")
    fork = Vector((-0.63, -0.1, 4.9))
    shoot(s, [(0, 0, -1.4), (-0.8, 0.16, 3.1), fork, (0.44, 0, 7.35)],
          [0.87, 0.53, 0.39, 0.21], sides=12, flute=0.21)
    root_buttresses(s, (0, 0, 0), 2.15, 1.76, 7, rng)
    for i in range(11):
        a = i * SPIRAL
        reach = rng.uniform(2.92, 4.64)
        height = rng.uniform(6.2, 8.9)
        knee = radial(a - 0.23) * reach * 0.52 + UP * height
        tip = radial(a) * reach + UP * (height - 0.46)
        shoot(s, [fork, fork.lerp(knee, 0.74) + UP * 0.13, knee, tip],
              [0.32, 0.20, 0.14, 0.061], sides=8, flute=0.15)
        for j in range(5):
            side = (-1, 1)[j % 2]
            angle = a + side * rng.uniform(0.62, 1.41)
            start = knee.lerp(tip, 0.12 + j * 0.21)
            top = start + radial(angle) * rng.uniform(0.55, 1.24) + UP * 0.09
            drop = rng.uniform(2.4, min(5.42, top.z - 0.63))
            twig = [start, start.lerp(top, 0.62) + UP * 0.12, top,
                    top + radial(angle) * 0.24 - UP * 0.17, top + radial(angle) * 0.32 - UP * 0.54,
                    top + radial(angle) * 0.37 - UP * (drop * 0.6), top + Vector((0.6, 0.18, -drop))]
            shoot(s, twig, [0.068, 0.061, 0.053, 0.046, 0.039, 0.029, 0.011], "stripe", 5)
            for k in range(13):
                f = 1 + 1.5 * k if k < 2 else 3 + (k - 2) * 2.97 / 11
                base = twig[int(f)].lerp(twig[int(f) + 1], f % 1.0)
                blade(s, base, a + k * SPIRAL, rng.uniform(0.19, 0.41),
                      rng.uniform(-0.96, -0.57), 0.088, 0.07,
                      "stripe" if k % 3 == 0 else "paint", steps=3, roll=0.6)


def ginkgo(s):
    rng = pigments(s, "ac8039", "d5a449", "918647", "584736", "946439", "baa35c")
    spine = [Vector(p) for p in [(0, 0, -1.1), (0.24, 0, 4.3), (0.32, -0.35, 6.8),
                                  (-0.43, 0.12, 8.0), (-0.81, 0.21, 10.2)]]
    shoot(s, spine, [0.73, 0.47, 0.28, 0.22, 0.086], sides=12, flute=0.14)
    root_buttresses(s, (0, 0, 0), 1.68, 1.54, 7, rng)
    for j in range(19):
        a = j * SPIRAL
        level = 0.90 + 2.94 * j / 19
        root = spine[int(level)].lerp(spine[int(level) + 1], level % 1)
        reach = rng.uniform(0.93, 1.14) * (4.32 - j**2 * 0.009)
        knee = root + radial(a) * reach * 0.54 + UP * rng.uniform(0.53, 1.21)
        end = root + radial(a + 0.12) * reach + UP * rng.uniform(1.34, 2.11)
        shoot(s, [root, knee, end], [0.23, 0.135, 0.055], sides=8)
        for k in range(5):
            start = knee.lerp(end, k / 5)
            arm = a + (-1 if k % 2 else 1) * rng.uniform(0.52, 1.54)
            tip = start + radial(arm) * rng.uniform(0.58, 1.38) + UP * rng.uniform(0.19, 0.78)
            shoot(s, [start, tip], [0.072, 0.026], sides=5)
            for m in range(6):
                origin = start.lerp(tip, 0.35 + m * 0.13)
                theta = arm + m * SPIRAL
                scale = rng.uniform(0.32, 0.57)
                petiole = origin + radial(theta) * scale * 0.31 + UP * 0.016
                finish = rng.choice(["paint", "stripe", "ceramic"])
                # Broad, lobed distal edge with a notch down to the fan midline.
                outer = [origin]
                for q in range(9):
                    phase = theta + (q - 4) * 0.25
                    r = scale * (0.60 if q == 4 else 0.93 + rng.uniform(-0.09, 0.09))
                    outer.append(petiole + radial(phase) * r + UP * (0.14 + 0.036 * cos(phase * 5)))
                offset = len(s.vertices)
                s.vertices.extend(outer)
                s.vertices.append(petiole)
                for q in range(10):
                    s.face([offset + 10, offset + q, offset + (q + 1) % 10], finish)
                    s.pose_coordinates[offset + q] = 0.82 if q else 0.0


def wisteria(s):
    rng = pigments(s, "42604b", "7e965c", "9578ab", "5c4334", "995f74", "b69bbc")
    for side in (-1, 1):
        base = Vector((side * 2.47, 0, 0))
        root_buttresses(s, base, 1.62, 1.1, 5, rng)
        for n in range(3):
            line = []
            for j in range(15):
                t = j / 14
                path = base + Vector((-side * 2.39 * t**3, sin(t * 5.32) * 0.27, -0.91 + 8.5 * t))
                line.append(path + radial(t * 12 + n * tau / 3) * (0.39 - 0.21 * t))
            shoot(s, line, [0.295 - 0.162 * j / 14 for j in range(15)], sides=7)
    for i in range(15):
        a = i * SPIRAL
        root = Vector((0, -0.27, 7.5))
        tip = Vector((4.67 * cos(a), 2.43 * sin(a), rng.uniform(6.72, 8.14)))
        knee = root.lerp(tip, 0.57) + UP * 0.44
        shoot(s, [root, knee, tip], [0.22, 0.16, 0.059], sides=7)
        for k in range(7):
            base = knee.lerp(tip, k / 6)
            theta = a + SPIRAL * k
            blade(s, base, theta, 1.25, 0.23, 0.24, 0.26, "paint", steps=4)
            blade(s, base, theta - 0.95, 0.95, 0.42, 0.29, 0.19, "stripe", steps=3)
            if k not in (2, 5):
                continue
            end = base + Vector((0.43, 0.12, rng.uniform(-3.45, -1.94)))
            shoot(s, [base, end], [0.071, 0.016], "stripe", 6)
            for j in range(20):
                t = j / 20
                rootlet = base.lerp(end, t)
                r = (1 - t * 0.79) * rng.uniform(0.38, 0.62)
                blade(s, rootlet, j * SPIRAL, r, -0.35, r * 0.46, 0.08,
                      "ceramic" if j % 4 else "steel", steps=3, fold=0.58, spread=1.22)


def cycad(s):
    rng = pigments(s, "3d6547", "819959", "718853", "665138", "856743", "a58e59")
    shoot(s, [(0, 0, -0.84), (0.18, 0, 0.96), (0.04, 0, 2.82), (0, 0, 3.49)],
          [0.98, 0.89, 0.82, 0.66], sides=15, flute=0.13)
    for k in range(9):
        for j in range(10):
            a = (j + 0.48 * k) * tau / 10
            root = radial(a) * 0.71 + UP * (k * 0.35 - 0.29)
            blade(s, root, a, 0.49, 0.66, 0.34, 0.03, "copper" if j % 3 else "frame",
                  steps=3, thick=0.42, flex=0.0)
    for j in range(20):
        t = j / 20
        a = j * SPIRAL
        reach = 4.65 - t * 2.21
        drop = -1.46 + t * 4.4
        line = [radial(a + 0.26 * f) * reach * f + UP * (3.24 + 1.69 * sin(pi * f) + drop * f)
                for f in [k / 10 for k in range(11)]]
        shoot(s, line, [0.112 - 0.091 * k / 10 for k in range(11)], "stripe", 6)
        for k in range(12):
            f = 1.37 + k * 0.76
            base = line[int(f)].lerp(line[int(f) + 1], f % 1)
            length = (1.07 - 0.70 * (f / 10)**2) * rng.uniform(0.87, 1.03)
            for side in [-1, 1]:
                blade(s, base, a + side * 1.08 + 0.26 * f / 10, length, (0.23 - 0.35 * f / 10) * length,
                      0.095, 0.14, "stripe" if t > 0.82 else "paint", steps=3, roll=side * 0.36)


def pitchers(s):
    rng = pigments(s, "557043", "799452", "954638", "514332", "ac6545", "8c8b4e")
    # The hollow chamber is a continuous surface. Its rolled throat tips
    # outward and lower on the front edge, just below the hinged lid.
    for i in range(7):
        a = i * SPIRAL
        width = rng.uniform(0.77, 1.04)
        h = 8.34 if i == 0 else rng.uniform(3.91, 7.61)
        root = radial(a) * 0.77 * i**0.5
        lean = radial(a) * (0.39 + i * 0.21)
        rows = []
        for f, r in [(-0.17, 0.51), (0.12, 0.92), (0.29, 1.10), (0.47, 1.02),
                     (0.72, 0.73), (0.89, 0.82), (0.97, 1.01), (1.0, 1.16),
                     (1.025, 1.13), (1.04, 0.99), (1.0, 0.90), (0.91, 0.68),
                     (0.73, 0.53), (0.65, 0.09)]:
            row = []
            for j in range(28):
                phi = tau * j / 28
                tilt = -cos(phi - a) * width * max(0.0, f)**4 * 0.38
                radius = r * width * (1 + 0.022 * sin(7 * phi + 2 * f))
                row.append(root + lean * (f * abs(f)**0.65) + radial(phi) * radius + UP * (h * f + tilt))
            rows.append(row)
        start = len(s.vertices)
        face = len(s.faces)
        s.rows(rows, "paint")
        for j in range(28 * 6, 28 * 13):
            s.finishes[face + j] = "ceramic" if j < 28 * 10 else "seam"
        s.finishes[-1] = "seam"
        s.pose_coordinates.update(dict.fromkeys(range(start, len(s.vertices)), 0.0))
        for j in (0, 7, 14, 21):
            shoot(s, [row[j] for row in rows[:8]], [0.067 - k * 0.006 for k in range(8)], "steel", 5)
        back = round((a + pi) * 28 / tau) % 28
        hinge = rows[8][back]
        blade(s, hinge, a, 1.72 * width, 0.73, 0.94 * width, 0.31, "stripe",
              thick=0.12, twist=0.13, steps=8, fold=0.14)
        for k in range(4):
            blade(s, root, a + k * 1.42, 1.82, 0.64, 0.36, 0.5, "stripe", twist=0.23)


def shield_fern(s):
    rng = pigments(s, "3a704d", "5b8948", "718e57", "5c503b", "756139", "97a66c")
    for i in range(15):
        a = i * SPIRAL
        t = i / 15
        h = 2.1 + 4.6 * t + rng.uniform(-0.31, 0.34)
        reach = 3.04 - 1.42 * t
        base = radial(a) * 0.29 - UP * 0.77
        tip = radial(a) * reach + UP * h
        shoot(s, [base, radial(a) * reach * 0.57 + UP * h * 0.32, tip],
              [0.18, 0.13, 0.067], sides=8)
        # A cupped lamina grows from the petiole. The finer lateral veins
        # follow the same points as the main surface, including its sag.
        rows = []
        vein = []
        span = 3.17 * (1.0 - 0.26 * t)
        curl = rng.uniform(-0.36, 0.32)
        for k in range(15):
            f = k / 14
            theta = a + curl * f
            mid = tip + radial(theta) * span * f + UP * (0.61 * sin(f * pi) - f * (1.61 - t))
            wing = radial(theta + pi / 2)
            w = span * (0.03 + 0.43 * sin(f * pi)**0.55)
            row = []
            for q in (-1, -0.5, 0, 0.5, 1):
                lobes = (1.0 - 0.11 * (k % 2) * abs(q))
                row.append(mid + wing * w * q * lobes + UP * w * (0.22 * q * q + 0.029 * sin(k * 2.1 + q)))
            rows.append(row)
            vein.append(row[2])
        start = len(s.vertices)
        s.rows(rows, "paint" if i % 5 else "ceramic", closed=False, caps=False, reverse=True)
        for k in range(15):
            for q in range(5):
                s.pose_coordinates[start + k * 5 + q] = k / 14
        shoot(s, vein, [0.071 - 0.0042 * k for k in range(15)], "steel", 5,
              flex=[k / 14 for k in range(15)])
        for k in range(2, 13, 2):
            for side in (-1, 1):
                shoot(s, [vein[k], rows[k + 1][2 + side], rows[k + 2][2 + side * 2]],
                      [0.032, 0.017, 0.004], "stripe", 4, flex=[(k + q) / 14 for q in range(3)])


def mangrove(s):
    rng = pigments(s, "365d40", "718e44", "8a6a44", "655041", "886c48", "697d41")
    trunk = [Vector(p) for p in [(0, 0, 2.41), (0.43, 0, 5.2), (0.21, -0.15, 7.12), (-0.64, 0.18, 9.76)]]
    shoot(s, trunk, [1.06, 0.96, 0.65, 0.22], sides=14, flute=0.24)
    for i in range(10):
        a = i * SPIRAL
        r = rng.uniform(3.2, 5.96)
        knee = radial(a) * 0.74 * r + UP * rng.uniform(1.24, 3.08)
        foot = radial(a - 0.12) * r - UP * 0.89
        root = trunk[0].lerp(trunk[1], rng.uniform(0.35, 1.0))
        shoot(s, [foot, foot.lerp(knee, 0.63), knee, knee.lerp(root, 0.53) + UP * 0.53, root],
              [0.24, 0.21, 0.28, 0.41, 0.60], sides=9, flute=0.24)
        shoot(s, [knee, knee + radial(a + 1) * 0.64 - UP * 0.45,
                  radial(a + 0.49) * r - UP * 0.67], [0.21, 0.14, 0.081], sides=6)
    for i in range(13):
        a = i * SPIRAL
        root = trunk[1].lerp(trunk[2], rng.random()) if i < 9 else trunk[3]
        tip = radial(a) * (4.37 if i < 9 else 2.15) + UP * rng.uniform(8.31, 11.13)
        knee = root.lerp(tip, 0.56) + radial(a + 1.35) * 0.38
        shoot(s, [root, knee, tip], [0.35, 0.21, 0.09], sides=8, flute=0.15)
        for j in range(6):
            start = knee.lerp(tip, j / 6)
            end = start + radial(a + j * SPIRAL) * rng.uniform(0.83, 1.76) + UP * rng.uniform(0.19, 0.88)
            shoot(s, [start, end], [0.091, 0.033], sides=5)
            for k in range(8):
                origin = start.lerp(end, 0.26 + 0.105 * k)
                blade(s, origin, a + k * SPIRAL, rng.uniform(0.43, 0.93),
                      rng.uniform(-0.34, 0.47), 0.21, 0.17, "stripe" if k % 4 == 1 else "paint",
                      twist=0.2, steps=3, spread=1.14, roll=0.5)
        if i % 3 == 0:
            shoot(s, [tip, tip + Vector((0.29, 0.21, -1.31)), tip + Vector((0.5, 0.11, -3.5))],
                  [0.071, 0.041, 0.019], "copper", 5)


def kelp(s):
    rng = pigments(s, "325741", "687d3e", "877432", "4b482a", "80642c", "6d8238")
    root = Vector((0, 0, -1.45))
    root_buttresses(s, root, 1.68, 0.78, 7, rng)
    for i in range(16):
        a = i * SPIRAL
        anchor = root + UP * 0.36
        knee = radial(a) * rng.uniform(1.13, 2.35) - UP * rng.uniform(0.11, 0.46)
        end = knee + radial(a + 1) * 0.28 + UP * rng.uniform(0.34, 0.75)
        shoot(s, [anchor, knee, end], [0.12, 0.077, 0.058], "frame", 6)
        h = rng.uniform(2.48, 6.81)
        reach = rng.uniform(1.03, 2.26)
        phase = rng.uniform(-pi, pi)
        rows = []
        for j in range(16):
            t = j / 15
            angle = a + 1.35 * t + 0.31 * sin(t * tau + phase)
            center = end + radial(angle) * t * reach + UP * h * (t + 0.24 * sin(t * pi))
            center.x += 0.94 * t + 0.42 * (sin(1.4 * tau * t + phase) - sin(phase))
            wing = radial(angle + pi * 0.5)
            width = (0.086 + (0.33 + 0.08 * sin(5.8 * tau * t + i)) * sin(pi * t)**0.64)
            rows.append([center + wing * width * q + radial(angle) * width * (0.31 * q*q + 0.16 * sin(2.6*j+q))
                         for q in (-1, -0.5, 0, 0.5, 1)])
        start = len(s.vertices)
        s.rows(rows, "ceramic" if i % 4 == 0 else "paint", closed=False, caps=False, reverse=True)
        for j in range(16):
            for q in range(5):
                s.pose_coordinates[start + j * 5 + q] = j / 15
        shoot(s, [row[2] for row in rows], [0.063 - 0.0034 * j for j in range(16)], "stripe", 5,
              flex=[j / 15 for j in range(16)])


def bladderwrack(s):
    rng = pigments(s, "4c612c", "7d8c38", "90813d", "4b4e2e", "85682f", "8e9d57")
    for i in range(10):
        a = i * SPIRAL
        root = Vector((0, 0, -1.47))
        start = radial(a) * rng.uniform(1.8, 2.77) + UP * rng.uniform(0.06, 1.09)
        shoot(s, [root, root.lerp(start, 0.54) + UP * 0.35, start], [0.23, 0.17, 0.11], sides=6)
        for side in (-1, 1):
            theta = a + side * 0.60
            points = blade(s, start, theta, rng.uniform(1.52, 2.33), rng.uniform(1.47, 2.38), 0.36, 0.29,
                           "paint", twist=0.31, fold=0.09, steps=7)
            for j in (2, 4, 6):
                for hand in (-1, 1):
                    offset = radial(theta + pi / 2) * 0.131 * hand
                    pos = points[j] + offset
                    axis = (points[j+1] - points[j-1]).normalized()
                    span = rng.uniform(0.13, 0.25)
                    shoot(s, [pos - axis * span, pos - axis * (span*0.37), pos + axis * (span*0.37), pos + axis * span],
                          [0.034, 0.116, 0.117, 0.038], "stripe", 7, flex=[j / 7] * 4)
                    if j > 3:
                        blade(s, pos, theta + hand * 0.94, 0.71, 0.54, 0.18,
                              0.13, "stripe" if j == 6 else "paint", steps=3, twist=0.3)


def lotus(s):
    rng = pigments(s, "3c6652", "62835a", "d0ae90", "435d40", "aa7742", "799060")
    for i, (x, y, r) in enumerate([(0, 0, 2.86), (-3.45, 0.68, 2.22),
                                   (2.77, 2.63, 2.18), (2.65, -2.3, 1.85)]):
        anchor = Vector((x, y, 0.20 + i * 0.069))
        stem = Vector((0.47, 0.28, -1.67))
        shoot(s, [stem, stem.lerp(anchor, 0.54), anchor], [0.13, 0.082, 0.064], sides=6)
        # A shallow, scalloped shield with a V-shaped radial notch.
        rows = []
        for j in range(7):
            t = 0.011 + j * 0.165
            row = []
            for q in range(44):
                a = i * 1.67 + tau * q / 44
                notch = 0.13 if q == 0 else 1.0
                edge = r * notch * t * (1.0 + 0.07 * sin(a * 5) + 0.032 * cos(a * 11))
                height = r * (0.16 * t**2 + 0.054 * cos(a * 6 + 5) * t**4)
                row.append(anchor + radial(a) * edge + UP * height)
            rows.append(row)
        s.rows(rows, "paint" if i % 2 == 0 else "stripe", caps=False, reverse=True)
        for j in range(1, 44, 4):
            shoot(s, [row[j] for row in rows], [0.034 - k * 0.004 for k in range(7)], "steel", 4)
        if i == 3:
            continue
        bud = anchor + radial(i) * 0.27 + UP * rng.uniform(0.71, 1.37)
        shoot(s, [anchor, bud], [0.107, 0.066], "stripe", 7)
        for j in range(18):
            t = j / 18
            blade(s, bud, j * SPIRAL, r * (0.48 - t * 0.39), r * (0.14 + t * 0.33),
                  r * (0.15 - t * 0.054), -0.08 * r, "ceramic", steps=6, fold=0.46,
                  spread=1.18, roll=0.14)
        floret(s, bud + UP * 0.035, i * SPIRAL, 0.38 * r, count=7, closed=1.07)


def barrel_bloom(s):
    rng = pigments(s, "677641", "86944b", "c76c45", "6b5132", "b98e54", "96875a")
    for j, (x, y, h) in enumerate([(0, 0, 5.6), (-2.6, 0.5, 3.7), (1.9, 1.5, 2.9)]):
        rows = []
        for k in range(17):
            t = k / 16
            row = []
            for i in range(72):
                a = tau * i / 72
                r = h * (0.02 + 0.35 * sin(pi * (0.08 + 0.91 * t))**0.61)
                r *= 0.92 + 0.08 * cos(12 * a)
                row.append(Vector((x + r * cos(a + 0.18*t), y + r * sin(a + 0.18*t), h*t - 0.55)))
            rows.append(row)
        s.rows(rows, "paint")
        for i in range(0, 72, 6):
            for k in range(3 + (i // 6) % 2, 16, 2):
                origin = rows[k][i]
                a = tau * i / 72 + 0.18 * k / 16
                for side in (-1, 1):
                    tip = origin + radial(a + side * 0.46) * h * rng.uniform(0.04, 0.069)
                    tip.z += side * 0.12 + k * 0.007
                    shoot(s, [origin - radial(a) * 0.027, tip], [0.035, 0.004], "steel", 4)
        bud = Vector((x, y, h - 0.61))
        for k in range(4):
            at = bud + radial(k * SPIRAL + 0.5) * (0.12 * h if k else 0)
            at.z -= 0.10 * k
            floret(s, at, j + k, h * rng.uniform(0.10, 0.17), count=8, closed=0.55 + 0.135 * k)


def yucca(s):
    rng = pigments(s, "667245", "95a164", "d4c8a1", "68563d", "856139", "9e985d")
    stems = [(0, 0, 4.2), (-2, 1, 2.44), (1.4, -2, 1.53)]
    for i, (x, y, h) in enumerate(stems):
        tip = Vector((x + 0.24, y, h))
        shoot(s, [(x, y, -0.72), (x - 0.12, y, 0.52 * h), tip], [0.57, 0.38, 0.30],
              sides=10, flute=0.18)
        if i:
            shoot(s, [(0, 0, -0.37), (x * 0.63, y * 0.58, -0.07), (x, y, 0.36)],
                  [0.25, 0.21, 0.16], sides=7)
        for k in range(38):
            t = k / 38
            angle = k * SPIRAL + i
            scale = rng.uniform(0.84, 1.17) * (0.70 if i else 1.0)
            base = tip - UP * max(0.12, 0.47 - t) + radial(angle) * 0.061
            blade(s, base, angle, (1.28 + 1.96 * sin(pi * t)) * scale, (6.45 * t - 2.48) * scale,
                  rng.uniform(0.14, 0.29) * scale, 0.48 * scale, "copper" if k < 9 else "paint",
                  twist=rng.uniform(-0.36, 0.24), fold=0.42, thick=0.19, steps=5, spread=0.54)
    stem = [Vector(p) for p in [(0.24, 0, 3.94), (0.5, 0, 6.95), (1.18, -0.2, 10.17)]]
    shoot(s, stem, [0.19, 0.13, 0.04], sides=8)
    for i in range(17):
        t = i / 17
        a = i * SPIRAL
        root = stem[1].lerp(stem[2], t)
        tip = root + radial(a) * (1.06 - t * 0.91) + UP * 0.37
        shoot(s, [root, tip], [0.073, 0.025], "stripe", 6)
        for k in range(4):
            at = root.lerp(tip, 0.38 + 0.20 * k)
            offset = radial(a + k * SPIRAL) * 0.058 - UP * 0.104
            s.pod(at + offset, (0.11, 0.12, 0.23), "ceramic" if i % 5 else "steel", 5, 7)


def acacia(s):
    rng = pigments(s, "657140", "8b9550", "a6a45b", "6a4830", "8d603a", "948044")
    root_buttresses(s, (0, 0, -0.1), 2.08, 1.27, 6, rng)
    top = Vector((-0.62, 0.25, 4.69))
    shoot(s, [(0, 0, -1.2), (0.28, -0.17, 1.15), (-0.86, 0.08, 3.76), top],
          [0.91, 0.72, 0.54, 0.49], sides=11, flute=0.25)
    for j in range(10):
        a = j * SPIRAL
        reach = rng.uniform(3.85, 5.35)
        end = radial(a) * reach + UP * (6.8 + 0.68 * sin(a) + rng.uniform(-0.35, 0.55))
        knee = top.lerp(end, 0.57) + radial(a - 0.86) * 0.61 - UP * 0.17
        shoot(s, [top - UP * 0.25, knee, end], [0.39, 0.26, 0.11], sides=8, flute=0.14)
        for k in range(8):
            root = knee.lerp(end, k / 8)
            b = a + k * SPIRAL
            tip = root + radial(b) * rng.uniform(0.92, 1.58) + UP * rng.uniform(0.35, 1.12)
            shoot(s, [root, tip], [0.13, 0.032], sides=6)
            for i in range(4):
                from_pt = root.lerp(tip, 0.38 + 0.2 * i)
                heading = a + (k + i) * SPIRAL
                tiplet = from_pt + radial(heading) * 1.1 + UP * 0.21
                shoot(s, [from_pt, tiplet], [0.036, 0.009], "stripe", 4)
                for n in range(5):
                    at = from_pt.lerp(tiplet, 0.14 + 0.21 * n)
                    direction = heading + (-0.86 if n % 2 else 0.86)
                    # Alternating pointed leaflets on each secondary blade.
                    wing = radial(direction + pi / 2)
                    length = 0.63 - 0.043 * n
                    mid = at + radial(direction) * length * 0.5 + UP * 0.10
                    start = len(s.vertices)
                    s.vertices.extend([at, mid - wing * 0.16, mid + UP * 0.055,
                                       mid + wing * 0.16, at + radial(direction) * length])
                    finish = rng.choice(["paint", "paint", "stripe", "ceramic"])
                    for face in ((0, 1, 2), (0, 2, 3), (1, 4, 2), (2, 4, 3)):
                        s.face([start + q for q in face], finish)
                    s.pose_coordinates[start + 4] = 1.0
