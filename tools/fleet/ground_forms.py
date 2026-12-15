"""Shared structural sections for the Blender ground galleries.

Axes and distances are in Blender space, with +Z up. The natural material
codes here are decoded in scenery_finish.gdshaderinc. UV.x is left intact so
that gameplay and the wreck generators can still classify each surface.
"""

from math import cos, sin, tau

from mathutils import Vector

UP = Vector((0, 0, 1))
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
NATURAL = {"basalt": 0.055, "sandstone": 0.115, "plaster": 0.15, "ice": 0.205, "ridge": 0.229,
           "bark": 0.28, "stipe": 0.331, "skin": 0.355, "membrane": 0.378, "leaf": 0.425}


def mark(s, start, material, end=None):
    """Apply a natural finish to the vertex range just built."""
    if not hasattr(s, "pose_coordinates"):
        s.pose_coordinates = {}
    if end is None:
        end = len(s.vertices)
    s.pose_coordinates.update(dict.fromkeys(range(start, end), NATURAL[material]))


def radial(a):
    return Vector((cos(a), sin(a), 0))


def axes(direction, up):
    normal = Vector(direction).normalized()
    if abs(normal.dot(up)) > 0.998:
        up = Y if abs(normal.y) < 0.98 else X
    lateral = up.cross(normal).normalized()
    return normal, lateral, normal.cross(lateral)


def beam(s, start, end, width, height, finish="frame", *, up=UP, bevel=0.18, taper=1.0):
    """A flat-sided cut section, with the height aligned to the supplied up."""
    first, last = Vector(start), Vector(end)
    _, u, v = axes(last - first, up)
    w, h = width * 0.5, height * 0.5
    d = min(w, h) * bevel
    if bevel:
        ring = [(w - d, h), (-w + d, h), (-w, h - d), (-w, -h + d),
                (-w + d, -h), (w - d, -h), (w, -h + d), (w, h - d)]
    else:
        ring = [(w, h), (-w, h), (-w, -h), (w, -h)]
    section = [u * x + v * y for x, y in ring]
    s.rows([[first + q for q in section], [last + q * taper for q in section]], finish, smooth=False)


def sweep(s, points, radii, finish="steel", sides=12, *, smooth=True):
    """Parallel transport avoids the seam flip on a bent or tapered run."""
    path = [Vector(p) for p in points]
    rows = []
    for i, (p, r) in enumerate(zip(path, radii, strict=True)):
        normal = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
        if i == 0:
            _, u, v = axes(normal, UP)
        else:
            u = (u - normal * u.dot(normal)).normalized()
            v = normal.cross(u).normalized()
        rows.append([p + (u * cos(tau * j / sides) + v * sin(tau * j / sides)) * r
                     for j in range(sides)])
    s.rows(rows, finish, smooth=smooth)


def tube(s, points, radius, finish="steel", sides=10, *, bend=None):
    """A constant bore pipe with fillets that stay within the endpoint limits."""
    points = [Vector(p) for p in points]
    rounded = [points[0]]
    fillet = radius * 2.45 if bend is None else bend
    for a, b, c in zip(points, points[1:], points[2:]):
        dx = min((b - a).length * 0.44, (c - b).length * 0.44, fillet)
        if dx <= 0.0:
            rounded.append(b)
            continue
        left = b + (a - b).normalized() * dx
        right = b + (c - b).normalized() * dx
        for k in range(5):
            t = k / 4
            rounded.append(left.lerp(b, t).lerp(b.lerp(right, t), t))
    rounded.append(points[-1])
    sweep(s, rounded, [radius] * len(rounded), finish, sides)


def turn(s, center, axis, profile, finish="steel", sides=24, *, caps=True, phase=0.0, smooth=True):
    """Revolve (axial station, radius) pairs around an arbitrary centerline."""
    center = Vector(center)
    n, u, v = axes(axis, Y if abs(Vector(axis).normalized().z) >= 0.998 else UP)
    ring = [u * cos(tau * i / sides + phase) + v * sin(tau * i / sides + phase) for i in range(sides)]
    s.rows([[center + n * step + p * r for p in ring] for step, r in profile], finish,
           caps=caps, smooth=smooth)


