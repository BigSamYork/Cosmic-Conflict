"""Bake the flying ordnance, hive limbs and alternate clutches from a factory scene."""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path.cwd() / "tools/fleet"))
from build_fleet import ROOT, SIDES, bake, flight_material, mix
from flight_geometry import Airframe
from living_geometry import Organism, brood_shell


def interceptor():
    s = Airframe("interceptor_round", "gunmetal")
    s.palette.update(ceramic="b3b7b1", frame="343c42", steel="827f7c", glass="294054")
    # The luminous well, shell and dark glass cap form one continuous
    # profile. The last section of the aft lip is the wake origin.
    profile = [(-.836, .037), (-.821, .071), (-.841, .094), (-.887, .158),
               (-.9, .174), (-.9, .202), (-.851, .214), (-.779, .216),
               (-.76, .24), (-.714, .257), (-.649, .265), (-.557, .267),
               (-.523, .277), (-.478, .283), (.051, .299), (.116, .302),
               (.209, .299), (.224, .292), (.236, .298), (.373, .291),
               (.473, .277), (.5, .274), (.562, .27), (.583, .263),
               (.603, .248), (.687, .242), (.824, .231), (.963, .209),
               (1.143, .163), (1.306, .098), (1.379, .05), (1.404, .014)]
    finishes = ["seal", "frame", "seal", "frame", "steel", "alloy", "frame",
                "steel", "alloy", "frame", "alloy", "frame", "steel", "ceramic",
                "panel", "ceramic", "alloy", "seal", "ceramic", "ceramic",
                "steel", "frame", "seal", "steel"] + ["glass"] * 7

    def cover(i, j):
        if i == 1:
            return "light" if j % 7 != 3 else "frame"
        if i == 21 and j % 7 in (2, 3):
            return "light"
        return finishes[i]

    skin = s.barrel((0, 0, 0), profile, cover, count=28, ends=("light", "glass"))
    for j in range(0, 28, 7):
        skin.cover((13.194, 13.818, j - .818, j + .818), "panel", .009, slots=4)
    for i in range(4):
        angle = pi * .25 + tau * i / 4
        path = [(0, 0), (.033, .571), (.102, .886), (.123, .711), (.197, .756),
                (.217, .984), (.318, 1), (.819, .684), (1, .13), (1, -.13),
                (.819, -.684), (.318, -1), (.217, -.984), (.197, -.756),
                (.123, -.711), (.102, -.886), (.033, -.571)]

        def vanes(stations, accent):
            rows = []
            for r, lead, trail, thickness in stations:
                rows.append([(r * cos(angle) - v * thickness * sin(angle), mix(lead, trail, u),
                              r * sin(angle) + v * thickness * cos(angle)) for u, v in path])

            def face(a, b):
                if b in (0, 8, 16):
                    return "alloy"
                if b in (2, 4, 12, 14):
                    return "seal"
                if accent and b in (3, 13) and a == 2:
                    return "light"
                return "frame" if a in (0, 3) else "panel"

            s.bands(rows, face, reverse=False, ends=("frame", "steel"))

        vanes([(.197, .121, -.676, .061), (.278, .07, -.677, .053),
               (.372, -.043, -.695, .035), (.692, -.428, -.771, .021),
               (.758, -.552, -.749, .013)], True)
        vanes([(.206, .481, .149, .044), (.31, .41, .152, .032),
               (.389, .327, .139, .023), (.438, .264, .141, .011)], False)
    return s


