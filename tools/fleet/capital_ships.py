"""Boss hulls with their permanent structure and sockets for removable parts.

Coordinates correspond to BossEncounter's flight rig in metres. The second
coordinate points forward here, opposite to the pursuing camera's local +Z.
"""

from build_fleet import SIDES
from command_fleet import bridge
from flight_geometry import Airframe, CHINE, OCTAGON, ellipse
from flight_panels import Surface


BATTERIES = ((22, -27, 9), (38, -5, 13), (54, 17, 17))


def girder(s, side, sections, finishes, *, joints=(), profile=CHINE):
    """A continuous beam. Stations give span, aft, bow, rise and half depth."""
    points = [(x * side, (b - a) / 2, h, z, (b + a) / 2) for x, a, b, z, h in sections]
    if side < 0:
        points.reverse()
        finishes = finishes[::-1]
        joints = tuple(len(points) - 1 - j for j in joints)
    skin = s.loft(points, finishes, axis="x", profile=profile, joints=joints)
    if side < 0:
        return Surface(s, skin.rows[::-1], True)
    return skin


def saddle(s, at, scale=1):
    """The bearing below each pivot stays with the hull after detachment."""
    tiers = [(-3.581, 3.261, 3.874, .117), (-2.949, 3.855, 4.162, .191),
             (-2.629, 3.89, 4.204, .225), (-2.49, 3.852, 4.176, .234),
             (-2.312, 3.718, 4.103, .238), (-1.347, 3.539, 3.892, .261),
             (-.831, 3.199, 3.433, .125), (-.748, 3.155, 3.384, .116),
             (-.589, 3.113, 3.212, .111)]
    casing = s.loft([(z, x * scale, y, shift) for z, x, y, shift in tiers],
                    ["frame", "alloy", "seal", "alloy", "panel", "paint", "alloy", "frame"],
                    axis="z", at=at, profile=ellipse(24, .779))
    for sector in (0, 6, 12, 18):
        casing.stamp((4.091, 4.864, sector - .573, sector + .573), "stripe", .046)
    s.barrel(at, [(-.89, 2.981), (-.569, 2.981), (-.379, 2.839), (-.315, 2.827),
                  (-.126, 2.718), (.014, 2.682)], ["seal", "alloy", "copper", "frame", "alloy"],
             count=32, axis="z", ends=("frame", "seal"))


def mast_seat(s, side, z):
    """Flat foundations under the two ray-mounted rotating sensor masts."""
    s.loft([(-.888, 2.331, 2.675, .184), (-.451, 2.311, 2.636, .16),
            (-.134, 2.155, 2.431, .127), (0, 2.137, 2.417, .12)],
           ["frame", "panel", "steel"], at=(side * 8, 0, z), axis="z",
           profile=OCTAGON, ends=("frame", "frame"))


def portholes(surface, start, end, meridian, count, h):
    """Dark recessed bay with occasional lit panes, on a flat side section."""
    surface.cover((start, end, meridian - 1.142, meridian + 1.142), "frame", h)
    for k in range(count):
        step = (end - start) * .845 / count
        a = start + step * (k + .277) + (end - start) * .061
        lamp = "light" if k % 5 == 2 else "glass"
        surface.stamp((a, a + .567 * step, meridian - .563, meridian + .017), lamp, 1.315 * h)


def louvres(s, at, w, depth, h, count, side=0):
    """An armoured grille on the transom or on an outboard end cap."""
    first = len(s.vertices)
    s.duct((0, 0, 0), (w, -depth, h), color="undercoat", lip="frame")
    for i in range(count):
        x = 1.245 * w * ((i + .5) / count - .5)
        s.loft([(.089 * depth, .069 * w / count, .477 * h, 0),
                (.161 * depth, .152 * w / count, .486 * h, 0),
                (.361 * depth, .087 * w / count, .474 * h, 0)],
               ["alloy", "frame"], profile=OCTAGON, at=(x, 0, 0), ends=("steel", "seal"))
    u, v, height = at
    for j in range(first, len(s.vertices)):
        x, y, z = s.vertices[j]
        if side:
            x, y = -side * y, side * x
        s.vertices[j] = (x + u, y + v, z + height)


