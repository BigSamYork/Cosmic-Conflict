"""Region and civilian hulls built in the same coordinates as their flight rigs."""

from build_fleet import SIDES
from flight_geometry import Airframe, CHINE, OCTAGON, ellipse


def scanner(s, mouth, size, lamps):
    """A recessed glass sensor bed. Lights sit just against the dark backing."""
    x, y, z = mouth
    w, length, h = size
    s.duct(mouth, size, lip="frame", lining="glass")
    for centre, radius in lamps:
        s.block((x + w * centre, y - length * .279, z),
                (w * radius, length * .027, h * .101), "light", inset=.22, rim="seal")


def pirate():
    s = Airframe("pirate", "pirate")
    s.palette.update(paint="914c39", stripe="b17a48", alloy="545454", glass="251f21",
                     panel="ac6049", undercoat="653a31", ceramic="988472", jet="ca957c")
    hull = s.fuselage([(-1.557, .286, .196, .032), (-1.108, .463, .347, .078),
                       (-.476, .656, .429, .086), (.307, .667, .448, .048),
                       (1.094, .515, .333, -.046), (1.581, .394, .237, -.01),
                       (1.853, .278, .173, .028)],
                      joints=(2, 4), bands={0: "frame", 4: "undercoat", 5: "alloy"},
                      bow=(.064, "undercoat", "alloy"), stern=(.04, "panel", "frame"))
    s.block((.046, 1.796, .028), (.104, .019, .038), "frame", rim="alloy")
    s.cockpit((.056, .273, .399), (.389, .816, .341), faceted=True, rake=-.19)
    hull.cover((1.075, 1.683, 6.191, 9.72), "undercoat", .02, slots=4)
    # An off-centre salvage pod is bolted under the left chine. The carrier
    # plate climbs into the belly and wraps into the inboard wing box.
    brace = s.loft([(-.709, .363, .146, -.314, -.186), (.023, .66, .219, -.336, -.253),
                    (.958, .567, .227, -.328, -.287), (1.468, .39, .172, -.307, -.264),
                    (1.745, .285, .075, -.243, -.223)],
                   ["seal", "frame", "alloy", "frame"], profile=OCTAGON)
    brace.stamp((1.32, 1.791, 14.51, 15.49), "stripe", .011)
    chin = s.loft([(-.49, .138, .152, -.387, -.691), (.046, .318, .309, -.381, -.683),
                   (.591, .354, .351, -.378, -.648), (1.368, .311, .296, -.28, -.568),
                   (1.846, .249, .268, -.157, -.416), (2.016, .203, .226, -.124, -.371)],
                  ["frame", "undercoat", "panel", "ceramic", "frame"], joints=(2, 3),
                  bow=(.093, "seal", "alloy"))
    # Offset glass rangefinder in the protected nose of the salvage pod.
    s.barrel((-.384, 1.939, -.123), [(-.03, .121), (.018, .117), (.054, .112),
              (.062, .099), (.062, .072), (.041, .068), (.057, .047)],
             ["frame", "alloy", "ceramic", "alloy", "seal", "glass"],
             ends=("frame", "glass"), count=16)
    chin.cover((2.111, 2.89, 14.531, 17.63), "alloy", .012, catches=True)
    for side in SIDES:
        wing = s.foil(side, [(.222, .63, -1.382, -.051, .247),
                             (.661, .491, -1.334, -.062, .216),
                             (.974, .546, -1.108, -.041, .184),
                             (1.306, .776, -.673, -.126, .141),
                             (1.521, .936, -.218, -.231, .114),
                             (1.639, .957, .109, -.247, .089)],
                      root=1, lens=(3,), bands={2: "panel" if side > 0 else "frame", 4: "undercoat"})
        if side > 0:
            wing.cover((3.072, 3.917, 5.347, 7.684), "ceramic", .011, catches=True)
        else:
            wing.stamp((3.16, 3.604, 2.29, 9.593), "stripe", .014)
        s.drive((side * .772, -1.846, .072), .337, 2.237, sides=24, intake=False, taper=True,
                color="frame" if side < 0 else "panel", accent="alloy")
    return s