def sleeve(s, center, axis, radius, length, finish="steel", sides=16):
    """Stepped cylindrical contact face, used for hubs, feet and bearings."""
    h = length * 0.5
    lip = min(0.28 * h, radius * 0.11)
    turn(s, center, axis, [(-h, radius - lip), (-h + lip, radius),
                           (h - lip, radius), (h, radius - lip)], finish, sides)


def rim(s, center, axis, radius, thickness, length, finish="steel", sides=24):
    """An open ring with returned inner lip, measured to its outside radius."""
    r = radius - thickness
    h = length * 0.5
    turn(s, center, axis, [(-h, radius), (h, radius), (h, r), (-h, r), (-h, radius)],
         finish, sides, caps=False, smooth=False)


def arc(s, center, start, end, radius, thickness, height, finish="steel", steps=8, *, axis=UP):
    """One solid segment of a circular walkway, vessel or wheel."""
    n, u, v = axes(axis, Y if abs(Vector(axis).normalized().z) >= 0.998 else UP)
    z = n * (height * 0.5)
    base = Vector(center)
    rows = []
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        out = u * cos(a) + v * sin(a)
        inner, outer = base + out * (radius - thickness), base + out * radius
        rows.append([inner - z, inner + z, outer + z, outer - z])
    s.rows(rows, finish, smooth=False, reverse=end < start)


def track(s, x, bottom, length, height, width, *, stations=15, teeth=7, finish="rubber"):
    """Continuous return around each idler, with discrete transverse pads.

    The lower running surfaces finish exactly at bottom. Length includes
    the curved ends. The path is longitudinal (+Y), axles parallel to X.
    """
    r = height/2
    d = length/2 - r
    if d <= 0:
        raise ValueError("A tread needs space between its two idlers")

    def sample(k):
        k %= 2 * (stations + teeth)
        sign = 1 if k < stations + teeth else -1
        k %= stations + teeth
        if k < stations:
            return Vector((x, sign * d * (k*2/stations - 1), bottom + r)), UP * sign
        angle = (k - stations) * tau / (2*teeth)
        n = (Y * sin(angle) + UP * cos(angle)) * sign
        return Vector((x, d * sign, bottom + r)), n

    rows = []
    count = 2 * (stations + teeth)
    for i in range(count + 1):
        center, n = sample(i)
        outer = center + n * r * 0.918
        inner = center + n * r * 0.728
        side = X * width * 0.48
        rows.append([outer - side, outer + side, inner + side, inner - side])
        if i == count:
            continue
        seat, face = sample(i + 0.5)
        mid = seat + face * (r * 0.938)
        step = 2*d/stations if i % (stations + teeth) < stations else r*tau/(2*teeth)
        mid.z = max(mid.z, bottom + abs(face.z)*r*0.062 + abs(face.y)*step*0.415)
        beam(s, mid - X * width/2, mid + X * width/2, step * 0.83, r * 0.124,
             finish, up=face, bevel=0.32)
    s.rows(rows, "seal", caps=False, smooth=False)


def plate(s, at, size, finish, chamfer=0.13):
    x, y, z = at
    w, d, h = [v / 2 for v in size]
    cut = min(w, d) * chamfer
    edge = min(cut, h * 0.32)
    ring = [
        (w - cut, d),
        (-w + cut, d),
        (-w, d - cut),
        (-w, -d + cut),
        (-w + cut, -d),
        (w - cut, -d),
        (w, -d + cut),
        (w, d - cut),
    ]
    s.rows(
        [
            [(x + a * scale, y + b * scale, z + level) for a, b in ring]
            for level, scale in [(-h, 0.94), (-h + edge, 1), (h - edge, 1), (h, 0.94)]
        ],
        finish,
        smooth=False,
    )
