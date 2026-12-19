"""GIMP 3 batch: tiled surface masks and flaking registry paint.

Run via python-fu-eval with runpy.run_path, as with build_gimp3_textures.
RGB packs pigment, relief and finish. Stencils are eight columns of masks.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_gimp3_textures import Gimp, Gegl, RUNTIME_TEX, solid_noise_gray, save_rgba_via_gimp

N = 1024


def byte(value):
    return int(max(0, min(255, value)))


def plate(name, seed, cols, rows):
    rng = random.Random(seed)
    wash = solid_noise_gray(N, N, seed, 7, 12, 5, True)
    runs = solid_noise_gray(N, N, seed + 7, 8, 16, 2)
    grain = solid_noise_gray(N, N, seed + 41, 9, 16, 16, True)
    image = bytearray([255]) * (N * N * 4)
    for row in range(rows):
        for col in range(cols):
            w, h = N // cols, N // rows
            shade = rng.randrange(97, 184)
            raised = rng.randrange(90, 155)
            vent = rng.random() < (0.33 if name == "citadel" else 0.12)
            for j in range(h):
                y = row * h + j
                dy = min(j, h - 1 - j)
                for k in range(w):
                    x = (col * w + k + (row % 2) * (w // 2)) % N
                    i = y * N + x
                    dx = min(k, w - 1 - k)
                    d = min(dx, dy, (dx + dy - 6) * 0.707)
                    coat = shade + grain[i] * 0.23 - wash[i] * 0.29 - (runs[i] - 128) * 0.35
                    z = raised + (grain[i] - 64) * 0.08
                    if d < 1.6:
                        coat, z = 31, 32
                    elif d < 4:
                        coat, z = coat + 44, raised + 28
                    elif (dx - 9) ** 2 + (dy - 9) ** 2 < 10:
                        coat, z = 44, 52
                    elif vent and dx > 15 and dy > 15:
                        coat, z = (54, 57) if j % 9 < 6 else (184, 166)
                    oxide = wash[i] * 0.6 + runs[i] * 0.57 + 22 * math.exp(-max(0, d) * 0.18)
                    image[i*4:i*4+3] = bytes((byte(coat), byte(z), byte(oxide)))
    save_rgba_via_gimp(RUNTIME_TEX / f"port_{name}.png", N, N, bytes(image))


def chitin():
    # Periodic irregular cells. The gap between the two nearest nuclei
    # produces branching capillaries that cross the image boundary cleanly.
    rng = random.Random(718)
    offset = [(rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)) for _ in range(256)]
    grain = solid_noise_gray(N, N, 718, 8, 16, 16, True)
    warp = solid_noise_gray(N, N, 752, 5, 5, 9)
    image = bytearray([255]) * (N * N * 4)
    for i in range(N * N):
        x = (i % N + (warp[i] - 128) * 0.31) / 64
        y = (i // N + (warp[(i + 41513) % (N*N)] - 128) * 0.24) / 64
        first = second = 10
        for u in range(math.floor(x) - 1, math.floor(x) + 2):
            for v in range(math.floor(y) - 1, math.floor(y) + 2):
                a, b = offset[(v % 16) * 16 + u % 16]
                radius = (u + a - x)**2 + (v + b - y)**2
                if radius < first:
                    first, second = radius, first
                elif radius < second:
                    second = radius
        vein = math.exp(-18 * (second - first))
        image[i*4:i*4+3] = bytes((byte(66 + 0.64 * warp[i] + 0.25 * grain[i] - 62 * vein),
                                   byte(165 - first * 112 - 78 * vein + grain[i] * 0.28),
                                   byte(vein * (110 + warp[i]))))
    save_rgba_via_gimp(RUNTIME_TEX / "port_chitin.png", N, N, bytes(image))


def stencil():
    font = Gimp.Font.get_by_name("Arial Bold")
    image = Gimp.Image.new(128, 128, Gimp.ImageBaseType.RGB)
    patina = solid_noise_gray(N, 640, 2879, 9, 16, 14, True)
    chips = solid_noise_gray(N, 640, 997, 8, 4, 15)
    rng = random.Random(2576)
    ink = bytearray([0, 0, 0, 255]) * (N * 640)
    for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-./'"):
        layer = Gimp.TextLayer.new(image, letter, font, 118.0, Gimp.Unit.pixel())
        image.insert_layer(layer, None, 0)
        w, h = layer.get_width(), layer.get_height()
        raw = layer.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0,
                                     "R'G'B'A u8", Gegl.AbyssPolicy.NONE)
        image.remove_layer(layer)
        alpha = raw[3::4]
        pixels = [j for j, a in enumerate(alpha) if a]
        if not pixels:
            raise ValueError("Missing stencil glyph: " + letter)
        left = min(j % w for j in pixels)
        right = max(j % w for j in pixels)
        top, bottom = pixels[0] // w, pixels[-1] // w
        for j in pixels:
            x = j % w + 64 - (left + right) // 2
            y = j // w + 64 - (top + bottom) // 2
            if letter in "ABDEOPQR0689" and 62 <= y <= 65:
                continue
            at = (index // 8 * 128 + y) * N + index % 8 * 128 + x
            wear = patina[at] + 0.65 * (chips[at] - 128) + rng.uniform(-27, 27)
            pigment = byte(alpha[j] * min(1, (166 - wear) / 59))
            ink[at*4:at*4+3] = bytes([pigment]) * 3
    image.delete()
    save_rgba_via_gimp(RUNTIME_TEX / "port_stencil.png", N, 640, bytes(ink))


def strata():
    # Long bedding, fractures and fine surface pitting are independently
    # projected on the lava tubes, ice, wave tanks and ancient sandstone.
    pixels = bytearray([255]) * (N * N * 4)
    pixels[0::4] = solid_noise_gray(N, N, 3307, 6, 3, 14)
    pixels[1::4] = solid_noise_gray(N, N, 1959, 6, 6, 6, True)
    pixels[2::4] = solid_noise_gray(N, N, 8341, 10, 16, 16)
    save_rgba_via_gimp(RUNTIME_TEX / "port_strata.png", N, N, bytes(pixels))


def inlay():
    """Tileable stone veins, worked relief and anisotropic polishing tracks."""
    bedding = solid_noise_gray(N, N, 6281, 6, 5, 9)
    warp = solid_noise_gray(N, N, 2601, 5, 3, 4)
    pores = solid_noise_gray(N, N, 5067, 10, 16, 16, True)
    streak = solid_noise_gray(N, N, 4113, 8, 16, 2)
    pixels = bytearray([255]) * (N * N * 4)
    for i in range(N * N):
        phase = math.tau * ((i % N + 2 * (i // N)) / N + warp[i] / 121 + bedding[i] / 318)
        vein = (1 - abs(math.sin(phase))) ** 7
        pits = max(0, pores[i] - 110)
        pixels[4*i] = byte(198 + (bedding[i] - 128) * 0.48 - 139 * vein - pits)
        pixels[4*i+1] = byte(92 + 0.32 * pores[i] - 54 * vein - pits)
        pixels[4*i+2] = byte(streak[i] * 0.81 + pores[i] * 0.43)
    save_rgba_via_gimp(RUNTIME_TEX / "port_inlay.png", N, N, bytes(pixels))


inlay()
if __name__ != "inlay_only":
    stencil()
    plate("shipyard", 7188, 8, 8)
    plate("citadel", 9127, 16, 8)
    plate("collector", 2267, 8, 16)
    chitin()
    strata()
