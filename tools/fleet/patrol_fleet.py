"""Flight-range and patrol airframes in mission metres."""

from build_fleet import SIDES
from flight_geometry import Airframe, OCTAGON


def trainer():
    s = Airframe("range", "patrol")
    s.palette.update(paint="a4acaa", stripe="b38336", glass="182e39")
    cabin = s.fuselage([(-2.56, .265, .201, .016), (-2.251, .445, .302, .021),
                        (-1.37, .725, .476, .092), (-.348, .891, .563, .055),
                        (.6, .821, .525, .038), (1.51, .633, .415, .014),
                        (2.259, .391, .296, -.049), (2.566, .235, .181, -.058),
                        (2.657, .154, .12, -.058), (2.693, .079, .06, -.058),
                        (2.696, .027, .021, -.058)],
                       stripe=(4, 5), bands={0: "frame", 6: "panel", 7: "panel", 8: "panel", 9: "panel"},
                       joints=(2, 5, 6), stern=(.048, "undercoat", "alloy"))
    s.cockpit((0, .495, .474), (.537, 1.028, .428), rake=-.206)
    cabin.cover((2.04, 2.68, 6.13, 9.87), "undercoat", .017, slots=5)
    for side in SIDES:
        wing = s.foil(side, [(.401, 1.32, -1.84, -.047, .298),
                             (.897, 1.061, -1.665, -.037, .271),
                             (1.408, .711, -1.417, -.045, .215),
                             (1.763, .651, -1.212, -.041, .178),
                             (2.489, .482, -1.166, .006, .132),
                             (2.768, .389, -1.131, .046, .107),
                             (3.03, .26, -1.046, .103, .087),
                             (3.12, .035, -.863, .147, .067)], root=1, bands={4: "stripe"})
        wing.cover((3.05, 3.773, 6.371, 8.948), h=.013, catches=True)
        s.drive((side * 1.152, -1.709, -.018), .446, 3.069, sides=28, body=.87, door=.09)
        tail = s.foil(side, [(.088, -.703, -1.972, .53, .081),
                             (.438, -1.258, -2.051, 1.05, .067),
                             (.759, -1.552, -2.083, 1.611, .046),
                             (.835, -1.651, -2.02, 1.738, .035)],
                      fin=True, lamp=False, accent="paint", bands={2: "stripe"})
        tail.number((8.915, 6.092, 1.534, .914) if side > 0 else (6.092, 8.915, 1.534, .914),
                    "02", "frame", .004, transpose=True)
    return s


def scout():
    s = Airframe("engine_scout", "patrol")
    s.palette.update(paint="647f94", stripe="b3864b", glass="112531", light="74adba")
    cabin = s.fuselage([(-2.41, .77, .538, -.052), (-2.018, 1.057, .689, .015),
                        (-1.247, 1.308, .825, .064), (-.175, 1.418, .865, .039),
                        (1.184, 1.12, .684, .032), (2.073, .774, .463, -.081),
                        (2.619, .57, .304, -.117)],
                       stripe=(4,), bands={0: "alloy", 5: "panel"}, joints=(2, 4))
    s.cockpit((0, .498, .721), (.807, 1.09, .657), faceted=True, rake=-.338)
    cabin.cover((1.56, 2.578, 6.261, 9.739), "undercoat", .032, slots=5)
    cabin.cover((4.479, 5.629, 6.486, 9.514), h=.026, catches=True)
    s.duct((0, 2.729, -.092), (.457, .331, .169), lining="glass")
    # Position the optical heads at the back of the window.
    for x, radius in [(-.13, .063), (.079, .047), (.183, .031)]:
        s.barrel((x, 2.636, -.092), [(-.018, radius), (.013, radius), (.021, radius * .76),
                  (.017, radius * .56)], ["frame", "steel", "seal"], ends=("frame", "glass"), count=12)
    s.drive((0, -3.008, -.061), .696, 2.478, accent="alloy", intake=False)
    for side in SIDES:
        wing = s.foil(side, [(.68, 1.396, -1.938, -.062, .637),
                             (1.305, 1.142, -1.719, -.087, .518),
                             (1.777, .971, -1.443, -.109, .441),
                             (2.165, 1.145, -1.343, -.036, .466),
                             (2.555, 1.104, -1.198, -.026, .403),
                             (3.207, .82, -1.13, -.003, .247),
                             (3.598, .609, -.982, .016, .186),
                             (3.956, .353, -.807, .097, .116),
                             (4.02, .303, -.723, .134, .093)],
                      root=1, bands={5: "undercoat", 7: "stripe"})
        wing.cover((1.284, 2.073, 6.563, 8.936), "undercoat", .019, slots=4)
        # Flare the box spar into continuous shoulders ahead of the ducts.
        s.loft([(-1.683, .27, .218, .053), (-1.22, .546, .421, .106),
                (.463, .614, .447, .079), (.752, .494, .363, .03),
                (.943, .256, .181, -.009)],
               ["frame", "undercoat", "paint", "alloy"], at=(side * 2.027, 0, 0), joints=(2,))
        s.drive((side * 2.572, -2.127, -.026), .721, 3.7, sides=36,
                accent="ceramic", body=.949, port_lamp="red" if side < 0 else "green")
        s.foil(side, [(.246, .029, -1.911, 2.467, .149),
                      (.691, -.293, -1.851, 2.57, .111),
                      (1.42, -1.317, -1.997, 2.864, .065),
                      (1.551, -1.56, -2.056, 2.934, .047)],
               fin=True, lamp=False, bands={2: "stripe"})
    return s


