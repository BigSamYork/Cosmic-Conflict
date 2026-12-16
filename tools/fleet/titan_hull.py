"""Xylo ground titan. The vertebral axis is +Z, the ventral face is -Y."""

from math import cos, pi, sin, tau

from mathutils import Vector

from build_fleet import SIDES
from cardiac_socket import carve_chest
from flight_panels import Surface
from ground_forms import UP, X, Y
from living_geometry import Organism
from living_modules import curved
from pursuit_hulls import finish_link

KNEE = Vector((5.73, -3.42, -2.88))
SOLE = Vector((1.42, -2.31, -8.88))
ANKLE = SOLE + UP*1.478


def hide(name):
    s = Organism(name)
    s.palette.update(paint="666c4d", panel="474e39", stripe="715e42", frame="553936",
                     ceramic="ae8e62", seam="2e2325", undercoat="473b35", glass="613822",
                     copper="734337", seal="342b2a", steel="80714d", light="ac743e")
    return s


def talon(s, points, color="ceramic", sides=14, squash=0.791):
    s.tendon(curved(points), color, count=sides, fluting=0.047, squash=squash)


def pigment(s, sealed=False):
    """Mottling is continuous over the edge of the removable thoracic plate."""
    for j, point in enumerate(s.vertices):
        x, y, z = point
        if sealed:
            x, y, z = x*4.6 + 2.8, (y+0.002)*4.6 - 1.6, z*4.6 + 14
        coarse = sin(x*0.623+y*0.59 + sin(z)) * cos(0.487*z-0.191*x)
        cell = sin(2.49*x + 0.237*y + 0.38*z) * cos(2.716*y + sin(1.418*z) + x*0.634)
        filaments = sin(z*3.517+0.83*cell) * sin(x*2.684-1.48*y+coarse)
        value = 0.474*coarse + 0.274*cell + 0.263*filaments
        s.pigments[j] = ("steel" if value > 0 else "seal", abs(value) * 0.736)
    return s


def shield(s, body, start, end, meridian, width, depth, shade="paint", twist=0.0):
    """Returned edge of a complete tapered plate laid over the irregular host."""
    n = 18
    rows = []
    for fraction, girth, crest in [(0, 0.166, -0.19), (0.077, 0.587, 0.302),
                                    (0.218, 0.832, 0.637), (0.487, 1.0, 0.793),
                                    (0.696, 0.986, 0.919), (0.806, 0.941, 1),
                                    (0.934, 0.727, 0.82), (1, 0.446, 0.492),
                                    (1.011, 0.333, 0.244)]:
        row = []
        for j in range(n):
            t = tau*j/n
            span = cos(t)
            ridge = (0.63 + 0.37*(1-abs(span))**2 + 0.137*cos(4*t+0.3)) * sin(t)
            u = start + (end-start) * fraction - abs(span) * girth * 0.477
            v = meridian + span * width * girth + twist * (fraction-0.5)
            height = depth * (crest * 0.367 + ridge * girth * 0.847)
            row.append(body.point(u, v, height))
        rows.append(row)
    s.bands(rows, lambda i, j: "undercoat" if j >= n//2 else
            "stripe" if i == 6 else shade, ends=("undercoat", "stripe"))
    return Surface(s, rows, True)


def fluting(s, plate, scale):
    # Raised calcified ridges fade into the underlying plate at each end.
    for j in range(-2, 3):
        path = []
        for i in range(1, 8):
            p = plate.point(i, 4.5+j*(0.818+0.082*i)+0.139*sin(i), -0.03*scale)
            size = (0.031+0.139*sin((i-1)*pi/6)**0.637) * (1-abs(j)*0.173)
            path.append((*p, size*scale))
        s.tendon(path, "stripe" if j == 0 else "panel", count=7, squash=0.81)


def mantle(s, stations, longitudinal=UP, n=24):
    """Thick flexor with a dark ventral pleat and longitudinal tendons."""
    stations = curved(stations, 3)
    centres = [Vector(p[:3]) for p in stations]
    rows = []
    first = len(s.vertices)
    a = None
    for i, point in enumerate(centres):
        direction = (centres[min(len(centres)-1, i+1)]-centres[max(i-1, 0)]).normalized()
        if a is None:
            a = longitudinal.cross(direction).normalized()
        else:
            a = (a - direction*a.dot(direction)).normalized()
        b = direction.cross(a)
        row = []
        for j in range(n):
            angle = tau*j/n
            ridge = 1 + 0.048*sin(5*angle + 0.211*i) + 0.023*cos(8*angle - 0.119*i)
            x = stations[i][3] * cos(angle)
            y = stations[i][4] * sin(angle)
            row.append(point + (a*x + b*y)*ridge)
            s.pigments[first + i*n+j] = ("undercoat", 0.266+0.123*sin(7*angle + 0.61*i))
        rows.append(row)
    s.bands(rows, lambda i, j: "panel" if j < n//2 else
            "frame" if n*0.62 <= j <= n*0.88 else "undercoat", reverse=False)
    return Surface(s, rows, False)