def web_drone():
    s = Airframe("web_drone", "web")
    s.palette.update(paint="685472", stripe="b29e81", light="c75887", glass="1d1825",
                     ceramic="a3948f", alloy="635e69")
    deck = s.fuselage([(-2.988, .629, .324, -.008), (-2.662, .92, .532, .014),
                       (-1.967, 1.337, .736, .051), (-.633, 1.534, .942, .086),
                       (.271, 1.481, .842, .048), (1.082, 1.256, .513, .018),
                       (1.659, .884, .392, .013)],
                      stripe=(2, 3, 4), bands={0: "frame", 5: "undercoat"}, joints=(2, 4),
                      stern=(.128, "undercoat", "frame"))
    for i in range(-2, 3):
        s.block((.143 * i, -2.899, -.008), (.031, .049, .136), "frame", rim="alloy")
    scanner(s, (0, 1.954, .072), (1.03, .977, .346), ((-.27, .174), (.206, .123)))
    deck.cover((1.68, 2.738, 6.301, 9.699), "undercoat", .032, slots=6)
    deck.cover((3.34, 4.071, 5.935, 10.065), "frame", .032, catches=True)
    for side in SIDES:
        wing = s.foil(side, [(.713, .583, -1.994, -.018, .534),
                             (1.342, .738, -1.967, .015, .474),
                             (1.893, 1.04, -1.748, .043, .419),
                             (2.565, 1.635, -1.285, .102, .342),
                             (2.976, 2.01, -.76, .13, .227),
                             (3.383, 2.657, .169, .219, .146),
                             (3.662, 2.881, .894, .296, .087)],
                      root=1, lens=(3,), bands={2: "undercoat", 5: "frame"})
        wing.cover((4.121, 4.834, 6.933, 9.527), "undercoat", .021, slots=4)
        # The bent side pod forms the entire inner wall of the fork.
        rails = [(-1.819, .581, .493, .027, 2.074), (-.629, .773, .71, .116, 2.091),
                 (.613, .746, .677, .091, 2.159), (1.567, .613, .524, .162, 2.373),
                 (2.742, .489, .374, .251, 2.742), (3.244, .42, .287, .319, 2.922),
                 (3.497, .324, .203, .323, 2.994)]
        spar = s.loft([(y, w, h, z, side * x) for y, w, h, z, x in rails],
                      ["frame", "undercoat", "paint", "paint", "alloy", "undercoat"],
                      profile=OCTAGON, joints=(2, 4))
        spar.cover((2.291, 3.35, 4.399, 5.601), "frame", .027, catches=True)
        s.drive((side * 2.113, -3.235, .024), .655, 2.783, intake=False, sides=24, accent="panel")
        scanner(s, (side * 3.017, 3.654, .324), (.261, .348, .158), ((-.17, .116),))
    return s


