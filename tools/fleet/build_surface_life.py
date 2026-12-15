"""Build the populated surface kit and a skinned survey rover in Blender 4.5.

Run from the repository root with Blender --background --factory-startup -P.
Coordinates are Blender metres, with travel toward +Y and height along +Z.
"""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, Skin, bake, flight_material
from build_ground import OUTPUT, SECTORS, lathe, pipe, plate
import surface_geology as geology
from ground_forms import UP, X, Y, arc, beam, rim, sleeve, tube, turn


def sector_landmark(sector):
    s = Skin("vista_" + sector, SECTORS[sector])
    if sector == "ignis":
        return geology.vista_ignis()
    elif sector == "cryo":
        return geology.vista_cryo()
    elif sector == "kharon":
        return geology.vista_kharon()
    elif sector == "vespera":
        # Offset residential terraces with a facade of alternating dark and occupied flats.
        plate(s, (0, 0, 1), (18, 17, 3), "frame")
        for level, (x, w, d) in enumerate(
            [(0, 17, 16), (-1.2, 14, 14), (-2, 11, 12), (-2.7, 8, 9)]
        ):
            z = 2 + level * 12
            plate(s, (x, 0, z + 5.8), (w, d, 12), "paint")
            for floor in range(4):
                height = z + 1 + floor * 2.8
                plate(s, (x, 0, height), (w + 0.8, d + 0.8, 0.45), "steel")
                for side in [-1, 1]:
                    for k in range(5):
                        plate(
                            s,
                            (x + (k - 2) * w / 5.8, side * (d / 2 + 0.1), height + 1.2),
                            (w / 8.5, 0.3, 1.25),
                            "light" if (level + k * 3 + floor) % 7 < 3 else "glass",
                        )
        lathe(s, [(49, 1.4), (51, 0.8), (57, 0.21), (58, 0.2)], "copper", 16, (-2.7, 0))
    elif sector == "xylo":
        # Hollow parasol caps, luminous gills and intertwined mycelial stems.
        s.palette.update(
            paint="896a85",
            stripe="b7b38a",
            frame="4b5a4c",
            steel="948185",
            light="e6c878",
        )
        for j, (x, y, h, r) in enumerate(
            [(0, 0, 29, 8.9), (-4.8, 2, 14, 4.8), (4.2, -2.7, 9.3, 3.8)]
        ):
            s.tube(
                [
                    (x, y, -1.2),
                    (x + 0.7, y, h * 0.25),
                    (x - 0.8, y + 0.4, h * 0.67),
                    (x, y, h),
                ],
                [2.5, 1.35, 0.91, 1.4],
                "frame",
                18,
            )
            lathe(
                s,
                [
                    (h - 2, 1.2),
                    (h - 1.2, r * 0.74),
                    (h - 0.55, r),
                    (h + 0.3, r * 0.94),
                    (h + 2.4, r * 0.5),
                    (h + 3.1, 0.32),
                ],
                "paint",
                32,
                (x, y),
            )
            for k in range(16):
                a = k * tau / 16 + j
                s.tube(
                    [
                        (x + f * r * cos(a), y + f * r * sin(a), h - 2.14 + 1.48 * f)
                        for f in [0.13, 0.45, 0.70, 0.99]
                    ],
                    [0.17, 0.17, 0.13, 0.045],
                    "light" if k % 4 == 0 else "stripe",
                    6,
                )
    elif sector == "thalassa":
        # A semi-submersible gas holder with catwalks, bell tanks and supply pipes.
        for side in [-1, 1]:
            plate(s, (side * 9.7, 0, -1.8), (4.8, 27, 3.5), "frame")
            for y in [-8, 8]:
                lathe(
                    s, [(-2.5, 2), (0, 2.3), (8.2, 1.7)], "copper", 20, (side * 9.7, y)
                )
        plate(s, (0, 0, 8), (25, 25, 2), "paint")
        for x, y, r in [(-5.4, -3, 5.3), (5.2, 3.1, 4.9)]:
            s.pod((x, y, 14), (r, r, r), "ceramic", 14, 24)
            lathe(s, [(13.5, r * 1.02), (13.9, r * 1.02)], "stripe", 24, (x, y))
            pipe(
                s,
                [(x, y, 17), (x, y, 21), (x, y + 3, 22), (x, y + 5, 22), (x, y + 5, 9)],
                0.39,
                "copper",
                10,
            )
        for side in [-1, 1]:
            for j in range(8):
                pipe(
                    s,
                    [(side * 12, -11 + j * 3, 9), (side * 12, -11 + j * 3, 10.8)],
                    0.11,
                )
            pipe(s, [(side * 12, -11, 10.8), (side * 12, 10, 10.8)], 0.13, "stripe")
    return s