def hive_leg():
    s = Organism("hive_flight_leg")
    s.tendon([(-.247, .012, .012, .103), (-.112, 0, .004, .191),
              (.036, -.027, -.007, .208), (.139, -.054, -.027, .184),
              (.169, -.064, -.031, .157), (.221, -.079, -.041, .169),
              (.364, -.118, -.071, .189), (.533, -.163, -.107, .185),
              (.721, -.194, -.134, .157), (.917, -.209, -.147, .127),
              (.946, -.212, -.153, .14), (.997, -.213, -.158, .143),
              (1.021, -.214, -.162, .109), (1.089, -.226, -.179, .091),
              (1.158, -.243, -.217, .124), (1.231, -.282, -.266, .15),
              (1.295, -.327, -.341, .152), (1.334, -.36, -.415, .132),
              (1.348, -.372, -.439, .106), (1.376, -.392, -.474, .117),
              (1.393, -.411, -.489, .142), (1.429, -.441, -.549, .139),
              (1.465, -.476, -.593, .124), (1.553, -.568, -.712, .101),
              (1.636, -.663, -.804, .086), (1.704, -.778, -.891, .069),
              (1.716, -.804, -.927, .061)],
             ["seam", "frame", "undercoat", "frame", "seal", "panel", "paint", "paint",
              "panel", "panel", "stripe", "undercoat", "seam", "frame", "panel", "paint",
              "panel", "seal", "frame", "undercoat", "stripe", "panel", "paint", "panel",
              "undercoat", "seal"], count=16, fluting=.139, squash=.765)
    for i in range(4, 23):
        for j in range(16):
            shade = .19 + .17 * sin(.7 * i + 3 * tau * j / 16)
            s.pigments[i * 16 + j] = ("undercoat", shade)
    for side in SIDES:
        s.tendon([(1.635, -.697, -.827, .041), (1.706, -.793, -.89, .057),
                  (1.754, -.843 + side * .037, -.917, .058),
                  (1.792, -.884 + side * .089, -.963, .048),
                  (1.827, -.936 + side * .124, -1.029, .041),
                  (1.831, -.998 + side * .127, -1.077, .028),
                  (1.789, -1.037 + side * .092, -1.102, .016),
                  (1.739, -1.061 + side * .06, -1.086, .004)],
                 ["frame", "panel", "panel", "stripe", "stripe", "ceramic", "ceramic"],
                 count=9, squash=.774)
    return s


def spore():
    s = Organism("living_spore_round")
    s.palette.update(paint="657343", panel="505a36", stripe="9a783e", ceramic="c6a252",
                     undercoat="3e4828", light="dcb862")
    count = 60
    yoke = [(-.944, .026), (-.932, .057), (-.934, .099), (-.999, .112),
            (-1, .136), (-.989, .167), (-.904, .196), (-.852, .173)]
    rows = []
    for k, (y, r) in enumerate(yoke):
        ring = []
        for j in range(count):
            a = tau * j / count
            lobe = .56 * sin(5 * a + .08 * k) + .354 * sin(7 * a) + .36 * sin(3 * a)
            radius = r * (1 + .125 * lobe)
            ring.append((radius * cos(a), y + .026 * abs(lobe), radius * sin(a)))
            s.pigments[k * count + j] = ("stripe" if k < 4 else "frame", .19 + .09 * lobe)
        rows.append(ring)
    # The glands swell out of the vein itself. No separate emissive beads
    # or rods can slide off when a round is viewed along its flight path.
    nodes = (9, 5, 7, 12, 6, 10)
    for k in range(1, 25):
        t = k / 25
        y = -.852 + 2.28 * t
        row = []
        for j in range(count):
            i, fold = divmod(j, 10)
            a = tau * j / count + .912 * t + .11 * sin(t * tau + i * .16)
            wave = sin(pi * t) ** .59
            r = .173 * (1 - t)**2 + (.342 + .017 * cos(3 * a)) * wave
            r += wave * (.035 * cos((fold - 5) * tau / 10) + .009 * cos(2 * a - 5 * t))
            rise = max(0, 1 - ((k - nodes[i]) / 2.31) ** 2 - ((fold - 5) / 2.49) ** 2)
            r += (.061 + .017 * sin(i * 1.79)) * rise
            groove = abs(fold - 5) / 5
            pigment = ("ceramic", rise**1.67) if rise > 0 else ("undercoat", groove**1.7)
            s.pigments[len(rows) * count + j] = pigment
            row.append((r * cos(a) + .058 * wave * (t - .52), y, r * sin(a)))
        rows.append(row)

    def skin(i, j):
        if i < 7:
            return ("light", "undercoat", "frame", "stripe", "panel", "panel", "undercoat")[i]
        return "paint"

    s.membrane(rows, skin, (0, -.922, 0), (0, 1.428, 0), reverse=True, ends=("light", "paint"))
    return s


