"""Mechanical and biological scanner assemblies for terrain, bosses and Astra.

Metres, +Z up. The yaw axis passes through the local origin. The mechanical
swivel reaches 2.86 m below it so the same dish fits the station's smallest
side bracket at 61 percent scale as well as the full-size moving carriers.
"""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import Skin
from ground_forms import UP, X, Y, beam, mark, plate, radial, rim, sleeve, sweep, tube, turn

SIDES = (-1, 1)


def receiver(name):
    s = Skin(name, "tide")
    s.palette.update(paint="839897", ceramic="b4b9af", stripe="a7794a",
                     steel="838f93", alloy="576568", frame="39464d", copper="89684d",
                     seal="252d32", light="a2cdc4", glass="1b3a40")
    return s


def radar_pedestal():
    """Braced tubular mast, a bolted baseplate and a stepped bearing under the swivel."""
    s = receiver("radar_pedestal")
    plate(s, (0, 0, -0.027), (4.72, 4.58, 0.656), "frame", 0.248)
    plate(s, (0, 0, 0.282), (4.643, 4.502, 0.249), "alloy", 0.225)
    turn(s, (0, 0, 0), UP, [(0.311, 1.919), (0.443, 2.017), (0.723, 2.013),
                            (1.093, 1.612), (1.173, 1.368)], "paint", 16, smooth=False)
    turn(s, (0, 0, 0), UP, [(1.032, 1.323), (1.379, 1.304), (1.494, 1.103),
                            (2.434, 0.974), (5.38, 0.771), (6.223, 0.721),
                            (6.639, 0.781), (6.737, 0.863)], "ceramic", 24)
    for sign in SIDES:
        for end in SIDES:
            c = Vector((1.757*sign, 1.694*end, 0.444))
            sleeve(s, c, UP, 0.232, 0.231, "seal", 8)
            sleeve(s, c+UP*0.118, UP, 0.146, 0.173, "steel", 6)
    for j in range(8):
        n = radial(tau*(j+0.5)/8)
        foot = n*1.904+UP*0.544
        knee = n*1.184+UP*2.171
        crown = n*0.844+UP*6.314
        beam(s, foot, knee, 0.416, 0.427, "alloy", taper=0.658)
        beam(s, knee, crown, 0.246, 0.392, "paint", taper=0.673)
        beam(s, n*1.372+UP*1.142, knee, 0.328, 0.317, "steel", taper=0.891)
        beam(s, foot, n*1.496+UP*1.191, 0.516, 0.193, "ceramic")
    for height, r, length in [(1.386, 1.493, 0.173), (2.297, 1.339, 0.174),
                              (5.629, 1.077, 0.132), (6.376, 1.031, 0.188)]:
        rim(s, UP*height, UP, r, 0.392, length, "alloy", 24)
    for sign in SIDES:
        tube(s, [(sign*0.174, -1.33, 1.168), (sign*0.174, -1.39, 2.196),
                 (sign*0.174, -1.112, 5.901), (sign*0.174, -0.996, 6.649),
                 (sign*0.174, -0.586, 6.871)], 0.069, "copper", 7)
    turn(s, (0, 0, 0), UP, [(6.463, 0.793), (6.714, 1.057), (6.929, 1.061),
                            (7.123, 0.968), (7.194, 0.878)], "frame", 24)
    sleeve(s, UP*7.316, UP, 0.847, 0.347, "seal", 24)
    sleeve(s, UP*7.519, UP, 1.056, 0.266, "steel", 24)
    sleeve(s, UP*7.789, UP, 0.891, 0.482, "alloy", 24)
    rim(s, UP*7.802, UP, 0.948, 0.173, 0.108, "copper", 24)
    for j in range(12):
        n = radial(tau*j/12)
        sleeve(s, n*0.966+UP*7.655, UP, 0.057, 0.073, "frame", 6)
        beam(s, n*1.061+UP*6.668, n*0.783+UP*7.179, 0.131, 0.134, "paint")
    return s


