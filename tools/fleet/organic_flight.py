"""Swarm shells and arthropods with shared close and distant silhouettes."""

from math import cos, pi, sin, tau

from build_fleet import SIDES, mix
from flight_panels import Surface
from living_geometry import Organism, brood_shell


def egg(variant, distant=False):
    """Coarser shells sample the same meridians, crests and growth curve."""
    s = brood_shell(f"egg_{variant}" + ("_far" if distant else ""), variant)
    # Six ribs grow from the membrane, bending into both closed poles.
    layout = ((0, .23, .302, .408, .467, .544, .605, .751),
              (0, .276, .383, .449, .493, .545, .614, .721),
              (0, .258, .385, .458, .507, .551, .641, .741))[variant]
    sections = (0, 3 if variant == 2 else 2, 4, 6) if distant else range(8)
    rise = (0, -.14, .021, .791, 1, .811, .146, -.144)
    curvature = (.841, 1.436, .624)[variant]
    depth = (.079, .068, .081)[variant]
    height = (1.237, 1.208, 1.26)[variant]
    step = 2 if distant else 1
    rows = []
    for i in range(step, 24, step):
        t = i / 24
        side, base = sin(pi * t), -cos(pi * t)
        twist = curvature * t + .072 * sin(tau * t)
        row = []
        for lobe in range(6):
            seed = .72 * lobe - 2 * t
            for j in sections:
                a = tau * (lobe + layout[j]) / 6 + twist + .068 * sin(seed)
                keel = rise[j]
                if variant == 2 and j == 3:
                    keel = .431
                r = side * (1 - base * (.086, .11, .195)[variant])
                r *= 1 + .021 * sin(3 * a + 2 * t) + .017 * sin(7 * a)
                extra = depth * keel * side**1.76 * (1 + .074 * cos(a * 2))
                x = (.769 * r + extra) * cos(a) + .044 * base
                y = (.743 * r + extra) * sin(a) + .025 * side * sin(2 * pi * t)
                z = height * base + extra * .32 * base
                h = (.91 if keel > 0 else .476) * (side**.6)
                if j in (1, 2, 6, 7):
                    s.pigments[len(rows) * 6 * len(sections) + len(row)] = ("undercoat", min(h, .52))
                elif j in (3, 4, 5):
                    s.pigments[len(rows) * 6 * len(sections) + len(row)] = ("stripe", h)
                row.append((x, y, z))
        rows.append(row)

    def shell(i, j):
        lobe, index = divmod(j, len(sections))
        if variant == 2 and index == (1 if distant else 3):
            start = 6 + 2 * (lobe % 5)
            if start <= step * (i + 1) < start + 4:
                return "light"
        return "panel" if (lobe + variant) % 3 == 2 else "paint"

    s.membrane(rows, shell, (-.044, 0, -height), (.044, 0, height), ends=("panel", "paint"))
    return s


def eggs():
    for variant in range(3):
        for distant in (False, True):
            yield egg(variant, distant)


