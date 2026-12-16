"""Fitted machinery on the destructible encounter rig.

Depth faces the pursuing pilot, along Blender -Y. Most dimensions are
fractions of a BossPart radius. The independently tracking heads and their
warning sockets use the encounter's metre scale instead.
"""

from math import cos, sin, tau

from build_fleet import SIDES
from flight_geometry import Airframe, OCTAGON, ellipse
from flight_panels import Surface


def polar(radius, angle, depth):
    return (radius * cos(angle), -depth, radius * sin(angle))


class Hardware(Airframe):
    def __init__(self, name, livery="gunmetal"):
        super().__init__(name, livery)
        self.palette.update(paint="485966", undercoat="333f49", panel="394852", stripe="9d7449",
                            ceramic="aea999", copper="926043", steel="7e898b", alloy="5b6467",
                            frame="343a40", seam="1c2329", rubber="14191e")
        self.light_levels = {}

    def aperture(self, start, radius, x=0, z=0, hot=False):
        """Shade the outer portion of an emitter where it meets the bezel."""
        for i in range(start, len(self.vertices)):
            u, _, v = self.vertices[i]
            d = ((u - x)**2 + (v - z)**2) / radius**2
            gain = .045 + .955 * max(0, 1 - d)**2
            if hot:
                # Amber glass and firebrick absorb blue more strongly than red.
                self.light_levels[i] = (gain**.42, gain**1.39, gain**3.51)
            else:
                self.light_levels[i] = (gain, gain, gain)

    def turn(self, section, finish, *, count=40, ends=None):
        """Continuous turned skin from a depth/radius profile."""
        rows = [[polar(r, tau * j / count, d) for j in range(count)] for d, r in section]
        self.bands(rows, finish, reverse=False, ends=ends)
        return Surface(self, rows, False)

    def casing(self, profile, finish, *, ends, centre=(0, 0), shape=OCTAGON):
        """Projection, half-width and half-height relative to the module face."""
        x, z = centre
        rows = [[(x + w * u, -d, z + h * v) for u, v in shape] for d, w, h in profile]
        self.bands(rows, finish, reverse=False, ends=ends)
        return Surface(self, rows, False)

    def arc(self, centre, sweep, section, finish, steps=6):
        """Bevelled arc with solid ends. Each radial station can sweep
        through a different angle before the edge meets the next sector.
        """
        rows = []
        start = len(self.faces)
        for k in range(steps + 1):
            a = centre + sweep * (k / steps - .5)
            rows.append([polar(r, a + shift, d) for r, d, shift in section])
        self.bands(rows, "frame", reverse=True, smooth=False, ends=("seal", "seal"))
        for i in range(steps):
            for j in range(len(section)):
                self.finishes[start + i * len(section) + j] = finish if isinstance(finish, str) else finish[j]

    def rotor(self, count, sections, color):
        """An overlapping twisted blade with heel, leading edge and heel return."""
        path = [(-1, .12), (-.91, .46), (-.68, .74), (.079, .963), (.598, .726),
                (1, .136), (.932, -.44), (.492, -.66), (-.661, -.73), (-.944, -.399)]
        for i in range(count):
            a = i * tau / count
            rows = []
            for r, d, twist, sweep, height in sections:
                rows.append([polar(r, a + twist + u * sweep, d + v * height) for u, v in path])

            def surface(j, k):
                if k in (0, 1):
                    return "steel" if color == "alloy" else "stripe"
                if k in (4, 5, 6):
                    return "frame"
                return color if j else "alloy"

            self.bands(rows, surface, reverse=True, ends=("frame", "seal"))


def housing():
    """A fixed-diameter return flange reaches each module's aft socket,
    including the short ground mounts with the greatest face offset.
    """
    s = Hardware("boss_reactor_body")
    rings = [(-.507, .741), (-.45, .863), (-.364, .944), (-.311, .944),
             (-.304, .988), (-.285, 1.013), (-.244, 1.013), (-.228, .988),
             (-.189, .984), (-.146, .999), (.142, .999), (.21, .986),
             (.226, .962), (.238, .962), (.25, .989), (.314, .989),
             (.361, .925), (.414, .88), (.519, .868), (.564, .871),
             (.579, .932), (.627, .932), (.658, .871), (.72, .815)]
    metal = ["seal", "frame", "undercoat", "alloy", "frame", "steel", "alloy",
             "seal", "panel", "paint", "panel", "frame", "rubber", "frame", "alloy",
             "frame", "undercoat", "seal", "alloy", "frame", "copper", "alloy", "frame"]

    def skin(i, j):
        if i in (8, 9, 10) and j % 8 == 0:
            return "frame"
        return metal[i]

    drum = s.turn(rings, skin, count=48, ends=("seal", "frame"))
    for j in range(4, 48, 8):
        drum.cover((9.135, 9.882, j - 1.681, j + 1.681), "undercoat", .036, slots=4)
    return s


