"""Articulated Kharon walking rig. +Z up, +Y along each five-metre link.

The hip sockets, pins, shoe knuckles and through-guide match the contact
frames in kharon_piledriver.gd. All five parts use the ground catalog.
"""

import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_fleet import SIDES, Skin, bake, flight_material
from build_ground import OUTPUT
from ground_forms import UP, X, Y, beam, plate, radial, rim, sleeve, tube, turn


def skin(part):
    s = Skin("kharon_driver_" + part, "desert")
    s.palette.update(paint="926945", stripe="b18752", light="b86f46", seal="262d31",
                     frame="43484a", ceramic="b6ae92", glass="422622", copper="986249",
                     rubber="232423", alloy="656668", steel="999c9b", panel="6e6153")
    return s


def weather(s):
    """Dust dulls the leading corners, soot gathers around the risers."""
    s.pigments = {}
    for i, (x, y, z) in enumerate(s.vertices):
        grain = 0.5 + 0.25*sin(2.13*x + 0.973*y) + 0.25*cos(3.77*z - 4.264*y)
        if s.name.endswith("chassis") and z > 1.76 and y > 0.66 and abs(x) > 1.73:
            s.pigments[i] = ("rubber", 0.25 + grain*0.353)
        elif s.name.endswith("shoe"):
            s.pigments[i] = ("panel", 0.44*grain + 0.09)
        elif s.name.endswith("ram") and z > 1.43:
            s.pigments[i] = ("frame", 0.26*grain)
        else:
            s.pigments[i] = ("panel", 0.25*grain)
    return s


def stack(s, p, height):
    sleeve(s, p+UP*1.814, UP, 0.502, 0.874, "panel", 16)
    turn(s, p, UP, [(1.935, 0.438), (2.337, 0.467), (2.415, 0.413),
                    (height-0.281, 0.332), (height-0.204, 0.379), (height, 0.384),
                    (height, 0.307), (height-0.38, 0.292), (1.935, 0.248), (1.935, 0.438)],
         "frame", 20, caps=False, smooth=False)
    sleeve(s, p+UP*(height-0.811), UP, 0.347, 0.108, "rubber", 20)
    rim(s, p+UP*(height-0.044), UP, 0.395, 0.082, 0.119, "rubber", 20)
    rim(s, p+UP*2.238, UP, 0.523, 0.109, 0.188, "steel", 16)
    rim(s, p+UP*(height-0.372), UP, 0.403, 0.105, 0.094, "alloy", 16)


