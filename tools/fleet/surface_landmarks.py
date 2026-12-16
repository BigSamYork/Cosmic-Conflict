"""Scenery along the seaways, urban flight corridors and swamp canopy.

A whole landmark shares a single draw. The curtain walls are continuous
strips of actual window and spandrel faces so the lights can never come
away from a building. The natural meshes carry surface tags in UV.y.
"""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector

from build_fleet import Skin
from ground_forms import UP, X, Y, arc, beam, mark, plate, radial, rim, sleeve, sweep, tube, turn
from surface_botany import SPIRAL, blade, root_buttresses, shoot
from surface_settlements import entry, guardrail, sea_deck, windows

SIDES = (-1, 1)


def city(name):
    s = Skin(name, "nyx")
    s.palette.update(paint="595969", frame="383846", glass="2d354c", steel="7c818c",
                     alloy="4c5060", light="bcac8a", stripe="82717c", ceramic="a4a299",
                     copper="9a7253", panel="333648", seal="2b273c")
    s.light_levels = {}
    return s


def office(s, rng, x, y, width, depth, bottom, floors, *, pitch=3.18, projecting=False):
    """A glazed envelope, with runs of occupied rooms sharing a floor."""
    perimeter = []
    posts = []
    corners = [Vector((x + i * width * 0.5, y + j * depth * 0.5, 0))
               for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        bays = max(3, round((b-a).length / 2.31))
        step = (b - a) / bays
        for i in range(bays):
            p = a + step*i
            perimeter += [p, p + step.normalized()*0.116]
            if i % 4 == 0:
                posts.append(p)
    start = len(s.faces)
    z = bottom
    rows = [[p + UP * (z - 0.11) for p in perimeter]]
    for _ in range(floors):
        rows += [[p + UP * (z + h) for p in perimeter] for h in (pitch * 0.68, pitch)]
        z += pitch
    s.rows(rows, "frame", smooth=False)
    for i in range(floors):
        deck = start + 2 * i * len(perimeter)
        vacancy = rng.uniform(0.026, 0.209)
        tint = rng.choice(["paint", "alloy", "frame"])
        active = False
        for j in range(0, len(perimeter), 2):
            active = rng.random() < (0.38 if active else vacancy)
            finish = rng.choice(["glass", "glass", "panel", "seal"])
            opening = deck+j+1
            s.finishes[deck+j] = "steel"
            s.finishes[opening] = "light" if active else finish
            if active:
                gain = rng.uniform(0.27, 0.89)
                color = (1.0, 0.74, 0.47) if rng.random() < 0.72 else (0.44, 0.69, 1.0)
                # Ceiling light above a much darker sill. Blinds and internal
                # partitions introduce a slight lateral falloff in each room.
                shade = rng.uniform(0.39, 0.91)
                for v, weight in zip(s.faces[opening], (0.134, 0.104, 0.937, shade)):
                    s.light_levels[v] = tuple(c * gain * weight for c in color)
            s.finishes[opening + len(perimeter)] = tint
        if i % (2 if projecting else 4) == 0:
            plate(s, (x, y, bottom + pitch*i - 0.056), (width+0.63, depth+0.63, 0.334),
                  "steel" if projecting else "alloy", 0.106)
    for p in posts:
        beam(s, p + UP * (bottom - 0.08), p + UP * (z + 0.112), 0.31, 0.386,
             "paint" if projecting else "steel", bevel=0)
    plate(s, (x, y, z), (width + 0.58, depth + 0.58, 0.425), "alloy", 0.137)
    plate(s, (x, y, z + 0.217), (width - 0.22, depth - 0.22, 0.115), "frame", 0.076)
    return z + 0.26


def air_handler(s, x, y, base, side=1):
    plate(s, (x, y, base + 0.684), (2.66, 3.72, 1.59), "alloy")
    for f in SIDES:
        at = Vector((x, y+f*0.862, base+1.471))
        sleeve(s, at, UP, 0.802, 0.168, "seam", 12)
        rim(s, at + UP*0.084, UP, 0.83, 0.097, 0.132, "steel", 12)
        for i in range(-2, 3):
            p = at + X*i*0.277 + UP*0.11
            w = 0.89 - abs(i)*0.124
            beam(s, p-Y*w, p+Y*w, 0.081, 0.081, "alloy", bevel=0)
    tube(s, [(x, y-1.52, base+0.76), (x, y-2.39, base+0.76),
             (x+side*1.74, y-2.39, base+0.76), (x+side*1.74, y-2.39, base-0.11)],
         0.135, "steel", 7)


def podium(s, x, y, width, depth):
    plate(s, (x, y, 0.16), (width+0.77, depth+0.62, 1.29), "frame")
    plate(s, (x, y, 2.29), (width, depth, 3.21), "panel")
    for sign in SIDES:
        windows(s, (x+sign*width*0.5, y, 2.31), Y*sign, depth-1.54, 6,
                1.89, occupied=0.05, trim="alloy")
        windows(s, (x+width*sign*0.314, y-depth*0.5, 2.24), X, width*0.28,
                3, 1.78, occupied=0.0, trim="alloy")
    entry(s, (x, y-depth*0.5, 0.649), 3.34, 3.04, "alloy")
    plate(s, (x, y, 4.036), (width+1.01, depth+0.92, 0.593), "steel")
    return 4.33


def landmark_vespera():
    """An office slab with an offset lower annex and a recessed plant room."""
    s = city("landmark_vespera")
    rng = Random(s.name)
    base = podium(s, 0, 0, 19.57, 20.58)
    height = office(s, rng, -2.927, 0.18, 13.22, 19.36, base, 16)
    annex = office(s, rng, 6.47, -2.53, 6.47, 15.34, base+0.067, 10, pitch=3.257)
    # Enclosed stair and lift core connecting the two volumes.
    plate(s, (5.02, 7.14, 27.35), (3.52, 4.42, 46.63), "stripe")
    for k in range(3):
        x = 3.68 + k*1.28
        plate(s, (x, 9.46, 27.82), (0.42, 0.41, 46.83), "alloy")
    plate(s, (4.92, 7.04, 50.93), (4.28, 5.12, 0.78), "steel")
    for sign in SIDES:
        plate(s, (-2.927 + sign*6.42, 0.18, height+0.39), (0.31, 19.21, 1.21), "alloy")
        plate(s, (-2.927, 0.18+sign*9.53, height+0.39), (13.04, 0.29, 1.21), "alloy")
    plate(s, (-3.69, 2.82, height+2.01), (7.36, 8.43, 4.17), "paint")
    plate(s, (-3.69, 2.82, height+4.13), (7.69, 8.74, 0.264), "steel")
    for i in range(6):
        plate(s, (-3.69, -1.43, height+0.93+0.42*i), (5.81, 0.21, 0.197), "seal")
    for i in range(3):
        z = height+2.67-i*0.62
        tube(s, [(-0.15, 2.35, z), (1.23, 2.35, z), (1.23, 5.42+i*0.65, z),
                 (1.23, 5.42+i*0.65, height-0.11)], 0.201, "alloy", 7)
    for x in (-6.36, -2.52):
        air_handler(s, x, -4.53, height)
    air_handler(s, 6.73, 1.88, annex, -1)
    return s


def vista_vespera():
    """Setback apartments with a service crown and a supported rooftop aerial."""
    s = city("vista_vespera")
    s.palette.update(paint="727382", steel="939096", panel="404658", stripe="996c60",
                     glass="38445b", light="cdb583")
    rng = Random(s.name)
    base = podium(s, 0, 0, 17.29, 16.44)
    for i, (x, y, w, d, floors) in enumerate([(0, 0, 16.81, 15.79, 6),
            (-1.6, 0.24, 13.34, 14.83, 4), (-2.5, 1.78, 11.25, 11.36, 3),
            (-3.39, 2.13, 8.79, 9.92, 2)]):
        base = office(s, rng, x, y, w, d, base, floors, pitch=3.083, projecting=True)
        if i == 0:
            air_handler(s, 6.77, 1.47, base, -1)
        if i == 1:
            guardrail(s, (-7.98, -6.75, base), (4.78, -6.75, base), 6)
    cap = Vector((-3.41, 2.19, base))
    plate(s, cap + UP*1.246, (5.32, 6.34, 2.67), "paint")
    plate(s, cap + UP*2.587, (5.71, 6.73, 0.31), "alloy")
    for j in range(4):
        beam(s, cap+Vector((-1.94, -3.21, 0.75+j*0.35)), cap+Vector((1.94, -3.21, 0.75+j*0.35)),
             0.21, 0.159, "frame", bevel=0)
    turn(s, cap, UP, [(2.55, 0.909), (2.98, 0.794), (3.28, 0.331),
                      (5.37, 0.237), (5.52, 0.148), (7.36, 0.136)], "steel", 12)
    for j in range(3):
        d = radial(tau*j/3 + 0.08)
        beam(s, cap+d*1.954+UP*2.65, cap+UP*5.31, 0.137, 0.149, "alloy", bevel=0)
        beam(s, cap+UP*5.88, cap+d*0.56+UP*5.88, 0.138, 0.144, "alloy", bevel=0)
        beam(s, cap+d*0.53+UP*5.47, cap+d*0.53+UP*6.76, 0.371, 0.168, "ceramic", up=d)
    sleeve(s, cap+UP*7.39, UP, 0.153, 0.172, "light", 8)
    return s


def offshore_crane(s):
    """A stayed lattice jib with a sheave block hanging clear of the cabin."""
    foot = Vector((7.92, 8.52, 5))
    plate(s, foot + UP*0.236, (5.328, 5.309, 0.83), "frame")
    sleeve(s, foot + UP*0.663, UP, 2.613, 0.619, "steel", 16)
    sleeve(s, foot + UP*1.063, UP, 2.266, 0.388, "seal", 16)
    sleeve(s, foot + UP*1.342, UP, 2.369, 0.41, "paint", 16)
    first, count, step = 1.433, 6, 3.417
    top = foot + UP*(first + count*step)
    side = 1.484
    corners = [Vector((sx*side, sy*side, 0)) for sx, sy in ((-1,-1), (1,-1), (1,1), (-1,1))]
    for i, p in enumerate(corners):
        r = corners[(i + 1) % 4]
        beam(s, foot+p+UP*first, top+p, 0.316, 0.316, "stripe")
        for j in range(count):
            lower = foot+UP*(first+j*step)
            upper = lower+UP*step
            beam(s, upper+p, upper+r, 0.216, 0.217, "steel", bevel=0)
            a, b = (p, r) if j % 2 else (r, p)
            beam(s, lower+a, upper+b, 0.176, 0.196, "stripe", bevel=0)
    plate(s, top-UP*2.906, (5.251, 5.051, 0.517), "frame")
    plate(s, top+Vector((-2.07, -0.173, -1.349)), (1.741, 3.576, 2.705), "steel")
    plate(s, top+Vector((-2.193, -0.173, -1.044)), (1.783, 3.641, 1.235), "glass")
    plate(s, top+Vector((-2.127, -0.173, -0.087)), (1.922, 3.843, 0.284), "stripe")
    tip = top-X*19.773
    pivot = top+X*3.452
    apex = top-X*0.687+UP*7.413
    for sign in SIDES:
        lateral = Y*sign*0.937
        beam(s, pivot+lateral, tip+lateral, 0.351, 0.429, "stripe")
        beam(s, pivot+lateral+UP*1.738, tip+lateral+UP*1.738, 0.257, 0.322, "stripe")
        for i in range(11):
            a = pivot.lerp(tip, i/11) + lateral
            b = pivot.lerp(tip, (i+1)/11) + lateral
            beam(s, a, a+UP*1.738, 0.165, 0.145, "steel", bevel=0)
            beam(s, a, b+UP*1.738, 0.154, 0.128, "stripe", bevel=0)
            if sign > 0:
                beam(s, a, b-Y*1.874, 0.149, 0.115, "stripe", bevel=0)
        beam(s, tip+lateral, tip+lateral+UP*1.738, 0.172, 0.19, "alloy", bevel=0)
        for end in (top-X*3.376, top+X*1.442):
            beam(s, end+lateral+UP*1.65, apex+lateral, 0.392, 0.318, "stripe", taper=0.681)
        for end in (tip+X*0.333, top-X*11.487, pivot):
            tube(s, [end+lateral+UP*1.844, apex+lateral], 0.084, "alloy", 6)
    for p in (apex, top, pivot, tip, tip+UP*1.738):
        beam(s, p-Y*1.113, p+Y*1.113, 0.298, 0.327, "alloy")
    plate(s, pivot+Vector((-0.386, 0, -0.737)), (2.273, 2.652, 1.543), "alloy")
    sleeve(s, tip, Y, 0.482, 1.073, "seal", 12)
    block = tip-UP*9.27
    for sign in SIDES:
        d = X*sign*0.39
        tube(s, [tip+d, block+d], 0.092, "steel", 6)
    sleeve(s, block, Y, 0.49, 0.432, "steel", 12)
    plate(s, block-UP*0.347, (0.489, 0.518, 0.611), "stripe")
    # Return a curved hook to the retaining latch rather than ending in air.
    turn(s, block, UP, [(-0.963, 0.149), (-0.514, 0.184)], "frame", 8)
    hook = [block + Vector((0.408*cos(a), 0, -1.311+0.408*sin(a)))
            for a in (pi/2 + i*1.64*pi/11 for i in range(12))]
    sweep(s, hook, [0.136 - 0.074*(i/11)**5 for i in range(12)], "steel", 7)
    tube(s, [hook[-1], hook[0]], 0.048, "stripe", 6)


def landmark_thalassa():
    """Fixed offshore service deck with a four-column jacket and crane."""
    s = Skin("landmark_thalassa", "tide")
    s.palette.update(paint="45707b", frame="303d48", glass="22404c", steel="949d9a",
                     alloy="59676c", stripe="b68d51", ceramic="c4c8b9", copper="946348",
                     light="ebca94")
    for sign in SIDES:
        for end in SIDES:
            c = Vector((9.1*sign, 15.73*end, 0))
            turn(s, c, UP, [(-10.97, 1.918), (-2.738, 1.734), (1.368, 1.617),
                            (2.37, 2.037), (2.65, 2.181)], "alloy", 16)
            sleeve(s, c-UP*0.167, UP, 1.891, 0.76, "copper", 16)
            sleeve(s, c+UP*1.83, UP, 2.051, 0.461, "frame", 16)
            for d in (-X*sign, -Y*end):
                beam(s, c-UP*3.383, c+d*5.262+UP*2.684, 0.584, 0.766, "steel")
        for half in SIDES:
            x = sign*9.1
            y = half*15.73
            tube(s, [(x, 0, -6.81), (x, y, 1.161)], 0.431, "steel", 10)
            tube(s, [(x, 0, 1.161), (x, y, -6.81)], 0.431, "steel", 10)
            tube(s, [(x, y, -5.94), (-x, y, 1.161)], 0.431, "alloy", 10)
        sleeve(s, (sign*9.1, 0, -2.968), UP, 0.809, 11.96, "alloy", 12)
        beam(s, (sign*9.1, -21.66, 2.593), (sign*9.1, 21.66, 2.593),
             1.788, 1.236, "frame")
    for y in (-20.36, -15.73, -9.363, -3.141, 3.141, 9.363, 15.73, 20.36):
        beam(s, (-12.236, y, 2.99), (12.236, y, 2.99), 0.922, 1.246, "paint")
    plate(s, (0, 0, 3.883), (24.927, 43.997, 1.486), "alloy")
    plate(s, (0, 0, 4.751), (25, 43.911, 0.498), "paint")
    for y in (-17.9, -10.27, -6.45, 0, 8.37, 15.34, 19.46):
        beam(s, (-11.96, y, 4.987), (11.96, y, 4.987), 0.089, 0.081, "alloy", bevel=0)
    for side in SIDES:
        x = 0.23 + side*1.26
        beam(s, (x, 13.83, 4.989), (x, 21.32, 4.989), 0.126, 0.069, "stripe", bevel=0)
        for y in (-7.88, 18.28):
            x = 9.26*side
            plate(s, (x, y, 5.064), (2.89, 1.738, 0.233), "frame")
            plate(s, (x, y, 5.183), (2.518, 1.463, 0.122), "steel")
    for sign in SIDES:
        guardrail(s, (12.08*sign, -21.53, 5), (12.08*sign, 21.53, 5), 14)
        guardrail(s, (-12.08, 21.53*sign, 5), (12.08, 21.53*sign, 5), 8)
        plate(s, (sign*12.42, 0, 4.481), (0.257, 42.81, 0.39), "stripe")
    # Two-storey service house with a windowed control room and utility roof.
    plate(s, (-2.13, 3.914, 7.412), (13.55, 18.68, 5.196), "paint")
    plate(s, (-2.13, 3.914, 9.988), (14.26, 19.391, 0.481), "alloy")
    plate(s, (-2.13, 3.914, 11.87), (13.784, 18.774, 3.651), "ceramic", 0.085)
    for sign in SIDES:
        windows(s, (-2.13, 3.914+sign*9.387, 11.91), -X*sign, 12.377, 8, 1.636, occupied=0.14)
        windows(s, (-2.13+sign*6.892, 3.914, 11.91), Y*sign, 17.12, 9, 1.636, occupied=0.09)
        for end in SIDES:
            plate(s, (-2.13+sign*6.61, 3.914+end*9.13, 9.383), (0.675, 0.66, 8.944), "frame")
    plate(s, (-2.13, 3.914, 13.764), (14.373, 19.46, 0.52), "steel")
    plate(s, (-2.13, 3.914, 14.069), (13.916, 18.887, 0.14), "alloy")
    entry(s, (-5.55, -5.416, 5), 3.31, 3.65)
    entry(s, (0.23, 13.241, 5), 2.17, 3.08, lamp=False, rear=True)
    for sign in SIDES:
        x = -5.87 + sign*0.561
        tube(s, [(x, 13.15, 5.19), (x, 14.146, 5.19), (x, 14.146, 15.19),
                 (x, 13.141, 15.19), (x, 13.141, 13.87)], 0.087, "alloy", 7)
    for i in range(19):
        z = 5.56+i*0.462
        beam(s, (-6.43, 14.146, z), (-5.31, 14.146, z), 0.102, 0.114, "steel", bevel=0)
    for i in range(6):
        beam(s, (1.84, 13.249, 6.684+i*0.386), (3.93, 13.249, 6.684+i*0.386),
             0.272, 0.192, "alloy", bevel=0)
    for x in (-5.667, -2.24):
        air_handler(s, x, 5.214, 14.1)
    for i in range(6):
        x = 0.112 + i*0.712
        tube(s, [(x, -7.315, 4.85), (x, -7.315, 8.877), (x, -5.162, 8.877)],
             0.216, "copper" if i%3 else "steel", 8)
    # A common service rail ties all three deck drums to the building.
    tube(s, [(-7.66, -18.62, 4.82), (-7.66, -18.62, 6.77),
             (8.76, -18.62, 6.77), (8.76, -18.62, 4.82)], 0.392, "alloy", 10)
    for x in (-6.98, -0.893, 5.19):
        c = Vector((x, -13.64, 5.0))
        turn(s, c, UP, [(-0.17, 1.91), (0.31, 2.027), (3.617, 2.027),
                         (3.981, 1.965), (4.507, 1.455), (4.699, 0.492)], "steel", 16)
        for z in (0.549, 3.47):
            rim(s, c+UP*z, UP, 2.103, 0.162, 0.162, "frame", 16)
        tube(s, [c+UP*4.323, c+UP*5.177, c-Y*4.98+UP*5.177,
                 c-Y*4.98+UP*1.767], 0.229, "alloy", 8)
    offshore_crane(s)
    return s


def vista_thalassa():
    """Paired horizontal reservoirs, each held by two bands and saddle plates."""
    s = Skin("vista_thalassa", "tide")
    sea_deck(s, 24.54, 24.7)
    s.palette.update(stripe="a78556", paint="477580", frame="2f3f46", alloy="606c70",
                     ceramic="bdbdb0", steel="939f9e")
    for sign in SIDES:
        x = sign*5.568
        center = Vector((x, 0.42, 10.732))
        turn(s, center, Y, [(-9.064, 0.872), (-8.68, 2.487), (-7.84, 3.601),
                           (-6.682, 4.241), (-5.51, 4.46), (5.51, 4.46), (6.682, 4.241),
                           (7.84, 3.601), (8.68, 2.487), (9.064, 0.872)], "ceramic", 28)
        for end in SIDES:
            p = center+Y*end*4.283
            plate(s, (x, p.y, 5.536), (7.357, 1.964, 1.357), "frame")
            for d in SIDES:
                beam(s, p+X*d*2.934-UP*4.614, p+X*d*3.743-UP*2.648, 1.43, 0.681, "paint")
            arc(s, p, pi+0.381, tau-0.381, 4.86, 0.482, 1.461, "paint", 15, axis=Y)
            rim(s, p, Y, 4.602, 0.214, 0.413, "steel", 28)
            outlet = center+Y*end*9.009
            sleeve(s, outlet, Y, 0.943, 0.342, "alloy", 16)
            sleeve(s, outlet+Y*end*0.413, Y, 0.541, 0.958, "paint", 12)
            tube(s, [outlet+Y*end*0.81, outlet+Y*end*1.878,
                     outlet+Y*end*1.878-UP*5.914], 0.383, "steel", 12)
            rim(s, outlet+Y*end*1.878-UP*2.67, UP, 0.574, 0.283, 0.235, "alloy", 14)
        sleeve(s, center+UP*4.44, UP, 1.029, 0.521, "paint", 18)
        sleeve(s, center+UP*4.712, UP, 1.128, 0.207, "steel", 18)
        tube(s, [center+UP*4.739, center+UP*6.046, (0, 0.42, 16.778)], 0.268, "alloy", 10)
        beam(s, (0, -8.067, 5.968), (x, -10.473, 5.968), 0.538, 0.497, "steel")
    # A maintenance walk reaches the paired vent header from the deck.
    for y in (-7.816, -0.67, 7.416):
        plate(s, (0, y, 10.019), (0.507, 0.502, 10.164), "frame")
    plate(s, (0, -0.079, 15.099), (2.231, 16.442, 0.468), "paint")
    for sign in SIDES:
        x = sign*0.951
        guardrail(s, (x, -8.02, 15.313), (x, 7.922, 15.313), 6)
        tube(s, [(sign*0.537, -8.205, 4.842), (sign*0.537, -8.205, 16.274)],
             0.091, "alloy", 8)
    for i in range(22):
        z = 5.46+0.472*i
        beam(s, (-0.53, -8.205, z), (0.53, -8.205, z), 0.095, 0.093, "steel", bevel=0)
    tube(s, [(0, 0.42, 16.78), (0, 0.42, 19.775)], 0.307, "steel", 10)
    sleeve(s, (0, 0.42, 19.821), UP, 0.481, 0.221, "alloy", 12)
    return s


def landmark_xylo():
    """A fluted, buttressed canopy tree with divided sprays on the outer branches."""
    s = Skin("landmark_xylo", "hive")
    s.palette.update(frame="554334", steel="806847", paint="375e3e",
                     stripe="607941", ceramic="a6a454", copper="745435")
    s.pose_coordinates = {}
    s.pigments = {}
    rng = Random(s.name)
    root_buttresses(s, (0, 0, 0), 7.276, 9.84, 11, rng)
    trunk = [Vector(p) for p in [(0, 0, -2.27), (0.523, 0.224, 4.521),
             (-0.831, 0.813, 13.867), (-0.432, 0.107, 23.832), (0.71, -0.642, 33.761),
             (-0.547, 0.23, 40.846), (-0.707, 0.816, 44.628)]]
    shoot(s, trunk, [3.615, 2.936, 2.207, 1.683, 1.273, 0.717, 0.263],
          "frame", 19, 0.178)
    tips = []
    centers = []
    for i in range(10):
        a = i*SPIRAL + rng.uniform(-0.197, 0.197)
        direction = radial(a)
        across = radial(a+pi/2)
        t = i/9
        at = 1.811 + 3.377*t
        origin = trunk[int(at)].lerp(trunk[int(at)+1], at-int(at))
        length = rng.uniform(8.82, 11.72)*(1.0 - 0.67*t**3)
        fork = origin+direction*(length*0.674)+UP*(6.43-3.12*t)
        elbow = origin+direction*(length*0.381)+UP*(1.71+0.71*t)+across*rng.uniform(-0.683, 0.683)
        tip = fork+direction*(length*0.326)+UP*(3.06-1.147*t)+across*rng.uniform(-0.88, 0.88)
        girth = 1.16-0.748*t
        shoot(s, [origin, elbow, fork, tip], [girth, girth*0.757, girth*0.401, 0.144],
              "frame", 9, 0.064)
        tips.append((tip, a, 1.0, i))
        centers.append((fork, a))
        for sign in SIDES:
            guide = radial(a+sign*rng.uniform(0.85, 1.386))
            end = fork+guide*rng.uniform(2.06, 4.42)+UP*rng.uniform(0.82, 3.416)
            branch = fork.lerp(end, 0.54)+across*sign*0.71-UP*0.843
            shoot(s, [fork, branch, end], [girth*0.381, girth*0.226, 0.084],
                  "frame", 6, 0.063)
            tips.append((end, a+sign*1.31, 0.83, i))
        if i%3 == 1:
            # Lianas hang from sheltered forks and thin toward the ground.
            for j in range(2):
                x = tip.lerp(fork, 0.071*j)
                run = rng.uniform(4.31, 13.75)
                points = [x+across*sin(k*1.236+j)*0.41*k/6 + direction*k*0.091 - UP*(k*run/6)
                          for k in range(7)]
                shoot(s, points, [0.134-0.016*k for k in range(7)], "steel", 5)
    tips.append((trunk[-1], 0.0, 1.21, 10))
    # Each leaf grows from a node on the rachis. Two or three short
    # branchlets divide the spray, with the outer leaves catching more light.
    sprays = []
    for at, heading, size, i in tips:
        for branch in range(3 if i>7 else 2):
            a = heading+(-1.018, 0.863, 2.777)[branch]+rng.uniform(-0.49, 0.43)
            d = radial(a)
            rise = rng.uniform(-1.047, 1.763)
            length = rng.uniform(1.42, 3.034) * size
            mid = at+d*length*0.42+UP*(0.741+rise*0.5)
            tip = at+d*length+UP*rise
            shoot(s, [at, mid, tip], [0.119, 0.094, 0.037], "frame", 5, 0.09)
            sprays.append((at, mid, tip, a, size, i))
    mark(s, 0, "bark")
    start = len(s.vertices)
    for at, mid, tip, a, size, i in sprays:
        for j in range(7):
            sign = 1 if j%2 else -1
            t = 0.036+0.916*j/6.0
            offset = 1.68*(1.0-t**2)*sign
            joint = at.lerp(mid, 2*t) if t<0.5 else mid.lerp(tip, 2*t-1.0)
            reach = rng.uniform(2.25, 3.789)*size*(1.22-0.35*t)
            direction = a+offset+rng.uniform(-0.23, 0.24)
            rise = size*rng.uniform(-1.749, 1.678)
            k = len(s.vertices)
            blade(s, joint, direction, reach, rise, rng.uniform(0.547, 1.023)*size, size*rng.uniform(0.592, 1.263),
                  "paint" if i < 6 or j%4 else "stripe", twist=rng.uniform(-0.42, 0.39),
                  fold=rng.uniform(0.25, 0.42), steps=4, spread=rng.uniform(0.81, 1.137),
                  roll=rng.uniform(-0.811, 0.817))
            # Pinch the base to a narrow petiole inside the woody branch,
            # including the end node where the branch is only 74 mm across.
            for v in range(k, k+3):
                s.vertices[v] = joint.lerp(s.vertices[v], 0.164)
            young = rng.uniform(0.15, 0.47) if i>5 else rng.uniform(0.11, 0.33)
            for v in range(k, len(s.vertices)):
                amount = ((v-k)//3)/4
                s.pigments[v] = ("ceramic", young*amount)
    for at, heading in centers[::2]:
        for j in range(5):
            blade(s, at, heading+SPIRAL*j, rng.uniform(1.236, 2.486), rng.uniform(-1.26, 1.417),
                  0.446, 0.861, "stripe", twist=0.316, fold=0.474, steps=3)
    mark(s, start, "leaf")
    return s


def mushroom(s, rng, x, y, height, width, phase, sides):
    """Rolled cap margin and lamellae lofted continuously into a fluted stipe."""
    drop = rng.uniform(0.058, 0.146)
    skew = radial(phase)
    cross = radial(phase+pi/2)
    foot = Vector((x, y, 0))
    crown = foot+UP*height+skew*width*0.117
    def center(t):
        # Arch through one continuous spine. Its end tangent flows directly
        # into the crown instead of a ring of overlapping root primitives.
        return (foot.lerp(crown, t) + width*sin(pi*t)
                * (0.101*cos(1.187*pi*t)*skew + 0.122*sin(1.063*pi*t)*cross))

    start = len(s.vertices)
    stem = []
    n = 42 if width>5 else 34
    for k, (t, r, flare) in enumerate([
            (-0.064, 0.321, 0.497), (0.008, 0.252, 0.356), (0.041, 0.231, 0.218),
            (0.088, 0.212, 0.117), (0.137, 0.189, 0.066), (0.21, 0.141, 0.046),
            (0.28, 0.126, 0.023), (0.36, 0.111, 0.019), (0.44, 0.102, 0.015),
            (0.51, 0.094, 0.016), (0.61, 0.093, 0.018), (0.69, 0.099, 0.016),
            (0.78, 0.11, 0.021), (0.88, 0.111, 0.026), (0.936, 0.126, 0.029),
            (0.973, 0.162, 0.062), (1.007, 0.184, 0.143), (1.044, 0.192, 0.084)]):
        row = []
        for j in range(n):
            a = j*tau/n
            groove = 0.5+0.5*cos(a*7+1.31*t+phase)
            fan = groove**2*(0.914+0.367*sin(5*a+phase*t))
            d = radial(a+0.176*t+0.056*sin(7*t))
            row.append(center(t) + d * (width * (r+flare*fan)))
            soil = max(0, 0.806-5.32*t)
            s.pigments[start+k*n+j] = ("frame", soil + (1.0-groove)*0.318)
        stem.append(row)
    s.rows(stem, "steel")
    mark(s, start, "stipe")
    # Lift the seam where the fluted veil folds back from the stem.
    collar = center(0.872)
    tissue = len(s.vertices)
    folds = []
    for r, z in [(0.082, -0.064), (0.217, -0.121), (0.271, -0.147), (0.187, 0.041),
                 (0.094, 0.117)]:
        ring = []
        for j in range(30):
            a = j*tau/30
            ring.append(collar + width*(radial(a)*(r+0.018*sin(7*a))
                        + UP*(z+0.031*cos(6*a+phase))))
        folds.append(ring)
    s.rows(folds, "stripe")
    rows = []
    profile = [(0.104, 0.013), (0.277, -0.022), (0.523, -0.121), (0.736, -0.159),
               (0.883, -0.145), (0.966, -0.115), (0.999, -0.043), (0.978, 0.029),
               (0.872, 0.143), (0.661, 0.269), (0.386, 0.352), (0.164, 0.387), (0.037, 0.399)]
    first = len(s.vertices)
    for k, (r, z) in enumerate(profile):
        ring = []
        for j in range(sides):
            a = j*tau/sides
            skewed = a + (0.049*sin(r*4.76+phase) if k<6 else 0)
            fluting = 0.039*sin(4*a+phase) + 0.017*cos(9*a-phase) + 0.012*sin(13*a)
            frill = 0.037*cos(5*a-phase) + 0.015*sin(8*a+1.4*phase)
            gill = 0.071*(j%2)*(sin(pi*(k+0.4)/5.8)**0.7) if k<6 else 0.0
            drape = z - drop*r*cos(a-phase) + r*r*frill - gill
            p = radial(skewed) * (r*(1 + fluting*r))
            p.y *= 0.934
            ring.append(crown + width*(p + UP*drape))
            index = first+k*sides+j
            if k <= 5:
                s.pigments[index] = ("ceramic", 0.029 if j%2 == 0 else 0.461+0.114*r)
            else:
                age = 0.24+0.147*sin(3*a+phase)+0.098*cos(13*r+5*a)
                s.pigments[index] = ("stripe", max(0.0, age+0.314*r**7))
        rows.append(ring)
    start = len(s.faces)
    s.rows(rows, "paint")
    for row in range(6):
        for j in range(sides):
            f = start+row*sides+j
            s.finishes[f] = "frame" if row<5 else "stripe"
            s.smooth[f] = row>4
    mark(s, tissue, "skin")


def vista_xylo():
    """Three ages of the same fruiting body share one root network."""
    s = Skin("vista_xylo", "hive")
    s.palette.update(paint="83555b", stripe="c9ac81", frame="60453e",
                     ceramic="cda58b", steel="aa8c72", copper="75564d")
    s.pigments = {}
    s.pose_coordinates = {}
    rng = Random(s.name)
    mushroom(s, rng, 0, 0, 28.71, 8.91, 2.373, 68)
    mushroom(s, rng, -4.663, 2.47, 14.49, 4.66, 5.183, 46)
    mushroom(s, rng, 4.517, -2.338, 9.61, 3.78, 0.815, 38)
    return s
