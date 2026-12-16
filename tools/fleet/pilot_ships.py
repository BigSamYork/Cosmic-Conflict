"""Five player hulls. Keep receiver ledges aligned with GunAppearance.MOUNTS."""

from build_fleet import SIDES
from flight_geometry import Airframe, OCTAGON


def rook():
    s = Airframe("rook", "union")
    s.palette.update(paint="c4c9c5", stripe="913f31", glass="0d222b", light="719ba8")
    # The deep cabin carries a box spar through the midship bulkhead.
    cabin = s.fuselage([(-2.68, .56, .37, .03), (-2.59, .70, .46, .02),
                (-2.23, .90, .57, .04), (-1.50, 1.08, .67, .05),
                (-.66, 1.19, .72, .06), (.20, 1.17, .68, .04),
                (1.15, 1.01, .58, .03), (1.82, .87, .49, 0),
                (2.45, .70, .33, -.03), (2.89, .52, .20, -.08),
                (3.01, .47, .15, -.09)],
               stripe=(6, 7, 8), bands={0: "frame", 9: "alloy"}, joints=(2, 4, 7, 9))
    s.cockpit((0, .74, .61), (.715, 1.08, .665), rake=-.23)
    s.grille((0, -1.53, .69), (.43, .63, .094), 7, slope=.10)
    cabin.cover((7.16, 8.55, 6.75, 9.25), h=.015, catches=True)
    s.duct((0, 3.096, -.081), (.373, .242, .119), color="alloy", vanes=4)
    # Flush aft pressure hatch, framed by the lip of the tail casting.
    s.loft([(-2.763, .334, .216, .032), (-2.76, .373, .252, .032),
            (-2.79, .402, .271, .032), (-2.79, .451, .304, .032),
            (-2.741, .48, .323, .032), (-2.62, .49, .338, .032)],
           ["seal", "alloy", "steel", "frame", "alloy"], ends=("alloy", "frame"))
    s.block((0, -2.766, .047), (.17, .02, .035), "seal")
    for side in SIDES:
        edge = 0 if side > 0 else 16
        cabin.cover((2.29, 3.1, edge + side * .22, edge + side * 2.54),
                    "panel", .021, slots=4)
        s.foil(side, [(.64, 1.45, -1.75, -.02, .48),
                      (.99, 1.25, -1.63, .01, .43),
                      (1.27, .91, -1.47, .02, .345),
                      (1.36, .84, -1.42, .025, .327),
                      (1.71, .70, -1.36, .045, .298),
                      (1.84, .71, -1.35, .06, .305),
                      (2.12, .91, -1.36, .075, .39),
                      (2.53, .96, -1.37, .08, .41)],
               edge="frame", accent="alloy", root=1, tip=2, lamp=False, bands={2: "stripe"})
        pod = s.drive((side * 2.47, -2.175, .08), .592, 3.43, color="stripe",
                      accent="ceramic", sides=40, body=.82, port_lamp="red" if side < 0 else "green")
        pod.number((21.13, 21.52, 6.48, 4.65) if side > 0 else (21.52, 21.13, 13.52, 15.35), "14")
        # The upper casting carries the optional outer station. The aft slope
        # is exposed when the outer equipment is removed at the market.
        rail = s.loft([(-1.32, .12, .105, .55), (-.95, .28, .15, .61),
                       (-.73, .324, .155, .627), (.32, .334, .164, .618),
                       (.60, .306, .153, .59), (.94, .135, .085, .536)],
                      ["frame", "alloy", "paint", "undercoat", "alloy"], profile=OCTAGON,
                      at=(side * 2.42, 0, 0), joints=(2, 3))
        rail.cover((2.069, 2.963, 3.65, 6.35), "frame", .014, catches=True)
        rail.stamp((1.25, 1.69, 3.52, 6.48), "stripe", .01)
        s.loft([(-.47, .14, .17, .28), (-.13, .291, .237, .33),
                (.89, .326, .255, .305), (1.25, .262, .211, .265), (1.57, .17, .12, .20)],
               ["frame", "paint", "alloy", "frame"], at=(side * .945, 0, 0), profile=OCTAGON)
    return s