def thorax(s, mother, distant):
    """A single plate-bearing integument, from abdomen to mandible roots."""
    count = 16 if distant else 32
    sections = [(-3.42, .077, .091, .207, "undercoat")]
    # A forward-facing lip grows over each intersegmental fold. Unlike a
    # pile of separate ellipsoids, all of the folds share the belly wall.
    tail = [(-3.275, .247, .251, .263), (-2.81, .579, .493, .302),
            (-2.284, .797, .688, .292), (-1.706, .933, .788, .228),
            (-1.084, 1.047, .857, .187), (-.426, 1.086, .873, .157)]
    for i, (y, w, h, z) in enumerate(tail):
        if mother:
            w *= 1 + .269 * sin(pi * i / 5)
            h *= 1 + .174 * sin(pi * i / 5)
            z -= .188 * sin(pi * i / 5)
        sections.append((y - .03, w * .886, h * .927, z, "seam"))
        sections.append((y + .038, w, h, z, "panel"))
        if i < len(tail) - 1:
            sections.append((y + .177, w + .053, h + .027, z, "paint"))
        if not distant and i < len(tail) - 1:
            end = tail[i + 1]
            sections.append((end[0] - .107, mix(w, end[1], .306), mix(h, end[2], .262),
                             mix(z, end[3], .346), "undercoat"))
    sections.extend([(-.024, 1.176, .931, .182, "paint"), (.473, 1.189, .914, .147, "paint"),
                     (.964, 1.104, .856, .139, "panel"), (1.319, .964, .766, .129, "panel"),
                     (1.408, .861, .677, .126, "seam"), (1.524, .912, .712, .128, "panel")])
    eyes = len(sections) + .925
    sections.extend([(1.767, .948, .709, .094, "panel"), (1.998, .881, .651, .07, "panel"),
                     (2.271, .747, .536, .016, "undercoat"), (2.486, .556, .37, -.071, "frame"),
                     (2.654, .356, .223, -.128, "undercoat"), (2.718, .18, .126, -.175, "seam")])
    rows = []
    for i, (y, w, h, z, color) in enumerate(sections):
        row = []
        for j in range(count):
            a = tau * j / count
            crest = .036 * sin(a * 5 + 2.7 * y) + .025 * cos(4 * a - .7 * y)
            lip = .071 * sin(a * 2 + 1.21) + .063 * sin(a)
            x = w * cos(a) * (1 + crest)
            p = y - lip * min(1, w * 1.3)
            height = z + h * sin(a) * (1 + .59 * crest)
            spot = len(s.vertices) + i * count + j
            if sin(a) < .087:
                s.pigments[spot] = ("frame", min(.982, .073 - 1.184 * sin(a) + .019 * sin(4 * y)))
            elif color in ("seam", "undercoat"):
                s.pigments[spot] = ("undercoat", .79 + .137 * cos(a * 7 + y))
            elif y > 1.54:
                s.pigments[spot] = ("frame", min(.9, .47 * (y - 1.54) + .118 * sin(3 * a + y)))
            else:
                s.pigments[spot] = ("panel", .331 + .248 * sin(9 * a + 3 * y))
            row.append((x, p, height))
        rows.append(row)

    def cuticle(i, j):
        a = (j + .5) * tau / count
        y, _, _, _, plate = sections[i]
        if y < -.6 and sin(a) > .978:
            return "panel"
        return "undercoat" if plate == "seam" else "paint"

    s.bands(rows, cuticle, ends=("undercoat", "seam"))
    return Surface(s, rows), eyes


def eye(s, skin, centre, side, distant):
    # Project the socket onto the head. The raised rim surrounds a slightly
    # convex, honey-coloured field of facets inside the surrounding shell.
    arc = skin.n * (.046 if side > 0 else .454)
    n = 10 if distant else 22
    levels = [(1.16, -.057), (1.112, .018), (1, .071), (.905, .056),
              (.876, .021), (.764, .056), (.531, .106), (.201, .136)]
    if distant:
        levels = [levels[k] for k in (0, 2, 4, 6, 7)]
    rows = []
    for idx, (scale, rise) in enumerate(levels):
        ring = []
        for k in range(n):
            a = tau * (k + (idx % 2) * .297) / n
            u = centre + scale * (1.428 * cos(a) - .214 * sin(a))
            v = arc + scale * skin.n * (.064 * sin(a) - .016 * cos(a)) * side
            ring.append(skin.point(u, v, rise))
        rows.append(ring)

    def facet(i, j):
        if i <= (0 if distant else 1):
            return "undercoat"
        if i <= (1 if distant else 3):
            return "seam"
        return "ceramic" if (i * 5 + j * 7) % 23 == 1 else "stripe"

    s.bands(rows, facet, reverse=side < 0, smooth=False, ends=("frame", "stripe"))


