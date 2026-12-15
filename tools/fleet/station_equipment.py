"""Blender runtime meshes for the Astra equipment and cinematic sets.

The original FreeCAD layouts in build_freecad_assets.py define the mount
locations. Coordinates here are Blender (+Z up, +Y becomes Godot -Z).
"""

from math import cos, pi, sin, sqrt, tau

from mathutils import Vector

from build_fleet import Skin
from build_ground import plate
from ground_forms import UP, X, Y, arc, beam, radial, rim, sleeve, sweep, track, tube, turn

SIDES = (-1, 1)


def equipment(name):
    s = Skin(name, "patrol")
    s.palette.update(paint="b7803a", stripe="bd9046", frame="343f45", alloy="4e5c62",
                     steel="879397", copper="995d3b", glass="315064", light="acdae1",
                     ceramic="c2c9c5", rubber="171d20", seal="262e31", red="bf612c")
    return s


def pivot(s, center, axis, radius, length, *, rim_finish="alloy", sides=16):
    """A recessed shaft end in a dark bearing with a brushed retaining washer."""
    at = Vector(center)
    n = Vector(axis).normalized()
    sleeve(s, at, n, radius, length, rim_finish, sides)
    sleeve(s, at + n * (length * 0.48), n, radius * 0.71, radius * 0.22, "seal", sides)
    sleeve(s, at + n * (length * 0.55), n, radius * 0.41, radius * 0.28, "steel", sides)


def work_lamp(s, center, direction, size):
    at = Vector(center)
    axis = Vector(direction).normalized()
    sleeve(s, at, axis, size, size * 0.83, "frame", 12)
    sleeve(s, at + axis * (size * 0.43), axis, size * 0.68, size * 0.22, "light", 12)
    rim(s, at + axis * (size * 0.51), axis, size * 0.92, size * 0.21,
        size * 0.27, "alloy", 12)


def hangar_crane_trolley():
    s = equipment("hangar_crane_trolley")
    s.palette["light"] = "daa452"
    # Wheel banks ride HangarFittings.span at Z = ±1.43. With their underside
    # at Y = -0.74 the scripted fit places each tread directly on the bridge.
    for side in SIDES:
        y = side * 1.43
        beam(s, (-2.43, y, 0.16), (2.43, y, 0.16), 0.46, 0.41, "paint")
        beam(s, (-2.54, y, 0.34), (2.54, y, 0.34), 0.61, 0.11, "stripe")
        for x in (-1.87, 1.87):
            hub = Vector((x, y, -0.32))
            sleeve(s, hub, Y, 0.42, 0.42, "steel", 20)
            for sign in SIDES:
                plate(s, (x, y + sign * 0.24, -0.108), (0.59, 0.136, 0.69), "alloy", 0.29)
            pivot(s, hub, Y * side, 0.25, 0.72, rim_finish="frame", sides=14)
            for dx in (-0.21, 0.21):
                sleeve(s, (x + dx, y, 0.411), UP, 0.062, 0.058, "steel", 6)
        for x in (-2.13, 2.13):
            beam(s, (x, 0, 0.16), (x, y, 0.16), 0.53, 0.49, "frame")
    # Two wire drums rest on exposed bearing pedestals, with the fairleads
    # centered on the four rope attachments in HangarFittings.ropes.
    for side in SIDES:
        p = Vector((0, side * 0.617, 0.57))
        sleeve(s, p, X, 0.397, 3.39, "alloy", 24)
        # A continuous wire layer winds onto the steel barrel. A narrower
        # dark core remains visible where the wire feeds out at each guide.
        line = []
        for i in range(330):
            angle = i*tau/14
            line.append(p + X*(i*0.00717 - 1.18) + (Y*cos(angle) + UP*sin(angle))*0.406)
        sweep(s, line, [0.046]*len(line), "steel", 5)
        for sign in SIDES:
            plate(s, (sign*1.66, p.y, 0.21), (0.36, 1.46, 0.37), "paint")
            plate(s, (sign*1.66, p.y, 0.5), (0.33, 0.73, 0.66), "alloy")
            sleeve(s, p + X*sign*1.47, X, 0.497, 0.131, "steel", 18)
            pivot(s, p + X*sign*1.71, X*sign, 0.29, 0.36)
            lead = Vector((sign * 1.15, side * 0.45, 0.02))
            beam(s, lead, (lead.x, side*1.38, 0.046), 0.14, 0.18, "paint")
            rim(s, lead, UP, 0.172, 0.106, 0.32, "steel", 12)
            sleeve(s, lead + UP * 0.13, UP, 0.083, 0.28, "frame", 10)
    plate(s, (2.13, 0, 0.58), (0.74, 2.4, 0.82), "paint")
    plate(s, (-2.13, 0, 0.57), (0.65, 2.31, 0.77), "frame")
    for i in range(6):
        plate(s, (2.14, (i - 2.5) * 0.31, 0.98), (0.42, 0.115, 0.11), "alloy")
    # An amber inspection beacon sits behind a steel cage on the gearbox.
    p = Vector((-2.14, -0.71, 1.01))
    sleeve(s, p, UP, 0.257, 0.24, "steel", 16)
    sleeve(s, p + UP*0.24, UP, 0.151, 0.33, "light", 16)
    sleeve(s, p + UP*0.43, UP, 0.214, 0.091, "alloy", 16)
    for j in range(6):
        foot = p + radial(j*tau/6)*0.188
        beam(s, foot, foot + UP*0.44, 0.029, 0.03, "frame", bevel=0)
    return s


