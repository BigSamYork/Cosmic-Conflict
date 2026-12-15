"""Replaceable interlocks and power modules on the ground and orbital rigs."""

from math import cos, sin, tau

from boss_hardware import Hardware
from build_fleet import SIDES
from flight_geometry import OCTAGON, ellipse, section

# Clipped rectangle for deep recessed panels. Leave space for the outer
# positions of the vent louvres and a frame around the moving vanes.
PLATE = section([(1, 0), (1, .80), (.98, .866), (.866, .98), (.80, 1), (0, 1)])


def backplane(s, w, h, depth=-.15, end="seam"):
    # The circular shoulder is inside the common housing. Its front edge
    # broadens into a separate rectangular instrument casting.
    s.turn([(-.477, .574), (-.401, .674), (-.351, .746), (-.318, .756), (-.264, .718)],
           ["seal", "alloy", "frame", "alloy"], count=32, ends=("frame", "frame"))
    s.casing([(-.363, .78 * w, .73 * h), (-.278, .938 * w, .915 * h),
              (depth - .089, w, h), (depth - .044, w, h),
              (depth, .943 * w, .942 * h), (depth + .013, .864 * w, .857 * h)],
             ["undercoat", "frame", "alloy", "panel", "seal"],
             ends=("frame", end), shape=PLATE)


def coolant():
    s = Hardware("boss_coolant", "cryo")
    s.palette.update(paint="3c6992", panel="80909c", ceramic="adb9b9", light="58c9d9")
    backplane(s, .947, .837)
    # Two vessels sit between continuous upper and lower manifold castings.
    for sign in SIDES:
        z = .76 * sign
        s.casing([(-.221, .82, .154), (.015, .992, .197), (.21, .973, .167),
                  (.326, .881, .117), (.351, .79, .086)],
                 ["frame", "panel", "ceramic", "alloy"], ends=("frame", "frame"),
                 centre=(0, z))
        s.block((0, -.353, z), (.174, .034, .067), "steel", rim="seal")
    for side in SIDES:
        x = .435 * side
        s.barrel((x, -.096, 0), [(-.838, .177), (-.651, .223), (-.566, .303),
                 (-.489, .324), (-.44, .329), (-.39, .327), (-.348, .324), (.272, .324),
                 (.322, .328), (.377, .329), (.464, .315), (.539, .279),
                 (.654, .163), (.796, .151)],
                 ["frame", "alloy", "paint", "seal", "ceramic", "alloy", "paint", "alloy",
                  "ceramic", "seal", "paint", "steel", "frame"], axis="z")
        # A sight glass is let into the tank with two metallic ferrules.
        s.block((x, -.397, -.045), (.083, .052, .29), "seal", rim="frame")
        s.block((x, -.444, -.045), (.047, .018, .261), "glass", rim="steel")
        level = .183 + .029 * side
        s.block((x, -.459, -.292 + level), (.026, .01, level), "light")
        for sign in SIDES:
            s.block((x, -.417, -.045 + sign * .288), (.086, .044, .031), "steel")
    return s


def vent():
    s = Hardware("boss_cold_vent", "cryo")
    s.palette.update(paint="93a6b1", panel="6c8998", ceramic="b9c8ca", light="64bfd3")
    s.casing([(-.488, .669, .637), (-.311, .901, .789), (-.218, .962, .817),
              (-.101, .962, .817), (-.059, .99, .859), (.019, 1.013, .877),
              (.249, 1.013, .854), (.381, .984, .831), (.426, .956, .788),
              (.426, .856, .691), (.398, .832, .676), (.151, .815, .664),
              (.044, .773, .63)],
             ["frame", "undercoat", "alloy", "seal", "steel", "panel", "paint",
              "alloy", "steel", "frame", "seal", "rubber"],
             ends=("frame", "rubber"), shape=PLATE)
    # One central shaft for each moving louvre. The blade ends are clear
    # of the fixed rails, the two exposed journal ends enter them.
    s.hinges = {}
    for k in range(5):
        z = .251 * (k - 2)
        if k < 4:
            for sign in SIDES:
                s.block((sign * .354, -.043, z + .1255), (.32, .027, .027), "light")
        s.barrel((0, -.259, z), [(-.91, .046), (-.805, .048), (-.763, .052),
                 (.763, .052), (.805, .048), (.91, .046)],
                 ["alloy", "copper", "seal", "copper", "alloy"], axis="x", count=12)
        start = len(s.vertices)
        profile = [(.77, -1), (1, -.686), (.91, .496), (.34, .987),
                   (-.194, 1), (-1, .954), (-.943, .568), (-.756, -.631), (-.205, -.988)]
        s.loft([(-.749, .028, .087, 0), (-.732, .044, .106, 0),
                (-.709, .048, .108, 0), (.709, .048, .108, 0),
                (.732, .044, .106, 0), (.749, .028, .087, 0)],
               lambda i, j: "alloy" if i in (0, 4) else
               ("frame", "frame", "paint", "steel", "ceramic", "steel", "panel", "paint", "seal")[j],
               axis="x", at=(0, -.259, z), profile=profile, smooth=False)
        s.hinges.update(dict.fromkeys(range(start, len(s.vertices)), (-.259, z)))
    return s


