"""Cut stone, columnar basalt and fractured glacial ice for surface flights.

All profiles are built in Blender space (+Z up). Larger joints affect the
silhouette. Smaller grain and weathering use the material tags in ground_forms.
"""

from math import cos, pi, sin, tau
from random import Random

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from build_fleet import Skin
from ground_forms import UP, X, Y, beam, mark, radial, sweep

ICE = dict(paint="6898aa", frame="3d697c", stripe="9bbdca", alloy="577f94",
           ceramic="bfcfd5", steel="82a8b7", glass="486f83", seam="344f66")
SAND = dict(paint="ac7e57", frame="725444", stripe="bc946d", alloy="916b52",
            ceramic="c3a27a", steel="9e7556", glass="60786d", seam="715344")
LAVA = dict(paint="554c49", frame="393439", stripe="685955", alloy="494047",
            ceramic="786259", steel="5e5250", glass="46393a", seam="342f35")


def stone(name, palette):
    s = Skin(name, "patrol")
    s.palette.update(palette)
    return s


def bedding(s, rings, colors, crown, bottom=None):
    """A closed volume, with independently coloured beds sharing vertices."""
    start = len(s.faces)
    s.rows(rings, colors[0], smooth=False)
    width = len(rings[0])
    for k in range(len(rings)-1):
        first = start + k*width
        s.finishes[first:first+width] = [colors[k % len(colors)]]*width
    s.finishes[-2:] = [bottom or colors[0], crown]


def ashlar(s, center, size, seed, finish="paint", *, angle=0.0, wear=0.17,
           taper=1.0, shift=(0, 0), rake=(0, 0), cap=None):
    """Hand-cut masonry or a rectangular splinter with an uneven, chipped lip."""
    rng = Random(seed)
    w, d, h = [v*0.5 for v in size]
    cuts = [rng.uniform(0.48, 1.85)*wear for _ in range(8)]
    contour = [(1-cuts[0], 1), (-1+cuts[1], 1), (-1, 1-cuts[2]), (-1, -1+cuts[3]),
               (-1+cuts[4], -1), (1-cuts[5], -1), (1, -1+cuts[6]), (1, 1-cuts[7])]
    rings = []
    u, v = radial(angle), radial(angle+pi/2)
    lower = min(w, d, h)*wear
    for edge in range(4):
        top = edge >= 2
        row = []
        for x, y in contour:
            scale = taper if top else 1.0
            if edge in (0, 3):
                scale -= min(scale*0.33, lower/min(w, d)*rng.uniform(0.22, 0.83))
            z = h if top else -h
            if edge in (1, 2):
                z += (-1 if top else 1)*lower*rng.uniform(0.27, 1.14)
            px = x*w*scale + rng.uniform(-1, 1)*lower*0.17
            py = y*d*scale + rng.uniform(-1, 1)*lower*0.17
            if top:
                px += shift[0]
                py += shift[1]
            z += x*rake[0] + y*rake[1]
            row.append(Vector(center)+u*px+v*py+UP*z)
        rings.append(row)
    bedding(s, rings, [finish], cap or finish)


def ledge(s, base, radii, height, seed, *, sides=9, lean=(0, 0), slope=(0, 0),
          strata, jitter=0.21, phase=0.0):
    """Sheared polygonal strata. Preserve the joint across eroded recesses."""
    rng = Random(seed)
    rim = []
    for j in range(sides):
        a = (j+rng.uniform(-0.23, 0.23))*tau/sides+phase
        r = rng.uniform(1-jitter, 1+jitter)
        rim.append((r*cos(a), r*sin(a), rng.uniform(-0.019, 0.019)))
    rings = []
    for t, scale, _ in strata:
        row = []
        for x, y, dz in rim:
            w = scale*(1+rng.uniform(-0.31, 0.31)*jitter)
            z = height*(t+dz) + x*slope[0] + y*slope[1]
            row.append(Vector(base) + Vector((x*w*radii[0] + lean[0]*t,
                                               y*w*radii[1] + lean[1]*t, z)))
        rings.append(row)
    colors = [f for _, _, f in strata]
    bedding(s, rings, colors[:-1], colors[-1])


def serac(s, p, rx, ry, h, lean, seed, *, crest=0.58, taper=0.77):
    """A broken block of glacial ice with a sloping, snow-lit fracture face."""
    rng = Random(seed)
    angle = rng.random()*tau
    rise = min(rx*crest, h*0.19)
    bed = rng.uniform(0.31, 0.71)
    ledge(s, p, (rx, ry), h, seed, sides=rng.choice([6, 7, 8]), lean=lean, phase=angle,
          slope=(cos(angle)*rise, sin(angle)*rise), jitter=0.164,
          strata=[(0.0, 0.938, "frame"), (0.087, 1.0, "alloy"), (bed, 0.99, "steel"),
                  (bed+0.028, 1.025, "paint"), (0.897, taper+0.08, "steel"),
                  (0.979, taper, "stripe"), (1.0, taper*0.792, "ceramic")])


