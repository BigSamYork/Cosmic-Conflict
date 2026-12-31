"""Apex-7's hidden cephalopod mouth: hooked obsidian/keratin beak and 8 independent octopus arms.

ZERO eyes anywhere. All profile dimensions are in millimetres.
Clearance verified for sleek tactical helmet (inner cavity rim at y=-112 mm, closed visor glass at R=173 mm):
  - Beak upper hook tip: y=-154 mm, z=Z-16 mm (R=155 mm -> 18 mm clearance behind closed/swinging visor).
  - Tendril0..7 extended reach: 244..270 mm forward from pivot y=-86 mm (protrudes ~160-185 mm past open rim).
  - Tendril0..7 retracted by voyager_registry.gd (scale=(0.28,0.28,0.15), z-=0.065):
      tip z <= +62 mm (50 mm behind cavity rim, 110 mm behind visor), max radial <= 93 mm (< 104 mm inner cavity).
"""
from math import cos, sin, tau

Z = 1.636


def _jaw(s, sign, profile):
    # Obsidian chitin shell (tile 9) + striated pale keratin cutting edge (tile 8).
    shell = (
        (.98, .26), (.88, .54), (.62, .81), (.26, .95), (0.0, 1.0),
        (-.26, .95), (-.62, .81), (-.88, .54), (-.98, .26),
        (-.84, .11), (0.0, .16), (.84, .11),
    )
    edge = (
        (1.0, .23), (.84, .37), (0.0, .45), (-.84, .37), (-1.0, .23),
        (-.91, 0.0), (-.48, .06), (0.0, .11), (.48, .06), (.91, 0.0),
    )
    for section, tile in ((shell, 9), (edge, 8)):
        if sign < 0:
            section = section[::-1]
        rows = []
        for depth, width, cut, crown in profile:
            rows.append([
                (.001 * width * x, -.001 * depth,
                 Z + sign * .001 * (cut + (crown - cut) * z))
                for x, z in section
            ])
        s.rings(rows, tile)


def _buccal_collar(s):
    """Deep wet muscular plum buccal throat & oral ring framing the beak inside the dark void cavity."""
    rows = []
    for depth, rad in ((22, 68), (44, 60), (64, 48), (82, 36), (98, 26)):
        row = []
        for j in range(24):
            a = tau * j / 24
            lobe = 1.0 + 0.06 * sin(8.0 * a)
            row.append((.001 * rad * lobe * cos(a), -.001 * depth, Z + .001 * rad * lobe * sin(a)))
        rows.append(row)
    s.rings(rows, 10, True, False)


def _spine(reach, fan, curl):
    # Forward travel, radial splay, sideways sweep, cross-section radius.
    knots = [
        (-48, 0, 0, 14.0), (10, 0, 0, 20.5), (54, 2, .12 * curl, 17.5),
        (84, 7, .09 * curl, 16.0), (114, 14, .06 * curl, 14.8),
        (136, .48 * fan, -.60 * curl, 13.4), (reach - 80, .74 * fan, -.44 * curl, 9.6),
        (2 * (reach - 80) - 136, .98 * fan, -.26 * curl, 5.8),
        (reach - 5, fan + 14, .88 * curl, 4.4), (reach, fan - 20, curl, 1.15),
    ]
    yield knots[0]
    for start, steps in ((0, 6), (3, 9), (6, 15)):
        controls = knots[start:start + 4]
        for i in range(1, steps + 1):
            t = i / steps
            u = 1.0 - t
            yield tuple(
                u**3 * a + 3.0 * u * u * t * b + 3.0 * u * t * t * c + t**3 * d
                for a, b, c, d in zip(*controls)
            )


def _sucker(s, p, axis, normal, radius, scale=1.0):
    # Flared fleshy rim & recessed inner cup (tile 11) seated on the wet plum ventral bed.
    across = normal.cross(axis)
    rim = [axis * cos(tau * j / 10) + across * sin(tau * j / 10) for j in range(10)]
    r_sc = radius * scale
    profile = (
        (.76, .26),
        (1.06, .40),
        (1.25, .44),
        (1.32, .36),
        (1.28, .23),
        (.92, .15),
    )
    s.rings([[p + r_sc * (normal * h + v * r) for v in rim] for h, r in profile], 11, close=False)


def _arm(s, pivot, forward, radial, reach, fan, curl):
    side = forward.cross(radial)
    points, radii = [], []
    for depth, spread, sway, width in _spine(reach, fan, curl):
        points.append(pivot + .001 * (forward * depth + radial * spread + side * sway))
        radii.append(.001 * width)

    n_pts = len(points)
    skin, bed = [], []
    for i, (p, r) in enumerate(zip(points, radii)):
        axis = (points[min(i + 1, n_pts - 1)] - points[max(i - 1, 0)]).normalized()
        inward = axis.cross(side).normalized()
        lateral = axis.cross(inward)
        t_frac = i / max(1, n_pts - 1)
        roll = .0085 * curl * sin(tau * t_frac)
        pulse = 1.0 + 0.035 * sin(i * 1.45)
        ring = []
        for j in range(20):
            angle = tau * j / 20 + roll
            if j in (4, 16):
                ridge = 1.11
            elif j == 10:
                ridge = 1.06
            else:
                ridge = 1.0
            ring.append(p + r * pulse * ridge * (inward * cos(angle) + lateral * sin(angle)))
        skin.append(ring)

        if 2 <= i <= n_pts - 3:
            strip = ring[-4:] + ring[:5]
            if 2 < i < n_pts - 3:
                strip[1:-1] = [p + 1.038 * (v - p) for v in strip[1:-1]]
            bed.append(strip)

        if 8 <= i <= n_pts - 5:
            sucker_scale = 1.14 - 0.24 * ((i - 8) / max(1, n_pts - 13))
            for row_idx, ang_off in enumerate((-0.47, 0.47)):
                stagger = axis * (0.0022 if (i + row_idx) % 2 == 0 else -0.0022)
                angle = roll + ang_off
                nrm = (inward * cos(angle) + lateral * sin(angle)).normalized()
                _sucker(s, p + stagger, axis, nrm, r, scale=sucker_scale)

    s.rings(skin, 3)
    s.rings(bed, 10, close=False)


def build(s):
    from mathutils import Vector

    s.group("Beak", (0, -.080, Z))
    _buccal_collar(s)
    # Upper overhanging hooked beak (tip at depth=154 mm -> y=-0.154, z=Z-0.016)
    _jaw(s, 1, [
        (56, 18, -2, 17), (84, 26, 1, 26), (108, 27, 4, 29), (126, 22, 6, 27),
        (139, 15, 3, 21), (147, 9, -3, 13), (152, 4.5, -10, 4), (154, .7, -16, -13),
    ])
    # Shorter upturned lower mandible nested cleanly inside the upper hook
    _jaw(s, -1, [
        (56, 16, -2, 14), (82, 22, 1, 20), (105, 23, 4, 23), (121, 17, 7, 20),
        (129, 11, 6, 16), (134, 5.5, 3, 11), (137, .8, -1, 1),
    ])

    center = Vector((0, -.086, Z))
    forward = Vector((0, -1, 0))
    shapes = (
        (262, 154, 34), (246, 140, -40), (256, 148, 27), (270, 160, -34),
        (250, 150, -26), (266, 158, 43), (244, 138, -31), (258, 146, 38),
    )
    for i, shape in enumerate(shapes):
        angle = tau * (i + .5) / 8
        radial = Vector((cos(angle), 0, sin(angle)))
        pivot = center + .048 * radial
        s.group(f"Tendril{i}", pivot)
        _arm(s, pivot, forward, radial, *shape)