def traffic():
    s = Airframe("traffic", "nyx")
    s.palette.update(paint="69677b", stripe="af935d", light="edb768", glass="1d2530",
                     ceramic="a79f8c", alloy="6b7172")
    cargo = s.loft([(-3.348, .871, .307, -.304), (-2.796, 1.216, .527, -.353),
                    (-1.813, 1.429, .595, -.361), (-.103, 1.472, .618, -.367),
                    (1.497, 1.39, .556, -.346), (2.221, 1.25, .534, -.327),
                    (2.954, 1.038, .461, -.266), (3.296, .798, .319, -.217),
                    (3.413, .709, .27, -.199), (3.441, .679, .251, -.194),
                    (3.441, .597, .186, -.203), (3.42, .572, .161, -.203),
                    (3.358, .532, .143, -.203)],
                   ["frame", "undercoat", "paint", "paint", "panel", "undercoat", "panel",
                    "ceramic", "steel", "alloy", "frame", "rubber"],
                   joints=(2, 3, 4, 6), ends=("frame", "seal"))
    # The centre service hatch and two approach cameras sit inside a
    # common bumper. The dark rebate preserves the rounded pressure shell.
    s.loft([(3.348, .189, .145, 0), (3.392, .174, .133, 0),
            (3.401, .139, .101, 0), (3.388, .114, .078, 0)],
           ["frame", "alloy", "seal"], at=(0, 0, -.203), profile=OCTAGON,
           ends=("frame", "undercoat"))
    for side in SIDES:
        s.loft([(3.344, .151, .121, 0), (3.388, .143, .099, 0),
                (3.401, .129, .079, 0), (3.384, .104, .062, 0)],
               ["frame", "undercoat", "steel"], at=(side * .342, 0, -.203),
               profile=OCTAGON, ends=("frame", "glass"))
        s.block((side * .358, 3.385, -.217), (.062, .012, .017), "alloy")
    # The bays are openings in the passenger belt. The wall and glass
    # use one loft with inset jambs on either side of each window.
    level = [(-2.912, .826, .355, .421), (-2.061, 1.212, .656, .507)]
    glass_bays = []
    for i in range(6):
        y = -1.981 + .596 * i
        glass_bays.append(len(level) + 1)
        w = 1.224 - .006 * i
        level.extend((y + dy, w - dy * .01, .648, .505) for dy in (0, .043, .443, .486))
    level.extend([(1.598, 1.174, .631, .504), (1.924, 1.127, .598, .474),
                  (2.458, 1.038, .513, .396), (2.537, 1.022, .491, .376),
                  (3.108, .773, .277, .23), (3.373, .632, .122, .088)])

    def windows(i, j):
        if i in (0, 1, 30):
            return "undercoat"
        if j in (1, 14):
            return "seal"
        if j in (0, 15, 16, 31):
            if i in glass_bays or i in (27, 29):
                return "glass"
            return "frame"
        if i in (28, 29) and 2 <= j < 14:
            return "seal" if i == 28 or j in (2, 6, 9, 13) else "glass"
        if j in (17, 18, 19, 28, 29, 30):
            return "ceramic"
        if j in (20, 27):
            return "stripe"
        return "paint" if j > 16 else "panel"

    base = len(s.vertices)
    roof = s.loft(level, windows, ends=("undercoat", "panel"))
    for i in glass_bays:
        for k in (i, i + 1):
            for j in (-1, 0, 1, 15, 16, 17):
                s.vertices[base + k * len(CHINE) + j % len(CHINE)][0] *= .977
    s.grille((0, -1.277, 1.151), (.443, .407, .025), 6)
    roof.cover((19.617, 23.84, 6.31, 9.69), "panel", .031, catches=True)
    s.duct((0, -2.997, .436), (.666, -.251, .246), color="undercoat", lining="seal")
    s.duct((0, -3.418, -.304), (.712, -.183, .244), color="frame", lining="undercoat")
    for z in (-.371, -.237):
        s.block((0, -3.367, z), (.419, .017, .018), "alloy")
    for side in SIDES:
        centre = 16 if side < 0 else 0
        for i in (2, 3, 4):
            cargo.cover((i + (.574 if i == 2 else .044), i + .957,
                         centre - 1.679, centre + 1.679), h=.028, catches=True)
        cargo.stamp((5.184, 5.71, centre - .234, centre + .234), "light", .009)
        s.drive((side * 1.427, -3.694, -.171), .486, 2.208, sides=28,
                intake=False, color="undercoat", accent="ceramic")
        s.loft([(-2.408, .418, .386, -.108), (-1.884, .475, .431, -.174),
                (-1.302, .36, .342, -.194), (-.86, .206, .161, -.218)],
               ["frame", "panel", "ceramic"], at=(side * 1.289, 0, 0), profile=OCTAGON)
    return s