def capacitor():
    s = Hardware("boss_capacitor", "nyx")
    s.palette.update(paint="5e5971", panel="766c86", ceramic="b7acac", light="ce84c4")
    backplane(s, .938, .774)
    # A broad spine ties the three stems to the common ceramic header.
    s.casing([(-.29, .769, .092), (-.055, .959, .224), (.282, .901, .18),
              (.385, .756, .138)], ["panel", "paint", "alloy"],
             ends=("frame", "frame"), centre=(0, -.595))
    for x, height in ((-.58, .62), (0, .862), (.58, .62)):
        at = (x, -.112, 0)
        s.barrel(at, [(-.749, .166), (-.481, .196), (-.397, .172), (-.352, .122),
                      (height - .129, .122), (height - .079, .182), (height - .02, .176),
                      (height, .154), (height + .036, .148), (height + .079, .136),
                      (height + .095, .093)],
                 ["alloy", "steel", "frame", "copper", "frame", "alloy",
                  "light", "frame", "steel", "panel"], axis="z", count=18, ends=("frame", "alloy"))
        for i in range(4 if x else 5):
            z = -.293 + i * .216
            s.barrel(at, [(z - .079, .111), (z - .041, .149), (z - .019, .229), (z + .014, .233),
                          (z + .036, .22), (z + .081, .133), (z + .092, .11)],
                     ["copper", "alloy", "ceramic", "ceramic", "ceramic", "frame"],
                     axis="z", count=16, ends=("frame", "frame"))
    return s