def thorax(s):
    # Every ventral band passes through the same section grid. Clipping the
    # lid from this one continuous skin keeps its edge and the ribs aligned.
    levels = [
        (-3.73, 2.41, 3.42, 4.83), (-2.39, 6.67, 6.48, 4.66),
        (0.83, 9.18, 8.28, 3.84), (3.15, 9.73, 8.89, 3.42),
        (6.31, 9.38, 8.66, 3.46), (9.25, 10.07, 8.94, 3.91),
        (12.07, 10.67, 9.22, 4.52), (15.11, 10.05, 8.86, 4.26),
        (17.85, 9.16, 8.17, 3.68), (20.45, 8.77, 7.81, 3.09),
        (22.16, 7.27, 6.42, 2.29), (24.28, 5.33, 5.29, 1.42),
        (25.64, 2.87, 3.79, 1.03)]
    rows = []
    n = 56
    for i, (z, rx, ry, shift) in enumerate(curved(levels, 5)):
        row = []
        for j in range(n):
            a = tau*j/n
            chest = max(0, -sin(a))
            t = (i + chest * (2.83*cos(a)**2 + 0.218*sin(5*a)))/5
            seam = sin(pi*t)**2
            radius = 0.963 + 0.076*seam + 0.036*sin(3*a+0.061*i) + 0.022*cos(9*a-0.222*i)
            x = rx*cos(a)*radius
            y = shift + ry*sin(a)*radius - chest**8*0.24
            fold = (1.427-2.931*abs(cos(a))) * chest**2 + 0.399*cos(7*a+0.09*i)*chest
            row.append(Vector((x, y, z + fold + 0.277*sin(5*a + 0.131*i))))
        rows.append(row)
    def shade(i, j):
        if i <= 2 or i % 5 == 0:
            return "undercoat"
        if i % 5 == 4:
            return "panel"
        return "paint" if (i//5) % 2 == 0 else "panel"
    s.bands(rows, shade, reverse=False)
    return Surface(s, rows, False)


def forelimb(s, side, aft):
    if aft:
        x, y, z = 30, 4, 8
        stations = [(6.611, 7.826, 11.18, 5.182, 5.523), (10.63, 9.812, 10.499, 5.774, 5.143),
                    (15.486, 12.126, 9.767, 4.866, 4.081), (20.811, 11.076, 7.644, 3.621, 3.816),
                    (23.878, 9.941, 6.827, 3.031, 3.092), (25.198, 8.966, 6.622, 3.236, 2.974),
                    (27.531, 6.858, 5.478, 2.743, 2.726), (29.73, 4.681, 5.18, 2.286, 1.887)]
    else:
        x, y, z = 19, -14, 10
        stations = [(6.143, 2.764, 15.109, 5.977, 5.363), (10.579, 1.419, 15.257, 5.166, 5.416),
                    (14.652, -0.462, 14.124, 4.413, 4.132), (16.933, -3.553, 13.529, 3.457, 3.621),
                    (17.681, -5.286, 12.136, 2.994, 2.951), (17.519, -7.669, 10.368, 3.121, 2.968),
                    (17.867, -10.073, 8.761, 2.654, 2.726), (18.839, -13.745, 7.466, 2.028, 1.766)]
    skin = mantle(s, [(side*a, b, c, d, e) for a, b, c, d, e in stations])
    for a, b, w, h, color in [(0.45, 7.613, 6.69, 1.79, "paint"),
                               (6.191, 12.147, 6.22, 1.16, "panel"),
                               (12.744, 18.92, 5.841, 0.91, "paint")]:
        plate = shield(s, skin, a, b, 6, w, h, color, side*0.738)
        fluting(s, plate, 1.049 if a < 1 else 0.823)
    for sign in SIDES:
        path = []
        for i in range(1, 21):
            height = 0.26 + 0.123*sin(pi*i/20)
            angle = 6 + sign*(7.514+0.539*sin(i*0.411))
            path.append((*skin.point(i, angle, -0.16), height))
        s.tendon(path, "steel" if sign > 0 else "stripe", count=8)
        # Graded denticles emerge along the lateral margins of the forearm.
        for j in range(5):
            section = 2.713+j*2.036
            length = (2.359-j*0.262) * (1.0 if sign == -side else 0.69)
            a = 6 + sign*4.728
            s.tendon([(*skin.point(section+du, a+dv, depth*length), r*length)
                       for du, dv, depth, r in [(0, 0, -0.397, 0.363), (0.31, 0.12, 0.226, 0.43),
                                                 (0.84, 0.15, 0.624, 0.326), (1.74, 0.186, 1.011, 0.157),
                                                 (2.59, 0.229, 1.162, 0.036)]],
                     "stripe" if j % 2 else "panel", count=9, squash=0.711)
    # The lip rises just far enough to enclose the root tendrils of
    # mount_xylo. Keep the entire frontal opening lower than the throat.
    rows = []
    center = Vector((side*x, y, z))
    for i, (dz, r) in enumerate([(-5.009, 0.863), (-4.271, 2.584), (-3.492, 3.496),
                                  (-2.513, 4.047), (-1.718, 3.781), (-1.05, 3.541),
                                  (-0.847, 2.872), (-0.911, 2.137), (-1.213, 1.286)]):
        row = []
        for j in range(32):
            angle = tau*j/32
            radius = r * (1 + 0.061*sin(5*angle + 0.116*i) + 0.027*cos(7*angle + side))
            row.append(center + Vector((radius*cos(angle)*(0.862 if not aft else 0.926), radius*sin(angle),
                        dz+0.158*cos(3*angle+i*0.132)+0.173*sin(angle))))
        rows.append(row)
    s.bands(rows, ["frame", "panel", "paint", "panel", "paint", "stripe", "undercoat", "seam"],
            reverse=False)
    cup = Surface(s, rows, False)
    for j in range(6):
        shield(s, cup, 1.12, 5.511, j*32/6, 2.36, 0.431, "panel", 1.367)


def head(s, side):
    # Side-set compound eyes under a continuous brow. Scale the amber
    # ocelli to the plate rather than turning the head into a light source.
    def spur(stations, shade, count=14, squash=0.877):
        path = [(x*side, y, z, r) for x, y, z, r in stations]
        talon(s, path, shade, count, squash)
    spur([(1.063, -5.629, 24.477, 1.576), (3.177, -5.841, 24.768, 1.997),
          (5.892, -4.057, 25.219, 1.548), (7.108, -1.163, 25.771, 0.623)], "undercoat", 20)
    for j in range(4):
        x = side * (2.598+0.891*j)
        y = -7.278+j*0.167+j*j*0.089
        z = 24.672+j*0.096
        r = 0.681-j*0.057
        s.pod((x, y, z), (r*1.11, r*0.882, r), "seam", 9, 14)
        s.pod((x, y-0.251, z), (r*0.826, r*0.729, r*0.75), "glass", 9, 14)
        s.pod((x-0.044, y-r*0.665-0.331, z+0.092), (r*0.251, 0.091, r*0.261),
              "copper" if j != 1 else "stripe", 6, 10)
    spur([(0.963, -6.427, 26.583, 1.016), (2.854, -6.477, 26.137, 1.212),
          (4.818, -5.723, 25.871, 0.918), (6.674, -3.041, 25.689, 0.611),
          (7.263, -1.307, 25.031, 0.21)], "panel", 18)
    # The hooked maxillae curl back below the eyes, above the chest opening.
    spur([(4.345, -2.376, 23.881, 1.891), (5.666, -4.427, 23.298, 1.584),
          (5.748, -6.381, 21.471, 1.247), (5.047, -7.816, 20.133, 0.974),
          (3.926, -8.578, 19.326, 0.567), (2.433, -8.834, 18.999, 0.058)], "stripe", 18)
    spur([(4.794, -5.384, 22.147, 0.897), (4.117, -7.623, 21.443, 0.689),
          (3.821, -8.321, 20.463, 0.491), (2.337, -8.721, 20.044, 0.064)], "ceramic", 12)
    for j in range(3):
        x = 2.461-j*0.756
        spur([(x, -4.826, 23.669, 0.826), (x, -6.487, 22.903, 0.73),
              (x*0.846, -7.961+j*0.14, 21.907, 0.687),
              (x*0.517, -9.416+j*0.175, 20.112+j*0.61, 0.119)], "undercoat" if j%2 else "frame", 12)
    for i in range(4):
        x = 5.316+i*0.617
        y = -2.292+i*1.559
        z = 25.637-i*0.647
        spur([(x-0.5, y-1, z-1.311, 1.681), (x+0.53, y, z+0.267, 1.955),
              (x+1.318, y+2.918, z+0.613, 1.329), (x+1.513, y+5.126, z+0.534, 0.724),
              (x+1.216, y+6.961, z-0.147, 0.094)], "panel" if i%2 else "paint", 14, 0.64)
    spur([(0.911, -4.898, 26.154, 1.482), (1.677, -7.471, 26.973, 1.288),
          (1.994, -9.523, 27.147, 0.873), (2.361, -11.327, 26.418, 0.441),
          (2.951, -12.56, 25.997, 0.069)], "stripe", 16)


def goliath(sealed=False):
    s = hide("bio_titan_sealed" if sealed else "bio_titan")
    body = thorax(s)
    carve_chest(s, (2.8, -1.6, 14), 4.6, sealed=sealed)
    if sealed:
        return pigment(s, True)
    s.palette.update(fascia="864648", costal="95805f", lining="522634")
    for j in range(5):
        shield(s, body, 4.327 + j*8.544, 15.268 + j*8.544, 14, 13.314,
               1.129 + j*0.219, "panel" if j%2 else "paint")
    s.pod((0, -0.996, 24.066), (7.313, 6.559, 4.971), "panel", 16, 32)
    s.pod((0, -3.342, 25.844), (5.893, 4.027, 3.234), "paint", 14, 26)
    talon(s, [(0, 5.638, 27.994, 0.843), (0, 1.174, 28.29, 1.918),
              (0, -4.898, 27.237, 1.583), (0, -7.469, 25.817, 1.162),
              (0, -8.171, 23.541, 0.261)], "panel", 18)
    for j in range(4):
        x = -2.7 + j*1.857
        talon(s, [(x*0.441, -6.036, 26.284, 0.612),
                  (x*0.909, -4.013, 28.958-abs(x)*0.246, 0.493),
                  (x, -1.627, 29.634-abs(x)*0.411, 0.367),
                  (x*1.148, 1.514, 29.23-abs(x)*0.347, 0.291),
                  (x*1.064, 3.696, 27.371-abs(x)*0.521, 0.098)], "panel", 8)
    for side in SIDES:
        for j in range(3):
            shield(s, body, 4.661+j*5.151, 11.418+j*5.151, 42+side*3.167,
                   3.253, 0.947, "panel" if j%2 else "paint", 2.643*side)
        for j in range(3):
            shield(s, body, 21.413+j*5.231, 30.344+j*5.231,
                   42+side*(6.346 if side > 0 else 4.614), 2.846, 1.094,
                   "panel" if j%2 else "paint", 1.173*side)
        for j in range(4):
            shield(s, body, 4.382+j*10.061, 15.71+j*10.061, 14-side*15.941,
                   4.951, 1.104, "paint" if j % 2 else "panel", -side*1.043)
        head(s, side)
        for aft in [False, True]:
            forelimb(s, side, aft)
        # A wide pelvic girdle carries the two legs and both paired sacs.
        talon(s, [(side*4.561, 5.751, 4.942, 4.124), (side*7.741, 4.523, 2.678, 3.812),
                  (side*8.188, 3.917, 0.261, 3.619), (side*7.5, 3, -2, 2.948)],
              "panel", 20)
        socket = mantle(s, [(side*6.277, 0.964, 5.933, 4.267, 4.422),
                            (side*8.844, -2.131, 3.897, 4.094, 4.636),
                            (side*9.922, -4.629, 2.473, 3.884, 3.894),
                            (side*10.004, -6.736, 2.136, 3.238, 3.229)])
        shield(s, socket, 0.448, 8.292, 6, 6.632, 0.68, "paint")
        for j in range(5):
            a = tau*j/5+side*0.133
            talon(s, [(side*8.249+cos(a)*2.919, -1.243, 3.152+sin(a)*3.177, 0.931),
                      (side*9.839+cos(a)*3.914, -4.814, 2.388+sin(a)*3.671, 0.851),
                      (side*10+cos(a)*4.11, -7.772, 2.239+sin(a)*3.96, 0.437),
                      (side*10+cos(a)*3.759, -8.995, 2.097+sin(a)*3.58, 0.101)],
                  "stripe" if j%2 == 0 else "frame", 10)
    s.custom_normals.extend([(0, 0, 0)] * (len(s.vertices)-len(s.custom_normals)))
    return pigment(s)


def titan_leg():
    s = hide("titan_leg")
    s.pod((0, 0, 0), (2.862, 2.734, 2.891), "undercoat", 11, 20)
    thigh = mantle(s, [(0, 0, 0, 2.121, 2.328), (1.946, -1.214, -0.481, 2.917, 2.813),
                       (3.714, -2.324, -1.521, 2.622, 2.677),
                       (*KNEE, 1.738, 1.771)], Y)
    fluting(s, shield(s, thigh, 0.327, 6.822, 11.782, 6.651, 0.926), 0.809)
    shield(s, thigh, 0.793, 8.678, 2.847, 4.554, 0.642, "panel")
    s.pod(KNEE, (2.103, 2.153, 2.176), "frame", 10, 18)
    for j in range(3):
        a = 0.484*j
        path = [(1.719, -3.23+a, 0.867+a*0.9, 0.418),
                (4.211, -4.173+a, 0.052+a*0.637, 0.495),
                (5.279, -5.024+a, -1.361+a*0.791, 0.427),
                (5.741, -5.027+a, -3.241, 0.11)]
        talon(s, path, "panel" if j else "stripe", 9)

    start = len(s.vertices)
    s.pod(KNEE, (2.377, 2.262, 1.926), "panel", 11, 20)
    shin = mantle(s, [(*KNEE, 1.844, 1.867), (5.284, -2.814, -4.346, 1.977, 2.224),
                      (3.716, -2.273, -5.891, 1.623, 1.858),
                      (2.572, -2.148, -6.767, 1.461, 1.537), (*ANKLE, 1.228, 1.311)], -Y)
    fluting(s, shield(s, shin, 0.236, 5.728, 6.31, 7.413, 0.698, "paint", 0.311), 0.681)
    shield(s, shin, 4.136, 8.127, 6.53, 6.819, 0.682, "panel", 0.563)
    shield(s, shin, 7.334, 11.873, 6.64, 5.528, 0.544, "paint", 0.891)
    for delta in (0.0, 0.93):
        talon(s, [(6.566, -3.91+delta, -3.151, 0.511),
                  (6.711, -3.753+delta, -4.627, 0.387),
                  (4.861, -3.123+delta, -6.421, 0.37),
                  (2.236, -2.699+delta, -7.651, 0.128)], "stripe", 10)
    s.pod(ANKLE, (1.362, 1.287, 1.236), "frame", 9, 16)
    finish_link(s, start, 1)

    start = len(s.vertices)
    s.pod(SOLE+UP*1.163, (2.546, 2.716, 1.136), "panel", 14, 26)
    s.pod(SOLE+UP*0.483, (2.431, 2.569, 0.483), "undercoat", 10, 22)
    for toe in [-1, 0, 1]:
        x = toe * 1.584
        length = 4.513 - abs(toe)*0.693
        talon(s, [(*(SOLE+Vector((x*0.633, 0.675, 1.4))), 0.864),
                  (*(SOLE+Vector((x*0.677, -0.64, 1.18))), 1.042),
                  (*(SOLE+Vector((x*0.918, -length*0.571, 0.96))), 0.873),
                  (*(SOLE+Vector((x*1.187, -length*0.799, 0.71))), 0.653)],
              "paint", 12)
        s.pod(SOLE+Vector((x*1.147, -length*0.671, 0.412)), (0.848, 1.153, 0.412),
              "undercoat", 10, 16)
        talon(s, [(*(SOLE+Vector((x*0.937, -length*0.501, 1.09))), 0.528),
                  (*(SOLE+Vector((x*1.173, -length*0.756, 0.863))), 0.728),
                  (*(SOLE+Vector((x*1.264, -length*0.949, 0.481))), 0.397),
                  (*(SOLE+Vector((x*1.297, -length*1.085, 0.103))), 0.053)],
              "ceramic", 12, 0.731)
    talon(s, [(*(SOLE+UP*1.32), 0.886),
              (*(SOLE+Vector((0.811, 1.627, 0.976))), 0.745),
              (*(SOLE+Vector((1.428, 2.587, 0.516))), 0.45),
              (*(SOLE+Vector((1.817, 3.166, 0.128))), 0.081)], "stripe", 10)
    finish_link(s, start, 2)
    return pigment(s)