def lift_pose(deck):
    s = equipment("hangar_scissor_lift")
    s.palette.update(copper="994d37", light="84b3b1")
    plate(s, (0, 0, 0.29), (2.56, 4.21, 0.39), "frame")
    plate(s, (0, 0, 0.44), (2.37, 4.33, 0.16), "alloy")
    for side in SIDES:
        plate(s, (side * 1.241, 0, 0.31), (0.17, 4.31, 0.34), "paint")
        for y in (-1.67, 1.67):
            hub = Vector((side * 1.35, y, 0.31))
            sleeve(s, hub, X, 0.31, 0.24, "rubber", 20)
            pivot(s, hub, X * side, 0.19, 0.28)
        for y in (-1.12, 1.12):
            p = Vector((side * 1.45, y, 0.078))
            sleeve(s, p, UP, 0.146, 0.139, "seal", 12)
            tube(s, [p, (side * 1.24, y, 0.34)], 0.079, "steel", 8)
    # Both stages share their outer pivots and center axles. Endpoints travel
    # inside horizontal runners, contracting as the same links rise.
    low, top = 0.596, deck - 0.284
    rise = (top - low) * 0.5
    span = sqrt(3.42**2 - rise**2) * 0.5
    for side in SIDES:
        for z in (low - 0.056, top + 0.056):
            plate(s, (side * 0.927, 0, z), (0.44, 4.01, 0.18), "alloy")
            for y in (-span, span):
                plate(s, (side * 0.92, y, z), (0.49, 0.47, 0.21), "frame")
        for tier in range(2):
            z = low + tier * rise
            for sign in SIDES:
                x = side * (0.92 + sign * 0.081)
                p = Vector((x, sign * span, z))
                q = Vector((x, -sign * span, z + rise))
                beam(s, p, q, 0.19, 0.131, "paint", up=X)
            pivot(s, (side * 0.94, 0, z + rise * 0.5), X * side, 0.154, 0.48)
            # The ram and rod follow the two pinned ends throughout travel.
            a = Vector((side * 0.643, -span, z))
            b = Vector((side * 0.643, 0, z + rise * 0.5))
            tube(s, [a, a.lerp(b, 0.63)], 0.106, "copper")
            tube(s, [a.lerp(b, 0.61), b], 0.071, "steel")
        for z in (low, low + rise, top):
            for sign in SIDES:
                pivot(s, (side * 0.927, sign * span, z), X * side, 0.138, 0.48, sides=12)
    for z in (low, low + rise, top):
        for sign in SIDES:
            tube(s, [(-0.94, sign * span, z), (0.94, sign * span, z)], 0.074, "steel")
    for tier in range(2):
        z = low + (tier + 0.5) * rise
        tube(s, [(-1.08, 0, z), (1.08, 0, z)], 0.088, "steel")
    plate(s, (0, 0, deck - 0.119), (2.71, 4.68, 0.19), "frame")
    plate(s, (0, 0, deck - 0.032), (2.65, 4.59, 0.064), "steel")
    for side in SIDES:
        x = side * 1.27
        plate(s, (x, 0, deck + 0.071), (0.096, 4.64, 0.22), "stripe")
        for y in (-2.22, -0.75, 0.75, 2.22):
            tube(s, [(x, y, deck), (x, y, deck + 1.07)], 0.039, "paint", 8)
            sleeve(s, (x, y, deck + 0.19), UP, 0.067, 0.19, "frame", 8)
        for height in (deck + 0.56, deck + 1.07):
            tube(s, [(x, -2.22, height), (x, 2.22, height)], 0.041, "paint", 8)
            tube(s, [(-1.27, side*2.22, height), (1.27, side*2.22, height)], 0.041, "paint", 8)
    # Operator station and lockable tool chest, both secured to the deck.
    plate(s, (0.81, 2.09, deck + 0.51), (0.22, 0.16, 1.09), "frame")
    plate(s, (0.81, 2.04, deck + 0.97), (0.68, 0.43, 0.43), "alloy")
    plate(s, (0.78, 2.04, deck + 1.19), (0.36, 0.25, 0.04), "light")
    sleeve(s, (1.054, 2.03, deck + 1.21), UP, 0.049, 0.079, "copper", 10)
    plate(s, (-0.55, -1.72, deck + 0.24), (1.09, 0.67, 0.51), "copper")
    plate(s, (-0.55, -1.72, deck + 0.51), (1.12, 0.71, 0.097), "frame")
    for x in (-0.89, -0.21):
        plate(s, (x, -2.066, deck + 0.414), (0.124, 0.035, 0.18), "alloy")
        plate(s, (x, -2.093, deck + 0.429), (0.094, 0.034, 0.073), "steel")
    tube(s, [(-0.74, -1.73, deck + 0.54), (-0.74, -1.73, deck + 0.62),
             (-0.36, -1.73, deck + 0.62), (-0.36, -1.73, deck + 0.54)], 0.025, "steel", 6)
    for j in range(4):
        sleeve(s, (0.599+j*0.105, 1.958, deck + 1.213), UP, 0.027, 0.031, "seal", 8)
    return s


def hangar_scissor_lift():
    low, high = lift_pose(2.4), lift_pose(3.5)
    if low.faces != high.faces or low.finishes != high.finishes:
        raise ValueError("Lift endpoints must have identical topology")
    low.deformations = {"Elevation": lambda co, index: high.vertices[index]}
    return low


