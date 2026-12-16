"""Canopy hoops, seals and side consoles matched to the pilot ships."""

from math import cos, sin

from cockpit_geometry import SIDES, cubic, port, reflect


def side_consoles(b, color):
    for sign in SIDES:
        shell = [(-128, 553), (41, 558), (228, 614), (274, 728), (293, 799), (290, 889), (-141, 887)]
        b.plate("Side console", reflect(shell, sign), 626, 87, "graphite", 5.1)
        cheek = [(-88, 581), (47, 578), (185, 619), (221, 641), (269, 781), (259, 833), (-91, 828)]
        b.plate("Knee guard", reflect(cheek, sign), 599, 44, "frame", 4.81)
        lower = [(-28, 699), (71, 691), (217, 629), (257, 740), (266, 821), (-54, 823)]
        b.plate("Removable identification panel", reflect(lower, sign), 590, 26, "graphite", 1.54)
        border = [(77, 709), (229, 645), (236, 670), (117, 719), (77, 731)]
        b.plate("Console strip", reflect(border, sign), 585, 14, color, 1.16)
        for x, y in [(106, 729), (213, 695), (239, 755), (59, 614)]:
            b.screw(*port(x, y, sign), 3.1, 586.46)
        for i in range(4):
            x, y = port(126 + 21 * i, 763 - 7.84 * i, sign)
            b.block(x, y, 13.76, 35.73, 579.4, "seal", .62, 1.1, sign * .366)
            b.block(x, y, 11.36, 28.3, 577.1, "frame", 1.61, 1.6, sign * .366)
            b.block(x, y + 4.6, 9.32, 12.1, 575.1, "carbon", .73, 1.14, sign * .366)
        b.strip(reflect([(97, 743), (200, 704)], sign), 1.91, 585, "steel", center=1.5)
        for i in range(3):
            x, y = port(24 + 18 * i, 726, sign)
            b.button(x, y, 8.46, 578.3, "carbon")
            b.button(x, y, 6.17, 574.1, "grey", sides=10)
            b.button(x - sign, y - 2, 4.04, 571.1, "amber" if i == 0 else "rubber")
    # Matching guard on the unlabeled side, with an inset vent bank.
    b.block(1216, 672.4, 135, 34, 574, "rubber", 1.97, 4.6, .401, 24)
    b.block(1216, 672.4, 129, 30, 573.1, "grey", 1.83, 2.8, .401)
    b.block(1216, 672.4, 110, 24, 572.3, "carbon", 1.36, 3.61, .401)
    for i in range(-6, 7):
        b.block(1216 + 7.4 * i, 672.4 + 3.13 * i, 3.47, 19.5,
                571.39, "frame", .47, .917, .634)
    for i in (-1, 1):
        b.screw(1216 + 53.7 * i, 672.4 + 22.8 * i, 2.83, 572.61)


def sill(b, points, sign, color):
    line = reflect(points, sign)
    b.rail("Canopy sill", line, [(v * -sign, d) for v, d in [
        (-12, 655), (-8, 632), (-2, 615), (13, 607), (22, 633), (24, 681), (-17, 681)]],
        "hood", 2.38, smooth=True)
    b.strip(line, 4, 647, "rubber", thick=26, center=14.5 * sign, bevel=1.1)
    b.strip(line, 2.6, 626, "steel", thick=13, center=8.67 * sign, name="Sill bead")
    b.strip(line, 8.36, 606, color, thick=11.6, center=-3.36 * sign, bevel=1.2, name="Sill enamel")
    b.strip(line, 3.3, 607, "carbon", thick=16, center=-10.8 * sign, bevel=.87)