def cryo():
    s = Airframe("cryo", "cryo")
    s.palette.update(paint="b4c1c3", stripe="456b96", alloy="64707a", glass="142733",
                     undercoat="748999", panel="a0b2b8", ceramic="c7ccca")
    core = s.fuselage([(-3.337, .498, .273, .016), (-2.861, .784, .52, .058),
                       (-1.882, 1.14, .714, .052), (-.267, 1.276, .853, .032),
                       (1.025, 1.188, .736, -.004), (2.295, .931, .582, -.019),
                       (3.094, .612, .379, -.087), (3.519, .418, .247, -.119)],
                      stripe=(2, 3, 4, 5, 6), bands={0: "frame", 1: "panel"}, joints=(3, 5),
                      stern=(.092, "undercoat", "alloy"))
    s.cockpit((0, .598, .702), (.687, 1.436, .662), faceted=True, rake=-.277, panes=True)
    # The glass backing clears the rounded end of the pressure vessel.
    s.duct((0, 3.658, -.116), (.424, .412, .214), color="panel", lip="frame", lining="glass")
    s.block((.085, 3.555, -.116), (.126, .023, .022), "steel", rim="frame")
    core.cover((1.91, 2.683, 5.866, 10.134), "undercoat", .023, slots=6)
    core.stamp((5.638, 5.901, 6.135, 9.865), "stripe", .016)
    for side in SIDES:
        wing = s.foil(side, [(.517, 2.128, -2.641, -.117, .697),
                             (1.133, 1.919, -2.355, -.136, .589),
                             (1.658, 1.712, -2.048, -.111, .511),
                             (2.441, 1.709, -1.957, -.036, .497),
                             (2.904, 1.853, -1.809, -.004, .459),
                             (3.427, 1.196, -1.567, -.193, .238),
                             (3.827, .58, -1.189, -.321, .142),
                             (3.95, .271, -.936, -.359, .103)],
                      accent="panel", bands={1: "undercoat", 3: "stripe", 5: "panel"},
                      root=1, lens=(3,))
        wing.cover((2.155, 2.864, 6.055, 8.317), "panel", .021, catches=True)
        # A raised intake sill narrows into each runner from the wing box.
        s.loft([(-2.581, .219, .212, .063), (-1.764, .436, .427, .079),
                (-.194, .489, .537, .126), (1.371, .422, .457, .119),
                (1.804, .326, .353, .079), (2.029, .195, .183, .016)],
               ["frame", "panel", "paint", "stripe", "panel"], at=(side * 2.557, 0, 0),
               profile=OCTAGON, joints=(2,))
        s.drive((side * 3.081, -3.363, -.025), .605, 6.172,
                sides=32, body=.9, door=.085)
        s.foil(side, [(.323, -.141, -2.481, 2.937, .161),
                      (.639, -.387, -2.537, 2.982, .138),
                      (1.379, -1.289, -2.89, 3.145, .068),
                      (1.53, -1.738, -2.923, 3.187, .056),
                      (1.697, -2.127, -2.875, 3.23, .043)],
               fin=True, lamp=False, accent="panel", bands={2: "stripe"})
    return s


