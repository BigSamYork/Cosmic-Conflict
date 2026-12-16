"""Concave collectors, thermal chambers and standalone orbital modules."""

from math import cos, sin, tau

from boss_hardware import Hardware
from build_fleet import SIDES
from flight_geometry import OCTAGON, ellipse
from boss_systems import PLATE


def furnace():
    s = Hardware("boss_furnace")
    s.palette.update(paint="443937", panel="4d423c", ceramic="7a6450",
                     copper="9b5d39", light="fff29c")
    # The outer octagon shields a continuous glowing cavity. A stepped
    # transition to the hot lining separates the tile ends at the throat.
    s.turn([(-.479, .652), (-.383, .788), (-.305, .831), (-.267, .914),
            (-.202, .951), (-.164, .952), (-.132, .893), (-.095, .912),
            (.201, .947), (.322, .901), (.332, .773), (.296, .673),
            (.205, .595), (.198, .581), (.161, .576), (.117, .57), (.085, .521),
            (.071, .475), (.039, .46), (-.014, .448), (-.053, .401), (-.058, .367)],
           ["seal", "frame", "copper", "alloy", "steel", "frame", "seal", "panel", "frame",
            "copper", "paint", "seal", "copper", "panel", "ceramic", "frame", "panel",
            "copper", "frame", "copper", "seal"],
           count=32, ends=("frame", "frame"))
    for i in range(8):
        a = tau * i / 8
        s.arc(a, .742, [(.722, .21, 0), (.937, -.121, 0), (1.018, -.082, 0),
                      (1.034, .163, 0), (.966, .312, 0), (.866, .383, 0),
                      (.753, .361, 0), (.691, .318, 0), (.655, .258, 0)],
              ["frame", "alloy", "paint", "undercoat", "panel", "ceramic",
               "copper", "paint", "seal"], 3)
        for j in range(2):
            s.arc(a + (j - .5) * .391, .354, [(.491, .039, 0), (.713, .214, 0),
                  (.717, .299, 0), (.664, .303, 0), (.594, .246, 0), (.527, .129, 0),
                  (.486, .094, 0)], ["seal", "paint", "frame", "panel", "ceramic", "paint", "frame"], 3)
    start = len(s.vertices)
    s.turn([(-.101, .374), (-.024, .407), (-.009, .398), (.012, .361), (.006, .309),
            (-.007, .248), (-.019, .138), (-.024, .046)],
           ["seal", "copper", "light", "light", "light", "light", "light"],
           count=32, ends=("seal", "light"))
    s.aperture(start, .412, hot=True)
    return s


def turbine():
    s = Hardware("boss_tide_turbine", "tide")
    s.palette.update(paint="466775", panel="2c4957", alloy="6b8187",
                     steel="9cadab", light="7cd6bc")
    s.turn([(-.502, .648), (-.418, .8), (-.346, .92), (-.274, .982), (-.181, 1.012),
            (-.157, 1.012), (-.127, .984), (-.089, .982), (.027, 1.016),
            (.179, .973), (.229, .918), (.243, .829), (.215, .785),
            (.157, .744), (-.094, .727), (-.166, .672), (-.206, .555), (-.221, .281)],
           ["seal", "undercoat", "frame", "panel", "alloy", "frame", "seal", "alloy",
            "paint", "panel", "alloy", "steel", "paint", "panel", "seal", "panel", "rubber"],
           count=48, ends=("seal", "rubber"))
    for i in range(12):
        s.arc(tau * i / 12, .439,
              [(.858, .191, 0), (.975, .054, 0), (1.012, .072, 0), (.987, .164, 0),
               (.933, .232, 0), (.872, .25, 0)],
              ["frame", "alloy", "panel", "paint", "alloy", "frame"], 3)
    s.rotor(7, [(.136, .069, .294, .381, .091), (.205, .098, .173, .414, .095),
               (.316, .124, .012, .392, .083), (.508, .076, -.244, .35, .066),
               (.648, .003, -.389, .29, .053), (.748, -.073, -.428, .239, .045)], "alloy")
    start = len(s.vertices)
    s.turn([(-.236, .195), (-.057, .213), (.093, .213), (.165, .197), (.231, .161),
            (.248, .136), (.239, .102), (.249, .079), (.269, .041)],
           ["frame", "panel", "alloy", "paint", "steel", "seal", "light", "light"],
           count=24, ends=("seal", "light"))
    s.aperture(start, .139)
    return s


