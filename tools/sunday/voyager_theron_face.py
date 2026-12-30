"""09 · Theron Vance. Portrait dimensions are in mm about the helmet hinge."""

from math import ceil, cos, exp, hypot, pi, sin, sqrt, tau


UMBER, SKIN, CREASE, HAIR, SCLERA, IRIS, ROSE, PALE = 0, 3, 6, 7, 8, 9, 10, 11
EYES = ((-41, 11), (41, 13))
GLOBE_DEPTH, RADIUS, HALF_EYE = 95, 31, 23.5


def _point(z, x, depth, h):
    return x / 1000, -depth / 1000, z + h / 1000


# Elevation, half breadth, depth at midline, temple and occiput.
_HEAD = (
    (-117, 16, 86, 61, 36), (-112, 33, 102, 45, 5), (-104, 48, 110, 32, -25),
    (-92, 60, 113, 19, -52), (-77, 75, 110, 13, -75), (-55, 82, 111, 10, -87),
    (-32, 87, 112, 8, -96), (-12, 92, 111, 6, -102), (6, 93, 110, 5, -105),
    (29, 91, 112, 6, -106), (51, 93, 112, 7, -104), (72, 91, 109, 7, -98),
    (91, 86, 104, 6, -90), (111, 75, 91, 3, -78), (127, 58, 71, 1, -60),
    (139, 37, 44, 0, -38), (144, 12, 15, 0, -14),
)