def vespera():
    s = Airframe("vespera", "nyx")
    s.palette.update(paint="474558", stripe="8f6684", alloy="4c4c5b", glass="141723",
                     undercoat="272637", panel="38394a", light="a4537d", steel="636776")
    stations = [(0, 4.196, -3.582, -.064, .873),
                (.523, 3.349, -3.156, -.021, .812),
                (.892, 2.734, -2.854, -.045, .632),
                (1.104, 2.382, -2.721, -.059, .517),
                (1.457, 1.758, -2.89, -.063, .531),
                (1.632, 1.469, -2.993, -.049, .638),
                (1.756, 1.273, -3.077, -.024, .684),
                (2.284, .401, -3.372, -.014, .67),
                (2.402, .192, -3.399, -.026, .606),
                (2.593, -.118, -3.279, -.043, .494),
                (2.962, -.722, -2.994, -.042, .357),
                (3.213, -1.143, -2.741, -.044, .281),
                (3.926, -2.289, -3.255, -.049, .169),
                (4.12, -2.571, -3.187, -.032, .092)]

    def profile(i):
        lip = .093 if 6 <= i <= 7 else 0
        rear = .34 if 5 <= i <= 8 else .08
        return [(0, .02), (.025, .146), (.116, .479), (.174, .618), (.186, .646),
                (.195, .666 - lip), (.212, .699 - lip), (.22, .716 - lip),
                (.229, .738 - lip), (.241, .764), (.358, .945), (.429, 1),
                (.618, .943), (.71, .819), (.757, .739), (.823, .581),
                (.966, rear + .079), (1, rear), (1, -rear * .711),
                (.878, -.478), (.501, -.71), (.278, -.576), (.028, -.118)]

    def finish(side, i, j):
        if 5 <= i <= 7 and 4 <= j <= 8:
            return "light" if i == 6 and j == 6 else "rubber"
        if j in (0, 17, 21, 22):
            return "frame"
        if j in (16, 18) or i == 12:
            return "undercoat"
        if j == 15 or i in (2, 3, 9):
            return "panel"
        if j == 14:
            return "alloy"
        return "paint"

    wing = s.flying_wing(stations, profile, finish)
    s.cockpit((0, .813, .631), (.643, 1.574, .426),
              framed=False, faceted=True, rake=-.228, sill=13)
    for side in SIDES:
        wing[side].stamp((11.22, 11.86, 10.914, 11.285), "stripe", .012)
        wing[side].cover((6.093, 6.921, 11.129, 12.118), "undercoat", .024, slots=5)
        s.drive((side * 2.101, -3.829, -.019), .451, 2.067,
                intake=False, sides=24, color="frame", accent="frame")
    return s

def manta(heavy=False):
    s = Airframe("tide_heavy" if heavy else "tide", "tide")
    s.palette.update(paint="305c66" if heavy else "416f84", stripe="bbb6a0",
                     alloy="586e72", glass="13262c", light="79b7ae", jet="8fc7bf")
    sections = [(0, 4.922, -4.808, -.069, 1.046), (.591, 4.836, -4.643, -.058, 1.008),
                (1.07, 4.633, -4.061, -.043, .923), (1.384, 4.421, -3.683, -.022, .847),
                (1.871, 4.114, -3.53, .006, .808), (2.35, 3.883, -3.39, .033, .747),
                (2.824, 3.592, -3.248, .014, .658), (3.326, 3.233, -3.106, -.024, .571),
                (3.803, 2.854, -3.084, -.107, .527), (4.097, 2.63, -3.143, -.147, .469),
                (4.483, 2.346, -3.201, -.221, .412), (5.004, 1.996, -3.225, -.263, .366),
                (5.535, 1.641, -3.111, -.249, .317), (5.886, 1.338, -2.94, -.196, .294),
                (6.114, 1.081, -2.736, -.136, .258), (6.448, .636, -2.21, -.017, .193),
                (6.748, .079, -1.565, .172, .119), (6.883, -.32, -1.012, .311, .085),
                (6.92, -.504, -.797, .396, .061)]
    if heavy:
        # The upper line widens at both outboard drives but remains part
        # of the same wing. The two tips share the interceptor's rig.
        for i, h in enumerate((.088, .13, .172, .174, .167, .14, .092, .112, .247, .295, .13)):
            x, lead, trail, z, thick = sections[i]
            sections[i] = (x, lead, trail - (.27 if 7 <= i <= 9 else 0), z + h * .193, thick + h)

    def path(i):
        rear = .318 if 3 <= i <= 5 or (heavy and 7 <= i <= 9) else .102
        return [(0, .006), (.007, .197), (.022, .364), (.04, .486), (.049, .543),
                (.081, .661), (.134, .79), (.248, .934), (.324, .981), (.406, 1),
                (.519, .958), (.64, .843), (.681, .772), (.69, .741),
                (.701, .752), (.819, .574), (.969, rear + .064), (1, rear),
                (1, -rear), (.962, -rear - .07), (.808, -.469), (.551, -.764),
                (.323, -.811), (.208, -.719), (.109, -.542), (.027, -.263)]

    def enamel(side, i, j):
        if i == 13 and j == 2:
            return "light"
        if i == 16 and j == 4:
            return "green" if side > 0 else "red"
        if j in (0, 1, 2, 25):
            return "stripe" if i >= 2 else "panel"
        if j in (3, 12, 17, 19):
            return "frame"
        if j in (16, 18, 23, 24):
            return "alloy"
        if i in (2, 10) or j in (13, 20, 21, 22):
            return "undercoat"
        if i in (5, 12, 17) or j in (14, 15):
            return "panel"
        return "paint"

    wing = s.flying_wing(sections, path, enamel)
    s.cockpit((0, 1.268, .96 if heavy else .844), (.762, 1.991, .616),
              framed=False, rake=-.368, sill=14)
    for side in SIDES:
        wing[side].cover((3.164, 4.773, 10.368, 11.623), "undercoat", .027, slots=5)
        wing[side].cover((11.089, 11.891, 7.23, 9.066), "panel", .019, catches=True)
        s.drive((side * 1.799, -4.415, -.024), .672 if heavy else .591, 3.853,
                sides=28, intake=False, accent="alloy")
        if heavy:
            s.drive((side * 3.944, -3.979, -.101), .498, 3.145,
                    sides=24, intake=False, color="undercoat", accent="panel")
            s.foil(side, [(.213, -.194, -2.596, 3.801, .189),
                          (.712, -.821, -2.645, 4.099, .128),
                          (1.453, -1.723, -2.869, 4.671, .077),
                          (1.664, -1.969, -2.924, 4.882, .063),
                          (1.82, -2.194, -2.89, 5.057, .048)],
                   fin=True, lamp=False, bands={2: "stripe"})
    return s