def siege():
    s = Airframe("siege", "rescue")
    s.palette.update(paint="a95b35", stripe="c79c69", panel="8a5033", undercoat="673e2e",
                     frame="323737", alloy="575c5b", glass="14232a", light="a9c8c1", jet="a9cfdf")
    hull = s.fuselage([(-12.286, 10.551, 3.341, -.883), (-11.54, 12.406, 4.103, -.806),
                       (-8.822, 14.231, 4.912, -.213), (-3.561, 15.106, 5.319, -.011),
                       (2.133, 15.248, 5.829, .037), (9.818, 14.42, 5.302, -.264),
                       (14.165, 12.619, 4.46, -.353), (18.827, 9.176, 3.351, -.741),
                       (19.509, 8.549, 3.113, -.752)],
                      stripe=(3, 4, 5), bands={0: "frame", 1: "undercoat", 7: "alloy"},
                      joints=(2, 3, 4, 5, 6))
    hull.cover((5.119, 5.901, 6.499, 9.501), "frame", .153, slots=6)
    hull.cover((3.117, 4.723, 22.481, 25.519), "frame", .213, slots=8)
    # The lowered pilothouse shares a sloping armoured glacis with the
    # core housing. Leave both mast foundations on uninterrupted deck.
    upper = s.fuselage([(-10.246, 4.81, 2.347, 4.212), (-7.418, 5.238, 2.563, 4.399),
                        (-3.146, 5.699, 2.838, 4.546), (2.607, 5.859, 3.116, 4.891),
                        (6.897, 7.008, 3.537, 4.807), (10.638, 6.875, 2.267, 4.308),
                        (13.572, 5.457, 1.784, 3.728)],
                       bands={0: "frame", 1: "panel", 5: "frame"}, joints=(2, 4))
    upper.cover((1.176, 1.932, 6.556, 9.444), "alloy", .143, slots=5)
    upper.number((2.142, 2.811, 9.026, 6.973), "68", "ceramic", .061)
    bridge(s, (0, 6.173, 8.079), (5.132, 3.693, 1.837))
    s.duct((0, 19.746, -.852), (6.164, .698, 1.651), color="panel")
    louvres(s, (0, -12.892, -1.569), 4.867, 1.492, 1.806, 11)
    for side in SIDES:
        mast_seat(s, side, 6.013)
        rim = 0 if side > 0 else 16
        # Each outboard engine runs under its own longitudinal beam. The
        # inner seat grows up from the beam over the drive throat.
        frame = s.loft([(-15.973, 2.864, 1.719, 5.16), (-14.966, 3.473, 2.189, 4.977),
                        (-12.414, 3.664, 2.931, 4.506), (-8.346, 4.129, 3.617, 3.411),
                        (-2.309, 4.663, 3.977, 2.219), (5.172, 4.871, 3.642, 1.456),
                        (10.078, 4.109, 2.636, .651), (13.517, 2.794, 1.783, .079)],
                       ["frame", "panel", "alloy", "paint", "panel", "frame", "alloy"],
                       at=(side * 18.479, 0, 0), joints=(2, 3, 5))
        frame.cover((3.126, 3.913, 6.163, 9.837), "frame", .116, slots=7)
        portholes(frame, 3.084, 3.918, rim, 6, .094)
        root = girder(s, side,
                      [(10.717, -12.997, 13.549, .046, 3.772),
                       (14.584, -13.686, 13.39, .43, 4.051),
                       (18.632, -13.988, 12.475, .574, 3.519),
                       (21.886, -12.296, 11.169, -.311, 2.912),
                       (23.763, -9.577, 9.826, -.473, 2.548)],
                      ["undercoat", "paint", "frame", "alloy"], joints=(1, 3))
        root.cover((1.109, 1.832, 22.984, 25.016), "alloy", .167, catches=True)
        s.drive((side * 22.048, -17.08, -.931), 2.398, 10.846,
                color="frame", accent="panel", intake=False, sides=36)
        s.loft([(-14.479, 1.995, 1.839, 1.495), (-12.826, 2.382, 2.307, 1.289),
                (-9.481, 2.872, 3.416, .454), (-4.626, 2.818, 3.266, .016),
                (.918, 2.354, 2.578, -.413)],
               ["seal", "undercoat", "paint", "frame"], at=(side * 21.356, 0, 0),
               profile=OCTAGON, joints=(2,))
        outer = girder(s, side, [(17.482, -4.991, 13.401, 2.823, 2.831),
                                 (22.173, -3.981, 12.98, 2.744, 2.98),
                                 (25.08, -3.497, 12.061, 2.517, 3.034),
                                 (27.672, -2.961, 11.769, 2.453, 3.517),
                                 (30.281, -2.797, 11.124, 2.638, 3.539),
                                 (33.01, -1.031, 9.44, 2.609, 3.034),
                                 (34.182, .129, 8.473, 2.539, 2.467)],
                        ["frame", "alloy", "panel", "paint", "paint", "undercoat"], joints=(2, 4))
        outer.cover((1.174, 2.739, 14.611, 17.389), "frame", .127, slots=6)
        outer.cover((1.129, 1.904, 6.349, 9.651), "alloy", .153, catches=True)
        outer.stamp((4.663, 4.909, 5.152, 10.464), "stripe", .077)
        louvres(s, (34.771 * side, 4.29, 2.531), 3.742, 1.326, 1.661, 7, side)
        louvres(s, (18.479 * side, -16.467, 5.094), 2.538, 1.068, 1.381, 6)
        # A rear collar behind each removable generator gives its socket
        # a complete bulkhead, including after the generator breaks away.
        s.loft([(-13.642, 4.633, 4.588, -.089), (-12.941, 4.886, 4.917, -.117),
                (-11.363, 4.967, 5.061, -.092), (-8.89, 4.338, 4.249, -.136)],
               ["seal", "alloy", "panel"], at=(side * 11, 0, 0), profile=OCTAGON,
               ends=("frame", "seal"))
        saddle(s, (side * 19, -14, 10), .889)
        saddle(s, (side * 30, 4, 8))
    return s


def well(s, at, r=4.306):
    """Permanent receiver for a removable aft pod. The return flange is
    deliberately visible behind its mating ring when the pod is gone.
    """
    s.loft([(.556, .557 * r, .557 * r, 0), (.418, .627 * r, .627 * r, 0),
            (.279, .684 * r, .684 * r, 0), (-.492, .767 * r, .767 * r, 0),
            (-.628, .844 * r, .844 * r, 0), (-.628, .946 * r, .946 * r, 0),
            (-.244, 1.044 * r, 1.044 * r, 0), (.411, 1.119 * r, 1.119 * r, 0),
            (1.181, 1.146 * r, 1.146 * r, 0), (2.026, 1.111 * r, 1.111 * r, 0),
            (4.083, 1.074 * r, 1.074 * r, 0), (6.171, .849 * r, .849 * r, 0)],
           ["seal", "copper", "rubber", "alloy", "frame", "steel", "panel",
            "frame", "undercoat", "panel", "frame"],
           at=at, profile=ellipse(32, .882), ends=("seal", "frame"))


def platforms(s):
    for side in SIDES:
        for x, y, z in BATTERIES:
            saddle(s, (x * side, y, z))


