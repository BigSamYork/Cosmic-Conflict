"""Continuous chitin, tissue and wing meshes on the one-surface fleet rig."""

from math import cos, sin, tau

from mathutils import Vector

from flight_geometry import Airframe


class Organism(Airframe):
    """Keep every tissue in the low, non-metallic part of the finish atlas."""

    organic = True

    def __init__(self, name):
        super().__init__(name, "hive")
        self.pigments = {}
        self.palette.update(paint="697044", panel="59623e", undercoat="373b29",
                            stripe="91794f", ceramic="bbae7a", light="deb775",
                            frame="4a3741", seam="2e2228", seal="534040", rubber="232229")

    def membrane(self, rows, colors, bottom, top, *, reverse=False, ends=("paint", "paint")):
        """Close converging sections with individual triangles at each pole."""
        start, n = len(self.vertices), len(rows[0])
        self.bands(rows, colors, reverse=reverse, caps=False)
        last = start + (len(rows) - 1) * n
        for base, apex, color, invert in ((start, bottom, ends[0], not reverse),
                                          (last, top, ends[1], reverse)):
            tip = len(self.vertices)
            self.vertices.append(apex)
            for i in range(n):
                face = (tip, base + i, base + (i + 1) % n)
                self.face(face[::-1] if invert else face, color)

    def tendon(self, stations, color, *, count=12, fluting=0, squash=1, ends=None):
        """Parallel-transport a fluted section through an articulated curve.

        Stations are (x, y, z, radius). A gradual rotation keeps each groove
        on the same side of the limb as it turns around the joint.
        """
        centres = [Vector(point[:3]) for point in stations]
        rows = []
        prior, u = None, None
        for i, centre in enumerate(centres):
            a, b = centres[max(i - 1, 0)], centres[min(i + 1, len(stations) - 1)]
            along = (b - a).normalized()
            if prior is not None:
                u = prior.rotation_difference(along) @ u
            else:
                u = along.orthogonal().normalized()
            v = along.cross(u)
            prior = along
            row = []
            for j in range(count):
                angle = tau * j / count
                radius = stations[i][3] * (1 + fluting * cos(3 * angle - .071 * i))
                row.append(centre + radius * (cos(angle) * u + squash * sin(angle) * v))
            rows.append(row)
        self.bands(rows, color, reverse=False, ends=ends)


def brood_shell(name, variant):
    s = Organism(name)
    swatches = (("596749", "7d8957", "6d7d51", "3e4937", "454534", "adad79"),
                ("66526b", "9c7d93", "795f7c", "413447", "533a4c", "a39295"),
                ("ac7746", "d3ab65", "bb8c4d", "77523d", "82523a", "dab771"))
    s.palette.update(zip(("paint", "stripe", "panel", "undercoat", "frame", "ceramic"),
                         swatches[variant]))
    s.palette["light"] = "ffc35a"
    return s