def rail(b, path, sign, color, width=1):
    pts = reflect(path, sign)
    section = [(-20, 779), (-17, 751), (-12, 746), (-7, 738), (9, 738),
               (14, 748), (16.5, 767), (16, 785), (-19, 788)]
    b.rail("Pressure bow", pts, [(u * width * -sign, d) for u, d in section],
           "graphite", 1.47, smooth=True)
    b.strip(pts, 6, 758, "rubber", center=-17.7 * width * sign, thick=31, bevel=1.1)
    b.strip(pts, 2.47, 747, "steel", center=-14.5 * width * sign, thick=14, name="Bow bead")
    b.strip(pts, 3.87, 755, "seal", center=18.3 * width * sign, thick=31, bevel=.88)
    b.strip(pts, 12.8 * width, 735.17, color, center=-.7 * sign, thick=18, bevel=1.1, name="Bow enamel")


def bands(b, path, sign, swatch, starts):
    for first, last in starts:
        points = reflect(path[first:last + 1], sign)
        b.strip(points, 14.06, 733.6, swatch, center=-.69 * sign, thick=4.31, bevel=.53, name="Bow paint")
        b.strip(points[:2], 14.61, 733.3, "alloy", center=-.69 * sign, thick=3.19, bevel=.24)


def bracket(b, sign, x, y, color, latch):
    """Splayed shoe, compression seal and latch across the end of the arch."""
    def shoe(name, pts, d, h, finish, bevel):
        b.plate(name, reflect([(x + a, y + v) for a, v in pts], sign), d, h, finish, bevel)
    shoe("Pillar socket", [(-47, 22), (-31, -19), (-23, -54), (22, -52), (30, -10),
                           (51, 32), (38, 51), (-39, 33)], 688, 91, "rubber", 3.5)
    shoe("Bridge foot", [(-42, 20), (-26, -19), (-20, -48), (15, -45), (24, -12),
                         (43, 25), (35, 40), (-31, 33)], 677, 30, color, 3.81)
    shoe("Pillar lock", [(-19, -9), (-12, -33), (9, -31), (17, -9),
                         (17, 26), (-21, 18)], 671, 16, "graphite", 1.91)
    b.block(*port(x - 1, y - 8, sign), 18.23, 31.43, 663, latch, 2.34, 3.31,
            .083 * sign, thick=15, name="Canopy latch")
    for a, v in [(-24, 9), (-11, -41), (8, -39), (26, 12)]:
        b.screw(*port(x + a, y + v, sign), 3.44, 676.92)


def return_lip(b, path, sign, color="frame"):
    """The shallow outside return keeps the edge of each quarter light sealed."""
    roof = [*path, (-211, -156)]
    b.plate("Quarter light", reflect(roof, sign), 523, 48, "hood", 5.1)
    b.strip(reflect(path, sign), 14.6, 519, color, thick=38, bevel=1.9, name="Return enamel")
    b.strip(reflect(path, sign), 4.61, 518, "rubber", center=-8 * sign, thick=41, bevel=.88)
    b.strip(reflect(path, sign), 1.61, 516, "steel", center=-3.45 * sign, name="Return bead")
    b.strip(reflect(path, sign), 2.61, 522, "graphite", center=22 * sign, thick=9, bevel=.59)
    for k in range(6, len(path), 7):
        p, q = path[k - 1], path[k]
        x, y = q[0] - p[0], q[1] - p[1]
        length = (x * x + y * y)**.5
        b.screw(*port(q[0] + y * 15.1 / length, q[1] - x * 15.1 / length, sign),
                3.24, 522.69, "frame")


def rook(b):
    side_consoles(b, "grey")
    for sign in SIDES:
        # Keep the upper pane clear of the port foothold in the Xylo encounter.
        path = [(688 - 582 * cos(a * .0101), 560 - 748 * sin(a * .0101)) for a in range(110)]
        rail(b, path, sign, "ivory")
        bands(b, path, sign, "red", [(14, 20), (49, 53), (73, 75)])
        for k in (11, 28, 56, 81):
            x, y = port(*path[k], sign)
            b.screw(x, y, 2.75, 734.83)
        outer = cubic([(-161, 469), (-76, 205), (104, 52), (442, -119)], 42)
        return_lip(b, outer, sign)
        bracket_path = [(112, -52), (376, -61), (265, 48), (238, 68), (218, 66), (185, 42), (124, 42)]
        b.plate("Arch return", reflect(bracket_path, sign), 625, 129, "graphite", 3.1)
        b.plate("Arch clamp", reflect([(144, 22), (259, -26), (347, -23), (248, 51),
                                       (236, 54), (210, 36)], sign), 617, 36, "grey", 2.3)
        b.strip(reflect([(192, 17), (237, 34), (329, -33)], sign), 7.81, 615,
                "graphite", bevel=.88, thick=11.2)
        for x, y in [(227, 18), (253, 38), (271, 22)]:
            b.screw(*port(x, y, sign), 3.36, 616.73)
        ledge = cubic([(-78, 537), (84, 546), (111, 563), (248, 620)], 21)
        sill(b, ledge, sign, "ivory")
        bracket(b, sign, 106, 553, "ivory", "red")


