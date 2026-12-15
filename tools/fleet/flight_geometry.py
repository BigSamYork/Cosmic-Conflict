"""Section lofts shared by the spacecraft, station hardware and fitted equipment.

Sections run aft to forward along +Y. Up is +Z. The paint on a panel is
assigned to faces of that panel, including the bevel and its recessed joints.
"""

from math import cos, sin, tau

from build_fleet import Skin, mix, signed_power
from flight_panels import Surface


def ellipse(count, power=1.0):
    def ordinate(x):
        return signed_power(x, power) if abs(x) > 1e-7 else 0

    return [(ordinate(cos(tau * i / count)), ordinate(sin(tau * i / count))) for i in range(count)]


def section(quadrant):
    """Reflect a quadrant from the starboard centre line to the crown."""
    top = list(quadrant) + [(-x, z) for x, z in quadrant[-2::-1]]
    return top + [(x, -z) for x, z in top[-2:0:-1]]


# Rounded shoulders blend into flatter pressure hull sides and deck.
CHINE = section([(1, 0), (1, .30), (.99, .46), (.95, .56), (.69, .88),
                 (.59, .96), (.49, .99), (.26, 1), (0, 1)])
OCTAGON = section([(1, 0), (1, .46), (.97, .53), (.58, .96), (.51, 1), (0, 1)])


