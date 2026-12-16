"""Fleshy modules seated on the ground titan and orbital leviathan."""

from math import cos, pi, sin, tau

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from build_fleet import SIDES
from living_geometry import Organism


def curved(points, smooth=3):
    """Catmull-Rom sections, including the taper, through anatomical landmarks."""
    result = []
    for i in range(len(points) - 1):
        knots = (points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)])
        for k in range(smooth):
            t = k / smooth
            result.append(tuple((2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t**3) * .5
                                for a, b, c, d in zip(*knots)))
    return result + [points[-1]]


def sac_support():
    s = Organism("boss_organ_body")
    s.palette.update(paint="66613e", panel="5f5736", stripe="a67742", frame="603038",
                     seam="351b29", undercoat="402b27", ceramic="885443")
    stations = [(-.557, .31), (-.46, .511), (-.357, .712), (-.188, .872), (-.091, .947),
                (.026, .979), (.167, .979), (.29, .934), (.425, .837), (.533, .813),
                (.59, .829), (.654, .801), (.701, .696), (.681, .584), (.593, .423), (.567, .219)]
    def surface(i, a, offset=0):
        d, r = stations[i]
        arc = a + .443 * d
        r *= 1 + .046 * sin(7 * a + .41) + .026 * cos(3 * a - .86 * d) + .014 * sin(16 * a + .71 * i)
        r += offset
        return (r * cos(arc), -d + .023 * sin(arc * 4 + i * .3), .971 * r * sin(arc))
    rows = []
    n = 56
    for i in range(len(stations)):
        row = []
        for j in range(n):
            a = tau * j / n
            p = surface(i, a)
            if i > 9 or i < 3:
                shade = "frame" if i > 9 else "undercoat"
                amount = .623 + .319 * sin(a * 3 + .49)
            else:
                shade = "stripe" if sin(7 * a + .41) > 0 else "frame"
                amount = .204 + .226 * cos(3 * a + sin(.63 * i))
            s.pigments[i * n + j] = (shade, amount)
            row.append(p)
        rows.append(row)
    s.bands(rows, lambda i, j: "undercoat" if i < 2 else "frame" if i > 8 else "paint",
            reverse=False, ends=("undercoat", "seam"))
    for k in range(7):
        a = tau * (k + .16) / 7
        path = []
        for i in range(1, 14):
            r = .023 + .067 * sin(pi * (i - 1) / 12)**.7
            pos = surface(i, a + .067 * sin(i * .461 + k), -.018 if 1 < i < 13 else -.056)
            path.append((*pos, r))
        s.tendon(path, "panel" if k%3 != 2 else "frame", count=10, fluting=.089, squash=.769)
        start = 3 + k%3
        for side in SIDES:
            branch = []
            for j in range(6):
                i = start + j
                arc = a + .067 * sin(i * .461 + k) + side * (.059 * j + .011 * j * j)
                pos = surface(i, arc, -.038 if j == 5 else -.009)
                branch.append((*pos, .039 - .005 * j))
            s.tendon(branch, "ceramic" if side == 1 else "frame", count=7, squash=.74)
    return s


def fruit(s, x, z, w, h, d, angle, seed):
    # A tapered vesicle continues inside the gland. Darker colour pools on
    # its underside, amber light passes through the thin, stretched face.
    rows = []
    n = 36
    for i, (r, depth) in enumerate(((.53, -.41), (.824, -.032), (1, .287), (.984, .515),
                                  (.874, .699), (.716, .822), (.469, .919), (.205, .979))):
        row = []
        for j in range(n):
            a = tau * j / n
            fit = r * (1 + .068 * sin(a * 3 + depth * 1.23 + seed) + .033 * cos(a * 5 + seed))
            u, v = w * fit * cos(a), h * fit * sin(a)
            row.append((x + u * cos(angle) - v * sin(angle), -depth * d + .008 * r * sin(3 * a),
                        z + v * cos(angle) + u * sin(angle)))
            # Internal red streaks become visible through the thin outer wall.
            # Pigment in the membrane avoids separate dark fibres above the glow.
            trace = abs(sin(a - seed * 4 + .65 * depth + .174 * sin(8 * depth)))
            streak = (.21 + .46 * sin(3.6 * depth)**2) / (1 + 81 * trace**2)
            level = max(0, depth - .594) * 2.197 * (.821 + .174 * sin(seed) + .111 * sin(a * 3 + seed))
            level *= 1 - streak
            s.light_levels[len(s.vertices) + i * n + j] = (.109 + .891 * level**.836, .017 + level**1.73, level**2.67)
        rows.append(row)
    s.membrane(rows, ["seam", "frame", "undercoat", "stripe", "light", "light", "light"],
               (x, .253, z), (x, -d, z), ends=("frame", "light"))
    s.light_levels[len(s.vertices) - 1] = (.91, .821, .714)


