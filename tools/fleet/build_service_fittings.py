"""Bake the Thalassa tow, machinery cradle and Kharon relay as one surface each.

Run from the repository root with Blender 4.5.

    blender --background --factory-startup --python tools/fleet/build_service_fittings.py

Coordinates are Blender metres. The passenger deck runs along +Y, +Z is up.
The glTF exporter maps these to Godot -Z and +Y. Keep the cable endpoints in
sync with service_art.gd and the tow offset and scale in rescue_convoy.gd.
"""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_fleet import SIDES, Skin, bake, flight_material
from ground_forms import UP, X, Y, axes, beam, plate, rim, sleeve, sweep, tube, turn


WINCH = Vector((0, -4.17, -.32))
HITCH = Vector((0, 3.954, -.20))
LINE = (Vector((0, -23, -1.5)) + HITCH * 1.5 - WINCH).normalized()


def fitting(name):
    s = Skin(name, "rescue")
    s.palette.update(paint="a96a31", stripe="c39050", panel="8a9493", undercoat="515c61",
                     frame="344049", seal="252e34", rubber="161e21", alloy="59686e",
                     steel="9ca5a5", copper="996346", ceramic="bcb8a5", light="d5984c")
    return s


def casing(s, center, normal, profile, sides=20, *, ends=None):
    """One continuous turning. The finish at each station leads to the next.

    An axial return produces a true recess. Keep the lands flat at the
    changes of direction so their specular highlights stay on the bevel.
    """
    p = Vector(center)
    n, u, v = axes(normal, UP)
    ring = [u * cos(tau * i / sides) + v * sin(tau * i / sides) for i in range(sides)]
    first = len(s.faces)
    s.rows([[p + n * pos + r * ray for ray in ring] for pos, r, _ in profile], "frame")
    for i, (pos, radius, color) in enumerate(profile[:-1]):
        step, r, _ = profile[i + 1]
        for face in range(first + sides * i, first + sides * (i + 1)):
            s.finishes[face] = color
            s.smooth[face] = abs(step - pos) > .11 * abs(r - radius)
    s.finishes[-2:] = ends or (profile[0][-1], profile[-1][-1])


def pad(s, center, normal, size, color, edge=.14):
    """Chamfered cover in a local face plane, size given as full extents."""
    n, u, v = axes(normal, UP)
    p = Vector(center)
    w, h, length = (a * .5 for a in size)
    cut = min(w, h) * edge
    bevel = min(cut * .42, length * .44)
    ring = [(w, h - cut), (w - cut, h), (-w + cut, h), (-w, h - cut),
            (-w, cut - h), (cut - w, -h), (w - cut, -h), (w, cut - h)]
    rows = []
    for z, f in ((-length, 0), (length - bevel, 0), (length, bevel)):
        rows.append([p + n * z + u * x * (1 - f / w) + v * y * (1 - f / h)
                     for x, y in ring])
    s.rows(rows, color, smooth=False)


def bolts(s, center, normal, radius, count, size, phase=0):
    n, u, v = axes(normal, UP)
    for i in range(count):
        a = phase + tau * i / count
        p = Vector(center) + radius * (u * cos(a) + v * sin(a))
        turn(s, p, n, [(-size * .54, size), (size * .46, size),
                       (size * .62, size * .82)], "steel", 6, smooth=False)


def roof_rails(s, span, spacing):
    # Two broad runners on the load-bearing shoulders keep the roof hatch
    # and service grille clear underneath both types of cargo.
    for side in SIDES:
        x = .647 * side
        beam(s, (x, -1.55, 1.161), (x, 1.46, 1.161), .28, .161, "seal")
        beam(s, (x, -1.49, 1.22), (x, 1.4, 1.22), .19, .081, "alloy")
        y = side * spacing
        beam(s, (-span, y, 1.287), (span, y, 1.287), .219, .154, "frame")
        for dx in SIDES:
            plate(s, (dx * .647, y, 1.231), (.414, .384, .211), "alloy", .26)