def scarab(heavy=False):
    s = Airframe("scarab_heavy" if heavy else "scarab", "desert")
    s.palette.update(paint="a37846" if heavy else "af8f65", stripe="42675c", glass="142623",
                     light="83b8a4", jet="82baa9", alloy="62625a", frame="303731",
                     ceramic="bfac86", copper="94744d", seal="222d2b")
    carapace = [(-3.55, .782, .304, .083), (-3.048, 1.354, .62, .133),
                (-2.411, 1.827, .846, .138), (-1.496, 2.124, 1.101, .093),
                (-.146, 2.253, 1.243, .062), (1.343, 2.153, 1.211, .018),
                (2.383, 1.876, 1.018, -.046), (3.394, 1.297, .657, -.089),
                (3.826, .861, .399, -.113)]
    if heavy:
        carapace = [(y, w * 1.096, h, z) for y, w, h, z in carapace]

    def shell(i, j):
        if j in (3, 16):
            return "undercoat"
        if 23 <= j <= 36:
            return "stripe"
        if j in (0, 19, 20, 39):
            return "copper"
        if 21 <= j <= 38:
            return "frame"
        if j in (9, 10):
            return "frame" if i < 6 else "undercoat"
        if i in (2, 5):
            return "panel"
        return "paint" if i else "frame"

    profile = ellipse(40, .784)
    profile[10] = (0, .873)
    shell_deck = s.loft(carapace, shell, profile=profile, joints=(2, 3, 5, 6),
                        ends=("seal", "frame"))
    scanner(s, (0, 4.043, -.093), (.957, .562, .277), ((-.157, .249), (.272, .062)))
    s.duct((0, -3.732, .079), (.846, -.54, .286), color="frame", lip="copper")
    for i in range(7):
        s.block(((i - 3) * .151, -3.597, .079), (.024, .04, .139), "alloy")
    for side in SIDES:
        centre = 10 - 3 * side
        shell_deck.cover((3.194, 3.884, centre - 1.298, centre + 1.298),
                         "undercoat", .033, slots=5)
        shell_deck.cover((5.226, 5.858, centre - 1.062, centre + 1.062),
                         "panel", .032, catches=True)
        s.drive((side * 1.37, -3.503, -.32), .491, 3.597, intake=False, sides=24,
                color="frame", accent="stripe")
        # Each crescent has a separate root chord, dihedral and sweep.
        # The trailing tip never crosses the leading edge of the next.
        vanes = ((3.421, 1.821, 2.118, 1.739, 3.948, .096),
                 (1.347, -.562, -.329, -.814, 4.351, -.041),
                 (-.941, -2.717, -2.984, -3.351, 4.092, -.223))
        for k, (front, back, tip, end, span, rise) in enumerate(vanes):
            if heavy:
                span += .338
            leaf = [(1.129, front, back, -.193, .366),
                    (2.216, front, back, -.082, .324),
                    (2.629, front - .137, back - .039, rise + .041, .234),
                    (span - .861, front - .407, back - .138, rise + .186, .182),
                    (span - .353, .416 * front + .584 * tip, .416 * back + .584 * end,
                     rise + .036, .124),
                    (span - .084, tip + .205, end + .107, rise - .139, .067),
                    (span, tip, end, rise - .231, .049)]
            foil = s.foil(side, leaf, color="stripe", accent="stripe", edge="copper",
                          root=1, lamp=k == 1, lens=(3,), bands={1: "frame", 5: "alloy"})
            foil.cover((3.134, 3.711, 5.963, 8.764), "stripe", .011, catches=True)
        if heavy:
            flank = s.loft([(-3.319, .396, .352, -.077), (-2.743, .618, .574, .021),
                            (-1.417, .758, .832, .136), (-.173, .794, .737, .147),
                            (1.295, .661, .617, .121), (2.536, .427, .411, .049),
                            (2.995, .189, .217, -.023)],
                           ["frame", "undercoat", "paint", "panel", "paint", "copper"],
                           at=(side * 2.444, 0, 0), profile=ellipse(24, .774), joints=(2, 4))
            flank.cover((2.203, 2.851, 5.177, 6.823), "undercoat", .034, slots=4)
            s.drive((side * 2.55, -3.982, -.277), .53, 3.275,
                    sides=24, intake=False, color="frame", accent="copper")
    return s