def hangar_tracked_robot():
    s = equipment("hangar_tracked_robot")
    plate(s, (0, 0, 0.46), (1.56, 2.43, 0.48), "frame", 0.28)
    plate(s, (0, -0.01, 0.71), (1.64, 2.41, 0.26), "paint", 0.24)
    for side in SIDES:
        x = side * 0.994
        track(s, x, 0.0, 2.72, 0.63, 0.49)
        plate(s, (x, 0, 0.699), (0.58, 2.77, 0.14), "alloy")
        for k in range(3):
            y0 = (k - 1)*0.916
            plate(s, (x, y0, 0.759), (0.566, 0.888, 0.108), "paint")
            for sign in SIDES:
                sleeve(s, (x + 0.18*side, y0 + 0.27*sign, 0.819), UP, 0.038, 0.033, "steel", 6)
        for j in range(5):
            y = (j - 2) * 0.518
            p = Vector((x, y, 0.315))
            sleeve(s, p, X, 0.244, 0.39, "alloy", 16)
            pivot(s, p + X*side*0.089, X*side, 0.179, 0.26, sides=12)
            tube(s, [(side*0.69, y, 0.351), p], 0.124, "steel", 10)
        for z in (0.46, 0.59):
            beam(s, (side * 0.56, -1.12, z), (x, -0.71, 0.68), 0.16, 0.16, "steel")
    plate(s, (0, 1.205, 0.538), (1.24, 0.126, 0.22), "seal")
    plate(s, (0, 1.273, 0.538), (0.64, 0.028, 0.068), "light")
    for j in range(5):
        plate(s, ((j - 2) * 0.168, 1.29, 0.54), (0.019, 0.047, 0.15), "frame")
    plate(s, (0, 1.247, 0.665), (1.29, 0.213, 0.084), "alloy")
    plate(s, (0, 0.916, 0.848), (0.99, 0.301, 0.056), "alloy")
    for i in range(6):
        plate(s, ((i - 2.5) * 0.15, 0.92, 0.877), (0.085, 0.201, 0.029), "seal")
    # Keep the scripted swivelling mount at Godot (0, 1.02, 0.05).
    turn(s, (0, -0.05, 0), UP, [(0.77, 0.64), (0.86, 0.69), (0.97, 0.646),
                                (1.02, 0.61)], "steel", 28)
    rim(s, (0, -0.05, 0.973), UP, 0.69, 0.149, 0.063, "seal", 28)
    for i in range(12):
        p = Vector((0, -0.05, 0.993)) + radial(i*tau/12)*0.609
        sleeve(s, p, UP, 0.043, 0.064, "alloy", 6)
    plate(s, (0, -1.22, 0.46), (1.09, 0.17, 0.49), "alloy")
    for i in range(5):
        plate(s, (0, -1.318, 0.304 + i*0.08), (0.94, 0.063, 0.051), "seal")
    for k in range(5):
        plate(s, (0, -0.74-k*0.076, 0.846), (0.96, 0.042, 0.034), "frame")
    return s


def fairing(s, profile, finish="paint"):
    """Faceted shell, with each section given as (height, half-width, aft, fore)."""
    rows = []
    for z, w, aft, fore in profile:
        edge = min(0.45*w, 0.28 * (fore-aft))
        rows.append([(w-edge, fore, z), (-w+edge, fore, z), (-w, fore-edge, z),
                     (-w, aft+edge, z), (-w+edge, aft, z), (w-edge, aft, z),
                     (w, aft+edge, z), (w, fore-edge, z)])
    s.rows(rows, finish, smooth=False)