def accumulators(s):
    roof_rails(s, 1.02, .842)
    for side in SIDES:
        # Dished ends terminate in a valve at the common return manifold.
        center = Vector((side * .596, .059, 1.694))
        casing(s, center, Y, [(-1.216, .086, "alloy"), (-1.19, .137, "undercoat"),
               (-1.13, .212, "panel"), (-1.048, .266, "alloy"), (-.995, .285, "frame"),
               (-.972, .284, "paint"), (-.356, .284, "stripe"), (-.322, .284, "alloy"),
               (-.298, .291, "panel"), (.339, .291, "alloy"), (.368, .284, "paint"),
               (.97, .284, "stripe"), (1.035, .282, "alloy"),
               (1.058, .27, "panel"), (1.14, .214, "alloy"), (1.201, .127, "undercoat"),
               (1.218, .064, "undercoat")])
        # The return port faces outward for service from the roof walk.
        valve = center + Vector((side * .246, -.134, .105))
        casing(s, valve, X * side, [(-.046, .081, "undercoat"), (.053, .081, "alloy"),
               (.068, .064, "frame"), (.068, .043, "seal"), (.056, .038, "steel")], 12)
        for y in (-.842, .842):
            saddle = Vector((center.x, y, 1.38))
            plate(s, saddle, (.687, .217, .142), "frame")
            for x in SIDES:
                toe = saddle + X * x * .269
                beam(s, toe, toe + UP * .188 - X * x * .066, .127, .156, "alloy")
            ring = Vector((center.x, y, center.z))
            rim(s, ring, Y, .308, .038, .138, "seal", 20)
            rim(s, ring, Y, .318, .023, .079, "steel", 20)
        # Safety stripe and clamped neck. The rigid line follows the
        # endcap down to a recessed pump between the two runners.
        rim(s, center + Y * .533, Y, .288, .014, .068, "ceramic", 20)
        neck = center - Y * 1.237
        sleeve(s, neck, Y, .109, .127, "frame", 12)
        sleeve(s, neck - Y * .059, Y, .086, .071, "steel", 8)
        tube(s, [neck, neck - Y * .169, (center.x * .62, -1.347, 1.694),
                 (side * .249, -1.223, 1.57), (0, -1.223, 1.57)], .043, "alloy", 8)
    beam(s, (0, -1.39, 1.359), (0, 1.132, 1.359), .312, .144, "frame")
    plate(s, (0, -1.211, 1.516), (.423, .361, .265), "undercoat")
    plate(s, (0, -1.211, 1.639), (.436, .374, .046), "frame")
    sleeve(s, (0, -1.221, 1.665), UP, .122, .071, "alloy", 8)
    sleeve(s, (0, -1.221, 1.698), UP, .062, .039, "steel", 6)


