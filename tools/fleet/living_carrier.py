"""Orbital Xylo carrier with a continuous thorax and six flexing abdominal scutes.

All support sockets and the wound are in BossEncounter's local coordinates
with the depth axis reversed for Blender. Keep the openings and their axes
fixed when reshaping the surrounding carapace.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import SIDES
from cardiac_socket import carve_chest
from flight_panels import Surface
from living_geometry import Organism
from living_modules import curved


def thorax(s):
    # Stations across the thorax and flexible base of the abdomen. The tail
    # follows the six centres also used by XyloArt.leviathan_segment().
    neck = [(-25.76, 0, -.89, 2.16, 2.46), (-25.65, 0, -.82, 6.31, 5.37),
            (-25.38, 0, -.53, 9.68, 8.06), (-24.24, 0, -.33, 12.74, 10.11),
            (-20.71, 0, .07, 15.35, 11.64), (-15.61, 0, .41, 17.71, 13.09),
            (-8.24, 0, .76, 18.33, 13.46), (-3.31, 0, 1.42, 17.81, 13.27),
            (1.66, -.25, 2.68, 16.25, 12.54), (6.19, -.58, 4.43, 14.69, 12.12),
            (10.87, -.92, 6.49, 13.82, 11.36), (14.36, -.73, 8.18, 13.19, 10.59)]
    profile = curved(neck, 2)
    for i in range(6):
        for j in range(8):
            k = i + j / 8 - .125
            depth = 18 + k * 14
            fold = .936 + .045 * cos(tau * k) - .036 * cos(2 * tau * k)
            profile.append((depth, sin(.36 * k) * 18, 10 + k * 7,
                            (13 - 1.3 * k) * fold, (11 - k) * fold))
    profile.extend([(99.8, 15.83, 50.17, 4.73, 4.41), (102.8, 14.76, 51.17, 2.87, 2.65),
                    (104.9, 13.46, 51.31, .91, 1.12)])
    rows = []
    n = 56
    for i, (y, cx, cz, w, h) in enumerate(profile):
        row = []
        for j in range(n):
            a = tau * j / n
            u, v = cos(a), sin(a)
            abdomen = max(0, min(1, (y - 7) / 12))
            # Pair the scutes with ridges on the underside. Ribs meet along
            # the belly, diminishing before the front cardiac aperture.
            shape = 1 + .047 * cos(4 * a) + .024 * cos(9 * a + .34 * i)
            shape -= .052 / (1 + 67 * (abs(u) - .76) ** 2)
            if y > -20:
                shape += .044 * cos(.44 * y + 2 * abs(u)) * (1 - max(0, v))
            x = cx + w * u * shape
            z = cz + h * v * shape + .72 * u * u
            depth = y - abdomen * (v * .23 * h + .25 * u * w * cos(.36 * (y - 18) / 14))
            row.append((x, depth, z))
            weight = max(0, min(1, (depth + 25.31) * .2))
            if weight == 0:
                continue
            shade = "panel" if v > -.27 else "frame"
            if v < -.72:
                shade = "stripe"
            s.pigments[i * n + j] = (shade, (.29 + .24 * sin(5 * a - i * .681)) * weight)
        rows.append(row)
    s.membrane(rows, "undercoat", (0, -25.91, -.92), (13.08, 105.4, 51.27),
               reverse=True, ends=("undercoat", "undercoat"))
    return Surface(s, rows)


def scute(s, body, first, last, depth, width, shade):
    """Overhanging chevrons whose hems turn back under the living skin."""
    strips = [(-.08, -.78), (.04, .18), (.16, .69), (.44, 1), (.72, .88),
              (.939, .64), (1.015, .39), (1.017, .26), (.951, -.42)]
    rows = []
    n = 32
    for i, (t, h) in enumerate(strips):
        row = []
        for j in range(n + 1):
            lateral = (j - n / 2) / (n / 2)
            edge = abs(lateral)
            u = first + (last - first) * t
            u += (1.51 - .89 * t) * abs(lateral) + .44 * cos(lateral * 4 * pi)
            v = body.n * .25 * (1 + lateral * width * (.907 + .117 * t))
            # The dorsal keel and two lateral blades grow out of each plate.
            ridge = .77 / (1 + (lateral * 6.89) ** 2)
            ridge += .47 / (1 + (21 * (edge - .32 - .113 * t)) ** 2)
            ridge -= .26 / (1 + (21 * (edge - .25 - .114 * t)) ** 2)
            ridge += 1.54 / (1 + (17 * (edge - .817)) ** 2)
            ridge += .28 / (1 + (16 * (edge - .506)) ** 2)
            relief = depth * (h * (1 + ridge) - .63 * edge ** 17)
            if edge >= .999:
                relief = -depth * .69
            row.append(body.point(u, v, relief))
            tint = "stripe" if edge > .62 else "undercoat"
            amount = .088 + .46 * sin(2.52 * pi * lateral + .31 * i) ** 2
            s.pigments[len(s.vertices) + i * (n + 1) + j] = (tint, amount)
        rows.append(row)
    start = len(s.faces)
    s.rows(rows, shade, closed=False, caps=False, reverse=True)
    for i in range(len(rows) - 1):
        for j in range(n):
            if i in (0, 7):
                color = "seam"
            elif i == 6:
                color = "ceramic" if j < 6 or j > n - 7 else "stripe"
            elif j in (2, 3, n - 4, n - 3):
                color = "panel"
            else:
                color = shade
            s.finishes[start + i * n + j] = color


def carrier_arm(s, side, index):
    # A muscular base curves down behind each organ and rises to support
    # the hard mandibular pad. Each section is orthogonal to the arm.
    bones = [
        [(8.4, -9.5, .4, 7.2, 6.9), (12.9, -14.4, .9, 6.9, 6.5),
         (17.3, -17.5, .84, 5.93, 4.58), (19.62, -20.7, 1.49, 4.36, 3.73),
         (20.63, -23.1, 3.27, 3.61, 3.36), (21.21, -24.7, 4.61, 3.38, 2.86)],
        [(8.6, -.7, 2.1, 8.4, 7.33), (16.2, .21, 1.68, 7.84, 6.34),
         (25.1, 1.71, 1.05, 6.13, 4.73), (29.67, .91, 2.79, 4.81, 3.89),
         (33.8, -1.21, 5.39, 3.64, 3.51), (36.1, -3.46, 8.17, 3.37, 3.07)],
        [(5.38, 8.87, 5.31, 8.14, 7.92), (14.91, 13.52, 4.06, 8.13, 6.67),
         (24.93, 17.76, 2.15, 6.92, 5.41), (34.81, 20.36, 2.73, 5.1, 4.72),
         (43.23, 20.29, 6.11, 4.34, 3.87), (49.16, 18.43, 10.06, 3.69, 3.38),
         (51.76, 17.34, 12.49, 3.31, 2.96)],
    ]
    x, y, z = 22 + 16 * index, -27 + 22 * index, 9 + 4 * index
    sections = curved(bones[index] + [(x, y, z - 2.71, 3.27, 2.24)], 3)
    centres = [Vector((side * u, v, w)) for u, v, w, _, _ in sections]
    n = 24
    rows = []
    for i, (centre, section) in enumerate(zip(centres, sections)):
        u, v = section[3:]
        tangent = (centres[min(len(sections) - 1, i + 1)] - centres[max(0, i - 1)]).normalized()
        across = Vector((0, 0, 1)).cross(tangent).normalized()
        up = tangent.cross(across)
        row = []
        for j in range(n):
            a = tau * j / n
            ridge = .066 * cos(5 * a + .083 * i) + .049 * sin(3 * a - .211 * i)
            joint = 1 - .13 / (1 + (i - 9.18) ** 2)
            row.append(centre + (across * u * cos(a) + up * v * sin(a)) * (1 + ridge) * joint)
            color = "panel" if sin(a) > -.12 else "frame"
            s.pigments[len(s.vertices) + n * i + j] = (color, .34 + .26 * cos(7 * a + i * .41))
        rows.append(row)
    s.bands(rows, lambda i, j: "undercoat" if i in (8, 9) or j > 12 else "paint", reverse=False)
    arm = Surface(s, rows, False)
    # A pair of broad, backward-facing scutes shields the two flexor bundles.
    for start, stop, depth in [(1, 9, 1.1), (9, len(rows) - 2, .69)]:
        shield = []
        for t, h in [(-.07, -.69), (.19, .48), (.51, .81), (.84, 1), (1, .76),
                     (1.026, .56), (.95, -.71)]:
            row = []
            for j in range(15):
                u = (j - 7) / 7
                v = 6 + 6.35 * u
                dist = start + t * (stop - start) - abs(u) * .73
                height = h * depth * (1 + .32 * cos(tau * u * 1.73))
                row.append(arm.point(dist, v, height if abs(u) < 1 else -.58))
            shield.append(row)
        begin = len(s.faces)
        s.rows(shield, "panel", closed=False, caps=False)
        for j in range(14):
            s.finishes[begin + 4 * 14 + j] = "stripe"
            s.finishes[begin + 5 * 14 + j] = "undercoat"
    # Flexor tendons follow the actual surface under the edges of the
    # armour, sinking into the pad at one end and the thorax at the other.
    for edge in SIDES:
        path = []
        for i in range(2, len(rows) - 1):
            t = (i - 2) / (len(rows) - 4)
            a = 6 + edge * (7.25 + 1.11 * sin(t * pi) + .26 * cos(t * 13))
            r = .13 + .298 * sin(t * pi) ** .79
            depth = -.3 if i in (2, len(rows) - 2) else -.064
            path.append((*arm.point(i, a, depth), r))
        s.tendon(path, "stripe" if edge == side else "frame", count=8, squash=.69)
    # Cup at the actual root of mount_xylo, with a flaring outside and
    # a recessed bed clear of the moving head.
    pad = []
    for i, (dz, radius) in enumerate([(-5.71, 1.2), (-4.82, 2.96), (-3.61, 4.12),
                                       (-2.73, 4.72), (-1.64, 4.52), (-.68, 3.98),
                                       (-.33, 3.44), (-.261, 2.89), (-.64, 2.21), (-.83, 1.15)]):
        row = []
        for j in range(n):
            a = tau * j / n
            r = radius * (1 + .039 * cos(6 * a + .14 * i) + .051 * sin(3 * a + side))
            # The pad rises behind the head. Its shallow forward lip keeps
            # the next head visible when the carrier dives under the pilot.
            tip = max(0, -sin(a)) * .38 * radius
            row.append((x * side + .885 * r * cos(a), y + .857 * r * sin(a),
                        z + dz + .166 * cos(4 * a + i * .13) - tip))
        pad.append(row)
    s.bands(pad, ["undercoat", "panel", "paint", "paint", "panel", "stripe",
                  "panel", "frame", "seam"], reverse=False, ends=("undercoat", "frame"))


def shoulder(s, side):
    """Thickened, fluted tendon sockets root the two removable spore sacs."""
    rows = []
    n = 32
    for i, (depth, r, dx, dz) in enumerate([
            (13.8, 5.71, -2.38, -1.88), (17.36, 7.67, -1.37, -.91),
            (21.1, 7.24, -.69, -.19), (24.83, 6.24, -.31, -.14),
            (26.59, 5.74, -.11, -.05), (27.76, 5.13, 0, 0),
            (27.87, 4.66, 0, 0), (27.36, 4.21, 0, 0), (26.11, 3.63, 0, 0),
            (23.57, 2.58, 0, 0), (22.74, 1.12, 0, 0)]):
        row = []
        for j in range(n):
            a = j * tau / n
            ridge = .047 * cos(7 * a - .193 * i) + .029 * sin(4 * a + i * .08)
            u = r * (1 + ridge)
            row.append(((12 + dx) * side + u * cos(a), -depth + .35 * sin(4 * a + i * .17),
                        4 + dz + u * sin(a)))
            hue = "panel" if i < 7 else "frame"
            s.pigments[len(s.vertices) + n * i + j] = (hue, .37 + .24 * cos(a * 7 + i * .17))
        rows.append(row)
    s.bands(rows, ["undercoat", "paint", "paint", "panel", "panel", "stripe",
                   "panel", "frame", "undercoat", "frame"], reverse=False,
            ends=("undercoat", "seam"))


def mandibles(s, side):
    def segment(path, color, count=14):
        path = [(x * side, y, z, r) for x, y, z, r in path]
        s.tendon(curved(path), color, count=count, fluting=.108, squash=.718)

    segment([(8.9, -14.61, -3.32, 3.01), (11.33, -19.8, -5.61, 4.13),
             (13.54, -23.31, -7.63, 3.73), (13.89, -25.91, -8.96, 2.84),
             (13.39, -28.11, -10.14, 2.17)], "paint", 22)
    segment([(8.71, -17.71, -5.88, 2.08), (10.16, -21.51, -6.63, 2.36),
             (11.61, -23.85, -7.86, 2.09), (12.83, -26.53, -8.92, 1.46),
             (13.25, -27.86, -9.69, .89)], "panel", 16)
    segment([(12.97, -22.35, -7.48, 1.49), (13.96, -25.73, -8.31, 2.28),
             (13.47, -28.29, -9.31, 2.05), (12.48, -30.94, -10.63, 1.51),
             (10.64, -33.41, -11.47, .93), (8.57, -34.9, -11.28, .48),
             (7.14, -35.26, -10.29, .078)], "stripe", 16)
    segment([(13.52, -26.72, -9.11, 1.16), (12.17, -28.87, -9.67, .93),
             (10.61, -29.88, -9.85, .52), (9.61, -30.33, -9.37, .082)], "panel")
    segment([(12.81, -30.19, -10.61, .73), (11.31, -31.18, -10.78, .56),
             (10.19, -31.33, -10.37, .097)], "ceramic", 10)


def leviathan(sealed=False):
    s = Organism("leviathan_sealed" if sealed else "leviathan")
    s.palette.update(paint="565e46", panel="6c7656", undercoat="493e44", frame="5d3746",
                     seam="322327", stripe="957650", ceramic="b2946f")
    body = thorax(s)
    # Carve the actual chest plate before adding the surrounding armour.
    # Otherwise the removable seal can capture a disconnected piece of
    # shoulder muscle extending under the pericardial floor.
    if sealed:
        s.pigments.clear()
    carve_chest(s, (4, -23.3, -4), 4.3, sealed=sealed, orbital=True)
    if sealed:
        return s
    # Thoracic shield. Its lowest front edge remains above the excision.
    scute(s, body, 3.51, 10.19, 1.69, .741, "paint")
    scute(s, body, 10.3, 16.51, 2.12, .923, "panel")
    scute(s, body, 16.44, 22.78, 1.89, 1.14, "paint")
    for k in range(6):
        scute(s, body, 22.72 + k * 8, 30.84 + k * 8, 2.54 - .243 * k,
              1.23 - .035 * k, "paint" if k % 3 != 1 else "panel")
    for side in SIDES:
        shoulder(s, side)
        mandibles(s, side)
        for index in range(3):
            carrier_arm(s, side, index)
    s.custom_normals.extend([(0, 0, 0)] * (len(s.vertices) - len(s.custom_normals)))
    return s


def carriers():
    yield leviathan()
    yield leviathan(True)