def cruiser():
    s = Airframe("cruiser", "gunmetal")
    s.palette.update(paint="556575", panel="485764", undercoat="384554",
                     stripe="a27040", steel="8d989e", ceramic="beb7a5", light="cda770")
    # Twin bows merge into a common aft citadel around the optical carriage.
    hull = s.fuselage([(-33.842, 11.67, 5.561, -.151), (-31.228, 14.461, 6.578, .078),
                       (-22.598, 16.73, 7.421, .209), (-12.704, 17.561, 7.747, .397),
                       (-2.581, 17.49, 7.815, .446), (7.336, 17.419, 7.708, .644),
                       (16.692, 15.337, 6.764, .71), (22.687, 13.086, 5.789, .453),
                       (28.044, 9.498, 4.681, .297), (32.367, 6.246, 3.871, .096)],
                      bands={0: "frame", 2: "panel", 5: "panel", 8: "frame"},
                      joints=(1, 2, 3, 4, 5, 6, 7, 8))
    hull.cover((1.208, 1.816, 22.853, 25.147), "frame", .158, slots=7)
    hull.cover((4.166, 5.776, 22.23, 25.77), "undercoat", .184, catches=True)
    # Sloped carriage ends directly under the independently destructible lens.
    neck = s.fuselage([(-45.475, 2.147, .849, 6.439), (-44.919, 2.795, 1.163, 6.312),
                       (-41.368, 3.412, 1.829, 5.722), (-38.391, 4.426, 2.851, 4.782),
                       (-33.822, 5.124, 3.716, 4.339), (-26.491, 5.89, 4.219, 4.157),
                       (-19.671, 6.044, 3.841, 4.834), (-10.526, 5.17, 3.167, 5.634),
                       (1.918, 4.495, 2.877, 6.261), (12.94, 3.996, 2.235, 6.367),
                       (18.62, 3.601, 1.639, 6.212)],
                      stripe=(4, 5), bands={0: "frame", 1: "alloy", 3: "panel", 7: "panel"},
                      joints=(2, 3, 5, 6, 7, 8))
    neck.cover((4.158, 4.794, 6.332, 9.668), "undercoat", .198, slots=9)
    neck.cover((7.169, 7.86, 6.34, 9.66), "alloy", .163, catches=True)
    neck.number((6.239, 6.717, 9.377, 6.623), "12", "ceramic", .073)
    bridge(s, (0, 10.838, 8.946), (4.328, 5.267, 1.975))
    well(s, (0, -34, -3))
    for side in SIDES:
        j = 0 if side > 0 else 16
        x = 9.089 * side
        prow = s.fuselage([(6.718, 5.96, 4.44, .672), (14.511, 7.887, 6.109, .413),
                           (22.817, 8.052, 6.632, .239), (30.214, 7.643, 6.368, .217),
                           (38.451, 6.853, 5.911, .128), (46.158, 5.682, 4.437, -.116),
                           (52.168, 3.632, 2.873, -.631), (54.603, 2.411, 1.939, -.766),
                           (55.071, 2.066, 1.626, -.846)],
                          at=(x, 0, 0), stripe=(2, 3, 4),
                          bands={1: "panel", 5: "panel", 7: "alloy"}, joints=(1, 2, 3, 4, 5, 6))
        prow.cover((2.145, 2.872, 6.429, 9.571), "undercoat", .174, slots=8)
        prow.cover((4.058, 4.821, 6.62, 9.38), "panel", .182, catches=True)
        prow.stamp((3.151, 3.774, 7.122, 8.878), "stripe", .081)
        prow.cover((4.061, 4.912, 22.882, 25.118), "frame", .212, slots=6)
        portholes(prow, 3.177, 3.874, j, 8, .122)
        portholes(prow, 4.113, 4.851, j, 7, .119)
        s.duct((x, 55.489, -.844), (1.968, .882, 1.311), color="frame")
        s.fuselage([(-38.591, 4.986, 4.959, .108), (-37.47, 5.332, 5.624, .022),
                    (-34.747, 5.871, 6.196, .071), (-26.681, 6.064, 6.595, .164),
                    (-19.586, 5.773, 5.416, .19)], at=(12 * side, 0, 0), joints=(1, 2, 3),
                   bands={0: "alloy", 2: "panel"})
        well(s, (side * 12, -40, 0))
        s.drive((side * 6.272, -38.338, -4.416), 2.103, 9.719, intake=False, sides=28,
                color="frame", accent="copper")
        mast_seat(s, side, 8.744)
        # Two transverse trusses have broad roots and converge on the outer
        # longitudinal sponson. The aft boom also shelters the drive intakes.
        beam = girder(s, side, [(11.786, -34.341, -12.754, .364, 5.79),
                              (16.692, -34.825, -13.675, .656, 5.925),
                              (21.967, -33.969, -15.069, 1.419, 5.399),
                              (25.388, -32.42, -16.197, 1.682, 4.615),
                              (27.776, -29.609, -18.534, 1.618, 3.949)],
                      ["alloy", "panel", "paint", "undercoat"], joints=(1, 2, 3))
        beam.cover((1.177, 1.864, 23.371, 24.629), "frame", .158, slots=7)
        louvres(s, (side * 28.198, -24.203, 1.598), 4.017, 1.178, 2.798, 8, side)
        s.drive((side * 22.334, -36.019, -.393), 2.841, 9.323,
                intake=False, color="frame", accent="stripe", sides=28)
        mid = girder(s, side, [(9.318, -15.457, 8.957, 3.012, 4.283),
                            (15.621, -15.34, 9.427, 3.459, 4.441),
                            (22.907, -14.856, 8.106, 4.531, 4.293),
                            (29.287, -13.238, 6.953, 5.916, 4.029),
                            (34.194, -12.544, 4.872, 6.989, 3.992),
                            (38.067, -12.181, 3.864, 7.199, 3.774),
                            (42.172, -10.479, 2.569, 7.257, 3.126),
                            (43.37, -8.862, .179, 7.437, 2.662)],
                     ["frame", "panel", "paint", "undercoat", "panel", "paint", "frame"], joints=(2, 3, 4, 5))
        mid.cover((2.147, 2.573, 6.128, 9.872), "panel", .173, catches=True)
        mid.stamp((2.644, 2.813, 5.986, 10.014), "stripe", .132)
        mid.cover((3.11, 4.86, 15.376, 16.624), "alloy", .159, slots=9)
        louvres(s, (side * 43.864, -4.249, 7.369), 3.169, 1.162, 1.816, 6, side)
        outer = girder(s, side, [(11.451, 4.172, 32.898, 2.958, 4.416),
                              (18.416, 5.372, 31.733, 3.968, 4.781),
                              (27.247, 6.48, 30.424, 5.796, 4.797),
                              (33.648, 7.479, 29.738, 7.495, 4.325),
                              (42.621, 8.893, 27.379, 9.28, 4.188),
                              (49.637, 9.37, 25.827, 10.792, 3.953),
                              (54.294, 9.694, 24.321, 11.119, 3.819),
                              (57.893, 11.157, 22.837, 11.383, 3.118),
                              (58.391, 11.867, 22.151, 11.377, 2.848)],
                       ["frame", "panel", "undercoat", "paint", "paint", "panel", "paint", "frame"],
                       joints=(1, 2, 3, 4, 5, 6))
        outer.cover((1.196, 2.716, 6.851, 9.149), "frame", .191, slots=10)
        outer.cover((3.097, 3.844, 6.282, 9.718), "panel", .182, catches=True)
        outer.cover((4.157, 4.879, 15.049, 16.951), "panel", .136, slots=8)
        outer.stamp((4.689, 4.901, 5.951, 10.049), "stripe", .131)
        outer.cover((3.196, 4.698, 23.324, 24.676), "undercoat", .223, slots=12)
        outer.stamp((6.748, 6.967, 3.762, 4.673), "green" if side > 0 else "red", .089)
        # Tie the two widest terraces together in the direction of travel.
        spine = s.fuselage([(-13.977, 2.071, 2.019, 4.764), (-10.371, 2.822, 3.216, 5.228),
                            (2.541, 3.131, 3.532, 6.418), (10.772, 3.174, 3.665, 7.482),
                            (19.062, 2.962, 3.486, 8.249), (28.98, 2.471, 2.958, 8.147),
                            (31.361, 1.858, 2.264, 8.003)],
                           at=(side * 30.539, 0, 0), bands={0: "frame", 2: "panel", 5: "alloy"}, joints=(2, 3, 5))
        spine.cover((2.131, 2.822, 6.319, 9.681), "undercoat", .133, slots=5)
        louvres(s, (side * 30.539, -14.476, 4.764), 1.928, 1.147, 1.544, 5)
        s.duct((side * 30.539, 31.817, 7.961), (1.682, 1.096, 1.546), color="frame")
    platforms(s)
    return s