def winch(s):
    # The top wrap peels off tangentially into the fixed fairlead. Its
    # tangent and centreline meet the animated line at WINCH exactly.
    top = LINE.cross(X)
    peel = WINCH - LINE * .393
    center = peel - top * .294
    sleeve(s, center, X, .147, .852, "frame", 24)
    # One continuous helical cable. The winding doubles back onto the
    # second layer, with a gradual climb around the port end of the drum.
    wrap = []
    for i in range(181):
        t = i / 20
        a = (t - 9) * tau
        r = .183 + .111 * min(1, max(0, t - 5.54))
        x = .113 * abs(6 - t) - .339
        wrap.append(center + X * x + (top * cos(a) + LINE * sin(a)) * r)
    wrap.extend([peel + LINE * .114, WINCH])
    sweep(s, wrap, [.057] * len(wrap), "steel", 6)
    for side in SIDES:
        axis = X * side
        # Orange inspection cover, recessed annulus, steel bearing and
        # locking bolts form one turned section on the fork.
        casing(s, center, axis, [(.389, .38, "steel"), (.395, .405, "alloy"),
               (.411, .424, "paint"), (.458, .424, "stripe"), (.475, .403, "paint"),
               (.475, .34, "undercoat"), (.457, .324, "frame"), (.457, .24, "alloy"),
               (.481, .218, "seal")], 32, ends=("undercoat", "seal"))
        bearing = center + axis * .543
        low = Vector((side * .541, -2.67, -.754))
        high = Vector((side * .541, -2.69, .066))
        beam(s, low, bearing, .172, .203, "frame", taper=.82)
        beam(s, high, bearing + UP * .066, .171, .214, "alloy", taper=.78)
        beam(s, (side * .541, -3.094, -.701), (side * .541, -3.094, -.088),
             .191, .176, "frame")
        beam(s, (side * .541, -3.01, -.676), (side * .541, -3.017, -.049),
             .23, .211, "undercoat")
        casing(s, bearing, axis, [(-.089, .184, "alloy"), (-.067, .216, "undercoat"),
               (.079, .216, "alloy"), (.097, .192, "frame"), (.097, .148, "steel"),
               (.108, .143, "steel"), (.126, .143, "alloy"), (.129, .109, "rubber"),
               (.113, .093, "seal")], 22)
        bolts(s, bearing + axis * .097, axis, .17, 8, .018)
        sleeve(s, bearing + axis * .116, axis, .074, .057, "alloy", 8)
        sleeve(s, bearing + axis * .143, axis, .042, .026, "steel", 6)
        web = WINCH - LINE * .064 + axis * .495
        beam(s, bearing, web, .121, .145, "frame", up=X)
        beam(s, web - axis * .026, web - axis * .322, .105, .173, "paint", up=top)
    guide = WINCH - LINE * .064
    rim(s, guide, LINE, .228, .053, .116, "alloy", 24)
    rim(s, guide + LINE * .044, LINE, .208, .037, .052, "steel", 24)
    for side in SIDES:
        sleeve(s, guide + X * side * .348 + top * .074, top, .056, .047, "alloy", 6)
    beam(s, (-.583, -3.163, -.637), (.583, -3.163, -.637), .236, .137, "alloy")


def tow():
    s = fitting("tow")
    accumulators(s)
    winch(s)
    return s


def drawbar(s):
    # The cable arrives on the scaled trailer's forward-facing socket.
    # Two spars carry tensile load through a fitted spreader on the bow.
    pad(s, (0, 3.398, -.203), Y, (1.049, .278, .097), "frame", .54)
    pad(s, (0, 3.448, -.203), Y, (.981, .234, .061), "undercoat", .61)
    for side in SIDES:
        root = Vector((side * .367, 3.526, -.203))
        beam(s, root, HITCH + LINE * .146, .143, .142, "alloy", bevel=.25, taper=.75)
        sleeve(s, root + Y * .026, UP, .098, .195, "seal", 12)
        sleeve(s, root + Y * .026 + UP * .097, UP, .066, .036, "alloy", 8)
        sleeve(s, root + Y * .026 + UP * .116, UP, .037, .028, "steel", 6)
        beam(s, root + UP * .059, HITCH + LINE * .151 + UP * .046,
             .061, .039, "undercoat")
    mount = HITCH + LINE * .204
    sleeve(s, mount, UP, .133, .284, "frame", 14)
    sleeve(s, mount + UP * .14, UP, .105, .056, "alloy", 8)
    sleeve(s, mount + UP * .171, UP, .052, .029, "steel", 6)
    rim(s, HITCH + LINE * .038, LINE, .162, .071, .109, "paint", 20)
    rim(s, HITCH + LINE * .092, LINE, .163, .043, .043, "alloy", 20)
    rim(s, HITCH - LINE * .017, LINE, .154, .034, .047, "steel", 20)
    sleeve(s, HITCH + LINE * .115, LINE, .126, .109, "seal", 12)