def rescue_latch(b, sign, x, y, color, trim, angle=0):
    """Sill-mounted lever, pivot and inboard handgrip."""
    def at(u, v):
        return port(x + u * cos(angle) - v * sin(angle), y + u * sin(angle) + v * cos(angle), sign)
    for width, height, depth, paint, cut, lift in [
            (78, 29, 588, "rubber", 7.1, 0), (73, 27, 584, trim, 6.12, 0),
            (62, 20, 582, "carbon", 5.96, 0), (48, 14, 579, "grey", 4, 1),
            (35, 12, 576, color, 2.77, 5)]:
        b.block(*at(lift, 0), width, height, depth, paint, 1.69, cut,
                -sign * angle, 19, "Sill latch")
    b.screw(*at(-17.5, 0), 4.89, 575.39)
    for u in (-30.6, 30.6):
        b.screw(*at(u, -6), 2.57, 583.61)
    for u in (9, 13, 17):
        b.block(*at(u, 0), 2.17, 8.6, 574.67, "brass", .33, 0, -sign * angle)


def overlay(b):
    """Neutral recovery deck without a ship identity or projecting bridge pillars."""
    side_consoles(b, "frame")
    for sign in SIDES:
        path = cubic([(43, 559), (15, 364), (141, 102), (385, -81)], 43)
        rail(b, path, sign, "steel", .88)
        outside = cubic([(-43, 469), (-6, 187), (210, 11), (366, -71)], 43)
        return_lip(b, outside, sign)
        brace = [(158, -52), (342, -74), (286, 42), (252, 58), (224, 32), (160, 37)]
        b.plate("Emergency support", reflect(brace, sign), 555, 206, "graphite", 4.72)
        b.strip(reflect([(186, 9), (245, 30), (303, -14)], sign),
                16.7, 551, "grey", thick=21, bevel=2.04)
        for x, y in [(245, 27), (267, 12)]:
            b.screw(*port(x, y, sign), 3.84, 550.71)
        bracket(b, sign, 42, 554, "frame", "grey")
        sill(b, cubic([(-84, 527), (48, 543), (147, 578), (244, 622)]), sign, "steel")
    # A single centre casting over both suspension pins.
    b.block(688, -25, 386, 69, 663, "hood", 3.68, 16, thick=65, name="Visor cross beam")
    b.block(688, -.5, 207, 11, 656, "grey", 1.23, 4.7, thick=21)
    for x in (609, 767):
        b.screw(x, 0, 3.1, 655.61)


def hawk(b):
    side_consoles(b, "blue")
    for sign in SIDES:
        return_lip(b, cubic([(-116, 426), (-16, 175), (84, 84), (285, -39)], 38), sign, "blue")
        path = cubic([(-43, 482), (64, 514), (125, 579), (245, 613)], 26)
        channel = [(-70, 485), (38, 502), (128, 547), (265, 614), (208, 626), (-97, 586)]
        b.plate("Sealed bubble rail", reflect(channel, sign), 631, 86, "blue", 3.81)
        sill(b, path, sign, "blue")
        b.strip(reflect(path, sign), 1.88, 605, "alloy", thick=11, center=-.41 * sign, name="Sill bead")
        seat = [(-73, 512), (61, 554), (124, 584), (210, 609), (174, 624), (93, 595), (-64, 573)]
        b.plate("Swept shoulder", reflect(seat, sign), 602, 38, "grey", 3.16)
        b.strip(reflect([(-42, 550), (44, 574), (90, 588)], sign),
                5.3, 600, "carbon", thick=9, bevel=.88)
        rescue_latch(b, sign, 95, 562, "ochre", "blue", .431)
        for x, y in [(23, 553), (165, 604)]:
            b.screw(*port(x, y, sign), 3.41, 601.73)


