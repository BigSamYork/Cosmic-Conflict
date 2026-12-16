"""Outboard equipment as seen from the bridge, including the animated bearing.

The common launch points belong to GunAppearance.muzzle_points. Root glazing,
side consoles and brows mask the rear mounting shoes on each hull. The separate
rotor sprites are drawn behind the open inspection wells in main.gd.
"""

from math import cos, sin, tau

from cockpit_geometry import Bridge, SIDES, oval, port, reflect


def rotor(b, x, y, phase):
    """Tilt the wheel in 3D and turn seven curved vanes under the fixed lights."""
    def radial(a, r, height=0):
        z = r * sin(a)
        return b.place((x + r * cos(a), y + .515 * z), 652 - .857 * z - height)

    def rim(name, section, paint):
        rows = [[radial(a * tau / 56, r, h) for r, h in section] for a in range(56)]
        b.bands(name, rows, paint, .31, circular=True, smooth=True)

    def sector(name, section, paint, theta, width):
        rows = [[radial(theta + a * width / 8, r, h) for r, h in section] for a in range(9)]
        b.bands(name, rows, paint, .21)

    # The rim fits beneath the exposed lip, leaving the hub visible when
    # the flight artwork is cropped to a taller or wider aspect ratio.
    ring = [radial(i * tau / 64, 39, -7) for i in range(64)]
    back = [radial(i * tau / 64, 39, -13) for i in range(64)]
    b.bands("Bearing well", [ring, back], "seal", .7)
    rim("Recess", [(33, -9), (39, -9), (38.5, 5), (36, 6), (33, 2)], "graphite")
    rim("Fixed race", [(32.8, -6), (35, -6), (34, 2), (32.8, 1)], "steel")
    rim("Thrust bearing", [(29, -6), (32.8, -6), (32.5, 1), (31.6, 2), (29, 2)], "blue glass")
    sector("Recess light", [(25.5, -6.7), (29.1, -6.7), (29.1, -5.3), (25.5, -5.3)],
           "lamp", -2.87, 2.07)
    rim("Moving rim", [(27, -2), (31, -2), (31, .8), (29, 1), (27, .6)], "grey")
    for j in range(7):
        angle = phase + tau * j / 7
        rows = []
        for i in range(9):
            t = i / 8
            a = angle + .21 * t + .32 * t * t
            width = .491 - .157 * t
            r = 7 + 21.6 * t
            rise = 3.5 - 1.71 * t
            rows.append([
                radial(a, r, rise), radial(a + .073, r, rise + .42),
                radial(a + width, r, -2.33), radial(a + width, r, -4.33),
                radial(a + .075, r, rise - 1.77),
            ])
        b.bands("Curved vanes", rows, ["alloy", "steel", "frame", "blue", "grey"], .18)
    # A single warm witness mark keeps the phase legible at low speed.
    sector("Witness mark", [(26.4, 1), (31.3, 1), (31.3, 3), (26.4, 3)],
           "pilot", phase + .36, .32)
    rim("Bearing", [(4, -8), (8.1, -8), (11.3, 1), (9.1, 6), (4, 6)], "alloy")
    rim("Black seal", [(2.5, -8), (7.67, -7), (7.67, 6.3), (3, 6.8)], "rubber")
    b.button(x, y, 5.68, 643, "grey", h=3.36, sides=8, thick=13, angle=phase)
    b.button(x, y, 2.53, 642, "rivets", h=1.42, sides=8, angle=phase)


def anchor(b, sign, design):
    seat = [(237, 624), (238, 551), (263, 541), (284, 550),
            (372, 550), (390, 557), (414, 638)]
    b.plate("Sill mounting shoe", reflect(seat, sign), 911, 101, "graphite", 4.61)
    for side in SIDES:
        x, y = port(314 + 60 * side, 584, sign)
        b.block(x, y, 12.4, 81.1, 906, "rubber", 2.11, 3.8, -.128 * sign,
                thick=33, name="Vibration mount")
    # The calibrated source is a slit in a dark optical head. The live
    # emitter supplies its own transient illumination in front of this.
    x, y = port(324, 496 if design == "plasma" else 492, sign)
    for w, h, d, color in [(50, 13, 854, "graphite"), (41, 8.4, 851, "seal"),
                            (31, 5.2, 848, "blue glass"), (17.3, 1.71, 847, "lamp")]:
        b.block(x, y - .43, w, h, d, color, min(.9, h * .2), min(3.7, h * .37),
                thick=14, name="Light guide")


