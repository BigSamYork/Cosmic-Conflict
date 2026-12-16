"""Recessed displays, coaming, overhead optics and hull plate for the flight HUD."""

from math import cos, pi, sin
from pathlib import Path
import re

from cockpit_geometry import SIDES, port, reflect, stepped


def panel_seats():
    """Take the four projected glass corners from the same layout as the HUD."""
    script = Path(__file__).resolve().parents[2] / "current_dev/scripts/cockpit_instruments.gd"
    layout = script.read_text(encoding="utf-8")
    panels = {}
    for name, coords in re.findall(r'"(\w+)":\s*\{[^{}]*?"corners":\s*\[([^\]]+)\]', layout):
        points = re.findall(r"Vector2\(\s*([.\d]+),\s*([.\d]+)\)", coords)
        if len(points) != 4:
            raise ValueError(f"Expected a quadrilateral for {name}")
        panels[name] = [(float(x), float(y)) for x, y in points]
    if len(panels) != 6:
        raise ValueError("Cockpit artwork must match the six live instrument panels")
    return panels


def keypad(bridge, x, y, depth, angle):
    """A recessed pair of rubber keys on each canted display control rail."""
    for i in (-1, 1):
        cx, cy = x - 9.1 * i * sin(angle), y + 9.1 * i * cos(angle)
        bridge.block(cx, cy, 8.8, 14.7, depth, "seal", .42, .99, angle)
        bridge.block(cx, cy, 7, 12.4, depth - 1.7, "frame", .83, .92, angle)
        bridge.block(cx, cy, 3.3, 1.21, depth - 1.91, "ink", .11, 0, angle, 1)


def screen(bridge, name, glass, depth):
    """Stepped glass, elastomer bead, bright inner chamfer and outer shroud."""
    combiner, side = name == "combiner", name in ("left", "right")
    origin = [(a + c) * .5 for a, c in zip(glass[0], glass[2])]
    width = ((glass[0][0] - glass[1][0])**2 + (glass[0][1] - glass[1][1])**2)**.5
    height = ((glass[0][0] - glass[3][0])**2 + (glass[0][1] - glass[3][1])**2)**.5

    def at(x, y, extra=0):
        u = (x - width * .5) / width
        v = (y - height * .5) / height
        a, b, c, d = glass
        q, p = u + .5, v + .5
        return tuple(((1 - q) * a[i] + q * b[i]) * (1 - p) + ((1 - q) * d[i] + q * c[i]) * p
                     + extra * (origin[i] - 688) * .002 for i in (0, 1))

    def shell(allowance, corner, flare=0):
        return [at(x, y) for x, y in stepped(width / 2, height / 2, width + 2 * allowance + 2 * flare,
                                             height + 2 * allowance, corner)]

    trim = 8.2 if combiner else 11.6 if side else 9.1
    flare = 3.3 if side else 0
    bridge.plate("Display wells", shell(trim + 2.7, 5, flare), depth + 7, 32, "rubber", 2.2)
    bridge.plate("Recessed glass", shell(1.54, .8), depth + 4.9, 5.8, "filter" if combiner else "dial", .43)
    bridge.border(shell(3.8, 2), shell(.43, .42), depth + 2.8, 4.2, "seal", .35, 1.6)
    bridge.border(shell(4.63, 2.1), shell(3.4, 1.3), depth + .29, 6.8, "steel", .23, .92)
    bridge.border(shell(trim, 4.4, flare), shell(4.39, 1.5), depth, 12, "graphite", 1.13, -.33)
    bridge.border(shell(trim + 1.68, 5.1, flare), shell(trim - .37, 4.25, flare),
                  depth + 1.38, 11, "frame", .41)
    for x in (-.69 * trim - flare, width + .69 * trim + flare):
        for y in (-.58 * trim, height + .58 * trim):
            u, v = at(x, y)
            if 3 < u < 1373 and 3 < v < 769:
                bridge.screw(u, v, 2.38 if combiner else 2.81, depth - .38)
    if side:
        angle = -.401 if name == "left" else .401
        x = -9.27 if name == "left" else width + 9.27
        keypad(bridge, *at(x, height * .58), depth - 1.81, angle)
        for y, color in [(12, "lamp"), (21, "rubber"), (30, "graphite")]:
            u, v = at(x, y)
            bridge.button(u, v, 2.99, depth - .73, "seal")
            bridge.button(u, v, 1.71, depth - 1.19, color, bevel=.2)