def hawk():
    s = Airframe("hawk", "patrol")
    s.palette.update(paint="718696", stripe="b78544", glass="0d222e")
    # Long needle nose and swept-forward tips. The ducts run alongside a
    # narrow keel, leaving both inlet lips clear when seen from forward.
    body = s.fuselage([(-3.66, .26, .19, -.01), (-3.12, .38, .30, .045),
                (-2.46, .50, .44, .06), (-1.64, .70, .499, .05),
                (-.57, .79, .505, .04), (.39, .76, .473, .018),
                (1.54, .64, .416, -.019), (2.38, .48, .315, -.038),
                (3.24, .33, .224, -.064), (3.98, .166, .112, -.083),
                (4.20, .074, .065, -.10)],
               stripe=(6, 7, 8), bands={0: "alloy", 9: "frame"}, joints=(3, 7, 8))
    s.cockpit((0, .81, .414), (.531, 1.57, .559), framed=False, rake=-.20)
    body.cover((7.07, 8.72, 6.636, 9.364), h=.011, catches=True)
    body.cover((2.36, 3.71, 6.26, 9.74), "undercoat", .019, slots=6)
    for side in SIDES:
        wing = s.foil(side, [(.44, 1.27, -3.03, -.08, .41),
                      (.96, 1.21, -2.53, -.11, .37),
                      (1.29, 1.34, -2.18, -.13, .33),
                      (1.77, 1.72, -1.71, -.105, .291),
                      (2.14, 2.02, -1.16, -.08, .231),
                      (2.95, 2.65, .24, -.034, .157),
                      (3.05, 2.71, .43, -.012, .144),
                      (3.38, 2.91, 1.21, .067, .117),
                      (3.48, 2.87, 1.52, .129, .099)], bands={5: "stripe"})
        wing.cover((4.21, 4.93, 6.36, 8.7), h=.011, catches=True)
        wing.cover((2.06, 3.42, 9.29, 9.92), "undercoat", .012, slots=4)
        wing.number((6.04, 6.85, 6.31, 7.48) if side > 0 else (6.85, 6.04, 6.31, 7.48), "27")
        s.drive((side * .57, -3.789, -.023), .531, 3.50, body=.94, sides=40, intake=False)
        s.duct((side * 1.254, .71, .272), (.294, 1.732, .197))
        tail = s.foil(side, [(.057, -.75, -3.18, .76, .148), (.45, -1.01, -3.11, .83, .111),
                      (1.11, -2.28, -3.31, 1.11, .067), (1.20, -2.46, -3.33, 1.16, .059),
                      (1.40, -2.83, -3.26, 1.27, .041)], bands={2: "stripe"},
               fin=True, lamp=False, accent="paint")
        tail.number((8.39, 6.54, 1.78, 1.32) if side > 0 else (6.54, 8.39, 1.78, 1.32),
                    "27", transpose=True)
        s.loft([(-.62, .15, .12, .18), (-.21, .235, .117, .188),
                (.89, .259, .145, .19), (1.57, .17, .085, .078)],
               ["alloy", "paint", "frame"], at=(side * .774, 0, 0))
    return s


