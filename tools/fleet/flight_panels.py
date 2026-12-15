"""Fitted access covers and markings expressed in loft and foil coordinates."""

from math import floor

from mathutils import Vector


class Surface:
    """Sample the actual section grid. The first coordinate follows the
    loft stations and the second runs around the section, across the seam.
    """
    def __init__(self, owner, rows, reverse=True):
        self.skin = owner
        self.rows = rows
        self.n = len(rows[0])
        self.reverse = reverse

    def point(self, u, v, depth):
        i = max(0, min(floor(u), len(self.rows) - 2))
        j, k = floor(v) % self.n, (floor(v) + 1) % self.n
        a, b = (Vector(self.rows[i][t]) for t in (j, k))
        c, d = (Vector(self.rows[i + 1][t]) for t in (j, k))
        du, dv = u - i, v - floor(v)
        tangent = (c - a).lerp(d - b, dv)
        across = (b - a).lerp(d - c, du)
        normal = tangent.cross(across).normalized()
        return a.lerp(b, dv).lerp(c.lerp(d, dv), du) + normal * (depth if self.reverse else -depth)

    def stamp(self, rect, color, h, *, cut=.14, seam=False):
        """Sink the skirt into the parent to keep the bevel sealed at
        grazing angles. Interior rings follow the curvature of the skin.
        """
        a, b, c, d = rect
        corners = [(cut, 0), (1 - cut, 0), (1, cut), (1, 1 - cut),
                   (1 - cut, 1), (cut, 1), (0, 1 - cut), (0, cut)]
        levels = [(1, -1.5), (1, .21), (.927, .29), (.88, 1), (.47, 1)] if seam else [
            (1, -1), (1, 1)]
        rows = []
        for scale, z in levels:
            row = []
            for u, v in corners:
                x = a + (b - a) * (.5 + (u - .5) * scale)
                y = c + (d - c) * (.5 + (v - .5) * scale)
                row.append(self.point(x, y, z * h))
            rows.append(row)
        colors = ["seal", "rubber", "alloy", color] if seam else [color]
        reverse = self.reverse == ((b - a) * (d - c) < 0)
        self.skin.bands(rows, colors, reverse=reverse, smooth=False, ends=("seal", color))

    def cover(self, rect, color="panel", h=.012, *, slots=0, catches=False):
        self.stamp(rect, color, h, seam=True)
        a, b, c, d = rect
        u, v = b - a, d - c
        if slots:
            for k in range(slots):
                t = .155 + k * (.74 / slots)
                self.stamp((a + t * u, a + (t + .40 / slots) * u,
                            c + .21 * v, d - .21 * v), "seal", h * 1.77)
        if catches:
            for p in (.15, .85):
                for q in (.18, .82):
                    self.stamp((a + (p - .025) * u, a + (p + .025) * u,
                                c + (q - .043) * v, c + (q + .043) * v), "alloy", 1.37 * h, cut=.27)

    def number(self, rect, digits, color="ceramic", h=.006, *, transpose=False):
        """Compact stencil numerals on access and wing panels."""
        strokes = ((.08, .92, 0, .13), (.77, 1, .09, .46), (.77, 1, .54, .91),
                   (.08, .92, .87, 1), (0, .23, .54, .91), (0, .23, .09, .46),
                   (.08, .92, .44, .56))
        glyphs = ("012345", "12", "01643", "01623", "5612",
                  "05623", "056432", "012", "0123456", "012356")
        x0, x1, y0, y1 = rect
        width, height = (x1 - x0) / len(digits), y1 - y0
        for i, digit in enumerate(digits):
            x = x0 + width * i
            for stroke in glyphs[int(digit)]:
                a, b, c, d = strokes[int(stroke)]
                stroke = (x + a * .82 * width, x + b * .82 * width, y0 + c * height, y0 + d * height)
                self.stamp(stroke[2:] + stroke[:2] if transpose else stroke, color, h)