def carrier_pod(s, side, index):
    """Longitudinal drive module under each step of the carrier wing."""
    x, y, z = BATTERIES[index]
    z -= 6.09
    x *= side
    shape = ellipse(32, .621)
    pod = s.fuselage([(-8.746, 3.943, 3.08, -.083), (-8.268, 4.618, 3.569, -.018),
                      (-6.897, 5.038, 3.741, .023), (-3.884, 5.642, 3.903, .056),
                      (2.791, 5.71, 4.021, .137), (6.151, 5.597, 3.922, .148),
                      (11.721, 5.138, 3.598, .273), (15.186, 4.213, 2.934, .277),
                      (17.928, 3.036, 2.138, .129), (18.869, 2.462, 1.694, .104)],
                     bands={0: "frame", 1: "alloy", 2: "panel", 5: "panel", 8: "alloy"},
                     stripe=(3, 4, 6, 7), profile=shape, at=(x, y, z), joints=(2, 3, 4, 5, 6, 7))
    meridian = 0 if side > 0 else 16
    portholes(pod, 3.165, 3.913, meridian, 7, .137)
    pod.cover((5.127, 5.817, 6.333, 9.667), "undercoat", .113, slots=6)
    pod.cover((6.142, 6.844, 6.493, 9.507), "panel", .131, catches=True)
    pod.stamp((7.201, 7.648, 7.417, 8.583), "stripe", .106)
    s.duct((x, y + 19.48, z + .067), (2.417, 1.249, 1.217), color="frame")
    if index == 0:
        # The coolant connections occupy the upper transom of the inboard pair.
        well(s, (side * 21, -36, 2))
        s.fuselage([(-34.583, 2.716, 1.829, -4.436), (-32.614, 3.463, 2.821, -3.626),
                    (-27.981, 4.271, 3.754, -2.116), (-24.631, 4.613, 4.167, -.438),
                    (-18.621, 3.971, 3.924, .541), (-16.087, 3.461, 3.173, .74)],
                   at=(x, 0, 0), bands={0: "frame", 1: "panel", 4: "undercoat"}, joints=(2, 4))
        outlet, radius = (x, -36.124, -4.893), 2.673
    else:
        outlet, radius = (x, y - 10.684, z - .137), 3.265
    s.drive(outlet, radius, 11.707, color="panel", accent="stripe", intake=False, sides=32)


def hydra():
    s = Airframe("hydra", "cryo")
    s.palette.update(paint="a3b1b3", panel="8999a0", undercoat="697d86",
                     stripe="42628b", steel="8798a0", ceramic="bbc5c2", light="86bacf", jet="9fd5e4")
    hull = s.fuselage([(-34.722, 9.74, 4.921, -.163), (-33.207, 12.056, 5.318, -.024),
                       (-29.588, 14.527, 6.012, .161), (-20.624, 16.072, 6.433, .248),
                       (-8.898, 16.277, 6.65, .392), (2.451, 16.363, 6.618, .491),
                       (12.873, 16.178, 6.354, .626), (24.17, 14.631, 5.988, .548),
                       (31.01, 12.608, 5.377, .336), (36.441, 9.749, 4.467, .074),
                       (40.729, 6.571, 3.117, -.137), (41.716, 5.689, 2.783, -.119)],
                      stripe=(6, 7, 8), bands={0: "frame", 1: "alloy", 3: "panel", 9: "panel", 10: "frame"},
                      joints=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10))
    hull.cover((6.176, 6.899, 6.073, 9.927), "panel", .207, slots=11)
    hull.number((7.104, 7.836, 9.189, 6.811), "86", "undercoat", .092)
    hull.cover((2.144, 2.783, 22.487, 25.513), "undercoat", .217, slots=8)
    hull.cover((4.098, 5.643, 22.389, 25.611), "panel", .204, catches=True)
    s.duct((0, 42.261, -.172), (5.248, 1.218, 1.469), color="panel")
    well(s, (0, -35, -2))
    roof = s.fuselage([(-45.172, 3.873, 1.116, 6.933), (-44.544, 4.331, 1.34, 6.836),
                       (-40.933, 5.195, 1.964, 6.27), (-35.717, 6.341, 3.027, 5.551),
                       (-31.976, 7.834, 3.289, 5.326), (-24.342, 8.262, 3.461, 5.417),
                       (-18.361, 8.19, 3.478, 5.724), (-10.188, 7.739, 3.514, 5.728),
                       (-4.197, 5.284, 2.461, 5.562), (3.317, 4.198, 1.894, 5.45)],
                      bands={0: "alloy", 1: "frame", 2: "undercoat", 3: "panel", 6: "panel"},
                      stripe=(4, 5), joints=(2, 3, 4, 5, 6, 7, 8))
    roof.cover((3.213, 3.862, 6.493, 9.507), "undercoat", .159, slots=5)
    roof.cover((5.124, 5.912, 6.351, 9.649), "alloy", .171, catches=True)
    bridge(s, (0, -13.736, 9.137), (5.61, 4.878, 2.232))
    for side in SIDES:
        portholes(hull, 7.147, 7.916, 0 if side > 0 else 16, 7, .122)
        mast_seat(s, side, 7.511)
        s.drive((side * 9.328, -37.647, -1.128), 3.264, 13.441,
                color="frame", accent="stripe", intake=False, sides=32)
        # Stepped semi-span bulkheads connect adjacent carrier pods. Each
        # section shares both ribs at the inside and outside corners.
        inner = girder(s, side, [(9.262, -32.277, 24.887, .243, 5.394),
                              (14.104, -32.762, 24.078, 1.028, 5.252),
                              (19.571, -31.617, 23.994, 1.893, 4.877),
                              (24.19, -29.116, 23.582, 2.297, 4.431),
                              (26.362, -25.591, 22.106, 2.712, 4.083),
                              (27.346, -20.94, 19.176, 3.361, 3.681)],
                       ["frame", "panel", "paint", "paint", "undercoat"], joints=(1, 2, 3, 4))
        inner.cover((2.143, 2.84, 7.115, 8.583), "frame", .171, slots=6)
        inner.cover((2.136, 2.903, 5.418, 6.871), "panel", .187, catches=True)
        inner.cover((2.178, 2.817, 21.939, 23.989), "undercoat", .204, slots=6)
        inner.stamp((3.206, 3.793, 6.285, 9.761), "stripe", .131)
        mid = girder(s, side, [(16.419, -16.849, 19.549, 2.699, 3.449),
                             (23.081, -15.926, 19.92, 3.421, 3.785),
                             (28.456, -14.778, 18.723, 4.621, 4.018),
                             (31.083, -13.615, 17.679, 5.168, 4.15),
                             (35.71, -11.669, 16.467, 6.052, 4.037),
                             (39.64, -10.143, 15.732, 6.484, 3.469)],
                      ["undercoat", "frame", "panel", "paint", "undercoat"], joints=(1, 2, 3, 4))
        mid.cover((2.179, 2.806, 6.287, 9.713), "alloy", .119, catches=True)
        mid.cover((3.091, 3.772, 15.281, 16.719), "undercoat", .132, slots=6)
        mid.stamp((3.225, 3.509, 6.036, 9.964), "stripe", .121)
        outer = girder(s, side, [(25.317, 3.609, 26.034, 4.166, 3.832),
                               (31.613, 3.832, 26.631, 5.621, 3.968),
                               (37.935, 4.662, 27.424, 6.818, 4.277),
                               (42.642, 5.382, 27.77, 7.898, 4.196),
                               (46.163, 6.432, 28.049, 8.951, 3.928),
                               (50.617, 8.041, 28.071, 10.002, 3.908),
                               (55.551, 10.295, 27.017, 10.81, 3.039)],
                        ["frame", "panel", "paint", "paint", "panel", "undercoat"], joints=(1, 2, 3, 4, 5))
        outer.cover((3.093, 3.817, 6.367, 9.633), "undercoat", .171, slots=6)
        outer.stamp((4.207, 4.677, 6.048, 9.952), "stripe", .121)
        outer.cover((3.297, 4.672, 23.337, 24.663), "panel", .153, catches=True)
        for i in range(len(BATTERIES)):
            carrier_pod(s, side, i)
    platforms(s)
    return s