def titan_casing(pod, side, upper):
    """Seat the four strakes, twin supply lines and thermal saddle in the skin."""
    # Each strake is shouldered on both sides of a sunken mounting bed.
    # Leave the inlet and aft nozzle castings uncut and interrupt every
    # line at the central ochre collar. The sections follow the pod taper.
    rail = [(.044, 0), (.14, -.012), (.24, -.012), (.31, .011),
            (.69, .011), (.76, -.012), (.86, -.012), (.956, 0)]
    rail_colors = ["frame", "seam", "alloy", "panel", "alloy", "seam", "frame"]
    feed = [(.05, 0), (.145, -.023), (.235, -.023), (.27, -.007),
            (.395, .005), (.605, .005), (.73, -.007), (.765, -.023),
            (.855, -.023), (.95, 0)]
    feed_colors = ["frame", "seam"] + ["copper"] * 5 + ["seam", "frame"]
    for bay in (18, 21):
        for face in (5, 10, 21, 26):
            pod.channel(bay, face, rail, rail_colors)
        for face in ((4, 27) if side > 0 else (11, 20)):
            pod.channel(bay, face, feed, feed_colors, .031)

    # The two half-shell tiles on each saddle meet either side of the
    # crown. Flip the lower set to the exposed underside of the ship.
    crown = 8 if upper else 24
    for a, b in ((18.25, 18.74), (21.47, 21.92)):
        for offset in (-.98, .02):
            v = crown + offset
            pod.stamp((a, b, v, v + .96), "ceramic", .012, cut=.063, seam=True)
    a, b = ((21.11, 21.32) if side > 0 else (21.32, 21.11))
    pod.number((a, b, crown + .79 * side, crown - .79 * side), "39")


def titan():
    s = Airframe("titan", "gunmetal")
    s.palette.update(paint="536879", stripe="b3814c", glass="11222b",
                     ceramic="a0a39e", copper="896349")
    # Preserve the four-corner stance and octagonal cabin of the CAD hull.
    # The lower booms sit farther forward than the upper ones, leaving the
    # low central docking ring clear in the hangar.
    body = s.fuselage([(-3.36, .68, .64, .10), (-3.23, .79, .74, .10),
                (-2.70, 1.02, .81, .13), (-1.90, 1.30, .91, .16),
                (-.52, 1.46, 1.01, .16), (.87, 1.49, 1.03, .14),
                (1.68, 1.32, .93, .07), (2.54, 1.14, .78, -.06),
                (3.32, .998, .67, -.18), (4.09, .69, .45, -.28),
                (4.55, .43, .26, -.32), (4.68, .35, .218, -.32)],
               bands={0: "frame", 10: "ceramic"}, stripe=(7, 8, 9), joints=(2, 4, 6, 9),
               profile=OCTAGON, bow=(.075, "frame", "alloy"))
    # The navigation insert is captured inside the ceramic nose ferrule.
    s.block((0, 4.615, -.32), (.183, .024, .072), "seal", .31, "steel")
    s.block((-.051, 4.641, -.32), (.096, .012, .017), "steel")
    s.barrel((0, -3.25, .10), [(-.49, .29), (-.44, .37), (-.45, .42), (-.52, .49),
              (-.52, .55), (-.46, .57), (-.16, .61), (0, .66)],
             ["rubber", "frame", "steel", "alloy", "frame", "seal", "alloy"], count=32)
    spine = s.loft([(-3.05, .20, .14, .82), (-2.13, .391, .267, .99),
            (-.87, .494, .283, 1.119), (.45, .587, .32, 1.137),
            (1.49, .71, .358, 1.118), (2.14, .73, .302, .933)],
           ["alloy", "paint", "stripe", "paint", "seal"], joints=(2, 3), profile=OCTAGON)
    spine.cover((3.15, 3.77, 4.28, 5.72), "undercoat", .021, slots=4)
    s.cockpit((0, 2.603, .837), (.861, 1.11, .83), faceted=True, panes=True, rake=-.677)
    for side in SIDES:
        edge = 0 if side > 0 else 10
        body.cover((6.41, 7.21, edge - .68, edge + .68), "undercoat", .026, slots=5)
        body.cover((8.23, 8.87, edge + side * .18, edge + side * 1.55),
                   "panel", .016, catches=True)
        s.loft([(1.52, .195, .132, -.28), (1.92, .35, .268, -.32),
                (3.23, .353, .272, -.37), (3.86, .215, .142, -.39)],
               ["frame", "paint", "alloy"], at=(side * .879, 0, 0), profile=OCTAGON)
        for upper in (False, True):
            sign = 1 if upper else -1
            y = -.34 if upper else .27
            height = 1.869 if upper else -1.653
            x = 4.365 if upper else 4.162
            wing = s.foil(side, [(.87, 1.99 + y, -2.14 + y, .105 + sign * .28, .60),
                          (1.31, 1.78 + y, -2.14 + y, .11 + sign * .521, .46),
                          (1.71, 1.58 + y, -2.16 + y, .11 + sign * .676, .371),
                          (2.32, 1.38 + y, -2.19 + y, .11 + sign * .86, .325),
                          (2.61, 1.25 + y, -2.22 + y, .11 + sign * .979, .301),
                          (3.25, 1.03 + y, -2.30 + y, .11 + sign * 1.25, .278),
                          (3.46, .972 + y, -2.34 + y, .11 + sign * 1.331, .284),
                          (3.72, 1.16 + y, -2.41 + y, .11 + sign * 1.451, .351),
                          (x, 1.39 + y, -2.54 + y, height, .403)],
                   root=1, tip=1, bands={5: "stripe"}, lamp=False)
            wing.cover((2.05, 3.29, 6.96, 8.44), "undercoat", .023, slots=4)
            if upper:
                wing.cover((3.61, 4.79, 6.34, 9.62), h=.02, catches=True)
            pod = s.drive((side * x, -3.42 + y, height), .753, 6.53, body=.923, sides=32,
                          port_lamp="red" if side < 0 else "green", door_wrap=4)
            titan_casing(pod, side, upper)
            # Scalloped saddles distribute each wing root into the nacelle.
            s.loft([(-2.37, .31, .271, -.102 * sign), (-1.89, .624, .479, -.09 * sign),
                    (-1.53, .686, .536, -.06 * sign), (.73, .681, .513, -.05 * sign),
                    (1.35, .598, .412, -.03 * sign), (1.79, .41, .305, 0)],
                   ["alloy", "frame", "paint", "alloy", "frame"],
                   at=(side * (x - .228), y, height), profile=OCTAGON, joints=(2,))
            if upper:
                # A low, faired socket remains when the upper station is
                # vacant. Its nose closes inside the leading-edge bevel.
                s.loft([(-.69, .129, .065, .92), (-.24, .293, .123, .985),
                        (.695, .321, .184, 1.016), (1.032, .30, .162, 1.001),
                        (1.285, .266, .135, .977), (1.46, .21, .113, .965),
                        (1.528, .186, .10, .963)],
                       ["frame", "frame", "panel", "paint", "alloy", "panel"],
                       at=(side * 2.45, 0, 0), profile=OCTAGON, bow=(.045, "frame", "alloy"))
    return s