def instrument_marker(name):
    s = Skin(name, "rescue")
    s.palette.update(paint="b56436", stripe="bf924d", frame="344148", alloy="59666c",
                     steel="8b989d", ceramic="bdbfb9", seal="1b2529", glass="25404c",
                     rubber="1d2427", green="7ce0ac", copper="99674c")
    if name == "patrol_gate":
        # The structural hoop is continuous even between the luminous
        # arcs. Preserve the original 3.31 m pilot clearance.
        origin = Vector((0, 0, 0))
        rim(s, origin, -Y, 3.571, 0.226, 0.257, "frame", 96)
        rim(s, origin, -Y, 3.389, 0.074, 0.321, "alloy", 96)
        for quadrant in range(4):
            a = quadrant*pi/2
            b = a + pi/2
            arc(s, origin, a+0.071, b-0.071, 3.61, 0.089, 0.323,
                "steel", 18, axis=-Y)
            arc(s, origin, a-0.081, a+0.081, 3.668, 0.334, 0.477,
                "alloy", 4, axis=-Y)
            for j in range(4):
                start = a + 0.115 + j*0.342
                arc(s, origin, start, start+0.321, 3.665, 0.113, 0.273,
                    "frame" if j%2 else "alloy", 5, axis=-Y)
                arc(s, origin, start+0.036, start+0.083, 3.696, 0.072, 0.291,
                    "ceramic", 2, axis=-Y)
            radial = Vector((cos(a), 0, sin(a)))
            tangent = Vector((-sin(a), 0, cos(a)))
            beam(s, radial*3.52, radial*3.736, 0.337, 0.436, "alloy",
                 up=Y, taper=0.687)
            for j in (-1, 1):
                mount = Vector((cos(a+j*0.096), 0, sin(a+j*0.096)))*3.485
                sleeve(s, mount, Y, 0.161, 0.44, "copper", 10)
                beam(s, radial*3.679+tangent*0.1*j, mount,
                     0.124, 0.306, "steel", up=Y)
            for sign in (-1, 1):
                arc(s, sign*Y*0.146, a+0.104, b-0.104, 3.554, 0.198, 0.084,
                    "seal", 22, axis=-Y)
                arc(s, sign*Y*0.187, a+0.144, b-0.144, 3.528, 0.134, 0.056,
                    "green", 22, axis=-Y)
                arc(s, sign*Y*0.23, a-0.057, a+0.057, 3.593, 0.191, 0.074,
                    "steel", 3, axis=-Y)
                arc(s, sign*Y*0.272, a-0.031, a+0.031, 3.561, 0.122, 0.064,
                    "green", 3, axis=-Y)
        return s

    # Compact pressure capsule. A gasket around the access hatch continues
    # under the retaining ring. Twin grab rails flank the recessed windows.
    s.palette.update(paint="9c5028", ceramic="9dacae", glass="1c3441")
    turn(s, (0, 0, 0), Y,
         [(-1.314, 0.339), (-1.242, 0.461), (-1.056, 0.616), (-0.824, 0.707),
          (-0.684, 0.736), (0.473, 0.736), (0.673, 0.721), (0.927, 0.643),
          (1.186, 0.487), (1.307, 0.332)], "alloy", 24)
    for j in range(10):
        a, b = j*tau/10, (j+1)*tau/10
        arc(s, (0, -0.022, 0), a+0.015, b-0.015, 0.749, 0.063, 1.131,
            "paint" if j not in (1, 3, 7) else "alloy", 3, axis=Y)
    turn(s, (0, 0, 0), Y, [(0.584, 0.741), (0.903, 0.669), (1.169, 0.501)],
         "paint", 24)
    for y, r, w, mat in [(-1.273, 0.447, 0.156, "frame"), (-0.787, 0.741, 0.109, "frame"),
                          (-0.681, 0.753, 0.137, "ceramic"), (0.743, 0.728, 0.089, "alloy"),
                          (1.217, 0.467, 0.106, "frame")]:
        rim(s, (0, y, 0), Y, r, 0.129, w, mat, 24)
    sleeve(s, (0, 1.31, 0), Y, 0.311, 0.217, "alloy", 24)
    sleeve(s, (0, 1.411, 0), Y, 0.167, 0.042, "seal", 16)
    rim(s, (0, -1.323, 0), Y, 0.411, 0.081, 0.129, "steel", 24)
    sleeve(s, (0, -1.311, 0), Y, 0.336, 0.099, "seal", 24)
    sleeve(s, (0, -1.362, 0), Y, 0.242, 0.029, "alloy", 20)
    for j in range(4):
        a = tau*(j+0.5)/4
        sleeve(s, (0.278*cos(a), -1.367, 0.278*sin(a)), Y, 0.034, 0.041, "steel", 8)
    turn(s, (0, 0.037, 0), UP, [(0.489, 0.503), (0.713, 0.456),
                                (0.812, 0.411), (0.831, 0.371)], "frame", 24)
    sleeve(s, (0, 0.037, 0.822), UP, 0.367, 0.068, "ceramic", 24)
    rim(s, (0, 0.037, 0.862), UP, 0.276, 0.059, 0.063, "alloy", 24)
    sleeve(s, (0, 0.037, 0.862), UP, 0.223, 0.054, "glass", 20)
    for j in range(8):
        a = (j+0.5)*tau/8
        sleeve(s, (0.318*cos(a), 0.037+0.318*sin(a), 0.851), UP, 0.028, 0.034, "frame", 6)
    for side in (-1, 1):
        def p(x, y, h):
            return Vector((x*side, y, h))
        sleeve(s, p(0.372, 0.037, 0.807), Y, 0.042, 0.179, "steel", 10)
        beam(s, p(0.356, -0.851, -0.576), p(0.356, 0.905, -0.554),
             0.107, 0.213, "frame")
        beam(s, p(0.334, -0.703, -0.672), p(0.334, 0.797, -0.666),
             0.198, 0.075, "steel")
        tube(s, [p(0.273, -1.042, 0.351), p(0.389, -0.822, 0.611),
                 p(0.478, -0.361, 0.619), p(0.478, 0.359, 0.611),
                 p(0.293, 0.944, 0.501)], 0.03, "steel", 7)
        n = Vector((side, 0, 0.414)).normalized()
        center = n*0.698 + Y*0.183
        beam(s, center-Y*0.411, center+Y*0.411, 0.381, 0.173,
             "alloy", up=n, bevel=0.738)
        beam(s, center-Y*0.334+n*0.084, center+Y*0.334+n*0.084, 0.261, 0.052,
             "glass", up=n, bevel=0.743)
        for z in (0.162, -0.266):
            tube(s, [p(0.632, -0.621, z), p(0.831, -0.489, z), p(0.831, 0.319, z),
                     p(0.637, 0.503, z)], 0.043, "steel", 8, bend=0.074)
        gauge = p(0.658, -0.808, 0.224)
        sleeve(s, gauge, Y, 0.115, 0.298, "frame", 12)
        sleeve(s, gauge-Y*0.131, Y, 0.082, 0.114, "green", 12)
        sleeve(s, p(0.656, 0.781, 0.207), X, 0.103, 0.139, "alloy", 10)
        sleeve(s, p(0.716, 0.781, 0.207), X, 0.071, 0.058, "green", 10)
        stem = p(0.304, -0.874, 0.497)
        top = p(0.381, -1.234, 0.923 if side < 0 else 0.747)
        tube(s, [stem, top], 0.022, "steel", 7)
        tube(s, [stem, stem.lerp(top, 0.34)], 0.061, "frame", 8)
    return s


