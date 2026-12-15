"""Fitted access covers and markings expressed in loft and foil coordinates."""

from math import floor

from mathutils import Vector


class Surface:
    """Sample the actual section grid. The first coordinate follows the
    loft stations and the second runs around the section, across the seam.
    """
    def __init__(self, owner, rows, reverse=True, *, first_face=None):
        self.skin = owner
        self.rows = rows
        self.n = len(rows[0])
        self.reverse = reverse
        self.first_face = first_face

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

    def channel(self, i, j, profile, finishes, runout=.042):
        """Fold one longitudinal quad into a recessed channel.

        The original four edges are shared with the surrounding casing.
        Widths follow its taper while recess depth stays in model units.
        Return the channel into the uncut skin before both end collars.
        """
        assert self.first_face is not None and self.reverse
        assert len(finishes) == len(profile) - 1 and 0 < runout < .5
        j %= self.n
        skin = self.skin
        face = self.first_face + i * self.n + j
        c, d, b, a = skin.faces[face]
        paint = skin.finishes[face]
        rows = []
        for t, scale in ((.009, 0), (runout, 1), (1 - runout, 1), (.991, 0)):
            start = len(skin.vertices)
            skin.vertices.extend(self.point(i + t, j + w, scale * h) for w, h in profile)
            rows.append(range(start, len(skin.vertices)))
        for section, (rear, front) in enumerate(zip(rows, rows[1:])):
            for k, finish in enumerate(finishes):
                # An alloy ferrule catches the supply line just before
                # the lip. The outer shoulders stay dark into the joint.
                if section != 1 and finish == "copper":
                    finish = "alloy"
                skin.face((rear[k], front[k], front[k + 1], rear[k + 1]),
                          finish, finish == "copper")
        # Both margins and the two flat triangular fans close the section
        # without a buried face, a floating cap or a split in the next panel.
        skin.faces[face] = (a, c, rows[2][0], rows[1][0])
        skin.face((a, rows[1][0], rows[0][0]), paint)
        skin.face((c, rows[3][0], rows[2][0]), paint)
        skin.face((b, rows[1][-1], rows[2][-1], d), paint)
        skin.face((b, rows[0][-1], rows[1][-1]), paint)
        skin.face((d, rows[2][-1], rows[3][-1]), paint)
        for left, right, row in ((a, b, rows[0]), (d, c, rows[-1][::-1])):
            mid = len(row) // 2
            skin.face((left, row[mid], right), paint)
            for k in range(len(row) - 1):
                skin.face((left if k < mid else right, row[k], row[k + 1]), paint)

    def stamp(self, rect, color, h, *, cut=.14, seam=False, wrap=1):
        """Sink the skirt into the parent to keep the bevel sealed at
        grazing angles. Interior rings follow the curvature of the skin.
        """
        a, b, c, d = rect
        edge = [cut, *(cut + (1 - 2 * cut) * i / wrap for i in range(1, wrap)), 1 - cut]
        corners = ([(cut, 0), (1 - cut, 0)] + [(1, t) for t in edge]
                   + [(1 - cut, 1), (cut, 1)] + [(0, t) for t in reversed(edge)])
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
        base = len(self.skin.vertices)
        self.skin.bands(rows, colors, reverse=reverse, smooth=False, caps=wrap == 1, ends=("seal", color))
        if wrap > 1:
            # A broad door on a round housing needs faceted caps. One
            # chord across the barrel would cut through its own frame.
            n = len(corners)
            for row, finish, flip in ((0, "seal", not reverse), (len(rows) - 1, color, reverse)):
                for k in range(n // 2 - 1):
                    face = [base + n * row + j % n for j in (-k, k + 1, k + 2, -k - 1)]
                    self.skin.face(face[::-1] if flip else face, finish, False)

    def cover(self, rect, color="panel", h=.012, *, slots=0, catches=False, wrap=1):
        self.stamp(rect, color, h, seam=True, wrap=wrap)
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
        # The pale ID ink matches the ceramic pigment, without tile seams.
        if color == "ceramic":
            color = "stencil"
            self.skin.palette[color] = self.skin.palette["ceramic"]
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