def titan(b):
    side_consoles(b, "blue")
    for sign in SIDES:
        # An octagonal central viewport, bolted to a single cross-casting.
        post = [(413, 590), (366, 154)]
        rail(b, post, sign, "ivory", 1.14)
        rail(b, [(366, 154), (508, 31)], sign, "ivory", 1.11)
        cross = [(501, 31), (703, 31)]
        rail(b, cross, sign, "grey")
        sill(b, cubic([(-112, 490), (54, 528), (115, 582), (241, 616)]), sign, "blue")
        # Cross-link the quarter lights to the elbow of the centre viewport.
        outer = [(34, 550), (57, 210), (364, 154)]
        rail(b, outer[:2], sign, "grey", .79)
        rail(b, outer[1:], sign, "grey", .79)
        return_lip(b, cubic([(-30, 318), (57, 165), (174, 88), (356, -92)], 38), sign, "grey")
        knee = [(34, 169), (99, 142), (85, 193), (124, 213), (87, 226), (61, 265),
                (36, 259), (37, 229), (-7, 220)]
        b.plate("Pane junction", reflect(knee, sign), 693, 93, "graphite", 3.9)
        b.strip(reflect([(49, 242), (57, 218), (89, 198)], sign),
                15.4, 689, "steel", thick=12, bevel=1.71)
        lock = [(309, 143), (344, 127), (392, 92), (424, 127), (390, 168),
                (394, 205), (350, 212), (340, 179), (314, 182)]
        b.plate("Elbow", reflect(lock, sign), 704, 80, "graphite", 4.36)
        face = [(323, 154), (356, 136), (392, 103), (415, 125), (382, 161),
                (386, 196), (358, 199), (349, 168), (325, 170)]
        b.plate("Elbow face", reflect(face, sign), 698, 22, "grey", 2.87)
        b.strip(reflect([(385, 121), (367, 145), (374, 187)], sign),
                10.5, 697, "blue", bevel=.71, thick=11.54)
        b.strip(reflect([(360, 144), (378, 161)], sign), 6.1, 694,
                "ochre", thick=5.7, bevel=.79)
        top = [(440, 58), (500, 8), (553, 9), (550, 55),
               (517, 61), (462, 94)]
        b.plate("Brow brace", reflect(top, sign), 706, 92, "graphite", 4.13)
        b.strip(reflect([(473, 66), (507, 34), (543, 34)], sign),
                17.71, 701, "grey", bevel=1.89, thick=11)
        for x, y, d in [(354, 152, 697), (395, 124, 697), (367, 187, 697),
                        (513, 31, 699), (476, 63, 699), (52, 230, 687),
                        (387, 350, 735), (399, 465, 735)]:
            b.screw(*port(x, y, sign), 3.37, d - .27)
        bracket(b, sign, 405, 570, "grey", "ochre")
        bracket(b, sign, 35, 532, "frame", "amber")
        b.strip(reflect([(397, 441), (399, 454)], sign), 14.71, 734.19, "ochre", thick=4, name="Bow paint")
    b.block(688, -21, 372, 108, 733, "hood", 4.32, 15.1, thick=62, name="Overhead spine")
    b.block(688, 21, 241, 24, 725, "graphite", 1.83, 4.78, thick=19)
    b.block(688, 22, 171, 13.7, 721, "rubber", 1.67, 2.61)
    b.block(688, 23, 130, 8.63, 719, "frame", 1.67, 1.58)
    for x in (612, 764):
        b.screw(x, 22, 3.73, 720.27)