def chassis():
    s = skin("chassis")
    # Split the bridge around a continuous guide. Its inner radius stays
    # clear of the sliding crosshead even at full pitch and end of travel.
    turn(s, (0, 0, 0), UP, [(-1.754, 1.213), (-1.526, 1.451), (-1.126, 1.451),
                           (-0.823, 1.316), (1.784, 1.364), (2.335, 1.239),
                           (3.194, 1.176), (3.461, 1.299), (3.597, 1.279),
                           (3.597, 0.884), (-1.754, 0.884), (-1.754, 1.213)],
         "frame", 32, caps=False, smooth=False)
    for z, r, h, color in [(-1.669, 1.281, 0.155, "alloy"), (-1.184, 1.526, 0.181, "steel"),
                            (0.464, 1.466, 0.371, "paint"), (1.819, 1.413, 0.249, "alloy"),
                            (2.44, 1.276, 0.192, "copper"), (3.272, 1.328, 0.276, "paint")]:
        rim(s, UP*z, UP, r, 0.255, h, color, 24)
    for j in range(10):
        n = radial(j*tau/10)
        beam(s, n*1.37+UP*0.553, n*1.31+UP*1.79, 0.192, 0.209, "alloy", up=n)
        sleeve(s, n*1.068+UP*3.647, UP, 0.074, 0.143, "steel", 6)
    for side in SIDES:
        beam(s, (-2.896, side*2.12, -0.12), (2.896, side*2.12, -0.12), 1.095, 1.21, "frame")
        beam(s, Y*side*1.162, Y*side*2.263, 1.061, 1.412, "alloy")
        x = side*2.655
        beam(s, (x, -3.941, -0.369), (x, 3.915, -0.369), 1.936, 1.22, "frame")
        # Faceted folded side covers are joined to their rails. Service
        # doors and their fasteners sit flush with the rear manifold.
        plate(s, (x, 0, 0.683), (2.229, 8.058, 2.191), "paint", 0.42)
        plate(s, (x, 0.04, 1.717), (1.86, 7.523, 0.324), "panel", 0.37)
        plate(s, (x, -0.887, 1.893), (1.377, 3.862, 0.195), "seal")
        for j in range(11):
            y = -2.583+0.336*j
            beam(s, (x-0.624, y, 1.998), (x+0.624, y, 1.998),
                 0.169, 0.119, "alloy", up=Vector((0, 0.414, 1)))
        for y, h in [(1.896, 4.408), (3.075, 3.841)]:
            stack(s, Vector((x, y, 0)), h)
        for sign in SIDES:
            y = sign*2.35
            # A double cheek around each spherical hip carries the weight
            # into the inner rails, while the upper link rotates outboard.
            axis = side*X
            hip = Vector((side*3.76, y, -0.35))
            sleeve(s, hip-axis*0.41, axis, 1.122, 1.41, "frame", 20)
            rim(s, hip+axis*0.182, axis, 1.137, 0.264, 0.397, "paint", 20)
            sleeve(s, hip+axis*0.274, axis, 0.932, 0.203, "seal", 20)
            for finger in SIDES:
                root = hip + Y*finger*0.871
                beam(s, root-axis*0.243-UP*0.32, root-axis*0.591+UP*1.934,
                     0.492, 0.546, "alloy", up=Y, taper=0.736)
            beam(s, hip-axis*0.161-UP*0.19, (side*1.013, sign*0.572, -1.121),
                 0.626, 0.726, "alloy")
        plate(s, (side*3.777, 0, 0.542), (0.234, 2.074, 1.577), "frame")
        plate(s, (side*3.913, 0, 0.514), (0.107, 1.853, 1.372), "stripe")
        for y in SIDES:
            for h in [-0.019, 1.059]:
                sleeve(s, (side*3.967, 0.747*y, h), X, 0.063, 0.108, "alloy", 6)
            plate(s, (side*3.978, y*0.554, 0.507), (0.107, 0.189, 1.166), "panel")
            sleeve(s, (side*4.029, y*0.554, 0.508), UP, 0.073, 0.417, "steel", 8)
        plate(s, (side*3.976, 0, 0.543), (0.053, 0.771, 0.837), "frame")
        for j in range(6):
            plate(s, (side*4.016, 0, 0.246+0.118*j), (0.058, 0.707, 0.053), "alloy")
        beam(s, (side*3.557, -3.726, 1.416), (side*3.557, 3.628, 1.416),
             0.486, 0.18, "panel")
        for sign in SIDES:
            y = sign*2.35
            for j in range(5):
                a = (j+1)*tau/12
                p = Vector((side*4.151, y+1.055*cos(a), -0.35+1.055*sin(a)))
                sleeve(s, p, X, 0.068, 0.096, "steel", 6)
        tube(s, [(x, -3.146, 1.741), (side*3.423, -2.91, 2.109),
                 (side*3.436, 1.338, 2.121), (x, 1.93, 1.982)], 0.109, "alloy", 10)
        for y in [-1.936, 0.511]:
            beam(s, (side*3.386, y, 1.677), (side*3.436, y, 2.163),
                 0.186, 0.163, "frame")
        tube(s, [(side*1.017, 0.381, 2.581), (side*1.48, 0.539, 2.798),
                 (side*1.905, 0.671, 2.658), (side*2.258, 1.331, 1.481)],
             0.137, "steel", 12)
        plate(s, (side*0.911, 3.278, 0.388), (2.36, 1.785, 1.658), "alloy", 0.24)
        for j in range(5):
            plate(s, (side*0.914, 4.127, -0.141+0.229*j), (1.131, 0.202, 0.086), "frame")
    # Recess the inspection lamps behind a lintel with a deep rubber gasket.
    plate(s, (0, -3.23, 0.644), (4.064, 2.913, 2.281), "paint", 0.29)
    beam(s, (-1.916, -3.817, 1.702), (1.916, -3.817, 1.702),
         1.996, 0.456, "stripe", up=Vector((0, -0.185, 1)))
    plate(s, (0, -4.644, 0.836), (3.247, 0.396, 1.099), "frame")
    plate(s, (-0.45, -4.843, 0.834), (1.941, 0.16, 0.846), "seal")
    for i in range(7):
        beam(s, (-1.364, -4.931, 0.506+i*0.109), (0.411, -4.931, 0.506+i*0.109),
             0.119, 0.044, "alloy", up=Vector((0, 0.538, 1)))
    plate(s, (0.979, -4.849, 0.847), (0.783, 0.144, 0.826), "glass")
    sleeve(s, (0.981, -4.929, 0.849), Y, 0.329, 0.193, "seal", 20)
    sleeve(s, (0.981, -5.012, 0.849), Y, 0.202, 0.073, "light", 20)
    for z in [0.736, 0.889, 1.042]:
        beam(s, (0.67, -5.034, z), (1.292, -5.034, z), 0.082, 0.029, "alloy")
    beam(s, (-1.473, -4.722, -0.259), (1.473, -4.722, -0.259),
         0.342, 0.379, "frame")
    for x in SIDES:
        beam(s, (x*1.814, -4.371, 1.651), (x*1.641, -4.516, -0.652),
             0.322, 0.63, "alloy", up=Y)
        tube(s, [(x*1.274, -4.612, -0.312), (x*1.274, -4.994, -0.312),
                 (x*0.901, -4.994, -0.312), (x*0.901, -4.612, -0.312)], 0.079, "steel", 10)
        beam(s, (x*1.439, -4.186, 1.89), (x*1.439, -2.989, 1.827),
             0.096, 0.206, "alloy")
    return weather(s)