def ice_calving():
    s = stone("ice_calving", ICE)
    serac(s, (-0.082, -0.124, -2.336), 1.208, 1.179, 4.792, (0.48, 0.254),
          128, crest=0.245, taper=0.726)
    ashlar(s, (-0.648, -0.114, 0.304), (1.083, 1.68, 3.445), 76, "steel",
           angle=0.243, wear=0.381, shift=(-0.284, 0.23), rake=(0.319, 0.17), cap="stripe")
    ashlar(s, (0.979, 0.13, -0.437), (1.057, 1.44, 2.922), 67, "paint",
           angle=-0.34, wear=0.283, shift=(-0.258, -0.121), rake=(-0.321, 0.19), cap="ceramic")
    for j, x in enumerate((0.211, -0.67, -0.447)):
        serac(s, (x, -0.82, -1.579+j*0.686), 0.473, 0.47, 1.379, (-0.217, 0.124),
              22+j, taper=0.458)
    # Oblique shear flakes remain keyed into the larger broken planes.
    for j in range(7):
        n = radial(j*2.412)
        p = n*0.979
        ashlar(s, (p.x, p.y, 0.431+0.758*cos(j)), (0.61, 0.399, 1.867+0.517*sin(j)),
               221+j, "paint" if j%2 else "steel", angle=j*2.412+pi/2,
               wear=0.443, taper=0.47, shift=(-0.205, -0.043), rake=(0.233, 0.141), cap="stripe")
    mark(s, 0, "ice")
    return s


def ice_cornice():
    s = stone("ice_cornice", ICE)
    # A continuous ice face contacts the substrate. Large parallel shears
    # and smaller rifts undercut the pressure lip over the flight corridor.
    for j, (x, y, w, h, dx, dy) in enumerate([
            (17.03, 0.08, 4.39, 42.0, -1.34, -0.46), (14.54, -2.23, 2.2, 34.46, -1.36, -0.91),
            (17.78, 2.64, 2.61, 39.7, -3.01, 0.43), (14.1, 1.6, 2.71, 27.51, -1.6, -0.97),
            (18.876, -2.591, 2.429, 36.4, -0.31, 0.193)]):
        serac(s, (x, y, -3.139), w, w*0.763, h, (dx, dy), 240+j, taper=0.842)
    # Cross sections are in YZ planes. Front and back do not have matching
    # widths or roof pitch. The lip overlaps the calving block at Y=38.4.
    rows = []
    for x, y, z, roof, w in [(-0.638, 0.035, 38.417, 39.933, 1.639),
                              (0.789, 0.153, 38.145, 40.811, 2.569),
                              (3.921, -0.217, 37.279, 40.567, 2.997),
                              (6.934, 0.46, 35.68, 41.185, 3.437),
                              (9.327, -0.073, 34.229, 40.847, 3.127),
                              (11.919, -0.231, 31.187, 39.654, 3.529),
                              (13.69, 0.153, 25.697, 40.139, 3.95),
                              (17.8, 0, 21.3, 38.782, 3.71)]:
        h = roof-z
        rows.append([(x, y+w*l, z+h*t) for l, t in
                     [(0.71, 1), (-0.87, 0.963), (-1.01, 0.801), (-0.89, 0.748),
                      (-1.0, 0.591), (-0.73, 0.196), (-0.312, 0.03), (0.214, 0),
                      (0.77, 0.113), (1.0, 0.474), (0.94, 0.827)]])
    start = len(s.faces)
    s.rows(rows, "paint", smooth=False)
    for k in range(start, len(s.faces)-2):
        s.finishes[k] = ("ceramic", "stripe", "steel", "paint", "alloy", "frame",
                         "frame", "alloy", "paint", "steel", "stripe")[(k-start)%11]
    rng = Random(50313)
    for j in range(28):
        x = rng.uniform(1.372, 13.92)
        y = rng.uniform(-1.813, 2.024)
        z = 38.672-0.039*x*x
        r = rng.uniform(0.132, 0.47)
        length = rng.uniform(1.567, 4.352)+min(2.46, x*0.193)
        sweep(s, [(x, y, z+1.084), (x+0.136, y, z),
                  (x+rng.uniform(-0.22, 0.22), y-0.106, z-length*0.573),
                  (x-0.121, y+0.1, z-length)], [r*1.17, r*1.108, r*0.531, 0.021],
              "steel" if j%3 else "paint", 6, smooth=False)
    for j in range(12):
        x = rng.uniform(3.7, 15.67)
        z = 39.243-0.101*x
        y = rng.choice((-1, 1))*2.39
        ashlar(s, (x, y, z), (rng.uniform(1.84, 3.39), 1.551, rng.uniform(1.583, 2.917)),
               j+421, "steel" if j%2 else "paint", angle=rng.uniform(-0.24, 0.24),
               wear=0.392, shift=(-0.391, 0.061), rake=(0.271, 0.21), cap="stripe")
    mark(s, 0, "ice")
    return s