def _section(h):
    for a, b in zip(_HEAD, _HEAD[1:]):
        if h <= b[0]:
            t = (h - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _HEAD[-1][1:]


def _width(w, x, h):
    # Contracture pulls the right mandibular angle in and up.
    if x > 0:
        return w - 12 * exp(-((h + 68) / 25)**2) - 4 * exp(-((h + 28) / 17)**2)
    return w


def _depth(x, h):
    w, front, side, _ = _section(h)
    u = abs(x)
    span = sqrt(max(0, 1 - (u / _width(w, x, h))**3.2))

    def mound(cx, ch, rx, rh):
        return exp(-((x - cx) / rx)**2 - ((h - ch) / rh)**2)

    def pair(cx, ch, rx, rh):
        return exp(-((u - cx) / rx)**2 - ((h - ch) / rh)**2)

    brow = 31 + .22 * min(u, 47) - .36 * max(0, u - 47)
    orbit = (12 * pair(36, brow, 35, 11) + 6 * pair(7, 29, 10, 17)
             + 12 * pair(64, 8, 17, 28) - 5 * pair(40, 12, 22, 12)
             - 6 * mound(41, 40, 8, 14) + 5 * mound(53, 47, 12, 9))
    bridge = -3.8 * exp(-((h + 1) / 16)**2) + 1.5 * exp(-((h + 23) / 10)**2)
    nose = (18 * mound(bridge, -7, 11.5, 39) + 13 * mound(2, -23, 14, 11)
            + 10 * pair(14, -27, 7, 7) - 2.5 * pair(9, -32, 4, 3))
    fold = 22 + .59 * max(0, -h - 30)
    cheek = (14 * mound(-49, -13, 26, 19) + 16 * mound(47, -8, 22, 15)
             - 7 * pair(61, -45, 17, 21) - 7 * mound(50, -32, 12, 20)
             - 3.2 * pair(fold, -45, 3.8, 16) + 4 * pair(fold + 9, -42, 10, 17))
    mouth = (9 * mound(-2, -53, 35, 24) + 2.6 * pair(5, -42, 3, 8)
             + 5 * mound(30, -46, 10, 11) - 3 * mound(-2, -69, 23, 5)
             + 8 * mound(-5, -89, 29, 16) - 2 * mound(-4, -92, 4, 7))
    return side + span * (front - side + orbit + nose + cheek + mouth)


def _skin(z, x, h, lift=0):
    return _point(z, x, _depth(x, h) + lift, h)


def _head(s, z):
    rows = []
    heights = ([-117, -112, -108, -104] + list(range(-100, 81, 3))
               + [86, 91, 98, 105, 111, 119, 127, 134, 139, 144])
    for h in heights:
        w, _, side, back = _section(h)
        row = []
        for j in range(-40, 41):
            t = j / 40
            x = _width(w, t, h) * t * (1.08 - .08 * t*t)
            row.append(_skin(z, x, h))
        for j in range(1, 24):
            a = pi * j / 24
            x = _width(w, cos(a), h) * cos(a)
            row.append(_point(z, x, side + (back - side) * sin(a), h))
        rows.append(row)
    s.rings(rows, SKIN)


def _samples(path):
    for a, b in zip(path, path[1:]):
        steps = ceil(hypot(b[0] - a[0], b[1] - a[1]) / 2)
        for j in range(steps):
            yield tuple(u + (v - u) * j / steps for u, v in zip(a, b))
    yield path[-1]


def _trace(s, z, path, tile=UMBER, width=.55, lift=.34):
    s.line([_skin(z, x, h, lift) for x, h in _samples(path)], width / 1000, tile, .0001, n=5)


def _scar(s, z, path):
    # Unequal banks of shiny, puckered collagen either side of a narrow darker seam.
    profile = ((-1, -.65), (-.68, 1.7), (-.37, 2.9), (-.16, 1.7),
               (-.04, 1.5), (.28, 3.1), (.53, 1.55), (.79, 1.9), (1, -.5))
    rows = []
    for x, h, width in _samples(path):
        row = []
        for k, (u, lift) in enumerate(profile):
            offset = u + .049 * sin(.78*h + 1.8*k)
            d = .45 + lift * min(1, width / 5) * (.88 + .2 * cos(.62*h + k))
            row.append(_skin(z, x + width * offset, h, d))
        rows.append(row)
    for j, tile in enumerate((SKIN, SKIN, PALE, ROSE, PALE, SKIN, PALE, SKIN)):
        s.rings([row[j:j+2] for row in rows], tile, close=False)


def _contracture(s, z):
    _scar(s, z, [(34, 25, .5), (36, 32, 4), (41, 39, 6), (43, 46, 7),
                 (50, 55, 5), (48, 61, 3), (55, 71, 2.5), (59, 81, .3)])
    _scar(s, z, [(31, -93, .4), (44, -78, 3.5), (45, -71, 6), (42, -63, 4),
                 (36, -54, 6), (37, -47, 4), (45, -40, 8), (46, -34, 12),
                 (53, -24, 13), (52, -17, 8), (58, -11, 9), (60, -3, 4), (57, 3, .4)])
    for path in (
        [(46, 50), (56, 53), (66, 60), (72, 62)], [(36, 36), (30, 47), (29, 56)],
        [(59, -10), (68, -6), (76, 4)], [(47, -19), (39, -23), (32, -23)],
        [(58, -28), (69, -22), (72, -19)], [(53, -35), (61, -37), (69, -35)],
        [(43, -39), (40, -31), (32, -28)], [(39, -54), (54, -56), (61, -60)],
        [(43, -66), (36, -73), (26, -75)], [(46, -72), (53, -78), (52, -85)],
    ):
        _trace(s, z, path, PALE, 1.15, .75)


def _mouth(s, z):
    rows = [[] for _ in range(8)]
    for j in range(-22, 23):
        t = j / 22
        x = 33*t - 1
        f = (1 - .99*t*t)**.62
        cupid = exp(-((abs(t) - .28) / .19)**2)
        seam = -55 + 1.2*cupid + 5.6*max(t, 0)**3 - 4.5*min(t, 0)**2
        for row, (h, d) in zip(rows, (
            (-8, -.6), (-5.2, 4.2), (-2.3, 5.1), (-1.1, 3.7),
            (1.1, 3.7), (2, 5), (3.8, 3.8), (5.3 + 1.6*cupid, -.6),
        )):
            row.append(_skin(z, x, seam + h*f, .4 + d*f))
    for j, tile in enumerate((SKIN, SKIN, ROSE, CREASE, HAIR, HAIR, SKIN)):
        s.rings(rows[j:j+2], tile, close=False)
    _trace(s, z, [(-33, -59), (-36, -61), (-37, -68)], CREASE, .85)
    _trace(s, z, [(30, -50), (35, -47), (40, -44)], CREASE, 1)
    _trace(s, z, [(-16, -68), (-6, -69), (6, -69), (16, -67)], HAIR, .65)
    for side in (-1, 1):
        _trace(s, z, [(side*x, h) for x, h in ((19, -28), (22, -34), (30, -41), (35, -51))])
        _trace(s, z, [(side*x, h) for x, h in ((6, -32), (10, -30), (15, -30), (18, -32))],
               CREASE, 1.65, .65)
        _trace(s, z, [(side*x, h) for x, h in ((20, -31), (21, -26), (19, -22))], HAIR, .72)


def _brows(s, z):
    for side in (-1, 1):
        if side < 0:
            arches = [[(12, 31, 1), (16, 32, 4), (28, 35, 5.1), (44, 41, 4.5),
                       (56, 40, 3.6), (67, 36, 2.4), (77, 29, .2)]]
        else:
            arches = [[(12, 32, 1), (19, 33, 4), (27, 37, 4.5), (35, 38, 1)],
                      [(49, 44, .5), (54, 44, 3), (61, 42, 3.5), (72, 37, 1.6), (77, 31, .2)]]
        for arc in arches:
            points = list(_samples(arc))[::side]
            s.rings([[_skin(z, side*x, h + v*r, d*r + .5) for x, h, r in points]
                     for v, d in ((-1, 0), (-.56, .6), (.25, .83), (1, 0))], HAIR, close=False)
            for j, (x, h, r) in enumerate(points):
                if r > 1.5:
                    a = _skin(z, side*x, h - .72*r, .48*r + .6)
                    b = _skin(z, side*(x+2), h + .1*r, .85*r + .6)
                    c = _skin(z, side*(x+4), h + r*(1.18 + .32*sin(j)), 1)
                    s.line([a, b, c], .00053, PALE if j % 8 == 3 else CREASE, .00012, n=5)


def _weather(s, z):
    for path in (
        [(-52, 63), (-32, 67), (-11, 65), (3, 66), (19, 64), (34, 66)],
        [(-43, 57), (-24, 59), (-5, 57), (8, 58), (28, 56)],
        [(-31, 48), (-20, 50), (-12, 48)], [(-6, 33), (-8, 42), (-14, 53)],
        [(5, 36), (8, 45), (7, 51)], [(-62, 15), (-71, 18), (-79, 24)],
        [(-64, 10), (-73, 8), (-79, 9)], [(-63, 7), (-70, 3), (-75, -3)],
        [(63, 19), (70, 24), (74, 26)], [(63, 14), (71, 14), (78, 11)],
        [(-23, -1), (-34, -8), (-47, -10), (-57, -7), (-64, -2)],
        [(-30, -10), (-42, -14), (-53, -12)], [(20, 1), (29, -6), (41, -8), (51, -5)],
        [(-43, -55), (-45, -64), (-41, -77)], [(-5, -87), (-4, -92), (-6, -95)],
    ):
        _trace(s, z, path)
    for j in range(126):
        h = -98 + (j*17 % 57) + sin(j*3.2)
        x = (j*43 % 135) - 69 + 1.8*cos(j*1.2)
        if abs(x) > _width(_section(h)[0], x, h) - 9 or (h > -72 and abs(x) < 42):
            continue
        if x > 23 and h > -88:
            continue
        _trace(s, z, [(x, h), (x + .028*x, h - 1.7 - .6*sin(j))], PALE if j % 6 == 0 else HAIR, .32)


def _globe(z, eye, u, v, lift=0):
    depth = GLOBE_DEPTH + sqrt((RADIUS + lift)**2 - u*u - v*v)
    return _point(z, eye[0] + u, depth, eye[1] + v)


def _opening(side, t, fraction):
    # t runs from the tear duct to the temple. The scar lifts one outer canthus.
    lean = 1.4*t + (3.1*max(t, 0)**2 if side > 0 else 0)
    top = (11.8 if side > 0 else 10.2) + 1.1*t
    bottom = 10 if side > 0 else 9
    return lean + fraction * (top if fraction > 0 else bottom) * max(0, 1 - t*t)**.72


def _eye(s, z, eye):
    side = 1 if eye[0] > 0 else -1
    rim = []
    for upper in (True, False):
        rows = [[] for _ in range(6)]
        for j in range(25):
            a = pi*j/24 + (0 if upper else pi)
            u = HALF_EYE * cos(a)
            v = _opening(side, side*cos(a), 1 if upper else -1)
            if j < 24:
                rim.append((u, v))
            edge = GLOBE_DEPTH + sqrt(RADIUS**2 - u*u - v*v)
            for row, (r, roll, blend) in zip(rows, (
                (0, 1.1, 0), (1.35, 2.1, 0), (3.2, 2.4, .12),
                (5.4, .8, .46), (7.4, 1, .78), (10, -.8, 1),
            )):
                x = eye[0] + u + r*cos(a)
                h = eye[1] + v + r*sin(a)*(1.19 if upper else 1)
                row.append(_point(z, x, edge + roll + blend*(_depth(x, h) - edge), h))
        s.rings(rows[:2][::-1], CREASE if upper else ROSE, close=False)
        s.rings(rows[:0:-1], SKIN, close=False)
        if upper:
            s.line(rows[3][4:-3], .00056, HAIR, .00015, n=5)
    s.rings([[_globe(z, eye, u*r, v*r) for u, v in rim]
             for r in (1, .9, .8, .7, .6, .5, .4, .3, .2, .1, .01)], SCLERA)
    _vessels(s, z, eye, side)


def _vessels(s, z, eye, side):
    # Branches share nodes; fractional heights keep the capillaries inside the lids.
    network = (
        ((.98, .1), (.87, .15), (.78, .32), (.67, .23), (.58, .4), (.46, .38), (.38, .51)),
        ((.78, .32), (.75, .56), (.65, .69), (.62, .83)),
        ((.58, .4), (.51, .59), (.4, .69)),
        ((.96, -.36), (.87, -.34), (.77, -.16), (.68, -.24), (.6, -.09), (.48, -.16), (.39, -.05)),
        ((.77, -.16), (.72, -.46), (.6, -.57), (.55, -.73)),
        ((.68, -.24), (.57, -.29), (.46, -.46), (.37, -.47)),
        ((.85, -.9), (.76, -.77), (.7, -.82), (.59, -.76), (.49, -.86)),
    )
    for bank in (-1, 1):
        for j, branch in enumerate(network):
            points = []
            for t, f in branch:
                t *= bank
                f += .075*sin(17*t + side*2 + bank)
                v = _opening(side, t, f)
                points.append(_globe(z, eye, side*HALF_EYE*t, v, .12))
            s.line(points, .00041 if j in (0, 3) else .00026, ROSE, .000085, n=5)


def _iris(s, z, index, eye):
    s.group("Iris%d" % index, _point(z, eye[0], GLOBE_DEPTH, eye[1]))

    def disc(tile, radii, lift, x=0, h=0, n=32):
        rows = []
        for r in radii:
            rows.append([_globe(z, eye, x + r*cos(tau*j/n), h + r*sin(tau*j/n), lift)
                         for j in range(n)])
        s.rings(rows, tile)

    disc(IRIS, (8.8, 7.3, 5.5, 3, .2), .63)
    disc(HAIR, (7.3, 6.1, 4.6, 3, .2), .74)
    for j in range(15):
        a = tau*j/15
        s.rings([[_globe(z, eye, r*cos(a+b), r*sin(a+b), .82) for b in (-w, w)]
                 for r, w in ((7.1, .028), (5.1 + .45*sin(j), .1))], UMBER, close=False)
    disc(IRIS, (4.95, 3.5, 1.8, .15), .92)
    disc(SCLERA, (1.35, .15), 1.15, -2.7, 3.4, 12)
    disc(PALE, (.56, .1), 1.06, 3.8, -2.6, 8)


def build(s, z):
    """Yaw Iris0 and Iris1 about local Blender Z by up to ±14 degrees."""
    s.group("Portrait", (0, 0, z))
    _head(s, z)
    _contracture(s, z)
    _mouth(s, z)
    _brows(s, z)
    _weather(s, z)
    for eye in EYES:
        _eye(s, z, eye)
    for i, eye in enumerate(EYES):
        _iris(s, z, i, eye)