def bastion(b):
    side_consoles(b, "aubergine")
    for sign in SIDES:
        path = cubic([(79, 577), (55, 233), (170, 91), (472, -66)], 62)
        rail(b, path, sign, "plum", 1.36)
        brace = cubic([(-86, 370), (14, 147), (170, 7), (459, -46)], 38)
        return_lip(b, brace, sign, "aubergine")
        # A reinforced brow, with a pair of long rolled stiffening flanges.
        panel = [(125, 31), (343, -39), (441, -54), (333, 43), (250, 97),
                 (228, 99), (201, 76), (168, 86), (132, 85)]
        b.plate("Canopy gusset", reflect(panel, sign), 648, 132, "aubergine", 4.61)
        for pts, tint in [([(172, 57), (224, 60), (355, -22)], "graphite"),
                          ([(202, 63), (237, 83), (363, -13)], "grey")]:
            b.strip(reflect(pts, sign), 10.9, 645, tint, thick=18, bevel=1.87)
        for k in (11, 24, 37, 43):
            b.screw(*port(*path[k], sign), 3.42, 734.83)
        bracket(b, sign, 80, 520, "plum", "grey")
        shoulder = [(-63, 456), (39, 493), (130, 510), (173, 552), (248, 576),
                    (269, 606), (205, 640), (-98, 565)]
        b.plate("Heavy bridge foot", reflect(shoulder, sign), 667, 98, "graphite", 4.61)
        upper = [(-61, 467), (30, 506), (121, 519), (163, 559), (238, 581),
                 (254, 597), (201, 630), (-47, 579)]
        b.plate("Stepped shoulder", reflect(upper, sign), 660, 31, "aubergine", 3.48)
        path = [(-106, 501), (113, 549), (161, 583), (242, 608)]
        sill(b, path, sign, "plum")
        b.strip(reflect(upper[1:6], sign), 4.7, 657, "steel", thick=13, bevel=.87)
        b.strip(reflect([(22, 540), (112, 559), (181, 598)], sign), 6.7,
                605, "aubergine", thick=13, bevel=.87)
        for x, y in [(35, 519), (117, 536), (166, 570), (211, 589)]:
            b.screw(*port(x, y, sign), 3.2, 659.47)


def emergency(b):
    side_consoles(b, "tan")
    for sign in SIDES:
        return_lip(b, cubic([(-43, 278), (41, 136), (106, 58), (323, -43)], 38), sign, "tan")
    # The skiff's right side carries the taller tank and its latch.
    left = cubic([(-53, 529), (58, 515), (88, 582), (249, 615)])
    b.plate("Skiff inner return", [*left, (242, 684), (-55, 587)], 647, 53, "graphite", 3.72)
    sill(b, left, -1, "rescue")
    right = [(1443, 467), (1370, 483), (1327, 518), (1249, 532),
             (1209, 573), (1141, 593), (1139, 646), (1428, 646)]
    b.plate("Tank access", right, 652, 92, "rubber", 5.12)
    shoulder = [(1440, 486), (1369, 496), (1331, 530), (1257, 540),
                (1217, 581), (1149, 599), (1138, 630), (1427, 605)]
    b.plate("Pod guard", shoulder, 636, 37, "tan", 3.84)
    b.strip(shoulder[:6], 7.73, 632, "rescue", thick=14, bevel=1.24)
    sill(b, cubic([(-59, 494), (30, 533), (105, 583), (252, 622)]), 1, "rescue")
    rescue_latch(b, 1, 119, 557, "rescue", "tan", .27)
    b.strip([(1230, 597), (1313, 571), (1356, 570)], 4.56, 591,
            "amber", thick=16, bevel=.34)
    for x, y in [(52, 559), (132, 589), (1232, 588), (1334, 544), (1366, 523)]:
        b.screw(x, y, 3.72, 603)


def canopy(b, name):
    designs = {
        "overlay": overlay, "rook": rook, "hawk": hawk,
        "titan": titan, "bastion": bastion, "emergency": emergency,
    }
    designs[name](b)