def reactor(core=False):
    s = Hardware("boss_core" if core else "boss_generator")
    s.palette.update(light="a8e4d9" if core else "e2a748",
                     stripe="498892" if core else "b57a45", copper="925635")
    # The stepped seat and well are one watertight shell. The emitter
    # lives inside the recess and the containment ring turns around it.
    s.turn([(-.464, .712), (-.386, .812), (-.361, .915), (-.279, .958),
            (-.258, 1.011), (-.213, 1.029), (-.189, 1.023), (-.177, .996),
            (-.159, .972), (-.09, .987), (-.014, .946), (.048, .861),
            (.063, .805), (.063, .758), (.038, .726), (-.097, .676),
            (-.119, .654), (-.12, .398), (-.076, .357), (-.063, .291)],
           ["frame", "undercoat", "panel", "frame", "alloy", "steel", "copper",
            "frame", "alloy", "panel", "alloy", "frame", "steel", "seal", "undercoat",
            "stripe", "panel" if core else "light", "frame", "alloy"],
           count=48, ends=("frame", "light"))
    for i in range(12):
        s.arc(i * tau / 12, .461,
              [(.811, -.048, 0), (.958, -.088, 0), (1.012, -.089, 0),
               (1.008, -.037, 0), (.925, .052, .008), (.832, .074, .017),
               (.811, .059, .019)],
              ["frame", "seal", "alloy", "panel" if i % 3 else "ceramic",
               "steel", "stripe", "seal"], 4)
    if core:
        for i in range(3):
            s.arc(i * tau / 3, 1.882,
                  [(.437, -.127, .134), (.712, -.127, 0), (.769, -.007, 0),
                   (.73, .068, 0), (.656, .095, .033), (.554, .115, .064),
                   (.49, .092, .078), (.44, .039, .114)],
                  ["seal", "alloy", "frame", "copper", "alloy", "ceramic", "frame", "stripe"], 10)
        start = len(s.vertices)
        s.turn([(-.116, .462), (-.019, .469), (.04, .447), (.064, .417),
                (.069, .37), (.052, .35), (.031, .301), (.061, .266),
                (.087, .219), (.107, .174), (.119, .115), (.126, .052)],
               ["seal", "frame", "alloy", "steel", "seal", "stripe", "alloy",
                "light", "light", "light", "light"], count=36, ends=("seal", "light"))
        s.aperture(start, .288)
    else:
        s.rotor(9, [(.192, .019, -.121, .318, .056), (.274, .039, -.062, .343, .085),
                    (.394, .079, .042, .294, .085), (.538, .086, .177, .277, .071),
                    (.671, .053, .365, .228, .049), (.739, .019, .46, .218, .028)], "copper")
        start = len(s.vertices)
        s.turn([(-.128, .199), (-.033, .248), (.063, .258), (.118, .226),
                (.158, .174), (.161, .137), (.14, .118), (.133, .082), (.144, .037)],
               ["seal", "frame", "alloy", "copper", "steel", "frame", "rubber", "light"],
               count=32, ends=("frame", "light"))
        s.aperture(start, .121)
    return s