def carrier(s):
    roof_rails(s, 2.144, 1.273)
    # Open girder cradle. The outer web clears the windows and lands on
    # the lower chine, with its upper foot under the perimeter coaming.
    plate(s, (0, 0, 1.394), (4.792, 4.35, .153), "frame", .083)
    for x in (-1.328, 0, 1.328):
        plate(s, (x, 0, 1.466), (1.246, 4.165, .047), "undercoat", .07)
        beam(s, (x, -2.051, 1.307), (x, 2.058, 1.307), .183, .126, "alloy")
    # Detachable deck plates with open channels at the tie-down points.
    for side in SIDES:
        for i in (-1, 0, 1):
            x = 1.976 * side
            y = i * 1.407
            plate(s, (x, y, 1.477), (.263, 1.289, .065), "frame")
            for offset in (-.436, -.146, .146, .436):
                beam(s, (x - .093, y + offset, 1.506), (x + .093, y + offset, 1.506),
                     .07, .031, "alloy", bevel=0)
        beam(s, (-2.21, side * 2.119, 1.438), (2.21, side * 2.119, 1.438),
             .114, .108, "alloy")
    for side in SIDES:
        cap = Vector((side * 1.427, -3.69, -.171))
        # Non-propulsive cargo section. A recessed transport blank sits
        # over each bell while parked disables the internal glow.
        casing(s, cap, -Y, [(-.072, .46, "frame"), (.029, .465, "alloy"),
               (.098, .419, "undercoat"), (.098, .348, "steel"), (.109, .334, "alloy"),
               (.109, .292, "seal"), (.064, .257, "frame")], 24)
        bolts(s, cap - Y * .097, -Y, .381, 8, .023)
        pad(s, cap - Y * .076, -Y, (.302, .091, .052), "alloy")
        x = 2.272 * side
        beam(s, (x, -2.078, 1.444), (x, 2.078, 1.444), .29, .186, "alloy")
        tube(s, [(x, -1.866, 1.43), (x, -1.866, 1.985), (x, 1.866, 1.985),
                 (x, 1.866, 1.43)], .044, "alloy", 8, bend=.185)
        beam(s, (x, -1.856, 1.741), (x, 1.856, 1.741), .052, .067, "frame")
        for i in (-1, 0, 1):
            y = i * 1.801
            foot = Vector((1.176 * side, y, .062))
            head = Vector((2.144 * side, y, 1.375))
            beam(s, foot, head, .155, .206, "alloy", bevel=.29)
            beam(s, foot + UP * .142, head - X * side * .411, .124, .094, "frame")
            beam(s, foot - UP * .031, foot.lerp(head, .203), .228, .221, "undercoat")
            plate(s, (2.147 * side, y, 1.288), (.43, .312, .181), "frame")
            beam(s, (x, y, 1.419), (x, y, 1.717), .158, .137, "paint")
            if not i:
                tube(s, [(x, y, 1.616), (x, y, 1.981)], .041, "alloy", 8)
        pad(s, (x, -2.059, 1.49), -Y, (.212, .156, .09), "frame")
        pad(s, (x, -2.097, 1.496), -Y, (.154, .066, .031), "light")