def nyx():
    s = Airframe("nyx", "nyx")
    s.palette.update(paint="484764", panel="3e3c53", undercoat="343241",
                     alloy="5d5b69", steel="7b7785", stripe="734e68", light="cc92ca", jet="bba4dc")
    # One folded skin crosses the complete span. A shallow centre slot
    # keeps the prism visible above the dark trailing edge in a bank.
    sections = [(0, 43.177, -34.551, -.821, 5.614), (4.75, 42.091, -34.918, -.53, 5.49),
                (9.772, 40.824, -34.169, .171, 5.174), (13.611, 39.893, -34.078, 1.054, 4.729),
                (16.416, 39.217, -34.219, 1.74, 4.412), (19.417, 38.947, -35.124, 2.513, 4.167),
                (22.624, 38.688, -34.84, 3.51, 4.081), (25.421, 38.417, -32.016, 4.225, 3.894),
                (28.18, 38.163, -27.837, 4.96, 3.648), (33.141, 37.726, -20.893, 6.251, 3.338),
                (38.692, 37.307, -13.498, 7.96, 3.164), (42.184, 37.026, -8.65, 8.792, 2.931),
                (45.886, 36.738, -3.08, 9.596, 2.744), (49.272, 36.487, 2.046, 10.465, 2.496),
                (54.433, 36.011, 9.497, 11.918, 2.359), (57.813, 34.773, 14.004, 12.515, 2.034),
                (59.047, 33.12, 15.927, 12.731, 1.716), (60.0, 29.449, 19.118, 12.933, 1.328)]
    profile = [(0, .017), (.008, .153), (.032, .326), (.053, .46), (.091, .579),
               (.166, .752), (.206, .803), (.217, .791), (.225, .821),
               (.361, .951), (.445, 1), (.568, .954), (.597, .902), (.612, .894),
               (.699, .847), (.788, .761), (.856, .713), (.92, .547), (.952, .478),
               (.993, .32), (1, .265), (1, -.367), (.983, -.447), (.947, -.578),
               (.847, -.761), (.701, -.877), (.459, -.931), (.217, -.769),
               (.09, -.539), (.028, -.317), (.006, -.131)]
    def skin(side, i, j):
        if i == 16 and j in (3, 4):
            return "green" if side > 0 else "red"
        if j in (0, 1, 28, 29):
            return "alloy"
        if j in (6, 12, 20, 21):
            return "seal"
        if j in (18, 19, 22, 23):
            return "frame"
        if j == 3 or (i in (3, 11) and j in (8, 9, 10)):
            return "stripe"
        if i in (4, 9, 14) and j in (13, 14, 15, 16):
            return "undercoat"
        if i in (1, 6, 7, 12, 16) or j in (22, 23, 28):
            return "panel"
        return "paint"
    wing = s.flying_wing(sections, profile, skin, smooth=False)
    # The spine is tapered at both ends and carries the actual prism bearing.
    spine = s.fuselage([(-14.183, 3.062, 1.879, 4.295), (-12.938, 4.016, 2.608, 4.86),
                        (-11.431, 5.124, 3.366, 5.437), (-6.593, 5.473, 4.13, 5.726),
                        (2.461, 5.109, 4.518, 5.61), (9.823, 4.891, 4.027, 5.003),
                        (17.717, 3.972, 3.57, 4.247), (26.891, 2.927, 2.861, 3.158),
                        (38.871, 1.984, 1.379, 1.719), (42.331, 1.173, .808, .659)],
                       profile=OCTAGON, bands={0: "alloy", 1: "frame", 3: "panel", 7: "panel", 8: "alloy"},
                       stripe=(5, 6), joints=(1, 2, 3, 4, 5, 6, 7))
    spine.cover((3.142, 3.887, 4.248, 5.752), "frame", .142, slots=7)
    spine.cover((6.147, 6.869, 4.042, 5.958), "panel", .131, catches=True)
    s.cockpit((0, 12.497, 8.042), (3.361, 7.872, 2.199), faceted=True, panes=True, rake=-.238)
    well(s, (0, -15, 8))
    for side in SIDES:
        panel = wing[side]
        panel.cover((4.127, 5.772, 9.112, 10.938), "undercoat", .138, slots=7)
        panel.stamp((6.671, 6.941, 8.217, 11.859), "alloy", .118)
        panel.cover((8.096, 8.928, 13.198, 15.835), "panel", .126, catches=True)
        panel.cover((9.127, 10.871, 9.133, 10.933), "undercoat", .133, slots=6)
        panel.cover((12.112, 13.627, 8.151, 10.182), "panel", .129, catches=True)
        panel.cover((7.277, 9.531, 24.018, 25.897), "frame", .193, slots=9)
        panel.cover((12.088, 13.721, 24.148, 25.616), "undercoat", .183, slots=5)
        # Low, tapered fairings absorb the bearing height into the wing.
        for x, y, z in BATTERIES:
            s.fuselage([(-5.18, 2.479, 1.263, -4.266), (-3.982, 3.887, 1.677, -4.037),
                        (-1.926, 4.467, 1.966, -3.851), (2.628, 4.491, 2.071, -3.692),
                        (6.647, 3.576, 1.884, -3.697), (10.31, 2.039, 1.178, -3.588),
                        (12.093, 1.117, .728, -3.609)],
                       at=(side * x, y, z), profile=OCTAGON,
                       bands={0: "frame", 1: "undercoat", 3: "panel", 5: "frame"}, joints=(2, 4))
        well(s, (12 * side, -35, 2))
        s.fuselage([(-34.168, 4.581, 3.93, 1.777), (-31.541, 5.631, 4.367, 1.803),
                    (-24.128, 5.944, 4.482, 1.654), (-14.361, 5.612, 3.775, 1.718),
                    (-5.319, 4.793, 3.198, 1.619)],
                   at=(12 * side, 0, 0), bands={0: "frame", 2: "panel"}, joints=(1, 2, 3))
        s.drive((side * 5.219, -37.137, -1.016), 2.646, 10.851, intake=False,
                color="undercoat", accent="stripe", sides=28)
        s.drive((side * 17.858, -36.984, -.491), 2.038, 9.214, intake=False,
                color="undercoat", accent="alloy", sides=28)
        mast_seat(s, side, 5.412)
    platforms(s)
    return s