def strike():
    s = Airframe("strike", "union")
    s.palette.update(paint="b7bebb", stripe="a64935", glass="13252f", ceramic="a8a99e")
    body = s.fuselage([(-5.197, .223, .188, -.013), (-4.584, .488, .309, .02),
                       (-3.334, .835, .613, .074), (-1.713, 1.291, .918, .086),
                       (-.432, 1.381, .99, .057), (.935, 1.249, .91, .028),
                       (2.231, 1.019, .677, -.047), (3.637, .717, .487, -.09),
                       (4.899, .303, .237, -.153), (5.238, .137, .116, -.169),
                       (5.286, .094, .078, -.171), (5.31, .032, .029, -.172)],
                      stripe=(5, 6, 7), bands={0: "frame", 8: "alloy", 9: "alloy", 10: "alloy"},
                      joints=(2, 4, 6, 8), stern=(.049, "frame", "alloy"))
    s.cockpit((0, 1.297, .818), (.713, 1.721, .712), rake=-.41)
    body.cover((2.907, 3.835, 6.81, 9.19), "undercoat", .033, slots=6)
    body.cover((6.645, 7.648, 6.561, 9.439), h=.023, catches=True)
    for side in SIDES:
        wing = s.foil(side, [(.586, 2.548, -3.769, -.059, .681),
                             (1.398, 1.738, -3.392, -.081, .586),
                             (2.331, 1.02, -2.915, -.076, .524),
                             (3.061, .503, -3.019, -.109, .426),
                             (3.932, -.187, -3.237, -.154, .321),
                             (4.69, -.963, -3.504, -.16, .242),
                             (5.117, -1.445, -3.664, -.123, .211),
                             (5.978, -2.414, -3.957, .036, .16),
                             (6.14, -2.664, -3.916, .106, .133)],
                      root=1, accent="panel", bands={5: "stripe"})
        wing.cover((3.089, 4.077, 6.16, 8.781), h=.024, catches=True)
        s.drive((side * 2.309, -3.336, -.03), .769, 5.147,
                sides=32, accent="alloy", body=.834, door=.091)
        s.foil(side, [(.156, -.39, -3.645, 1.216, .171),
                      (.816, -1.137, -3.628, 1.378, .131),
                      (1.798, -2.864, -3.978, 1.749, .086),
                      (1.948, -3.149, -4.001, 1.802, .064)],
               fin=True, lamp=False, accent="paint", bands={2: "stripe"})
    return s


def delta():
    s = Airframe("delta", "gunmetal")
    s.palette.update(paint="495e70", stripe="b78b54", glass="15232d", alloy="646e71")
    keel = s.fuselage([(-5.163, .51, .179, -.063), (-4.011, .703, .351, .013),
                       (-2.593, .991, .573, .072), (-1.173, 1.11, .703, .088),
                       (.822, 1.088, .691, .068), (2.459, .809, .519, .015),
                       (4.286, .474, .357, -.058), (5.322, .121, .128, -.108),
                       (5.446, .071, .083, -.115), (5.486, .029, .041, -.116)],
                      trim="seal", bands={0: "frame", 6: "alloy", 7: "frame", 8: "frame"},
                      joints=(2, 3, 5), profile=OCTAGON, stern=(.062, "undercoat", "alloy"))
    s.cockpit((0, 1.201, .607), (.571, 1.858, .538), framed=False, faceted=True, rake=-.305)
    keel.cover((1.961, 3.188, 4.218, 5.782), h=.022, slots=6)
    for side in SIDES:
        wing = s.foil(side, [(.342, 4.978, -4.843, -.026, .453),
                             (.902, 3.855, -3.548, -.039, .482),
                             (1.659, 2.429, -3.074, -.047, .416),
                             (2.444, .983, -3.621, -.049, .356),
                             (2.704, .487, -3.695, -.055, .317),
                             (3.768, -1.451, -3.934, -.046, .208),
                             (4.347, -2.513, -4.119, -.01, .132),
                             (4.529, -2.987, -4.074, .02, .090)],
                      root=1, accent="stripe", bands={3: "undercoat"})
        wing.cover((4.183, 4.883, 7.289, 9.69), h=.014, catches=True)
        s.drive((side * 1.7, -3.449, -.021), .559, 2.919, sides=28, accent="alloy", intake=False)
        # The triangular leading edge flows directly into each outboard
        # fairing. Its tip remains above the belly on a low firing pass.
        fairing = s.loft([(-2.829, .161, .098, .127), (-2.185, .251, .172, .202),
                          (-.767, .248, .207, .223), (.157, .181, .171, .157),
                          (.651, .087, .087, .059)],
                         ["frame", "panel", "undercoat", "alloy"], at=(side * 2.409, 0, 0),
                         profile=OCTAGON, joints=(2,))
        fairing.stamp((1.32, 1.831, 4.631, 5.369), "stripe", .018)
    return s


def patrol():
    for make in (trainer, scout, strike, delta):
        yield make()
