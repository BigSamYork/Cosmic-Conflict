"""Planet-specific structures and animated attachment interfaces.

The bearing crowns are shared across the five mechanical settings. All
mounts pivot about the local vertical, with the head at two metres in
GroundTurret or 1.8 metres in the animated organic boss assembly.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import Skin
from ground_forms import UP, X, Y, arc, beam, plate, radial, rim, sleeve, sweep, track, tube, turn

SIDES = (-1, 1)
LIVERY = dict(ignis="gunmetal", cryo="cryo", vespera="nyx",
              kharon="desert", thalassa="tide", xylo="hive")


def bearing(s, radius=1.46):
    turn(s, (0, 0, 0), UP, [(0.37, radius*0.86), (0.581, radius), (0.733, radius*0.982),
                            (0.903, radius*0.806), (1.01, 1.072)], "alloy", 24, smooth=False)
    sleeve(s, (0, 0, 0.979), UP, 1.122, 0.141, "steel", 24)
    sleeve(s, (0, 0, 1.103), UP, 0.918, 0.227, "seal", 24)
    rim(s, (0, 0, 1.146), UP, 0.968, 0.117, 0.086, "copper", 24)
    # The rounded shoulder remains seated as the base follows a slope.
    s.pod((0, 0, 1.298), (0.747, 0.747, 0.513), "frame", 9, 16)
    for j in range(10):
        v = radial(tau*j/10)
        sleeve(s, v*1.004+UP*1.038, UP, 0.048, 0.071, "frame", 6)


def bogie(s, center, radius, width, sign, paint="alloy"):
    axis = X*sign
    sleeve(s, center, axis, radius, width, "seal", 16)
    surface = Vector(center) + axis*(0.486*width)
    sleeve(s, surface, axis, radius*0.84, radius*0.277, paint, 16)
    sleeve(s, surface + axis*(radius*0.136), axis, radius*0.48, radius*0.183, "frame", 12)
    sleeve(s, surface + axis*(radius*0.211), axis, radius*0.258, radius*0.181, "steel", 10)


def tracked_mount(s):
    s.palette.update(paint="9eaeb1", stripe="556976", ceramic="c8d0ca",
                     frame="35414a", alloy="525e65", steel="8a979d", seal="1b242c")
    plate(s, (0, 0, -0.345), (4.787, 5.558, 1.021), "alloy", 0.218)
    plate(s, (0, 0, 0.188), (4.527, 5.904, 0.77), "paint", 0.411)
    plate(s, (0, -1.924, 0.538), (3.029, 1.367, 0.236), "stripe", 0.264)
    for j in range(6):
        plate(s, (0, -2.469+0.19*j, 0.666), (2.441, 0.086, 0.058), "steel")
    for sign in SIDES:
        x = 2.473*sign
        track(s, x, -1.146, 7.226, 1.61, 1.252, stations=17, teeth=8)
        for j in range(6):
            y = (j-2.5)*1.106
            hub = Vector((x, y, -0.376))
            bogie(s, hub, 0.579, 1.094, sign, "stripe")
            sleeve(s, hub - X*sign*0.549, X, 0.21, 0.817, "steel", 10)
            beam(s, hub - X*sign*0.461, (1.756*sign, y*0.89, 0.049),
                 0.293, 0.349, "alloy")
        beam(s, (x, -2.968, 0.52), (x, 2.968, 0.52), 1.433, 0.224, "ceramic")
        for y in SIDES:
            beam(s, (x, y*2.901, 0.536), (x, y*3.549, 0.177), 1.423, 0.194,
                 "paint", taper=0.944)
            plate(s, (x, y*2.679, 0.633), (1.294, 0.172, 0.071), "stripe")
        for j in range(4):
            plate(s, (x+sign*0.651, (j-1.5)*1.386, 0.317), (0.165, 1.367, 0.538),
                  "paint" if j%2 else "ceramic", 0.328)
            plate(s, (x+sign*0.732, (j-1.5)*1.386, 0.362), (0.061, 0.714, 0.091), "alloy")
            plate(s, (x, (j-1.5)*1.386, 0.629), (1.361, 0.057, 0.041), "alloy")
            for dy in (-0.526, 0.526):
                sleeve(s, (x+sign*0.723, (j-1.5)*1.386+dy, 0.417),
                       X, 0.062, 0.073, "steel", 6)
        tube(s, [(x, -1.817, 0.602), (x, -1.731, 0.776), (x, 1.733, 0.776),
                 (x, 1.815, 0.602)], 0.048, "alloy", 7)
        for y in (-0.612, 0.612):
            beam(s, (x, y, 0.585), (x, y, 0.789), 0.099, 0.124, "steel")
        plate(s, (sign*1.111, 2.491, 0.558), (0.921, 0.43, 0.196), "alloy")
        plate(s, (sign*1.111, 2.698, 0.561), (0.377, 0.073, 0.068), "steel")
        beam(s, (sign*0.882, 2.898, -0.061), (sign*0.882, 2.994, 0.409),
             0.336, 0.248, "stripe", taper=0.831)
    plate(s, (0, 2.921, 0.169), (1.233, 0.179, 0.426), "frame")
    for j in range(4):
        plate(s, (0, 3.011, 0.018+j*0.097), (1.095, 0.051, 0.043), "alloy")
    bearing(s)


def canyon_mount(s):
    s.palette.update(paint="64564d", stripe="9a7147", frame="313238",
                     alloy="484a4d", steel="757471", copper="955f3f")
    turn(s, (0, 0, 0), UP, [(-1.139, 1.815), (-0.924, 2.183), (-0.519, 2.224),
                            (0.16, 1.949), (0.463, 1.727)], "alloy", 12, smooth=False)
    rim(s, (0, 0, -0.353), UP, 2.211, 0.218, 0.303, "frame", 12)
    sleeve(s, (0, 0, 0.374), UP, 1.908, 0.274, "paint", 16)
    for j in range(4):
        a = j*pi/2 + pi/4
        outward = radial(a)
        across = radial(a+pi/2)
        foot = outward*2.826 - UP*0.96
        beam(s, foot-outward*0.777, foot+outward*0.719, 1.474, 0.598, "frame", bevel=0.332)
        beam(s, foot-outward*0.684+UP*0.283, foot+outward*0.628+UP*0.283, 1.379, 0.154, "steel")
        beam(s, foot+UP*0.207, outward*1.511+UP*0.492, 0.728, 0.659, "paint", taper=1.216)
        for sign in SIDES:
            p = across*0.443*sign
            beam(s, foot+p+UP*0.224, p+outward*1.602+UP*0.534, 0.148, 0.549, "alloy")
            sleeve(s, foot+p+outward*0.387+UP*0.354, UP, 0.088, 0.185, "copper", 8)
        for sign in SIDES:
            height = 0.091+0.126*sign
            arc(s, UP*height, a+0.361, a+1.186, 2.074-height*0.31, 0.193,
                0.102, "frame", 6)
        for i in range(6):
            d = radial(a+0.473+i*0.129)
            beam(s, d*2.085-UP*0.178, d*1.857+UP*0.356,
                 0.067, 0.162, "steel" if i%3 else "copper", bevel=0.1)
    bearing(s)


def sand_mount(s):
    s.palette.update(paint="ab8961", stripe="8b6545", frame="473a35", alloy="6c5747",
                     steel="877967", copper="9e6342", ceramic="bea782")
    sleeve(s, (0, 0, -0.991), UP, 3.012, 0.383, "alloy", 12)
    turn(s, (0, 0, 0), UP, [(-0.883, 2.941), (-0.641, 2.893), (-0.516, 2.641),
                            (-0.174, 2.503), (0.189, 2.174), (0.455, 1.914)],
         "paint", 12, smooth=False)
    for i in range(6):
        a = tau*i/6
        n = radial(a)
        tangent = radial(a+pi/2)
        foot = n*2.717-UP*0.824
        beam(s, foot-n*0.619, foot+n*0.666, 1.524, 0.776, "alloy")
        beam(s, foot-n*0.587+UP*0.392, foot+n*0.517+UP*0.392,
             1.407, 0.231, "ceramic", bevel=0.311)
        beam(s, foot+UP*0.312, n*1.681+UP*0.414, 1.039, 0.412,
             "paint", bevel=0.398, taper=0.662)
        for sign in SIDES:
            offset = tangent*sign*0.463
            beam(s, foot+n*0.206+offset+UP*0.274, n*1.631+offset+UP*0.444,
                 0.124, 0.237, "stripe")
            sleeve(s, foot+offset+n*0.334+UP*0.483, UP, 0.079, 0.157, "steel", 6)
        beam(s, foot+n*0.658-tangent*0.427, foot+n*0.658+tangent*0.427,
             0.08, 0.345, "frame", bevel=0.451)
        beam(s, foot+n*0.701-tangent*0.307, foot+n*0.701+tangent*0.307,
             0.06, 0.107, "stripe")
        arc(s, -UP*0.561, a+0.287, a+0.763, 2.867, 0.292, 0.229,
            "stripe", 3)
        for j in range(3):
            start = a+0.308 + j*0.151
            arc(s, UP*0.164, start, start+0.113, 2.289, 0.256, 0.338,
                "frame", 2)
    sleeve(s, (0, 0, 0.434), UP, 1.724, 0.219, "alloy")
    bearing(s)


def marine_mount(s):
    s.palette.update(paint="457279", stripe="a17a4f", frame="303e47", rubber="212934",
                     steel="889697", ceramic="b3c5be", alloy="485f67")
    # GroundTurret sits at Y=0.1. The deep hulls cut through the nominal
    # sea at -1.8 and remain in contact through the modeled swells.
    for sign in SIDES:
        x = 2.433*sign
        axis = Vector((x, 0, -0.947))
        def pontoon_section(y, radius):
            ring = []
            for j in range(20):
                a = j*tau/20
                profile = -X*cos(a) + UP*sin(a)*(1.523 if sin(a)<0 else 1)
                ring.append(axis + profile*radius + Y*y)
            return ring
        start = len(s.faces)
        s.rows([pontoon_section(y, r) for y, r in [(-3.566, 0.368), (-3.321, 0.913),
                (-2.978, 0.971), (2.546, 0.971), (3.179, 0.796), (3.613, 0.318)]], "paint")
        for i in range(start, len(s.faces)-2):
            if (i-start)%20 >= 10:
                s.finishes[i] = "frame"
        for y in (-2.871, -1.844, -0.155, 1.543, 2.467):
            s.rows([pontoon_section(y+dy, r) for dy, r in
                    [(-0.101, 0.921), (-0.069, 1.023), (0.069, 1.023), (0.101, 0.921)]],
                   "rubber", caps=False)
        for j in SIDES:
            sleeve(s, axis+Y*j*3.526, Y, 0.257, 0.241, "alloy", 16)
            rim(s, axis+Y*j*3.631, Y, 0.214, 0.072, 0.094, "steel", 14)
            sleeve(s, axis+Y*j*3.663, Y, 0.123, 0.061, "seal", 12)
        beam(s, (x, -3.171, 0.042), (x, 2.989, 0.042), 1.443, 0.269,
             "ceramic", bevel=0.441)
        beam(s, (x+sign*0.638, -2.819, 0.123), (x+sign*0.638, 2.614, 0.123),
             0.111, 0.196, "frame")
        tube(s, [(x+sign*0.652, -2.731, 0.081), (x+sign*0.652, -2.615, 0.531),
                 (x+sign*0.652, 2.279, 0.531), (x+sign*0.652, 2.514, 0.081)],
             0.053, "steel", 7)
        for y in (-1.713, -0.204, 1.207):
            p = Vector((x+sign*0.652, y, 0.187))
            beam(s, p, p+UP*0.373, 0.071, 0.078, "alloy")
        for y in (-2.308, 1.957):
            beam(s, (x, y, 0.079), (x*0.247, y*0.394, 0.451),
                 0.549, 0.413, "alloy")
            plate(s, (x, y, 0.211), (1.147, 0.703, 0.177), "stripe")
            for dx in (-0.356, 0.356):
                sleeve(s, (x+dx, y, 0.289), UP, 0.098, 0.138, "steel", 8)
    for y in (-1.92, 0.0, 1.76):
        beam(s, (-2.83, y, -0.193), (2.83, y, -0.193), 0.581, 0.584, "alloy")
    plate(s, (0, 0, 0.134), (3.965, 4.481, 0.548), "paint", 0.368)
    plate(s, (0, 0, 0.369), (3.586, 4.211, 0.207), "alloy", 0.279)
    bearing(s)


def city_mount(s):
    s.palette.update(paint="575067", stripe="74638c", frame="313849", alloy="43485e",
                     steel="7d8493", seal="23293c", light="8c719c", copper="705846")
    plate(s, (0, 0, -0.916), (5.652, 5.816, 0.492), "frame", 0.541)
    plate(s, (0, 0, -0.563), (5.437, 5.563, 0.419), "alloy", 0.551)
    plate(s, (0, 0, -0.097), (4.994, 5.323, 0.696), "seal", 0.481)
    plate(s, (0, 0, 0.312), (5.372, 5.308, 0.361), "paint", 0.589)
    sleeve(s, (0, 0, 0.411), UP, 2.014, 0.274, "frame", 24)
    for i in range(4):
        n = radial(i*pi/2)
        u = radial(i*pi/2+pi/2)
        for sign in SIDES:
            c = n*2.55+u*sign*0.891
            beam(s, c-u*0.315-UP*0.521, c-u*0.315+UP*0.291,
                 0.431, 0.592, "alloy", up=n, taper=0.713)
        for j in range(5):
            c = n*2.571 - UP*(0.319-j*0.11)
            beam(s, c-u*0.833, c+u*0.833, 0.193, 0.044, "paint", bevel=0.13)
        c = n*2.658+UP*0.288
        beam(s, c-u*0.51, c+u*0.51, 0.166, 0.171, "seal")
        beam(s, c-u*0.42+n*0.086, c+u*0.42+n*0.086, 0.049, 0.058, "light")
        arc(s, UP*0.502, i*pi/2+0.123, (i+1)*pi/2-0.123, 1.939, 0.312, 0.167, "steel", 7)
    bearing(s)


def root_mount(s):
    s.palette.update(paint="5f6840", stripe="76674c", frame="41372c", glass="4e2631",
                     steel="8a8555", alloy="4f5c3c", ceramic="9e945e", rubber="382524")
    turn(s, (0, 0, 0), UP, [(-1.233, 1.542), (-0.976, 2.149), (-0.472, 2.392),
                            (0.112, 2.114), (0.639, 1.646), (0.961, 1.052),
                            (1.265, 0.861), (1.499, 0.718), (1.653, 0.39)], "frame", 26)
    for j in range(9):
        a = tau*j/9+0.047*sin(j*1.34)
        n, across = radial(a), radial(a+pi/2)
        foot = n*(3.038+0.17*sin(j*1.843)) + across*0.339 - UP*1.139
        path = [n*1.023+UP*0.569, n*1.641+UP*0.354, n*2.148-UP*0.219,
                n*2.555+across*0.143-UP*0.871, foot, foot+n*0.184-UP*0.178]
        sweep(s, path, [0.632, 0.538, 0.437, 0.283, 0.124, 0.042], "stripe", 12)
        for sign in SIDES:
            curl = [p+across*sign*r+UP*r*0.881 for p, r in
                    zip(path[1:5], [0.311, 0.269, 0.185, 0.079], strict=True)]
            sweep(s, curl, [0.145, 0.139, 0.079, 0.034], "frame", 8)
            sweep(s, [path[2]+n*0.137, path[3]+across*sign*0.251+UP*0.208,
                      path[4]+across*sign*0.413+UP*0.113,
                      path[4]+across*sign*0.633-UP*0.154], [0.179, 0.113, 0.072, 0.021],
                  "alloy" if j%2 else "stripe", 7)
        # Broad, overlapping ventral scales curve from the root creases
        # into the collar at the turning membrane.
        rows = []
        for d, z, width in [(2.291, -0.093, 0.164), (2.14, 0.199, 0.612),
                            (1.796, 0.659, 0.773), (1.478, 0.907, 0.632),
                            (1.123, 1.168, 0.41), (0.719, 1.223, 0.109)]:
            center = n*d + UP*z - across*0.182
            rows.append([center+across*(width*cos(tau*k/12)) +
                         (n+UP)*width*0.297*sin(tau*k/12) for k in range(12)])
        s.rows(rows, "paint" if j%3 else "alloy")
        for dy in (-0.163, 0.132):
            sweep(s, [p+across*(dy-0.182) for p in [
                  n*2.281+UP*0.045, n*2.288+UP*0.369, n*2.002+UP*0.868,
                  n*1.644+UP*1.071, n*1.236+UP*1.273, n*0.754+UP*1.17]],
                  [0.023, 0.054, 0.059, 0.053, 0.039, 0.025], "steel", 7)
    for h, r in ((1.184, 0.951), (1.298, 0.884), (1.391, 0.812)):
        turn(s, UP*h, UP, [(-0.078, r-0.072), (0.014, r), (0.092, r-0.062)],
             "stripe", 24)
    return s


def mount(sector):
    builder = {"ignis": canyon_mount, "cryo": tracked_mount, "xylo": root_mount,
               "kharon": sand_mount, "vespera": city_mount, "thalassa": marine_mount}
    s = Skin("mount_"+sector, LIVERY[sector])
    builder[sector](s)
    return s


def battery():
    """A low, single-casting silhouette around the two scripted light ports."""
    s = Skin("battery", "gunmetal")
    s.palette.update(paint="596469", stripe="946d45", frame="30383d", alloy="434e52",
                     steel="7d8888", seal="1b242a", copper="895b39", glass="324d54",
                     light="c7a370", ceramic="adb2a8")
    s.pod((0, -0.123, -0.33), (0.937, 0.886, 0.576), "frame", 9, 16)
    # Machined lower rim and a continuous, angular cover in place of the
    # old overlapping globes. The two end sleeves enter recessed sockets.
    rows = []
    outline = [(-1.17, -1.802), (1.17, -1.802), (1.837, -1.073),
               (1.91, 0.413), (1.523, 1.359), (0.607, 1.451), (0.32, 1.085),
               (-0.32, 1.085), (-0.607, 1.451), (-1.523, 1.359), (-1.91, 0.413), (-1.837, -1.073)]
    for h, width, length, offset in [(-0.618, 0.759, 0.837, 0), (-0.458, 0.916, 0.987, 0),
                                     (-0.187, 0.953, 1.016, 0), (0.479, 0.92, 0.948, -0.117),
                                     (0.829, 0.696, 0.681, -0.162)]:
        rows.append([(x*width, y*length+offset, h) for x, y in outline])
    first = len(s.faces)
    s.rows(rows, "paint", smooth=False)
    for i in range(2*len(outline)):
        s.finishes[first+i] = "alloy" if i < len(outline) else "frame"
    for sign in SIDES:
        c = Vector((sign*0.95, 0, 0))
        s.shell(c, [(-0.874, 0.55, 0.464, 0.041), (-0.332, 0.743, 0.643, 0.016),
                    (0.729, 0.708, 0.618, 0.025), (1.331, 0.597, 0.568, 0.002),
                    (1.6, 0.516, 0.497, 0.0)], "paint", False, 0.601, 16)
        sleeve(s, c+Y*1.417, Y, 0.545, 0.385, "alloy", 20)
        rim(s, c+Y*1.572, Y, 0.493, 0.099, 0.252, "steel", 20)
        turn(s, c, Y, [(1.502, 0.406), (1.991, 0.416), (2.124, 0.387),
                       (3.367, 0.362), (3.782, 0.317)], "frame", 20)
        turn(s, c, Y, [(2.083, 0.427), (2.216, 0.464), (3.322, 0.421),
                       (3.473, 0.375)], "alloy", 16, smooth=False)
        for k in range(6):
            a = k*tau/6+0.17
            n = X*cos(a)+UP*sin(a)
            beam(s, c+n*0.443+Y*2.201, c+n*0.402+Y*3.332, 0.117, 0.077, "paint",
                 up=n, taper=0.848)
        rim(s, c+Y*1.829, Y, 0.431, 0.097, 0.086, "copper", 20)
        rim(s, c+Y*3.548, Y, 0.402, 0.087, 0.163, "steel", 20)
        turn(s, c, Y, [(3.604, 0.333), (3.831, 0.369), (4.111, 0.373),
                       (4.255, 0.324), (4.255, 0.241), (4.183, 0.215), (3.717, 0.219)],
             "alloy", 20, caps=False, smooth=False)
        sleeve(s, c+Y*3.739, Y, 0.228, 0.126, "seal", 20)
        rim(s, c+Y*4.176, Y, 0.293, 0.106, 0.061, "frame", 20)
        side = X*sign
        hinge = side*1.721-Y*0.377
        sleeve(s, hinge, side, 0.487, 0.282, "frame", 18)
        sleeve(s, hinge+side*0.139, side, 0.384, 0.11, "alloy", 18)
        sleeve(s, hinge+side*0.188, side, 0.209, 0.069, "steel", 16)
        plate(s, (sign*1.038, -0.776, 0.692), (0.654, 0.882, 0.267), "paint", 0.272)
        beam(s, (sign*1.728, -0.771, 0.476), (sign*1.382, -0.741, 0.777),
             0.728, 0.202, "alloy", taper=0.896)
        beam(s, (sign*1.703, -0.751, 0.567), (sign*1.388, -0.728, 0.857),
             0.129, 0.049, "stripe", taper=0.896)
    plate(s, (0, -1.707, -0.021), (1.278, 0.271, 0.728), "frame")
    for j in range(4):
        plate(s, (0, -1.854, -0.255+j*0.149), (1.102, 0.081, 0.071), "alloy")
    plate(s, (0, -0.748, 0.815), (1.306, 0.973, 0.155), "frame", 0.164)
    for i in range(5):
        plate(s, (0, -1.102+i*0.171, 0.889), (1.113, 0.086, 0.065), "alloy")
    plate(s, (0, 0.326, 0.879), (0.619, 0.916, 0.313), "alloy", 0.461)
    plate(s, (0, 0.777, 0.912), (0.462, 0.084, 0.169), "frame", 0.218)
    plate(s, (0, 0.812, 0.916), (0.301, 0.044, 0.083), "glass")
    return s


def spitter():
    """Paired glands in continuous folded carapace. Tips match DischargeArt."""
    s = Skin("spitter", "hive")
    s.palette.update(paint="616642", stripe="866247", frame="4d392c", glass="391e25",
                     seal="271e1c", steel="8a8558", ceramic="ad986c", copper="864437",
                     alloy="475234")
    s.shell((0, 0, -0.067), [(-1.826, 0.249, 0.272, -0.186), (-1.569, 1.013, 0.537, 0.024),
                               (-0.861, 1.711, 0.775, 0.076), (-0.173, 1.776, 0.862, -0.008),
                               (0.732, 1.46, 0.701, 0.045), (1.278, 1.13, 0.464, 0.059),
                               (1.744, 0.631, 0.283, -0.093), (1.948, 0.237, 0.086, -0.06)],
            "frame", False, 0.868, 24)
    for sign in SIDES:
        side = X*sign
        centers = [side*1.135-Y*1.128+UP*0.194, side*1.427-Y*0.527+UP*0.172,
                   side*1.399+Y*0.238+UP*0.133, side*1.289+Y*1.093+UP*0.083,
                   side*1.071+Y*1.892+UP*0.05, side*0.948+Y*2.74+UP*0.019,
                   side*0.951+Y*3.284-UP*0.022, side*0.95+Y*3.864+UP*0.047]
        sweep(s, centers, [0.377, 0.692, 0.687, 0.587, 0.524, 0.351, 0.309, 0.354],
              "stripe", 20)
        # Fine tendons merge with broad lips. The throat folds back into
        # the gland behind the edge of each slightly lobed aperture.
        for j in range(8):
            a = j*tau/8 + 0.097*sign
            direction = X*cos(a)+UP*sin(a)
            along = UP*cos(a)-X*sin(a)
            path = [c+direction*r+along*(0.086*sin(k*0.824)) for k, (c, r) in enumerate(zip(
                centers[2:], [0.612, 0.543, 0.479, 0.331, 0.278, 0.316], strict=True))]
            sweep(s, path, [0.102, 0.108, 0.079, 0.053, 0.044, 0.033],
                  "paint" if j%3 else "steel", 7)
        rings = []
        for y, r in [(3.688, 0.337), (3.867, 0.381), (4.053, 0.429), (4.214, 0.382),
                     (4.255, 0.307), (4.213, 0.258), (3.951, 0.215), (3.83, 0.15)]:
            ring = []
            for j in range(24):
                a = tau*j/24
                direction = -X*cos(a)+UP*sin(a)
                p = side*0.95 + Y*y + UP*0.047
                ring.append(p + direction*r*(1+0.056*sin(a*4+0.081*sign)))
            rings.append(ring)
        start = len(s.faces)
        s.rows(rings, "stripe", caps=False)
        for i in range(start, len(s.faces)):
            s.finishes[i] = ("frame", "paint", "steel", "copper", "copper", "glass", "seal")[(i-start)//24]
        # The raised lateral shields meet along a single dorsal ridge.
        for j in range(5):
            t = j/4
            p = side*(1.247-0.278*t)+Y*(-0.812+t*2.366)+UP*(0.308-0.118*t)
            c = 1-0.392*t
            s.shell(p, [(-0.564*c, 0.348*c, 0.226*c, -0.068),
                        (-0.103*c, 0.819*c, 0.521*c, 0.0),
                        (0.379*c, 0.773*c, 0.436*c, 0.091),
                        (0.738*c, 0.432*c, 0.306*c, 0.148)],
                    "paint" if j%2 else "alloy", False, 0.792, 16)
    for j in range(6):
        t = j/5
        y = -1.293+t*2.465
        h = 0.581+0.272*sin(pi*t)-0.068*t
        half = 1.437-0.588*t
        path = [Vector((i*half/4, y-0.213*abs(i/4), h+0.084-0.386*(i/4)**2)) for i in range(-4, 5)]
        sweep(s, path, [0.057, 0.131, 0.167, 0.181, 0.199, 0.181, 0.167, 0.131, 0.057],
              "steel" if j%2 else "paint", 9)
    return s


def canyon_substation():
    """Terraced compressor building with twin recessed cooling wells."""
    s = Skin("canyon_substation", "gunmetal")
    s.palette.update(paint="645951", stripe="9e7242", frame="39383b", steel="858583",
                     alloy="494748", ceramic="b6aba0", copper="895839", glass="31424a",
                     seal="1e2428", light="d5b176")
    # Retaining walls continue below the most exposed face of the canyon.
    plate(s, (0, 0, -2.19), (7.689, 11.855, 5.261), "frame", 0.219)
    plate(s, (0, 0, 0.411), (8, 12, 0.488), "alloy")
    plate(s, (0, 0, 1.503), (5.096, 10.94, 2.275), "paint", 0.174)
    for sign in SIDES:
        x = sign * 3.126
        for y in (-4.915, -2.726, 0.0, 2.346, 4.971):
            beam(s, (x, y, -3.361), (x, y, 0.419), 0.478, 1.981, "alloy")
        for y in (-2.375, 2.375):
            tank = Vector((x, y, 1.54))
            turn(s, tank, Y, [(-2.091, 0.146), (-1.996, 0.508), (-1.68, 0.732),
                              (1.68, 0.732), (1.991, 0.508), (2.091, 0.146)], "alloy", 16)
            for dy in (-1.186, 1.186):
                rim(s, tank+Y*dy, Y, 0.797, 0.089, 0.18, "steel", 16)
                plate(s, (x, y+dy, 0.765), (1.458, 0.369, 0.469), "frame")
            tube(s, [tank+Y*1.763, tank+Y*2.257, (2.276*sign, y+2.257, 1.53)],
                 0.123, "copper", 10)
        for y in (-4.814, -0.061, 4.874):
            beam(s, (x, y, 0.631), (x, y, 2.476), 0.334, 0.287, "frame")
            beam(s, (x, y, 2.337), (x*0.739, y, 2.79), 0.346, 0.228, "alloy")
    plate(s, (0, 0, 2.663), (5.519, 11.089, 0.398), "frame")
    for sy in SIDES:
        y = sy*2.347
        axis = Vector((0, y, 2.813))
        rim(s, axis, UP, 2.078, 0.247, 0.679, "paint", 32)
        rim(s, axis+UP*0.293, UP, 2.127, 0.177, 0.172, "steel", 32)
        sleeve(s, axis, UP, 1.863, 0.294, "seal", 28)
        sleeve(s, axis+UP*0.242, UP, 0.497, 0.452, "alloy", 20)
        for j in range(11):
            a = j*tau/11
            p = axis + radial(a)*0.381+UP*0.21
            q = axis + radial(a+0.273)*1.697+UP*0.211
            beam(s, p, q, 0.221, 0.082, "steel", taper=1.674, bevel=0.374)
        for j in range(6):
            a = j*tau/6
            beam(s, axis+UP*0.362, axis+UP*0.362+radial(a)*2.01, 0.088, 0.117, "frame")
        for r in (0.833, 1.166, 1.579):
            rim(s, axis+UP*0.366, UP, r, 0.046, 0.073, "alloy", 32)
        plate(s, (0, 5.381*sy, 1.498), (3.519, 0.419, 1.873), "frame")
        plate(s, (0, 5.588*sy, 1.474), (3.121, 0.126, 1.655), "alloy")
        for j in range(5):
            plate(s, (0, 5.676*sy, 1.129+j*0.202), (2.701, 0.168, 0.096), "frame")
        plate(s, (0, sy*5.424, 2.477), (2.224, 0.443, 0.19), "steel")
        plate(s, (0, sy*5.631, 2.489), (0.914, 0.057, 0.076), "light")
    return s