def overhead(bridge, corners):
    for sign in SIDES:
        # Link arms terminate behind the visor and clamp into the cross beam.
        crown = [(527, -27), (615, -27), (606, 7), (593, 19), (546, 19), (537, 14)]
        bridge.plate("Roof anchor", reflect(crown, sign), 636, 62, "graphite", 4.3)
        x, _ = port(569, 0, sign)
        bridge.block(x, 39, 27, 107, 652, "rubber", 2.1, 3.8, thick=34)
        bridge.block(x, 38, 21, 95, 649, "grey", 1.42, 3, thick=24)
        bridge.block(x, 40, 12.4, 57, 647, "graphite", 1.28, 2.2, thick=10)
        bridge.block(x, 42, 4.6, 39.1, 644.9, "seal", .64, 1.4)
        bridge.block(x, 53, 3.4, 12.31, 644.81, "alloy", .3, 1.2)
        bridge.block(x, 12, 36, 21.9, 627, "frame", 1.7, 3.2, thick=29)
        for dx in (-11, 11):
            bridge.screw(x + dx, 12, 3.1, 626.5)
        bridge.block(x, 73, 36, 24, 617, "carbon", 1.77, 4.3, thick=39)
        bridge.screw(x, 65, 3, 615.9)
    bridge.plate("Visor", [(486, 71), (501, 64), (874, 64), (889, 71), (882, 106), (493, 106)],
                 621, 49, "graphite", 3.4)
    bridge.block(688, 74, 381, 11.7, 616, "blue", 1.84, 2.47, thick=14, name="Visor rail")
    bridge.block(688, 81, 368, 6.7, 614, "rubber", .75, 1.31)
    for x in (505, 610, 766, 871):
        bridge.screw(x, 74, 2.86, 615.73)
    for sign in SIDES:
        x, _ = port(545, 0, sign)
        bridge.block(x, 73.89, 28.5, 3.93, 615.79, "seal", .32, .55)
        for i in range(5):
            bridge.block(x - 11 + 5.5 * i, 73.89, 3.22, 2.17, 615.64, "frame", .23, .271)
    bridge.block(688, 73.8, 55, 5.4, 615.82, "rubber", .81, 1.31)
    bridge.block(688, 73.8, 23.17, 1.55, 615.62, "steel", .07, .21)
    screen(bridge, "combiner", corners, 614)


def primary_pair(bridge, sign):
    """Low, recessed cheek optics at the fixed source pixels (488/888, 544)."""
    x = 688 + sign * 200
    body = [(x - 72, 601), (x - 68, 566), (x - 51, 551), (x - 24, 543),
            (x + 24, 543), (x + 51, 551), (x + 68, 566), (x + 72, 601)]
    bridge.plate("Recess under the emitters", body, 732, 38, "seal", 3.16)
    outer = [(x - 66, 590), (x - 62, 566), (x - 40, 552), (x - 25, 549),
             (x + 25, 549), (x + 40, 552), (x + 62, 566), (x + 66, 590)]
    bridge.plate("Cheek fairing", outer, 724, 19, "grey", 2.73)
    bridge.plate("Optical seat", [(x - 45, 591), (x - 39, 561), (x - 24, 548),
                                  (x + 24, 548), (x + 39, 561), (x + 45, 591)],
                 718, 25, "blue", 1.74)
    bridge.block(x, 547, 56, 10.31, 716, "rubber", 1.86, 3.42, thick=23)
    bridge.block(x, 545.2, 41.36, 5.5, 715.38, "blue glass", .63, 1.5)
    bridge.block(x, 544.43, 21.83, 1.69, 715.11, "lamp", .19, .67)
    bridge.block(x, 568, 60, 23, 714, "carbon", 1.54, 3.24)
    for j in range(3):
        bridge.block(x, 561 + 6.5 * j, 47 + j * 2, 3.63, 712.41 - j, "frame", .69, .74)
    for dx in (-47, 47):
        bridge.screw(x + dx, 569.5, 2.7, 722.9)