def pump(s, p):
    # Filleted ribs surround the casing, leaving a short alloy jacket
    # between each support band and the recessed rear impeller.
    casing(s, p, -Y, [(-1.105, .268, "frame"), (-1.069, .332, "alloy"),
           (-.896, .382, "undercoat"), (-.657, .415, "frame"), (-.616, .412, "panel"),
           (.55, .412, "frame"), (.595, .399, "alloy"), (.814, .391, "undercoat"),
           (1.007, .344, "alloy"), (1.075, .302, "steel"), (1.081, .264, "frame"),
           (1.043, .234, "seal"), (.949, .214, "rubber")], 24)
    for i in range(6):
        rim(s, p - Y * (.61 + i * .04), Y, .414 - i * .002, .039, .021, "alloy", 20)
    porthole = p - Y * 1.026
    for i in range(11):
        a = i * tau / 11
        r = X * cos(a) + UP * sin(a)
        beam(s, porthole + r * .052, porthole + r * .241, .039, .115,
             "alloy", up=Y * .71 + UP * cos(a) * .7 - X * sin(a) * .7, bevel=0, taper=.67)
    casing(s, porthole, -Y, [(-.089, .097, "frame"), (.012, .097, "steel"),
           (.051, .076, "alloy"), (.068, .039, "alloy")], 14)
    for sign in SIDES:
        q = p + Y * (sign * .412)
        pad(s, q - UP * .389, UP, (1.041, .331, .224), "frame")
        rim(s, q, Y, .446, .049, .156, "seal", 24)
        rim(s, q, Y, .454, .017, .083, "steel", 24)
        for side in SIDES:
            end = q + X * side * .491 - UP * .368
            beam(s, end, q + X * side * .383 + UP * .174, .076, .107,
                 "alloy", up=Y)
            plate(s, end, (.189, .224, .156), "paint", .26)
    # Split lift covers nest between the two hold-down straps.
    plate(s, p + UP * .39, (.498, .654, .121), "undercoat", .21)
    for j in range(4):
        plate(s, p + UP * .448 + Y * (j - 1.5) * .12, (.36, .066, .047), "alloy")


def exchanger(s, p):
    # The centre load is a plate heat exchanger with paired return ports.
    pad(s, p, -Y, (1.033, .842, 2.091), "undercoat", .37)
    for y in (-.79, .815):
        q = p + Y * y
        pad(s, q, Y, (1.093, .889, .169), "paint", .39)
        plate(s, q - UP * .428, (1.167, .275, .136), "frame")
    plate(s, p + UP * .425, (.829, 1.421, .07), "seal")
    for k in range(10):
        plate(s, p + UP * .46 + Y * (k - 4.5) * .132, (.706, .057, .067), "alloy")
    # Cross-over pipe in a pair of copper compression fittings.
    for side in SIDES:
        q = p + X * (.265 * side) - Y * 1.03 - UP * .057
        casing(s, q, -Y, [(-.043, .158, "alloy"), (.076, .158, "steel"),
               (.111, .144, "alloy"), (.111, .118, "seal"), (.086, .104, "frame")], 16)
        sleeve(s, q - Y * .119, Y, .09, .071, "copper", 6)
    manifold = p - Y * 1.153 - UP * .057
    tube(s, [manifold - X * .265 + Y * .063, manifold - X * .265 - Y * .155,
             manifold + X * .265 - Y * .155, manifold + X * .265 + Y * .063],
         .057, "alloy", 10, bend=.138)
    pad(s, p - Y * 1.051 + UP * .223, -Y, (.617, .16, .052), "frame")
    pad(s, p - Y * 1.077 + UP * .223, -Y, (.45, .065, .017), "stripe")


def trailer():
    s = fitting("trailer")
    drawbar(s)
    carrier(s)
    pump(s, Vector((-1.328, .86, 1.961)))
    pump(s, Vector((1.328, .04, 1.961)))
    exchanger(s, Vector((0, .45, 1.966)))
    # Low tool locker against the aft stop, clear of the service panel.
    p = Vector((-.52, -1.646, 1.657))
    plate(s, p, (2.12, .842, .377), "undercoat")
    plate(s, p + UP * .16, (2.145, .87, .096), "frame")
    plate(s, p + UP * .208, (1.903, .622, .044), "alloy")
    plate(s, p + UP * .234, (.716, .262, .04), "seal")
    beam(s, p + UP * .249 - X * .391, p + UP * .249 + X * .391, .057, .061, "steel")
    for side in SIDES:
        latch = p + X * (.749 * side) - Y * .415
        pad(s, latch, -Y, (.171, .306, .083), "frame")
        pad(s, latch - Y * .036, -Y, (.111, .156, .055), "steel")
        strap = p + X * (.748 * side) + UP * .218
        beam(s, strap - Y * .413, strap + Y * .413, .114, .066, "undercoat")
        q = Vector((1.337 + side * .326, -1.769, 1.482))
        plate(s, q, (.261, .289, .067), "seal")
        tube(s, [q - Y * .086, q + UP * .103 - Y * .086, q + UP * .103 + Y * .086,
                 q + Y * .086], .025, "steel", 7, bend=.054)
    return s