def clutch(variant):
    s = brood_shell(f"clutch_{variant}", variant)
    height = (1.21, 1.189, 1.224)[variant]
    rows, count = ((3, 7), (3, 5), (3, 6))[variant]

    def point(a, lat, thickness):
        side = cos(lat)
        radius = side * (1 - .114 * sin(lat) + .021 * sin(3 * a + lat)) + thickness
        return (.758 * radius * cos(a) + .036 * sin(lat), .707 * radius * sin(a),
                height * sin(lat) + .51 * thickness * sin(lat))

    core = [[point(tau * j / 28, pi * (i / 17 - .5), 0) for j in range(28)] for i in range(1, 17)]
    s.membrane(core, "undercoat", (-.036, 0, -height), (.036, 0, height),
               ends=("frame", "frame"))
    for row in range(rows):
        for i in range(count):
            angle = (i + .489 * (row % 2)) * tau / count
            phase = sin(angle * 2.11 + row * 2.6)
            a0 = -1.478 + row * .871 + .039 * phase
            a1 = -.344 + row * .885 + .047 * phase
            valve = []
            for j in range(11):
                t = j / 10
                toe = sin(pi * t)**(.47 if variant != 1 else .316)
                width = pi / count * (.081 + toe * (1.124 if variant == 1 else 1.083))
                curve = angle + (.349 if variant != 1 else .535) * t
                band = []
                contour = (-1, -.844, -.612, -.344, -.158, -.051, .051, .158, .344, .612, .844, 1)
                for u in contour:
                    vein = .084 * sin(13 * t + phase * 6) * (1 - abs(u))**2
                    a = curve + width * (u + vein)
                    lat = mix(a0, a1, t) + .067 * toe * (1 - u * u) * (1 + .39 * phase)
                    ridge = (1 - abs(u)) ** .67
                    depth = (.063 + .046 * ridge + .021 * sin(2 * a + 5 * t)) * toe
                    if variant == 2:
                        depth += (.038 - .029 * (abs(u) < .076)) * toe
                    # The lower valve passes over the upper root. Sink that
                    # root and round the exposed lip before it turns back.
                    if row:
                        depth *= max(0, min(1, (t - .106) * 5.211))
                    depth += .024 * toe * t - .054 * abs(u)**5 - .013
                    corner = len(s.vertices) + j * 15 + len(band)
                    if j > 6 or abs(u) > .42:
                        s.pigments[corner] = ("stripe", min(.67, .13 * (abs(u) * 4 + max(0, j - 7))))
                    band.append(point(a, lat, depth))
                for u in (.817, 0, -.817):
                    band.append(point(curve + width * u, mix(a0, a1, t), -.063))
                valve.append(band)

            def skin(j, k):
                if k >= 11 or k in (0, 10):
                    return "frame"
                if variant == 2 and k == 5 and (i + row) % 2 and 3 + i % 2 <= j <= 6:
                    return "light"
                if j >= 9:
                    return "undercoat"
                return "panel" if (i + row * 2) % 3 == 1 else "paint"

            s.bands(valve, skin, reverse=False, ends=("undercoat", "frame"))
    return s


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Ordnance and living clutches"
    material = flight_material()
    for i, skin in enumerate(
        [interceptor(), spore(), hive_leg(), *(clutch(k) for k in range(3))]
    ):
        obj = bake(skin, scene, material, occlusion=True)
        obj.location = (3.3 * (i % 3 - 1), 0, 1.65 if i < 3 else -1.65)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = "MATERIAL"
            space.region_3d.view_rotation = Vector((0.32, -1, 0.43)).to_track_quat(
                "Z", "Y"
            )
            space.region_3d.view_distance = 16
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(ROOT / "Art/Ordnance and clutches.blend"), compress=True
    )


if __name__ == "__main__":
    main()