def leg(lower=False):
    s = skin("shin" if lower else "thigh")
    if lower:
        sleeve(s, (0, 0, 0), X, 0.696, 1.125, "frame", 18)
        rim(s, (0, 0, 0), X, 0.721, 0.147, 0.849, "alloy", 20)
        # Narrow the lower section towards the ball. A pair of polished
        # return rods peeks out from the lower casting at the ankle.
        beam(s, (0, 0.273, -0.017), (0, 4.819, -0.108), 0.985, 0.832, "frame", taper=0.637)
        beam(s, (0, 0.613, 0.242), (0, 3.453, 0.189), 1.038, 0.85,
             "paint", taper=0.607, bevel=0.46)
        beam(s, (0, 0.524, 0.618), (0, 2.916, 0.469), 0.679, 0.152,
             "stripe", taper=0.62)
        for side in SIDES:
            top = Vector((side*0.476, 0.531, -0.123))
            shoe = Vector((side*0.287, 4.664, 0.019))
            rod = shoe-top
            tube(s, [top, shoe], 0.137, "steel", 12)
            sleeve(s, top.lerp(shoe, 0.341), rod, 0.197, 2.777, "alloy")
            sleeve(s, top.lerp(shoe, 0.644), rod, 0.225, 0.209, "seal")
            sleeve(s, top.lerp(shoe, 0.944), rod, 0.182, 0.444, "frame")
            for j in [0.936, 1.596, 2.221]:
                sleeve(s, (side*(0.515-j*0.045), j, 0.264), X,
                       0.072, 0.126, "panel", 6)
        for j in range(4):
            plate(s, (0, 0.901+j*0.278, 0.671-0.019*j), (0.473, 0.109, 0.065), "alloy")
        sleeve(s, Y*4.507, Y, 0.461, 0.584, "frame")
        rim(s, Y*4.485, Y, 0.511, 0.118, 0.183, "copper", 16)
        s.pod((0, 5, 0), (0.543, 0.549, 0.543), "steel", 10, 18)
    else:
        # The visible shoulder is one casting. Both rails terminate in the
        # clevis cheeks, with a common axle for the shin between them.
        s.pod((0, 0, 0), (0.927, 0.922, 0.921), "alloy", 12, 20)
        beam(s, (0, 0.252, 0), (0, 3.576, 0.051), 1.642, 1.151,
             "frame", bevel=0.34, taper=0.737)
        beam(s, (0, 0.041, 0.36), (0, 2.873, 0.304), 1.862, 1.068,
             "paint", bevel=0.513, taper=0.836)
        beam(s, (0, 0.587, 0.896), (0, 2.279, 0.787), 1.261, 0.121,
             "panel", bevel=0.29, taper=0.79)
        for j in range(4):
            plate(s, (0, 0.864+j*0.274, 0.932-0.016*j), (0.873, 0.127, 0.102), "frame")
        for side in SIDES:
            cheek = X*side*0.718
            beam(s, cheek+Y*1.591-UP*0.133, cheek+Y*4.961,
                 0.423, 0.951, "alloy", taper=0.732)
            tube(s, [(side*0.762, 0.486, -0.343), (side*0.965, 0.96, -0.369),
                     (side*0.923, 2.977, -0.413), (side*0.712, 4.279, -0.216)],
                 0.083, "copper", 8)
            sleeve(s, cheek+Y*5, X, 0.769, 0.356, "paint", 20)
            sleeve(s, cheek+Y*5+X*side*0.188, X, 0.554, 0.134, "frame", 16)
            sleeve(s, cheek+Y*5+X*side*0.257, X, 0.289, 0.091, "steel", 12)
            sleeve(s, cheek+Y*5+X*side*0.315, X, 0.143, 0.074, "seal", 10)
            for j in range(6):
                a = j*tau/6
                bolt = cheek + Vector((side*0.259, 5+0.423*cos(a), 0.423*sin(a)))
                sleeve(s, bolt, X, 0.057, 0.091, "steel", 6)
            plate(s, (side*0.909, 2.889, -0.119), (0.183, 0.236, 0.594), "panel")
        sleeve(s, Y*5, X, 0.326, 1.893, "alloy", 16)
    return weather(s)