def plinth(s):
    """Sealed relay pedestal on the four original Kharon jack locations."""
    plate(s, (0, 0, .026), (4.819, 4.27, .632), "frame", .22)
    plate(s, (0, 0, .341), (4.733, 4.154, .141), "alloy", .21)
    plate(s, (0, 0, .408), (4.461, 3.921, .092), "undercoat", .12)
    for side in SIDES:
        x = side * 1.917
        for y in (-1.562, 1.569):
            # Recessed anchor nut and steel washer under the guard rail.
            p = Vector((x, y, 0))
            casing(s, p, UP, [(-.941, .33, "frame"), (-.222, .33, "alloy"),
                   (-.126, .384, "undercoat"), (.466, .384, "paint"),
                   (.497, .301, "frame"), (.531, .213, "alloy"), (.55, .168, "frame")], 14)
            sleeve(s, p + UP * .565, UP, .136, .087, "steel", 8)
        tube(s, [(x, -1.544, .471), (x, -1.544, 1.356), (x, 1.557, 1.356),
                 (x, 1.557, .471)], .047, "paint", 8, bend=.172)
        tube(s, [(x, -1.544, .959), (x, 1.557, .959)], .029, "alloy", 8)
        tube(s, [(x, 0, .439), (x, 0, 1.357)], .043, "alloy", 8)
        plate(s, (x, 0, .523), (.171, .248, .181), "frame")
        pad(s, (2.372 * side, 0, .036), X * side, (2.661, .363, .103), "seal")
        for i in (-1, 0, 1):
            pad(s, (2.401 * side, .827 * i, .041), X * side, (.733, .212, .071), "alloy")
        pad(s, (1.452 * side, -2.128, .021), -Y, (.657, .326, .058), "seal")
        pad(s, (1.452 * side, -2.147, .021), -Y, (.519, .164, .049), "paint")
    for y in (-1.691, 1.548):
        plate(s, (0, y, .456), (2.934, .307, .043), "frame")
        for k in range(16):
            beam(s, ((k - 7.5) * .176, y - .127, .481), ((k - 7.5) * .176, y + .127, .481),
                 .072, .046, "alloy", bevel=0)