def hangar_humanoid_bot():
    """A powered maintenance frame, with the +X shoulder driven in Godot."""
    s = equipment("hangar_humanoid_bot")
    s.palette.update(paint="77838b", stripe="a36f3e", frame="2f3a40", alloy="49545e",
                     steel="899698", ceramic="adb7b9", light="8ebdbf", glass="2d484c")
    for side in SIDES:
        x = side * 0.277
        ankle = Vector((x, -side * 0.064, 0.232))
        knee = Vector((x*0.91, 0.113 - side * 0.053, 0.765))
        hip = Vector((x*0.73, 0, 1.286))
        # Keep the boot sole and toe on the same floor plane on both legs.
        plate(s, (x, ankle.y + 0.075, 0.049), (0.33, 0.57, 0.098), "rubber", 0.39)
        plate(s, (x, ankle.y + 0.059, 0.128), (0.315, 0.55, 0.106), "frame", 0.37)
        plate(s, (x, ankle.y + 0.232, 0.153), (0.334, 0.218, 0.098), "alloy", 0.42)
        plate(s, (x, ankle.y + 0.339, 0.145), (0.204, 0.022, 0.035), "stripe")
        for j in range(3):
            plate(s, (x, ankle.y + 0.19 + 0.043*j, 0.198), (0.217, 0.014, 0.023), "frame")
        plate(s, (x, ankle.y - 0.066, 0.19), (0.255, 0.312, 0.16), "alloy", 0.37)
        pivot(s, ankle, X*side, 0.113, 0.294, sides=12)
        # Twin heel links swivel at the ankle and disappear under the calf.
        beam(s, ankle, knee, 0.153, 0.162, "frame", up=Y)
        beam(s, ankle.lerp(knee, 0.21) + Y*0.068, ankle.lerp(knee, 0.84) + Y*0.051,
             0.158, 0.151, "paint", up=Y, taper=1.46, bevel=0.43)
        beam(s, ankle.lerp(knee, 0.48) - Y*0.062, ankle.lerp(knee, 0.76) - Y*0.062,
             0.22, 0.19, "alloy", up=Y, bevel=0.42)
        beam(s, ankle.lerp(knee, 0.28) + Y*0.14, ankle.lerp(knee, 0.76) + Y*0.161,
             0.071, 0.03, "alloy", up=Y, taper=0.83)
        for sign in SIDES:
            a = ankle - Y*0.112 + X*sign*0.061
            b = ankle.lerp(knee, 0.63) - Y*0.133 + X*sign*0.061
            tube(s, [a, b], 0.029, "steel", 9)
            tube(s, [a.lerp(b, 0.45), b], 0.041, "frame", 9)
        pivot(s, knee, X*side, 0.134, 0.274)
        plate(s, knee + Y*0.091, (0.178, 0.119, 0.187), "alloy", 0.41)
        plate(s, knee + Y*0.151 + UP*0.046, (0.146, 0.021, 0.042), "stripe", 0.31)
        beam(s, knee, hip, 0.18, 0.18, "frame", up=Y)
        beam(s, knee.lerp(hip, 0.23), knee.lerp(hip, 0.84),
             0.236, 0.278, "paint", up=Y, bevel=0.41, taper=1.17)
        for k in range(3):
            slot = knee.lerp(hip, 0.69-k*0.065) + Y*0.158
            beam(s, slot - X*0.064, slot + X*0.064, 0.039, 0.015, "seal", bevel=0)
        tube(s, [knee + X*side*0.082, knee.lerp(hip, 0.43) + X*side*0.123 - Y*0.085,
                 hip + X*side*0.082], 0.03, "seal", 8)
        pivot(s, hip, X*side, 0.148, 0.269, sides=14)
    fairing(s, [(1.229, 0.201, -0.13, 0.14), (1.322, 0.303, -0.18, 0.19),
                (1.457, 0.364, -0.19, 0.205), (1.519, 0.258, -0.173, 0.14)], "alloy")
    plate(s, (0, 0.19, 1.421), (0.51, 0.055, 0.117), "paint", 0.29)
    plate(s, (0, 0.204, 1.418), (0.168, 0.056, 0.091), "frame")
    sleeve(s, (0, 0, 1.584), UP, 0.167, 0.34, "seal", 18)
    for j in range(4):
        sleeve(s, (0, 0, 1.523 + 0.059*j), UP, 0.188, 0.033, "frame", 16)
    for side in SIDES:
        a = Vector((side*0.25, -0.046, 1.473))
        b = Vector((side*0.181, 0.064, 1.806))
        tube(s, [a, b], 0.032, "steel")
        tube(s, [a.lerp(b, 0.41), b], 0.05, "copper")
    fairing(s, [(1.673, 0.217, -0.136, 0.149), (1.826, 0.334, -0.19, 0.224),
                (2.043, 0.431, -0.219, 0.273), (2.151, 0.393, -0.203, 0.209),
                (2.229, 0.26, -0.15, 0.155)])
    fairing(s, [(1.864, 0.177, 0.185, 0.257), (2.03, 0.38, 0.198, 0.307),
                (2.123, 0.322, 0.191, 0.259)], "ceramic")
    plate(s, (0.13, 0.292, 2.039), (0.196, 0.07, 0.095), "seal")
    plate(s, (0.17, 0.325, 2.041), (0.067, 0.012, 0.019), "light")
    for j in range(4):
        plate(s, (-0.209 + j*0.042, 0.293, 2.036), (0.016, 0.047, 0.089), "alloy")
    for sign in SIDES:
        plate(s, (sign*0.245, 0.211, 1.845), (0.124, 0.058, 0.063), "frame")
        tube(s, [(sign*0.142, 0.107, 1.465), (sign*0.219, 0.161, 1.574),
                 (sign*0.194, 0.193, 1.751), (sign*0.245, 0.207, 1.85)], 0.027, "seal", 7)
    plate(s, (0, -0.229, 1.966), (0.511, 0.251, 0.531), "frame", 0.37)
    for i in range(5):
        plate(s, (0, -0.349, 1.863+i*0.058), (0.398, 0.044, 0.027), "steel")
    # No ear-like aerials or glowing face. The sensor sits behind a dark
    # visor with a circular optical bezel and a smaller offset rangefinder.
    sleeve(s, (0, 0, 2.246), UP, 0.139, 0.203, "frame", 16)
    fairing(s, [(2.294, 0.121, -0.123, 0.171), (2.403, 0.201, -0.134, 0.237),
                (2.533, 0.202, -0.131, 0.229), (2.606, 0.142, -0.093, 0.152)], "alloy")
    s.shell((0, 0, 2.54), [(-0.171, 0.121, 0.031, -0.022),
                           (-0.122, 0.208, 0.066, 0.004), (0.029, 0.224, 0.079, 0.018),
                           (0.186, 0.207, 0.061, 0.003), (0.255, 0.192, 0.026, -0.004)],
            "paint", plated=False, power=0.73, sectors=20)
    plate(s, (0, 0.245, 2.543), (0.362, 0.071, 0.032), "frame")
    plate(s, (0, 0.226, 2.455), (0.343, 0.051, 0.139), "seal", 0.34)
    for x, z, r in [(-0.035, 2.45, 0.054), (0.094, 2.43, 0.024)]:
        p = Vector((x, 0.25, z))
        rim(s, p, Y, r, 0.18*r, r*0.62, "steel", 16)
        sleeve(s, p, Y, 0.86*r, r*0.43, "glass", 16)
    for side in SIDES:
        pivot(s, (side*0.192, 0.018, 2.431), X*side, 0.072, 0.067, sides=12)
        socket = Vector((side*0.6, 0, 2.06))
        sleeve(s, (side*0.414, 0, 2.06), X, 0.143, 0.284, "frame", 16)
        pivot(s, socket, X*side, 0.149, 0.216, rim_finish="alloy")
        beam(s, (side*0.38, 0, 2.173), (side*0.62, 0, 2.205), 0.279, 0.102,
             "stripe", taper=0.76, bevel=0.53)
        sleeve(s, (side*0.503, 0, 2.06), X*side, 0.169, 0.034, "frame", 18)
        for sign in SIDES:
            sleeve(s, (side*0.54, sign*0.064, 2.243), UP, 0.018, 0.016, "steel", 8)
    shoulder = Vector((-0.6, 0, 2.06))
    elbow = Vector((-0.685, 0.181, 1.623))
    wrist = Vector((-0.463, 0.597, 1.772))
    beam(s, shoulder, elbow, 0.187, 0.189, "paint", up=X, bevel=0.45, taper=0.86)
    pivot(s, elbow, -X, 0.117, 0.232)
    beam(s, elbow, wrist, 0.189, 0.192, "alloy", up=X, bevel=0.46, taper=0.66)
    beam(s, elbow.lerp(wrist, 0.13), elbow.lerp(wrist, 0.66),
         0.214, 0.212, "paint", up=X, bevel=0.53, taper=0.86)
    tube(s, [shoulder, elbow - X*0.12 - UP*0.069, wrist], 0.024, "seal", 8, bend=0.136)
    sleeve(s, wrist, (wrist - elbow).normalized(), 0.087, 0.139, "steel", 14)
    plate(s, (-0.424, 0.676, 1.804), (0.195, 0.152, 0.116), "frame", 0.28)
    # Fingers curl underneath a handheld scanner, thumb over its near edge.
    for j in range(4):
        x = -0.492 + 0.045*j
        p = Vector((x, 0.706, 1.787))
        q = Vector((x, 0.798 - j*0.006, 1.756))
        end = q + Vector((0, 0.042, 0.066))
        beam(s, p, q, 0.034, 0.049, "steel", up=X)
        beam(s, q, end, 0.035, 0.046, "frame", up=X)
        sleeve(s, q, X, 0.027, 0.037, "alloy", 8)
    beam(s, (-0.35, 0.67, 1.81), (-0.297, 0.734, 1.875), 0.052, 0.058, "steel")
    plate(s, (-0.349, 0.781, 1.857), (0.349, 0.218, 0.087), "alloy", 0.21)
    plate(s, (-0.349, 0.781, 1.901), (0.293, 0.178, 0.016), "glass")
    for j in range(3):
        plate(s, (-0.387, 0.73 + 0.047*j, 1.909), (0.063+0.054*j, 0.012, 0.005), "light")
    return s