def bastion():
    s = Airframe("bastion", "royal")
    s.palette.update(paint="716c80", stripe="a58f69", glass="181829", seal="322d40",
                     light="70b3c1")
    # A single broad, stepped bridge deck laps into both prow castings.
    s.fuselage([(-3.87, 1.26, .54, -.05), (-3.66, 1.62, .72, .01),
                (-2.96, 2.09, .827, .05), (-1.7, 2.30, .882, .05),
                (-.59, 2.17, .873, 0), (.29, 1.97, .65, -.05),
                (.78, 1.81, .51, -.10), (.94, 1.67, .37, -.16)],
               stripe=(3, 4), bands={0: "frame", 6: "alloy"}, joints=(2, 4),
               stern=(.143, "seal", "alloy"))
    # A split bay door sits inside the after frame between the engines.
    for side in SIDES:
        s.block((side * .438, -3.753, -.05), (.413, .052, .252), "undercoat", .31, "frame")
        s.block((side * .651, -3.81, -.05), (.068, .019, .097), "alloy", .28, "seal")
    s.loft([(-3.31, .591, .27, .748), (-2.7, 1.08, .45, .837),
            (-1.96, 1.41, .53, .884), (-.726, 1.59, .382, .75),
            (-.22, 1.47, .29, .592), (.43, 1.32, .20, .328)],
           ["frame", "alloy", "seal", "paint", "panel"], joints=(2, 4))
    s.duct((0, 1.065, -.095), (1.172, .734, .344), color="undercoat")
    for i in (-2, -1, 0, 1, 2):
        s.block((i * .353, .972, -.102), (.034, .077, .21), "alloy")
    s.cockpit((0, -1.23, 1.173), (1.181, .993, .587), rake=-.39, panes=True)
    for side in SIDES:
        x = side * 2.156
        arm = s.fuselage([(-3.74, .56, .60, -.11), (-3.16, .793, .77, -.08),
                    (-2.48, .946, .857, -.033), (-1.29, 1, .892, -.018),
                    (.25, .99, .834, -.014), (1.37, .90, .789, -.063),
                    (2.58, .78, .688, -.14), (3.31, .635, .592, -.212),
                    (3.77, .481, .467, -.22), (3.89, .438, .421, -.23)],
                   at=(x, 0, 0), stripe=(5, 6, 7), bands={0: "alloy", 8: "frame"},
                   joints=(2, 4, 5, 7), ends=("frame", "seal"))
        edge = 0 if side > 0 else 16
        arm.cover((2.23, 3.87, edge - 1.35, edge + 1.35), h=.025, catches=True)
        arm.cover((4.08, 4.86, edge - 1.58, edge + 1.58), "undercoat", .024, slots=5)
        arm.number((5.07, 5.60, 1.2, .01) if side > 0 else (5.60, 5.07, 14.8, 15.99), "63")
        arm.cover((7.19, 7.89, 6.41, 9.59), "panel", .016, catches=True)
        s.drive((x, -4.19, -.1), .74, 1.94, sides=40, intake=False)
        s.grille((x, 2.29, .54), (.437, .669, .102), 7, slope=-.16)
        s.grille((x, -2.275, .766), (.44, .431, .11), 4, slope=.052)
        s.loft([(-2.65, .14, .106, .477), (-2.19, .37, .236, .581),
                (-.54, .464, .248, .619), (.49, .378, .251, .483),
                (.768, .31, .178, .312)],
               ["frame", "paint", "paint", "alloy"], at=(side * 1.407, 0, 0), joints=(2,))
        s.block((x, 3.894, -.17), (.242, .046, .092), "frame", rim="alloy")
        s.block((x, 3.933, -.17), (.161, .022, .033), "light")
    return s