def spore():
    s = Organism("boss_spore")
    s.palette.update(paint="67323d", panel="884540", stripe="9b5126", frame="562634",
                     seam="3c1b29", undercoat="78372c", ceramic="b87551", light="ffb44b")
    s.light_levels = {}
    # Thick maroon leaves curl around the sacs in a spiral, folding up
    # from the basal wall instead of terminating over the amber surface.
    stations = [(-.594, .491), (-.456, .695), (-.367, .846), (-.267, .956),
                (-.149, .97), (-.036, .932), (.051, .875), (.108, .805), (.115, .739),
                (.037, .624), (-.027, .487), (-.058, .213)]
    n = 56
    rows = []
    for i, (d, r) in enumerate(stations):
        row = []
        for j in range(n):
            a = tau * j / n
            arc = a + .627 * d
            ridge = sin(7 * a + 1.327 + .259 * d)
            radius = r * (1 + .063 * ridge + .032 * cos(3 * a + 1.426 * d))
            p = (radius * cos(arc), -d - .043 * cos(5 * arc), radius * .982 * sin(arc))
            s.pigments[i * n + j] = ("panel" if ridge > 0 else "seam", .33 + .277 * cos(5 * arc + .47 * i))
            row.append(p)
        rows.append(row)
    s.bands(rows, lambda i, j: "frame" if i < 3 or i > 7 else "paint",
            reverse=False, ends=("frame", "seam"))
    fruit(s, -.081, -.022, .409, .287, .461, -.92, .1)
    fruit(s, .411, -.332, .214, .185, .286, .466, 4.427)
    fruit(s, .411, .124, .294, .335, .405, -.673, 2.81)
    fruit(s, .058, .485, .254, .193, .331, .387, .873)
    fruit(s, -.327, .328, .243, .301, .374, -.722, 4.19)
    fruit(s, -.529, -.159, .211, .267, .328, .481, 3.21)
    fruit(s, .018, -.497, .288, .224, .379, .281, 1.762)
    for k in range(7):
        angle = tau * k / 7 + .031 * sin(k * 2)
        path = []
        for i, (r, d, w) in enumerate(((.711, -.391, .078), (.854, -.24, .126),
                                    (.913, -.11, .139), (.883, .041, .137),
                                    (.794, .156, .126), (.661, .202, .086),
                                    (.498, .163, .052), (.431, .024, .033))):
            a = angle + .083 * i + .021 * cos(i + k)
            path.append((r * cos(a), -d + .067 * sin(k * .481 + i * .584), r * sin(a), w))
        s.tendon(curved(path, 2), "paint" if k%2 else "panel", count=12, squash=.788, fluting=.123)
    return s


def membrane():
    s = Organism("boss_membrane")
    s.palette.update(paint="626842", panel="858262", stripe="9c865a",
                     frame="44282c", seam="251e1b", ceramic="b69772")
    n = 48
    profile = [(-.137, .52), (-.061, .671), (.013, .757), (.118, .759), (.237, .714),
               (.34, .689), (.381, .626), (.346, .561), (.21, .412), (.149, .199)]
    rows = []
    for i, (d, r) in enumerate(profile):
        row = []
        for j in range(n):
            a = tau * j / n
            radius = r * (1 + .028 * sin(4 * a + .111 * i) + .021 * sin(9 * a))
            row.append((radius * cos(a), -d - .026 * sin(5 * a + .32 * i), radius * .948 * sin(a)))
            s.pigments[n * i + j] = ("panel", .391 + .35 * cos(6 * a + .31 * i))
        rows.append(row)
    s.bands(rows, ["undercoat", "frame", "paint", "paint", "panel", "paint", "stripe", "frame", "seam"],
            reverse=False, ends=("frame", "seam"))
    lips = {}
    for sign in SIDES:
        folds = []
        for k in range(29):
            t = (k - 14) / 14
            arch = (1 - .943 * t * t)**.52
            cleft = .029 * sin(t * 5.81) + .174 * t + .042 * cos(t * 2.61)
            profile = [(-.182, .025), (-.399, .064), (-.457, .154), (-.446, .224),
                     (-.395, .315), (-.33, .414), (-.271, .549), (-.058, .466), (-.062, .126)]
            row = []
            for j, (y, z) in enumerate(profile):
                base = arch * (.961 - .132 * cos(9.21 * t + .8 * sign))
                wave = .029 * cos(11 * t + sign * 1.61) + .008 * sin(k * 1.77 + j * .481)
                row.append((.609 * t - .103 * sign * z, -.196 + (y + .196) * arch + wave,
                            cleft + sign * base * (z + .018 * sin(k * .779 + j * .355))))
            folds.append(row)
        lips[sign] = folds
        s.bands(folds, lambda i, j: ("seam", "frame", "stripe", "panel", "paint",
                                    "paint", "undercoat", "frame", "seam")[j],
                reverse=sign > 0, ends=("frame", "undercoat"))
    # Loose fibres stretch across the cleft near the points of attachment.
    for k, slip in [(5, 1), (8, -1), (19, 2), (23, 1)]:
        base = Vector(lips[-1][k][2]) + Vector((0, .039, -.018))
        tip = Vector(lips[1][k + slip][2]) + Vector((0, .039, .018))
        path = []
        for i in range(10):
            t = i / 9
            arch = sin(pi * t)
            p = base.lerp(tip, t) + Vector((.018 * cos(k), .049, .003)) * arch
            path.append((*p, .027 - .016 * arch))
        s.tendon(path, "frame" if k < 10 else "stripe", count=8)
    return s