def receiver():
    s = Hardware("boss_solar_receiver", "desert")
    s.palette.update(paint="7f573c", panel="554637", copper="b58049",
                     alloy="877360", steel="c2ab76", light="ffdf8a")
    # Radial panel gaps expose the continuous backing bowl. Shorter inner
    # facets have different normals from their outer partners.
    s.turn([(-.481, .629), (-.39, .73), (-.249, .787), (-.197, .85),
            (-.101, .878), (.069, .97), (.139, 1.008), (.208, 1.021), (.296, 1.003),
            (.346, .96), (.347, .913), (.302, .884), (.282, .863),
            (.112, .729), (.004, .574), (-.052, .403), (-.092, .219)],
           ["frame", "panel", "alloy", "frame", "paint", "panel", "steel", "panel",
            "alloy", "steel", "panel", "seal", "frame", "frame", "seal", "frame"],
           count=48, ends=("seal", "frame"))
    for i in range(12):
        a = tau * i / 12
        s.arc(a, .491, [(.188, -.115, 0), (.553, -.034, 0), (.585, .056, 0),
                      (.546, .071, 0), (.369, .021, 0), (.21, -.003, 0)],
              ["frame", "alloy", "panel", "copper", "steel", "frame"], 4)
        s.arc(a, .504, [(.574, -.024, 0), (.879, .254, 0), (.894, .319, 0),
                      (.866, .331, 0), (.741, .212, 0), (.593, .102, 0)],
              ["frame", "alloy", "panel", "steel" if i%3 else "copper", "copper", "frame"], 4)
    start = len(s.vertices)
    s.turn([(-.123, .188), (-.026, .248), (.076, .237), (.169, .184), (.237, .146),
            (.246, .126), (.255, .101), (.281, .063), (.288, .024)],
           ["frame", "panel", "copper", "frame", "steel", "light", "light", "light"],
           count=24, ends=("seal", "light"))
    s.aperture(start, .174)
    return s


def lens():
    s = Hardware("boss_thermal_lens")
    s.palette.update(paint="594541", panel="534642", copper="996647",
                     steel="9f8779", light="ffb14c")
    # The turret mount and heat shield merge into a long projected bore.
    case = s.turn([(-3.882, 1.896), (-3.661, 2.237), (-3.147, 2.69), (-2.747, 2.789),
                   (-2.424, 2.881), (-2.019, 2.882), (-1.88, 2.744), (-1.65, 2.742),
                   (-1.51, 2.881), (1.285, 2.872), (1.44, 2.745), (1.59, 2.761),
                   (1.764, 2.907), (2.119, 2.941), (2.661, 2.858), (3.411, 2.74),
                   (3.653, 2.61), (3.788, 2.384), (3.739, 2.18), (3.587, 1.993),
                   (3.066, 1.613), (2.788, 1.337), (2.581, .924)],
                 ["frame", "alloy", "undercoat", "panel", "alloy", "frame", "seal",
                  "frame", "paint", "alloy", "seal", "frame", "alloy", "panel", "undercoat",
                  "alloy", "frame", "copper", "panel", "seal", "frame", "seal"],
                 count=48, ends=("frame", "rubber"))
    for j in range(0, 48, 8):
        case.cover((8.116, 8.872, j - 2.531, j + 2.531), "undercoat", .108, slots=6)
        # Slotted band around the forward barrel takes up the lens shield.
        s.arc(tau * j / 48, .972, [(2.735, 2.081, 0), (2.982, 2.183, 0), (3.014, 2.371, 0),
              (2.875, 3.159, .016), (2.738, 3.395, .029), (2.663, 3.423, .025)],
              ["frame", "steel", "panel", "copper", "frame", "seal"], 6)
    for i in range(10):
        s.arc(tau * i / 10, .618,
              [(.986, 2.583, .417), (1.509, 2.791, .196), (2.129, 3.481, .078),
               (2.01, 3.619, 0), (1.858, 3.612, .064), (1.544, 3.449, .211),
               (1.326, 3.339, .337), (1.155, 3.21, .475)],
              ["seal", "panel", "frame", "copper", "steel" if i%2 else "frame",
               "panel" if i%2 else "undercoat", "alloy", "frame"], 5)
    start = len(s.vertices)
    s.turn([(2.369, 1.161), (2.755, 1.24), (3.067, 1.216), (3.213, 1.164),
            (3.277, 1.03), (3.352, .947), (3.476, .829), (3.563, .664),
            (3.612, .491), (3.646, .318), (3.664, .138)],
           ["seal", "frame", "copper", "glass", "glass", "glass", "glass", "light", "light", "light"],
           count=36, ends=("seal", "light"))
    s.aperture(start, .751, hot=True)
    # Broad bottom foot remains inside the encounter's original hit volume.
    s.loft([(-2.967, 1.896, 2.412, .134), (-2.907, 2.061, 2.613, .136),
            (-2.517, 2.128, 2.666, .136), (-1.746, 1.911, 2.327, .2)],
           ["alloy", "frame", "panel"], axis="z", profile=OCTAGON)
    return s