def ark():
    s = Airframe("ark", "tide")
    s.palette.update(paint="416773", panel="355763", undercoat="2b4751",
                     stripe="bcab7e", ceramic="b0ab99", steel="78948e", light="91bdaf", jet="78d3c3")
    # Three buoyant pressure hulls, the two outer ones enclosing ballast
    # fittings. A recessed upper deck carries the roots of the pale vanes.
    hull = s.fuselage([(-34.39, 8.924, 5.718, .137), (-32.194, 11.814, 6.728, .286),
                       (-27.019, 13.077, 6.877, .366), (-16.647, 14.316, 7.173, .593),
                       (-4.528, 14.849, 7.244, .627), (6.214, 14.911, 7.172, .768),
                       (19.479, 14.621, 6.749, .617), (26.883, 13.42, 6.491, .552),
                       (33.789, 10.256, 5.117, -.051), (39.779, 6.14, 3.183, -.68),
                       (41.427, 3.732, 2.259, -.81)],
                      stripe=(3, 4, 5, 6, 7, 8), bands={0: "frame", 1: "panel", 7: "panel", 9: "alloy"},
                      joints=(1, 2, 3, 4, 5, 6, 7, 8), profile=ellipse(36, .767))
    hull.cover((3.218, 3.74, 25.893, 28.107), "undercoat", .174, slots=8)
    hull.cover((6.186, 6.804, 7.227, 10.773), "panel", .192, catches=True)
    hull.number((7.091, 7.736, 10.22, 7.78), "73", "ceramic", .127)
    s.duct((0, 41.874, -.835), (3.243, .981, 1.571), color="undercoat", lip="steel")
    well(s, (0, -35, 0))
    cabin = s.fuselage([(-31.793, 4.144, 1.85, 5.355), (-28.059, 5.627, 2.24, 5.628),
                        (-21.621, 6.345, 2.616, 5.78), (-11.231, 5.789, 2.768, 6.135),
                        (-3.418, 4.508, 2.526, 6.012), (6.931, 4.217, 2.271, 5.998),
                        (17.761, 3.698, 1.991, 5.334)],
                       bands={0: "frame", 1: "panel", 4: "panel"}, joints=(1, 2, 3, 4))
    cabin.cover((1.063, 1.854, 6.497, 9.503), "frame", .124, slots=8)
    bridge(s, (0, -15.827, 8.972), (5.083, 4.663, 2.393))
    for side in SIDES:
        mast_seat(s, side, 7.695)
        x = side * 22
        fin_root = girder(s, side, [(8.985, -28.412, 27.328, -.777, 5.53),
                                  (12.397, -29.013, 26.331, -.781, 5.716),
                                  (17.337, -28.213, 25.822, -.794, 5.64),
                                  (21.682, -26.693, 24.671, -.527, 5.427)],
                          ["panel", "undercoat", "panel"], joints=(1, 2))
        fin_root.cover((1.181, 1.822, 6.741, 9.202), "frame", .173, slots=6)
        s.drive((side * 11.866, -35.611, -1.277), 3.436, 15.257,
                color="undercoat", accent="alloy", sides=32, intake=False)
        float_hull = s.fuselage([(-28.033, 5.314, 5.347, -1.417), (-26.73, 6.331, 6.105, -1.054),
                                 (-21.749, 6.839, 6.676, -.496), (-13.37, 7.161, 6.756, -.413),
                                 (-1.084, 7.4, 6.842, -.24), (9.834, 7.681, 6.776, -.233),
                                 (20.073, 7.324, 6.618, -.231), (28.091, 6.896, 5.827, -.211),
                                 (34.517, 5.616, 4.827, -.03), (37.424, 4.842, 3.346, -.271),
                                 (38.029, 4.367, 2.784, -.3)],
                                at=(x, 0, 0), profile=ellipse(32, .788), stripe=(2, 3, 4, 5, 6, 7),
                                bands={0: "alloy", 1: "panel", 8: "panel", 9: "frame"},
                                joints=(1, 2, 3, 4, 5, 6, 7, 8))
        well(s, (x, -29, -2))
        s.duct((x, 38.419, -.356), (3.806, 1.128, 1.784), color="panel")
        float_hull.cover((6.121, 6.85, 6.967, 9.033), "undercoat", .133, slots=7)
        float_hull.cover((3.112, 3.899, 22.941, 25.059), "panel", .16, catches=True)
        portholes(float_hull, 7.177, 7.94, 0 if side > 0 else 16, 7, .129)
        s.fuselage([(-30.534, 3.106, 1.876, 4.297), (-28.361, 4.411, 2.389, 4.423),
                    (-24.261, 4.873, 2.846, 4.172), (-18.948, 4.915, 2.972, 4.193),
                    (-12.056, 4.146, 2.368, 4.477)],
                   at=(x, 0, 0), bands={0: "panel", 1: "panel", 3: "undercoat"}, joints=(2, 3),
                   ends=("frame", "seal"))
        louvres(s, (x, -30.916, 4.268), 2.149, .956, 1.119, 6)
        # The six vanes have a shared, recessed root and successively
        # swept tips. They run under the upper truss and over the keel.
        for row in range(6):
            y = -21.83 + row * 9.646
            sweep = (2.5 - row) * 1.114
            span = (44.31, 47.67, 51.55, 52.281, 49.942, 44.678)[row]
            vane = s.foil(side, [(22.629, y + 4.862, y - 4.456, .721, 2.692),
                                (27.738, y + 4.658, y - 4.091, 1.314, 2.324),
                                (29.865, y + 4.151, y - 3.826, 1.617, 2.218),
                                (31.812, y + 3.769, y - 3.706, 1.867, 1.896),
                                (span * .88, y + 2.037 + sweep * .5, y - 4.05 + sweep * .5, 2.875, 1.347),
                                (span - 1.719, y + .397 + sweep, y - 4.437 + sweep, 3.582, .913),
                                (span, y - .754 + sweep, y - 3.982 + sweep, 3.861, .509)],
                          color="ceramic", root=2, tip=1, edge="alloy", accent="steel", lamp=False)
            vane.stamp((2.118, 2.427, 5.593, 9.111), "frame", .079)
            vane.stamp((4.268, 4.476, 5.967, 8.914), "steel", .061)
        mid = girder(s, side, [(18.19, -16.073, 6.79, 2.34, 3.237),
                             (24.917, -15.191, 6.998, 3.373, 3.938),
                             (30.516, -13.626, 6.971, 5.344, 4.073),
                             (34.71, -12.203, 6.137, 6.73, 3.893),
                             (38.847, -11.313, 4.666, 7.38, 3.683),
                             (42.355, -10.536, 2.667, 7.637, 3.196),
                             (43.173, -9.565, 1.489, 7.624, 2.951)],
                      ["panel", "frame", "undercoat", "paint", "paint", "alloy"], joints=(1, 2, 3, 5))
        mid.cover((1.109, 2.779, 15.249, 16.751), "panel", .152, slots=8)
        mid.stamp((2.217, 2.633, 6.096, 9.904), "ceramic", .127)
        louvres(s, (side * 43.612, -4.032, 7.731), 3.048, 1.097, 1.589, 7, side)
        bow = girder(s, side, [(18.378, 2.437, 29.261, 2.671, 3.112),
                             (24.815, 3.733, 28.479, 4.046, 3.821),
                             (31.327, 5.209, 28.271, 6.319, 4.119),
                             (37.919, 6.621, 27.387, 8.429, 4.138),
                             (45.327, 8.178, 26.668, 10.074, 3.934),
                             (49.762, 8.888, 25.738, 10.764, 3.927),
                             (54.31, 9.638, 24.649, 11.29, 3.838),
                             (57.326, 10.697, 23.178, 11.589, 3.171),
                             (58.39, 11.849, 22.212, 11.629, 2.857)],
                     ["panel", "frame", "undercoat", "paint", "panel", "paint", "paint", "alloy"],
                     joints=(1, 2, 3, 4, 5, 7))
        bow.cover((1.137, 2.663, 6.719, 9.281), "undercoat", .171, slots=8)
        bow.cover((3.159, 3.918, 6.294, 9.706), "panel", .166, catches=True)
        bow.stamp((4.117, 4.622, 6.198, 9.802), "ceramic", .131)
        portholes(bow, 3.176, 4.819, 16, 11, .131)
        louvres(s, (side * 58.823, 17.229, 11.509), 3.497, 1.293, 1.577, 8, side)
        bow.stamp((6.873, 7.156, 2.082, 3.063), "red" if side < 0 else "green", .113)
    platforms(s)
    return s