def dish(kind):
    """Closed reflective skin, rear truss, common elevation shaft and stayed feed."""
    s = receiver(kind)
    marine = kind == "fleet_dish"
    half_x, half_z = (4.462, 2.579) if marine else (4.312, 3.968)
    # The deeper survey bowl tips farther forward at the lower edge so it
    # sweeps clear of the bearing case even on a shortened hillside mast.
    slope = 0.197 if marine else 0.392
    count = 16 if marine else 20
    steps = 4*count

    def point(r, a, offset=0.0):
        x, z = r*half_x*cos(a), r*half_z*sin(a)
        return Vector((x, 0.069-1.427*r*r+slope*z+offset, z))

    # Shared vertices along every seam keep both skins and the return lip continuous.
    profile = [(0.046, 0), (0.187, 0), (0.314, 0), (0.419, 0), (0.529, 0), (0.668, 0),
               (0.789, 0), (0.911, 0), (0.987, 0), (0.996, -0.034), (1.006, -0.022),
               (1.008, 0.089), (0.988, 0.159), (0.897, 0.162), (0.761, 0.169),
               (0.611, 0.179), (0.442, 0.208), (0.28, 0.253), (0.089, 0.341)]
    s.rows([[point(r, tau*j/steps, back) for j in range(steps)] for r, back in profile],
           "ceramic", reverse=True)
    for row in range(len(profile)-1):
        for j in range(steps):
            k = steps*row+j
            if row >= 12:
                s.finishes[k] = "paint" if j//4%3 else "alloy"
            elif row >= 8:
                s.finishes[k] = ("alloy", "steel", "frame", "copper")[row-8]
                s.smooth[k] = False
    for i in range(count):
        a = tau*i/count
        # Tangent beams carry the dish to the bearing, all behind the reflector.
        r = [0.114, 0.249, 0.451, 0.637, 0.828, 0.998]
        sweep(s, [point(t, a, 0.118 + 0.19*(1.0-t)**2) for t in r],
              [0.162, 0.139, 0.114, 0.088, 0.074, 0.065], "frame", 7)
        if not i%2:
            p = point(0.769, a, 0.163)
            b = point(0.436, a, 0.887)
            beam(s, p, b, 0.116, 0.136, "alloy")
            beam(s, b, (0, 1.002, 0.013), 0.153, 0.184, "steel")
            beam(s, point(0.442, a, 0.095), b, 0.107, 0.149, "frame", bevel=0)
            sleeve(s, p+Y*0.079, Y, 0.141, 0.134, "steel", 10)
        seam = [point(t, a, 0.009) for t in (0.11, 0.21, 0.336, 0.443, 0.59, 0.72, 0.85, 0.991)]
        sweep(s, seam, [0.017]*len(seam), "steel", 5)
    # Dry bearing and counterweight. Both yokes share the same shaft.
    sleeve(s, (0, 0.671, 0.014), Y, 0.583, 1.178, "frame", 22)
    sleeve(s, (0, 1.191, 0.014), Y, 0.627, 0.31, "alloy", 20)
    plate(s, (0, 1.373, -0.027), (1.181, 0.647, 0.827), "paint", 0.25)
    sleeve(s, (0, 0.751, 0), X, 0.232, 3.294, "alloy", 14)
    turn(s, (0, 0, 0), UP, [(-2.86, 0.778), (-2.702, 0.818), (-2.55, 0.797),
                            (-2.445, 0.658), (-2.146, 0.647)], "frame", 20)
    rim(s, -UP*2.508, UP, 0.862, 0.223, 0.083, "steel", 20)
    plate(s, (0, 0.372, -2.147), (1.374, 1.377, 0.448), "paint")
    sleeve(s, (0, 0.752, -2.026), X, 0.306, 1.864, "alloy", 16)
    for sign in SIDES:
        a = Vector((sign*0.697, 0.752, -2.026))
        b = Vector((sign*1.636, 0.752, -1.284))
        c = Vector((sign*1.636, 0.752, 0.0))
        beam(s, a, b, 0.476, 0.397, "paint", up=Y)
        beam(s, b-UP*0.152, c, 0.414, 0.391, "paint", up=Y)
        sleeve(s, c, X, 0.468, 0.473, "alloy", 16)
        sleeve(s, c+X*sign*0.216, X, 0.369, 0.147, "steel", 14)
        sleeve(s, c+X*sign*0.306, X, 0.201, 0.097, "frame", 14)
        tube(s, [(sign*0.517, 0.878, -2.159), (sign*1.394, 1.112, -1.386),
                 (sign*1.391, 1.192, -0.646), (sign*1.596, 0.854, -0.19)],
             0.061, "seal", 7)
    # Three tension ties meet the collar around the receiving aperture.
    feed = Vector((0, -2.611, slope*2.387))
    for a in (pi/2, pi*7/6, pi*11/6):
        p = point(0.816, a)
        q = feed+Vector((cos(a), 0, sin(a)))*0.289
        sleeve(s, p, Y, 0.204, 0.249, "alloy", 12)
        sleeve(s, p-Y*0.114, Y, 0.153, 0.125, "steel", 10)
        beam(s, p-Y*0.128, q, 0.101, 0.149, "steel", taper=0.732)
    sleeve(s, (0, 0.026, 0), Y, 0.447, 0.232, "alloy", 18)
    sleeve(s, (0, -0.109, 0), Y, 0.331, 0.131, "frame", 16)
    turn(s, feed, Y, [(-0.584, 0.164), (-0.473, 0.233), (-0.226, 0.231),
                       (-0.166, 0.38), (0.108, 0.392), (0.248, 0.321), (0.421, 0.534)],
         "alloy", 18)
    rim(s, feed+Y*0.402, Y, 0.562, 0.141, 0.096, "steel", 20)
    sleeve(s, feed-Y*0.588, Y, 0.123, 0.056, "glass", 14)
    return s


