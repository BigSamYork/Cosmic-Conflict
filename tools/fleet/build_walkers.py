"""Build the Goliath, Tempest Walker and their radar assemblies in Blender.

Run from the repository root. Use --gallery in a fresh --factory-startup
process to save the editable scene with its inspection viewport.
"""

import sys
from math import comb, cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, Skin, bake, flight_material
from build_ground import OUTPUT
from flight_panels import Surface
from living_geometry import Organism
from living_modules import curved
from marine_walker import HIP_LEVEL, HIP_X, HIP_Y, tempest, tempest_leg
from surface_scanners import pedestal, reflector
from titan_hull import goliath, titan_leg


def brood_egg():
    """An irregular membrane under a cage of branching, blood-dark filaments."""
    s = Organism("brood_egg")
    s.palette.update(paint="9f3340", panel="622133", stripe="b14945", undercoat="552439",
                     frame="722434", copper="89342e", ceramic="b16b51", seam="321930")
    count = 48
    rows = []
    for i in range(1, 34):
        t = i/34
        z = -1.143+2.341*t
        section = 0.876 * sin(pi*t)**0.541 * (1.301-0.706*t)
        row = []
        for k in range(count):
            a = tau*k/count
            r = section*(1 + 0.061*sin(a*3+ t*6.447) + 0.027*cos(a*7 - 3.161*t)
                         + 0.013*sin(12*a - t*9))
            row.append(Vector((r*cos(a)+0.124*t*t, 0.898*r*sin(a)-0.069*t,
                               z+0.044*sin(t*pi)*sin(3*a+t*3.877))))
            light = 0.29+0.217*sin(a*5+2.831*t)+0.13*cos(8*a-4*t)
            s.pigments[(i-1)*count+k] = ("panel" if i % 8 else "frame", light)
        rows.append(row)
    s.membrane(rows, lambda i, j: "frame" if i < 3 or i > 29 else "paint",
               (0, 0, -1.169), (0.124, -0.069, 1.209), ends=("undercoat", "frame"))
    skin = Surface(s, rows, False)
    for j in range(7):
        start = count*j/7 + 0.477*sin(j*1.682)
        length = 19.9+4.36*cos(j*2.91+0.3)
        def vein(u, v=0.0, depth=0.0):
            angle = start+2.44*sin(4.199*u+j*2.811) + 2.836*u
            return skin.point(0.146 + 30.779*u, angle + v, depth)
        # Taper the main ridge beneath the upper membrane. Thread a
        # secondary capillary between it and its neighbour at mid-height.
        path = []
        for i in range(26):
            t = i/25
            r = 0.013 + (0.069-0.035*t)*sin(pi*t)**0.671
            path.append((*vein(t, depth=-0.008), r))
        s.tendon(path, "panel" if j % 2 else "stripe", count=10, squash=0.713)
        for sign in (-1, 1):
            path = []
            for i in range(12):
                t = i/11
                u = length/34 * (0.153 + t*0.571) + (0.179 if sign > 0 else 0)
                v = sign*t*(2.891 + 0.521*sin(t*7.314+j))
                path.append((*vein(u, v, -0.004), 0.023*(1-0.818*t)))
            s.tendon(path, "frame", count=7)
        path = [(*vein(u, v, h), size) for u, v, h, size in [
            (0.278, 0.18, -0.039, 0.054), (0.174, 0, 0.011, 0.093),
            (0.089, -0.034, 0.036, 0.094), (0.035, 0.14, 0.046, 0.071),
            (0.008, -0.247, 0.046, 0.072)]]
        path.append((0.041*cos(start), 0.049*sin(start), -1.168, 0.039))
        s.tendon(path, "copper", count=9)
    s.pod((0, 0, -1.138), (0.254, 0.25, 0.117), "panel", 9, 16)
    return s