def gate_projector():
    s = Skin("gate_projector", "patrol")
    s.palette.update(paint="635976", stripe="78608a", frame="2c3246", steel="737b90",
                     seal="191b2a", alloy="484d62", glass="245268", light="63a7b6")
    # Rail altitude varies between 10 and 14 metres. The foundation passes
    # below the pavement at -1 even at the highest point on the fork.
    lathe(s, [(-15.67, 1.367), (-12.04, 1.367), (-10.21, 1.198),
              (-9.32, 1.11), (-8.297, 0.846)], "alloy", 12, smooth=False)
    for level, r in ((-14.63, 1.408), (-12.61, 1.41), (-10.35, 1.284), (-9.01, 1.185)):
        sleeve(s, (0, 0, level), UP, r, 0.293, "paint", 12)
    beam(s, (0, 0, -9.11), (0, 0, 12.76), 1.064, 1.319, "seal")
    for side in (-1, 1):
        for sign in (-1, 1):
            x, y = side*0.511, sign*0.61
            beam(s, (x, y, -9.41), (x, y, 12.671), 0.272, 0.306, "paint")
            beam(s, (side*0.792, sign*0.84, -11.953), (x, y, -8.639),
                 0.314, 0.415, "steel")
        # The eleven optical windows line up with CityLaserGate's 2 m
        # spacing and span its ±0.45 m sweep at X = ±0.9 from the column.
        for j in range(11):
            z = -8 + j*2
            plate(s, (side*0.676, 0, z), (0.419, 0.876, 1.459), "alloy", 0.26)
            plate(s, (side*0.843, 0, z), (0.174, 0.627, 1.264), "glass", 0.26)
            plate(s, (side*0.921, 0, z), (0.064, 0.234, 1.049), "light", 0.361)
            y = side*0.634
            plate(s, (0, y, z), (0.749, 0.211, 1.347), "frame")
            beam(s, (-0.451, y, z-0.741), (0.451, y, z+0.741),
                 0.139, 0.216, "alloy", up=Y)
            if j % 2 == 0:
                plate(s, (0, side*0.742, z), (0.121, 0.055, 0.754), "light")
    for j in range(12):
        z = -9.0 + 2*j
        plate(s, (0, 0, z - 0.069), (1.691, 1.794, 0.384), "paint", 0.32)
        plate(s, (0, 0, z + 0.043), (1.778, 1.864, 0.098), "steel", 0.32)
    return s