def sensory(name):
    s = Skin(name, "hive")
    s.palette.update(paint="65403d", stripe="b38260", frame="433835", steel="745047",
                     copper="9c4f43", ceramic="c9a169", glass="303026", light="ba9b55")
    s.pigments = {}
    return s


def sensory_stalk():
    """A fluted stem widens into a sheath under the rotating fan."""
    s = sensory("sensory_stalk")
    profiles = [(-0.555, 1.343, 0.481), (0.074, 1.314, 0.537), (0.796, 1.201, 0.469),
                (1.413, 1.121, 0.281), (2.184, 0.977, 0.187), (3.022, 0.777, 0.167),
                (4.166, 0.623, 0.144), (5.273, 0.567, 0.139), (6.302, 0.594, 0.163),
                (7.136, 0.607, 0.184), (7.892, 0.771, 0.171), (8.364, 0.852, 0.104),
                (8.624, 0.747, 0.037), (8.68, 0.474, 0.012)]
    rows = []
    n = 42
    for i, (z, r, flare) in enumerate(profiles):
        t = z/8.68
        ring = []
        for j in range(n):
            a = tau*j/n
            rib = (0.5+0.5*cos(a*7+0.943*t+0.446*sin(3*a)))**1.74
            p = radial(a+0.144*t)*(r+flare*rib)
            p += Vector((0.17*sin(tau*t), 0.119*sin(pi*t), z))
            ring.append(p)
            s.pigments[i*n+j] = ("frame", max(0.0, 0.82-1.32*t)+(1-rib)*0.341)
        rows.append(ring)
    s.rows(rows, "stripe")
    mark(s, 0, "stipe")
    start = len(s.vertices)
    for j in range(7):
        a = tau*j/7
        path = [radial(a-0.212)*1.196-UP*0.328, radial(a)*1.347+UP*0.742,
                radial(a+0.074)*0.781+UP*2.43, radial(a+0.141)*0.548+UP*3.113]
        sweep(s, path, [0.257, 0.248, 0.097, 0.051], "steel", 7)
        lip = []
        for z, reach, width in [(6.61, 0.531, 0.116), (7.42, 0.714, 0.423),
                                (8.009, 0.866, 0.513), (8.316, 1.034, 0.334),
                                (8.588, 0.931, 0.088)]:
            center = radial(a)*reach+UP*z
            wing = radial(a+pi/2)*width
            outward = radial(a)*0.221
            lip.append([center-wing, center+outward, center+wing, center-outward])
        s.rows(lip, "paint")
    mark(s, start, "skin")
    return s