def astra_launch_catapult():
    """Trench, rails and service catwalks around the camera's 88 metre ascent lane."""
    s = equipment("astra_launch_catapult")
    s.palette.update(paint="546168", stripe="a5793c", frame="29333b", steel="89959a",
                     copper="895943", alloy="424f58", seal="1d252c", light="b9d4dc")
    # The apron surface is at -3.70 in this space. Leave both outer walkways
    # flush for the mobile platform and its technician. Cross ties are only
    # exposed in the central pit, passing under its narrower inspection ledges.
    plate(s, (0, 11, -3.748), (16.4, 87.6, 0.24), "seal", 0.048)
    for i in range(18):
        y = -29.9 + 4.8*i
        span = 42.0 if i in (0, 4, 9, 14, 17) else 16.1
        beam(s, (-span/2, y, -3.65), (span/2, y, -3.65), 0.77, 0.28, "frame")
        beam(s, (-7.9, y, -3.45), (7.9, y, -3.45), 0.38, 0.27, "alloy")
    # Service ducts and grated covers run down into the trench.
    for side in SIDES:
        def p(x, y, h):
            return Vector((x * side, y, h))
        for x in (2.0, 2.55):
            tube(s, [p(x, -32.65, -3.28), p(x, 54.65, -3.28)], 0.128, "alloy", 8)
        beam(s, p(3.39, -32.8, -3.26), p(3.39, 54.8, -3.26), 0.24, 0.55, "frame")
        beam(s, p(7.79, -33, -3.52), p(7.79, 55, -3.52), 1.13, 0.58, "frame")
        for k in range(11):
            y = -29 + 8*k
            plate(s, p(7.78, y, -3.249), (1.23, 7.91, 0.24), "paint")
            plate(s, p(8.175, y, -3.133), (0.075, 7.3, 0.036), "stripe")
            for sign in SIDES:
                plate(s, p(7.514, y+3.38*sign, -3.146), (0.29, 0.15, 0.058), "frame")
        # Machine the rail head separately from the web. Keep face lights
        # below the continuous polished gliding surface.
        beam(s, p(6.4, -32, -3.39), p(6.4, 54, -3.39), 1.28, 0.38, "frame")
        beam(s, p(6.4, -32, -2.95), p(6.4, 54, -2.95), 0.62, 0.74, "alloy")
        beam(s, p(6.4, -32, -2.55), p(6.4, 54, -2.55), 0.93, 0.21, "steel")
        for k in range(17):
            y = -29.9 + 4.8*k
            plate(s, p(6.4, y, -3.099), (1.76, 1.85, 0.55), "seal")
            for x in (5.8, 7.0):
                plate(s, p(x, y, -2.94), (0.44, 1.68, 0.52), "alloy")
                for j in (-1, 0, 1):
                    plate(s, p(x, y+j*0.372, -2.872), (0.51, 0.24, 0.469), "copper")
            plate(s, p(7.31, y, -2.91), (0.42, 1.34, 0.61), "frame")
            plate(s, p(7.35, y, -2.617), (0.213, 0.87, 0.081), "light")
        # The slightly splayed revetments carry an open service catwalk.
        beam(s, p(21.79, -33, 0.16), p(21.79, 55, 0.16), 3.62, 8.26, "frame")
        beam(s, p(21.64, -33, 4.51), p(21.64, 55, 4.51), 3.76, 0.88, "alloy")
        beam(s, p(20.97, -33, 5.33), p(20.97, 55, 5.33), 5.28, 0.86, "frame")
        beam(s, p(18.36, -33, 5.466), p(18.36, 55, 5.466), 0.145, 0.156, "stripe")
        for k in range(11):
            y = -29 + 8*k
            shade = "paint" if k % 4 != 1 else "alloy"
            plate(s, p(19.99, y, 0.397), (0.58, 7.83, 7.38), shade)
            plate(s, p(19.41, y, -2.823), (1.96, 7.91, 2.23), "alloy", 0.31)
            plate(s, p(19.65, y, 3.64), (0.40, 7.63, 0.32), "frame")
            plate(s, p(19.79, y, 5.72), (2.65, 7.91, 0.24), "paint")
            for dy in (-1.85, 1.85):
                beam(s, p(19.83, y+dy, 2.64), p(18.54, y+dy, 5.12),
                     0.26, 0.39, "alloy", taper=0.84)
            if k % 3 != 0:
                plate(s, p(19.619, y, 1.19), (0.39, 5.87, 1.83), "seal")
                for j in range(5):
                    plate(s, p(19.456, y, 0.524 + j*0.33), (0.264, 5.66, 0.117), "alloy")
            else:
                plate(s, p(19.698, y, 0.902), (0.38, 4.68, 4.38), "frame")
                plate(s, p(19.491, y, 0.76), (0.29, 4.24, 4.17), "alloy")
                beam(s, p(19.354, y, -1.19), p(19.354, y, 2.73), 0.096, 0.13, "seal")
                plate(s, p(19.381, y, 2.87), (0.21, 1.14, 0.17), "light")
        for z in (6.34, 6.88):
            tube(s, [p(18.57, -32.8, z), p(18.57, 54.8, z)], 0.066, "steel", 7)
        for j in range(23):
            y = -32.77 + j*3.98
            beam(s, p(18.57, y, 5.64), p(18.57, y, 6.94), 0.113, 0.112, "steel")
        # Five trestles each return to their anchors on both sides. The sky
        # above the ship stays clear and the camera travels inside the frame.
        for i, y in enumerate((-22, -4, 14, 32, 50)):
            center = p(14.58, y, 14.12)
            root = p(19.86, y, 5.32)
            outer = p(22.91, y, 5.39)
            plate(s, root + UP*0.56, (3.56, 2.64, 1.19), "alloy")
            beam(s, root, center, 1.42, 1.03, "paint", taper=0.66)
            beam(s, outer, center, 0.84, 0.69, "frame", taper=0.53)
            for t in (0.21, 0.46, 0.65):
                beam(s, root.lerp(center, t), outer.lerp(center, t+0.15),
                     0.37, 0.41, "alloy")
            for sign in SIDES:
                beam(s, root + Y*sign*0.62, center + Y*sign*0.4,
                     0.17, 1.23, "alloy", taper=0.71)
            plate(s, center, (1.58, 1.71, 0.81), "alloy", 0.24)
            for dy in (-0.44, 0.44):
                work_lamp(s, center + Y*dy - UP*0.35 - X*side*0.42,
                          Vector((-0.57*side, 0, -0.83)), 0.391)
            if i:
                beam(s, center - Y*18, center, 0.416, 0.41, "frame")
                tube(s, [center + UP*0.21 - Y*18, center + UP*0.21], 0.128, "steel", 9)
        for y in (-6, 12):
            # Flexible service hose stowed against a pivoting support.
            beam(s, p(7.67, y, -3.682), p(20.1, y, -3.682), 1.23, 0.37, "alloy")
            plate(s, p(14.11, y, -3.422), (3.24, 3.46, 1.07), "frame")
            plate(s, p(14.11, y, -2.16), (2.39, 2.23, 2.16), "paint")
            for dy in (-0.71, 0.71):
                beam(s, p(14.11, y+dy, -2.17), p(13.82, y+dy, 6.09),
                     0.43, 0.56, "frame", taper=0.83)
                beam(s, p(14.28, y+dy, -2.17), p(14.92, y+dy, 1.74),
                     0.36, 0.48, "alloy")
                beam(s, p(14.92, y+dy, 1.74), p(13.91, y+dy, 5.82), 0.34, 0.45, "alloy")
                pivot(s, p(13.84, y+dy, 4.88), Y if dy > 0 else -Y, 0.51, 0.59)
            plate(s, p(13.82, y, 5.95), (1.05, 1.96, 0.44), "stripe")
            beam(s, p(13.83, y, 4.91), p(10.39, y, 2.62), 0.87, 0.74,
                 "alloy", taper=0.69)
            tube(s, [p(13.89, y, -2.06), p(14.12, y, 5.91), p(13.03, y, 5.97),
                     p(12.93, y, 5.05), p(10.08, y, 3.08), p(10.16, y, 2.43)],
                 0.185, "copper", 10, bend=0.47)
            sleeve(s, p(10.23, y, 2.53), X, 0.46, 0.78, "frame")
    return s