def wing(s, side, behind, mother, distant):
    # Span, leading and trailing edges, rise and thickness of each cross section.
    if behind:
        sections = [(.517, -.258, -1.407, .392, .148), (1.04, -.187, -1.661, .544, .096),
                    (1.517, -.223, -1.967, .673, .071), (1.984, -.332, -2.364, .789, .061),
                    (2.43, -.512, -2.581, .907, .054), (2.826, -.756, -2.631, .911, .047),
                    (3.174, -.972, -2.551, .875, .042), (3.416, -1.115, -2.184, .769, .029),
                    (3.52, -1.286, -1.821, .649, .025), (3.559, -1.479, -1.573, .592, .012)]
    else:
        sections = [(.49, 1.439, -.143, .401, .142), (1.019, 1.766, -.105, .661, .126),
                    (1.387, 1.842, -.097, .835, .107), (1.946, 1.933, -.179, 1.049, .088),
                    (2.408, 1.957, -.277, 1.179, .073), (2.937, 1.812, -.364, 1.235, .061),
                    (3.43, 1.582, -.31, 1.173, .049), (3.795, 1.335, -.067, 1.013, .039),
                    (4.072, 1.049, .237, .904, .029), (4.151, .676, .572, .807, .012)]
    samples = [(0, .009), (.018, .812), (.046, .996), (.071, .607), (.18, .731),
               (.194, .859), (.221, .766), (.368, .674), (.571, .551), (.723, .428),
               (.893, .284), (.985, .113), (1, -.089), (.92, -.162), (.681, .021),
               (.431, -.033), (.21, -.236), (.076, -.626), (.019, -.618)]
    if distant:
        samples = [samples[i] for i in (0, 2, 3, 5, 6, 8, 10, 12, 14, 16, 18)]
    else:
        # Refine the wing tip where the leading and trailing arcs converge.
        midpoints = sections[:5]
        for i in range(5, 9):
            a, b, c, d = sections[i - 1], sections[i], sections[i + 1], sections[min(9, i + 2)]
            midpoints.extend((b, tuple((-q + 9 * r + 9 * u - v) / 16 for q, r, u, v in zip(a, b, c, d))))
        sections = midpoints + [sections[-1]]
    rows = []
    for x, fore, aft, z, thick in sections:
        if mother:
            x *= .824 if behind else .774
            z *= .823
            thick *= 1.473
        row = []
        for j, (c, v) in enumerate(samples):
            pp = mix(fore, aft, c)
            height = z + thick * v + (.046 * sin(c * pi) - .021 * c) * min(x, fore - aft)
            mark = len(s.vertices) + len(rows) * len(samples) + j
            if .2 < c < .94:
                s.pigments[mark] = ("panel", .19 + .161 * sin(5 * pp + x))
            row.append((side * x, pp, height))
        rows.append(row)

    def membrane(i, j):
        if j in ((0, 3) if distant else (0, 5)):
            return "stripe"
        if not i or j in ((6, 7, 10) if distant else (1, 11, 12, 17, 18)):
            return "undercoat"
        return "membrane"

    s.bands(rows, membrane, reverse=side < 0, ends=("frame", "undercoat"))
    if distant:
        return
    skin = Surface(s, rows, reverse=side < 0)
    # All veins follow the camber and become flush with the wing at the
    # trailing edge. Secondary branches leave from the parent vein.
    def vein_point(u, v, depth):
        return skin.point(u + max(0, u - 5), v, depth)

    for k in range(4):
        start = 1.22 + k * 1.617
        x = [start, start + .439, start + .741, start + .905, start + 1.061, start + 1.193]
        path = []
        for i in range(11):
            u = mix(x[i // 2], x[min(5, i // 2 + 1)], (i % 2) * .5)
            path.append((*vein_point(u, 5 + i * .5, -.002), mix(.025, .006, i / 10)))
        s.tendon(path, "stripe", count=6, squash=.719)
        if k in (0, 2):
            s.tendon([path[4], (*vein_point(x[3] + .372, 8.056, -.002), .015),
                      (*vein_point(x[4] + .598, 9.12, -.004), .009),
                      (*vein_point(x[5] + .701, 10.213, -.005), .006)],
                     "undercoat", count=5)


def insect(mother=False, distant=False):
    s = Organism("hive_mother_far" if distant else "hive_mother" if mother else "insect")
    s.palette.update(membrane="4b5a60", stripe="795332", ceramic="b68f51")
    if mother:
        s.palette.update(paint="768058", panel="66734a", frame="654653", membrane="58624a",
                         stripe="89633e")
    skin, centre = thorax(s, mother, distant)
    for side in SIDES:
        eye(s, skin, centre, side, distant)
        hook = [(.468, 2.163, -.136, .17), (.729, 2.403, -.194, .215),
                (.899, 2.612, -.241, .222), (.978, 2.789, -.289, .162),
                (.961, 2.923, -.291, .137), (.912, 3.077, -.264, .128),
                (.793, 3.249, -.192, .091), (.637, 3.406, -.105, .048),
                (.437, 3.504, -.034, .007)]
        if mother:
            hook = [(x * .744, y, z - .317 * sin(i * pi / 8), r * 1.04)
                    for i, (x, y, z, r) in enumerate(hook)]
        s.tendon([(x * side, y, z, r) for x, y, z, r in hook],
                 ["seam", "panel", "paint", "undercoat", "frame", "stripe", "stripe", "ceramic"],
                 count=6 if distant else 12, fluting=.083)
    for side in SIDES:
        for behind in (False, True):
            wing(s, side, behind, mother, distant)
    if mother:
        # The brood guardian faces the pilot from the reverse axial rig.
        s.vertices = [(-.49 * x, -.49 * y, .49 * z) for x, y, z in s.vertices]
    return s


def swarm():
    yield insect()
    yield insect(mother=True)
    yield insect(mother=True, distant=True)