class Airframe(Skin):
    def __init__(self, name, livery):
        super().__init__(name, livery)
        self.palette.update(frame="303b43", seam="1c242b", steel="909c9c",
                            ceramic="c2c1b5", copper="997155")

    def bands(self, rows, color, reverse=True, caps=True, smooth=True, ends=None):
        """Continuous skin with optional per-strip or per-face finishes."""
        if "panel" not in self.palette:
            base = bytes.fromhex(self.palette["paint"])
            self.palette["panel"] = bytes(int(c * .895) for c in base).hex()
            self.palette["undercoat"] = bytes(int(c * .74) for c in base).hex()
        k = len(self.faces)
        n = len(rows[0])
        assert n >= 3 and all(len(row) == n for row in rows)
        fixed = isinstance(color, str)
        self.rows(rows, color if fixed else "paint", reverse=reverse, caps=caps, smooth=smooth)
        if not fixed:
            for i in range(len(rows) - 1):
                for j in range(n):
                    self.finishes[k + i * n + j] = color(i, j) if callable(color) else color[i]
        if caps:
            self.finishes[-2:] = ends or (self.finishes[k], self.finishes[-3])

    def loft(self, sections, color="paint", *, at=(0, 0, 0), profile=CHINE, axis="y",
             caps=True, smooth=True, ends=None, joints=(), bow=None, stern=None):
        """(fore, half beam, half depth, rise, optional lateral shift).

        A joint folds the skin down to a narrow gasket at a section. The
        adjacent panels and their rims share vertices with that gasket.
        """
        origins = tuple(at)
        plane = {"y": (1, 0, 2), "x": (0, 1, 2), "z": (2, 0, 1)}[axis]
        f, a, b = plane
        rows, original, stripes = [], [], []
        points = [tuple(p) if len(p) == 5 else (*p, 0) for p in sections]

        def section_row(p, scale=1):
            y, w, h, z, x = p
            row = []
            for u, v in profile:
                vertex = list(origins)
                vertex[f] += y
                vertex[a] += x + w * u * scale
                vertex[b] += z + h * v * scale
                row.append(vertex)
            return row

        def add(p, band, scale=1):
            rows.append(section_row(p, scale))
            stripes.append(band)

        for i, p in enumerate(points):
            if i not in joints:
                add(p, i)
                original.append(rows[-1])
                continue
            original.append(section_row(p))
            half_gap = min(p[1], p[2]) * .014
            for neighbor, seq in ((i - 1, [(1.7, 1, i - 1), (.55, .986, "seam")]),
                                  (i + 1, [(.55, .986, i), (1.7, 1, i)])):
                q = points[neighbor]
                step = min(.09, half_gap / max(.0001, abs(q[0] - p[0])))
                for offset, scale, band in seq:
                    add([mix(v, w, step * offset) for v, w in zip(p, q)], band, scale)

        def surface(i, j):
            k = stripes[i]
            if isinstance(k, str):
                return k
            if callable(color):
                return color(k, j)
            return color if isinstance(color, str) else color[k]

        first_face = len(self.faces)
        self.bands(rows, surface, reverse=axis == "y", caps=caps, smooth=smooth, ends=ends)
        cap = len(self.faces) - 2
        for k, closure in enumerate((stern, bow)):
            if closure:
                assert caps and axis == "y"
                depth, face, lip = closure
                self._end_plate(cap + k, depth if k == 0 else -depth, face, lip)
        return Surface(self, original, axis == "y", first_face=None if joints else first_face)

    def _end_plate(self, face, depth, panel, lip):
        """Fold the original perimeter into a bevel, lip and recessed seal.

        Depth is measured into the casting. Keep the finished end inside
        the previous bounds, including the crease at the back of the lip.
        """
        ring = self.faces[face]
        points = [self.vertices[v] for v in ring]
        cx, cy, cz = (sum(values) / len(ring) for values in zip(*points))
        for w, h, d, finish in ((.951, .911, .22, lip), (.878, .791, .22, "frame"),
                                (.812, .691, .74, "seal"), (.767, .638, 1, lip)):
            loop = tuple(range(len(self.vertices), len(self.vertices) + len(ring)))
            self.vertices.extend((mix(cx, x, w), cy + depth * d, mix(cz, z, h)) for x, _, z in points)
            for j in range(len(loop)):
                self.face((ring[j - 1], ring[j], loop[j], loop[j - 1]), finish, False)
            ring = loop
        self.faces[face] = ring
        self.finishes[face] = panel

    def block(self, at, half, color, inset=.16, rim=None):
        """Clipped corners and a shallow bevel around a service cover."""
        w, l, h = half
        d = min(w, l, h * 2) * inset
        margin = min(w, l) * inset
        corners = section([(1, 0), (1, 1 - margin / l), (1 - margin / w, 1), (0, 1)])
        self.loft([(-h, w - d, l - d, 0), (-h + d, w, l, 0),
                   (h - d, w, l, 0), (h, w - d, l - d, 0)],
                  [rim or color, color, rim or color], at=at, axis="z", profile=corners,
                  ends=(color, color))

    def barrel(self, at, stations, colors, *, axis="y", count=24, **opts):
        return self.loft([(y, r, r, 0) for y, r in stations], colors, at=at, axis=axis,
                         profile=ellipse(count), **opts)

    def fuselage(self, sections, *, at=(0, 0, 0), color="paint", trim="frame",
                 stripe=(), bands=None, joints=(), profile=CHINE, ends=None, bow=None, stern=None):
        """Ventral skids, painted chines and an unbroken dorsal pressure shell."""
        def skin(i, j):
            if bands and i in bands:
                return bands[i]
            angle = (j + .5) / len(profile)
            if .635 < angle < .865:
                return trim
            if i in stripe and (.036 < angle < .096 or .404 < angle < .464):
                return "stripe"
            if .60 < angle < .635 or .865 < angle < .90:
                return "alloy"
            return color

        return self.loft(sections, skin, at=at, profile=profile, joints=joints,
                         ends=ends, bow=bow, stern=stern)

    def foil(self, side, stations, color="paint", *, edge="alloy", accent="stripe",
             root=0, tip=0, lamp=True, bands=None, fin=False, lens=(3, 4, 5)):
        """Closed wing with a rounded leading edge and positive tip chord.

        Each section gives span, leading edge, trailing edge, rise and
        thickness. For a vertical fin, span means height and rise is cant.
        """
        path = [(0, .01), (.008, .26), (.026, .48), (.055, .65), (.088, .78),
                (.15, .9), (.29, 1), (.4, .99), (.56, .88), (.66, .78),
                (.72, .71), (.73, .68), (.745, .69), (.9, .40), (.988, .18), (1, .1),
                (1, -.08), (.96, -.16), (.742, -.38), (.728, -.39), (.71, -.43),
                (.53, -.56), (.28, -.65), (.12, -.61), (.045, -.40), (.012, -.23)]
        rows = []
        for span, lead, trail, rise, thick in stations:
            assert lead > trail and thick > 0
            if fin:
                rows.append([(side * (rise + thick * z), mix(lead, trail, c), span) for c, z in path])
            else:
                rows.append([(side * span, mix(lead, trail, c), rise + thick * z) for c, z in path])

        def metal(i, j):
            if lamp and i == len(rows) - 2 and j in lens:
                return "red" if side < 0 else "green"
            if j in (0, 1, 24, 25):
                return edge
            if j in (10, 15, 18):
                return "frame"
            if i < root or i >= len(rows) - 1 - tip:
                return "alloy"
            if bands and i in bands:
                return bands[i]
            if j == 3:
                return accent
            if j in (13, 14, 16, 17):
                return "alloy" if fin else "frame"
            return color

        self.bands(rows, metal, reverse=(side < 0) != fin, ends=("frame", "alloy"))
        return Surface(self, rows, reverse=(side < 0) != fin)

    def grille(self, at, half, slots=5, slope=0):
        """Louvres cut into a common bed, with approximate local deck slope."""
        x, y, z = at
        w, length, h = half
        start = len(self.vertices)
        self.block(at, half, "seal", .23, "alloy")
        for k in range(slots):
            l = length * .84 / slots
            centre = y + (k - .5 * (slots - 1)) * 2 * l
            self.loft([(-.8 * l, .83 * w, .33 * h, .8 * h),
                       (-.6 * l, .87 * w, .50 * h, .97 * h),
                       (.3 * l, .87 * w, .38 * h, .86 * h),
                       (.6 * l, .82 * w, .21 * h, .74 * h)],
                      ["alloy", "frame", "seal"], at=(x, centre, z), profile=OCTAGON)
        if slope:
            for i in range(start, len(self.vertices)):
                self.vertices[i][2] += (self.vertices[i][1] - y) * slope

    def flying_wing(self, sections, profile, finish, *, smooth=True):
        """One continuous wing and centre body, from port to starboard.

        The chord profile may be a function of station, allowing a vent
        or a drive fairing to be cut into the same mesh as the lifting skin.
        Return outward-facing panel coordinates for both half-spans.
        """
        assert sections[0][0] == 0
        halves = {}
        for side in (-1, 1):
            rows = []
            for i, (x, lead, trail, z, h) in enumerate(sections):
                assert lead > trail and h > 0
                path = profile(i) if callable(profile) else profile
                rows.append([(side * x, mix(lead, trail, c), z + h * v) for c, v in path])
            halves[side] = Surface(self, rows, side < 0)

        span = len(sections) - 1

        def material(i, j):
            return finish((-1 if i < span else 1), (span - i - 1 if i < span else i - span), j)

        self.bands(halves[-1].rows[:0:-1] + halves[1].rows, material,
                   reverse=False, smooth=smooth, ends=("frame", "frame"))
        return halves

    def duct(self, mouth, size, *, color="paint", lip="alloy", lining="rubber", vanes=0):
        """Blend a recessed, bevelled intake back into a shoulder."""
        w, length, h = size
        first = len(self.faces)
        self.loft([(-length, .60 * w, .53 * h, -.21 * h),
                   (-length * .78, .81 * w, .74 * h, -.19 * h),
                   (-length * .34, w, .97 * h, -.11 * h),
                   (-length * .081, .98 * w, h, 0),
                   (0, .933 * w, .97 * h, 0),
                   (0, .863 * w, .752 * h, 0),
                   (-length * .062, .829 * w, .625 * h, 0),
                   (-length * .29, .716 * w, .519 * h, 0)],
                  ["frame", color, color, lip, "steel", "frame", "seal"], at=mouth,
                  profile=OCTAGON, ends=("frame", lining))
        if length < 0:
            self.faces[first:] = [face[::-1] for face in self.faces[first:]]
        x, y, z = mouth
        for i in range(vanes):
            offset = (i - (vanes - 1) * .5) * 1.28 / vanes
            self.block((x + w * offset, y - length * .236, z),
                       (w * .155 / vanes, abs(length) * .116, h * .504), "frame", .31, "alloy")

    def cockpit(self, at, size, *, framed=True, faceted=False, panes=False, rake=0, sill=15):
        """Aft fairing, glazing, bridge ribs and sill share one mould line."""
        x, y, z = at
        w, length, h = size
        if faceted:
            edge = [(1, -.07), (1, .16), (.97, .22), (.95, .48), (.92, .54),
                    (.57, .93), (.52, .98), (.42, 1), (0, 1)]
        else:
            edge = [(1, -.07), (.997, .07), (.968, .21), (.905, .44), (.81, .66),
                    (.68, .82), (.48, .93), (.25, .985), (0, 1)]
        edge += [(-u, v) for u, v in edge[-2::-1]] + [(-.80, -.36), (.80, -.36)]
        stations = [
            (-1.04, .56, .48), (-.94, .75, .68), (-.75, .91, .88),
            (-.68, .95, .93), (-.63, .96, .94), (-.60, .955, .935),
            (-.32, .996, .997), (-.04, 1, 1), (.055, .997, .991),
            (.085, 1, .99), (.14, .995, .982), (.168, .986, .969),
            (.38, .929, .86), (.67, .811, .595), (.83, .71, .411),
            (.9, .64, .291), (.945, .605, .211), (.985, .56, .115), (1, .54, .06),
        ]
        rows = [[(x + w * r * u, y + length * t, z + h * a * v + rake * max(t, 0)**2)
                 for u, v in edge]
                for t, r, a in stations]

        def glazing(i, j):
            if j >= 16 or i < 3 or i > sill:
                return "frame"
            if j in (0, 15):
                return "steel"
            if i in (3, sill) or j in (1, 14):
                return "seal"
            if framed and i in (8, 9, 10):
                return "alloy" if i == 9 else "seal"
            if panes and j in (3, 5, 10, 12):
                return "frame"
            return "glass"

        self.bands(rows, glazing, smooth=not faceted, ends=("frame", "frame"))

    def drive(self, outlet, r, length, *, color="paint", accent="stripe", sides=32,
              intake=True, body=.91, port_lamp=None, flare=1.0, active=True, door=.037,
              taper=False, door_wrap=1):
        """One turned casing from recessed exhaust well to inlet centre.

        The flare sits at the specified outlet. Both collars, the exhaust
        vanes and the inner wall use the same skin, with no hovering rings.
        """
        x, aft, z = outlet
        assert length >= r * 1.8
        bevel = min(.04 * length, .085 * r)
        profile = [
            (.30 * r, .11), (.31 * r, .26), (.265 * r, .32), (.30 * r, .41),
            (.26 * r, .52), (.22 * r, .50), (0, .54), (-.055 * r, .627),
            (-.085 * r, .661), (-.085 * r, .711), (-.038 * r, .752), (.24 * r, .758),
            (.31 * r, .795), (.33 * r, .855), (.36 * r, .878),
            (.45 * r, .87), (.48 * r, .83), (.53 * r, .82),
            (.54 * r + bevel, .88), (length * .39, .975), (length * .42, .993),
            (length * .48, 1), (length * .78, 1), (length * .82, .997),
            (length * .84, .982), (length * .87, .965),
        ]
        colors = ["rubber", "alloy", "rubber", "seal", "steel", "seal", "alloy", "seal",
                  "steel", "frame", "alloy", "seal", "frame", "steel", "alloy", "frame",
                  "rubber", "alloy", color, "alloy", accent, color, color, "seal", color]
        if intake:
            profile += [(length - bevel, body), (length, body * .94), (length, body * .84),
                        (length - bevel, body * .755), (length - .37 * r, body * .655),
                        (length - .46 * r, body * .48), (length - .44 * r, .22),
                        (length - .34 * r, .155), (length - .22 * r, .07)]
            colors += [color, "alloy", "steel", "frame", "rubber", "seal", "rubber",
                       "alloy", "frame"]
        elif taper:
            profile += [(length * .91, .918), (length * .944, .807),
                        (length * .984, .482), (length, .219)]
            colors += [color, color, "alloy", "frame"]
        else:
            profile += [(length - bevel, body * .67), (length, body * .53)]
            colors += [color, "frame"]

        def case(i, j):
            if i == 10 and j % 4 == 2:
                return "frame"
            if i == 21 and j % (sides // 4) == 0:
                return "alloy"
            if port_lamp and i == 22 and j in (0, sides // 2 - 1):
                return port_lamp
            if intake and i == 31 and j % 2:
                return "frame"
            return colors[i]

        cowl = self.barrel(outlet, [(y, r * k) for y, k in profile], case,
                           count=sides, ends=("seal", "alloy"))
        # Inspection doors face outboard. Leave room around identification
        # bands, lights and the nozzle's hot rear section.
        port = .5 * sides if x < 0 else 0
        sign = -1 if x < 0 else 1
        if sides >= 28:
            cowl.cover((21.11, 21.87, port + sign * sides * door, port + sign * sides * (door + .072)),
                         "undercoat" if color == "paint" else "frame", .029 * r,
                         slots=4, wrap=door_wrap)
            cowl.cover((18.29, 18.93, port - sign * sides * .055, port + sign * sides * .035),
                         "alloy", .036 * r, catches=True, wrap=door_wrap)
        if active:
            self.exhaust(outlet, .54 * r, sides // 2, flare)
        return cowl

    def exhaust(self, at, radius, n=16, flare=1.0):
        # The fan centre and rim are also model-space port data for FleetArt.
        x, y, z = at
        base = len(self.vertices)
        # The opaque part is only the dense centre near the lip. It must
        # taper toward a bright core in an axial view, with no dark disk.
        layers = [(.0625, 0, 1), (.39, .055, .91), (.22, .105, .68), (.019, .158, .25)]
        for k, (uv, _, _) in enumerate(layers):
            for j in range(n):
                self.jet_coordinates[base + k * n + j] = uv
        self.rows([[(x + radius * k * u, y - radius * dy * flare, z + radius * k * v)
                    for u, v in ellipse(n)] for _, dy, k in layers], "jet", caps=False)
        centre = len(self.vertices)
        self.vertices.append(at)
        self.jet_coordinates[centre] = .03125
        for j in range(n):
            self.face([centre, base + (j + 1) % n, base + j], "jet", False)
        last = base + n * (len(layers) - 1)
        self.face(range(last, last + n), "jet", False)