def parasite():
    """A single closed skin, grown from the throat out to the eight suckers."""
    s = Skin("canopy_parasite", "hive")
    s.palette["paint"] = "a36d5f"
    s.pose_coordinates = {}

    # Work in pilot-facing coordinates. UV.y carries a continuous distance
    # down each limb, or the enamel weight on the folds inside the mouth.
    def point(x, y, depth, tag=0.5):
        idx = len(s.vertices)
        s.vertices.append((x, -depth, y))
        s.pose_coordinates[idx] = tag
        return idx

    def join(inner, outer, flip=False):
        for k in range(len(inner)):
            quad = (inner[k - 1], inner[k], outer[k], outer[k - 1])
            s.face(quad[::-1] if flip else quad, "paint")

    def seal(loop, center, flip=False):
        for k in range(len(loop)):
            tri = (loop[k - 1], loop[k], center)
            s.face(tri[::-1] if flip else tri, "paint")

    # Each sector contributes a semicircle on each side of the mantle.
    # The two semicircles share their ends at the cleft between adjacent arms.
    width = 16
    half = 6 * width
    count = 2 * half
    angles = [tau * i / count for i in range(count)]
    contour = [
        (0, 1.23),
        (0.45, 1.02),
        (0.82, 0.62),
        (0.94, 0.14),
        (0.86, -0.34),
        (0.49, -0.85),
        (0, -1.15),
    ]
    front, back = [], []
    for i in range(count):
        j = min(i, count - i)
        sector = min(5, j // width)
        t = j / width - sector
        x, y = Vector(contour[sector]).lerp(Vector(contour[sector + 1]), t)
        bulge = sin(pi * t)
        x = (x + 0.056 * bulge) * (1 if i < half else -1)
        if sector == 5:
            y -= 0.049 * bulge
        thickness = 0.148 * bulge if 1 <= sector <= 4 else 0.0
        if j > half - width // 2:
            thickness = 0.108 * cos(pi * (half - j) / width)
        front.append(point(x, y, thickness))
        back.append(point(x, y, -thickness) if thickness > 1e-6 else front[-1])

    # Two rows of backward-facing barbs are folds in the throat itself.
    # A broad puckered lip blends into the breathing sheet over the arms.
    ring = None
    profile = [
        (0.025, 0.053, 0), (0.064, 0.081, 0), (0.099, 0.134, 0),
        (0.127, 0.205, 0), (0.144, 0.291, 0), (0.165, 0.316, 1),
        (0.185, 0.318, 0), (0.201, 0.342, 0), (0.216, 0.384, 0),
        (0.241, 0.398, 2), (0.263, 0.388, 0), (0.278, 0.416, 0),
        (0.294, 0.441, 0), (0.312, 0.457, 0), (0.333, 0.461, 0),
        (0.359, 0.437, 0), (0.372, 0.404, 0),
    ]
    for radius, depth, row in profile:
        loop = []
        for a in angles:
            wave = sin(13*a+11*radius+0.6*sin(5*a))
            tooth = a+0.038*sin(5*a+row)+0.025*sin(9*a+0.33)
            size = 0.876+0.144*cos(a*7+row)+0.089*sin(a*4)
            cusp = ((0.5+0.5*cos((11 if row == 1 else 15)*tooth+row*1.57))**2.4
                    if row else 0)
            r = radius*(1+0.034*wave+0.062*sin(5*a))-0.071*cusp*size
            d = depth+0.011*wave+(0.091 if row == 1 else 0.073)*cusp*size
            tip = a-0.086*cusp*size-0.026*sin(3*a)
            loop.append(point(r*sin(tip), 0.05+1.65*r*cos(tip), d, 0.8+0.17*cusp))
        if ring is None:
            seal(loop, point(0, 0.05, 0.085, 0.8), True)
        else:
            join(ring, loop)
        ring = loop
    for face, edge in [(1, front), (-1, back)]:
        if face < 0:
            ring = [point(0.04 * sin(a), 0.05 + 0.07 * cos(a), -0.37) for a in angles]
            seal(ring, point(0, 0.05, -0.372))
        origin = [Vector(s.vertices[k]) for k in ring]
        for step in range(1, 22):
            t = step / 22
            loop = []
            for i, a in enumerate(angles):
                x, minus_d, y = origin[i].lerp(Vector(s.vertices[edge[i]]), t)
                fold = cos(12 * a + 0.85 * sin(4 * a) + 2.6 * t)
                crest = (0.5 + 0.5 * fold) ** 3
                d = -minus_d + face * sin(pi * t) * (
                    0.093 + 0.073 * crest + 0.013 * cos(32 * a + t * 5)
                )
                loop.append(point(x, y, d))
            join(ring, loop, face < 0)
            ring = loop
        join(ring, edge, face < 0)

    def grow(start, step, path, tag, tail=False):
        # Reuse the actual body vertices. The arm has no cap, seam or
        # separate shoulder. Transport the cross-section along a cubic spline.
        rim = [(start + step * k) % count for k in range(width + 1)]
        ring = [front[i] for i in rim] + [back[i] for i in rim[-2:0:-1]]
        root = [Vector(s.vertices[i]) for i in ring]
        if tail:
            samples = [Vector(p) for p in curved(path, 5)]
        else:
            # Limit curvature to keep even the inner elbow from folding
            # back through itself, including the short rear pair.
            samples = []
            n = len(path)-1
            for i in range(46):
                t = i/45
                p = Vector((0, 0, 0, 0))
                for k, landmark in enumerate(path):
                    p += Vector(landmark)*(comb(n, k)*t**k*(1-t)**(n-k))
                samples.append(p)
        up = Vector((1, 0, 0)) if tail else Vector((0, 1, 0))
        for i in range(1, len(samples)):
            axis = (
                samples[min(i + 1, len(samples) - 1)] - samples[i - 1]
            ).xyz.normalized()
            if i < 17:
                u = max(0, (i-4)/13)
                tangent = (samples[1]-samples[0]).xyz.normalized()
                axis = tangent.lerp(axis, u*u*(3-2*u)).normalized()
            up = (up - axis * axis.dot(up)).normalized()
            forward = axis.cross(up) * step
            center = samples[i].xyz
            span = i / (len(samples) - 1)
            loop = []
            for k, v in enumerate(root):
                a = pi * k / width
                flare = sin(pi*span)**2 * cos(2*a+tag*39+2*span)
                r = samples[i].w * (1+0.035*cos(5*a+5*span)+0.061*flare)
                x, y, z = center + r * (up*cos(a) + forward*sin(a)*0.83)
                blend = min(1, i/9)
                dx, dy, dz = center-samples[0].xyz
                shell = v+Vector((dx, -dz, dy))
                p = shell.lerp(Vector((x, -z, y)), blend*blend*(3-2*blend))
                loop.append(point(p.x, p.z, -p.y, tag+span*(0.14 if tail else 0.062)))
            join(ring, loop, step < 0)
            ring = loop
        if tail:
            seal(ring, point(*samples[-1].xyz, tag+0.14), step < 0)
            return
        # Curve around a thin flexible lip and return inside the cup.
        # All eight lips reach the pressure plane at the same time.
        x, y = samples[-1].xy
        scale = 1+0.081*cos(41*tag+step)
        for j, (depth, radius) in enumerate([
            (0.087, 0.103), (0.101, 0.124), (0.114, 0.131), (0.128, 0.121),
            (0.127, 0.097), (0.109, 0.078), (0.083, 0.056), (0.077, 0.023)
        ]):
            loop = []
            for k in range(2*width):
                a = pi*k/width
                r = radius*scale*(1+0.049*sin(3*a+42*tag)+0.029*cos(7*a+step))
                p = up*cos(a)+forward*sin(a)
                loop.append(point(x+r*p.x, y+r*p.y*0.928,
                                  depth+0.37+0.003*sin(11*a+j*0.21), tag+0.063+j*0.002))
            join(ring, loop, step < 0)
            ring = loop
        seal(ring, point(x, y, 0.443, tag+0.08), step < 0)

    for side in (-1, 1):
        for j in range(4):
            x = 1.49+0.13*cos(j)
            y = 1.07-0.77*j
            u, v = Vector(contour[j+1]).lerp(Vector(contour[j+2]), 0.5)
            h = (1.21, 0.53, -0.196, -0.759)[j] + 0.071*sin(j*3.717+side*0.41)
            offset = 0.059*cos(j*2.194+side*0.513)
            path = [
                (u, v, 0, 0.211),
                (u+0.241, v+0.157-j*0.094, 0.025, 0.187),
                (x-0.297+offset, h+0.199, 0.078, 0.112),
                (x-0.175+offset, h+0.092, -0.24, 0.114),
                (x+0.137, h*0.511+y*0.489+0.082, 0.094+offset, 0.079),
                (x, y, 0.243, 0.065),
                (x, y, 0.431, 0.085),
            ]
            grow(
                side * (j + 1) * width,
                side,
                [(side * px, py, pz, r) for px, py, pz, r in path],
                0.01 + 0.1 * j,
            )
    grow(
        half - width // 2,
        1,
        [
            (0, -1.06, 0, 0.154),
            (0.06, -1.27, -0.068, 0.115),
            (0.35, -1.41, -0.107, 0.079),
            (0.67, -1.46, -0.074, 0.064),
            (0.84, -1.67, 0.006, 0.046),
            (0.73, -1.85, 0.086, 0.022),
            (0.55, -1.81, 0.11, 0.003),
        ],
        0.60,
        True,
    )
    return s


def main(standalone=False):
    previous = bpy.context.scene
    if standalone and (
        bpy.data.filepath
        or len(bpy.data.scenes) != 1
        or {o.name for o in previous.objects} != {"Cube", "Light", "Camera"}
    ):
        raise RuntimeError("Use a fresh factory scene for the standalone gallery.")
    scene = bpy.data.scenes.new("Walkers, scanners and brood")
    bpy.context.window.scene = scene
    material = flight_material()

    def place(skin, position):
        obj = bake(skin, scene, material, OUTPUT, occlusion=True)
        obj.location = position
        return obj

    def copy_at(obj, position, scale):
        copy = obj.copy()
        scene.collection.objects.link(copy)
        copy.location = position
        copy.scale = scale

    place(goliath(), (-42, 0, 10))
    sealed = place(goliath(sealed=True), (-39.2, -1.6, 24))
    sealed.scale = (4.6,) * 3
    sealed.hide_viewport = True
    sealed.hide_render = True
    leg = place(titan_leg(), (-34.5, 3, 8))
    copy_at(leg, (-49.5, 3, 8), (-1, 1, 1))
    place(tempest(), (42, 0, 10))
    leg = place(tempest_leg(), (42 + HIP_X, HIP_Y[1], 10 + HIP_LEVEL))
    for side, fore in [(-1, 1), (1, -1), (-1, -1)]:
        copy_at(
            leg, (42 + side * HIP_X, HIP_Y[int(fore > 0)], 10 + HIP_LEVEL), (side, fore, 1)
        )
    mast = place(pedestal(False), (-10, -32, 0))
    place(reflector("survey_dish"), (-10, -32, 10))
    copy_at(mast, (0, -32, 0), (1, 1, 1))
    place(reflector("fleet_dish"), (0, -32, 10))
    place(pedestal(True), (10, -32, 0))
    place(reflector("sensory_fan"), (10, -32, 10))
    place(brood_egg(), (0, -40, 1.3))
    place(parasite(), (4, -40, 2))
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.region_3d.view_location = (0, 0, 16)
                space.region_3d.view_distance = 153
                space.region_3d.view_rotation = Vector((0.12, -1, 0.37)).to_track_quat(
                    "Z", "Y"
                )
                space.region_3d.view_perspective = "ORTHO"
    path = str(ROOT / "Art/Walkers and Hive.blend")
    if standalone:
        bpy.data.scenes.remove(previous)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, copy=True)
    else:
        bpy.data.libraries.write(path, {scene}, compress=True)
    print("WALKERS_OK", len(scene.objects))


if __name__ == "__main__":
    main("--gallery" in sys.argv)
