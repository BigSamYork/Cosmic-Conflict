"""Astra convoy, its relief cruiser, the blockading vessel and recovery escort."""

from math import cos, sin, tau

from build_fleet import SIDES
from flight_geometry import Airframe, CHINE, OCTAGON


def habitation_ring(s):
    # A continuous pressure corridor with twelve slightly raised habitation
    # sections. Four transfer locks connect the corridor to the crew hub.
    radius, y, z = 5.87, 11.80, .15
    start = len(s.vertices)
    stations = [(0, .847), (.052, .858), (.087, .977), (.152, 1), (.307, 1),
                (.345, 1), (.48, 1), (.52, 1), (.655, 1), (.693, 1),
                (.848, 1), (.913, .977), (.948, .858)]
    rows = []
    for arc in range(12):
        for u, scale in stations:
            a = (arc + u) * tau / 12
            rows.append([((radius + r * scale * .877) * cos(a), y + w * scale * 1.124,
                          z + (radius + r * scale * .877) * sin(a)) for r, w in OCTAGON])
    rows.append(rows[0])

    def surface(i, j):
        section, k = divmod(i, len(stations))
        if k in (0, 12):
            return "seal"
        if k in (1, 11):
            return "alloy"
        if k in (2, 10):
            return "stripe" if section % 3 == 1 else "steel"
        if j in (0, 19, 4, 5):
            if k in (3, 5, 7, 9):
                return "light" if (section + k) % 4 == 1 and j == 4 else "glass"
            return "frame"
        return "panel" if 6 <= j < 10 else "paint"

    s.bands(rows, surface, reverse=False, caps=False)
    for axis in ("x", "z"):
        s.loft([(-5.90, .677, .723, 0), (-5.01, .70, .70, 0),
                (-4.69, .545, .454, 0), (-3.12, .588, .422, 0),
                (-2.38, .916, .707, 0), (2.38, .916, .707, 0),
                (3.12, .588, .422, 0), (4.69, .545, .454, 0),
                (5.01, .70, .70, 0), (5.90, .677, .723, 0)],
               ["frame", "stripe", "alloy", "steel", "frame", "steel", "alloy", "stripe", "frame"],
               at=(0, y, z), profile=OCTAGON, axis=axis)
    # The prologue spins the entire ring and all four spokes as one part,
    # around the fixed transfer hub at Godot (0, .15, -11.8).
    s.pose_coordinates = dict.fromkeys(range(start, len(s.vertices)), .375)