def systole(point, _index):
    """Shorten and twist the ventricles without translating the vessel roots.

    The shader uses the inverse of this transform to keep the epicardial
    texture at the same location during the Godot blend-shape interpolation.
    """
    weight = max(0, min(1, (.53 - point.z) / 1.42))
    weight *= weight * (3 - 2 * weight)
    twist = weight * .18
    x = (point.x * cos(twist) - point.y * sin(twist)) * (1 - .15 * weight)
    y = (point.x * sin(twist) + point.y * cos(twist)) * (1 + .15 * weight)
    return Vector((x - .06 * weight, y, point.z + .22 * weight))


def ventricles(s):
    # The apex leans to the heart's anatomical left, the viewer's right.
    # A longitudinal depression separates the two anterior muscle masses.
    sections = [(-1.018, .311, .011, .045, .061), (-.947, .293, .007, .174, .152),
                (-.81, .227, .009, .328, .257), (-.623, .164, .004, .483, .343),
                (-.374, .098, -.007, .623, .417), (-.181, .054, -.013, .681, .449),
                (-.036, .019, -.011, .704, .468), (.152, -.019, -.004, .698, .456),
                (.241, -.028, .013, .657, .412), (.397, -.044, .026, .498, .33),
                (.493, -.038, .041, .353, .239), (.532, -.021, .059, .172, .147)]
    n = 48
    rows = []
    for i, (z, cx, cy, w, h) in enumerate(curved(sections, 2)):
        row = []
        for j in range(n):
            a = j * tau / n
            u, v = cos(a), sin(a)
            x = cx + w * u
            groove = .078 - .187 * z + .038 * sin(6.67 * z)
            contour = .037 * cos(3 * a - 1.441 * z) + .013 * cos(6 * a + .521 * z)
            furrow = .126 / (1 + ((x - groove) / .092)**2) if v < 0 else 0
            y = cy + h * v * (1 + contour - furrow)
            row.append((x, y, z + .017 * sin(2 * a) * w + .019 * u * w))
            if furrow > .039:
                s.pigments[n * i + j] = ("frame", min(.84, 6 * furrow))
            else:
                s.pigments[n * i + j] = ("panel", .353 + .337 * sin(7 * a + 5 * z))
        rows.append(row)
    s.membrane(rows, "paint", (.317, .011, -1.023), (-.018, .063, .548), ends=("paint", "frame"))


