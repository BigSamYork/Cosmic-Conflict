"""Bake the periodic RGBA data map used by flight and cinematic hulls.

Run with Python and Pillow, or call packed() from the GIMP batch exporter.
Only the final PNG writer needs Pillow.
"""

from array import array
from math import hypot
from pathlib import Path
from random import Random


SIZE = 1024

# Plate courses along the fuselage. Coordinates wrap across both edges.
# The short repair covers on a course share its two longitudinal seams.
COURSES = [
    (236, 113, (386, 142, 496)),
    (154, 368, (236, 392, 174, 222)),
    (358, 826, (325, 452, 247)),
    (276, 647, (411, 305, 308)),
]


def smooth(value):
    x = min(1.0, max(0.0, value))
    return x * x * (3 - 2 * x)


def cover_distance(x, y, width, height, chamfer):
    # Positive on the face, negative outside the clipped corners.
    u = width - abs(x)
    v = height - abs(y)
    return min(u, v, (u + v - chamfer) * 0.707107)


def packed():
    rng = Random(88231)
    n = SIZE
    height = array("f", [0.0]) * (n * n)
    data = bytearray(n * n * 4)
    y0 = 81
    for row, (length, x0, widths) in enumerate(COURSES):
        assert sum(widths) == n
        for column, width in enumerate(widths):
            # A few access points among large fields of uninterrupted skin.
            hatch = (row, column) in ((0, 0), (2, 2), (3, 1))
            louver = (row, column) == (2, 0)
            tone = rng.randint(98, 155)
            pitch = rng.choice((46, 59, 67))
            radius = rng.choice((4, 6, 9))
            cx = width * rng.uniform(0.35, 0.65)
            cy = length * rng.uniform(0.31, 0.67)
            rw = rng.uniform(39, 68)
            rh = rng.uniform(31, 53)
            for y in range(length):
                base = ((y0 + y) % n) * n
                dy = min(y + 0.5, length - y - 0.5)
                grain = rng.uniform(-1.4, 1.4)
                for x in range(width):
                    i = base + (x0 + x) % n
                    dx = min(x + 0.5, width - x - 0.5)
                    edge = min(dx, dy, (dx + dy - radius) * 0.707107)
                    groove = 1.0 - smooth((edge - 0.22) / 2.1)
                    sink = 0.88 * (1.0 - smooth(edge / 4.55))
                    polish = tone + grain + rng.uniform(-0.85, 0.85)
                    if hatch:
                        d = cover_distance(x - cx, y - cy, rw, rh, 12)
                        groove = max(groove, 0.9 * (1 - smooth(abs(d) / 2.15)))
                        sink += 0.50 * (1 - smooth(abs(d) / 3.8))
                        if d > 0:
                            polish -= 14
                            sink += 0.17
                        # Recessed catches sit just inside the cover.
                        if abs(abs(x - cx) - (rw - 8)) < 3 and abs(y - cy) < 7:
                            groove, sink = 0.62, 0.46
                    if louver and abs(x - cx) < 48 and -16 < y - cy < 16:
                        slot = min(48 - abs(x - cx), 2.1 - abs((y - cy) % 8 - 4))
                        recess = smooth((slot + 1.4) / 3.4)
                        sink += 0.52 * recess
                        groove = max(groove, 0.64 * recess)
                    if 6 < dy < 13 and dx > 21:
                        d = hypot(dy - 9.5, x % pitch - pitch // 2)
                        rivet = 1 - smooth(d / 2.9)
                        sink += 0.42 * rivet
                        groove = max(groove, 0.56 * rivet)
                    height[i] = -sink
                    data[4*i] = round(255 - 222 * groove)
                    data[4*i + 1] = round(polish)
            x0 += width
        y0 += length
    assert y0 == n + 81

    # B and A store signed normal perturbations. Use the neighbors across
    # the seam so the blend at a wrap has the same slope as an interior joint.
    for y in range(n):
        for x in range(n):
            i = y * n + x
            left = y * n + (x - 1) % n
            right = y * n + (x + 1) % n
            data[4*i + 2] = round(128 + 86 * (height[left] - height[right]))
            data[4*i + 3] = round(128 + 86 * (height[i - n] - height[(i + n) % (n*n)]))
    return bytes(data)


if __name__ == "__main__":
    from PIL import Image

    output = Path(__file__).resolve().parents[2] / "current_dev/assets/textures/hull_high_detail.png"
    Image.frombytes("RGBA", (SIZE, SIZE), packed()).save(output, optimize=True)