def astra_promenade_dome():
    """A pressurized gallery with the transparent glazing supplied by the scene."""
    s = equipment("astra_promenade_dome")
    s.palette.update(paint="aeb9bb", stripe="b18a52", frame="3b4b56", steel="8a9ca2",
                     alloy="647680", ceramic="d0cec5", copper="a37552",
                     glass="8ca6ac", light="e6d7af")
    plate(s, (0, 2, -0.607), (68, 52, 1.214), "frame", 0.092)
    # Floor tiles are laid over a continuous gasket. Top surface matches
    # the feet of the visitors and the planters at Y=0.16 in the cutscene.
    plate(s, (0, 2, 0.039), (54.48, 42.41, 0.097), "alloy", 0.01)
    for i in range(8):
        for j in range(8):
            plate(s, ((i-3.5)*6.8, 2 + (j-3.5)*5.25, 0.105),
                  (6.772, 5.222, 0.11), "paint", 0.015)
    for side in SIDES:
        for x, w, finish in ((12.5, 0.125, "stripe"), (12.715, 0.044, "frame"),
                             (26.103, 0.239, "alloy"), (26.497, 0.084, "steel")):
            beam(s, (side*x, -18.97, 0.15), (side*x, 22.91, 0.15), w, 0.037, finish)
    plate(s, (0, 24.376, 0.354), (56.31, 2.59, 1.47), "alloy")
    plate(s, (0, 23.752, 1.103), (55.96, 1.43, 0.24), "frame")
    for j in range(8):
        x = (j - 3.5)*6.8
        plate(s, (x, 23.156, 0.646), (5.96, 0.343, 0.915), "paint")
        plate(s, (x, 22.998, 0.795), (5.58, 0.09, 0.137), "alloy")
        plate(s, (x, 22.963, 0.795), (3.72, 0.049, 0.053), "light")

    def pane_edge(x, angle, offset=0):
        return Vector((x, 2 + (22+offset)*cos(angle), (18.5+offset)*sin(angle)))

    # Flanged pressure ribs follow the twelve chords of the scripted glass.
    # Two narrow seating strips back each edge, underneath the inner mullion.
    for rib in range(-4, 5):
        x = rib * 6.8
        width = 0.245 if abs(rib) < 4 else 0.521
        plate(s, (x, 23.971, 0.941), (1.307, 2.03, 1.46), "frame", 0.21)
        plate(s, (x, 23.924, 1.611), (1.064, 1.564, 0.184), "steel")
        for j in range(12):
            a, b = j*pi/24, (j+1)*pi/24
            n = Vector((0, cos((a+b)/2), sin((a+b)/2)))
            for shift, span, height, finish in [(0.15, 0.72, width, "alloy"),
                                                  (-0.24, 0.14, width*1.84, "steel"),
                                                  (0.49, 0.176, width*1.92, "frame")]:
                start, end = pane_edge(x, a, shift), pane_edge(x, b, shift)
                overlap = (end-start).normalized()*0.024
                beam(s, start-overlap, end+overlap, height, span, finish, up=n, bevel=0.09)
            for side in SIDES:
                dx = width*0.5 + 0.036
                beam(s, pane_edge(x+side*dx, a), pane_edge(x+side*dx, b),
                     0.13, 0.13, "glass", up=n, bevel=0)
        top = pane_edge(x, pi/2)
        beam(s, top + Y*0.41, top - Y*3.15, width*2.43, 0.85, "frame")
    for j in (2, 5, 8, 11, 12):
        a = j*pi/24
        normal = Vector((0, cos(a), sin(a)))
        beam(s, pane_edge(-27.68, a), pane_edge(27.68, a),
             0.243 if j != 12 else 1.34, 0.329 if j != 12 else 1.176, "frame", up=normal)
        beam(s, pane_edge(-27.68, a, -0.156), pane_edge(27.68, a, -0.156),
             0.137, 0.092, "steel", up=normal)
        for i in range(-4, 5):
            center = pane_edge(i*6.8, a, -0.236)
            sleeve(s, center, normal, 0.293, 0.321, "alloy", 12)
            sleeve(s, center-normal*0.149, normal, 0.159, 0.095, "steel", 12)
    for side in SIDES:
        # A return wall, ceiling rib and angled knee enclose each outer bay.
        x = side*27.433
        beam(s, (x, -0.72, -0.612), (x, -0.72, 18.643), 1.78, 1.54, "frame")
        beam(s, (x, -0.72, 11.106), (x, 7.671, 17.66), 0.91, 1.35, "alloy")
        beam(s, (x, -0.72, 1.35), (x, 23.35, 1.35), 1.34, 1.47, "alloy")
        beam(s, (x, 1.61, 0.93), (x, 1.61, 18.32), 1.062, 1.73, "paint")
        beam(s, (x, 1.61, 4.306), (x, 18.087, 12.683), 0.72, 0.814, "alloy")
        beam(s, (x, 1.61, 8.62), (x, 1.61, 0.13), 1.618, 2.27, "alloy")
    # Brushed observation rail with intermediate safety cables and returns.
    for z in (0.451, 0.701, 0.919):
        tube(s, [(-26.02, 21.5, z), (26.02, 21.5, z)], 0.016, "steel", 6)
    for i in range(-10, 11):
        x = i*2.58
        sleeve(s, (x, 21.5, 0.221), UP, 0.147, 0.142, "alloy", 12)
        beam(s, (x, 21.5, 0.224), (x, 21.5, 1.165), 0.078, 0.095, "steel")
    tube(s, [(-26.31, 22.993, 1.15), (-26.31, 21.5, 1.15), (26.31, 21.5, 1.15),
             (26.31, 22.993, 1.15)], 0.066, "copper", 10, bend=0.36)
    # Memorial. Seat the lamp between two bronze yokes on the stone plinth.
    foot = Vector((0, 12, 0))
    turn(s, foot, UP, [(0.074, 2.411), (0.23, 2.411), (0.28, 2.31), (0.338, 2.31),
                       (0.364, 2.14), (0.457, 2.14), (0.499, 2.06)], "frame", 48)
    rim(s, foot + UP*0.477, UP, 2.047, 0.098, 0.089, "copper", 48)
    sleeve(s, foot + UP*0.504, UP, 1.587, 0.253, "alloy", 36)
    turn(s, foot, UP, [(0.566, 1.441), (0.671, 1.389), (0.762, 1.187),
                       (1.673, 0.86), (2.046, 0.785), (2.177, 0.803)], "ceramic", 32)
    sleeve(s, foot + UP*2.162, UP, 0.878, 0.168, "frame", 40)
    rim(s, foot + UP*2.213, UP, 0.899, 0.092, 0.081, "copper", 40)
    # Inlaid brass crest, with an eight-point star relief and corner pins.
    plate(s, (0, 11.185, 1.583), (1.054, 0.242, 0.402), "copper", 0.13)
    plate(s, (0, 11.071, 1.583), (1.013, 0.039, 0.356), "frame", 0.11)
    for side in SIDES:
        for sign in SIDES:
            sleeve(s, (side*0.463, 11.038, 1.704+min(0, sign*0.239)), Y,
                   0.018, 0.038, "copper", 8)
        for j in range(3):
            beam(s, (side*0.149, 11.051, 1.641-j*0.055),
                 (side*(0.399-j*0.053), 11.051, 1.641-j*0.055), 0.024, 0.019, "copper")
    hub = Vector((0, 11.044, 1.583))
    for j in range(8):
        a = tau*j/8
        beam(s, hub, hub + (X*cos(a) + UP*sin(a)) * (0.091 if j%2 else 0.15),
             0.049, 0.035, "stripe", up=Y, taper=0.04)
    sleeve(s, hub, Y, 0.047, 0.053, "steel", 12)
    center = foot + UP*3.15
    rim(s, center, -Y, 1.194, 0.108, 0.221, "copper", 64)
    rim(s, center, -Y, 1.082, 0.043, 0.099, "steel", 64)
    for side in SIDES:
        beam(s, center+X*side*0.352-UP*1.023, center+X*side*0.19-UP*0.25,
             0.113, 0.118, "copper")
    sleeve(s, center - UP*0.342, UP, 0.311, 0.129, "frame", 24)
    turn(s, center, UP, [(-0.329, 0.176), (-0.228, 0.201), (-0.16, 0.228),
                         (0.152, 0.228), (0.225, 0.201), (0.29, 0.176)], "light", 32)
    for i in range(8):
        n = radial((i+0.5)*tau/8)
        tube(s, [center+n*0.223-UP*0.314, center+n*0.257-UP*0.224,
                 center+n*0.257+UP*0.183, center+n*0.203+UP*0.286],
             0.017, "copper", 7, bend=0.076)
    for z in (-0.178, 0.141):
        rim(s, center+UP*z, UP, 0.269, 0.043, 0.031, "alloy", 32)
    turn(s, center, UP, [(0.243, 0.238), (0.273, 0.261), (0.306, 0.208),
                         (0.373, 0.119), (0.381, 0.021)], "copper", 24)
    return s