def obelisk(s, side, i):
    """Canted mineral stack clamped between two broad bronze cheeks."""
    x, y, z = BATTERIES[i]
    pos = (side * (x - 2.296), y + 8.711, z - 2.513)
    socket = s.loft([(-4.401, 3.989, 4.317, 0), (-2.441, 5.124, 4.624, 0),
                     (-.327, 4.968, 4.677, 0), (.329, 4.687, 4.492, 0),
                     (.586, 4.377, 4.219, 0), (.819, 4.286, 4.107, 0),
                     (1.369, 4.258, 4.069, 0), (1.793, 3.916, 3.778, 0),
                     (1.836, 3.496, 3.405, 0), (1.386, 3.291, 3.192, 0)],
                    ["undercoat", "paint", "panel", "steel", "seal", "copper", "alloy", "frame", "rubber"],
                    at=pos, axis="z", profile=OCTAGON, ends=("frame", "seal"))
    for j in (0, 10):
        socket.cover((1.116, 1.856, j - .921, j + .921), "panel", .124, slots=4)
    # A sloping cleavage across the tip follows the outward cant. The
    # structural contact remains centred inside the socket.
    H = 15.76 + i * 3.154
    stations = [(.717, 2.959, 2.817, .093, 0), (1.537, 3.199, 3.016, .115, .09 * side),
                (2.214, 3.381, 3.137, .228, .191 * side),
                (3.341, 3.398, 3.074, .387, .321 * side),
                (.572 * H, 2.836, 2.467, 1.443, 1.621 * side),
                (.593 * H, 2.811, 2.341, 1.589, 1.696 * side),
                (.738 * H, 2.673, 2.269, 2.039, 2.139 * side),
                (.958 * H, 1.835, 1.33, 3.171, 2.996 * side),
                (H, 1.581, 1.124, 3.322, 3.087 * side)]
    def facet(row, j):
        if row == 0:
            return "seal"
        if row in (1, 4, 7):
            return "alloy"
        if row == 2:
            return "copper"
        if j in (2, 7, 12, 17):
            return "frame"
        if j in (4, 14):
            return "undercoat"
        return "stripe"
    tower = s.loft(stations, facet, at=pos, axis="z", profile=OCTAGON,
                   smooth=False, ends=("seal", "frame"))
    for row in (7, 8):
        for v, (u, w) in zip(tower.rows[row], OCTAGON):
            v[2] -= (.089 - .076 * u * side - .013 * w) * H
    for j in (0, 5, 10, 15):
        tower.stamp((3.041, 3.896, j - .159, j + .159), "alloy", .067)
        tower.stamp((3.332, 3.841, j - .056, j + .056), "copper", .096)
    for j in (0, 10):
        tower.cover((3.094, 3.862, j - .771, j + .771), "frame", .094, slots=6)
    tower.stamp((5.067, 5.72, 14.532, 15.468), "glass", .092)
    tower.stamp((5.159, 5.315, 14.681, 15.319), "light", .128)


