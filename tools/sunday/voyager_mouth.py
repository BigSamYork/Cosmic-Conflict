"""Apex-7's extended mouth. Profile dimensions are in millimetres."""
from math import cos, sin, tau


def _jaw(s, sign, profile):
    # The pale cutting edge beds into the black shell along both cheeks.
    shell = ((.98,.28), (.86,.53), (.58,.79), (.22,.94), (0,1),
             (-.22,.94), (-.58,.79), (-.86,.53), (-.98,.28),
             (-.84,.12), (0,.17), (.84,.12))
    edge = ((1,.23), (.84,.36), (0,.43), (-.84,.36), (-1,.23),
            (-.9,0), (-.48,.06), (0,.10), (.48,.06), (.9,0))
    for section, tile in ((shell, 9), (edge, 8)):
        if sign < 0:
            section = section[::-1]
        rows = []
        for depth, width, cut, crown in profile:
            rows.append([(.001 * width * x, -.001 * depth,
                          1.636 + sign * .001 * (cut + (crown - cut) * z))
                         for x, z in section])
        s.rings(rows, tile)


def _spine(reach, fan, curl):
    # Forward travel, radial splay, sideways sweep, cross-section radius.
    # Matched handles keep the throat, elbow and returning hook tangent.
    knots = [
        (-36, 0, 0, 13), (12, 0, 0, 21), (56, 1, .11*curl, 17),
        (86, 6, .085*curl, 16), (116, 11, .06*curl, 15),
        (136, .47*fan, -.62*curl, 14), (reach-81, .73*fan, -.46*curl, 10),
        (2*(reach-81)-136, .99*fan, -.30*curl, 6),
        (reach-6, fan+13, .88*curl, 5), (reach, fan-22, curl, .65),
    ]
    yield knots[0]
    for start, steps in ((0, 6), (3, 8), (6, 14)):
        controls = knots[start:start+4]
        for i in range(1, steps+1):
            t = i / steps
            u = 1 - t
            yield tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d
                        for a, b, c, d in zip(*controls))


def _sucker(s, p, axis, normal, radius):
    # Both lips sink into the plum bed, leaving its surface visible in the cup.
    across = normal.cross(axis)
    rim = [axis*cos(tau*j/8) + across*sin(tau*j/8) for j in range(8)]
    s.rings([[p + radius*(normal*h + v*r) for v in rim]
             for h, r in ((.78,.27), (1.13,.41), (1.28,.35),
                          (1.26,.225), (.89,.16))], 11, close=False)


def _arm(s, pivot, forward, radial, reach, fan, curl):
    side = forward.cross(radial)
    points, radii = [], []
    for depth, spread, sway, width in _spine(reach, fan, curl):
        points.append(pivot + .001*(forward*depth + radial*spread + side*sway))
        radii.append(.001*width)

    skin, bed = [], []
    for i, (p, r) in enumerate(zip(points, radii)):
        axis = (points[min(i+1, len(points)-1)] - points[max(i-1, 0)]).normalized()
        # This frame keeps the suckers facing inward, then forward as the arm opens.
        inward = axis.cross(side).normalized()
        lateral = axis.cross(inward)
        roll = .008*curl*sin(tau*i/(len(points)-1))
        ring = []
        for j in range(16):
            angle = tau*j/16 + roll
            ridge = 1.12 if j in (3, 13) else 1
            ring.append(p + r*ridge*(inward*cos(angle) + lateral*sin(angle)))
        skin.append(ring)
        if 4 <= i <= 27:
            strip = ring[-3:] + ring[:4]
            if 4 < i < 27:
                strip[1:-1] = [p + 1.035*(v-p) for v in strip[1:-1]]
            bed.append(strip)
        if 8 <= i <= 25:
            for angle in (roll-.48, roll+.48):
                _sucker(s, p, axis, inward*cos(angle) + lateral*sin(angle), r)
    s.rings(skin, 3)
    s.rings(bed, 10, close=False)


def build(s):
    from mathutils import Vector

    s.group("Beak", (0, -.088, 1.636))
    # Depth, half-width, cutting edge and crown. The upper hook overhangs
    # the shorter, upturned lower mandible rather than meeting tip to tip.
    _jaw(s, 1, [(64,19,-2,18), (99,28,1,28), (130,29,4,32), (153,24,6,30),
                (170,17,3,24), (181,10,-3,15), (188,5,-10,5), (191,.7,-17,-15)])
    _jaw(s, -1, [(64,17,-2,15), (98,24,1,22), (128,25,4,25), (148,19,7,22),
                 (157,12,6,18), (163,6,3,13), (168,.8,-1,1)])

    center = Vector((0, -.096, 1.636))
    forward = Vector((0, -1, 0))
    shapes = ((256,153,32), (241,140,-39), (250,146,25), (264,158,-33),
              (247,150,-24), (260,156,42), (239,137,-29), (253,145,37))
    for i, shape in enumerate(shapes):
        angle = tau*(i+.5)/8
        radial = Vector((cos(angle), 0, sin(angle)))
        pivot = center + .057*radial
        s.group(f"Tendril{i}", pivot)
        _arm(s, pivot, forward, radial, *shape)