def coronary_branches(s):
    # The arterial tree is projected onto the actual muscle, including the
    # curved interventricular groove. Both ends disappear under the tissue.
    shell = BVHTree.FromPolygons(s.vertices, s.faces)
    def vessel(points, radius, color):
        trace = curved(points, 4)
        path = []
        for i, (x, z) in enumerate(trace):
            p = shell.ray_cast((x, -2, z), (0, 1, 0))[0]
            if p is None:
                raise ValueError(f"Vessel misses myocardium at {x}, {z}")
            t = i / (len(trace) - 1)
            r = radius * (1 - .807 * t)
            inset = .16 - .437 * sin(t * pi)
            if i == 0:
                inset = 1.43
            if i == len(trace) - 1:
                inset = 2.431
            path.append((x, p.y + inset * r, z, r))
        s.tendon(path, color, count=9, fluting=.033, squash=.783)
    vessel([(-.431, .258), (-.321, .223), (-.112, .147), (.019, .094), (.078, -.036),
            (.13, -.23), (.171, -.456), (.219, -.658), (.237, -.861)], .043, "stripe")
    vessel([(-.59, .151), (-.415, .138), (-.224, .081), (-.046, -.035), (.047, -.149),
            (.075, -.357), (.151, -.622), (.221, -.813)], .032, "seal")
    vessel([(-.11, .134), (.078, .178), (.289, .232), (.409, .221), (.599, .167)], .039, "ceramic")
    vessel([(.056, -.022), (.165, -.111), (.301, -.153), (.445, -.278), (.541, -.394)], .029, "stripe")
    vessel([(.131, -.251), (.048, -.316), (-.113, -.38), (-.226, -.49)], .027, "ceramic")
    vessel([(-.329, .121), (-.374, .047), (-.441, -.074), (-.524, -.226)], .024, "frame")
    vessel([(.191, -.427), (.293, -.474), (.369, -.598), (.383, -.709)], .022, "stripe")
    vessel([(-.197, .095), (-.112, -.046), (-.144, -.159), (-.213, -.271)], .021, "ceramic")
    vessel([(.33, .218), (.367, .137), (.538, .047), (.572, -.164)], .018, "frame")


def heart():
    s = Organism("boss_heart")
    s.palette.update(paint="a4343e", panel="701f32", stripe="b8413e", ceramic="bd6d55",
                     undercoat="5c2131", frame="71293b", seal="634058", seam="4a324f")
    s.systole = systole
    ventricles(s)
    coronary_branches(s)
    # The folded atrial appendages overlap the bases of the ventricles.
    s.tendon(curved([(-.27, .217, .097, .152), (-.395, .119, .249, .308),
                     (-.454, -.083, .361, .278), (-.436, -.231, .342, .166),
                     (-.328, -.306, .281, .132), (-.221, -.322, .229, .049)]),
             "frame", count=20, fluting=.119, squash=.87)
    s.tendon(curved([(.29, .294, .209, .117), (.367, .125, .331, .281),
                     (.434, -.076, .383, .258), (.32, -.192, .367, .17), (.199, -.251, .291, .091)]),
             "panel", count=20, fluting=.079, squash=.913)
    # Ascending aorta, arch, descending limb and the three superior branches.
    s.tendon(curved([(-.103, .039, .17, .178), (-.207, -.074, .454, .202),
                     (-.248, -.011, .732, .172), (-.178, .044, .877, .159),
                     (.02, .119, .927, .154), (.195, .19, .823, .152),
                     (.31, .283, .647, .144), (.34, .44, .379, .13),
                     (.284, .708, .061, .101), (.193, .864, -.032, .058)]),
             "stripe", count=22, fluting=.049)
    for x, z, dx in [(-.177, .846, -.152), (-.014, .905, -.032), (.139, .857, .126)]:
        s.tendon(curved([(x, .098, z, .076), (x + .481 * dx, .136, z + .171, .079),
                         (x + dx, .233, z + .277, .061), (x + dx * 1.12, .388, z + .301, .052),
                         (x + dx * 1.14, .644, z + .236, .047), (x + dx * 1.21, .874, z + .19, .029)]),
                 "stripe", count=12, fluting=.064)
    # Pulmonary trunk and caval trunks return to the pericardial bed.
    s.tendon(curved([(-.074, -.201, .134, .117), (-.076, -.327, .324, .159),
                     (-.011, -.325, .494, .146), (.149, -.261, .626, .137),
                     (.353, -.117, .703, .121), (.541, .095, .72, .112),
                     (.659, .32, .66, .103), (.686, .611, .569, .083), (.659, .86, .441, .052)]),
             "seal", count=20, fluting=.054)
    s.tendon(curved([(-.45, -.042, .312, .176), (-.522, -.046, .539, .151),
                     (-.538, .041, .746, .135), (-.611, .257, .86, .118),
                     (-.688, .517, .915, .096), (-.74, .871, .921, .065)]),
             "seam", count=16, fluting=.053)
    s.tendon(curved([(-.503, .074, .217, .136), (-.551, .194, .056, .128),
                     (-.479, .369, -.112, .123), (-.527, .612, -.138, .108),
                     (-.611, .84, -.202, .069)]),
             "seal", count=14, fluting=.037)
    return s


def living_parts():
    yield sac_support()
    yield spore()
    yield membrane()
    yield heart()