def emergency():
    s = Airframe("emergency", "rescue")
    s.palette.update(paint="ac673f", stripe="963f2e", ceramic="bfbfb4", glass="0c222a")
    base = s.fuselage([(-2.14, .951, .259, -.292), (-1.9, 1.31, .36, -.28),
                (-1.17, 1.56, .47, -.219), (-.44, 1.654, .492, -.193),
                (.68, 1.522, .411, -.226), (1.57, 1.252, .322, -.265),
                (1.993, .818, .246, -.297, -.179)],
               color="alloy", bands={1: "frame", 4: "paint"}, joints=(2, 4),
               bow=(.095, "frame", "alloy"))
    s.block((.173, 1.925, -.296), (.19, .047, .085), "seal", .25, "alloy")
    s.block((.173, 1.965, -.296), (.128, .014, .028), "ceramic")
    cabin = s.fuselage([(-1.89, .471, .46, .034), (-1.52, .704, .597, .066),
                (-.69, .785, .627, .128), (.29, .764, .642, .091),
                (1.13, .705, .573, .032), (1.89, .578, .405, -.033),
                (2.26, .432, .266, -.067), (2.37, .338, .198, -.097)],
               at=(-.69, 0, 0), stripe=(3, 4), joints=(1, 4, 6))
    s.cockpit((-.69, .86, .559), (.597, .909, .574), framed=False, rake=-.235)
    cabin.cover((1.19, 2.19, 5.63, 10.37), "panel", .023, catches=True)
    cabin.cover((2.38, 2.82, 6.38, 9.62), "undercoat", .023, slots=3)
    cabin.number((1.81, 1.31, 11, 12.7), "06")
    cabin.cover((5.09, 5.75, 6.38, 9.62), "panel", .018, catches=True)
    base.cover((2.73, 3.75, -.65, 1.15), "undercoat", .018, slots=5)
    s.duct((-.69, 2.499, -.103), (.304, .364, .149), color="paint", vanes=3)
    s.duct((0, -2.247, -.295), (.55, -.30, .178), color="frame", vanes=4)
    # On the Skiff the two inner ledges bear on different structures.
    # Wrap the port sill around the cockpit side and carry the starboard
    # saddle across the tank seam, leaving the rescue cross unobscured.
    seat = s.loft([(-.431, .116, .127, .339), (-.06, .265, .216, .397),
                   (.198, .289, .246, .396), (.91, .263, .225, .371),
                   (1.175, .235, .188, .294), (1.42, .136, .111, .19)],
                  ["alloy", "paint", "paint", "undercoat", "frame"],
                  at=(-1.19, 0, 0), profile=OCTAGON, joints=(3,))
    seat.stamp((2.076, 2.911, 8.19, 10.1), "stripe", .011)
    s.loft([(-.518, .071, .098, .669), (-.115, .197, .176, .738),
            (.124, .214, .173, .768), (.73, .207, .17, .754),
            (1.035, .174, .179, .683), (1.311, .092, .124, .571)],
           ["alloy", "frame", "frame", "undercoat", "alloy"],
           at=(.35, 0, 0), profile=OCTAGON, joints=(3,))
    # The straps follow the true radius at each end of the rescue tank.
    # The rescue mark is painted on the crown, within the same face grid.
    sections = [(-1.68, .092), (-1.63, .246), (-1.52, .407), (-1.33, .561),
                (-1.108, .633), (-1.064, .662), (-.936, .68), (-.898, .664),
                (-.63, .69), (-.49, .69), (-.357, .69), (-.18, .69), (-.05, .69),
                (.086, .69), (.381, .68), (.426, .703), (.529, .693),
                (.57, .661), (.932, .616), (.974, .63), (1.089, .607),
                (1.13, .557), (1.355, .456), (1.521, .304), (1.60, .128)]

    def tank(i, j):
        if i in (4, 6, 14, 16, 18, 20):
            return "alloy"
        if i in (5, 15, 19):
            return "steel"
        if i in (0, 23):
            return "paint"
        if (9 <= i <= 12 and 11 <= j < 13) or (i == 11 and 9 <= j < 15):
            return "stripe"
        return "ceramic"

    s.barrel((.764, .16, .267), sections, tank, count=48)
    s.barrel((.764, 1.68, .267), [(-.019, .233), (.033, .225), (.064, .184),
              (.092, .172), (.119, .176), (.139, .149), (.139, .104), (.108, .091)],
             ["alloy", "frame", "steel", "frame", "alloy", "steel", "seal"],
             ends=("alloy", "glass"), count=24)
    # Support the front head of the tank all the way down to the belly pan.
    s.loft([(1.24, .68, .301, -.079), (1.39, .6, .295, -.101),
            (1.586, .478, .241, -.13), (1.713, .322, .175, -.18)],
           ["frame", "paint", "alloy"], at=(.75, 0, 0), profile=OCTAGON)
    s.loft([(-1.47, .195, .163, -.05), (-.93, .27, .28, .04),
            (.82, .27, .311, .054), (1.37, .165, .202, -.034)],
           ["frame", "paint", "frame"], at=(1.31, 0, 0), joints=(2,))
    s.loft([(-1.37, .088, .141, -.04), (-.73, .221, .263, .042),
            (.615, .195, .283, .079), (1.38, .109, .127, .019)],
           ["frame", "paint", "alloy"], at=(-1.45, 0, 0))
    for side in SIDES:
        s.drive((side * 1.04, -2.25, -.13), .454, 1.626, sides=32, intake=False)
    return s


def players():
    for model in (rook, hawk, titan, bastion, emergency):
        yield model()
