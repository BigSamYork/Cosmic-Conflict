"""Astra bridge crane in Blender coordinates (Z up, +Y toward the launch gate).

The station supplies the fixed runway, carriage, animated wire falls and load
camera. The clear slot in the bridge spans every possible carriage position.
"""
from math import cos, sin, tau

from mathutils import Vector

from ground_forms import UP, X, Y, beam, plate, rim, sleeve, tube, turn
from station_equipment import SIDES, equipment, pivot, work_lamp

RAIL_TOP = 0.87
CARRIAGE_TREAD = -0.74
ROPE_PICKUP = 0.63


def end_truck(s, side):
    # Wheel treads meet the wall rails at 22.60 + 0.66 + 0.07 = 23.33 m.
    # The bridge origin is 23.40 m above the station datum.
    x = side * 40.5
    plate(s, (x, 0, 1.11), (1.98, 5.67, 0.56), "paint")
    plate(s, (x, 0, 1.39), (2.04, 5.71, 0.095), "stripe")
    for sign in SIDES:
        cheek = x + sign * 0.41
        plate(s, (cheek, 0, 0.58), (0.21, 5.24, 0.86), "frame")
        plate(s, (cheek + 0.115 * sign, 0, 0.52), (0.08, 2.83, 0.34), "alloy")
        beam(s, (x - 2.95 * side, 1.43 * sign, -0.55),
             (x - 0.65 * side, 1.43 * sign, 0.98), 0.53, 0.46, "paint")
    for direction in SIDES:
        at = Vector((x, direction * 1.88, 0.41))
        sleeve(s, at, X, 0.48, 0.57, "steel", 24)
        for sign in SIDES:
            pivot(s, at + X * (0.34 * sign), sign * X, 0.30, 0.57, rim_finish="alloy")
        # End buffers, a protected beacon and a recessed inspection hatch.
        sleeve(s, (x, direction * 2.78, 1.13), Y, 0.22, 0.24, "rubber", 12)
        lamp = Vector((x, direction * 2.19, 1.45))
        sleeve(s, lamp, UP, 0.27, 0.15, "frame", 12)
        work_lamp(s, lamp + UP * 0.09, UP, 0.21)
        plate(s, (x, direction * 0.92, 1.45), (1.17, 1.43, 0.06), "frame")
        for n in range(5):
            plate(s, (x, direction * (0.46 + 0.23 * n), 1.49), (0.86, 0.092, 0.068), "alloy")