def phase_prism():
    s = Hardware("boss_phase_prism", "nyx")
    s.palette.update(paint="665e73", panel="534164", stripe="79548f",
                     glass="402b5e", light="d485de")
    # A fixed cradle wraps the top and bottom jewels. The complete crystal
    # has one rotational degree of freedom, including its tiny edge bevels.
    s.turn([(-.481, .635), (-.365, .802), (-.309, .898), (-.243, .935),
            (-.187, .918), (-.17, .779), (-.194, .638), (-.232, .512)],
           ["frame", "undercoat", "alloy", "paint", "frame", "seal", "rubber"],
           ends=("frame", "rubber"))
    for side in SIDES:
        s.arc(0 if side == 1 else tau / 2, 2.39,
              [(.588, -.25, 0), (.899, -.309, 0), (.975, -.11, 0), (.963, .041, 0),
               (.886, .113, 0), (.784, .123, 0), (.71, .056, 0), (.682, -.113, 0)],
              ["frame", "alloy", "paint", "alloy", "panel", "stripe", "seal", "frame"], 18)
        for j in range(3):
            s.arc((0 if side == 1 else tau / 2) + (j - 1) * .585, .531,
                  [(.676, -.029, 0), (.748, .039, 0), (.814, .119, 0), (.798, .141, 0),
                   (.733, .101, 0), (.702, .072, 0)],
                  ["seal", "alloy", "steel", "frame", "copper", "alloy"], 6)
        s.casing([(-.281, .31, .165), (-.129, .386, .179),
                  (.297, .349, .144), (.367, .267, .098)],
                 ["alloy", "paint", "steel"], ends=("frame", "frame"),
                 centre=(0, .824 * side))
        s.barrel((0, -.185, .726 * side), [(-.141, .145), (-.098, .172), (-.056, .17),
                 (.056, .17), (.098, .172), (.141, .145)],
                 ["copper", "frame", "alloy", "frame", "copper"], axis="z", count=16)
        for x in (-.153, .153):
            s.casing([(.318, .067, .062), (.383, .058, .058), (.392, .044, .044),
                      (.385, .028, .028)], ["alloy", "steel", "frame"],
                     centre=(x, .824 * side), shape=ellipse(10), ends=("seal", "rubber"))
    start = len(s.vertices)
    edge = [(cos(i * tau / 7 + a), sin(i * tau / 7 + a)) for i in range(7) for a in (-.022, .022)]
    def facet(i, j):
        if i in (0, 7):
            return "frame"
        if not j % 2:
            return "light" if i in (2, 3, 4, 5) and j in (6, 8, 10, 12) else "stripe"
        if i in (1, 6):
            return "panel"
        return ("stripe", "glass", "paint", "glass", "stripe", "glass", "panel")[j // 2]
    s.loft([(z, r, r, 0) for z, r in [(-.721, .073), (-.591, .113), (-.274, .387),
             (-.239, .406), (0, .407), (.239, .406), (.274, .387), (.591, .113), (.721, .073)]],
           facet, axis="z", at=(0, -.185, 0), profile=edge, smooth=False)
    s.crystal = range(start, len(s.vertices))
    return s


def bus_relay():
    s = Hardware("boss_bus_relay", "desert")
    s.palette.update(light="dd9d47", paint="906d44", panel="978065", ceramic="a99d81")
    backplane(s, .979, .868, -.094)
    s.casing([(-.098, .121, .695), (.164, .15, .728), (.364, .136, .528), (.393, .086, .494)],
             ["frame", "alloy", "copper"], ends=("seal", "frame"))
    for side in SIDES:
        x = side * .508
        s.casing([(-.172, .346, .744), (.043, .382, .803), (.293, .367, .784),
                  (.346, .35, .739), (.363, .302, .66), (.34, .266, .632),
                  (.139, .238, .596)],
                 ["frame", "panel", "paint", "alloy", "seal", "rubber"],
                 centre=(x, 0), shape=PLATE, ends=("frame", "seal"))
        for k in range(3):
            z = .387 * (k - 1)
            s.casing([(.118, .22, .149), (.228, .208, .157), (.249, .169, .121),
                      (.264, .151, .079), (.237, .129, .038)],
                     ["frame", "alloy", "copper", "seal"],
                     centre=(x, z), ends=("frame", "light"))
            for sign in SIDES:
                s.block((x + sign * .187, -.23, z), (.027, .054, .099), "copper", rim="alloy")
    return s


def ballast():
    s = Hardware("boss_ballast", "tide")
    s.palette.update(paint="3b6875", panel="38525e", ceramic="a89d83", copper="ab7046")
    s.casing([(-.48, .614, .476), (-.393, .816, .612),
              (-.188, 1.012, .703), (.013, .983, .671), (.116, .88, .589)],
             ["frame", "undercoat", "panel", "frame"], ends=("seal", "seal"))
    s.loft([(-1.086, .09, .128, 0), (-1.018, .24, .351, 0),
            (-.887, .374, .534, 0), (-.719, .406, .578, 0),
            (-.625, .416, .593, 0), (-.569, .427, .608, 0),
            (-.453, .427, .608, 0), (-.413, .416, .593, 0),
            (.413, .416, .593, 0), (.453, .427, .608, 0),
            (.569, .427, .608, 0), (.625, .416, .593, 0),
            (.719, .406, .578, 0), (.887, .374, .534, 0),
            (1.018, .24, .351, 0), (1.086, .09, .128, 0)],
           ["frame", "panel", "paint", "seal", "alloy", "ceramic", "alloy", "paint",
            "alloy", "ceramic", "alloy", "seal", "paint", "panel", "frame"],
           at=(0, -.056, 0), axis="x", profile=ellipse(32))
    for side in SIDES:
        for sign in SIDES:
            s.block((side * .51, -.086, sign * .59), (.084, .102, .079), "alloy", rim="frame")
    s.turn([(.31, .243), (.429, .273), (.497, .261), (.528, .241),
            (.549, .214), (.575, .209), (.586, .171), (.571, .148), (.527, .126)],
           ["paint", "frame", "alloy", "seal", "copper", "copper", "alloy", "seal"],
           count=24, ends=("seal", "frame"))
    s.turn([(.51, .103), (.566, .114), (.606, .089), (.622, .071)],
           ["frame", "copper", "steel"], count=6, ends=("frame", "copper"))
    for i in range(4):
        a = tau * i / 4
        s.arc(a, .196, [(.071, .545, 0), (.196, .542, 0), (.196, .58, 0), (.085, .589, 0)],
              ["frame", "alloy", "copper", "frame"], steps=2)
    return s


def bridge():
    s = Hardware("boss_bridge", "tide")
    s.palette.update(paint="456775", panel="596e75", glass="172e39",
                     light="9fbaac", ceramic="acab98")
    # Smoked panes climb under a continuous brow. The three-quarter views
    # see a side window and the return of the lower bridge deck.
    s.casing([(-.476, .548, .371), (-.291, .785, .454),
              (.038, .936, .508), (.083, .776, .471)],
             ["frame", "panel", "seal"], ends=("seal", "frame"))
    shape = [(1, 0), (1, .26), (.847, .784), (.653, .999), (.371, 1), (0, 1)]
    profile = section(shape)
    def window(i, j):
        if i == 6:
            return "glass"
        return ("frame", "undercoat", "paint", "panel", "ceramic", "seal",
                "glass", "frame", "steel", "paint", "alloy")[i]
    deck = s.loft([(-.682, .506, .268, -.013), (-.578, .807, .392, -.025),
                   (-.459, .907, .417, -.038), (-.336, .98, .517, -.045),
                   (-.204, 1.031, .551, -.051), (-.156, 1.006, .532, -.037),
                   (-.091, .972, .503, -.033), (.224, 1.028, .564, -.061),
                   (.268, 1.086, .593, -.061), (.376, 1.075, .58, -.048),
                   (.487, .991, .483, -.016), (.592, .833, .377, .046)],
                  window, at=(0, -.04, 0), axis="z", profile=profile)
    for k in (11.66, 12.984, 13.97, 15, 16.03, 17.016, 18.34):
        deck.stamp((5.879, 7.141, k - .047, k + .047), "frame", .029)
    for k in (12.49, 13.494, 14.512, 15.519, 16.52, 17.49):
        deck.stamp((6.044, 6.117, k - .244, k + .244), "light" if k < 16 else "alloy", .011)
    deck.cover((1.898, 3.188, 14.136, 15.864), "panel", .047, slots=4)
    return s


def exchanger():
    s = Hardware("boss_heat_exchanger")
    s.palette.update(light="d69945", paint="6d5145", panel="74543f",
                     copper="9f623c", steel="9b8e81")
    s.casing([(-.477, .661, .593), (-.281, .796, .721), (-.196, .867, .783),
              (.064, .94, .813), (.342, .989, .805), (.445, .931, .783),
              (.462, .812, .692), (.41, .748, .669), (.051, .712, .648)],
             ["frame", "undercoat", "panel", "alloy", "paint", "steel", "frame", "seal"],
             ends=("seal", "rubber"), shape=PLATE)
    for side in SIDES:
        s.loft([(-.752, .079, .093, 0), (-.582, .137, .174, -.069),
                (.562, .137, .174, -.069), (.731, .079, .093, 0)],
               ["alloy", "panel", "alloy"], at=(.891 * side, -.275, 0),
               axis="z", profile=OCTAGON)
    for k in range(7):
        z = .185 * (k - 3)
        # Recessed hot core visible only between the rolled return edges.
        s.block((0, -.129, z - .027), (.674, .086, .035), "light", rim="panel")
        s.loft([(-.869, .086, .063, -.021), (-.743, .109, .077, -.018),
                (-.692, .124, .071, -.008), (.692, .124, .071, -.008),
                (.743, .109, .077, -.018), (.869, .086, .063, -.021)],
               lambda i, j: "alloy" if i != 2 else "copper" if j in (0, 1, 2, 3, 4, 8) else "panel",
               at=(0, -.284, z + .046), axis="x",
               profile=[(1, .69), (.283, .959), (-.587, .532), (-.94, .36), (-1, .098),
                        (-.935, -.376), (-.492, -.46), (.46, .047), (.975, .307)])
    return s


def banks():
    yield coolant()
    yield vent()
    yield capacitor()
    yield phase_prism()
    yield bus_relay()
    yield ballast()
    yield bridge()
    yield exchanger()


def moving_internals(skin):
    """Keep the hinge pins, rails and prism bearings stationary in both poses."""
    if skin.name == "boss_phase_prism":
        def refract(p, index):
            if index in skin.crystal:
                x, y = p.x, p.y + .185
                p.x = x * cos(.76) - y * sin(.76)
                p.y = x * sin(.76) + y * cos(.76) - .185
            return p
        return {"Refract": refract}
    if skin.name == "boss_cold_vent":
        def vent_pose(p, index):
            if index in skin.hinges:
                py, pz = skin.hinges[index]
                y, z = p.y - py, p.z - pz
                p.y = y * cos(.92) - z * sin(.92) + py
                p.z = y * sin(.92) + z * cos(.92) + pz
            return p
        return {"Vent": vent_pose}
    return None