def annunciator(bridge, sign):
    """Recess the active caution plates projected by HUD._draw_console."""
    x = 447 if sign < 0 else 798
    cx = x + 53
    bridge.block(cx, 733, 129, 46, 581, "frame", 2.1, 5.3, thick=25, name="Caution unit")
    bridge.block(cx, 733, 121, 40, 579, "rubber", 1.67, 3.7, thick=16)
    bridge.block(cx, 733, 116, 36, 577, "dial", 1.2, 2.18, thick=12)
    # An adjacent tactile reset button remains clear of the lamps.
    button_x = cx + 76
    bridge.block(button_x, 733, 22, 44, 580, "carbon", 1.77, 3, thick=22)
    bridge.block(button_x, 732, 14, 35, 577, "seal", .75, 2)
    bridge.block(button_x, 728, 10.1, 22, 574, "frame", 1.19, 1.63)
    for i in range(3):
        bridge.block(button_x, 728 + i * 2.96, 6.6, 1.47, 573, "grey", .39, .42, thick=3)
    bridge.button(button_x, 744, 2.4, 575, "blue glass")


def centre_pedestal(bridge, panels):
    # Angled instrument pods occupy the two outer bays. Their inner edges
    # tuck behind the central metal avionics and cooling shelf.
    front = [(-114, 626), (202, 620), (354, 566), (419, 587), (959, 587),
             (1022, 566), (1174, 620), (1490, 626), (1490, 930), (-114, 930)]
    bridge.plate("Instrument carrier", front, 667, 87, "carbon", 5.1)
    for sign in SIDES:
        primary_pair(bridge, sign)
        seat = [(197, 625), (360, 555), (385, 561), (450, 713), (443, 817), (238, 817)]
        bridge.plate("Canted console", reflect(seat, sign), 606, 87, "frame", 4.3)
        path = [(203, 615), (345, 557), (361, 554), (377, 557), (416, 581)]
        bridge.rail("MFD sun hood", reflect(path, sign),
                    [(-7, 576), (-4, 572), (4, 572), (8, 578), (8, 618), (-11, 624)],
                    "hood", 2.5)
        bridge.strip(reflect(path, sign), 1.68, 571.3, "frame", center=-3, bevel=.27, name="Hood bead")
        x, _ = port(515, 0, sign)
        bridge.block(x, 715, 177, 260, 597, "blue", 2.5, 6.4, thick=84, name="Gauge cluster")
        annunciator(bridge, sign)
        bridge.block(x, 594, 122, 6, 588, "seal", .61, 1.44, thick=17)
        for j in range(12):
            bridge.block(x - 54 + j * 9.8, 594, 2.41, 5.1, 587.12, "frame", .24, .22)
        screen(bridge, "left" if sign < 0 else "right", panels["left" if sign < 0 else "right"], 579)
        field = "shield_gauges" if sign < 0 else "ammo_gauges"
        screen(bridge, field, panels[field], 578)
    bridge.plate("Radar pedestal", [(575, 612), (591, 590), (785, 590), (801, 612),
                                   (794, 804), (580, 804)], 599, 102, "frame", 4.1)
    bridge.block(688, 606, 184, 31.74, 583, "graphite", 1.83, 4.2, thick=38)
    bridge.block(688, 607, 149, 18.84, 581.42, "carbon", 1.11, 3.77)
    for x in (605, 771):
        bridge.screw(x, 607, 2.81, 582.41)
    screen(bridge, "radar", panels["radar"], 576)
    cowl = [(402, 594), (421, 582), (446, 580), (571, 581), (594, 579),
            (782, 579), (805, 581), (930, 580), (955, 582), (974, 594)]
    bridge.rail("Glare shield", cowl,
                [(-4, 571), (-2, 566), (4, 566), (7, 569), (7, 631), (-5, 648)],
                "hood", 2.04)
    bridge.strip(cowl, 1.26, 565.78, "grey", center=1.29, bevel=.18)


def hull_plate(bridge, depth=574):
    angle = -23 * pi / 180
    x = 102 + 59 * cos(angle) - 9 * sin(angle)
    y = 688 + 59 * sin(angle) + 9 * cos(angle)
    bridge.block(x, y, 136, 29, depth, "rubber", 1.43, 2.77, angle, 32, "Identification")
    bridge.block(x, y, 132, 24, depth - 1.46, "steel", 1.15, 1.48, angle)
    bridge.block(x, y, 126, 20, depth - 1.77, "carbon", .78, 1.27, angle)
    for s in SIDES:
        bridge.screw(x + s * 61 * cos(angle), y + s * 61 * sin(angle), 1.84, depth - 2.2)


def instrument_panel(bridge):
    panels = panel_seats()
    overhead(bridge, panels["combiner"])
    centre_pedestal(bridge, panels)
    hull_plate(bridge)
