"""Astra Station hangar, docking ring and repair concourse.

This file retains a standalone NumPy preview export. The Blender catalog
uses the same geometry with contact shading for the runtime asset.

Coordinate convention matches build_fleet.py / Blender glTF export:
Blender (x, y, z) -> glTF/Godot (x, z, -y).
"""

from __future__ import annotations

import json
import math
import struct
from math import cos, pi, sin, tau
from pathlib import Path
import numpy as np

LIVERIES = {
    "patrol": ("89a8be", "f6b544", "9af6ff", "164255"),
}
COMMON = {
    "frame": "36434c",
    "seam": "202c36",
    "steel": "859499",
    "ceramic": "eee8d6",
    "copper": "b88453",
    "red": "ff6250",
    "green": "8af5b5",
}
FINISH = {
    "glass": 0.44,
    "jet": 0.73,
    "light": 0.88,
    "red": 0.91,
    "green": 0.94,
    "steel": 0.29,
    "copper": 0.32,
    "seam": 0.08,
    "frame": 0.18,
    "paint": 0.15,
    "stripe": 0.16,
    "ceramic": 0.12,
}


def linear_rgb(hexcode: str) -> tuple[float, float, float]:
    rgb = [int(hexcode[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def v_norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-9 else (0.0, 0.0, 1.0)


class SkinBuilder:
    def __init__(self, name: str, livery: str):
        self.name = name
        self.palette = dict(COMMON, **dict(zip(("paint", "stripe", "light", "glass"), LIVERIES[livery])))
        self.palette["jet"] = self.palette["light"]
        self.vertices: list[tuple[float, float, float]] = []
        self.faces: list[tuple[int, ...]] = []
        self.finishes: list[str] = []
        self.smooth: list[bool] = []

    def face(self, ids: tuple[int, ...], finish: str, smooth: bool = True) -> None:
        self.faces.append(tuple(ids))
        self.finishes.append(finish)
        self.smooth.append(smooth)

    def rows(self, rows, finish: str, closed: bool = True, caps: bool = True, reverse: bool = False, smooth: bool = True) -> None:
        start = len(self.vertices)
        width = len(rows[0])
        for row in rows:
            self.vertices.extend(row)
        for i in range(len(rows) - 1):
            for j in range(width if closed else width - 1):
                a = start + i * width + j
                b = start + i * width + (j + 1) % width
                ids = (a, b, b + width, a + width)
                self.face(ids[::-1] if reverse else ids, finish, smooth)
        if caps and closed:
            front = list(range(start, start + width))
            back = [idx + (len(rows) - 1) * width for idx in front]
            self.face(tuple(front if reverse else front[::-1]), finish, False)
            self.face(tuple(back[::-1] if reverse else back), finish, False)

    def tube(self, points, radii, finish: str, sides: int = 10) -> None:
        pts = [tuple(p) for p in points]
        rows = []
        for i, p in enumerate(pts):
            axis = v_norm(v_sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
            seed = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.85 else (0.0, 1.0, 0.0)
            a = v_norm(v_cross(axis, seed))
            b = v_cross(axis, a)
            row = []
            r = radii[i]
            for j in range(sides):
                ang = tau * j / sides
                ca, sa = cos(ang), sin(ang)
                row.append((
                    p[0] + r * (a[0] * ca + b[0] * sa),
                    p[1] + r * (a[1] * ca + b[1] * sa),
                    p[2] + r * (a[2] * ca + b[2] * sa),
                ))
            rows.append(row)
        self.rows(rows, finish)


def plate(s: SkinBuilder, at, size, finish: str, chamfer: float = 0.13) -> None:
    x, y, z = at
    w, d, h = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    cut = min(w, d) * chamfer
    edge = min(cut, h * 0.32)
    ring = [
        (w - cut, d), (-w + cut, d), (-w, d - cut), (-w, -d + cut),
        (-w + cut, -d), (w - cut, -d), (w, -d + cut), (w, d - cut),
    ]
    s.rows(
        [
            [(x + a * (1 - inset/w), y + b * (1 - inset/d), z + level) for a, b in ring]
            for level, inset in [(-h, edge), (-h + edge, 0), (h - edge, 0), (h, edge)]
        ],
        finish,
        smooth=False,
    )


def pipe(s: SkinBuilder, points, radius: float, finish: str = "steel", n: int = 10) -> None:
    s.tube(points, [radius] * len(points), finish, n)


def girder(s, a, b, width, depth, finish="frame"):
    """Roll a rectangular beam in place between two measured sockets."""
    first, last = np.array(a), np.array(b)
    axis = v_norm(last - first)
    seed = (0, 0, 1) if abs(axis[2]) < 0.98 else (0, 1, 0)
    u = np.array(v_norm(v_cross(seed, axis))) * (width / 2)
    v = np.array(v_cross(axis, v_norm(u))) * (depth / 2)
    s.rows([[tuple(p + q) for q in (u + v, v - u, -u - v, u - v)] for p in (first, last)],
           finish, smooth=False)


def truss(s, a, b, offset_a, offset_b, width, bays=6, finish="steel"):
    a, b = np.array(a), np.array(b)
    da, db = np.array(offset_a), np.array(offset_b)
    for side in (-1, 1):
        girder(s, a + side*da, b + side*db, width, width, finish)
    girder(s, a - da, a + da, width * 1.31, width * 1.31)
    girder(s, b - db, b + db, width * 1.31, width * 1.31)
    for j in range(bays):
        t, u = j / bays, (j + 1) / bays
        sign = 1 if j % 2 else -1
        left = (a + sign*da) * (1 - t) + (b + sign*db) * t
        right = (a - sign*da) * (1 - u) + (b - sign*db) * u
        girder(s, left, right, width * 0.61, width * 0.62, "frame")


def grand_orbital_ring(s: SkinBuilder) -> None:
    """The ring is continuous inside the removable outer armor segments."""
    def point(a, r, y):
        return (r * cos(a), y, 6.0 + r * sin(a))

    core = [(154.2, -206.1), (154.2, -237.0), (185.1, -237.0), (187.1, -206.1)]
    s.rows([[point(k*tau/96, r, y) for r, y in core] for k in range(97)],
           "seam", caps=False, smooth=False)
    for i in range(48):
        a = i * tau / 48
        b = a + tau / 48 - 0.002
        mid = (a + b) / 2
        profile = [(155.0, -204), (153.2, -210), (153.2, -234), (158.0, -241),
                   (186.5, -241), (192.4, -233.5), (192.4, -210), (187.8, -203)]
        s.rows([[point(t, r, y) for r, y in profile] for t in [a, mid, b]],
               "paint" if i % 4 else "frame", smooth=False)
        for r, finish, width in [(158.6, "steel", 0.81), (163.0, "frame", 0.58),
                                 (185.0, "copper", 0.99), (190.2, "stripe", 0.81)]:
            y = -241.19 if r < 187.0 else -236.1
            pipe(s, [point(a + 0.007, r, y), point(mid, r, y), point(b - 0.007, r, y)],
                 width, finish, 8)
        for j in range(4):
            t = a + (0.19 + j * 0.19) * (b - a)
            # Deep gaskets cast a short lip over the interrupted light wells.
            for span, r1, r2, offset, finish in [
                (0.0058, 165.1, 181.4, 0.72, "frame"),
                (0.0037, 166.3, 180.2, 0.91, "glass"),
                (0.0021, 166.7, 169.0 + (j % 2) * 1.51, 1.1,
                 "light" if (i + j) % 4 == 0 else "steel"),
            ]:
                s.rows([[point(t + q, r, y) for r, y in
                         [(r1, -240.7), (r1, -241.0 - offset),
                          (r2, -241.0 - offset), (r2, -240.7)]]
                        for q in [-span, span]], finish, smooth=False)
        if i % 6 == 0:
            # The concourse is asymmetric above and below the launch lane.
            # The lower shoe sits in the backing slab, below the runway.
            roof = 39.6 if sin(mid) > 0 else 38.2
            inner = min(90.0 / max(abs(cos(mid)), 0.001), roof / max(abs(sin(mid)), 0.001))
            anchor = point(mid, inner, -141.0)
            shoulder = point(mid, 158, -212.0)
            across = np.array((-sin(mid), 0, cos(mid)))
            outward = np.array((cos(mid), 0, sin(mid)))
            plate(s, anchor, (12.08, 18.2, 11.73), "frame")
            truss(s, anchor, shoulder, across * 3.48, across * 5.93, 2.33, 8)
            # A third chord and side diagonals give the broad fan some depth.
            a3 = np.array(anchor) + outward * 4.78
            b3 = np.array(shoulder) + outward * 7.61
            girder(s, a3, b3, 2.61, 2.61, "copper")
            for side in (-1, 1):
                a1 = np.array(anchor) + side * across * 3.48
                b1 = np.array(shoulder) + side * across * 5.93
                for j in range(4):
                    t = j / 4
                    girder(s, a1 * (1-t) + b1 * t, a3 * (0.75-t) + b3 * (t+0.25),
                           0.93, 0.98, "steel")
            pipe(s, [point(mid, 153.1, -211), point(mid, 163, -213)], 7.94, "frame", 12)


def service_bays(s):
    # Roof wells hook over the structural slab and stay above the hangar cranes.
    for side in (-1, 1):
        for j in range(9):
            y = -136.0 + j * 33.0
            for x in (21.26, 63.83):
                center = side * x
                plate(s, (center, y, 48.66), (41.67, 31.89, 1.38), "frame")
                for edge in (-1, 1):
                    plate(s, (center + edge * 17.96, y, 49.91), (4.56, 30.54, 2.17), "paint")
                    girder(s, (center - 19.5, y + edge * 14.83, 50.42),
                           (center + 19.5, y + edge * 14.83, 50.42), 1.58, 3.32, "steel")
                if (j + int(x)) % 3 == 0:
                    for slat in range(6):
                        plate(s, (center, y + 4.29 * (slat - 2.5), 49.76),
                              (29.95, 3.06, 1.54), "steel")
                else:
                    plate(s, (center, y, 49.74), (30.13, 26.11, 1.65), "paint")
                    plate(s, (center, y, 50.62), (24.69, 8.77, 0.38), "seam")
                    for slot in range(6):
                        girder(s, (center + (slot - 2.5) * 3.77, y - 3.92, 50.86),
                               (center + (slot - 2.5) * 3.77, y + 3.92, 50.86),
                               3.44, 0.52, "light" if slot == 2 and j % 3 == 1 else "glass")
            # Box columns and strakes on the exterior frame each service bay.
            plate(s, (side * 97.13, y, 8.46), (3.84, 30.14, 58.2), "paint")
            for z in (-19.86, 14.6, 34.32):
                girder(s, (side * 98.82, y - 16.28, z), (side * 98.82, y + 16.28, z),
                       2.52, 2.92, "frame")
            for z in (24.41, -9.87):
                for k in range(5):
                    p = (side * 99.02, y + (k-2) * 4.82, z)
                    plate(s, p, (0.63, 3.19, 8.61), "glass" if k else "steel")
        for y in (-28.6, 7.86, 44.19):
            truss(s, (side * 95.1, y, -3.25), (side * 159.01, y, -3.25),
                  (0, 0, 2.41), (0, 0, 1.39), 0.93, 10)
            girder(s, (side * 96.34, y, -13.72), (side * 132.2, y, -3.53), 1.23, 1.51)
        for x in (42.6, 86.41):
            girder(s, (side * x, -153.9, 49.19), (side * x, 147.61, 49.19), 1.87, 2.23)
        # Static rail hangers at the three animated Transfer rigs on each side.
        # The travelling bridge cranes pass between these bays.
        for at in (132, 44, -56):
            y = -at - (8.0 if side < 0 else 0)
            for dx in (-7.8, 7.8):
                x = side * 35 + dx
                plate(s, (x, y, 25.36), (1.74, 3.16, 0.63), "frame")
                truss(s, (x, y, 25.37), (x, y, 41.98), (0, 0.94, 0), (0, 1.48, 0),
                      0.36, 5, "steel")
                for sign in (-1, 1):
                    girder(s, (x, y, 32.46), (x + sign*4.83, y, 41.83),
                           0.41, 0.47, "frame")
                    plate(s, (x, y + sign * 1.01, 25.36), (1.91, 0.21, 0.55), "stripe")
        # Two service galleries wrap the sealed aft bulkhead. Large radiator
        # doors and the recessed access tunnel break up the long rear wall.
        for k in range(4):
            x = side * (13 + k * 20)
            plate(s, (x, 150.24, 6.58), (19.5, 5.61, 61.13), "frame")
            for z in (-10.38, 18.56):
                plate(s, (x, 153.54, z), (17.54, 2.12, 24.48), "paint")
                plate(s, (x, 154.63, z), (14.47, 0.91, 18.43), "seam")
                for vane in range(5):
                    h = z + (vane - 2) * 3.45
                    girder(s, (x-6.82, 155.11, h), (x+6.82, 155.11, h), 1.27, 1.39, "steel")
            girder(s, (x - 9.94, 153.29, 3.5), (x + 9.94, 153.29, 3.5),
                   1.65, 1.53, "copper")
    plate(s, (0, 151.21, 5.38), (7.47, 6.73, 56.46), "steel")
    plate(s, (0, 154.33, 5.08), (8.84, 1.96, 18.11), "seam")
    for x in (-4.32, 4.32):
        plate(s, (x, 155.18, 4.73), (0.43, 0.41, 15.59), "stripe")
    girder(s, (0, -153.9, 49.19), (0, 148.71, 49.19), 1.87, 2.23)


def build_expanded_terminal(factory=SkinBuilder) -> SkinBuilder:
    s = factory("astra_terminal", "patrol")
    s.palette.update(paint="566977", steel="758189", frame="283641", stripe="c38947",
                     glass="254158", light="a4c1cc", green="6dc6ac", copper="88654b")
    grand_orbital_ring(s)
    # Tag the complete annulus, including the eight fan trusses, before
    # adding the common hangar. FleetArt can then detach it after import.
    s.pose_coordinates = dict.fromkeys(range(len(s.vertices)), 0.625)
    # Only one backing slab per surface. Deck plate tops remain at -25.325.
    plate(s, (0, -50, -29.0), (176.0, 404.0, 6.5), "frame", 0.009)
    plate(s, (0, -2, 45.1), (176.0, 304.0, 6.71), "frame", 0.011)
    service_bays(s)

    # Enclosed hall from Y -152 to +148. The outer pier remains open.
    for side in (-1, 1):
        # Outer main hangar side pressure walls (304 m long, 74 m tall)
        plate(s, (side * 90.0, -2.0, 8.0), (14.0, 304.0, 74.0), "frame", 0.045)
        # Open-top forward drydock pier side walls extending from Y=-152 out to Y=-248 (Godot Z = +152..+248)
        plate(s, (side * 86.0, -200.0, -7.0), (12.0, 98.0, 42.0), "frame")

        # Main enclosed bay structural ribs, window galleries & overhead crane rails (18 bays at 16.5 m pitch)
        for j in range(18):
            y = -142.0 + 16.5 * j
            for height_z in (-14.0, 4.0, 22.0):
                plate(s, (side * 82.49, y, height_z), (1.86, 15.57, 15.48),
                      "paint" if (j + int(height_z)) % 3 else "steel")
                face_x = side * 81.54
                if j % 3 == 0 and height_z < 10:
                    plate(s, (face_x, y, height_z + 0.54), (0.56, 11.93, 9.87), "seam")
                    for louver in range(5):
                        a = (side * 81.24, y - 5.39, height_z + (louver - 2) * 1.71)
                        girder(s, a, (a[0], y + 5.39, a[2]), 0.41, 1.05, "steel")
                    continue
                plate(s, (face_x, y, height_z + 1.81), (0.61, 12.16, 5.72), "frame")
                for slot in range(4):
                    at = y + (slot - 1.5) * 2.91
                    a = (side * 81.24, at, height_z - 0.65)
                    girder(s, a, (a[0], at, height_z + 4.26), 2.46, 0.46, "glass")
                    if (j * 7 + slot + int(height_z)) % 5 == 1:
                        p = (side * 81.01, at - 0.97, height_z + 1.67)
                        girder(s, p, (p[0], at + 0.97, p[2]), 0.21, 1.13, "light")
                girder(s, (side * 81.05, y - 6.24, height_z - 1.31),
                       (side * 81.05, y + 6.24, height_z - 1.31), 1.32, 0.4, "frame")
            # Floor & ceiling modular deck plates
            for z_plane in (-25.6, 41.6):
                for x_plate in (15.0, 44.0, 70.0):
                    plate(
                        s,
                        (side * x_plate, y, z_plane),
                        (26.5, 15.8, 0.55),
                        "paint" if (j + int(x_plate)) % 3 else "frame",
                    )
            # Heavy arched rib columns rising up walls and across the 68 m ceiling
            y_post = y - 7.91
            plate(s, (side * 81.66, y_post, 2.64), (3.63, 1.53, 56.41), "steel")
            plate(s, (side * 79.9, y_post, 2.03), (0.43, 0.85, 50.97), "frame")
            for h in (-15, 4, 23):
                plate(s, (side * 79.61, y_post, h), (0.22, 0.38, 4.02),
                      "light" if (j + h) % 3 == 1 else "stripe")
            girder(s, (side * 81.32, y_post, 27.3), (side * 70.33, y_post, 41.33),
                   1.47, 2.16, "steel")
            truss(s, (side * 71.64, y_post, 40.36), (side * 2.4, y_post, 40.36),
                  (0, 0, 1.31), (0, 0, 1.31), 0.48, 12, "frame")
            if j % 3 == 2:
                girder(s, (side * 81.12, y_post, 18.31), (side * 60.71, y_post, 40.1),
                       1.24, 1.32, "frame")
            # Three rows of overhead ceiling work-light strips (matching deck_reflection at x=26, 52, 74)
            for x_lamp in (26.0, 52.0, 74.0):
                plate(s, (side * x_lamp, y, 41.22), (1.83, 9.21, 0.88), "frame")
                plate(s, (side * x_lamp, y, 40.81), (0.72, 8.47, 0.22), "light")

        # Forward open-top drydock pier ribs & deck plates (Blender Y = -242 .. -156 -> Godot Z = +242 .. +156)
        for j in range(6):
            y = -240.0 + 16.5 * j
            for x_plate in (15.0, 44.0, 70.0):
                plate(s, (side * x_plate, y, -25.6), (26.5, 15.8, 0.55), "frame" if j % 2 else "paint")
            # Cantilevered drydock crane pylons along the outer pier walls (below y_godot = +14, wide open overhead!)
            pipe(
                s,
                [(side * 79.0, y, -25.0), (side * 79.0, y, 12.0), (side * 66.0, y, 15.0)],
                0.78,
                "steel",
            )
            plate(s, (side * 79.65, y, -6.0), (2.4, 13.5, 28.0), "paint" if j % 2 else "steel")
            girder(s, (side*79, y, 2.14), (side*69.2, y, 14.79), 1.06, 1.16, "frame")
            plate(s, (side * 68.0, y, 14.58), (4.1, 5.23, 1.23), "frame")
            plate(s, (side * 68.0, y, 13.96), (2.19, 4.06, 0.21), "light")

        # 4 widened Active Repair Cradles & Drydock Platforms per side (8 total, aligned 1-to-1 with StationHangar.REPAIR_SLIPS)
        # Note: Blender Y = -Z_godot, Blender Z = +Y_godot; top deck surface sits at bh + 0.82
        repair_pads = [
            (38.5, -188.0, -9.62, 29.0, 36.0),
            (37.5, -136.0, -8.82, 29.0, 36.0),
            (38.5, -84.0, -8.02, 29.0, 36.0),
            (37.5, -34.0, -8.02, 29.0, 36.0),
        ]
        for bx, by, bh, bw, bl in repair_pads:
            plate(s, (side * bx, by, bh), (bw, bl, 1.25), "steel")
            plate(s, (side * bx, by, bh + 0.68), (bw - 1.6, bl - 1.6, 0.28), "frame")
            # Yellow/amber caution hazard stripes & recessed maintenance pit rim
            for edge in (-1, 1):
                pipe(
                    s,
                    [
                        (side * bx + edge * (bw * 0.46), by - bl * 0.45, bh + 0.88),
                        (side * bx + edge * (bw * 0.46), by + bl * 0.45, bh + 0.88),
                    ],
                    0.14,
                    "stripe",
                    6,
                )
                sx = side * bx + edge * (bw * 0.38)
                support_start = len(s.vertices)
                for dz_leg in (-bl * 0.34, bl * 0.34):
                    sy = by + dz_leg
                    girder(s, (sx, sy, -25.94), (sx, sy, bh - 0.39), 1.73, 1.76, "steel")
                    plate(s, (sx, sy, -24.99), (3.87, 3.87, 1.19), "frame")
                    plate(s, (sx, sy, bh-1.29), (4.24, 4.44, 1.72), "frame")
                    girder(s, (sx, sy, bh-7.99), (sx - edge * 7.51, sy, bh-0.44), 0.94, 0.95)
                    girder(s, (sx, sy, bh-9.06), (sx, sy - dz_leg * 0.72, bh-0.48), 1.28, 1.16)
                    plate(s, (sx, sy, bh-4.4), (1.84, 1.87, 1.56), "stripe")
                girder(s, (sx, by - 17.63, bh-1.03), (sx, by + 17.63, bh-1.03), 1.31, 1.09)
                s.pose_coordinates.update(dict.fromkeys(range(support_start, len(s.vertices)), 0.75))
                for k in range(5):
                    loc = (side * bx + edge * 14.18, by + (k - 2)*6.04, bh + 0.68)
                    plate(s, loc, (0.54, 3.18, 0.24), "light" if k % 2 else "stripe")
            # Side catwalk gantry frame beside each repair pad
            cat_x = side * (bx + bw * 0.44)
            pipe(
                s,
                [(cat_x, by - bl * 0.42, bh + 0.8), (cat_x, by - bl * 0.42, bh + 7.5), (cat_x, by + bl * 0.42, bh + 7.5), (cat_x, by + bl * 0.42, bh + 0.8)],
                0.28,
                "copper",
                8,
            )

        # Aft racks. The upper shelves are cantilevered from behind the
        # lower ships, with no legs coming through the occupied berths.
        for x_p, y_p, h_p in [(22, 45, -8.9), (38, 55, -8.9), (22, 72, 2.1),
                              (38, 72, 2.1), (56, 98, -6.5), (56, 35, 6.5)]:
            # Preserve the old outside clearances while leaving an expansion
            # joint where the two adjacent shelves used to overlap.
            x = side * (x_p + (0.88 if x_p == 38 else -0.88 if x_p == 22 else 0))
            plate(s, (x, y_p, h_p), (17.72, 28.5, 1.1), "steel")
            plate(s, (x, y_p, h_p + 0.56), (17.11, 27.0, 0.24), "frame")
            legs = (0.78, 10.77) if h_p == 2.1 else (-10.2, 10.2)
            for edge in (-1, 1):
                xo = x + edge * 7.06
                support_start = len(s.vertices)
                girder(s, (xo, y_p - 13.91, h_p-0.93), (xo, y_p + 13.91, h_p-0.93),
                       0.92, 1.16, "frame")
                for dy in legs:
                    y0 = y_p + dy
                    girder(s, (xo, y0, -25.88), (xo, y0, h_p-0.4), 1.2, 1.29, "steel")
                    plate(s, (xo, y0, -24.98), (2.11, 2.36, 0.91), "frame")
                    girder(s, (xo, y0, h_p-6.03), (x, y0, h_p-0.26), 0.78, 0.93)
                if h_p == 2.1:
                    girder(s, (xo, y_p + 0.78, -2.81), (xo, y_p - 12.32, 1.35), 0.86, 0.77)
                girder(s, (xo, y_p + legs[0], -21.84), (xo, y_p + legs[1], h_p-3.64),
                       0.69, 0.78, "frame")
                s.pose_coordinates.update(dict.fromkeys(range(support_start, len(s.vertices)), 0.75))
                for k in range(5):
                    plate(s, (x + edge * 8.17, y_p + (k - 2) * 5.27, h_p + 0.69),
                          (0.16, 3.72, 0.17), "light" if k == 2 else "stripe")

        # Exterior solar arrays along the widened outer station flanks
        for j in range(8):
            x_sol = side * (104.0 + j * 7.5)
            plate(s, (x_sol, 8.0, -1.8), (6.4, 84.0, 0.95), "frame")
            for k in range(14):
                plate(s, (x_sol, -32.0 + k * 5.6, -1.2), (5.8, 4.8, 0.32), "glass")

        # A narrow inset in the runway strip carries the approach lamps.
        girder(s, (side * 12.5, -250.0, -25.14), (side * 12.5, 142.0, -25.14), 0.93, 0.54)
        for y_ap in range(-248, 142, 8):
            plate(
                s,
                (side * 12.5, float(y_ap), -24.88),
                (0.59, 3.23, 0.15),
                "light" if y_ap % 3 else "green",
            )

    # Rear pressure doors and central header.
    plate(s, (0.0, 148.0, 8.0), (172.0, 2.2, 70.0), "paint")
    for x_bd in (-18.0, 18.0):
        plate(s, (x_bd, 146.8, 4.0), (28.0, 1.1, 34.0), "frame")
        for z_rib in range(-10, 20, 4):
            plate(s, (x_bd, 146.04, float(z_rib)), (22.0, 0.57, 0.9), "steel")

    # Portal Arch Header at Blender Y = -152 (Godot Z = +152, high at Z_bl = +32..+44 so launch climb has 32 m clearance!)
    plate(s, (0.0, -152.0, 38.0), (174.0, 4.5, 12.0), "stripe")
    plate(s, (0.0, -154.2, 34.19), (161.0, 1.26, 2.71), "frame")
    for i in range(17):
        plate(s, (i * 9.14 - 73.12, -154.84, 34.19), (6.74, 0.34, 0.52), "light")
    return s


def export_glb(skin: SkinBuilder, out_path: Path) -> None:
    """Triangulate polygons, compute exact normals & colors, map Blender->glTF coords, and write .glb."""
    colors_lut = {k: linear_rgb(v) for k, v in skin.palette.items()}
    verts_bl = np.asarray(skin.vertices, dtype=np.float32)
    # Map Blender (x, y, z) -> glTF/Godot (x, z, -y)
    verts_gltf = np.empty_like(verts_bl)
    verts_gltf[:, 0] = verts_bl[:, 0]
    verts_gltf[:, 1] = verts_bl[:, 2]
    verts_gltf[:, 2] = -verts_bl[:, 1]

    pos_list = []
    nrm_list = []
    uv_list = []
    col_list = []
    idx_list = []
    cursor = 0

    for poly, fin, is_smooth in zip(skin.faces, skin.finishes, skin.smooth):
        if len(poly) < 3:
            continue
        p_coords = verts_gltf[list(poly)]
        # Compute polygon normal in glTF space
        e1 = p_coords[1] - p_coords[0]
        e2 = p_coords[2] - p_coords[0]
        fn = np.cross(e1, e2)
        fn_len = float(np.linalg.norm(fn))
        if fn_len < 1e-9:
            continue
        fn = (fn / fn_len).astype(np.float32)

        n_v = len(poly)
        pos_list.append(p_coords)
        nrm_list.append(np.broadcast_to(fn, (n_v, 3)).copy())
        uv_list.append(np.array([(FINISH[fin], skin.pose_coordinates.get(i, 0.5))
                                 for i in poly], dtype=np.float32))
        c_val = np.array(colors_lut[fin], dtype=np.float32)
        col_list.append(np.broadcast_to(c_val, (n_v, 3)).copy())

        for k in range(1, n_v - 1):
            idx_list.extend((cursor, cursor + k, cursor + k + 1))
        cursor += n_v

    positions = np.vstack(pos_list).astype(np.float32)
    normals = np.vstack(nrm_list).astype(np.float32)
    uvs = np.vstack(uv_list).astype(np.float32)
    colors = np.vstack(col_list).astype(np.float32)
    indices = np.asarray(idx_list, dtype=np.uint32)

    p_min = positions.min(axis=0).tolist()
    p_max = positions.max(axis=0).tolist()
    v_count = int(positions.shape[0])
    i_count = int(indices.shape[0])

    chunks_bin = [positions.tobytes(), normals.tobytes(), uvs.tobytes(), colors.tobytes(), indices.tobytes()]
    buffer_views = []
    offset = 0
    for b in chunks_bin:
        buffer_views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(b)})
        offset += len(b)
    bin_blob = b"".join(chunks_bin)
    while len(bin_blob) % 4 != 0:
        bin_blob += b"\x00"

    gltf = {
        "asset": {"version": "2.0", "generator": "Cosmic Conflict Astra Hangar Builder"},
        "scene": 0,
        "scenes": [{"name": "Astra station", "nodes": [0]}],
        "nodes": [{"mesh": 0, "name": skin.name}],
        "materials": [
            {
                "doubleSided": True,
                "name": "Flight livery",
                "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.5},
            }
        ],
        "meshes": [
            {
                "name": skin.name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2, "COLOR_0": 3},
                        "indices": 4,
                        "material": 0,
                    }
                ],
            }
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": v_count, "max": p_max, "min": p_min, "type": "VEC3"},
            {"bufferView": 1, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": v_count, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5126, "count": v_count, "type": "VEC3"},
            {"bufferView": 4, "componentType": 5125, "count": i_count, "type": "SCALAR"},
        ],
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    chunk0 = struct.pack("<II", len(json_bytes), 0x4E4F534A) + json_bytes
    chunk1 = struct.pack("<II", len(bin_blob), 0x004E4942) + bin_blob
    out_path.write_bytes(header + chunk0 + chunk1)
    print(f"Exported {out_path} | vertices={v_count} indices={i_count} bounds_min={[round(x,1) for x in p_min]} bounds_max={[round(x,1) for x in p_max]}")


if __name__ == "__main__":
    export_glb(build_expanded_terminal(), Path("astra_terminal_preview.glb"))