def hangar_bridge_girder():
    """Twin Warren trusses with transverse ties only outboard of the hoist."""
    s = equipment("hangar_bridge_girder")
    s.palette.update(paint="b07a38", stripe="c49343", light="e5a450")
    for side in SIDES:
        end_truck(s, side)
        y = side * 1.43
        for h in (-0.58, 0.63):
            beam(s, (-40.08, y, h), (40.08, y, h), 0.72, 0.24, "paint")
            beam(s, (-39.46, y, h - 0.126), (39.46, y, h - 0.126), 0.76, 0.072, "frame")
        beam(s, (-39.5, y, RAIL_TOP - 0.061), (39.5, y, RAIL_TOP - 0.061),
             0.394, 0.122, "steel", bevel=0.10)
        # Both the web and the joints stay within the chord width. The
        # trolley's nearest fairlead is 0.98 m inboard of each rail center.
        for i in range(-16, 16):
            x = i * 2.4
            h0, h1 = (-0.57, 0.55) if i % 2 else (0.55, -0.57)
            beam(s, (x, y, h0), (x + 2.4, y, h1), 0.245, 0.19, "stripe")
            if i % 2 == 0:
                plate(s, (x, y, 0), (0.25, 0.4, 1.16), "alloy")
            plate(s, (x, y + side * 0.17, h0 * 0.78), (0.52, 0.14, 0.36), "paint")
        # Solid sections at the ends transfer the rail loads to the trucks.
        for sign in SIDES:
            plate(s, (sign * 39.21, y, 0.025), (1.92, 0.49, 1.12), "frame")
            plate(s, (sign * 37.85, y, 0.925), (0.79, 0.57, 0.33), "rubber")
            plate(s, (sign * 38.24, y, 0.943), (0.21, 0.68, 0.49), "paint")
        # A 26 m stroke plus the 1.15 m pickup offset leaves the central
        # 54.3 m clear. Keep even the work lamps out of the rope path.
        for x in (30.7, 35.3, 39.5):
            beam(s, (side * x, -1.43, 0), (side * x, 1.43, 0), 0.38, 0.82, "frame")
        for sign in SIDES:
            beam(s, (side * 30.7, 1.39 * sign, 0), (side * 35.3, -1.39 * sign, 0),
                 0.18, 0.19, "alloy")
        for x in (-28.8, -14.4, 14.4, 28.8):
            plate(s, (x, y, -0.783), (0.81, 0.52, 0.145), "frame")
            plate(s, (x, y, -0.856), (0.59, 0.32, 0.056), "ceramic")

    # Access walk and double guard rails on one side. The return side carries
    # insulated conductor bars below the level of the moving wheel housings.
    beam(s, (-39.67, 2.26, 0.16), (39.67, 2.26, 0.16), 1.03, 0.14, "alloy")
    beam(s, (-39.65, 2.78, 0.26), (39.65, 2.78, 0.26), 0.085, 0.24, "paint")
    for h in (0.78, 1.34):
        tube(s, [(-39.55, 2.73, h), (39.55, 2.73, h)], 0.048, "stripe", 8)
    for h in (-0.22, 0.06):
        beam(s, (-39.74, -1.92, h), (39.74, -1.92, h), 0.15, 0.19, "seal")
        beam(s, (-39.74, -2.0, h), (39.74, -2.0, h), 0.034, 0.07, "copper")
    for i in range(-16, 17):
        x = 2.4 * i
        beam(s, (x, 1.43, 0.048), (x, 2.76, 0.048), 0.136, 0.152, "frame")
        beam(s, (x, 1.43, -0.55), (x, 2.57, 0.045), 0.105, 0.102, "alloy")
        beam(s, (x, 2.73, 0.18), (x, 2.73, 1.36), 0.082, 0.082, "paint", bevel=0)
        if i % 2 == 0:
            plate(s, (x, -1.72, -0.085), (0.19, 0.66, 0.65), "alloy")
    return s


def impeller(s, mouth):
    # Sweep a thin, cambered section from the hub into the lip. The blade
    # twists toward the tip, leaving a glimpse of the dark casing behind it.
    profile = [(-0.5, 0), (-0.37, -0.037), (-0.14, -0.034), (0.15, -0.01),
               (0.5, 0), (0.18, 0.079), (-0.12, 0.108), (-0.41, 0.069)]
    for i in range(18):
        rows = []
        for section in range(7):
            t = section / 6
            angle = i * tau / 18 + 0.39 * t * t
            radius = Vector((cos(angle), 0, sin(angle)))
            tangent = Vector((-sin(angle), 0, cos(angle)))
            p = mouth + radius * (0.181 + 0.63 * t) + Y * (0.044 - t * 0.065)
            pitch = 0.98 - 0.53 * t
            chord = tangent * cos(pitch) + Y * sin(pitch)
            normal = tangent * sin(pitch) - Y * cos(pitch)
            width = 0.077 + t * 0.142
            rows.append([p + (chord * u + normal * v) * width for u, v in profile])
        s.rows(rows, "alloy")
    sleeve(s, mouth, Y, 0.229, 0.247, "seal", 32)
    rim(s, mouth - Y * 0.111, Y, 0.226, 0.032, 0.049, "steel", 32)
    turn(s, mouth, Y, [(-0.318, 0.039), (-0.298, 0.094), (-0.225, 0.16),
                        (-0.135, 0.193), (-0.083, 0.194)], "alloy", 32)