def iris():
    s = Hardware("boss_iris")
    s.palette.update(paint="48545c", panel="414a52", copper="877058")
    # The cylindrical return sits behind the face of both round and
    # rectangular modules while the blocker itself clears the moving hub.
    s.turn([(-.475, .789), (-.41, .847), (.068, .854), (.127, .879),
            (.166, .893), (.223, .891), (.27, .826), (.27, .753),
            (.234, .717), (.241, .058)],
           ["seal", "undercoat", "frame", "alloy", "steel", "frame", "copper", "seal", "seam"],
           count=48, ends=("seal", "frame"))
    for i in range(8):
        # Radial leaves overlap under a narrow lapped leading edge. The
        # backing plate also closes the tiny central clearance.
        angle = tau * i / 8
        rows = []
        for r, angle_bias, crown in ((.034, .992, .384), (.184, .765, .364), (.429, .389, .331),
                                     (.644, .128, .299), (.771, 0, .267)):
            rows.append([polar(r, angle + angle_bias + step, depth)
                         for step, depth in ((-.043, .217), (-.043, crown + .019),
                                             (.02, crown + .026), (.111, crown + .009),
                                             (.469, crown), (.823, crown - .026),
                                             (.823, .216))])
        s.bands(rows, lambda j, k: ("frame", "alloy", "steel", "panel" if i % 2 else "paint",
                                    "panel", "undercoat", "frame")[k],
                reverse=True, smooth=False, ends=("frame", "seal"))
    s.turn([(.214, .083), (.372, .083), (.397, .071), (.406, .049)],
           ["undercoat", "alloy", "frame"], count=18, ends=("seal", "seal"))
    return s


def turret_base():
    s = Hardware("boss_turret_base")
    foot = s.barrel((0, 0, 0), [(-.528, 3.11), (-.307, 3.579), (-.166, 3.711), (.081, 3.717),
                                (.243, 3.52), (.395, 3.358), (.426, 3.156), (.42, 3.023),
                                (.305, 2.961), (.305, 2.673), (.511, 2.643), (.687, 2.364),
                                (.783, 1.941), (.813, 1.674)],
                    ["seal", "alloy", "frame", "panel", "paint", "steel", "frame",
                     "seal", "rubber", "alloy", "frame", "alloy", "steel"],
                    axis="z", count=48, ends=("seal", "seal"))
    for i in range(6):
        theta = i * 8
        foot.stamp((2.086, 2.927, theta + .092, theta + 1.481), "copper", .061)
    return s


def launcher(warning=False):
    s = Hardware("boss_launch_warning" if warning else "boss_launcher")
    s.palette.update(paint="3f4e59", light="cc4d31", copper="95664a")
    if not warning:
        head = s.fuselage([(-2.397, 1.878, .817, .139), (-2.067, 2.549, 1.113, .138),
                           (-1.281, 2.957, 1.368, .164), (-.642, 3.14, 1.47, .102),
                           (.833, 3.199, 1.49, .087), (1.897, 3.242, 1.54, .072),
                           (3.242, 3.261, 1.631, .025), (3.479, 3.184, 1.583, .016),
                           (3.614, 3.098, 1.526, .008)],
                          joints=(2, 5, 6), profile=ellipse(32, .452),
                          bands={0: "frame", 1: "panel", 5: "panel", 6: "alloy", 7: "frame"},
                          ends=("seal", "seal"))
        for j in (0, 16):
            head.cover((2.321, 4.318, j - 1.913, j + 1.913), "frame", .077, slots=5)
        head.cover((3.126, 3.892, 6.266, 9.734), "undercoat", .063, catches=True)
        s.barrel((0, -.213, 0), [(-1.636, 1.326), (-1.611, 1.791), (-1.476, 1.882),
                                  (-1.331, 1.879), (-1.164, 1.988), (-.896, 1.739)],
                 ["seal", "alloy", "frame", "undercoat", "frame"], axis="z", count=28)
    for x in (-2, 0, 2):
        for side in SIDES:
            centre = (x, 0, side * .75)
            if warning:
                # Only the convex lens is tintable. The gasket overlaps the
                # fixed recess even while its parent tracks and recoils.
                s.barrel(centre, [(3.664, .395), (3.761, .459), (3.834, .457),
                                  (3.866, .417), (3.892, .397), (3.933, .286), (3.952, .131)],
                         ["seal", "frame", "alloy", "seal", "light", "light"],
                         count=20, ends=("rubber", "light"))
            else:
                s.barrel(centre, [(3.414, .657), (3.679, .699), (3.775, .687),
                                  (3.842, .647), (3.931, .631), (3.994, .593),
                                  (4.012, .558), (4.011, .514), (3.961, .479),
                                  (3.833, .449), (3.733, .426)],
                         ["frame", "panel", "frame", "alloy", "copper", "steel",
                          "frame", "alloy", "seal", "rubber"],
                         count=24, ends=("frame", "rubber"))
    return s


def fittings():
    yield housing()
    yield reactor()
    yield reactor(core=True)
    yield iris()
    yield turret_base()
    yield launcher()
    yield launcher(warning=True)