def _pressure_block(s, base, radii, height, lean, rake, angle, seed, width, profile):
    """A crevassed block of pressure ice with an overhanging cap of firn."""
    rng = Random(seed)
    u, v = radial(angle), radial(angle + pi/2)
    rim = []
    for i in range(width):
        a = tau * (i + rng.uniform(-0.17, 0.17)) / width
        r = rng.uniform(0.9, 1.09) / (cos(a)**4 + sin(a)**4)**0.25
        rim.append((r*cos(a), r*sin(a), rng.uniform(-0.021, 0.021)))
    rings = []
    for t, scale in profile:
        row = []
        for x, y, chip in rim:
            r = scale * rng.uniform(0.93, 1.075)
            z = height * (t + chip + t*(x*rake[0] + y*rake[1]))
            row.append(Vector(base) + u*(x*radii[0]*r) + v*(y*radii[1]*r)
                       + Vector((lean[0]*t, lean[1]*t, z)))
        rings.append(row)
    s.rows(rings, "paint")


def _firn_joint(s):
    """Bind the pressure fractures with wind pack, keeping one collision skin."""
    import bpy
    from mathutils.noise import noise

    mesh = bpy.data.meshes.new("Joined ice")
    mesh.from_pydata(s.vertices, [], s.faces)
    mesh.update()
    volume = bpy.data.objects.new("Pressure ice", mesh)
    bpy.context.scene.collection.objects.link(volume)
    remesh = volume.modifiers.new("Snow bridges", "REMESH")
    remesh.mode = 'VOXEL'
    remesh.voxel_size = 0.117
    collapse = volume.modifiers.new("Preserve ledges", "DECIMATE")
    collapse.decimate_type = 'COLLAPSE'
    collapse.use_collapse_triangulate = True
    graph = bpy.context.evaluated_depsgraph_get()
    # Match the former 3,120-triangle budget with a single closed mesh.
    full = volume.evaluated_get(graph).data
    collapse.ratio = min(1.0, 3072 / max(1, len(full.loop_triangles)))
    graph.update()
    skin = volume.evaluated_get(graph).data
    s.vertices, s.faces, s.finishes, s.smooth, s.pigments = [], [], [], [], {}
    for v in skin.vertices:
        p = v.co.copy()
        # Broad ablation scallops cut across the edge of harder glacial ice.
        face = Vector((p.x*1.09 - p.z*0.14, p.y*1.21 + p.z*0.08, p.z*0.75))
        ablation = 0.039*noise(face) + 0.013*noise(face*3.17)
        s.vertices.append(p + v.normal * ablation)
        snow = max(0.0, min(1.0, 0.76*v.normal.z + 0.11 + 0.12*noise(face*1.9)))
        s.pigments[v.index] = ("ceramic", snow)
    for poly in skin.polygons:
        smooth = all(poly.normal.dot(skin.vertices[i].normal) > 0.35 for i in poly.vertices)
        s.face(poly.vertices, "paint", smooth)
    bpy.data.objects.remove(volume, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def landmark_cryo():
    s = stone("landmark_cryo", ICE)
    s.palette.update(paint="5890a1", ceramic="c2d9e2")
    # One thick curling lip is splitting along two large crevasses. The
    # snow cap partly overhangs an undercut, exposing dense ice beneath.
    profile = [(0, 0.98), (0.19, 0.97), (0.37, 0.96), (0.54, 0.97), (0.67, 0.83),
               (0.76, 0.91), (0.81, 0.97), (0.88, 0.78), (0.92, 0.82), (0.963, 0.91),
               (0.982, 0.82), (1.0, 0.56)]
    for j, (x, y, rx, ry, h, dx, dy, ax, ay, angle) in enumerate([
            (-0.18, -0.09, 2.64, 2.02, 24.5, 0.87, 0.76, -0.047, 0.036, 0.57),
            (-1.62, 0.16, 2.61, 1.58, 18.4, -1.56, -0.82, 0.062, -0.06, 1.92),
            (1.61, -0.59, 2.07, 1.71, 20.3, 1.16, -0.77, 0.042, -0.079, 0.73)]):
        _pressure_block(s, (x, y, -3.18), (rx, ry), h, (dx, dy), (ax, ay), angle,
                        512+j, 16, profile)
    # Broken walls intersect each other at different heights and widen
    # near the buried toes, where a fresh fall has obscured the ice.
    shelf = [(0, 1.0), (0.27, 0.89), (0.61, 0.81), (0.74, 0.83), (0.88, 0.68),
             (0.93, 0.73), (0.98, 0.61), (1.0, 0.42)]
    for j, (x, y, rx, ry, h, dx, dy, ax, ay, angle) in enumerate([
            (-0.67, -1.89, 2.51, 1.31, 12.6, -1.05, -0.63, 0.10, 0.12, 0.24),
            (0.07, 1.51, 1.81, 1.86, 15.6, 0.05, 0.24, 0.16, -0.10, 2.24),
            (2.08, 0.62, 2.44, 1.44, 10.6, 0.96, 0.64, -0.24, -0.06, 1.27),
            (-2.19, 0.75, 1.87, 1.84, 12.9, -1.11, 0.69, 0.12, -0.09, 2.39),
            (1.55, -1.35, 2.37, 1.48, 8.3, 0.46, -0.75, -0.08, -0.19, 0.27),
            (-1.89, -1.14, 1.68, 1.24, 17.6, -0.29, -0.69, 0.16, 0.03, 0.97)]):
        _pressure_block(s, (x, y, -3.23), (rx, ry), h, (dx, dy), (ax, ay), angle,
                        459+j, 11, shelf)
    rng = Random(70135)
    rubble = [(0, 1.03), (0.49, 0.87), (0.89, 0.81), (1.0, 0.46)]
    for j in range(9):
        a = j*2.39996
        d = radial(a)
        p = Vector((d.x*3.11, d.y*2.19, -2.82))
        h = rng.uniform(5.68, 10.16)
        _pressure_block(s, p, (rng.uniform(1.08, 1.85), rng.uniform(1.26, 1.81)), h,
                        (-d.x*0.35, -d.y*0.21), (0.07, 0.078), a + 1.61,
                        728+j, 7, rubble)
    # Separate lobes of snow settle against the lower shelves, swept up
    # along one flank so the windward edge still shows patches of blue.
    drift = [(0, 1.0), (0.35, 1.04), (0.57, 1.11), (0.83, 0.91), (1.0, 0.63)]
    for j in range(7):
        a = j*tau/7 - 0.42
        d = radial(a)
        p = Vector((d.x*4.71, d.y*3.13, -2.61))
        h = 5.37 + 0.84*sin(a*2.1)
        _pressure_block(s, p, (2.28, 1.96), h, (-d.x*1.89, -d.y*1.42),
                        (0.09, 0.27), a + pi/2, 61+j, 8, drift)
    _firn_joint(s)
    # Preserve the pilot's clearance at all rotations and the original
    # bearing depth on the steeper banks.
    for axis, (lo, hi) in enumerate([(-5.38, 4.70), (-3.45, 3.66), (-3.806, 22.039)]):
        low = min(v[axis] for v in s.vertices)
        high = max(v[axis] for v in s.vertices)
        for v in s.vertices:
            v[axis] *= lo/low if v[axis] < 0 else hi/high
    for v in s.vertices:
        ratio = min(1.0, 5.382 / max(v.xy.length, 0.01))
        v.x *= ratio
        v.y *= ratio
    mark(s, 0, "ridge")
    return s


def vista_cryo():
    s = stone("vista_cryo", ICE)
    # A hollow weathered throat flanked by uneven blocks of glacial ice.
    # The bridge shares a cross section from foot to foot to avoid a seam
    # or hovering keystone in the middle of the span.
    rows = []
    for j in range(15):
        a = j*pi/14
        center = Vector((4.698*cos(a)-0.692*sin(a), 0.135*sin(a*3+0.258),
                         1.327 + 13.499*sin(a)))
        outward = Vector((cos(a), 0, sin(a)))
        thick = 2.162 + 0.383*sin(j*1.938)
        depth = 1.79 + 0.473*sin(j*1.078)
        rows.append([center+outward*r*thick+Y*(depth*d) for r, d in
                     [(1.11, 0.441), (0.891, 0.951), (0.127, 1.084), (-0.648, 0.86),
                      (-1.0, 0.292), (-0.921, -0.501), (-0.467, -0.93), (0.25, -0.946),
                      (0.607, -1.09), (0.847, -0.73)]])
    start = len(s.faces)
    s.rows(rows, "paint", smooth=False)
    for k in range(start, len(s.faces)-2):
        s.finishes[k] = ("stripe", "steel", "paint", "frame", "alloy", "frame",
                         "paint", "steel", "stripe", "ceramic")[(k-start)%10]
    for sign in (-1, 1):
        for i, (x, y, w, h) in enumerate([(4.73, 0, 2.579, 11.498), (6.31, 0.21, 1.8, 7.26),
                                           (5.812, -1.04, 1.489, 7.928), (4.216, 1.02, 1.763, 8.62)]):
            serac(s, (x*sign, y, -2.076), w, w*0.91, h*(1+sign*0.141),
                  (-0.171*sign*i, 0.24), i+sign*46)
    for j in range(13):
        a = j*pi/12
        x = 4.631*cos(a)-0.677*sin(a)
        z = 0.68+11.73*sin(a)
        serac(s, (x, -1.244, z), 1.184+0.33*sin(j*2), 1.143, 2.915+0.84*sin(j*0.97),
              (cos(a)*0.675, -0.031), j+326, taper=0.732)
    for j in range(22):
        a = pi*(j+0.357)/22
        x = 4.631*cos(a)-0.677*sin(a)
        z = 0.851+12.673*sin(a)
        ashlar(s, (x, 1.547, z), (1.676, 1.146, 2.177+1.226*sin(j*1.21)),
               j+346, "steel" if j%3 else "paint", angle=0.172*sin(j), wear=0.397,
               taper=0.773, shift=(-0.571*cos(a), 0.118), rake=(0.711*cos(a), 0.231), cap="stripe")
    ceiling = BVHTree.FromPolygons(s.vertices, s.faces)
    for j in range(17):
        origin = Vector((-3.19+j*0.31, 0.735*sin(j*1.615), 8.482))
        hit = ceiling.ray_cast(origin, UP, 9.0)[0]
        if hit is None:
            continue
        root = hit + UP*0.235
        sweep(s, [root, root-UP*0.535, root-UP*(1.131+1.124*abs(cos(j*0.721)))],
              [0.331, 0.239, 0.029], "steel", 6, smooth=False)
    mark(s, 0, "ice")
    return s


def talus(s, center, scale, count, seed, *, dark=True):
    """Small embedded angular fragments along the foot of a larger outcrop."""
    rng = Random(seed)
    face = BVHTree.FromPolygons(s.vertices, s.faces)
    for j in range(count):
        angle = j*2.39996+seed
        normal = radial(angle)
        # Project onto the actual foot of each block. The same detail
        # remains attached when a tall base is partly buried on a dune.
        hit = face.ray_cast(Vector(center)+normal*(max(scale)*1.54), -normal)[0]
        if hit is None:
            continue
        w = rng.uniform(0.172, 0.52)*min(scale)
        at = hit + normal*(w*0.136) - UP*(w*0.38)
        finish = rng.choice(["frame", "paint", "steel"] if dark else ["paint", "alloy", "steel"])
        ledge(s, at, (w*0.748, w*0.557), w*rng.uniform(0.77, 1.48), seed*11+j,
              phase=angle, sides=6, slope=(w*0.152, -w*0.094), lean=(w*0.137, -w*0.081),
              strata=[(0, 0.907, finish), (0.406, 1.074, finish),
                      (0.807, 0.818, finish), (1, 0.461, "paint")])


def landmark_ignis():
    s = stone("landmark_ignis", LAVA)
    ledge(s, (0, 0, -1.714), (3.337, 2.814), 3.058, 8, sides=13, lean=(0.398, -0.159),
          slope=(0.187, 0.329), strata=[(0.0, 0.843, "frame"), (0.381, 1.017, "alloy"),
                                        (0.747, 0.9, "frame"), (0.791, 0.849, "paint"),
                                        (0.93, 0.861, "steel"), (1.0, 0.732, "paint")])
    # Cooling splits cut across a broad, inclined cap. A loose slab sits
    # below each shelf where it detached from the main mass.
    for j, (x, y, w, d, z, h, heading) in enumerate([
            (0.376, 0.523, 3.483, 2.416, 0.472, 2.762, -0.28),
            (-1.294, -0.163, 1.554, 3.191, 0.314, 2.069, 0.113),
            (0.685, -0.938, 2.731, 1.981, 0.353, 1.683, -0.193),
            (2.193, -0.263, 1.961, 2.836, 0.137, 1.569, -0.497),
            (0.684, 1.95, 2.357, 1.442, -0.018, 1.629, 0.084),
            (-0.968, -2.144, 2.358, 1.058, -0.063, 1.344, 0.379)]):
        ledge(s, (x, y, z), (w*0.612, d*0.613), h, 671+j, phase=heading,
              sides=9, lean=(0.254, -0.216), slope=(0.226, -0.173), jitter=0.183,
              strata=[(0, 1.039, "frame"), (0.331, 0.959, "alloy"),
                      (0.674, 0.818, "frame"), (0.703, 0.74, "paint"),
                      (0.762, 0.809, "paint" if j%2 else "steel"), (1, 0.523, "steel")])
    talus(s, (0, 0, -0.026), (3.121, 2.685, 2.132), 14, 67)
    mark(s, 0, "basalt")
    return s


def vista_ignis():
    s = stone("vista_ignis", LAVA)
    ledge(s, (0, 0, -1.479), (2.039, 1.929), 3.186, 85, sides=12,
          lean=(0.241, -0.107), slope=(0.186, -0.09), strata=[
              (0.0, 1.0, "frame"), (0.54, 1.0, "alloy"), (0.77, 0.92, "paint"),
              (0.81, 0.879, "frame"), (1.0, 0.776, "paint")])
    rng = Random(8971)
    # A rough hexagonal lattice. Joints along the columns break at
    # different depths, with an occasional detached cap edge.
    sites = [(0.041, 0.053, 7.061, 0.739)]
    for i in range(6):
        a = i*pi/3+0.423
        sites.append((1.081*cos(a), 1.067*sin(a), rng.uniform(3.358, 6.539), 0.628))
    for i in range(9):
        a = i*tau/9+0.021
        sites.append((1.73*cos(a), 1.609*sin(a), rng.uniform(1.389, 4.395), 0.569))
    for j, (x, y, h, r) in enumerate(sites):
        seam = rng.uniform(0.437, 0.728)
        color = rng.choice(["alloy", "paint", "steel"])
        ledge(s, (x, y, -0.477), (r*1.04, r), h+0.477, 348+j,
              sides=rng.choice([5, 6, 6, 7]), lean=(0.074*h, -0.182), phase=0.196+j*0.096,
              slope=(0.183*cos(1.967*j), 0.205*sin(1.173*j)), jitter=0.083, strata=[
                  (0, 1.073, "frame"), (0.327, 1.054, color), (seam, 0.934, "frame"),
                  (seam+0.013, 0.902, "alloy"), (seam+0.042, 0.943, color),
                  (0.949, 0.89, "steel"), (0.998, 0.73, "stripe")])
    talus(s, (0, 0, 0.017), (2.017, 1.857, 1.183), 11, 654)
    mark(s, 0, "basalt")
    return s


def landmark_kharon():
    s = stone("landmark_kharon", SAND)
    # Stepped foundations remain buried below a sloping sand shoulder.
    ashlar(s, (0, 0, -1.41), (14.37, 15.413, 7.06), 73, "alloy", wear=0.263, taper=0.944)
    ashlar(s, (0.234, 0, 2.037), (13.944, 14.558, 1.914), 85, "steel", wear=0.23)
    ashlar(s, (0.047, 0.102, 3.187), (12.733, 13.261, 1.341), 202, "stripe", wear=0.276)
    # A continuous inner shaft behind fitted courses and cracked lintels.
    ashlar(s, (0, 0, 19.43), (9.183, 9.482, 32.84), 208, "frame", taper=0.401)
    rng = Random(8115)
    h = 3.41
    for k, height in enumerate((3.128, 3.681, 4.161, 2.395, 4.52, 4.279, 3.28, 2.626, 4.218)):
        w = 11.377-0.207*h
        scale = (w-0.207*height)/w
        if k in (0, 2, 5, 6):
            for side in (-1, 1):
                ashlar(s, (side*w*0.245, 0, h+height*0.5), (w*0.508, w*1.101, height+0.163),
                       671+k*2+side, "paint" if side < 0 else "steel", wear=0.141,
                       taper=scale, shift=(side*w*(scale-1)*0.244, rng.uniform(-0.17, 0.17)))
        else:
            ashlar(s, (rng.uniform(-0.129, 0.129), 0, h+height*0.5),
                   (w, w*1.094, height+0.198), 65+k, "steel" if k%3==1 else "paint",
                   angle=0.031*sin(k), wear=0.17, taper=scale)
        if k in (0, 3, 6, 8):
            ashlar(s, (0, 0, h+height), (w*scale+0.648, w*1.094*scale+0.678, 0.741),
                   819+k, "stripe", wear=0.187, taper=0.981)
        h += height
    ashlar(s, (0, 0, h+0.633), (4.826, 5.187, 1.476), 876, "alloy", wear=0.161)
    ashlar(s, (0, 0, h+1.538), (5.371, 5.817, 0.779), 404, "stripe", wear=0.253)
    ashlar(s, (0, 0, h+4.628), (4.683, 4.735, 5.764), 410, "paint", wear=0.232,
           taper=0.251, shift=(0.125, -0.251), rake=(0.233, -0.467), cap="ceramic")
    for side in (-1, 1):
        for j in (-1, 1):
            ashlar(s, (side*4.313, j*4.675, 7.532), (3.526, 3.309, 8.899),
                   531+3*j+side, "alloy", wear=0.234, taper=0.558, shift=(-side*0.938, -j*0.731))
        # A weathered inset strip of verdigris running through the panel.
        beam(s, (0.0, side*5.929, 4.715), (0.0, side*2.822, 30.871),
             0.963, 0.458, "alloy", up=Y, taper=0.698)
        beam(s, (0.0, side*6.017, 5.113), (0.0, side*2.968, 30.617),
             0.19, 0.347, "glass", up=Y, taper=0.68)
    talus(s, (0, 0, 0), (7.263, 7.595, 4.153), 9, 91, dark=False)
    mark(s, 0, "sandstone")
    return s


def vista_kharon():
    s = stone("vista_kharon", SAND)
    # Wind-cut fins and alternating beds of hard rock and softer sediment.
    ledge(s, (-0.659, -0.09, -4.63), (7.39, 5.537), 10.184, 931, sides=15,
          slope=(0.441, -0.273), strata=[(0, 1, "frame"), (0.406, 1.034, "alloy"),
                                        (0.756, 0.911, "steel"), (0.91, 0.789, "paint"),
                                        (1.0, 0.651, "stripe")])
    for i, (x, y, w, h, dx, dy) in enumerate([
            (-1.839, 1.039, 4.155, 33.297, 0.997, -1.167),
            (2.939, -1.53, 3.261, 22.071, 1.12, 0.087),
            (-4.735, -1.135, 2.605, 14.615, -0.846, -0.615)]):
        ledge(s, (x, y, -1.11), (w, w*0.838), h+1.11, 953+i, sides=12,
              slope=(0.331, 0.189), lean=(dx, dy), jitter=0.128, phase=0.375*i, strata=[
                  (0, 1.23, "frame"), (0.208, 1.041, "alloy"), (0.264, 0.994, "paint"),
                  (0.311, 0.823, "steel"), (0.414, 0.782, "paint"), (0.455, 0.913, "stripe"),
                  (0.49, 0.88, "alloy"), (0.523, 0.739, "steel"), (0.646, 0.573, "paint"),
                  (0.704, 0.695, "stripe"), (0.735, 0.701, "paint"), (0.765, 0.676, "alloy"),
                  (0.786, 0.515, "steel"), (0.893, 0.493, "paint"), (0.929, 0.561, "stripe"),
                  (0.963, 0.538, "paint"), (1, 0.366, "ceramic")])
        for j in range(4):
            u = radial((j*0.25+i*0.16)*tau)
            ledge(s, Vector((x, y, -1))+u*(w*0.716), (w*0.29, w*0.425),
                  h*(0.452+0.279*cos(j*1.318)), 39+j+i*3, sides=6, jitter=0.218,
                  lean=(dx*0.537-u.x*0.873, dy*0.479-u.y*0.766), slope=(0.355, 0.206),
                  strata=[(0, 1.25, "alloy"), (0.318, 0.96, "paint"),
                          (0.855, 0.726, "alloy"), (1, 0.488, "stripe")])
    talus(s, (-0.573, 0, 0), (6.92, 5.166, 4.17), 11, 765, dark=False)
    mark(s, 0, "sandstone")
    return s


def ruin_keystone():
    """The upper shoulders seat against the cut underside of ruin_corbel."""
    s = stone("ruin_keystone", SAND)
    # A split wedge with wider upper courses and a recessed center bed.
    ashlar(s, (0.026, 0.097, -1.377), (2.412, 2.457, 1.632), 982, "alloy",
           taper=1.148, shift=(-0.054, -0.048), wear=0.297, rake=(0.09, 0.031))
    ashlar(s, (0, 0, -0.574), (2.896, 2.801, 0.332), 105, "frame",
           taper=1.021, wear=0.227, rake=(0.102, 0.043))
    ashlar(s, (-0.017, 0, 0.543), (2.847, 2.857, 2.184), 991, "paint",
           taper=1.137, shift=(0.076, 0.026), wear=0.176, rake=(0.072, 0.011))
    ashlar(s, (0.011, 0, 1.833), (3.462, 3.032, 0.629), 1007, "stripe",
           taper=0.988, wear=0.274, rake=(0.039, 0.05))
    for side in (-1, 1):
        y = side*1.41
        ashlar(s, (0.017, y, 0.537), (1.554, 0.239, 1.491),
               789+side, "alloy", taper=1.13, wear=0.178)
        for j in (-1, 1):
            beam(s, (0, y+side*0.074, -0.091), (j*0.614, y+side*0.074, 0.653),
                 0.093, 0.194, "glass", up=Y)
            beam(s, (j*0.182, y+side*0.051, 0.59), (j*0.486, y+side*0.052, 1.073),
                 0.094, 0.184, "stripe", up=Y)
    mark(s, 0, "sandstone")
    return s


def ruin_corbel():
    s = stone("ruin_corbel", SAND)
    # Bonded courses form a continuous pier behind the broken footings.
    ashlar(s, (9.152, 0, 0.418), (8.917, 8.742, 5.293), 111,
           "steel", wear=0.238, taper=0.911)
    ashlar(s, (9.0, 0, 14.079), (5.714, 5.673, 25.782), 410, "frame",
           wear=0.12, taper=0.872)
    rng = Random(917)
    z = 2.716
    for i, step in enumerate((1.381, 3.511, 3.438, 1.337, 3.69, 3.376, 2.735, 2.47, 2.01, 1.108)):
        w = 7.911-z*0.063 + (0.679 if step < 2 else 0.0)
        x = 9.059+rng.uniform(-0.073, 0.073)
        if i in (2, 5, 6, 8):
            for side in (-1, 1):
                ashlar(s, (x, side*w*0.241, z+step*0.5), (w, w*0.505, step+0.127),
                       117+i*3+side, "paint" if side == 1 else "steel",
                       wear=0.237, taper=0.983, angle=rng.uniform(-0.034, 0.034))
        else:
            ashlar(s, (x, 0, z+step*0.5), (w, w*0.989, step+0.123),
                   117+i*17, "stripe" if step < 2 else "paint",
                   wear=0.212, taper=0.947, angle=rng.uniform(-0.034, 0.034))
        z += step
    # A narrow relic of an arch reaches over the drop. The wedge at
    # local (0, 0, 36) fills the step just below the last surviving lintel.
    for j, (x, width, depth, h) in enumerate([(8.487, 7.093, 6.754, 2.39),
                                              (7.437, 7.489, 6.23, 2.976),
                                              (6.445, 7.314, 5.935, 2.212)]):
        ashlar(s, (x, 0, z+h*0.5), (width, depth, h+0.168), 912+j, "steel" if j==1 else "paint",
               wear=0.183, shift=(-0.718, -0.034), taper=0.956, rake=(-0.123, 0.104))
        z += h
    ashlar(s, (5.422, 0.129, (z+38.328)*0.5),
           (6.678, 5.711, 38.628-z), 8312, "paint", wear=0.167, taper=1.027)
    ashlar(s, (4.572, 0.112, 38.67), (10.642, 5.822, 1.536), 8456, "stripe",
           wear=0.229, shift=(0.282, -0.309), taper=0.893, rake=(-0.084, -0.074))
    for x, w, h in ((2.076, 3.235, 1.072), (4.815, 2.777, 2.228), (7.573, 2.948, 1.522)):
        ashlar(s, (x, 0.084, 39.13+h*0.4), (w, 4.495, h), 817+int(x),
               "steel", wear=0.427, taper=0.77, rake=(0.219, 0.134), cap="stripe")
    for side in (-1, 1):
        for j in range(3):
            ashlar(s, (11.954, side*1.461, 5.353+j*4.896),
                   (2.231, 2.847, 5.081), 432+j+side, "alloy", wear=0.278,
                   taper=0.811, shift=(-0.417, -side*0.187))
        for j in range(4):
            beam(s, (9.829, side*3.54, 4.291+j*5.541),
                 (9.211, side*3.191, 9.98+j*5.541),
                 0.854, 0.631, "alloy", up=Y, taper=0.796)
    talus(s, (9.146, 0, 0.197), (4.159, 4.21, 2.116), 9, 132, dark=False)
    mark(s, 0, "sandstone")
    return s


def ruin_arch():
    s = stone("ruin_arch", SAND)
    # The foot centers are sampled by GroundArt.seat_piers before placing
    # the mesh. The arch can settle into the terrain at either shoulder.
    for side in (-1, 1):
        x = side*12.0
        ashlar(s, (x, 0, 0.493), (7.852, 8.347, 6.139), 404+side, "alloy", wear=0.231, taper=0.911)
        ashlar(s, (x, 0, 14.061), (5.111, 5.213, 26.213), 83+side, "frame", wear=0.131)
        z = 3.316
        for j, height in enumerate((1.177, 3.699, 2.381, 3.677, 1.262, 3.613, 3.591, 2.673, 1.814)):
            w = 6.592 + (0.416 if height < 2 else -0.286)
            if (j+side)%3 == 1 and height > 2:
                for dy in (-1, 1):
                    ashlar(s, (x, dy*1.535, z+height*0.5), (w, 3.167, height+0.172),
                           419+j*5+dy*side, "paint" if dy==1 else "steel",
                           wear=0.198, angle=0.019*side, taper=0.984)
            else:
                ashlar(s, (x+0.111*cos(j+side), 0.091*sin(j*side), z+height*0.5),
                       (w, w*1.044, height+0.191), 68+j*53+side,
                       "stripe" if height < 2 else "paint", wear=0.231, taper=0.974)
            z += height
        talus(s, (x, 0, -0.087), (3.988, 4.191, 2.614), 8, side*821, dark=False)
    # Taper each voussoir along a shared radial joint. The narrower, dark
    # backing runs through the joints and keys into both impost blocks.
    origin = UP*27.008

    def row(a, r0, r1, depth, bevel):
        n = X*cos(a)+UP*sin(a)
        return [origin+n*r+Y*y for r, y in [
            (r1, depth-bevel), (r1-bevel, depth), (r0+bevel, depth), (r0, depth-bevel),
            (r0, bevel-depth), (r0+bevel, -depth), (r1-bevel, -depth), (r1, bevel-depth)]]

    s.rows([row(j*pi/34, 9.382, 14.567, 2.719, 0.215) for j in range(35)],
           "frame", smooth=False)
    rng = Random(2183)
    joints = [(i+(0 if i in (0, 17) else 0.073*sin(2.464*i)))*pi/17 for i in range(18)]
    for j in range(17):
        a, b = joints[j:j+2]
        r0 = rng.uniform(9.063, 9.231)
        r1 = rng.uniform(14.783, 15.169)+(0.411 if j==8 else 0)
        depth = 3.107+rng.uniform(-0.221, 0.134)
        rings = [row(a+0.002, r0+0.131, r1-0.181, depth-0.19, 0.283),
                 row(a+0.021, r0, r1, depth, rng.uniform(0.174, 0.367)),
                 row(b-0.019, r0, r1, depth, rng.uniform(0.197, 0.49)),
                 row(b-0.002, r0+0.151, r1-0.235, depth-0.148, 0.28)]
        bedding(s, rings, ["stripe" if j==8 else ("paint" if j%3 else "steel")], "alloy")
    for j in range(7):
        a = (j+0.37)*pi/7
        p = origin+(X*cos(a)+UP*sin(a))*14.819
        ashlar(s, p, (1.347, 3.971, 1.542), j+216, "steel",
               wear=0.417, taper=0.735, angle=0.118*sin(j), rake=(0.382, -0.137))
    mark(s, 0, "sandstone")
    return s