def scanner():
    s = Hardware("boss_scanner", "patrol")
    s.palette.update(paint="77828b", steel="9ca4a5", light="78a4b6")
    profile = [(-.46, .181), (-.306, .219), (-.113, .236), (-.067, .375),
               (.019, .522), (.145, .661), (.29, .791), (.525, .94),
               (.598, 1.003), (.751, 1.011), (.838, .982), (.827, .961),
               (.737, .943), (.529, .82), (.331, .659), (.169, .462),
               (.062, .281), (.018, .143)]
    skins = ["alloy", "frame", "seal", "panel", "panel", "undercoat", "undercoat",
             "frame", "alloy", "paint", "steel", "alloy", "paint", "steel", "steel",
             "paint", "alloy"]
    s.casing([(d, 4.55 * r, 2.16 * r) for d, r in profile],
             lambda i, j: "alloy" if i > 11 and j%8 == 0 else skins[i],
             ends=("frame", "frame"), shape=ellipse(96))
    for i in range(12):
        a = tau * i / 12
        s.tube([(4.55 * r * cos(a), -d, 2.16 * r * sin(a))
                for d, r in [(-.173, .15), (-.19, .288), (-.123, .453), (.037, .633),
                            (.189, .766), (.429, .924), (.631, .979)]],
               [.126, .124, .12, .109, .095, .083, .063], "alloy", 8)
    s.turn([(-.309, .47), (.146, .466), (.177, .314), (.147, .239)],
           ["frame", "steel", "seal"], count=24)
    for i in range(3):
        a = tau * i / 3 + tau / 4
        s.tube([(4.55 * r * cos(a), -d, 2.16 * r * sin(a))
                for d, r in [(.441, .821), (.671, .776), (1.07, .557),
                            (1.643, .147), (1.71, .009)]],
               [.137, .113, .083, .079, .084], "frame", 10)
    s.turn([(1.379, .148), (1.53, .248), (1.627, .257), (1.898, .236),
            (1.969, .199), (1.994, .173), (1.939, .137)],
           ["frame", "copper", "panel", "steel", "frame", "rubber"],
           count=20, ends=("seal", "glass"))
    return s


def hangar():
    s = Hardware("boss_drone_hangar", "cryo")
    s.palette.update(paint="96a9b3", panel="69808f", ceramic="c1c8c6", light="6abace")
    # The back wall and common roof enclose two launch throats. Distinct
    # inner chevrons remain visible from a pursuit angle below the deck.
    s.casing([(-3.415, 2.788, 1.474), (-3.088, 3.312, 1.823), (-2.411, 3.736, 2.147),
              (-1.092, 3.888, 2.281), (.147, 3.954, 2.326), (.387, 3.882, 2.26)],
             ["frame", "alloy", "panel", "paint", "frame"], ends=("frame", "seal"), shape=PLATE)
    for side in SIDES:
        x = side * 1.919
        s.casing([(.206, 1.849, 1.99), (.627, 1.964, 2.108),
                  (2.227, 1.953, 2.191), (2.837, 1.862, 2.137),
                  (3.158, 1.82, 2.079), (3.274, 1.714, 1.969),
                  (3.266, 1.539, 1.841), (3.11, 1.466, 1.671),
                  (2.928, 1.422, 1.602), (2.468, 1.402, 1.57),
                  (2.377, 1.367, 1.507), (.719, 1.36, 1.482), (.549, 1.321, 1.428)],
                 ["alloy", "panel", "paint", "panel", "alloy", "ceramic", "steel",
                  "frame", "seal", "alloy", "seal", "rubber"],
                 centre=(x, -.049), ends=("frame", "rubber"), shape=PLATE)
        for sign in SIDES:
            for k in range(3):
                y = -2.977 + k * .694
                s.block((x + sign * 1.412, y, -.598), (.079, .266, .081), "alloy", rim="seal")
                s.block((x + sign * 1.327, y, -.598), (.021, .201, .037), "light", rim="steel")
            s.block((x + sign * .683, -2.119, -1.569), (.087, .998, .087), "alloy", rim="frame")
            s.block((x + sign * .683, -2.928, -1.488), (.05, .121, .031), "light")
        for k in range(3):
            s.block((x, -.576, .526 * k - .612), (1.301, .081, .056), "seal")
        s.grille((side * 2.191, -.142, 2.317), (.753, .944, .083), slots=5)
    s.casing([(-2.329, 3.127, .41), (-1.772, 3.523, .511), (.366, 3.689, .484),
              (2.183, 3.706, .366), (2.964, 3.408, .219), (3.269, 3.168, .151)],
             ["alloy", "panel", "paint", "paint", "ceramic"],
             ends=("frame", "alloy"), centre=(0, 1.91), shape=PLATE)
    s.casing([(-2.089, 3.286, .295), (-1.723, 3.681, .352), (.518, 3.793, .337),
              (2.747, 3.72, .246), (3.398, 3.29, .115)],
             ["panel", "frame", "alloy", "frame"], ends=("frame", "alloy"),
             centre=(0, -2.05), shape=PLATE)
    return s


def optics():
    yield furnace()
    yield turbine()
    yield receiver()
    yield lens()
    yield scanner()
    yield hangar()
