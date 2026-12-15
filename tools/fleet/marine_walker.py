"""Thalassa heavy walker. Blender +Y leads the flight, +Z is up."""

from math import tau

from mathutils import Vector

from build_fleet import SIDES, Skin
from ground_forms import UP, X, Y, beam, plate, radial, rim, sleeve, tube, turn
from pursuit_hulls import arms, finish_link, socket

HIP_X = 15.8
HIP_LEVEL = -0.75
HIP_Y = (-5.23, 12.82)
KNEE = Vector((7.83, -2.83, -2.19))
SOLE = Vector((5.41, 4.72, -10.72))
ANKLE = SOLE + UP*1.94


def naval(name):
    s = Skin(name, "tide")
    s.palette.update(paint="486978", ceramic="adbbb8", stripe="c49151", glass="1b3846",
                     steel="869695", frame="33424b", copper="866453", light="c2d6c6",
                     alloy="546570", panel="425863")
    return s


def bridge(s):
    # A reverse rake on the glazing and a deep overhang shade the bridge.
    # Continuous mullions tie the sloping glass to both coamings.
    at = Vector((0, 6.75, 0))
    plate(s, at+UP*6.277, (19.73, 16.317, 4.437), "paint", 0.37)
    plate(s, at+UP*8.465, (19.497, 15.811, 0.726), "frame", 0.32)
    bottom = [(7.35, 6.91), (-7.35, 6.91), (-9.05, 4.54), (-9.05, -4.54),
              (-7.35, -6.91), (7.35, -6.91), (9.05, -4.54), (9.05, 4.54)]
    front = [at+Vector((x, y, 8.67)) for x, y in bottom]
    rear = [at+Vector((x*1.113, y*1.147, 11.368)) for x, y in bottom]
    s.rows((front, rear), "glass", smooth=False)
    for j, divisions in enumerate((7, 1, 4, 1, 7, 1, 4, 1)):
        n = (j+1) % 8
        for i in range(divisions):
            a = front[j].lerp(front[n], i/divisions)
            b = rear[j].lerp(rear[n], i/divisions)
            beam(s, a, b, 0.34 if i else 0.544, 0.495 if i else 0.641, "frame", up=Y)
    plate(s, at+UP*11.492, (21.412, 17.114, 0.72), "panel", 0.283)
    plate(s, at+UP*11.915, (21.693, 17.549, 0.462), "ceramic", 0.276)
    plate(s, at+UP*12.298, (9.728, 8.351, 0.611), "alloy", 0.29)
    plate(s, at+UP*12.604, (8.416, 7.363, 0.337), "frame")
    for j in range(9):
        plate(s, at+Y*(j-4)*0.722+UP*12.791, (7.686, 0.411, 0.241), "steel")
    for side in SIDES:
        # The cast-to-surface radar landing lies directly over a reinforced corner.
        p = X*side*8
        plate(s, p+UP*11.827, (5.514, 5.331, 1.786), "paint", 0.521)
        sleeve(s, p+UP*12.713, UP, 2.71, 0.557, "alloy", 20)
        for j in (0, 1):
            funnel = Vector((side*7.02, 8.035+j*2.813, 12.311))
            sleeve(s, funnel, UP, 1.371, 0.647, "paint", 18)
            turn(s, funnel, UP, [(0.16, 1.227), (1.511, 1.089), (1.624, 1.083),
                                 (1.634, 0.794), (0.015, 0.816)], "frame", 18, caps=False)
            rim(s, funnel+UP*1.58, UP, 1.149, 0.224, 0.314, "steel", 18)
            rim(s, funnel+UP*0.777, UP, 1.228, 0.183, 0.289, "stripe", 18)
        p = at+X*side*9.826
        plate(s, p+UP*6.344, (0.582, 9.662, 2.871), "alloy")
        for i in range(4):
            plate(s, p+Vector((0.34*side, -3.122+i*2.236, 6.576)),
                  (0.187, 1.646, 1.38), "glass", 0.367)
        # Deck catwalk, stanchions and a continuous handrail.
        plate(s, p+X*side*0.49+UP*5.006, (3.016, 10.109, 0.559), "frame")
        for j in range(5):
            q = p+Vector((1.791*side, (j-2)*2.243, 4.946))
            sleeve(s, q+UP*0.787, UP, 0.086, 1.676, "steel", 7)
        for h in (5.829, 6.547):
            q = p+Vector((1.791*side, 0, h))
            tube(s, [q-Y*4.491, q+Y*4.491], 0.088, "steel", 7)


