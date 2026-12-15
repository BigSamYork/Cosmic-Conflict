"""Planetary structures and their three mechanically matching fracture bands.

All profiles use +Z up. The nominal cuts agree with DestructibleTower.JOINTS.
Their actual torn edges share one displacement field on both pieces.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import Skin
from ground_forms import NATURAL, UP, X, Y, beam, mark, plate, radial, rim, sleeve, sweep, tube, turn
from surface_geology import ICE, SAND, ashlar, serac
from surface_machines import LIVERY, SIDES

JOINTS = (-2.6, 1.55)


def footing(s):
    plate(s, (0, 0, -5.29), (3.2, 3.98, 0.61), "frame", 0.32)
    plate(s, (0, 0, -4.846), (3.13, 3.69, 0.594), "alloy", 0.26)
    plate(s, (0, 0, -4.532), (3.047, 3.633, 0.136), "frame", 0.26)
    for sign in SIDES:
        # End ventilation sits behind cast ribs. Small amber windows stay
        # below the exposed structure and read as maintenance markers.
        plate(s, (0, sign*1.828, -4.815), (1.677, 0.069, 0.353), "seal")
        for j in range(4):
            plate(s, (0, sign*1.865, -4.91+j*0.069), (1.548, 0.04, 0.031), "alloy")
        for x in SIDES:
            anchor = Vector((x*1.165, sign*1.467, -4.756))
            plate(s, anchor, (0.431, 0.449, 0.682), "steel", 0.31)
            sleeve(s, anchor + UP*0.361, UP, 0.093, 0.106, "seal", 6)
            plate(s, (x*1.045, sign*1.859, -4.815), (0.313, 0.086, 0.177), "frame")
            plate(s, (x*1.045, sign*1.91, -4.815), (0.239, 0.036, 0.081), "green")


def cryo(s):
    s.palette.update(ICE)
    s.palette.update(undercoat="343d43", panel="707d87")
    footing(s)
    # The ice is rooted inside a deep socket. Keep every subsidiary vein
    # embedded in the main mass, including above the upper shear.
    turn(s, (0, 0, 0), UP, [(-4.55, 1.434), (-4.265, 1.497), (-4.2, 1.462),
                           (-3.719, 1.375), (-3.436, 1.406), (-3.267, 1.363)],
         "undercoat", 20, smooth=False)
    sleeve(s, (0, 0, -3.754), UP, 1.446, 0.316, "panel", 24)
    rim(s, (0, 0, -3.294), UP, 1.449, 0.186, 0.128, "alloy", 24)
    start = len(s.vertices)
    serac(s, (-0.157, 0.036, -3.64), 1.083, 1.079, 8.39, (0.327, -0.182), 320,
          crest=0.536, taper=0.714)
    serac(s, (-0.585, 0.382, -3.713), 0.616, 0.655, 6.38, (-0.084, -0.205), 464,
          crest=0.638, taper=0.786)
    serac(s, (0.709, -0.226, -3.53), 0.557, 0.693, 4.519, (0.306, -0.06), 279,
          crest=0.797, taper=0.592)
    serac(s, (-0.616, -0.316, -3.26), 0.574, 0.65, 6.889, (-0.21, -0.124), 362,
          crest=0.959, taper=0.538)
    for j, (x, y, h, tilt) in enumerate(((0.32, 0.75, 3.19, 0.083), (-0.406, -0.67, 4.42, -0.453),
                                          (0.379, -0.481, 7.78, 0.096), (0.458, 0.544, 7.38, 0.053))):
        ashlar(s, (x, y, h*0.5-3.476), (0.631, 0.713, h), j+374, "steel" if j%2 else "paint",
               angle=1.247+j*0.44, wear=0.417, taper=0.538,
               shift=(tilt, -0.032), rake=(0.333, 0.18), cap="ceramic")
    mark(s, start, "ice")
    for j in range(6):
        n = radial(tau*j/6+pi/6)
        tangent = UP.cross(n)
        pivot = n*1.346 - UP*3.688
        beam(s, n*1.348-UP*4.423, pivot, 0.434, 0.372, "undercoat", up=n)
        sleeve(s, pivot, tangent, 0.18, 0.561, "panel", 12)
        for side in SIDES:
            sleeve(s, pivot+tangent*side*0.272, tangent, 0.084, 0.119, "seal", 8)
        lip = n*(1.235+0.074*sin(4.42*j)) - UP*(2.19+0.164*cos(3.32*j))
        beam(s, pivot, lip, 0.38, 0.258, "panel", up=n, taper=0.89)
        beam(s, lip+n*0.03, lip-n*0.651-UP*0.218, 0.333, 0.295, "undercoat", taper=0.75)
        sleeve(s, lip+n*0.092-UP*0.121, n, 0.09, 0.139, "alloy", 10)


def ignis(s):
    s.palette.update(paint="657984", stripe="899698", alloy="566268", frame="3a444a",
                     seal="252e32", copper="9a6340", light="ffac58")
    footing(s)
    turn(s, (0, 0, 0), UP, [(-4.54, 1.213), (-4.236, 1.304), (-3.86, 1.121),
                           (-3.585, 0.766), (2.731, 0.588), (3.68, 0.493)], "seal", 24)
    for sign in SIDES:
        tube(s, [(sign*0.581, 0, -4.086), (sign*0.786, 0, -3.36),
                 (sign*0.658, 0, 2.887), (sign*0.343, 0, 3.66)], 0.159, "copper", 12)
    # Girders transfer the transverse loads into flanged uprights at
    # every panel joint. Diagonals alternate instead of spiralling.
    def corner(j, z):
        k = (z+4.51)/8.243
        return Vector(((1 if j%4 in [0, 3] else -1)*(1.063-0.339*k),
                       (1 if j%4 < 2 else -1)*(1.257-0.438*k), z))
    stations = (-4.488, -3.384, -1.677, 0.174, 2.17, 3.68)
    for j in range(4):
        a, b = corner(j, stations[0]), corner(j, stations[-1])
        beam(s, a, b, 0.266, 0.27, "paint")
        for i, z in enumerate(stations):
            p, q = corner(j, z), corner(j+1, z)
            beam(s, p, q, 0.183, 0.201, "steel")
            plate(s, p, (0.346, 0.353, 0.338), "alloy", 0.19)
            if i+1 < len(stations):
                order = (0, 1) if (i+j)%2 else (1, 0)
                beam(s, corner(j+order[0], z), corner(j+order[1], stations[i+1]),
                     0.127, 0.13, "paint", bevel=0.32)
    for i, z in enumerate(stations[1:-1]):
        r = 0.911-i*0.051
        sleeve(s, UP*z, UP, r, 0.353, "frame", 20)
        for side in SIDES:
            sleeve(s, UP*(z+side*0.143), UP, r+0.035, 0.073, "alloy", 20)
            beam(s, Y*side*(r-0.15)+UP*z, Y*side*(r+0.281)+UP*z, 0.327, 0.154, "steel")
    plate(s, (0, 0, 3.719), (2.013, 2.25, 0.373), "frame", 0.24)
    plate(s, (0, 0, 3.91), (2.012, 2.23, 0.082), "stripe", 0.24)
    for side in SIDES:
        center = X*side*0.479
        turn(s, center, UP, [(3.816, 0.404), (4.137, 0.419), (4.284, 0.291),
                             (4.804, 0.301), (4.852, 0.246), (4.223, 0.227),
                             (3.816, 0.219), (3.816, 0.404)],
             "alloy", 20, caps=False)
        sleeve(s, center+UP*4.224, UP, 0.259, 0.042, "rubber", 20)
        rim(s, center+UP*4.319, UP, 0.33, 0.073, 0.118, "copper", 20)
        rim(s, center+UP*4.793, UP, 0.348, 0.101, 0.103, "seal", 20)
        for j in range(3):
            post = center + radial(j*tau/3)*0.308
            beam(s, post+UP*4.773, post+UP*5.013, 0.069, 0.059, "frame")
        sleeve(s, center+UP*5.003, UP, 0.423, 0.099, "steel", 20)
        sleeve(s, center+UP*5.075, UP, 0.092, 0.092, "light", 12)
    # One service ladder hangs from the landings along the back face.
    for side in SIDES:
        beam(s, (side*0.271, 1.327, -4.457), (side*0.271, 0.912, 3.715),
             0.071, 0.057, "alloy")
    for j in range(23):
        p = Vector((0, 1.327-0.415*(j+0.5)/23, -4.457+8.172*(j+0.5)/23))
        beam(s, p-X*0.274, p+X*0.274, 0.059, 0.045, "steel")


def kharon(s):
    s.palette.update(SAND)
    s.palette.update(undercoat="443f37", panel="557675", light="aec9b5", copper="986740")
    start = len(s.vertices)
    ashlar(s, (0, 0, -5.172), (3.101, 3.83, 0.86), 21, "alloy", wear=0.143)
    ashlar(s, (0, 0, -4.476), (2.91, 3.511, 0.766), 367, "paint", taper=0.93)
    ashlar(s, (0, 0, -4.104), (3.081, 3.723, 0.322), 58, "stripe", wear=0.118)
    # An eroded spine ties the alternating courses across the broken bands.
    ashlar(s, (0, 0, -0.128), (1.973, 1.934, 7.883), 409, "frame", wear=0.219, taper=0.644)
    courses = (-3.978, -3.283, -2.097, -1.388, -0.652, 0.38, 1.037, 2.107, 2.829, 3.566)
    for j, (z, top) in enumerate(zip(courses, courses[1:])):
        width = 2.557-0.108*j
        depth = 2.975-0.133*j
        for side in SIDES:
            split = j%2 == 0
            x = side*0.243*width if split else 0
            y = 0 if split else side*0.243*depth
            size = (width*(0.51 if split else 1), depth*(1 if split else 0.51),
                    top-z+0.066)
            ashlar(s, (x, y, (z+top)*0.5), size, 273+j*19+side,
                   ("paint", "steel", "stripe", "paint", "alloy")[j%5],
                   wear=0.195, taper=0.964, rake=(0.015, -0.023))
    ashlar(s, (0, 0, 3.521), (1.949, 2.171, 0.398), 221, "stripe", wear=0.147)
    ashlar(s, (0, 0, 3.912), (1.747, 1.955, 0.532), 322, "paint", taper=0.779)
    ashlar(s, (0, 0, 4.321), (1.532, 1.779, 0.457), 132, "alloy", wear=0.136)
    ashlar(s, (0, 0, 4.773), (1.43, 1.679, 0.626), 364, "stripe", taper=0.279,
           rake=(0.104, 0.083), cap="ceramic")
    mark(s, start, "sandstone")
    for side in SIDES:
        # A split inlay runs up from the socket into the upper lintel.
        def trace(z):
            return Vector((0, side*(1.424-0.079*(z+4)), z))
        for j, (a, b) in enumerate(zip(courses, courses[1:])):
            start = len(s.vertices)
            for sign in SIDES:
                center = trace((a+b)*0.5) + X*sign*0.324
                ashlar(s, center, (0.295, 0.509, b-a+0.023), 233+j*19+side*sign,
                       "paint" if j%3 else "steel", shift=(0, -0.078*side*(b-a)),
                       wear=0.154)
            mark(s, start, "sandstone")
            beam(s, trace(a)-UP*0.026, trace(b)+UP*0.026, 0.365, 0.337,
                 "undercoat", up=Y)
            beam(s, trace(a)+Y*side*0.161, trace(b)+Y*side*0.161,
                 0.197, 0.052, "panel", up=Y)
            beam(s, trace(a)+Y*side*0.185, trace(b)+Y*side*0.185,
                 0.052, 0.027, "light", up=Y)
        plate(s, (0, side*1.751, -4.39), (0.483, 0.437, 0.644), "undercoat")
        plate(s, (0, side*1.976, -4.42), (0.219, 0.032, 0.198), "copper")
        plate(s, (0, side*1.98, -4.361), (0.18, 0.042, 0.071), "green")
        plate(s, (0, side*1.068, 3.513), (0.603, 0.331, 0.338), "undercoat")
        sleeve(s, (0, side*1.242, 3.517), Y, 0.111, 0.082, "copper", 12)


def thalassa(s):
    s.palette.update(paint="4f8688", stripe="c6bba3", copper="90764e", light="8ecfc8",
                     glass="304d57", alloy="4d686d")
    footing(s)
    turn(s, (0, 0, 0), UP, [(-4.527, 1.414), (-4.166, 1.493), (-3.874, 1.412),
                           (-3.343, 1.247), (-2.034, 1.154), (2.685, 0.768),
                           (3.349, 1.015)], "paint", 32)
    for z, r, h, finish in ((-4.083, 1.52, 0.187, "alloy"), (-3.379, 1.364, 0.196, "stripe"),
                             (-1.79, 1.201, 0.119, "alloy"), (0.55, 0.986, 0.119, "alloy"),
                             (2.572, 0.872, 0.136, "alloy")):
        rim(s, UP*z, UP, r, 0.162, h, finish, 32)
    # Straight galvanised spars land against the rim of the upper basket.
    for j in range(8):
        n = radial((j+0.5)*tau/8)
        stations = ((-4.421, 1.389), (-3.37, 1.29), (2.41, 0.805), (3.181, 1.219))
        for (z, r), (zz, rr) in zip(stations, stations[1:]):
            beam(s, n*r+UP*(z-0.043), n*rr+UP*(zz+0.048), 0.147, 0.198,
                 "steel", up=n, taper=0.83)
        sleeve(s, n*1.244 + UP*3.188, UP, 0.123, 0.276, "alloy", 10)
    # Two shielded openings and the ribs of a real cap give the lamp depth.
    sleeve(s, UP*3.213, UP, 1.416, 0.267, "frame", 32)
    rim(s, UP*3.271, UP, 1.445, 0.116, 0.079, "stripe", 32)
    sleeve(s, UP*3.442, UP, 1.072, 0.265, "paint", 28)
    sleeve(s, UP*3.863, UP, 0.742, 0.735, "glass", 28)
    for side in SIDES:
        for sign in SIDES:
            x = 0.751*sign
            beam(s, (x, side*0.573, 3.459), (x*0.933, side*0.565, 4.311),
                 0.142, 0.176, "alloy")
        end = Vector((0, side*0.707, 3.884))
        turn(s, end, Y*side, [(-0.244, 0.268), (0, 0.318), (0.289, 0.291)],
             "frame", 20)
        rim(s, end+Y*side*0.26, Y, 0.303, 0.061, 0.134, "copper", 20)
        turn(s, end, Y*side, [(0.277, 0.232), (0.31, 0.219), (0.368, 0.137), (0.387, 0.048)],
             "light", 20)
        for dz in [-0.094, 0.094]:
            tube(s, [end + Vector((x, y*side, dz)) for x, y in
                     [(-0.254, 0.244), (-0.184, 0.361), (0, 0.393),
                      (0.184, 0.361), (0.254, 0.244)]], 0.021, "frame", 6)
        plate(s, (0, side*0.851, 4.184), (0.846, 0.751, 0.087), "seal")
    sleeve(s, UP*4.315, UP, 1.189, 0.187, "frame", 32)
    turn(s, (0, 0, 0), UP, [(4.373, 1.169), (4.453, 1.262), (4.532, 1.213),
                           (4.647, 0.773), (4.706, 0.37)], "paint", 32, smooth=False)
    sleeve(s, UP*4.743, UP, 0.373, 0.168, "steel", 20)
    sleeve(s, UP*4.868, UP, 0.223, 0.119, "frame", 16)
    plate(s, (-1.111, 0, -1.717), (0.426, 0.787, 1.067), "frame")
    plate(s, (-1.332, 0, -1.717), (0.087, 0.684, 0.954), "alloy")
    for y in SIDES:
        tube(s, [(-1.177, y*0.206, -1.284), (-1.147, y*0.206, -0.956),
                 (-0.906, y*0.206, 2.051), (-1.173, y*0.206, 3.167)], 0.048, "copper", 8)


def vespera(s):
    s.palette.update(paint="635e76", stripe="80768e", copper="96796d", light="cc84ad",
                     glass="343346", frame="343645", alloy="4a4c5d")
    footing(s)
    towers = [(-0.674, -0.501, 4.376), (0.687, -0.361, 3.592), (0, 0.646, 4.928)]
    plate(s, (0, 0, -4.262), (2.865, 3.166, 0.641), "frame", 0.389)
    plate(s, (0, 0, -3.915), (2.787, 3.067, 0.155), "stripe", 0.428)
    for i, (x, y, top) in enumerate(towers):
        # Deep spandrels and recessed risers connect three independent,
        # differently stepped service shafts without a common ornamental cap.
        p = Vector((x, y, 0))
        n = Y if i == 2 else -Y
        plate(s, p+UP*((top-4.474)*0.5), (1.071, 1.188, top+3.689), "paint", 0.232)
        plate(s, p+UP*(top-0.636), (0.967, 1.018, 0.853), "alloy", 0.224)
        plate(s, p+UP*(top-0.154), (0.991, 1.041, 0.182), "stripe", 0.223)
        plate(s, p+UP*(top-0.039), (0.674, 0.69, 0.108), "frame", 0.28)
        for sign in SIDES:
            corner = p+X*(sign*0.484)+n*0.472
            beam(s, corner-UP*3.912, corner+UP*(top-0.164), 0.149, 0.164, "frame")
            plate(s, corner+UP*(top-0.118), (0.139, 0.149, 0.123), "light")
        beam(s, p+n*0.596-UP*3.873, p+n*0.596+UP*(top-0.43),
             0.49, 0.104, "glass")
        for sign in SIDES:
            edge = p+n*0.654+X*sign*0.15
            beam(s, edge-UP*3.683, edge+UP*(top-0.479), 0.042, 0.033, "light")
        for j in range(4):
            plate(s, p+n*0.519+UP*(top-0.681+0.085*j), (0.837, 0.191, 0.039), "steel")
        for z in (-3.196, -1.883, -0.023, 0.869, 2.246):
            plate(s, p+n*0.633+UP*z, (1.012, 0.139, 0.071), "alloy")
    for z in (-3.323, -1.212, 0.521, 2.56):
        plate(s, UP*z, (2.664, 2.507, 0.236), "frame", 0.282)
        plate(s, UP*(z+0.125), (2.691, 2.519, 0.08), "steel", 0.261)
        for sign in SIDES:
            beam(s, (0, 0.652, z-0.704), (sign*1.086, 0.741, z-0.082),
                 0.126, 0.137, "alloy")
            plate(s, (sign*0.919, 0.492, z+0.317), (0.526, 0.786, 0.376), "alloy")
            for j in range(4):
                plate(s, (sign*1.17, 0.492, z+0.211+0.073*j), (0.066, 0.596, 0.037), "frame")
    for sign in SIDES:
        beam(s, (sign*1.149, -0.266, -3.982), (sign*1.149, -0.266, 3.122),
             0.173, 0.493, "alloy")
        for j in SIDES:
            p = Vector((sign*1.237, -0.266+j*0.112, 0))
            beam(s, p-UP*3.975, p+UP*3.13, 0.057, 0.062, "frame")
    # Rearward faces share the same spine as the staggered front risers.
    beam(s, (0, 0.144, -4.145), (0, 0.144, 3.112), 1.014, 0.844, "frame")


def xylo(s):
    s.palette.update(paint="67533b", stripe="9a6e44", steel="5e6539", frame="45342b",
                     seal="462d27", copper="af874c", ceramic="d3b678", glass="582e29",
                     lining="a16442", membrane="dbb06a")
    start = len(s.vertices)
    stations = [(-5.794, 0.04, 1.246), (-5.336, 0, 1.162), (-4.845, -0.062, 1.007),
                (-4.184, -0.137, 0.924), (-3.165, -0.194, 0.827),
                (-2.061, -0.145, 0.764), (-1.074, -0.037, 0.796),
                (0.042, 0.143, 0.689), (1.098, 0.241, 0.749), (1.908, 0.272, 0.754),
                (2.494, 0.205, 0.868), (3.131, 0.162, 0.968), (3.983, 0.114, 0.504)]
    stalk = []
    for z, x, r in stations:
        row = []
        for i in range(56):
            a = tau*i/56
            w = r*(1 + 0.165*cos(a*7+sin(a*3)*0.637) + 0.038*sin(17*a+0.274*z))
            n = radial(a+0.072*z)
            row.append(Vector((x+n.x*w, n.y*w*1.172, z)))
        stalk.append(row)
    first = len(s.faces)
    s.rows(stalk, "paint")
    for i in range(first, len(s.faces)-2):
        ridge = cos((i-first)*tau/8)
        s.finishes[i] = "stripe" if ridge > 0.9 else "frame" if ridge < -0.83 else "paint"
    mark(s, start, "bark")
    for j in range(7):
        a = tau*j/7-0.396
        n = radial(a)
        start = len(s.vertices)
        rows = []
        for z, r, w in [(-5.794, 1.248, 0.404), (-5.367, 1.091, 0.369),
                         (-4.703, 0.833, 0.238), (-3.965, 0.675, 0.173)]:
            u = radial(a+0.063*(z+5))
            rows.append([u*(r+w*cos(i*tau/10)) + UP.cross(n)*w*0.73*sin(i*tau/10)
                         + Vector((-0.041*(z+5.8), 0, z)) for i in range(10)])
        s.rows(rows, "paint")
        mark(s, start, "bark")
    start = len(s.vertices)
    # Elliptical, slightly drooping seed body, enclosed by overlapping
    # keeled sepals. A leak of filtered amber light catches the thin folds.
    rows = []
    for z, x, r in [(2.381, 0.22, 0.612), (3.224, 0.126, 0.988), (4.13, 0.139, 0.79),
                    (4.704, 0.257, 0.512), (5.016, 0.449, 0.256), (5.15, 0.613, 0.08)]:
        rows.append([Vector((x, 0, z))+radial(a+0.117*z)*r*(1.0+0.094*cos(7*a))
                     for a in [tau*k/42 for k in range(42)]])
    s.rows(rows, "membrane")
    mark(s, start, "membrane")
    for j in range(7):
        a = tau*j/7+0.044
        rows = []
        tip = 4.479 + 0.413*sin(j*2.477)
        for z, r, w, h, x in [(1.136, 0.605, 0.178, 0.181, 0.246),
                               (2.066, 0.763, 0.306, 0.207, 0.24),
                               (2.913, 0.951, 0.547, 0.184, 0.172),
                               (3.606, 1.037, 0.516, 0.152, 0.137),
                               ((tip+3.606)*0.5, 1.034, 0.346, 0.103, 0.158),
                               (tip, 0.911+0.178*sin(j*1.224), 0.033, 0.025, 0.201)]:
            n = radial(a+0.19*(z-1.136))
            t = UP.cross(n)
            section = [(1, 0), (0.33, 0.514), (-0.51, 1), (-0.959, 0.659),
                       (-1.2, 0), (-0.777, -0.642), (-0.564, -1), (0.227, -0.418)]
            rows.append([Vector((x, 0, z))+n*(r+h*rr)+t*w*tt for rr, tt in section])
        start = len(s.vertices)
        s.rows(rows, "steel" if j%3 else "stripe")
        mark(s, start, "leaf")
        start = len(s.vertices)
        sweep(s, [row[0] for row in rows], [0.032, 0.06, 0.064, 0.049, 0.031, 0.009],
              "copper", 7)
        mark(s, start, "stipe")


def tower(sector):
    s = Skin("tower_" + sector, LIVERY[sector])
    s.palette["green"] = "d69862"
    builders = dict(cryo=cryo, ignis=ignis, kharon=kharon, thalassa=thalassa,
                    vespera=vespera, xylo=xylo)
    builders[sector](s)
    return s


def torn_vertex(p):
    """Warp both parts at once. The offset dies out before the next station."""
    x, y, z = p
    joint = min(JOINTS, key=lambda level: abs(level-z))
    influence = max(0.0, 1.0 - abs(joint-z)*1.4)
    lip = (0.146*sin(3.162*x-2.758*y+joint) + 0.078*sin(8.37*x+6.047*y)
           + 0.045*sin(19.45*y+11.76*x))
    return Vector((x + 0.049*influence*sin(3.29*x+1.911*y),
                   y + 0.057*influence*cos(4.748*x-6.19*y), z + influence*lip))


def closure(s, ring, up):
    """Give each torn volume a section, from a metal pipe to the wet pith."""
    center = sum((s.vertices[i] for i in ring), Vector())/len(ring)
    radius = max((s.vertices[i]-center).length for i in ring)
    material = s.pose_coordinates.get(ring[0])
    inward = UP*(-1 if up else 1)
    depth = min(0.36, radius*0.48)
    if material in (NATURAL["sandstone"], NATURAL["ice"]):
        profile = [(0.886, 0.108, "stripe"), (0.426, 0.183, "ceramic")]
        core = "ceramic"
    elif material is not None:
        profile = [(0.814, 0.119, "ceramic"), (0.571, 0.41, "lining")]
        core = "glass"
    else:
        profile = [(0.812, 0.069, "steel"), (0.768, 0.888, "seal")]
        core = "rubber"
    previous = ring
    for width, offset, finish in profile:
        current = []
        for i in ring:
            v = s.vertices[i]
            jitter = 1.0 + 0.31*sin(v.x*12.92 + v.y*19.63)
            current.append(len(s.vertices))
            s.vertices.append(center.lerp(v, width) + inward*(offset*jitter*depth))
            if material is not None:
                s.pose_coordinates[current[-1]] = material
        for j in range(len(previous)):
            s.face((previous[j-1], previous[j], current[j], current[j-1]), finish, False)
        previous = current
    hub = len(s.vertices)
    s.vertices.append(center + inward*depth*(0.282 if core == "ceramic" else 0.944))
    if material is not None:
        s.pose_coordinates[hub] = material
    for j in range(len(previous)):
        s.face((previous[j-1], previous[j], hub), core, False)


def wreck(sector, band):
    """Clip closed source sections, retaining the material of every edge.

    Every edge is addressed by its original vertex pair and a cut index.
    Adjacent wrecks therefore meet at exactly the same deformed coordinates.
    The opposite half-edges trace the winding of every open contour.
    """
    source = tower(sector)
    s = Skin(f"wreck_{sector}_{band}", LIVERY[sector])
    s.palette = source.palette.copy()
    s.pose_coordinates = {}
    src = [Vector(v) for v in source.vertices]
    tags = getattr(source, "pose_coordinates", {})
    if sector == "xylo":
        s.palette["membrane"] = "796745"
    low = JOINTS[band-1] if band else -100
    high = JOINTS[band] if band < 2 else 100
    cuts = {low: {}, high: {}}
    ids = {}

    def point(a, b=None, level=None):
        if b is not None and a > b:
            a, b = b, a
        key = a, b, level
        if key not in ids:
            v = src[a]
            if b is not None:
                v = v.lerp(src[b], (level-v.z)/(src[b].z-v.z))
            ids[key] = len(s.vertices)
            s.vertices.append(torn_vertex(v))
            if a in tags:
                s.pose_coordinates[ids[key]] = tags[a]
        return ids[key]

    for face, finish, smooth in zip(source.faces, source.finishes, source.smooth):
        loop = []
        for a, b in zip(face, face[1:]+face[:1]):
            za, zb = src[a].z, src[b].z
            if low < za < high:
                loop.append((point(a), None))
            for z in ((low, high) if za < zb else (high, low)):
                if min(za, zb) < z < max(za, zb):
                    loop.append((point(a, b, z), z))
        if not loop:
            continue
        if finish in ("green", "light"):
            finish = "seal"
        s.face([i for i, _ in loop], finish, smooth)
        for (i, zi), (j, zj) in zip(loop, loop[1:]+loop[:1]):
            if zi is not None and zi == zj:
                cuts[zi][j] = i
    for z, links in cuts.items():
        while links:
            start = next(iter(links))
            ring = [start]
            while (neighbor := links.pop(ring[-1])) != start:
                ring.append(neighbor)
            closure(s, ring, z == high)
    return s