def console(s):
    # Hinged weatherproof enclosure and a recessed optical instrument.
    p = Vector((-.334, -.401, 1.544))
    plate(s, p, (2.095, 1.63, 2.118), "undercoat", .21)
    plate(s, p - UP * .967, (2.31, 1.823, .314), "frame", .217)
    for side in SIDES:
        door = p + X * (side * 1.043)
        pad(s, door, X * side, (1.249, 1.709, .143), "seal")
        pad(s, door + X * (side * .073), X * side, (1.135, 1.596, .083), "panel")
        if side > 0:
            pad(s, door + X * .124, X, (.959, .961, .057), "frame")
            for i in range(7):
                x, y, z = door + X * .159 + UP * ((i - 3) * .121)
                beam(s, (x, y - .377, z), (x, y + .377, z), .099, .064,
                     "alloy", up=Vector((.414, 0, .91)))
        else:
            pad(s, door - X * .111, -X, (.617, .317, .049), "frame")
            pad(s, door - X * .13, -X, (.524, .21, .05), "stripe")
            for height in (-.347, .347):
                tube(s, [door + Vector((x, y, height)) for x, y in
                         ((-.088, .292), (-.182, .292), (-.182, -.292), (-.088, -.292))],
                     .028, "alloy", 8)
        for edge in SIDES:
            at = door + X * (side * .128) + UP * (.517 * edge) - Y * .53
            pad(s, at, X * side, (.258, .216, .067), "alloy")
            pad(s, at + X * (side * .024), X * side, (.109, .144, .081), "steel")
    # The folded hood shades the display. Keep the face readable from
    # the central flight path without a floating symbol over the cabinet.
    plate(s, p + UP * 1.051 - Y * .063, (2.291, 1.82, .177), "alloy", .189)
    plate(s, p + UP * 1.144 - Y * .279, (2.425, 2.227, .124), "undercoat", .129)
    plate(s, p + UP * 1.216 - Y * .05, (1.835, 1.218, .075), "frame")
    for i in range(8):
        top = p + UP * 1.249 + Y * (.126 * i - .483)
        beam(s, top - X * .827, top + X * .827, .071, .064, "alloy", bevel=.34)
    face = p - Y * .891 + UP * .282
    pad(s, face + Y * .039, -Y, (1.849, 1.159, .221), "frame")
    pad(s, face - Y * .066, -Y, (1.593, .894, .089), "alloy")
    pad(s, face - Y * .106, -Y, (1.469, .797, .094), "rubber")
    pad(s, face - Y * .147, -Y, (1.256, .601, .048), "glass")
    for i in range(4):
        pin = face + X * (i * .191 - .287) - Y * .173
        pad(s, pin, -Y, (.102, .447, .017), "frame")
        for tick in range(3):
            level = .089 + .026 * i
            slot = pin - Y * .008 + UP * ((tick + .5) * level - .194)
            pad(s, slot, -Y, (.061, level - .016, .011), "light")
    for side in SIDES:
        x = side * .893
        for z in (.842, .093, -.467):
            sleeve(s, p + Vector((x, -.822, z)), Y, .039, .053, "steel", 6)
        beam(s, face + Vector((x, .02, .461)), face + Vector((x, -.378, .762)),
             .061, .143, "frame")
    # Tilted controller on a steel return ledge.
    ledge = p - Y * .994 - UP * .456
    normal = Vector((0, -.478, .878)).normalized()
    pad(s, ledge, normal, (1.864, .617, .149), "alloy")
    pad(s, ledge + normal * .079, normal, (1.679, .493, .071), "frame")
    for x in (-.625, -.342):
        center = ledge + X * x + normal * .119
        casing(s, center, normal, [(-.028, .107, "steel"), (.022, .107, "alloy"),
               (.026, .081, "seal"), (.104, .081, "frame"), (.123, .067, "alloy")], 10)
    pad(s, ledge + X * .273 + normal * .112, normal, (.796, .263, .058), "alloy")
    pad(s, ledge + X * .273 + normal * .141, normal, (.671, .145, .046), "rubber")
    pad(s, ledge + X * .273 + normal * .164, normal, (.54, .117, .071), "paint")
    pad(s, p - Y * .814 - UP * .784, -Y, (1.698, .359, .084), "frame")
    for i in range(3):
        t = p - Y * .872 - UP * (.851 - .071 * i)
        beam(s, t - X * .692, t + X * .692, .057, .024, "alloy", bevel=0)