def armor():
    """Paired shoulder plates. Origin is midway between the contact pads."""
    s = Airframe("heavy_armor", "gunmetal")
    s.palette.update(paint="38424a", stripe="967657", copper="846349", alloy="697274")
    for side in SIDES:
        seat = (side * 1.6, 0, 0)
        s.loft([(-1.118, .12, .091, -.046), (-.86, .288, .153, -.074),
                (-.203, .314, .169, -.098), (.597, .287, .154, -.084),
                (.981, .221, .128, -.058), (1.131, .083, .102, -.051)],
               ["frame", "rubber", "seal", "seal", "frame"], at=seat, profile=OCTAGON)
        plate = s.loft([(-1.205, .171, .061, .011), (-.977, .304, .098, .058),
                        (-.452, .342, .146, .077), (.103, .336, .144, .081),
                        (.592, .295, .121, .066), (1.015, .213, .074, .017),
                        (1.195, .092, .039, -.003)],
                       ["alloy", "panel", "paint", "paint", "panel", "copper"],
                       at=seat, profile=OCTAGON, joints=(3,))
        plate.cover((1.107, 1.883, 4.11, 5.89), "frame", .012, slots=4)
        plate.stamp((3.227, 3.451, 4.037, 5.963), "stripe", .008)
        edge = 2 if side > 0 else 8
        plate.stamp((2.088, 2.844, edge - .343, edge + .343), "copper", .009)
    return s


def frontier():
    for heavy in (False, True):
        yield manta(heavy)
        yield scarab(heavy)


def regional():
    for make in (pirate, web_drone, traffic, cryo, vespera):
        yield make()
    yield from frontier()
    yield armor()