def turbine(s, center):
    """A transport casing with a deep impeller at one end and a capped hub at the other."""
    turn(s, center, Y, [(-2.10, 0.79), (-1.96, 0.85), (1.25, 0.85),
                         (1.64, 0.79), (2.02, 0.68)], "frame", 40)
    for i in range(28):
        a = i * tau / 28
        r = Vector((cos(a), 0, sin(a)))
        p = center + r * 0.859
        beam(s, p - Y * 1.99, p + Y * 1.26, 0.103, 0.097, "alloy", up=r, bevel=0.38)
    for y, radius in ((-2.02, 0.932), (-0.54, 0.923), (0.59, 0.923), (1.22, 0.916), (1.88, 0.76)):
        rim(s, center + Y * y, Y, radius, 0.116, 0.092, "steel", 40)
    # The rolled lip shades a recessed ring of swept vanes. The hub and
    # outer shroud overlap the blade ends so the blades have visible roots.
    mouth = center - Y * 2.22
    rim(s, mouth, Y, 0.936, 0.159, 0.38, "alloy", 40)
    rim(s, mouth - Y * 0.166, Y, 0.945, 0.086, 0.068, "steel", 40)
    sleeve(s, center - Y * 2.103, Y, 0.787, 0.068, "rubber", 40)
    impeller(s, mouth)
    for i in range(16):
        a = i * tau / 16
        r = Vector((cos(a), 0, sin(a)))
        sleeve(s, mouth - Y * 0.192 + r * 0.824, Y, 0.024, 0.027, "seal", 6)
    aft = center + Y * 2.01
    sleeve(s, aft, Y, 0.724, 0.15, "seal", 32)
    rim(s, aft + Y * 0.077, Y, 0.609, 0.095, 0.115, "steel", 32)
    sleeve(s, aft + Y * 0.115, Y, 0.408, 0.17, "frame", 24)
    for i in range(12):
        a = i * tau / 12
        r = Vector((cos(a), 0, sin(a)))
        sleeve(s, aft + Y * 0.125 + r * 0.56, Y, 0.046, 0.069, "alloy", 6)


def hangar_crane_payload():
    """Bridle, lifting blocks and turbine share a single rigid load frame."""
    s = equipment("hangar_crane_payload")
    s.palette.update(paint="ae7533", stripe="c79242", light="ec9941")
    center = Vector((0, 0, -1.22))
    turbine(s, center)
    for side in SIDES:
        # Compression liners between the steel retaining bands and the casing.
        y = 1.43 * side
        rim(s, center + Y * y, Y, 0.934, 0.158, 0.243, "rubber", 40)
        rim(s, center + Y * y, Y, 1.002, 0.09, 0.183, "paint", 40)
        for sign in SIDES:
            shoe = Vector((sign * 1.012, y, -1.22))
            plate(s, shoe, (0.24, 0.415, 0.38), "frame")
            anchor = Vector((sign * 1.15, side * 0.792, 0.153))
            beam(s, shoe, anchor, 0.146, 0.173, "alloy", up=X)
            pivot(s, shoe, X * sign, 0.137, 0.34, sides=12)
            pivot(s, anchor, X * sign, 0.112, 0.36, sides=12)

        # Two boxed lifting beams keyed into a pair of exposed sheave banks.
        beam(s, (-1.77, side * 0.68, 0.155), (1.77, side * 0.68, 0.155),
             0.27, 0.335, "paint")
        beam(s, (-1.77, side * 0.68, 0.316), (1.77, side * 0.68, 0.316),
             0.31, 0.068, "stripe")
        x = side * 1.15
        beam(s, (x, -0.911, 0.173), (x, 0.911, 0.173), 0.317, 0.31, "paint")
        for sign in SIDES:
            lead = Vector((x, sign * 0.45, ROPE_PICKUP - 0.181))
            sleeve(s, lead, X, 0.229, 0.217, "steel", 20)
            for cheek in SIDES:
                plate(s, lead + X * (cheek * 0.131) - UP * 0.045,
                      (0.078, 0.47, 0.421), "frame", 0.3)
            pivot(s, lead, X * side, 0.092, 0.425, sides=12)
            # A recessed amber lens at each end replaces the luminous strip.
            cap = Vector((side * 1.758, sign * 0.68, 0.147))
            plate(s, cap, (0.13, 0.31, 0.338), "frame")
            work_lamp(s, cap + X * (0.073 * side), X * side, 0.092)
    return s