def sovereign():
    s = Airframe("sovereign", "desert")
    s.palette.update(paint="956f43", panel="815f3c", undercoat="56483d",
                     stripe="355859", alloy="786957", steel="a8946e", ceramic="c3ac81",
                     copper="a67342", light="9dceba", glass="233334", jet="daba79")
    # Low, terraced transom leaves the elevated receiver between the masts
    # unobstructed at all approach angles. The bow rises around its well.
    hull = s.fuselage([(-34.417, 10.162, 3.586, -.794), (-33.163, 12.617, 4.486, -.643),
                       (-28.739, 14.376, 4.972, -.414), (-20.811, 15.426, 5.308, -.187),
                       (-9.287, 15.711, 5.703, .048), (.686, 15.673, 6.46, .385),
                       (11.34, 15.26, 6.882, .603), (22.761, 14.428, 6.783, .682),
                       (30.643, 12.271, 5.94, .819), (37.721, 8.078, 4.632, .449),
                       (41.211, 5.168, 3.864, .413)],
                      stripe=(3, 4, 5, 6, 7, 8), bands={0: "frame", 1: "panel", 7: "panel", 9: "undercoat"},
                      joints=(1, 2, 3, 4, 5, 6, 7, 8), profile=OCTAGON)
    hull.cover((2.137, 2.896, 4.023, 5.977), "panel", .137, slots=8)
    hull.cover((3.128, 3.837, 4.31, 5.69), "undercoat", .161, catches=True)
    hull.number((4.113, 4.708, 5.671, 4.329), "27", "ceramic", .107)
    hull.cover((4.163, 5.771, 14.39, 15.61), "undercoat", .168, slots=12)
    s.duct((0, 41.872, .518), (4.429, 1.793, 2.424), color="frame", lip="steel")
    # The walls follow the line of the collector and then spread into the
    # upper hull. They support the receiver above the clear rear deck.
    chamber = s.fuselage([(5.858, 3.113, 2.141, 6.672), (8.573, 4.917, 4.263, 7.766),
                          (12.314, 5.93, 6.237, 9.076), (15.361, 6.089, 7.073, 10.612),
                          (19.348, 6.346, 7.138, 10.891), (22.643, 6.471, 6.926, 10.671),
                          (26.297, 6.873, 5.763, 9.358), (32.317, 7.326, 4.219, 6.753),
                          (37.016, 5.26, 2.731, 4.173)],
                         profile=OCTAGON, bands={0: "frame", 1: "panel", 3: "undercoat", 5: "panel", 7: "frame"},
                         joints=(2, 3, 4, 5, 6, 7))
    chamber.cover((4.119, 4.823, 4.189, 5.811), "panel", .147, catches=True)
    chamber.cover((6.067, 6.839, 4.271, 5.729), "frame", .146, slots=6)
    well(s, (0, 12, 15))
    for side in SIDES:
        j = 0 if side > 0 else 10
        portholes(chamber, 5.137, 5.891, j, 6, .131)
        portholes(hull, 7.13, 7.916, j, 9, .158)
        mast_seat(s, side, 7.151)
        s.fuselage([(-38.694, 4.42, 4.363, -.117), (-37.738, 5.461, 4.996, -.094),
                    (-31.872, 6.227, 5.297, .034), (-22.49, 6.424, 5.334, .246),
                    (-14.26, 6.128, 4.827, .459)],
                   at=(side * 12, 0, 0), bands={0: "frame", 1: "panel"}, joints=(1, 2, 3))
        well(s, (side * 12, -40, 0))
        s.drive((side * 4.154, -39.742, -.984), 3.691, 13.027,
                intake=False, color="panel", accent="alloy", sides=32)
        # The bracket beneath each pier reaches the centre keel. Open
        # notches between them keep each rank readable in the broadside.
        aft = girder(s, side, [(10.781, -33.927, -8.119, .243, 4.263),
                             (15.16, -34.041, -8.721, 1.041, 5.033),
                             (19.883, -33.529, -10.539, 1.548, 5.327),
                             (22.466, -32.761, -12.626, 1.793, 5.183),
                             (25.971, -31.614, -14.551, 1.899, 4.489),
                             (27.46, -29.733, -16.911, 2.038, 3.969)],
                      ["undercoat", "panel", "paint", "paint", "alloy"], profile=OCTAGON, joints=(1, 3))
        aft.cover((3.141, 3.881, 14.172, 15.828), "panel", .156, slots=6)
        mid = girder(s, side, [(10.198, -14.939, 17.594, 1.163, 4.329),
                             (16.377, -14.842, 16.072, 2.064, 4.298),
                             (23.145, -13.976, 14.866, 3.136, 4.117),
                             (30.076, -13.211, 12.712, 5.141, 4.263),
                             (34.162, -12.282, 10.059, 6.606, 4.477),
                             (38.627, -11.52, 8.93, 6.876, 4.228),
                             (42.267, -9.741, 6.879, 7.038, 3.693),
                             (43.312, -8.146, 4.839, 7.329, 3.137)],
                      ["frame", "panel", "undercoat", "paint", "paint", "panel", "alloy"],
                      profile=OCTAGON, joints=(1, 2, 3, 4, 5))
        mid.cover((1.219, 2.914, 4.078, 5.922), "undercoat", .173, slots=9)
        mid.stamp((3.049, 3.317, 4.026, 5.974), "stripe", .098)
        portholes(mid, 2.098, 3.832, 10, 11, .131)
        bow = girder(s, side, [(8.112, 9.611, 37.398, 1.721, 4.677),
                             (14.846, 9.146, 37.719, 2.791, 5.229),
                             (23.486, 9.006, 37.143, 4.232, 4.873),
                             (32.441, 9.339, 36.927, 6.244, 4.811),
                             (41.681, 9.851, 36.014, 8.521, 4.738),
                             (49.748, 10.209, 34.121, 10.222, 4.854),
                             (53.661, 10.437, 32.314, 10.719, 4.591),
                             (57.314, 12.287, 29.284, 11.133, 4.092),
                             (58.394, 14.573, 27.116, 11.517, 3.294)],
                      ["frame", "panel", "undercoat", "panel", "paint", "paint", "panel", "alloy"],
                      profile=OCTAGON, joints=(1, 2, 3, 4, 5, 6))
        bow.cover((1.142, 2.784, 4.276, 5.724), "panel", .186, catches=True)
        bow.cover((3.113, 3.779, 4.188, 5.812), "undercoat", .183, slots=7)
        bow.stamp((4.072, 4.459, 4.034, 5.966), "stripe", .107)
        portholes(bow, 3.087, 4.791, 10, 13, .161)
        bow.cover((3.148, 4.831, 14.098, 15.902), "panel", .189, catches=True)
        for x, y, z, width in [(27.802, -23.149, 2.153, 3.183), (43.744, -1.759, 7.313, 3.884),
                               (58.859, 20.456, 11.636, 4.093)]:
            louvres(s, (x * side, y, z), width, 1.219, 1.819, 7, side)
        for i in range(len(BATTERIES)):
            obelisk(s, side, i)
    platforms(s)
    return s


def capitals():
    yield siege()
    yield cruiser()
    yield hydra()
    yield nyx()
    yield ark()
    yield sovereign()