def tempest():
    s = naval("tempest_walker")
    s.shell((0, 0, -0.31), [(-11.314, 10.616, 3.965, 0.193),
                             (-7.845, 14.991, 4.742, 0.033), (7.762, 14.886, 4.822, 0.172),
                             (13.913, 13.544, 4.543, 0.438), (18.865, 8.462, 3.621, 0.932),
                             (22.378, 1.374, 2.68, 1.936)],
            "panel", plated=False, power=0.47, sectors=32)
    plate(s, (0, 2.036, 3.659), (26.455, 23.876, 1.365), "paint", 0.292)
    plate(s, (0, 3.426, 4.283), (24.761, 23.348, 0.763), "ceramic", 0.224)
    plate(s, (0, 10.852, 4.191), (18.746, 15.903, 0.948), "paint", 0.52)
    beam(s, (0, 12.962, 3.202), (0, 22.714, 4.14),
         4.728, 1.164, "paint", taper=0.527)
    plate(s, (0, -11.044, -0.446), (15.609, 1.493, 6.877), "paint", 0.319)
    plate(s, (0, -2.011, 6.595), (11.04, 7.624, 7.114), "frame", 0.474)
    plate(s, (0, -2.416, 9.472), (9.791, 5.938, 1.88), "paint", 0.344)
    socket(s, (0, -9.27, 9))
    for side in SIDES:
        x = 12*side
        # Deep buttresses join the upper shoulders to the two leg pivots.
        plate(s, (x, 0.46, 0.604), (5.561, 23.619, 6.877), "paint", 0.44)
        plate(s, (x, -8.169, -1.717), (7.658, 8.035, 6.616), "alloy", 0.479)
        socket(s, (x, -15.137, -2))
        plate(s, (side*3.585, -11.722, -0.464), (5.419, 0.696, 4.77), "frame")
        for j in range(7):
            plate(s, (side*3.585, -12.109, -2.161+j*0.575),
                  (4.768, 0.427, 0.351), "alloy")
        beam(s, (side*1.916, -12.248, -2.711), (side*1.916, -12.248, 1.802),
             0.183, 0.251, "steel", up=Y)
        tube(s, [(side*6.564, -11.609, -2.101), (side*6.564, -12.338, -0.742),
                 (side*6.564, -12.334, 1.933), (side*5.977, -11.591, 2.497)],
             0.169, "steel")
        beam(s, (side*5.454, -9.638, 2.494), (side*2.478, -6.441, 7.168),
             1.946, 2.164, "alloy", taper=0.916)
        tube(s, [(side*4.819, -5.336, 6.767), (side*6.561, -6.109, 5.769),
                 (side*9.762, -8.871, 5.037), (side*11.184, -9.073, 2.584)],
             0.418, "steel", 10)
        for y in HIP_Y:
            p = Vector((side*HIP_X, y, HIP_LEVEL))
            plate(s, p-X*side*2.518+UP*1.69, (6.297, 6.987, 6.329), "panel", 0.386)
            sleeve(s, p-X*side*1.627, X, 3.414, 4.657, "frame", 24)
            rim(s, p+X*side*0.627, X, 3.528, 0.722, 0.645, "steel", 24)
            rim(s, p+X*side*0.826, X, 2.899, 0.68, 0.867, "seal", 24)
            beam(s, p-X*side*0.632+UP*2.617, p-X*side*5.464+UP*5.592,
                 4.731, 2.262, "paint")
            for j in range(8):
                a = j*tau/8
                n = radial(a)
                sleeve(s, p+Y*n.x*3.106+UP*n.y*3.106+X*side*0.96, X,
                       0.203, 0.265, "alloy", 8)
        for j in range(4):
            y = 3.771+(j-1.5)*2.183
            plate(s, (side*14.899, y, -1.548), (1.171, 2.053, 3.593), "alloy")
            plate(s, (side*15.497, y, -1.548), (0.397, 1.587, 2.633), "panel")
        for h in (3.673, 2.761):
            beam(s, (side*11.34, 14.733, h), (side*1.614, 22.211, h+0.72),
                 1.373, 0.671, "frame" if h < 3 else "steel")
        for j in range(3):
            sleeve(s, (side*(1.678+1.877*j), 16.34, 4.471), UP, 0.78, 0.792, "alloy", 14)
            rim(s, (side*(1.678+1.877*j), 16.34, 4.854), UP, 0.817, 0.148, 0.286, "steel", 14)
    arms(s, (11.361, -6.113, 3.676), (13.342, 1.274, 3.951), (6.747, 6.883))
    bridge(s)
    return s