def solar_wing(s, side, y):
    # Rails, cell gaps and backing all live on the same tilted panel.
    s.loft([(-3.72, .42, .29, 0), (-3.22, .29, .224, 0), (3.22, .29, .224, 0),
            (3.72, .42, .29, 0)], ["steel", "alloy", "steel"], axis="x", at=(8 * side, y, .811),
           profile=OCTAGON)
    s.barrel((side * 6.19, y, .92), [(-.73, .34), (-.57, .472), (.57, .472), (.73, .34)],
             ["frame", "steel", "frame"], axis="y", count=16)
    span = [6.11, 6.21]
    width = [2.4, 2.29]
    for i in range(1, 6):
        span.extend((6.22 + i * 1.01 - .025, 6.22 + i * 1.01 + .025))
    for i in range(1, 8):
        width.extend((2.29 - .573 * i + .021, 2.29 - .573 * i - .021))
    span.extend((12.28, 12.4))
    width.extend((-2.29, -2.4))
    rows = []
    for x in span:
        height = .95 + (x - 6.1) * .032
        rows.append([(x * side, y + t, height + .115) for t in width] +
                    [(x * side, y + t, height - .109) for t in reversed(width)])

    def cells(i, j):
        if i in (0, len(rows) - 2) or j in (0, 16, 17, 18, 34, 35):
            return "steel"
        if j > 17:
            return "frame" if i % 2 else "alloy"
        if i % 2 == 0 or j % 2 == 0:
            return "alloy"
        return "solar" if ((i + j) // 2) % 3 else "electrode"

    s.bands(rows, cells, reverse=side < 0, smooth=False, ends=("frame", "frame"))


def colony_transport():
    s = Airframe("usv_aegis_colony_ship", "union")
    s.palette.update(paint="a0a9a9", stripe="ae7245", glass="153140", light="79a6b2",
                     ceramic="afaea1", solar="243948", electrode="2c475c", jet="292b30")
    # Six independent pressure hulls in a supported rack. Endcaps stop
    # short of each other and a darker transfer collar fills each joint.
    spine = s.fuselage([(-12, 1.99, 1.63, .07), (-9.18, 2.1, 1.76, .05),
                (-5.34, 2.03, 1.83, .05), (0, 2.05, 1.87, .1),
                (5.34, 2.03, 1.83, .05), (9.18, 2.1, 1.74, .1),
                (11.67, 1.99, 1.72, .14)],
               color="frame", trim="seal", stripe=(1, 4), profile=OCTAGON, joints=(1, 2, 3, 4, 5))
    for y in (-6.21, 0, 6.21):
        s.loft([(-3.78, .84, .81, -.09), (-2.56, 1.13, .93, -.06),
                (-1.45, 1.39, 1.14, 0), (1.45, 1.39, 1.14, 0),
                (2.56, 1.13, .93, -.06), (3.78, .84, .81, -.09)],
               ["alloy", "frame", "seal", "frame", "alloy"], at=(0, y, 0), profile=OCTAGON, axis="x")
    for section in range(1, 5):
        spine.cover((section + .15, section + .85, 4.45, 5.55), "alloy", .068,
                    slots=6 if section in (1, 4) else 0, catches=section in (2, 3))
    for side in SIDES:
        x = 4.41 * side
        s.loft([(-10.93, .331, .281, 1.341), (-9.21, .265, .231, 1.528),
                (9.21, .265, .231, 1.528), (11.09, .331, .281, 1.342)],
               ["alloy", "steel", "alloy"], at=(side * 1.474, 0, 0), profile=OCTAGON)
        s.barrel((x, 0, -.21), [(-9.6, .89), (9.6, .89)], "frame", count=16)
        for i in range(3):
            band = "stripe" if i == 1 else "steel"
            pod = s.barrel((x, (i - 1) * 6.21, -.21),
                           [(-3.03, .673), (-2.952, 1.052), (-2.753, 1.421), (-2.46, 1.663),
                            (-2.16, 1.786), (-1.89, 1.816), (-1.8, 1.893), (-1.49, 1.893),
                            (-1.4, 1.815), (1.4, 1.815), (1.49, 1.893), (1.8, 1.893),
                            (1.89, 1.816), (2.16, 1.786), (2.46, 1.663), (2.753, 1.421),
                            (2.952, 1.052), (3.03, .673)],
                           ["alloy", "ceramic", "ceramic", "paint", "paint", "frame", band,
                            "alloy", "paint", "alloy", band, "frame", "paint", "paint", "ceramic",
                            "ceramic", "alloy"], count=28, ends=("frame", "frame"))
            outer = 0 if side > 0 else 14
            pod.cover((8.08, 8.53, outer - 1.27, outer + 1.27), "panel", .066, catches=True)
            pod.cover((8.16, 8.84, 6.06, 7.94), "panel", .056, slots=4)
            if i == 2:
                rect = (8.6, 8.93, 1.18, -.88) if side > 0 else (8.93, 8.6, 12.82, 14.88)
                pod.number(rect, "04", "frame", .022)
        for y in (-3.105, 3.105):
            solar_wing(s, side, y)
    # Command hub, recessed forward glazing and a shielded transponder dish.
    cabin = s.fuselage([(9.55, 1.44, 1.44, .16), (10.52, 2.06, 1.86, .15),
                        (11.27, 2.56, 2.24, .15), (13.45, 2.65, 2.34, .21),
                        (14.7, 2.59, 2.2, .21), (16.89, 1.75, 1.46, .19),
                        (17.61, 1.34, 1.11, .2)],
                       stripe=(4,), bands={1: "frame", 5: "panel"}, joints=(2, 4))
    cabin.cover((4.14, 4.85, 6.55, 9.45), "glass", .087)
    for side in SIDES:
        edge = 0 if side > 0 else 16
        for row in (-.72, .72):
            for bay in (.19, .4, .61, .82):
                x = edge + row
                cabin.stamp((3 + bay - .08, 3 + bay + .08, x - .103, x + .103),
                            "light" if bay == .4 else "glass", .024)
    habitation_ring(s)
    s.barrel((0, 0, .2), [(17.3, .91), (17.77, .831), (18.09, .58), (18.93, .48),
              (19.16, .71), (19.53, 1.15), (19.72, 1.21), (19.78, 1.12),
              (19.53, .77), (19.42, .32), (19.53, .14), (20.04, .082)],
             ["frame", "alloy", "steel", "seal", "alloy", "ceramic", "steel",
              "frame", "alloy", "steel", "copper"], count=28, ends=("frame", "light"))
    s.fuselage([(-15.03, 3.22, 2.62, .09), (-14.71, 3.42, 2.797, .105),
                (-11.26, 3.461, 2.829, .10), (-10.53, 3.14, 2.56, .10),
                (-9.33, 2.67, 2.093, .09)], color="alloy", stripe=(1,),
               bands={0: "frame", 3: "seal"}, profile=OCTAGON, joints=(2,))
    for side in SIDES:
        for z in (-1.023, 1.129):
            s.drive((side * 1.53, -17.276, z), 1.107, 3.38, color="alloy", accent="frame",
                    sides=20, intake=False, active=False)
        s.block((side * 3.404, -13.123, .68), (.158, .421, .146),
                "green" if side > 0 else "red", rim="frame")
    return s


def bridge(s, at, size, dark=False):
    """Continuous armoured sill, divided bridge glazing and visor."""
    w, length, h = size
    sections = [(-1, .68, .79, 0), (-.27, 1, 1, 0), (.22, .929, .931, .032),
                (.267, .899, .917, .037), (.31, .898, .918, .039), (.35, .952, .961, .046),
                (.746, .907, .917, .101), (.821, .991, .993, .11), (.911, .972, .971, .132),
                (1, .823, .92, .142)]

    def face(i, j):
        if i == 5:
            if j % 4 == 1:
                return "frame"
            if j in (6, 9) and dark:
                return "red"
            return "glass"
        return ("paint", "paint", "steel", "seal", "alloy", "glass",
                "frame", "panel", "paint")[i]

    shell = s.loft([(z * h, x * w, y * length, shift * length) for z, x, y, shift in sections],
                   face, axis="z", at=at, ends=("seal", "panel"))
    for j in (0, 3, 6, 7, 8, 9, 10, 13, 16):
        shell.stamp((5.04, 5.985, j - .061, j + .061), "alloy", .018 * h)
    x, y, z = at
    s.block((x, y + .245 * length, z + h), (.566 * w, .459 * length, .069 * h),
            "paint", .32, rim="alloy")


def dreadnought():
    s = Airframe("blockade_dreadnought", "pirate")
    s.palette.update(paint="37414b", frame="2c353e", stripe="823833", glass="2a2023",
                     red="c4503f", jet="c74337", alloy="4b565d")
    wedge = s.fuselage([(-18.16, 6.55, 3.05, .09), (-17.67, 7.44, 3.64, .11),
                        (-14.85, 8.57, 4.29, .16), (-11.54, 9.163, 4.51, .16),
                        (-5.53, 9.027, 4.54, .24), (-.51, 8.15, 4.15, .22),
                        (4.67, 6.48, 3.68, .11), (8.66, 4.5, 2.98, .05),
                        (10.65, 3.62, 2.56, .055)],
                       color="paint", stripe=(3, 4), bands={0: "frame", 7: "undercoat"},
                       profile=OCTAGON, joints=(2, 3, 4, 5, 7))
    # The prow retains its narrow central channel. The longitudinal side
    # castings extend deep into the wedge with a raised brow at the root.
    s.loft([(7.28, 2.93, 2.26, .079), (11.34, 2.869, 2.42, .08),
            (12.54, 2.41, .977, -.429), (20.85, 1.81, .514, -.535),
            (22.77, 1.57, .422, -.478)], ["undercoat", "alloy", "seal", "rubber"], joints=(2,))
    for y in (13.94, 16.478, 19.03):
        s.block((0, y, -.663), (2.217, .142, .621), "alloy")
    wedge.cover((1.25, 2.66, 4.15, 5.85), "undercoat", .113, slots=8)
    wedge.cover((5.92, 6.84, 4.41, 5.59), "panel", .096, catches=True)
    wedge.cover((3.09, 3.94, 14.313, 15.687), "undercoat", .108, slots=7)
    for side in SIDES:
        x = side * 1.15
        fairing = s.loft([(9.3, 1.39, 1.73, .05), (11.42, 1.476, 1.866, .05),
                          (13.41, 1.01, 1.764, .05), (18.43, .914, 1.42, .05),
                          (21.62, .969, 1.279, .05), (23.72, .877, 1.109, .05),
                          (24.21, .806, .906, .05)],
                         ["frame", "panel", "paint", "undercoat", "paint", "alloy"],
                         at=(x, 0, 0), profile=OCTAGON, joints=(2, 3, 4))
        s.duct((x, 24.416, .05), (.748, .571, .717), color="frame")
        side_v = 0 if side > 0 else 10
        fairing.cover((2.15, 2.85, side_v - .57, side_v + .57), "seal", .048, slots=4)
        fairing.stamp((2.17, 3.92, 4.783, 5.217), "alloy", .035)
        for p in (3.17, 3.51, 3.85):
            fairing.stamp((p - .016, p + .016, side_v - .687, side_v + .687), "red", .049)
        wedge.cover((3.09, 3.69, side_v - .67, side_v + .67), "undercoat", .126, slots=6)
        wedge.cover((4.08, 4.9, side_v - .71, side_v + .71), "stripe", .134, catches=True)
        wedge.cover((5.16, 5.8, side_v - .52, side_v + .52), "panel", .13, slots=4)
        wedge.cover((6.094, 6.84, side_v - .66, side_v + .32), "undercoat", .099, catches=True)
        for k in range(8):
            u = 4.183 + k * .091
            wedge.stamp((u, u + .054, side_v - .91, side_v - .84),
                        "red" if k in (2, 7) else "alloy", .051)
        # Unbroken stepped shoulder with recessed observation posts.
        s.loft([(-14.2, .63, .63, 2.96), (-11.68, 1.61, 1.02, 3.49),
                (-7.47, 1.82, 1.06, 3.35), (-1.316, 1.72, .893, 3.279),
                (2.184, 1.345, .808, 2.89), (4.04, .704, .606, 2.26)],
               ["frame", "paint", "panel", "undercoat", "frame"], at=(side * 5.309, 0, 0),
               joints=(1, 2, 3, 4), profile=OCTAGON)
        for y, h in ((-9.46, 4.31), (-3.57, 4.14), (1.14, 3.7)):
            s.duct((side * 5.18, y + 1.146, h), (.881, 2.541, .697), lip="undercoat")
        for dx in (1.57, 4.586):
            for z in (-1.264, 1.386):
                s.drive((side * dx, -19.859, z), 1.323, 4.031, color="undercoat", accent="alloy",
                        sides=20, intake=False)
    s.loft([(-9.79, 1.78, .94, 4.32), (-7.47, 2.51, 1.473, 4.63),
            (-3.71, 2.83, 1.589, 4.96), (-1.21, 2.743, 1.533, 4.839),
            (1.339, 2.466, 1.21, 4.019), (3.217, 2.183, .891, 3.692)],
           ["frame", "paint", "paint", "panel", "frame"], joints=(1, 3))
    bridge(s, (0, -2.997, 6.219), (2.513, 2.517, 1.16), True)
    return s


def cruiser():
    s = Airframe("intro_cruiser", "gunmetal")
    s.palette.update(paint="596c77", stripe="94633b", glass="152d39", light="6d9daf")
    # One crew spine runs through both hulls, with a second pair of deep
    # longitudinal box beams straddling the radiator banks.
    s.fuselage([(-10, 2.704, 2.441, 0), (-6.3, 2.43, 2.21, 0), (-3.11, 2.29, 2.173, 0),
                (0, 2.37, 2.241, 0), (3.11, 2.29, 2.173, 0), (6.3, 2.43, 2.21, 0),
                (10, 2.704, 2.441, 0)], color="frame", trim="seal",
               profile=OCTAGON, joints=(1, 2, 3, 4, 5))
    stern = s.fuselage([(-16.38, 4.12, 3.32, .05), (-15.79, 4.48, 3.716, .05),
                        (-13.782, 4.792, 3.918, .05), (-10.674, 4.85, 3.917, .05),
                        (-8.033, 4.42, 3.522, .035), (-6.74, 3.871, 3.154, .02),
                        (-5.921, 3.443, 2.83, .021)],
                       stripe=(2,), bands={0: "frame", 5: "alloy"}, joints=(1, 3, 5))
    stern.cover((1.41, 2.93, 6.33, 9.67), "undercoat", .087, slots=7)
    stern.cover((3.19, 4.19, 6.71, 9.29), "panel", .079, catches=True)
    stern.cover((2.15, 3.86, 22.62, 25.38), "undercoat", .089, slots=7)
    # A continuous return lip encloses the survey equipment down to its bulkhead.
    prow = s.loft([(5.91, 3.21, 2.931, .073), (6.91, 3.747, 3.21, .088),
                   (9.914, 4.351, 3.664, .143), (11.319, 4.26, 3.66, .143),
                   (15.61, 3.652, 3.389, .08), (17.979, 2.687, 2.944, .031),
                   (18.354, 2.445, 2.777, .014), (18.355, 1.891, 1.221, -.28),
                   (18.259, 1.711, 1.065, -.28), (18.122, 1.586, .936, -.299),
                   (16.874, 1.584, .926, -.298), (16.623, 1.387, .775, -.297)],
                  ["alloy", "paint", "stripe", "paint", "paint", "panel",
                   "paint", "steel", "frame", "seal", "rubber"], joints=(1, 3, 4),
                  profile=OCTAGON, ends=("frame", "rubber"))
    # Rack the optics back slightly under the upper lip. Only the two
    # witness lights emit, the three different objectives reflect the sky.
    start = len(s.vertices)
    s.loft([(16.295, 1.351, .657, -.295), (17.514, 1.498, .842, -.295),
            (17.69, 1.45, .779, -.295), (17.748, 1.322, .666, -.295)],
           ["frame", "alloy", "steel"], profile=OCTAGON, ends=("frame", "panel"))
    for x, z, r in ((-.488, -.302, .64), (.672, -.099, .422), (.59, -.725, .19)):
        s.barrel((x, 17.73, z), [(-.117, r), (.13, .997 * r), (.212, .897 * r),
                 (.218, .716 * r), (.163, .65 * r), (.186, .537 * r), (.231, .32 * r)],
                 ["frame", "alloy", "steel", "seal", "copper", "glass"],
                 count=20, ends=("frame", "glass"))
    # Turn the lamp frames into the lens seats along the optical axis.
    # Keep only the corners of the clipped rectangle. Midpoints on the
    # straight edges can leave zero-area cap triangles after the rack tilt.
    lamp = [(1, .71), (.83, 1), (-.83, 1), (-1, .71),
            (-1, -.71), (-.83, -1), (.83, -1), (1, -.71)]
    for z in (-.598, -.758):
        s.loft([(-.049, .084, .046, 0), (.035, .088, .05, 0),
                (.046, .081, .043, 0), (.046, .055, .031, 0),
                (.04, .049, .026, 0), (.059, .049, .026, 0),
                (.066, .043, .021, 0)], ["frame", "alloy", "frame", "seal", "alloy", "light"],
               at=(.987, 17.747, z), profile=lamp, ends=("frame", "light"))
    for vertex in s.vertices[start:]:
        y, z = vertex[1] - 17.742, vertex[2] + .295
        vertex[1] = 17.742 + y * cos(.13) - z * sin(.13)
        vertex[2] = -.295 + z * cos(.13) + y * sin(.13)
    s.loft([(7.288, .89, .61, 3.404), (8.18, 1.854, .93, 3.675),
            (10.62, 2.417, 1.092, 3.812), (12.476, 2.187, .977, 3.784),
            (14.495, 1.323, .632, 3.479)], ["frame", "paint", "paint", "panel"], joints=(2,))
    bridge(s, (0, 10.684, 4.875), (2.193, 1.716, 1.108))
    s.loft([(5.823, 1.036, .467, 0), (6.147, .837, .401, 0),
            (6.892, .538, .299, -.224), (7.174, .453, .223, -.331)],
           ["frame", "alloy", "steel"], at=(0, 10.14, 0), axis="z", profile=OCTAGON)
    s.loft([(-2.03, .187, .155, 0), (-1.74, .262, .24, 0),
            (1.74, .262, .24, 0), (2.03, .187, .155, 0)], ["alloy", "panel", "alloy"],
           axis="x", at=(0, 9.83, 7.156), profile=OCTAGON)
    for side in SIDES:
        x = side * 1.95
        for z in (-1.32, 1.42):
            s.drive((x, -18.08, z), 1.421, 4.256, color="alloy", accent="copper", sides=28, intake=False)
        s.loft([(8.078, .52, .632, -.289), (9.545, .99, 1.062, -.455),
                (13.796, .966, .976, -.51), (15.597, .738, .85, -.39),
                (16.86, .578, .591, -.311)], ["frame", "panel", "alloy", "frame"],
               at=(side * 4.027, 0, 0), profile=OCTAGON, joints=(2,))
        s.duct((side * 4.047, 17.113, -.331), (.513, .779, .46))
        s.loft([(14.341, .476, .407, 1.834), (16.874, .415, .416, 1.953),
                (18.378, .337, .282, 2.035), (19.17, .199, .216, 2.048),
                (20.379, .09, .102, 2.088)], ["frame", "alloy", "frame", "steel"],
               at=(side * 2.16, 0, 0), profile=OCTAGON, ends=("frame", "light"))
        j = 0 if side > 0 else len(OCTAGON) // 2
        prow.cover((3.18, 3.84, j + side * .377, j + side * 1.67), "undercoat", .077, slots=5)
        prow.cover((4.198, 4.834, j + side * .02, j + side * 1.69), "panel", .071, catches=True)
        prow.cover((3.19, 3.807, j - side * 1.09, j - side * 2.84), "panel", .092, catches=True)
        for k in range(4):
            u = 1.16 + k * .173
            prow.stamp((u, u + .111, j + side * 1.35, j + side * 1.57),
                       "glass" if k != 2 else "light", .053)
        j = 0 if side > 0 else len(CHINE) // 2
        stern.cover((2.1, 2.9, j - 1.1, j + 1.1), "undercoat", .095, slots=6)
        stern.stamp((1.32, 1.412, j + side * 1.28, j + side * 1.63),
                    "red" if side < 0 else "green", .05)
        for sign in SIDES:
            s.loft([(-8.64, .576, .671, 2.02 * sign), (-5.98, .529, .62, 2.05 * sign),
                    (5.98, .529, .62, 2.05 * sign), (8.64, .576, .671, 2.02 * sign)],
                   ["alloy", "frame", "alloy"], at=(side * 2.152, 0, 0), profile=OCTAGON)
        for y in (-3.096, 3.096):
            s.block((side * 3.93, y, 0), (2.32, 2.969, 1.213), "panel", rim="alloy")
            s.block((side * 6.139, y, 0), (.216, 2.81, .264), "stripe", rim="alloy")
            for sign in SIDES:
                s.barrel((side * 6.233, y, .631 * sign),
                         [(-2.887, .119), (-2.616, .145), (-2.377, .116),
                          (2.377, .116), (2.616, .145), (2.887, .119)],
                         ["alloy", "steel", "copper", "steel", "alloy"], count=10)
                for k in range(5):
                    fy = y - 1.905 + k * .948
                    s.loft([(-.193, 1.391, .851, 0), (-.125, 1.476, .966, 0),
                            (.125, 1.476, .966, 0), (.193, 1.391, .851, 0)],
                           ["alloy", "seal", "alloy"], at=(side * 4.51, fy, sign * 2.051),
                           profile=OCTAGON)
                # Each fin runs into the base and a raised protective cap.
                s.loft([(-2.972, 1.33, .751, sign * 2.37), (-2.344, 1.572, .411, sign * 3.058),
                        (2.344, 1.572, .411, sign * 3.058), (2.972, 1.33, .751, sign * 2.37)],
                       ["frame", "paint", "frame"], at=(side * 4.51, y, 0), profile=OCTAGON)
    return s


def escort():
    s = Airframe("escort", "gunmetal")
    s.palette.update(paint="5b6b78", stripe="b17c4e", glass="152939", light="87b9c7")
    carrier = s.fuselage([(-6.22, 2.584, .858, -.342), (-5.72, 3.06, 1.087, -.32),
                          (-4.35, 3.43, 1.221, -.34), (-2.138, 3.621, 1.217, -.336),
                          (1.75, 3.574, 1.175, -.362), (3.559, 3.404, 1.15, -.375),
                          (5.638, 3.173, .984, -.355), (7.159, 2.833, .838, -.354),
                          (7.714, 2.529, .722, -.361)],
                         stripe=(2, 3), bands={0: "frame", 7: "alloy"}, joints=(2, 3, 4, 5, 6),
                         stern=(.21, "undercoat", "frame"))
    # A flat recovery deck on the starboard side is free of masts, guns
    # and vertical fittings from the threshold back to the stern.
    s.block((1.273, -.471, .691), (1.349, 5.913, .289), "frame", rim="alloy")
    s.block((1.273, -.763, .973), (1.187, 5.316, .041), "seal", rim="frame")
    for x in (.235, 2.305):
        s.block((x, -.952, 1.014), (.034, 4.882, .016), "ceramic")
        for i in range(8):
            s.block((x + (.091 if x < 1 else -.091), -5.631 + i * 1.18, 1.021),
                    (.036, .173, .011), "light")
    for i in range(5):
        s.block((1.273, -4.928 + i * 1.427, 1.017), (.026, .411, .014), "steel")
    for k in range(5):
        s.block((.596 + .336 * k, 3.899, 1.017), (.061, .284, .014), "alloy")
    s.loft([(-5.341, .639, .599, .649), (-3.393, 1.248, .738, .812),
            (-1.377, 1.277, .871, .991), (.823, 1.219, .867, .95),
            (2.373, .881, .627, .798), (3.687, .641, .458, .637)],
           ["frame", "panel", "paint", "paint", "alloy"], at=(-1.432, 0, 0), joints=(1, 3))
    bridge(s, (-1.412, -.752, 1.638), (1.014, 1.467, .831))
    s.loft([(1.388, .493, .571, 0), (2.042, .34, .387, -.148),
            (2.583, .24, .23, -.229), (3.149, .091, .12, -.39)],
           ["alloy", "frame", "steel"], at=(-1.541, -2.342, 0),
           axis="z", profile=OCTAGON, ends=("frame", "red"))
    for side in SIDES:
        s.drive((side * 2.28, -6.854, -.2), 1.047, 3.27, intake=False)
        edge = 0 if side > 0 else 16
        carrier.cover((2.15, 2.85, edge - 1.75, edge + 1.49), h=.033, catches=True)
        carrier.cover((3.09, 3.92, edge - 1.47, edge + 1.47), "undercoat", .033, slots=7)
        carrier.cover((4.11, 4.9, edge - 1.47, edge + 1.47), h=.033, catches=True)
        s.duct((side * 1.493, 7.918, -.303), (.735, .634, .413), color="panel", vanes=4)
    carrier.cover((6.08, 6.827, 6.82, 9.18), h=.043, catches=True)
    carrier.cover((2.297, 3.753, 22.691, 25.309), "alloy", .049, slots=8)
    return s


def convoy():
    for make in (colony_transport, cruiser, dreadnought, escort):
        yield make()