def reflector(s):
    # The dish is a thin paraboloid. Its face and stiffening ribs share
    # a focal length, placing the feed at the tip of its three supports.
    post = Vector((.77, .858, 0))
    axis, u, v = axes((-.37, -.728, .42), UP)
    focus = 1.278
    pivot = post + UP * 4.739
    dish = pivot + axis * .272
    casing(s, post, UP, [(.267, .548, "frame"), (.648, .548, "alloy"),
           (.814, .448, "undercoat"), (1.106, .402, "alloy"), (1.171, .316, "panel"),
           (3.431, .221, "steel"), (3.534, .22, "frame"), (3.601, .27, "alloy"),
           (3.863, .263, "undercoat"), (4.033, .31, "frame")], 18)
    for h, radius in ((1.21, .326), (2.717, .264), (3.833, .316)):
        rim(s, post + UP * h, UP, radius + .031, .059, .123, "paint", 18)
    tube(s, [post + UP * .664 - X * .43, post + UP * .89 + X * .51,
             post + UP * 1.31 + X * .439, post + UP * 3.347 + X * .324,
             post + UP * 3.721 + X * .138], .045, "seal", 8, bend=.236)
    tube(s, [post + UP * 1.34 - X * .18, post + UP * .878 + X * .503,
             (1.374, .461, .886), (.697, .039, .886)], .069, "alloy", 8)
    # Fork cheeks turn on the bearing directly behind the reflector.
    beam(s, pivot - u * .363 - UP * .768, pivot + u * .363 - UP * .768,
         .21, .213, "alloy")
    for sign in SIDES:
        anchor = pivot + u * (.323 * sign)
        beam(s, anchor - UP * .795, anchor, .159, .269, "undercoat", up=axis, taper=.801)
        sleeve(s, anchor, u, .172, .219, "alloy", 14)
        sleeve(s, anchor + u * (.102 * sign), u, .109, .087, "steel", 8)
    sleeve(s, pivot, u, .149, .684, "frame", 16)
    sleeve(s, pivot + axis * .124, axis, .243, .297, "alloy", 16)
    profile = [(r * r / (4 * focus) - .065, r, "undercoat")
               for r in (.101, .319, .622, .918, 1.132)]
    profile += [(.196, 1.203, "alloy"), (.268, 1.264, "steel"),
                (.329, 1.263, "alloy"), (.351, 1.222, "frame"), (.313, 1.179, "alloy")]
    profile += [(r * r / (4 * focus), r, "ceramic")
                for r in (1.174, .99, .841)]
    profile += [(.136, .827, "panel"), (.129, .821, "panel"), (.13, .815, "ceramic")]
    profile += [(r * r / (4 * focus), r, "ceramic")
                for r in (.796, .61, .417, .22, .121)]
    casing(s, dish, axis, profile, 36)
    casing(s, dish, axis, [(-.034, .158, "alloy"), (.026, .147, "panel"),
           (.038, .11, "alloy"), (.038, .068, "frame"), (.019, .057, "undercoat")], 16)
    for i in range(12):
        a = (i + .5) * tau / 12
        radial = u * cos(a) + v * sin(a)
        prev = None
        for r in (.193, .583, .897, 1.211):
            p = dish + radial * r + axis * (r * r / (4 * focus) - .088)
            if prev is not None:
                beam(s, prev, p, .053, .104, "alloy", up=axis, bevel=0)
            prev = p
        if i % 4 == 2:
            toe = dish + radial * 1.172 + axis * .278
            feed = dish + axis * (focus + .097) + radial * .063
            tube(s, [toe, feed], .027, "frame", 7)
            sleeve(s, toe + axis * .035, axis, .069, .113, "steel", 10)
    casing(s, dish + axis * focus, axis, [(-.141, .157, "frame"), (-.094, .157, "alloy"),
           (.028, .088, "steel"), (.046, .111, "undercoat"), (.194, .111, "alloy"),
           (.21, .08, "frame")], 16)


def relay():
    s = fitting("relay")
    s.palette.update(light="61c89e", glass="285553", panel="7f8987", ceramic="bcbaa9")
    plinth(s)
    console(s)
    reflector(s)
    return s


def main():
    output = Path.cwd() / "current_dev/assets/service"
    output.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material = flight_material()
    for model in (tow, trailer, relay):
        skin = model()
        obj = bake(skin, bpy.context.scene, material, output, occlusion=True)
        print(skin.name, len(obj.data.loop_triangles), "triangles")


if __name__ == "__main__":
    main()