def hazard(name):
    return {
        "gate_projector": gate_projector,
        "ice_calving": geology.ice_calving,
        "ice_cornice": geology.ice_cornice,
        "ruin_corbel": geology.ruin_corbel,
        "ruin_keystone": geology.ruin_keystone,
    }[name]()


WHEEL_RADIUS = 0.78


def rover():
    """Compact six-wheel survey vehicle with a separate scanning head."""
    s = Skin("field_rover", "rescue")
    s.palette.update(paint="965339", stripe="ac7e3c", frame="303a41", alloy="535f61",
                     steel="889596", panel="704531", seal="1b2529", rubber="161b1e",
                     glass="25404c", light="d6d3b4", ceramic="b0b6af", red="9a3a26")
    bones = []
    # Closed faceted body with space for the three steering knuckles per
    # side. The rocker beams are part of the body, tyres and hubs rotate.
    s.shell((0, 0, 1.322), [
        (-2.647, 1.22, 0.337, 0.041), (-2.18, 1.526, 0.513, 0.061),
        (1.693, 1.555, 0.622, 0.08), (2.36, 1.458, 0.41, 0.114),
        (2.662, 1.232, 0.276, 0.03)], "frame", False, 0.49, 16)
    plate(s, (0, -0.109, 1.938), (3.41, 4.953, 0.497), "paint", 0.357)
    plate(s, (0, 0.26, 2.235), (2.763, 2.854, 0.493), "alloy", 0.336)
    plate(s, (0, -1.919, 2.228), (2.78, 1.214, 0.378), "paint")
    plate(s, (0, -1.916, 2.423), (1.744, 0.912, 0.141), "frame")
    plate(s, (0, -2.558, 1.451), (2.81, 0.411, 0.438), "alloy")
    plate(s, (0, 2.5, 1.267), (3.115, 0.46, 0.384), "alloy")
    plate(s, (0, 2.353, 1.704), (2.935, 0.546, 0.528), "paint")
    plate(s, (0, 2.615, 1.709), (1.687, 0.137, 0.427), "seal")
    plate(s, (0, -2.594, 1.998), (1.678, 0.131, 0.53), "frame")
    plate(s, (0, 2.103, 2.167), (1.542, 0.499, 0.095), "frame")
    plate(s, (0, 2.724, 1.238), (1.123, 0.089, 0.264), "frame")
    for k in range(4):
        plate(s, (0, 2.687, 1.566 + 0.091*k), (1.583, 0.092, 0.043), "alloy")
        plate(s, (0, -2.658, 1.837 + 0.108*k), (1.497, 0.084, 0.052), "steel")
        plate(s, (0, 1.971 + 0.09*k, 2.218), (1.419, 0.044, 0.045), "alloy")
        plate(s, (-0.381+0.251*k, 2.761, 1.238), (0.066, 0.035, 0.181), "steel")
    # Splayed cabin window posts follow the gasketed laminated glass.
    s.shell((0, 0.26, 2.605), [
        (-1.118, 1.211, 0.233, 0.045), (-0.939, 1.251, 0.36, 0.066),
        (0.773, 1.24, 0.386, 0.061), (1.421, 1.11, 0.122, -0.163)],
        "glass", False, 0.39, 16)
    plate(s, (0, 0.188, 3.043), (2.502, 2.194, 0.174), "frame", 0.28)
    plate(s, (0, 0.188, 3.124), (2.451, 2.127, 0.131), "ceramic", 0.29)
    plate(s, (0, 0.19, 3.203), (1.241, 0.974, 0.084), "alloy", 0.341)
    beam(s, (0, 1.768, 2.401), (0, 1.115, 3.079), 0.065, 0.186, "frame")
    for side in (-1, 1):
        def p(x, y, h):
            return Vector((x*side, y, h))
        beam(s, p(1.132, 1.701, 2.316), p(1.19, 1.046, 3.079), 0.157, 0.164,
             "frame", taper=0.76)
        for y in (-0.636, 0.353):
            beam(s, p(1.26, y, 2.308), p(1.19, y, 3.046), 0.138, 0.137, "frame")
        plate(s, p(1.218, -0.841, 2.644), (0.238, 0.47, 0.827), "paint")
        plate(s, p(1.428, 0.26, 2.173), (0.073, 1.876, 0.414), "paint")
        plate(s, p(1.463, -0.351, 2.309), (0.127, 0.312, 0.069), "frame")
        beam(s, p(1.262, 1.037, 2.439), p(1.529, 1.183, 2.691),
             0.056, 0.076, "frame")
        plate(s, p(1.54, 1.186, 2.738), (0.237, 0.167, 0.283), "alloy", 0.461)
        plate(s, p(1.529, 1.104, 2.743), (0.179, 0.047, 0.216), "glass", 0.29)
        plate(s, p(1.023, -2.579, 1.986), (0.288, 0.092, 0.41), "frame")
        plate(s, p(1.026, -2.603, 1.996), (0.176, 0.119, 0.262), "steel")
        plate(s, p(1.142, -2.747, 1.439), (0.382, 0.097, 0.227), "seal")
        for x in (0.203, 0.492, 0.782):
            plate(s, p(x, -2.757, 1.391), (0.071, 0.067, 0.182), "frame")
        for j in range(5):
            plate(s, p(1.102, -2.25 + 0.163*j, 2.428), (0.293, 0.078, 0.084), "alloy")
        # Recessed front and rear marker lights, towing eyes and roof rail.
        plate(s, p(1.117, 2.611, 1.725), (0.449, 0.167, 0.319), "frame")
        for dx in (-0.091, 0.091):
            sleeve(s, p(1.117+dx, 2.691, 1.749), Y, 0.094, 0.143, "alloy", 12)
            sleeve(s, p(1.117+dx, 2.767, 1.749), Y, 0.061, 0.027, "light", 12)
        plate(s, p(1.134, -2.796, 1.465), (0.271, 0.042, 0.094), "red")
        rim(s, p(0.942, 2.659, 1.031), X, 0.141, 0.074, 0.116, "stripe", 10)
        tube(s, [p(1.566, -2.223, 2.074), p(1.824, -2.026, 2.21),
                 p(1.824, 1.899, 2.21), p(1.521, 2.149, 1.967)], 0.061, "steel", 8)
        beam(s, p(1.646, -2.363, 1.824), p(1.646, 2.219, 1.824),
             0.33, 0.39, "alloy")
        for y in (-1.83, 0, 1.83):
            axle = p(2.08, y, WHEEL_RADIUS)
            beam(s, p(1.184, y+0.33, 1.414), p(1.62, y, WHEEL_RADIUS),
                 0.241, 0.315, "alloy")
            beam(s, p(1.136, y-0.54, 1.161), p(1.65, y, WHEEL_RADIUS),
                 0.186, 0.203, "frame")
            sleeve(s, p(1.719, y, WHEEL_RADIUS), X, 0.205, 0.857, "steel", 12)
            arc(s, axle, 0.355, pi-0.355, 0.94, 0.089, 0.781, "alloy", 14, axis=X)
            arc(s, axle + side*X*0.357, 0.346, pi-0.346, 0.959, 0.117, 0.121,
                "paint", 14, axis=X)
            # Tie each arch to the chassis with two sloping brackets.
            for sign in (-1, 1):
                beam(s, p(2.207, y+sign*0.575, 1.482), p(1.657, y+sign*0.68, 1.866),
                     0.148, 0.143, "alloy")
    mast = Vector((0, -1.85, 0))
    sleeve(s, mast + UP*2.514, UP, 0.419, 0.296, "alloy", 16)
    turn(s, mast, UP, [(2.531, 0.311), (2.693, 0.298), (2.94, 0.197),
                       (3.518, 0.196), (3.569, 0.131), (4.256, 0.128)], "steel", 16)
    for h, r in ((2.912, 0.239), (3.493, 0.213), (4.162, 0.233)):
        sleeve(s, mast + UP*h, UP, r, 0.139, "frame", 16)
    tube(s, [mast-X*0.32+UP*2.47, mast-X*0.293+UP*3.211,
             mast-X*0.188+UP*3.891, mast+UP*4.183], 0.046, "seal", 8)
    bones.append(("Chassis", (0, 0, 1.2), (0, 1, 1.2), 0, len(s.vertices), None))
    for side in (-1, 1):
        axis = X*side
        for j, y in enumerate((-1.83, 0, 1.83)):
            axle = Vector((side*2.08, y, WHEEL_RADIUS))
            start = len(s.vertices)
            turn(s, axle, axis, [(-0.334, 0.489), (-0.322, 0.638), (-0.233, 0.733),
                                 (0.233, 0.733), (0.322, 0.638), (0.334, 0.489)],
                 "rubber", 24)
            for k in range(24):
                a = k*tau/24
                n = Y*cos(a) + UP*sin(a)
                tangent = Y*(-sin(a)) + UP*cos(a)
                tread = axle + n*0.737
                beam(s, tread-axis*0.274, tread+axis*0.274+tangent*0.072,
                     0.119, 0.082, "rubber" if k%2 else "seal", up=n, bevel=0)
                if k % 4 == 0:
                    sleeve(s, axle+axis*0.376+n*0.254, axis, 0.039, 0.084, "steel", 6)
            rim(s, axle+axis*0.317, axis, 0.511, 0.071, 0.12, "steel", 20)
            sleeve(s, axle+axis*0.301, axis, 0.393, 0.123, "alloy", 20)
            sleeve(s, axle+axis*0.356, axis, 0.189, 0.141, "seal", 12)
            sleeve(s, axle+axis*0.41, axis, 0.117, 0.058, "steel", 12)
            bones.append((f"Wheel_{side}_{j}", axle, axle+Y*0.5, start, len(s.vertices), "Chassis"))
    start = len(s.vertices)
    head = mast + UP*4.34
    sleeve(s, head - UP*0.074, UP, 0.242, 0.132, "alloy", 18)
    plate(s, head + UP*0.019, (1.153, 0.488, 0.171), "frame", 0.41)
    plate(s, head + UP*0.216, (1.173, 0.571, 0.422), "paint", 0.39)
    plate(s, head + UP*0.424 + Y*0.047, (1.224, 0.761, 0.113), "ceramic", 0.297)
    plate(s, head + UP*0.213 + Y*0.245, (1.001, 0.241, 0.364), "seal", 0.22)
    plate(s, head + UP*0.213 - Y*0.282, (0.861, 0.067, 0.273), "frame")
    for j in range(7):
        plate(s, head + UP*0.21 - Y*0.321 + X*(j-3)*0.102, (0.053, 0.04, 0.213), "alloy")
    for x, r in ((-0.291, 0.143), (0.092, 0.174), (0.349, 0.064)):
        lens = head + UP*0.209 + X*x + Y*0.364
        rim(s, lens, Y, r, r*0.172, 0.122, "steel", 16)
        sleeve(s, lens, Y, r*0.844, 0.076, "frame", 16)
        sleeve(s, lens + Y*0.036, Y, r*0.618, 0.017, "glass", 16)
    bones.append(("Panorama", head, head+Y*0.5, start, len(s.vertices), "Chassis"))
    return s, bones