def foot():
    s = skin("shoe")
    # A recessed spherical seat lets the broad sole follow the local slope.
    plate(s, (0, -0.008, 0.334), (2.307, 3.382, 0.483), "panel", 0.361)
    plate(s, (0, 0.011, 0.576), (2.163, 2.937, 0.252), "alloy", 0.351)
    sleeve(s, UP*0.684, UP, 0.895, 0.353, "paint", 20)
    rim(s, UP*0.882, UP, 0.787, 0.251, 0.294, "frame", 20)
    rim(s, UP*1.007, UP, 0.729, 0.225, 0.147, "seal", 20)
    for side in SIDES:
        sleeve(s, X*side*0.769+UP*0.861, X, 0.274, 0.253, "alloy", 16)
        sleeve(s, X*side*0.914+UP*0.861, X, 0.142, 0.1, "steel", 10)
        beam(s, (0, side*0.66, 0.743), (0, side*1.481, 0.353), 0.494, 0.413, "paint")
        for j in [-0.933, -0.39, 0.39, 0.933]:
            sleeve(s, (side*0.87, j, 0.691), UP, 0.081, 0.104, "frame", 6)
            plate(s, (side*1.123, j, 0.337), (0.118, 0.316, 0.179), "alloy")
    for i in range(7):
        w = 0.852 if i in (0, 6) else 1.094
        y = (i-3)*0.471
        for side in SIDES:
            beam(s, (side*0.026, y-0.059, 0.109), (side*w, y+0.06, 0.109),
                 0.311, 0.218, "rubber", bevel=0.262)
    return weather(s)


def hammer():
    s = skin("ram")
    turn(s, (0, 0, 0), UP, [(0, 1.331), (0.124, 1.492), (0.371, 1.492),
                            (0.553, 1.296), (0.748, 1.18), (0.929, 0.839),
                            (1.045, 0.682), (6.811, 0.661)], "steel", 28, smooth=False)
    rim(s, UP*0.248, UP, 1.539, 0.138, 0.246, "panel", 28)
    sleeve(s, UP*0.552, UP, 1.397, 0.233, "frame", 24)
    sleeve(s, UP*0.982, UP, 0.973, 0.241, "alloy", 24)
    sleeve(s, UP*1.31, UP, 0.751, 0.444, "seal", 24)
    sleeve(s, UP*6.554, UP, 0.743, 0.568, "frame", 24)
    for j in range(8):
        n = radial(j*tau/8)
        beam(s, n*1.32+UP*0.557, n*0.714+UP*1.079, 0.238, 0.219, "alloy", taper=0.733)
        sleeve(s, n*1.157+UP*0.637, UP, 0.118, 0.169, "steel", 8)
    return weather(s)


if __name__ == "__main__":
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Use a fresh Blender background process")
    material = flight_material()
    for item in (chassis(), leg(), leg(True), foot(), hammer()):
        bake(item, bpy.context.scene, material, OUTPUT, occlusion=True)