def sensory_fan():
    """Pleated membrane with veins converging on a central sensory organ."""
    s = sensory("sensory_fan")
    s.palette.update(copper="714736", paint="734638", ceramic="b49d67",
                     stripe="9b6551", steel="6b463c", frame="382931")
    lobes, divisions = 17, 7
    n = lobes*divisions

    def lamina(t, a, depth=0):
        veil = 0.5+0.5*cos(lobes*a)
        span = t*(1-0.138*t**3*veil+0.044*sin(3*a+0.3)-0.056*cos(5*a+0.18))
        azimuth = a+t*(0.027*sin(6*a+0.13) + 0.038*sin(4*a-0.67))
        x = 4.223*span*cos(azimuth)*(1+0.173*sin(azimuth))
        z = 2.612*span*sin(azimuth)+0.608*span
        y = 0.191-1.313*span*span+0.271*z+0.296*t*veil+0.123*sin(6*a)*t*t
        return Vector((x, y+depth, z))

    profile = [(0.089, -0.11), (0.191, -0.091), (0.336, -0.078), (0.463, -0.051),
               (0.581, -0.063), (0.715, -0.043), (0.855, -0.034), (0.946, -0.022),
               (0.992, -0.034), (1, 0.022), (0.95, 0.069), (0.806, 0.086),
               (0.654, 0.097), (0.497, 0.138), (0.316, 0.153), (0.141, 0.163)]
    rows = []
    for i, (t, depth) in enumerate(profile):
        ring = []
        for j in range(n):
            a = j*tau/n
            vein = 0.5+0.5*cos(a*lobes)
            ring.append(lamina(t, a, depth))
            s.pigments[i*n+j] = ("ceramic", 0.02+0.24*t*t+0.36*vein+0.173*sin(3*a+5*t))
        rows.append(ring)
    s.rows(rows, "copper", reverse=True)
    for j in range(lobes):
        a = tau*(j+0.5)/lobes
        stem = [lamina(t, a, -0.021) for t in (0.091, 0.274, 0.453, 0.627, 0.847, 0.993)]
        sweep(s, stem, [0.166, 0.132, 0.093, 0.065, 0.038, 0.024], "steel", 7)
        for sign in SIDES:
            for radius in (0.337, 0.547, 0.706):
                k = radius+sign*0.04*sin(6.468*a+4.76*radius)
                nodes = [lamina(k+0.226*t, a+sign*t*0.153, -0.062) for t in (0.0, 0.23, 0.54, 0.77, 1.0)]
                sweep(s, nodes, [0.039, 0.031, 0.026, 0.018, 0.009], "paint", 5)
    mark(s, 0, "membrane")
    start = len(s.vertices)
    # The lower stalk curls behind the fan and envelops the central bud.
    sweep(s, [(0, 0, -2.446), (0, 0.151, -1.951), (0, 0.493, -1.27),
              (0, 0.541, -0.481), (0, 0.224, 0.079), (0, -0.573, 0.104)],
          [0.494, 0.731, 0.528, 0.713, 0.938, 0.788], "paint", 20)
    for sign in SIDES:
        sweep(s, [(0, 0.159, -1.976), (sign*0.429, 0.61, -1.346),
                  (sign*0.806, 0.476, -0.434), (sign*0.951, -0.317, 0.116),
                  (sign*0.586, -0.897, 0.21)], [0.241, 0.209, 0.273, 0.151, 0.059], "steel", 8)
    # Curl one continuous surface around the sensory pit. The aperture is
    # a narrow slit recessed into the flesh, with an irregular folded rim.
    first = len(s.vertices)
    aperture = []
    n = 48
    profile = [(0.159, 0.687, 0.684), (-0.396, 0.954, 0.794),
               (-0.781, 0.914, 0.697), (-1.138, 0.661, 0.613),
               (-1.397, 0.503, 0.584), (-1.489, 0.351, 0.563),
               (-1.481, 0.258, 0.486), (-1.389, 0.198, 0.37),
               (-1.123, 0.083, 0.291), (-0.84, 0.062, 0.199)]
    for i, (y, w, h) in enumerate(profile):
        row = []
        for j in range(n):
            a = j*tau/n
            ridge = 0.5+0.5*cos(7*a+0.148*i)
            fold = 1.0+0.169*ridge+0.074*sin(3*a+0.72)
            radius = w*cos(a)*fold
            if i >= 4:
                radius *= 0.69+0.31*abs(cos(a))
            row.append((radius, y-0.187*sin(a)-0.047*ridge, 0.136+h*sin(a)*fold))
            shade = 0.16+0.51*ridge+0.12*cos(a) if i<7 else 0.16*ridge
            s.pigments[first+i*n+j] = ("stripe", shade)
        aperture.append(row)
    begin = len(s.faces)
    s.rows(aperture, "paint")
    for i in range(len(profile)-1):
        for j in range(n):
            if i>=6:
                s.finishes[begin+i*n+j] = "frame"
    mark(s, start, "skin")
    return s


def reflector(kind):
    return sensory_fan() if kind == "sensory_fan" else dish(kind)


def pedestal(living):
    return sensory_stalk() if living else radar_pedestal()