def rigid_assembly(scene, material, skin, joints, clip_name, frame_end, animate, *, key_step=12):
    """Give each authored group rigid bone weights, then export one skinned surface."""
    obj = bake(skin, scene, material, OUTPUT, occlusion=True)
    arm = bpy.data.armatures.new(skin.name + " linkage")
    rig = bpy.data.objects.new(skin.name + " rig", arm)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, head, tail, start, end, parent in joints:
        bone = arm.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.parent = rig
    modifier = obj.modifiers.new("Moving assembly", "ARMATURE")
    modifier.object = rig
    for name, head, tail, start, end, parent in joints:
        group = obj.vertex_groups.new(name=name)
        group.add(list(range(start, end)), 1.0, "REPLACE")
        if parent is None:
            continue
        pose = rig.pose.bones[name]
        pose.rotation_mode = "XYZ"
        for frame in range(1, frame_end + 1, key_step):
            animate(pose, name, (frame - 1) * tau / (frame_end - 1), frame)
    rig.animation_data.action.name = clip_name
    scene.frame_start, scene.frame_end = 1, frame_end
    scene.frame_set(1)
    slots = list(obj.data.materials)
    mat_indices = [p.material_index for p in obj.data.polygons]
    obj.data.materials.clear()
    obj.data.materials.append(material)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT / (skin.name + ".glb")),
        export_format="GLB",
        use_selection=True,
        use_active_scene=True,
        export_animations=True,
        export_skins=True,
        export_vertex_color="ACTIVE",
        export_animation_mode="ACTIONS",
        export_anim_slide_to_zero=True,
        export_force_sampling=True,
    )
    obj.data.materials.clear()
    for slot in slots:
        obj.data.materials.append(slot)
    obj.data.polygons.foreach_set("material_index", mat_indices)
    return rig