def orbital_jump_gate():
    """Double toroidal truss and fitted optical stations around the open passage."""
    s = equipment("orbital_jump_gate")
    s.palette.update(paint="8f9ba0", stripe="a77541", frame="2b3945", steel="74878c",
                     alloy="465360", ceramic="c2c9c7", copper="815740",
                     glass="41676b", light="83bac0")
    o = Vector((0, 0, 0))
    for side in SIDES:
        rim(s, Y*1.071*side, -Y, 19.11, 1.26, 0.79, "frame", 128)
        rim(s, Y*0.756*side, -Y, 17.689, 0.73, 0.53, "alloy", 128)
    rim(s, o, -Y, 17.341, 0.62, 1.44, "frame", 128)
    for j in range(32):
        a = tau*j/32
        b = tau*(j+1)/32
        u = Vector((cos(a), 0, sin(a)))
        v = Vector((-sin(a), 0, cos(a)))
        beam(s, u*17.05 - Y*1.15, u*18.768 - Y*1.15, 0.461, 0.686, "alloy", up=-Y)
        beam(s, u*17.05 + Y*1.15, u*18.768 + Y*1.15, 0.461, 0.686, "alloy", up=Y)
        beam(s, u*18.44 - Y*1.131, u*18.44+Y*1.131, 0.524, 0.679, "frame", up=u)
        new_u = Vector((cos(b), 0, sin(b)))
        beam(s, u*18.875 - Y*1.054, new_u*18.875 + Y*1.054, 0.329, 0.402,
             "alloy", up=(u+new_u).normalized())
        # Cladding bridges two spines, with occasional exposed bays and
        # inset radiator slats at the power distribution nodes.
        if j % 8 in (2, 5):
            for i in range(5):
                start = a + i*(b-a)/5
                arc(s, o, start + 0.003, start+0.029, 19.63, 0.62, 2.793,
                    "steel", 2, axis=-Y)
        else:
            arc(s, o, a+0.003, b-0.003, 19.661, 0.651, 3.097, "paint", 5, axis=-Y)
            arc(s, o, a+0.009, b-0.009, 19.765, 0.164, 1.782,
                "alloy" if j % 4 else "stripe", 5, axis=-Y)
        arc(s, o, a+0.004, b-0.004, 16.963, 0.471, 2.435, "steel", 5, axis=-Y)
        for side in SIDES:
            arc(s, Y*side*1.498, a+0.007, b-0.007, 19.27, 1.214, 0.346,
                "paint" if j % 4 else "alloy", 5, axis=-Y)
            arc(s, Y*side*1.649, a+0.019, b-0.031, 19.013, 0.648, 0.147,
                "alloy" if j%4 else "copper", 5, axis=-Y)
            arc(s, Y*side*1.223, a+0.012, b-0.012, 16.984, 0.48, 0.307,
                "seal", 5, axis=-Y)
            arc(s, Y*side*1.371, a+0.026, b-0.026, 16.857, 0.163, 0.079,
                "light" if j % 4 else "steel", 4, axis=-Y)
        if j % 4:
            continue
        # Radial projector pods nest into the ring. A pair of outer
        # counterweights hints at the station's principal docking axis.
        reach = 22.343 if j % 16 == 0 else 20.516
        beam(s, u*17.93, u*reach, 2.371, 3.857, "alloy", up=Y, taper=0.73)
        beam(s, u*18.613, u*14.907, 2.453, 4.469, "frame", up=Y, taper=0.524)
        beam(s, u*15.163, u*14.355, 1.158, 2.438, "steel", up=Y, taper=0.65)
        for side in SIDES:
            beam(s, u*15.135, u*17.418 + v*side*2.324, 0.473, 1.844, "alloy",
                 up=Y, taper=0.853)
            beam(s, u*18.513 + Y*side*1.87, u*15.477 + Y*side*1.164,
                 1.259, 0.713, "paint", up=Y, taper=0.638)
            beam(s, u*reach+Y*side*1.31, u*18.924+Y*side*1.804,
                 1.74, 0.461, "paint", up=Y, taper=0.73)
            if reach > 22:
                beam(s, u*22.035, u*19.145 + v*side*2.224, 0.731, 1.165, "steel", up=Y)
            sleeve(s, u*18.166 + Y*side*2.019, Y, 0.692, 0.537, "steel", 16)
            work_lamp(s, u*18.166 + Y*side*2.201, Y*side, 0.479)
        sleeve(s, u*reach, u, 0.918, 0.893, "frame", 12)
        sleeve(s, u*14.459, u, 0.759, 0.72, "frame", 16)
        rim(s, u*14.104, u, 0.623, 0.146, 0.472, "copper", 16)
        sleeve(s, u*14.086, u, 0.482, 0.224, "glass", 16)
    return s