def plasma(b, sign):
    anchor(b, sign, "plasma")
    outline = [(242, 553), (254, 521), (283, 498), (308, 492), (342, 492),
               (361, 501), (382, 533), (392, 557), (392, 610), (236, 616)]
    # Use an open annulus for the entire fairing. Indexing each contour by
    # the same angle leaves a real hole through the housing for the wheel.
    def shell(t, spread, lift):
        v = sin(t)
        r = spread * (1.0 + .156 * v)
        x = 324 - 8 * max(v, 0) + r * cos(t)
        return x, 528 + lift * v * (1 + .16 * v)

    def band(name, paint, profiles, edge):
        rows = []
        for contour, depth in profiles:
            rows.append([b.place(q, depth) for q in reflect(contour, sign)])
        b.bands(name, rows, paint, edge, circular=True)

    def ring(radius, depth):
        return oval(324, 528, radius, radius * .515, 56), depth

    outer = [shell(i * tau / 56, 62.7, 41.7) for i in range(56)]
    middle = [shell(i * tau / 56, 55, 36.4) for i in range(56)]
    band("Pressure casing", "blue", [(outer, 933), (outer, 888), (middle, 868),
                                     ring(38, 854), ring(37, 919)], 1.8)
    band("Inspection lip", "graphite", [ring(45, 862), ring(43, 850), ring(37.8, 847),
                                         ring(35, 849), ring(34.7, 896), ring(40, 889)], 1.03)
    band("Trim", "steel", [ring(43, 854), ring(41.3, 847),
                            ring(38.4, 846.57), ring(38, 853)], .69)
    band("Gasket", "rubber", [ring(35.4, 871), ring(37.9, 858),
                               ring(35, 855), ring(34.7, 859)], .29)
    # Rolled ceramic covers taper together at the front. The flexible
    # inboard mounting heel starts behind the inspection well.
    port_cover = [*outline[:3], (304, 493), (291, 505), (275, 520), (270, 551),
                  (268, 605), (234, 611)]
    starboard = [*outline[5:9], (355, 602), (360, 553), (372, 535), (361, 512), (351, 499)]
    b.plate("Outer ceramic saddle", reflect(port_cover, sign), 872, 84, "grey", 3.8)
    b.plate("Inner ceramic saddle", reflect(starboard, sign), 872, 84, "grey", 3.8)
    b.plate("Housing heel", reflect([(264, 557), (288, 548), (355, 548),
                                     (371, 555), (377, 631), (252, 639)], sign),
            885, 66, "frame", 4.52)
    b.strip(reflect([(256, 532), (267, 515), (283, 504)], sign), 7.1, 868,
            "amber", thick=11, bevel=1.34)
    b.strip(reflect([(367, 516), (377, 537), (380, 555)], sign), 7.1, 868,
            "amber", thick=11, bevel=1.34)
    for x, y in [(278, 532), (370, 531), (318, 554), (254, 550), (377, 550)]:
        b.screw(*port(x, y, sign), 2.83, 853 if x in (278, 370, 318) else 871)
    for i in range(4):
        b.block(*port(254 - i, 557 + i * 6.1, sign), 17.1, 4.57,
                871, "graphite", .7, .84, -.081 * sign, thick=9, name="Heat sink")


def tachyon(b, sign):
    anchor(b, sign, "tachyon")
    mantle = [(243, 540), (275, 513), (295, 497), (307, 491), (346, 491),
              (361, 512), (383, 549), (390, 614), (229, 623)]
    b.plate("Split casing", reflect(mantle, sign), 899, 80, "frame", 6.43)
    shell = [(237, 544), (269, 517), (295, 500), (352, 500), (374, 529),
             (386, 551), (387, 590), (233, 610)]
    b.plate("Receiver shell", reflect(shell, sign), 882, 32, "blue", 4.91)
    spine = [(265, 558), (295, 498), (306, 488), (344, 488), (350, 497),
             (352, 556), (344, 587), (278, 601), (259, 580)]
    b.plate("Central optical spine", reflect(spine, sign), 862, 78, "steel", 3.32)
    well = [(271, 555), (299, 498), (304, 495), (342, 495),
            (346, 555), (333, 585), (264, 589)]
    b.plate("Twin guide recess", reflect(well, sign), 858, 12, "carbon", 1.79)
    b.strip(reflect([(323, 499), (305, 559), (296, 585)], sign), 15.8, 853,
            "graphite", thick=22, bevel=1.47)
    b.strip(reflect([(323, 499), (305, 559), (296, 585)], sign), 8.77, 850,
            "grey", thick=14, bevel=1.17)
    for path in [[(310, 498), (285, 556), (276, 587)],
                 [(336, 498), (332, 556), (325, 583)]]:
        pts = reflect(path, sign)
        b.strip(pts, 10.9, 855, "rubber", thick=18, bevel=1.37)
        b.strip(pts, 6.73, 852, "blue glass", thick=9, bevel=.83)
        b.strip(pts, 2.19, 851, "guide", thick=9, bevel=.44)
    for path in [[(282, 514), (249, 549), (246, 581)],
                 [(358, 521), (373, 546), (374, 578)]]:
        pts = reflect(path, sign)
        b.strip(pts, 11.9, 877, "grey", thick=13, bevel=1.97)
        for end in (1, 2):
            b.screw(*pts[end], 3.01, 876.79)
    for x, y in [(300, 501), (342, 504), (273, 550), (347, 550)]:
        b.screw(*port(x, y, sign), 2.36, 857.37)


def equipment(name, maps):
    if name == "rotor":
        bridge = Bridge(name, (896, 336), maps=maps, flat=True)
        for i in range(32):
            rotor(bridge, i % 8 * 112 + 56, i // 8 * 84 + 42, tau * i / 32)
        return bridge, "guns/plasma_rotor.png"
    bridge = Bridge(name, maps=maps)
    for sign in SIDES:
        if name == "plasma":
            plasma(bridge, sign)
        elif name == "tachyon":
            tachyon(bridge, sign)
        else:
            raise ValueError(name)
    file = "upgrade_1_plasma_shroud" if name == "plasma" else "upgrade_2_outboard_autocannons"
    return bridge, f"guns/{file}.png"