def tempest_leg():
    s = naval("tempest_leg")
    axis = ANKLE.cross(KNEE).normalized()
    normal = axis.cross(KNEE).normalized()
    if normal.z < 0:
        normal.negate()
    # Captive hip ball and upper fork.
    s.pod((0, 0, 0), (2.617, 2.637, 2.627), "alloy", 14, 24)
    beam(s, KNEE*0.083, KNEE, 3.966, 3.591, "frame", up=normal, bevel=0.37, taper=0.792)
    beam(s, KNEE*0.164+normal*1.211, KNEE*0.942+normal*1.017,
         4.351, 1.979, "paint", up=normal, bevel=0.42, taper=0.819)
    for side in SIDES:
        p = KNEE+axis*side*1.703
        beam(s, KNEE*0.341+axis*side*1.841, p, 0.911, 2.911, "steel", up=normal)
        a = KNEE*0.273+axis*side*2.181
        b = KNEE*0.796+axis*side*2.176
        beam(s, a, b, 0.538, 2.328, "alloy", up=normal, bevel=0.359)
        beam(s, a+axis*side*0.264, b+axis*side*0.271, 0.199, 1.459, "frame", up=normal)
        sleeve(s, a+axis*side*0.268, axis, 0.551, 0.55, "paint", 14)
        for j in range(4):
            q = a.lerp(b, 0.208+j*0.107)+axis*side*0.35
            beam(s, q-normal*0.564, q+normal*0.564, 0.163, 0.184,
                 "stripe" if j == 1 else "steel", up=axis, bevel=0.251)
        sleeve(s, p, axis, 2.149, 0.784, "paint", 20)
        rim(s, p+axis*side*0.381, axis, 1.637, 0.38, 0.389, "alloy", 20)
        sleeve(s, p+axis*side*0.542, axis, 1.181, 0.295, "frame", 18)
        sleeve(s, p+axis*side*0.683, axis, 0.697, 0.248, "steel", 12)
        for j in range(6):
            n = radial(j*tau/6)
            q = p+axis*side*0.548+(normal*n.x+KNEE.normalized()*n.y)*1.422
            sleeve(s, q, axis, 0.143, 0.28, "frame", 6)
    sleeve(s, KNEE, axis, 1.433, 4.169, "seal", 20)
    # Lower link pivots around the common kingpin, with its own exposed
    # guide pair, a full return casing and an ankle ball.
    start = len(s.vertices)
    normal = axis.cross(ANKLE-KNEE).normalized()
    sleeve(s, KNEE, axis, 2.037, 2.738, "frame", 20)
    beam(s, KNEE, ANKLE, 2.585, 3.23, "alloy", bevel=0.379, taper=0.617, up=normal)
    beam(s, KNEE.lerp(ANKLE, 0.253)+normal*0.274, KNEE.lerp(ANKLE, 0.778)+normal*0.219,
         2.805, 3.268, "paint", up=normal, bevel=0.351, taper=0.917)
    for side in SIDES:
        a = KNEE.lerp(ANKLE, 0.275)+axis*side*1.382
        b = KNEE.lerp(ANKLE, 0.871)+axis*side*0.823
        end = a.lerp(b, 0.738)
        sleeve(s, (a+end)*0.5, b-a, 0.438, (end-a).length, "frame", 12)
        sleeve(s, (end+b)*0.5, b-a, 0.288, (b-end).length+0.44, "steel", 12)
        sleeve(s, end, b-a, 0.47, 0.423, "stripe", 12)
        sleeve(s, b, axis, 0.426, 0.719, "alloy", 10)
        a = KNEE.lerp(ANKLE, 0.246)+normal*side*1.432
        b = KNEE.lerp(ANKLE, 0.722)+normal*side*1.409
        beam(s, a, b, 1.972, 1.09, "paint", up=normal, taper=0.74)
        beam(s, a+normal*side*0.531, b+normal*side*0.342,
             1.267, 0.384, "alloy", up=normal, taper=0.681)
    s.pod(ANKLE, (1.117, 1.117, 1.117), "steel", 10, 20)
    finish_link(s, start, 1)

    start = len(s.vertices)
    plate(s, SOLE+UP*0.613, (6.247, 8.783, 0.686), "seal", 0.456)
    plate(s, SOLE+UP*0.971, (6.348, 8.911, 0.584), "paint", 0.434)
    for j in range(7):
        p = SOLE+Vector((0, (j-3)*1.159, 0.196))
        plate(s, p, (5.787-0.792*max(0, abs(j)-1), 1.034, 0.392), "panel")
    sleeve(s, SOLE+UP*1.374, UP, 2.016, 0.826, "frame", 20)
    rim(s, SOLE+UP*1.681, UP, 1.813, 0.733, 0.719, "steel", 20)
    for side in SIDES:
        for sign in SIDES:
            q = SOLE + X*side*1.423 + Y*sign*3.579
            beam(s, q+UP*1.041, SOLE+X*side*0.839+Y*sign*1.267+UP*1.785,
                 0.636, 0.478, "alloy")
            sleeve(s, q+UP*1.283, UP, 0.362, 0.342, "steel", 10)
        plate(s, SOLE+X*side*2.978+UP*1.025, (0.471, 3.981, 0.392), "stripe")
    finish_link(s, start, 2)
    return s
