"""Ground pursuit bodies and their independently posed drive assemblies.

Blender +Z is up. The pilot approaches from -Y. Module origins remain
those of BossEncounter. The contact hardware stays on the chassis when an
external module comes away. See the corresponding course and rig tests.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import SIDES, Skin
from ground_forms import UP, X, Y, arc, beam, plate, radial, rim, sleeve, track, tube, turn
from surface_machines import bogie

CAROUSEL_HEIGHTS = (5.6, 9.3, 22.97)
SOLE = -10.62


def socket(s, at):
    """Raised docking ring with a recessed bed, facing the approaching pilot."""
    p = Vector(at)
    turn(s, p, -Y, [(-6.344, 3.421), (-5.622, 4.157), (-3.965, 4.361),
                    (-3.536, 4.119), (-3.212, 3.946)], "frame", 28, smooth=False)
    rim(s, p+Y*3.429, Y, 4.301, 0.891, 0.854, "steel", 28)
    rim(s, p+Y*2.941, Y, 4.054, 0.661, 0.496, "seal", 28)
    for j in range(8):
        a = (j+0.5)*tau/8
        n = Vector((cos(a), 0, sin(a)))
        beam(s, p+n*4.083+Y*4.669, p+n*3.866+Y*1.733,
             0.634, 0.583, "alloy", up=n, taper=0.87)
        sleeve(s, p+n*3.878+Y*1.738, Y, 0.146, 0.223, "frame", 8)


def turntable(s, p):
    """The permanent lower race stops below the removable swivel."""
    turn(s, p, UP, [(-3.391, 2.271), (-2.612, 3.078), (-1.283, 3.489),
                    (-0.771, 3.783), (-0.461, 3.687), (-0.327, 3.467)],
         "paint", 24, smooth=False)
    rim(s, p-UP*0.778, UP, 3.892, 0.447, 0.319, "alloy", 24)
    rim(s, p-UP*1.574, UP, 3.532, 0.396, 0.275, "seal", 24)
    for j in range(6):
        n = radial(j*tau/6)
        beam(s, p+n*2.558-UP*2.766, p+n*3.615-UP*0.911,
             0.421, 0.413, "frame", up=n)
        sleeve(s, p+n*3.514-UP*0.975, n, 0.198, 0.461, "steel", 8)


def shoulder(s, root, p, *, width, depth, finish="paint"):
    """A closed primary spar with a lower tie and routed service lines."""
    root, p = Vector(root), Vector(p)
    end = p-UP*2.312
    across = UP.cross(end-root).normalized()
    span = end-root
    beam(s, root, end, width, depth, "frame", bevel=0.43, taper=0.802)
    beam(s, root+UP*depth*0.33, end+UP*depth*0.21,
         width*1.039, depth*0.613, finish, bevel=0.31, taper=0.772)
    beam(s, root-UP*depth*0.834, end-UP*0.61, width*0.539, depth*0.458,
         "alloy", bevel=0.37)
    normal = span.normalized().cross(across)
    a = root+UP*depth*0.33+normal*depth*0.303
    b = end+UP*depth*0.21+normal*depth*0.233
    beam(s, a.lerp(b, 0.076), a.lerp(b, 0.893), width*0.619,
         0.237, "frame", taper=0.851)
    for start, stop in [(0.096, 0.314), (0.332, 0.628), (0.648, 0.873)]:
        beam(s, a.lerp(b, start)+normal*0.128, a.lerp(b, stop)+normal*0.128,
             (0.536-0.079*start)*width, 0.151, "alloy", taper=0.934)
    for j in range(4):
        q = a.lerp(b, 0.392+j*0.055) + normal*0.195
        beam(s, q-across*width*0.171, q+across*width*0.171, 0.253, 0.109, "steel", up=normal)
    for side in SIDES:
        a = root+across*side*width*0.449-UP*depth*0.152
        b = end+across*side*width*0.371-UP*depth*0.19
        tube(s, [a, a.lerp(b, 0.215)+across*side*0.317,
                 a.lerp(b, 0.729)+across*side*0.317, b], 0.211, "steel", 8)
        for fraction in (0.192, 0.734):
            q = a.lerp(b, fraction)
            sleeve(s, q+across*side*0.155, span, 0.413, 0.514, "alloy", 10)
    turntable(s, p)


def arms(s, front, outer, widths=(5.737, 7.454)):
    for side in SIDES:
        mirror = Vector((side, 1, 1))
        shoulder(s, Vector(front)*mirror, (side*19, -14, 10), width=widths[0], depth=3.45)
        shoulder(s, Vector(outer)*mirror, (side*30, 4, 8), width=widths[1], depth=4.196)


def finish_link(s, start, link):
    """Give every vertex of a moving rigid link the same exact UV.y tag.

    BossFooting partitions these after import, leaving the original GLB a
    single shaded assembly for previews and the Blender gallery.
    """
    if not hasattr(s, "pose_coordinates"):
        s.pose_coordinates = {}
    for i in range(start, len(s.vertices)):
        s.pose_coordinates[i] = 0.5 + link / 8.0


def suspension(s, carriage):
    for link, side in enumerate(SIDES, 1):
        start = len(s.vertices)
        carriage(s, side)
        finish_link(s, start, link)


def bogie_set(s, side):
    x = side*8.42
    start = len(s.vertices)
    track(s, x, SOLE, 29.75, 4.24, 5.27, stations=19, teeth=8, finish="alloy")
    for i in range(start, len(s.vertices)):
        s.vertices[i] = Vector(s.vertices[i])+Y*2.71
    beam(s, (x, -10.831, -7.041), (x, 15.949, -7.041), 4.886, 4.603, "frame")
    for j in range(8):
        y = 2.71+(j-3.5)*3.524
        center = Vector((x, y, SOLE+2.111))
        bogie(s, center, 1.657, 5.267, side, "alloy")
        beam(s, center+X*side*2.462, center+X*side*2.157+Y*1.347+UP*2.374,
             0.543, 0.623, "steel")
    for i in range(6):
        point = Vector((x+side*2.47, -8.264+i*4.4, -6.903))
        plate(s, point, (0.674, 4.217, 1.711), "stripe" if i == 1 else "paint", 0.24)
        for j in SIDES:
            sleeve(s, point+X*side*0.358+Y*j*1.513, X, 0.121, 0.153, "frame", 6)


def bore():
    s = Skin("glacier_bore", "cryo")
    s.palette.update(paint="a3b3ba", stripe="486782", steel="81939c", copper="a4734c",
                     frame="384652", alloy="566b78", glass="233946", ceramic="ccd4d2")
    plate(s, (0, 3.326, -2.671), (25.246, 27.118, 6.416), "frame", 0.373)
    plate(s, (0, 4.611, 0.592), (28.377, 27.663, 5.389), "paint", 0.242)
    plate(s, (0, 7.271, 3.043), (20.376, 19.378, 4.137), "alloy", 0.214)
    plate(s, (0, 18.297, 0.229), (16.213, 0.714, 3.181), "frame", 0.17)
    plate(s, (0, 10.144, 7.207), (8.731, 5.258, 4.461), "frame", 0.41)
    plate(s, (0, 10.681, 9.312), (8.918, 4.781, 0.497), "paint", 0.363)
    for side in SIDES:
        x = side*14
        socket(s, (x, -14, -2))
        plate(s, (x, 1.415, -1.342), (6.616, 23.346, 6.591), "stripe", 0.53)
        plate(s, (x, 3.633, 1.822), (6.746, 18.647, 1.425), "alloy", 0.433)
        beam(s, (side*8.42, -8.446, -5.514), (side*8.42, 14.486, -5.514),
             4.353, 2.187, "alloy")
        for j in range(6):
            y = -5.465+j*3.323
            plate(s, (side*17.215, y, -1.719), (0.618, 3.006, 4.474),
                  "steel" if j%4 == 0 else "paint", 0.23)
            plate(s, (side*17.547, y, -1.493), (0.141, 2.357, 1.744), "frame")
            for k in range(4):
                plate(s, (side*17.641, y, -2.127+k*0.422), (0.194, 2.124, 0.214), "alloy")
        stand = X*(8*side)
        plate(s, stand+UP*4.97, (4.829, 6.444, 4.143), "stripe", 0.34)
        sleeve(s, stand+UP*7.061, UP, 2.673, 0.487, "alloy", 20)
        plate(s, (side*4.064, 18.638, 0.339), (7.377, 0.319, 2.418), "seal")
        for j in range(5):
            plate(s, (side*4.064, 18.886, -0.651+j*0.459), (6.861, 0.228, 0.192), "steel")
        plate(s, (side*2.054, 12.737, 8.156), (3.417, 0.337, 1.397), "glass")
        beam(s, (side*3.435, 12.668, 6.571), (side*7.883, 14.328, 3.529), 1.77, 1.739, "paint")
        plate(s, (side*4.414, 4.814, 8.578), (1.297, 5.296, 3.589), "frame")
        for j in range(3):
            plate(s, (side*5.071, 3.236+j*1.613, 8.794), (0.251, 1.411, 2.469), "glass")
        tube(s, [(side*6.991, 2.364, 4.724), (side*6.991, 8.557, 6.218),
                 (side*6.991, 12.37, 6.218), (side*5.313, 12.37, 4.627)], 0.272, "steel", 10)
        plate(s, (side*6.377, -9.891, -2.472), (3.254, 0.763, 4.146), "alloy")
        plate(s, (side*6.377, -10.281, -2.271), (2.451, 0.187, 2.916), "seal")
        for j in range(5):
            plate(s, (side*6.377, -10.424, -3.34+j*0.516), (2.278, 0.136, 0.207), "steel")
        for j in range(3):
            p = Vector((side*11.276, 5.371+3.825*j, 0))
            sleeve(s, p+UP*4.497, UP, 1.384, 4.306, "frame", 16)
            rim(s, p+UP*5.913, UP, 1.512, 0.241, 0.849, "alloy", 16)
            sleeve(s, p+UP*6.669, UP, 1.476, 0.276, "paint", 16)
            rim(s, p+UP*6.858, UP, 1.274, 0.243, 0.257, "steel", 16)
            sleeve(s, p+UP*6.812, UP, 1.093, 0.073, "seal", 16)
            for slot in [-0.621, -0.213, 0.213, 0.621]:
                beam(s, p+Vector((slot,-1.044,6.915)), p+Vector((slot,1.044,6.915)),
                     0.159, 0.193, "alloy")
        tube(s, [(side*13.86, -8.757, 0.116), (side*13.86, -7.771, 3.766),
                 (side*13.86, 12.869, 3.766), (side*11.671, 13.007, 5.116)],
             0.334, "copper", 12)
        for y in (-4.387, 4.566, 11.52):
            sleeve(s, (side*13.86, y, 3.766), Y, 0.479, 0.689, "steel", 10)
            plate(s, (side*13.86, y, 2.934), (1.221, 0.993, 1.558), "alloy")
    socket(s, (0, -14, 0))
    # Through-bearing with room behind the helical flights at maximum
    # retraction. The long spindle is still nested at full extension.
    motor = Vector((0, 0, 8))
    plate(s, motor+Y*4.433, (10.311, 9.423, 7.491), "paint", 0.36)
    plate(s, motor+Y*4.821+UP*3.639, (9.653, 7.437, 0.591), "stripe", 0.29)
    plate(s, motor+Y*5.544+UP*3.993, (7.031, 4.313, 0.337), "frame")
    for j in range(8):
        plate(s, motor+Y*(3.791+0.499*j)+UP*4.173, (6.367, 0.223, 0.127), "alloy")
    turn(s, motor, Y, [(-9.527, 3.403), (-9.165, 3.762), (-7.264, 3.736),
                       (-6.485, 3.169), (0.181, 3.469), (0.181, 1.699),
                       (-9.527, 1.699), (-9.527, 3.403)], "frame", 32, caps=False)
    for y, r, h in [(-9.381, 3.755, 0.481), (-7.261, 3.795, 0.356), (-3.516, 3.598, 0.879)]:
        rim(s, motor+Y*y, Y, r, 0.437, h, "steel", 32)
    for side in SIDES:
        beam(s, (side*7.974, -5.631, 1.26), (side*2.692, -7.582, 8.15),
             2.633, 2.679, "stripe", taper=0.761)
        beam(s, (side*5.257, -8.346, 0.418), (side*2.721, -7.426, 7.052),
             1.731, 1.648, "alloy", taper=0.77)
        sleeve(s, (side*3.491, -7.611, 8.018), X, 1.176, 1.698, "paint", 20)
    arms(s, (12.814, -4.315, 2.272), (13.978, 4.527, 1.787))
    suspension(s, bogie_set)
    return s


def auger():
    s = Skin("ice_auger", "cryo")
    s.palette.update(paint="8b9ca6", stripe="4e657a", steel="98a2a3", ceramic="adb9bf",
                     alloy="657680", copper="8b6650")
    # The common axis is Blender -Y, Godot +Z. A long cylindrical journal
    # runs in the motor behind the two continuous flights.
    turn(s, (0, 0, 0), -Y, [(-10.544, 1.668), (-10.207, 1.753), (-1.394, 1.753),
                            (-0.743, 2.398), (0.191, 2.413), (8.719, 1.149),
                            (11.797, 0.312), (12.149, 0.09)], "frame", 36)
    rim(s, Y*0.731, Y, 2.631, 0.49, 0.487, "alloy", 32)
    for arm in range(2):
        rows = []
        for i in range(97):
            t = i/96
            a = tau*(2.121*t + arm/2)
            n = X*cos(a)+UP*sin(a)
            axis = Y*(0.191-11.804*t)
            r = 3.409*(1-t*t*0.884)
            root = max(0.239, min(2.182-1.364*t, r*0.607))
            h = 1.0-0.697*t
            rows.append([axis+n*span+Y*depth*h for span, depth in
                         [(root, 0.427), (r-0.064, 0.239), (r, -0.121),
                          (r*0.972, -0.319), (root, -0.491)]])
        first = len(s.faces)
        s.rows(rows, "alloy", reverse=True)
        for j in range(96):
            s.finishes[first+5*j+1] = "steel"
            s.finishes[first+5*j+2] = "ceramic"
        for j in range(2, 85, 8):
            start = rows[j][2]
            end = rows[j+1][2]
            normal = Vector((start.x, 0, start.z)).normalized()
            width = 0.223*(1-j*0.0054)
            beam(s, start.lerp(end, -0.15), start.lerp(end, 1.1),
                 width*1.936, width*1.768, "steel", up=normal, taper=0.786)
    return s


def overlord():
    s = Skin("overlord_spire", "nyx")
    s.palette.update(paint="675f78", stripe="867e94", glass="2b293b", alloy="565467",
                     frame="343345", light="bd729c", copper="9b6e59")
    center = Y*4
    turn(s, center, UP, [(-4.284, 10.845), (-3.402, 14.206), (-2.586, 16.731),
                         (0.579, 16.576), (1.457, 13.816), (2.056, 10.68),
                         (2.826, 8.191), (25.524, 8.191)],
         "frame", 40, smooth=False)
    rim(s, center-UP*2.547, UP, 16.947, 0.724, 0.436, "alloy", 40)
    rim(s, center+UP*1.677, UP, 12.944, 2.948, 0.642, "paint", 40)
    for j in range(14):
        a = tau*j/14
        arc(s, center-UP*0.928, a-0.191, a+0.191, 17.052, 1.153, 2.144, "paint", 4)
        arc(s, center-UP*1.132, a-0.137, a+0.137, 17.214, 0.28, 0.37, "seal", 4)
        arc(s, center-UP*1.132, a-0.098, a+0.098, 17.247, 0.125, 0.093, "light", 4)
        n = radial(a)
        beam(s, center+n*13.942-UP*3.219, center+n*10.418-UP*4.252,
             2.731, 1.531, "alloy", up=n)
    # Separate bearing lands leave the central module between the two
    # lower wheels and the crown. A tilted wheel never crosses its face.
    for z in CAROUSEL_HEIGHTS:
        rim(s, center+UP*z, UP, 8.301, 0.389, 1.467, "steel", 48)
    for z, r, width in [(2.343, 9.746, 0.731), (10.576, 9.287, 0.692),
                        (19.768, 9.217, 0.773), (25.812, 10.671, 0.907)]:
        sleeve(s, center+UP*z, UP, r, width, "alloy", 32)
    for j in range(12):
        if j == 9:
            continue
        a = tau*j/12
        n, v = radial(a), radial(a+pi/2)
        outer = center+n*8.159
        beam(s, outer+UP*10.714, outer+UP*19.573, 3.789, 1.168,
             "paint", up=n, bevel=0.339)
        beam(s, outer+n*0.603+UP*11.549, outer+n*0.603+UP*18.531,
             2.571, 0.35, "glass", up=n)
        for side in SIDES:
            q = outer + n*0.638 + v*side*1.438
            beam(s, q+UP*10.614, q+UP*19.836, 0.277, 0.391, "frame", up=n)
        for z in (11.952, 15.729, 18.414):
            beam(s, outer+n*0.773+UP*z-v*1.672, outer+n*0.773+UP*z+v*1.672,
                 0.318, 0.331, "stripe")
        beam(s, outer+n*0.608+UP*18.811-v, outer+n*0.608+UP*18.811+v,
             0.119, 0.086, "light")
    sleeve(s, center+UP*26.157, UP, 9.433, 0.912, "paint", 32)
    sleeve(s, center+UP*26.806, UP, 6.445, 0.696, "glass", 28)
    sleeve(s, center+UP*27.277, UP, 5.673, 0.589, "stripe", 28)
    sleeve(s, center+UP*27.585, UP, 4.916, 0.219, "seal", 28)
    for j in range(9):
        a = j*tau/9
        n = radial(a)
        arc(s, center+UP*27.713, a-0.31, a+0.31, 4.781, 2.369, 0.297, "paint", 5)
        beam(s, center+n*5.016+UP*26.537, center+n*9.713+UP*26.124,
             1.479, 0.753, "alloy", taper=0.612)
    sleeve(s, center+UP*27.887, UP, 2.224, 0.634, "frame", 24)
    rim(s, center+UP*28.227, UP, 1.975, 0.284, 0.219, "steel", 24)
    sleeve(s, center+UP*28.286, UP, 1.441, 0.285, "glass", 20)
    for side in SIDES:
        x = side*8
        plate(s, (x, 0, 26.473), (5.382, 5.323, 1.67), "alloy", 0.44)
        sleeve(s, (x, 0, 27.271), UP, 2.613, 0.484, "steel", 16)
        plate(s, (side*10.659, -6.493, 0.23), (9.418, 8.171, 4.849), "alloy", 0.304)
        socket(s, (side*11, -14.7, 1))
    socket(s, (0, -8.38, 15))
    arms(s, (12.873, -6.662, 1.544), (14.747, 4, -0.914), widths=(5.795, 6.047))
    return s


def inducer():
    s = Skin("induction_carousel", "nyx")
    s.palette.update(paint="665d74", stripe="827589", frame="342f44", alloy="575868",
                     light="db8db6", copper="957264")
    # Recessed commutator blocks key into both rails. The inside of the
    # sleeve rides on the tower even when the plate rocks during a charge.
    rim(s, (0, 0, 0), UP, 9.325, 1.218, 0.958, "alloy", 48)
    rim(s, (0, 0, 0), UP, 12.871, 1.051, 0.764, "frame", 48)
    for side in SIDES:
        rim(s, UP*side*0.366, UP, 13.162, 1.307, 0.226, "copper", 48)
    for j in range(12):
        a = tau*j/12
        n = radial(a)
        beam(s, n*8.949, n*12.769, 1.431, 0.742, "paint", taper=0.829)
        for side in SIDES:
            beam(s, n*9.017+UP*side*0.316, n*12.214+UP*side*0.316,
                 0.566, 0.266, "steel")
        arc(s, (0, 0, 0), a-0.174, a+0.174, 13.626, 1.167, 1.107, "paint", 4)
        arc(s, (0, 0, 0), a-0.136, a+0.136, 13.699, 0.24, 0.776, "seal", 4)
        arc(s, (0, 0, 0), a-0.094, a+0.094, 13.746, 0.17, 0.251, "light", 4)
        for side in SIDES:
            sleeve(s, n*12.648+UP*side*0.508, UP, 0.308, 0.189, "alloy", 8)
    return s


def skid(s, side):
    x = side*10.84
    # Both ends ride up over the sand. The long shoe has a level central
    # wear surface, with its load transmitted to the upper carriage.
    span = [(-16.23, 1.368, 2.433), (-14.43, 2.157, 0.841),
            (-11.44, 2.917, 0), (14.46, 2.996, 0), (17.57, 2.539, 1.169),
            (18.939, 1.634, 2.576)]
    rows = []
    for y, w, z in span:
        rows.append([Vector((x+u*w, y, SOLE+z+v)) for u, v in
                     [(1, 0.691), (1, 0.176), (0.81, 0), (-0.81, 0),
                      (-1, 0.176), (-1, 0.73), (-0.829, 1.184), (0.869, 1.182)]])
    s.rows(rows, "panel", smooth=False)
    beam(s, (x, -13.837, -8.281), (x, 16.742, -8.243), 4.411, 3.129, "frame", bevel=0.31)
    for j in range(6):
        y = -10.634+j*4.899
        plate(s, (x, y, -6.337), (4.789, 4.274, 3.194), "alloy", 0.291)
        beam(s, (x+side*2.451, y-1.368, -9.336), (x+side*2.051, y+0.617, -5.916),
             0.861, 0.773, "steel")
        sleeve(s, (x+side*2.317, y+0.661, -6.264), X, 0.612, 0.923, "paint", 12)
        sleeve(s, (x+side*2.745, y+0.661, -6.264), X, 0.311, 0.269, "seal", 10)
    for sign in SIDES:
        plate(s, (x, sign*15.679+1.366, -7.213), (4.55, 3.427, 2.611), "paint", 0.46)


def colossus():
    s = Skin("sunforge_colossus", "desert")
    s.palette.update(paint="a47851", stripe="bc9263", panel="635948", steel="8b8374",
                     frame="46403e", alloy="655f55", glass="27454c", copper="906042")
    plate(s, (0, 2.891, -3.007), (29.67, 31.364, 6.471), "frame", 0.377)
    plate(s, (0, 4.817, 0.198), (28.583, 28.877, 4.157), "paint", 0.36)
    plate(s, (0, 7.089, 3.004), (24.848, 19.577, 3.809), "alloy", 0.341)
    # Recess the upright receiver into a ribbed deckhouse, behind the
    # two forward pylons. There is a clear strip of deck in front of it.
    plate(s, (0, 7.855, 6.376), (12.498, 14.646, 6.471), "paint", 0.338)
    plate(s, (0, 8.296, 9.587), (10.143, 12.82, 0.844), "stripe", 0.369)
    plate(s, (0, 8.049, 10.097), (6.904, 8.957, 0.738), "frame", 0.21)
    plate(s, (0, -12.214, -2.837), (15.564, 1.364, 5.998), "panel", 0.247)
    plate(s, (0, -9.974, 0.893), (13.983, 5.746, 2.551), "stripe", 0.335)
    plate(s, (0, 18.062, 0.119), (18.182, 2.384, 3.809), "frame", 0.239)
    for j in range(8):
        plate(s, (0, 4.903+j*0.888, 10.436), (6.313, 0.462, 0.335), "steel")
    for side in SIDES:
        x = 11.3*side
        plate(s, (side*3.621, -12.854, -2.872), (6.347, 0.454, 4.244), "frame")
        for j in range(7):
            beam(s, (side*0.878, -13.143, -4.481+j*0.547),
                 (side*6.287, -13.143, -4.481+j*0.547), 0.353, 0.219, "steel",
                 up=Vector((0, 0.514, 1)))
        beam(s, (side*7.281, -12.214, -5.136), (side*6.014, -11.42, 2.334),
             1.033, 1.911, "alloy", up=Y, taper=0.737)
        plate(s, (side*3.172, -10.036, 2.172), (4.473, 3.879, 0.323), "panel", 0.18)
        plate(s, (side*3.172, -10.036, 2.341), (3.916, 3.233, 0.193), "alloy", 0.19)
        plate(s, (side*4.076, 19.047, 0.122), (7.871, 0.851, 2.433), "panel")
        for j in range(6):
            plate(s, (side*(1.13+j*1.168), 19.553, 0.081), (0.676, 0.349, 1.967), "alloy")
        tube(s, [(side*3.629, 14.055, 6.912), (side*3.629, 16.038, 6.235),
                 (side*8.178, 16.038, 5.677), (x, 15.461, 3.818), (x, 12.715, 3.081)],
             0.445, "copper", 12)
        plate(s, (side*2.294, 15.011, 7.477), (3.719, 0.516, 2.161), "glass")
        beam(s, (side*3.798, 15.143, 4.614), (side*3.612, 15.164, 9.616),
             0.62, 0.823, "alloy")
        beam(s, (side*10.84, -11.17, -5.647), (side*10.84, 15.726, -5.647),
             4.973, 2.587, "alloy")
        plate(s, (side*14.127, 1.604, -2.797), (6.673, 32.771, 6.397), "paint", 0.431)
        plate(s, (side*14.187, 2.753, 0.364), (6.581, 27.799, 1.276), "alloy", 0.21)
        for j in range(7):
            y = -10.338+j*3.929
            plate(s, (side*17.296, y, -2.489), (0.937, 3.619, 4.98), "panel", 0.353)
            plate(s, (side*17.765, y, -2.531), (0.219, 3.015, 3.291), "stripe", 0.373)
            for sign in SIDES:
                beam(s, (side*17.712, y+sign*1.014, -4.597),
                     (side*17.875, y+sign*1.014, -0.726), 0.368, 0.352, "frame")
        plate(s, (x, -5.062, 2.721), (8.627, 10.787, 5.341), "alloy", 0.34)
        socket(s, (side*11, -14.2, 3))
        beam(s, (x, -6.86, 5.369), (side*5.055, 4.687, 8.116),
             2.436, 1.786, "stripe", taper=0.813)
        for j in range(3):
            sleeve(s, (side*7.256, 2.837+3.437*j, 4.728), UP, 1.306, 5.817, "panel", 16)
            sleeve(s, (side*7.256, 2.837+3.437*j, 7.617), UP, 1.391, 0.272, "alloy", 16)
        # The tilt pivot is surrounded by a low flared plinth and a ball seat.
        turn(s, (x, 11, 0), UP, [(1.386, 4.171), (4.668, 4.013), (5.7, 3.387),
                                  (7.141, 3.225), (8.871, 2.329), (9.267, 1.969)],
             "paint", 24, smooth=False)
        rim(s, (x, 11, 7.095), UP, 3.43, 0.544, 0.502, "steel", 24)
        rim(s, (x, 11, 9.077), UP, 2.341, 0.582, 0.594, "seal", 24)
        for j in range(6):
            n = radial(j*tau/6)
            p = Vector((x, 11, 0))
            beam(s, p+n*4.13+UP*3.012, p+n*2.156+UP*8.958, 0.866, 0.732, "alloy", up=n)
        plate(s, (side*8, 0, 6.583), (4.891, 5.173, 2.867), "paint", 0.416)
        sleeve(s, (side*8, 0, 8.114), UP, 2.536, 0.473, "alloy", 20)
    socket(s, (0, -4.3, 8))
    arms(s, (12.031, -6.548, 2.813), (15.311, 4.268, 0.274))
    suspension(s, skid)
    return s


def collector():
    s = Skin("solar_collector", "desert")
    s.palette.update(paint="926c4d", copper="ae7d50", steel="a99072", stripe="bd9a6d",
                     frame="4a4340", alloy="756757", light="edb376", glass="4f5d61")
    s.pod((0, 0, -0.227), (1.821, 1.816, 1.745), "frame", 12, 24)
    sleeve(s, UP*0.997, UP, 1.988, 0.643, "alloy", 24)
    # Closed parabolic segments, with a small reveal between them. The
    # external compression ring and radial ribs carry the receiver tripod.
    def station(a, r):
        return radial(a)*r + UP*(1.206 + 0.086*r*r)
    for j in range(12):
        a = j*tau/12
        rows = []
        for k in range(5):
            angle = a+0.006+k*(tau/12-0.012)/4
            top = [station(angle, r) for r in (1.197, 1.973, 2.863, 3.773, 4.729)]
            rows.append(top + [p-UP*0.106 for p in reversed(top)])
        s.rows(rows, "copper" if j%3 else "steel", smooth=False)
        for r1, r2 in [(1.073, 2.683), (2.683, 4.846)]:
            beam(s, station(a, r1)-UP*0.171, station(a, r2)-UP*0.171,
                 0.142, 0.277, "frame")
        if j%4 == 0:
            beam(s, station(a, 4.571), radial(a)*0.439+UP*4.864, 0.142, 0.157, "alloy")
            sleeve(s, station(a, 4.496), UP, 0.213, 0.421, "alloy", 10)
    rim(s, UP*3.059, UP, 4.842, 0.187, 0.339, "frame", 48)
    rim(s, UP*3.214, UP, 4.851, 0.147, 0.081, "stripe", 48)
    for r in (2.819, 3.706):
        rim(s, UP*(1.206+0.086*r*r), UP, r, 0.083, 0.108, "alloy", 48)
    sleeve(s, UP*1.391, UP, 1.396, 0.409, "alloy", 24)
    rim(s, UP*1.594, UP, 1.258, 0.166, 0.193, "steel", 24)
    sleeve(s, UP*4.979, UP, 0.703, 0.981, "frame", 20)
    sleeve(s, UP*5.478, UP, 0.763, 0.183, "steel", 20)
    sleeve(s, UP*5.56, UP, 0.432, 0.117, "glass", 20)
    rim(s, UP*4.665, UP, 0.743, 0.122, 0.116, "light", 20)
    return s