def rig_rover(scene, material):
    def roll(pose, name, phase, frame):
        # Each patrol covers ±2 metres along Godot Z. Slow, stop and
        # reverse the wheels with the chassis while the camera still pans.
        pose.rotation_euler.x = 2*sin(phase)/WHEEL_RADIUS if name.startswith("Wheel") else 0.0
        pose.rotation_euler.z = sin(phase*3) * 1.1 if name == "Panorama" else 0.0
        pose.keyframe_insert(data_path="rotation_euler", frame=frame)

    skin, joints = rover()
    return rigid_assembly(scene, material, skin, joints, "Patrol", 193, roll, key_step=1)


def main():
    previous = bpy.context.scene
    scene = bpy.data.scenes.new("Surface patrol")
    bpy.context.window.scene = scene
    mat = flight_material()
    for i, sector in enumerate(SECTORS):
        obj = bake(sector_landmark(sector), scene, mat, OUTPUT, occlusion=True)
        obj.location = ((i % 3) * 44, (i // 3) * 52, 0)
    for i, name in enumerate(
        ["ice_calving", "ruin_keystone", "ice_cornice", "ruin_corbel", "gate_projector"]
    ):
        obj = bake(hazard(name), scene, mat, OUTPUT, occlusion=True)
        obj.location = (i * 22, -42, 3)
    for i, name in enumerate(["patrol_gate", "survival_pod"]):
        obj = bake(instrument_marker(name), scene, mat, OUTPUT, occlusion=True)
        obj.location = (i * 11, -61, 5)
    rig = rig_rover(scene, mat)
    rig.location = (22, -61, 0)
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.overlay.show_overlays = False
                space.region_3d.view_location = (38, 0, 14)
                space.region_3d.view_distance = 163
                space.region_3d.view_rotation = Vector((0.4, -1, 0.49)).to_track_quat(
                    "Z", "Y"
                )
    path = str(ROOT / "Art/Surface Patrol.blend")
    if "--gallery" in sys.argv:
        if bpy.data.filepath or {obj.name for obj in previous.objects} != {
            "Camera",
            "Light",
            "Cube",
        }:
            raise RuntimeError("Standalone gallery requires a factory-startup scene")
        bpy.data.scenes.remove(previous)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, copy=True)
    else:
        bpy.data.libraries.write(path, {scene}, compress=True)
    print("SURFACE_PATROL_BUILT", len(scene.objects))


if __name__ == "__main__":
    main()
