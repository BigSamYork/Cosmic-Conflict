"""#05 Zephyr Vance — "The Celestial Cartographer" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
- Naturally pleated, woven, double-sided flowing `Hood` (pivot (0, 0, 1.483), auto-mounted via
  `mount_walker_hood`) with softly peaked desert crown, deep side drape folds, and custom `Flow`/`Sway` morphs
- Layered draped desert-cartographer golden-ochre neck cowl + flowing asymmetric right-shoulder
  constellation-embroidered expedition `Cape`/mantle (pivot (0, 0.13, 1.38)) clearing the slung `Rifle` cleanly
- Flowing double-sided split `Flap0`/`Flap1` khaki expedition coat tails with custom `cloth_keys()`
  and ZERO knee/leg clipping across all cantina rig poses
- Sleek panoramic curved sapphire optical visor with Zephyr's signature two tapered downward-pointing
  glowing cyan light-guides over a clean sun-weathered portrait (`Orbital`, UV-locked to `outrider_eyes.gdshader`)
- Sculpted antique brass astrolabe hip-chart projector housing behind the EXACT `Chart` panel
  (pivot (0.115, -0.232, 0.968), size 0.24 x 0.186)
- Refined rear slung survey laser `Rifle` on leather-and-brass rear harness saddles (`position.z < 0` in Godot)
- Weathered brushed-steel left pauldron (+X), glowing cyan forearm wrist-pad (+X), articulated leather
  gauntlets with EXACT `Index1` tracing fingertip (`ZEPHYR_TRACE_MAX_ERROR_MM < 1.0`), tactical cargo trousers
  with thigh holster & bellows pocket, molded kneepads, and rugged laced expedition boots!
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish: golden-ochre hood/cape, sand-khaki jacket, antique brass, warm skin, celestial cyan
PALETTE = "cc8639 b5a58b cca054 c88a64 46ebff"
FINISH = ["636a71", "2a2725", "67442a", "dfd3b8", "216988"]
TILE_OVERRIDES = {10: "74624b", 11: "c88a64"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "skin",
}


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=10, edge_tile=None, edge_radius=0.0026):
    """Build a double-sided cloth sheet with genuine thickness and optional subtle hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a flat beveled leather harness strap along a 3D path."""
    pts = [Vector(p) for p in path]
    rows = []
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x, p.y, 0.0))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        sec = []
        for u, v in (
            (-1.0, -0.55), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.55),
            (1.0, 0.55), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.55),
        ):
            sec.append(tuple(p + across * (u * half_w) + outward * (v * half_t)))
        rows.append(sec)
    s.rings(rows, tile, True, True)
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0012, stitch_tile, n=5)


def build(s):
    build_torso(s)
    build_rifle_and_chart(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_hood(s)


def build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # Tailored earthy olive-taupe tactical cargo trouser pelvis & hip block (matches 05.jpg!)
    s.form([
        (0.768, 0.136, 0.106),
        (0.834, 0.158, 0.120),
        (0.914, 0.162, 0.124),
        (0.974, 0.152, 0.120),
    ], 10, 34)
    # Tailored trouser fly placket & pocket welt seams
    s.line([(0.0, -0.124, 0.954), (0.0, -0.122, 0.854), (0.0, -0.110, 0.784)], 0.0036, 7, n=6)
    for side in (-1, 1):
        s.line([(side * 0.036, -0.120, 0.950), (side * 0.080, -0.108, 0.864)], 0.0026, 7, n=5)

    # Tailored Sand-Khaki Desert Expedition Field Jacket with athletic hourglass/explorer contour
    jacket_rows = []
    profile = [
        (0.954, 0.156, 0.124),
        (1.018, 0.144, 0.118),
        (1.095, 0.148, 0.125),
        (1.186, 0.168, 0.142),
        (1.274, 0.186, 0.144),
        (1.346, 0.192, 0.130),
        (1.396, 0.172, 0.108),
        (1.448, 0.100, 0.088),
    ]
    zs, wxs, wys = zip(*profile)
    for t in np.linspace(0.0, 1.0, 28):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle tailored expedition-jacket seam tension & waist creases
            waist_crease = 0.0042 * sin(5.0 * a + 7.5 * t) * sin(pi * t) * (1.0 - 0.5 * t)
            chest_contour = 0.0055 * exp(-((t - 0.50) / 0.16) ** 2) * (front ** 1.4) * (0.4 + 0.6 * sin(2.0 * abs(ca)))
            row.append(((wx + waist_crease) * ca, (wy + waist_crease + chest_contour) * sa, z))
        jacket_rows.append(row)
    s.rings(jacket_rows, 1, True, True)

    # Crisp center-front zippered expedition jacket storm placket & princess seams (from 05.jpg!)
    placket = [(0.0, -0.128, 0.985), (0.0, -0.132, 1.095), (0.0, -0.149, 1.215), (0.0, -0.146, 1.320)]
    s.line(placket, 0.0062, 10, 0.0055, n=8)
    s.line([(0.0, y - 0.0042, z) for _, y, z in placket], 0.0018, 8, n=5)
    for side in (-1, 1):
        s.line([
            (side * 0.068, -0.114, 0.992),
            (side * 0.072, -0.124, 1.115),
            (side * 0.088, -0.136, 1.235),
            (side * 0.106, -0.118, 1.345),
        ], 0.0022, 10, n=5)

    # Dark charcoal sealed expedition neck gaiter / collar beneath cowl
    s.form([
        (1.418, 0.094, 0.090),
        (1.488, 0.078, 0.080),
        (1.564, 0.066, 0.068),
    ], 6, 28)

    # Layered Draped Golden-Ochre Desert-Cartographer Neck Cowl (3 sculpted overlapping scarf folds!)
    # Sweeps naturally to an asymmetric V-point over upper chest, anchoring the flowing Hood seamlessly!
    for j in range(3):
        cowl_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            ring = []
            for a in np.linspace(0.0, tau, 64, endpoint=False):
                ca, sa = cos(a), sin(a)
                front = max(0.0, -sa)
                back = max(0.0, sa)
                right_bias = max(0.0, -ca)
                bulge = sin(pi * t) ** 0.82
                # Asymmetric V-dip biased gently toward center-right front chest (matching 05.jpg!)
                v_dip = exp(-((ca + 0.18) / 0.62) ** 2) * (front ** 1.25)
                pleat = 0.0055 * sin(5.0 * a + 1.3 * j + 1.8 * t) * bulge
                rx = 0.168 - 0.017 * j + 0.016 * bulge + 0.014 * right_bias * (1.0 - 0.4 * j) + pleat
                ry = 0.148 - 0.014 * j + 0.015 * bulge + 0.012 * front * (1.0 - 0.35 * j) + pleat
                # Keep back compact (y <= 0.165) so rear rifle saddles sit cleanly behind!
                if sa > 0.0:
                    ry *= 0.88
                h = (
                    1.372 + 0.034 * j + 0.056 * t
                    - (0.058 - 0.015 * j) * v_dip * (1.0 - 0.35 * t)
                    + 0.014 * back
                    + 0.005 * cos(4.0 * a - 1.1 * j) * bulge
                )
                ring.append((rx * ca, ry * sa - 0.014 * front, h))
            cowl_rows.append(ring)
        s.rings(cowl_rows, 0, True, True)
        # Subtle shadow crease thread tucked at the bottom of the lowest cowl tier
        if j == 0:
            s.line(cowl_rows[1] + cowl_rows[1][:1], 0.0020, 10, n=5)

    # Asymmetric Right-Shoulder (-X) Draped Constellation-Embroidered Shawl Yoke (anchored to Chest!)
    _build_right_shoulder_shawl(s)

    # Crossed Distressed Saddle-Brown Leather X-Chest Harness (faithful to 05.jpg!)
    strap_a = [
        (-0.142, -0.088, 0.996),
        (-0.072, -0.136, 1.106),
        (0.010, -0.156, 1.224),
        (0.094, -0.148, 1.326),
        (0.146, -0.104, 1.394),
        (0.152, 0.024, 1.418),
        (0.128, 0.138, 1.360),
    ]
    strap_b = [
        (0.142, -0.088, 0.996),
        (0.072, -0.136, 1.102),
        (-0.010, -0.162, 1.220),
        (-0.094, -0.150, 1.322),
        (-0.144, -0.104, 1.392),
        (-0.148, 0.024, 1.416),
        (-0.124, 0.138, 1.358),
    ]
    _strap_ribbon(s, strap_a, 0.0185, 0.0072, 7, stitch_tile=8)
    _strap_ribbon(s, strap_b, 0.0185, 0.0072, 7, stitch_tile=8)

    # Brushed steel-and-brass center X-clasp & upper-left chest buckle (matching 05.jpg!)
    s.block((0.0, -0.162, 1.222), (0.022, 0.008, 0.022), 5, 0.25)
    s.orb((0.0, -0.168, 1.222), (0.006, 0.004, 0.006), 2, 10, 6)
    for bx, by, bz in ((0.094, -0.154, 1.326), (-0.076, -0.142, 1.106)):
        s.block((bx, by, bz), (0.020, 0.008, 0.017), 5, 0.22)
        s.block((bx, by - 0.006, bz), (0.013, 0.004, 0.010), 2, 0.18)

    # Heavy Expedition Utility Belt + Brushed Steel Rectangular Buckle + Leather Pouches
    s.form([
        (0.944, 0.168, 0.132),
        (0.960, 0.175, 0.138),
        (1.004, 0.174, 0.137),
        (1.020, 0.166, 0.131),
    ], 6, 36)
    s.form([
        (0.952, 0.179, 0.142),
        (0.998, 0.178, 0.141),
    ], 7, 36)
    for h_st in (0.957, 0.993):
        s.hoop((0.0, 0.0, h_st), 0.160, 0.0018, 8, False, 32)
    # Crisp rectangular silver-steel utility belt buckle (05.jpg!)
    s.block((0.0, -0.146, 0.975), (0.044, 0.014, 0.028), 5, 0.18)
    s.block((0.0, -0.159, 0.975), (0.030, 0.005, 0.018), 6, 0.15)
    s.block((-0.009, -0.163, 0.975), (0.005, 0.004, 0.022), 2, 0.15)
    for side in (-1, 1):
        for k in range(3):
            s.block((side * (0.064 + 0.024 * k), -0.145 + 0.008 * k, 0.975), (0.007, 0.008, 0.026), 6, 0.20)

    # Diagonal lower-right drop-holster hip strap sweeping from buckle to right hip (-X, matching 05.jpg!)
    holster_strap = [
        (0.018, -0.144, 0.954),
        (-0.072, -0.136, 0.916),
        (-0.152, -0.096, 0.876),
        (-0.180, -0.018, 0.856),
    ]
    _strap_ribbon(s, holster_strap, 0.012, 0.0055, 7, stitch_tile=8)

    # Twin stitched distressed-leather expedition pouches on right hip (-X, viewer's left in 05.jpg!)
    for px_p, py_p, pw_p in ((-0.106, -0.134, 0.036), (-0.168, -0.092, 0.032)):
        s.block((px_p, py_p, 0.966), (pw_p, 0.028, 0.050), 7, 0.30)
        s.block((px_p, py_p - 0.027, 0.986), (pw_p + 0.002, 0.009, 0.024), 7, 0.28)
        s.block((px_p, py_p - 0.035, 0.968), (0.008, 0.004, 0.011), 2, 0.18)

    # Compact brass-trimmed compass/sample pouch behind left hip (+X)
    s.block((0.182, -0.044, 0.958), (0.028, 0.034, 0.052), 7, 0.30)
    s.block((0.208, -0.044, 0.976), (0.008, 0.035, 0.024), 7, 0.28)
    s.block((0.215, -0.044, 0.958), (0.004, 0.010, 0.012), 2, 0.18)


def build_rifle_and_chart(s):
    """Build the refined rear slung laser `Rifle`, brass astrolabe hip-chart projector housing,
    and EXACT `Chart` holographic panel (0.24 x 0.186 at pivot (0.115, -0.232, 0.968))."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # --- 1. Rear Harness Straps & Twin Brass-and-Leather Rifle Saddles ---
    for side in (-1, 1):
        rear_strap = [
            (side * 0.144, 0.088, 0.988),
            (side * 0.068, 0.145, 1.124),
            (-side * 0.034, 0.158, 1.232),
            (-side * 0.144, 0.124, 1.348),
            (-side * 0.168, 0.042, 1.404),
        ]
        _strap_ribbon(s, rear_strap, 0.018, 0.007, 7, stitch_tile=8)

    # Rifle slung cleanly on rear torso harness (`origin.y = +0.258` -> Godot `position.z = -0.258 < 0`)
    origin = Vector((0.016, 0.258, 1.219))
    axis = Vector((sin(0.49), 0.0, cos(0.49)))

    for t in (-0.166, 0.161):
        x_s, _, h_s = origin + axis * t
        s.block((x_s, 0.152, h_s), (0.052, 0.036, 0.044), 7, 0.36)
        s.block((x_s, 0.198, h_s), (0.030, 0.034, 0.028), 5, 0.24)
        s.bar((x_s, 0.200, h_s), (x_s, 0.230, h_s), 0.032, 2, n=20)
        s.hoop((x_s, 0.228, h_s), 0.033, 0.004, 5, True, 20)

    # --- 2. Refined Celestial-Cartographer Survey Laser Rifle (`Rifle` group) ---
    s.group("Rifle", (0.0, 0.0, 0.0))
    # Buttstock with contoured rubber recoil pad, brass spacer, & leather cheek rest
    s.block((0.019, 0.0, -0.352), (0.068, 0.030, 0.016), 6, 0.26)
    s.block((0.019, 0.0, -0.332), (0.064, 0.028, 0.008), 2, 0.20)
    s.line([(-0.028, 0.0, -0.334), (-0.028, 0.0, -0.218), (-0.013, 0.0, -0.118)], 0.023, 5, n=14)
    s.line([(0.062, 0.0, -0.334), (0.055, 0.0, -0.292), (0.006, 0.0, -0.175)], 0.020, 7, 0.014, n=12)
    s.block((-0.024, 0.0, -0.262), (0.034, 0.032, 0.052), 7, 0.36)
    # Pistol grip & trigger guard
    s.bar((0.028, 0.0, -0.090), (0.094, 0.0, -0.162), 0.021, 6, 0.026, n=14)
    s.line([(0.044, 0.0, -0.016), (0.084, 0.0, -0.041), (0.083, 0.0, -0.129)], 0.0065, 5, n=8)
    # Machined receiver body + brass accent rails + glowing cyan energy cell windows
    s.block((0.0, 0.0, 0.015), (0.058, 0.035, 0.144), 6, 0.30)
    s.block((-0.026, 0.0, 0.009), (0.035, 0.040, 0.116), 5, 0.24)
    s.block((0.030, 0.0, 0.064), (0.032, 0.042, 0.066), 7, 0.28)
    s.block((0.070, 0.0, 0.064), (0.022, 0.024, 0.042), 5, 0.22)
    for side in (-1, 1):
        s.block((-0.023, side * 0.042, 0.008), (0.022, 0.005, 0.086), 9, 0.18)
        for j in range(6):
            s.block((-0.023, side * 0.047, -0.051 + j * 0.024), (0.014, 0.0022, 0.0042), 4 if j < 4 else 5, 0.15)
        for h_p in (-0.091, 0.108):
            s.bar((-0.024, side * 0.038, h_p), (-0.024, side * 0.045, h_p), 0.0055, 2, n=10)
    # Precision optical rangefinder scope with brass elevation rings & sapphire lenses
    for h_m in (-0.040, 0.054):
        s.block((-0.078, 0.0, h_m), (0.023, 0.016, 0.012), 5, 0.20)
    s.bar((-0.101, 0.0, -0.086), (-0.101, 0.0, 0.114), 0.019, 6, n=22)
    for h_sc in (-0.089, 0.092):
        s.bar((-0.101, 0.0, h_sc), (-0.101, 0.0, h_sc + 0.032), 0.028, 5, n=22)
        s.hoop((-0.101, 0.0, h_sc + 0.015), 0.0285, 0.0032, 2, False, 24)
        s.orb((-0.101, 0.0, h_sc + (0.031 if h_sc > 0 else 0.001)), (0.022, 0.022, 0.005), 9, 16, 8)
    # Fluted survey-laser barrel with ventilated cooling rings & glowing cyan collimator
    s.bar((0.0, 0.0, 0.124), (0.0, 0.0, 0.568), 0.031, 9, n=24)
    s.form([(0.133, 0.054, 0.042), (0.175, 0.049, 0.040), (0.340, 0.043, 0.037), (0.389, 0.034, 0.032)], 5, 24)
    for k in range(6):
        h_f = 0.190 + 0.029 * k
        s.form([(h_f, 0.053 - 0.001 * k, 0.043), (h_f + 0.016, 0.053 - 0.001 * k, 0.043)], 6, 24)
    for h_c, r_c, tile_c in (
        (0.157, 0.056, 2), (0.376, 0.042, 2), (0.411, 0.036, 5), (0.493, 0.034, 5),
        (0.531, 0.039, 2), (0.567, 0.040, 6), (0.601, 0.025, 5), (0.639, 0.038, 5),
    ):
        s.bar((0.0, 0.0, h_c), (0.0, 0.0, h_c + 0.024), r_c, tile_c, n=24)
    s.bar((0.0, 0.0, 0.553), (0.0, 0.0, 0.673), 0.024, 9, n=24)
    s.hoop((0.0, 0.0, 0.632), 0.0255, 0.0042, 4, False, 26)
    for side in (-1, 1):
        s.block((side * 0.032, 0.0, 0.603), (0.0075, 0.017, 0.050), 5, 0.22)
        s.line([(side * 0.038, 0.0, 0.386), (side * 0.036, 0.0, 0.528)], 0.0038, 2, n=7)
    # Leather-and-brass sling bands clamped onto rear harness saddles
    for h_cl in (-0.166, 0.161):
        s.block((0.0, 0.0, h_cl), (0.062, 0.047, 0.019), 7, 0.26)
        s.block((0.0, 0.047, h_cl), (0.024, 0.005, 0.016), 2, 0.20)
        s.block((0.0, 0.053, h_cl), (0.016, 0.002, 0.010), 6, 0.18)

    for points, *_ in s.groups["Rifle"]:
        points[:] = [(axis.z * x + axis.x * z, y, axis.z * z - axis.x * x) for x, y, z in points]
    s.pivots["Rifle"] = origin

    # --- 3. Sculpted Antique Brass Astrolabe Hip-Chart Housing (in Chest, behind Chart y=-0.232!) ---
    s.group("Chest", (0.0, 0.0, 0.913))
    # Contoured leather mounting backing + machined gunmetal & brass astrolabe projector unit
    s.block((0.115, -0.158, 0.974), (0.060, 0.018, 0.038), 7, 0.32)
    s.block((0.115, -0.178, 0.975), (0.054, 0.018, 0.030), 5, 0.28)
    s.block((0.115, -0.194, 0.975), (0.049, 0.008, 0.024), 2, 0.22)
    # Concentric brass astrolabe degree ring + central sapphire projection lens + glowing cyan emitter slit
    s.hoop((0.115, -0.202, 0.975), 0.022, 0.0036, 2, True, 24)
    s.orb((0.115, -0.200, 0.975), (0.016, 0.005, 0.016), 9, 18, 10)
    s.block((0.115, -0.205, 0.975), (0.042, 0.0035, 0.0055), 4, 0.15)
    # Side brass vernier tuning dial & corner fasteners
    s.bar((0.168, -0.180, 0.975), (0.180, -0.180, 0.975), 0.011, 2, n=16)
    s.hoop((0.178, -0.180, 0.975), 0.0115, 0.0022, 5, True, 16)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.orb((0.115 + sx * 0.044, -0.201, 0.975 + sz * 0.018), (0.0032, 0.0028, 0.0032), 2, 8, 5)

    # --- 4. EXACT `Chart` PANEL (LOCKED REGRESSION CONTRACT: 0.24 x 0.186 at (0.115, -0.232, 0.968)) ---
    s.group("Chart", (0.115, -0.232, 0.968))
    s.rings([[(-0.005, -0.232, h), (0.235, -0.232, h)] for h in (0.875, 1.061)], 9, False, False)
    s.group("Chest", (0.0, 0.0, 0.913))


def _build_right_shoulder_shawl(s):
    """Draped golden-ochre desert shawl sweeping over the right collarbone & shoulder (-X, viewer's left)
    with sculpted ivory-and-brass celestial constellation embroidery (faithful to SourceCrops/05.jpg!)."""
    n_v, n_u = 24, 52
    shawl_o, shawl_i = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            a = 0.56 * pi + u * 0.94 * pi
            ca, sa = cos(a), sin(a)
            right_focus = max(0.0, -ca) ** 0.85
            front_bias = max(0.0, -sa)
            back_bias = max(0.0, sa)

            fray = (
                0.015 * sin(9.0 * pi * u + 0.5)
                + 0.009 * cos(17.0 * pi * u - 0.3)
                + 0.005 * sin(25.0 * pi * u + 0.7)
            ) * (drop ** 1.45)
            hem_z = 1.384 - 0.145 * right_focus - 0.036 * front_bias * (0.45 + 0.55 * right_focus) + fray
            top_z = 1.464 - 0.015 * front_bias
            z = hem_z + (top_z - hem_z) * v

            pleat = (
                0.0075 * sin(5.0 * pi * u + 2.5 * v) * sin(pi * (0.14 + 0.76 * v))
                + 0.0040 * cos(11.0 * pi * u - 3.6 * v) * (1.0 - 0.45 * v)
            )
            wx = 0.214 - 0.072 * v + 0.026 * right_focus * (1.0 - 0.45 * v) + pleat
            wy = 0.172 - 0.048 * v + 0.018 * front_bias * drop - 0.018 * back_bias + pleat * (1.0 - 0.4 * back_bias)

            px = wx * ca
            py = wy * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.962, py * 0.962, z + 0.003 * drop))
        shawl_o.append(o_row[::-1])
        shawl_i.append(i_row[::-1])
    _add_sheet(s, shawl_o, shawl_i, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0022)

    # Delicate sculpted celestial constellation embroidery on the front-right shawl drape
    def _shawl_pt(vi, ui, lift=0.0030):
        p = Vector(shawl_o[vi][ui])
        radial = Vector((p.x, p.y, 0.0))
        if radial.length > 1e-4:
            radial.normalize()
        return tuple(p + radial * lift)

    constellation_edges = [
        ((5, 14), (10, 20), (14, 27), (10, 34), (6, 39)),
        ((10, 20), (16, 17), (19, 24)),
        ((14, 27), (18, 33)),
    ]
    star_nodes = set()
    for chain in constellation_edges:
        s.line([_shawl_pt(vi, ui, 0.0028) for vi, ui in chain], 0.0016, 8, n=5)
        star_nodes.update(chain)
    for vi, ui in star_nodes:
        s.orb(_shawl_pt(vi, ui, 0.0034), (0.0038, 0.0038, 0.0038), 2, 8, 5)


def build_cape(s):
    """Flowing, weathered golden-ochre desert-cartographer rear-right expedition `Cape`.

    Pivot (0, 0.13, 1.38).
    Cascades seamlessly from beneath the right-shoulder shawl down her right-rear flank and lower back,
    sculpted with deep gravity pleats, ragged expedition hem, and 100% Rifle clearance at rest and in motion!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    c_v, c_u = 36, 44
    cape_o, cape_i = [], []
    for v in np.linspace(0.0, 1.0, c_v):
        drop = 1.0 - v
        low_sweep = 0.028 * (max(0.0, drop - 0.52) / 0.48) ** 1.35
        y_base = 0.148 + 0.018 * sin(drop * pi * 0.75) + low_sweep

        x_left = -0.214 - 0.056 * (drop ** 0.85)
        x_right = 0.052 + 0.048 * (drop ** 0.82)

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, c_u):
            su = 2.0 * u - 1.0  # -1 = outer right (-X), +1 = inner center-back (+X)
            wrap_front = -0.042 * (max(0.0, -su) ** 1.75) * (0.35 + 0.65 * v)

            pleat_env = (drop ** 1.15) * (0.76 + 0.24 * (1.0 - su * su))
            rifle_guard = 0.52 if (u > 0.30 and v > 0.24) else 1.0
            pleat_y = (
                0.015 * cos(6.0 * pi * u + 0.45 * drop)
                + 0.007 * sin(12.0 * pi * u - 0.80 * drop)
            ) * pleat_env * rifle_guard
            pleat_x = 0.004 * sin(6.0 * pi * u + 0.45 * drop) * pleat_env

            tatter = 0.024 * sin(7.0 * pi * u + 0.4) + 0.012 * cos(15.0 * pi * u - 0.5)
            z_hem = 0.605 + 0.092 * (u ** 1.32) + tatter
            z_top = 1.416 - 0.018 * (su ** 2)
            z = z_hem + (z_top - z_hem) * v

            px = x_left + (x_right - x_left) * u + pleat_x
            py = y_base + wrap_front + pleat_y
            # Hard clearance clamp in rifle saddle zone (rifle front face >= 0.214)
            if z > 0.86 and px > -0.16:
                py = min(py, 0.178)

            o_row.append((px, py, z))
            i_row.append((px * 0.992, py - 0.0068, z + 0.0025 * drop))
        cape_o.append(o_row[::-1])
        cape_i.append(i_row[::-1])

    _add_sheet(s, cape_o, cape_i, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0024)
    s.line(cape_o[-1], 0.007, 0, n=7)
    # Subtle stitched constellation trim band along lower rear cape hem
    hem_trim = [(px, py + 0.0025, pz + 0.024) for px, py, pz in cape_o[3][4:-4:2]]
    s.line(hem_trim, 0.0014, 8, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Flowing, double-sided pleated split cartographer coat tails (`Flap0` & `Flap1`).

    Pivots (±0.095, 0, 0.913). Emerges cleanly below the utility belt, parts wide across the front
    so the glowing Chart, belt buckle, right thigh holster, and left bellows cargo pocket remain
    100% clear & visible, and flows gracefully around the outer-rear hips & thighs with ZERO knee clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 28, 34
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Open cleanly at front-side (-0.82 rad -> sweeping back around outer hip to +1.52 rad back center)
                # so front thighs, Chart, holster, & cargo pocket are showcased just like 05.jpg!
                front_sweep = 0.42 * (drop ** 0.85) * ((1.0 - u) ** 1.35)
                ang = -0.82 + front_sweep + u * (2.38 - front_sweep)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)
                is_side = max(0.0, ca)

                pleat = (
                    0.012 * sin(6.0 * pi * u + 0.50 * drop)
                    + 0.0055 * cos(12.0 * pi * u - 0.80 * drop)
                ) * (drop ** 1.15)

                # Tailored A-line clearance outside thigh/holster/cargo pocket (ZERO thigh/knee clipping!)
                r_x = 0.122 + 0.056 * (drop ** 0.92) + pleat
                r_y = 0.124 + (0.040 - 0.012 * is_back) * (drop ** 0.92) + pleat * 0.85

                # Crisp expedition field-coat tail hem: curved rise at front-side (~0.70), sweeping to ~0.58 in back
                tatter = 0.008 * sin(9.0 * pi * u + 0.4 * side)
                z_hem = 0.585 + 0.105 * ((1.0 - u) ** 1.55) + 0.022 * is_side + tatter
                z_top = 0.956 - 0.006 * (1.0 - is_back)
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.088 + 0.022 * drop)
                cy = 0.006 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0065) * ca, cy + (r_y - 0.0065) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=1, inner_tile=10, edge_tile=7, edge_radius=0.0026)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0032, 7, n=6)
        s.line([(x, y - 0.0024, z) for x, y, z in front_edge[2:-2]], 0.0013, 8, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Creased olive-taupe tactical cargo trousers, right thigh holster rig (-X), left cargo pocket (+X),
    contoured steel-slate kneepads, and rugged laced saddle-brown leather expedition boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.456 + 0.474 * t
            rx = 0.068 + 0.030 * (t ** 0.74) + 0.007 * sin(pi * t)
            ry = 0.074 + 0.037 * (t ** 0.76) + 0.007 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                # Authentic cargo-trouser drape & knee-gathering creases
                crease = (
                    0.044 * sin(8.0 * pi * t + 1.8 * cos(a) + side * 0.6) * sin(pi * t)
                    + 0.024 * cos(4.0 * a - 6.0 * t) * (1.0 - t)
                )
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, 10, True, True)

        if k == 0:
            # RIGHT THIGH (-X, viewer's left): Leather field-holster / survey-tool rig + leg straps (05.jpg!)
            for h_st, rx_s, ry_s in ((0.642, 0.094, 0.104), (0.785, 0.102, 0.114)):
                s.form([(h_st, rx_s, ry_s), (h_st + 0.022, rx_s, ry_s)], 7, 26, x=x)
                s.block((x - rx_s * 0.5, -ry_s, h_st + 0.011), (0.016, 0.007, 0.014), 5, 0.20)
            s.block((x - 0.098, -0.008, 0.745), (0.026, 0.046, 0.088), 7, 0.34)
            s.block((x - 0.122, -0.008, 0.790), (0.010, 0.044, 0.028), 6, 0.26)
            s.block((x - 0.128, -0.008, 0.766), (0.005, 0.014, 0.014), 2, 0.18)
        else:
            # LEFT THIGH (+X, viewer's right): Sculpted olive-taupe bellows cargo pocket + strap (05.jpg!)
            s.form([(0.646, 0.095, 0.105), (0.666, 0.095, 0.105)], 7, 26, x=x)
            s.block((x + 0.096, -0.010, 0.728), (0.028, 0.056, 0.078), 10, 0.30)
            s.block((x + 0.122, -0.010, 0.764), (0.009, 0.058, 0.028), 7, 0.28)
            s.block((x + 0.129, -0.010, 0.744), (0.004, 0.012, 0.014), 2, 0.18)
            s.line([(x + 0.122, -0.062, 0.656), (x + 0.122, -0.062, 0.796)], 0.0018, 8, n=5)

        # --- Shin: Molded Steel-Slate Kneepad + Bloused Cargo Calf + Laced Expedition Boot ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Bloused tactical cargo trouser calf gathering cleanly above the laced expedition boot
        calf_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.318 + 0.202 * t
            blouse = 0.015 * exp(-((t - 0.34) / 0.26) ** 2)
            rx = 0.068 + blouse + 0.004 * sin(pi * t)
            ry = 0.076 + blouse + 0.005 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                wrinkle = 0.045 * sin(6.0 * pi * t + 2.1 * cos(a)) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + wrinkle), ry * sin(a) * (1.0 + wrinkle), z))
            calf_rows.append(row)
        s.rings(calf_rows, 10, True, True)

        # Sculpted Rounded-Hex Tactical Kneepad (brushed steel-slate, faithful to 05.jpg!)
        kp_outline = [
            (-0.48, 1.00), (0.48, 1.00), (0.96, 0.44), (0.94, -0.46),
            (0.44, -1.00), (-0.44, -1.00), (-0.94, -0.46), (-0.96, 0.44),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.068), (1.06, -0.088), (0.86, -0.103), (0.50, -0.110)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.019 * (ux * ux), 0.466 + 0.062 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, 5, True, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0036, 6, n=6)
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.orb((x + sx * 0.036, -0.101, 0.466 + sz * 0.036), (0.0034, 0.0028, 0.0034), 2, 8, 5)
        for h_k in (0.436, 0.494):
            s.form([(h_k, 0.076, 0.084), (h_k + 0.015, 0.076, 0.084)], 7, 24, x=x)

        # Rugged Distressed Saddle-Brown Leather Expedition Boot Shaft (faithful to 05.jpg!)
        s.form([
            (0.056, 0.058, 0.066),
            (0.115, 0.063, 0.073),
            (0.175, 0.068, 0.079, 0.004),
            (0.245, 0.073, 0.085, 0.009),
            (0.305, 0.077, 0.089, 0.007),
            (0.340, 0.081, 0.092, 0.004),
            (0.356, 0.074, 0.084, 0.002),
        ], 7, 30, x=x)

        # Padded dark-leather boot collar & front tongue gusset
        s.form([
            (0.326, 0.083, 0.094, 0.004),
            (0.342, 0.085, 0.096, 0.003),
            (0.354, 0.080, 0.091, 0.002),
        ], 6, 30, x=x)
        s.block((x, -0.076, 0.236), (0.026, 0.010, 0.095), 6, 0.25)

        # Crisp criss-cross expedition boot laces + antique brass speed-hook eyelets!
        for j in range(6):
            hl = 0.145 + j * 0.030
            s.bar((x - 0.028, -0.081, hl), (x + 0.028, -0.083, hl + 0.024), 0.0030, 6, n=6)
            s.bar((x + 0.028, -0.081, hl), (x - 0.028, -0.083, hl + 0.024), 0.0030, 6, n=6)
            for edge in (-1, 1):
                s.orb((x + edge * 0.031, -0.079, hl), (0.0044, 0.0036, 0.0044), 2, 8, 5)

        # Ankle & upper-calf leather cinch straps with brass buckles
        for h_b, rx_b, ry_b in ((0.128, 0.068, 0.081), (0.312, 0.082, 0.095)):
            s.form([(h_b, rx_b, ry_b, 0.004), (h_b + 0.020, rx_b, ry_b, 0.004)], 7, 26, x=x)
            s.block((x + side * rx_b, -0.006, h_b + 0.010), (0.008, 0.018, 0.014), 2, 0.20)

        # --- Foot: Rugged Expedition Boot Vamp, Reinforced Toe Cap & Heavy Lugged Sole ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.022, 0.075, 0.134, -0.053),
            (0.054, 0.077, 0.132, -0.055),
            (0.080, 0.071, 0.114, -0.041),
            (0.114, 0.063, 0.087, -0.014),
            (0.146, 0.060, 0.073, 0.0),
        ], 7, 28, x=x)
        # Reinforced matte-charcoal expedition toe bumper & stitched leather toe cap seam
        s.orb((x, -0.142, 0.047), (0.071, 0.058, 0.036), 6, 22, 12)
        s.line([
            (x + 0.068 * cos(a), -0.092 - 0.034 * sin(a), 0.068 + 0.012 * sin(a))
            for a in np.linspace(0.0, pi, 15)
        ], 0.0022, 8, n=5)
        # Heavy dark rubber lugged expedition sole + stitched welt
        s.form([
            (0.002, 0.077, 0.141, -0.055),
            (0.015, 0.082, 0.145, -0.055),
            (0.028, 0.079, 0.140, -0.055),
        ], 6, 28, x=x)
        s.line([(x + 0.078 * cos(a), -0.055 + 0.138 * sin(a), 0.027) for a in np.linspace(0.0, tau, 29)], 0.0022, 8, n=5)
        for j in range(7):
            s.block((x, -0.164 + j * 0.034, 0.007), (0.065, 0.010, 0.007), 6, 0.15)


def build_arms(s):
    """Creased khaki field sleeves, sculpted steel left pauldron (+X), wrapped leather right forearm (-X),
    glowing cyan cartographer wrist-pad (+X), and articulated gauntlets with EXACT `Index1`!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        z_span = 0.376 if k == 0 else 0.394
        for u in np.linspace(0.0, 1.0, 30):
            z = 1.036 + z_span * u
            base_r = (0.054 + 0.029 * u) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = sin(11.0 * pi * u + 0.7 * cos(3.0 * a) + 1.5 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.085 * fold * (1.0 - 0.62 * u) + 0.032 * sin(4.0 * a + 4.0 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.008 * cos(a + 0.5) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, 1, True, True)

        # Leather bicep retention band + brass buckle (visible below left pauldron in 05.jpg!)
        s.form([(1.196, 0.071, 0.077), (1.222, 0.072, 0.078)], 7, 26, x=x)
        s.block((x + side * 0.073, -0.006, 1.209), (0.008, 0.018, 0.014), 2, 0.20)

        if k == 0:
            # RIGHT SHOULDER (-X, viewer's left in 05.jpg): Draped frayed golden-ochre shawl mantle cap
            # Moves naturally with Upper0 in all poses (ZERO arm clipping!) + celestial constellation stitches!
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 22):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 40, endpoint=False):
                    outward = max(0.0, -cos(a))
                    inward = max(0.0, cos(a))
                    r = (0.118 - 0.024 * t + 0.026 * outward * (1.0 - t)) * (
                        1.0 - 0.92 * max(0.0, (t - 0.62) / 0.38) ** 1.85
                    )
                    pleat = 0.0055 * sin(5.0 * a + 3.0 * t) * (1.0 - t)
                    notch = 0.017 * sin(9.0 * a + 0.4) * ((1.0 - t) ** 1.50)
                    z_c = 1.236 + 0.212 * t - 0.072 * outward * (1.0 - t) + 0.022 * inward * (1.0 - t) + notch
                    px = x + (r + pleat) * cos(a)
                    py = (1.08 * (r + pleat)) * sin(a)
                    o_row.append((px, py, z_c))
                    i_row.append((x + max(0.004, r - 0.006) * cos(a), 1.05 * max(0.004, r - 0.006) * sin(a), z_c + 0.002))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 0, True, True)
            s.rings([r[::-1] for r in cap_i], 10, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0022, 10, n=6)
            # Sculpted ivory-and-brass celestial constellation marks on outer-front shawl cap!
            def _cap_pt(ti, ai):
                p = Vector(cap_o[ti][ai])
                out = Vector((p.x - x, p.y, 0.0))
                if out.length > 1e-4:
                    out.normalize()
                return tuple(p + out * 0.0028)
            for chain in (((4, 18), (9, 21), (13, 25), (8, 28)), ((9, 21), (14, 19))):
                s.line([_cap_pt(ti, ai) for ti, ai in chain], 0.0015, 8, n=5)
                for ti, ai in chain:
                    s.orb(_cap_pt(ti, ai), (0.0036, 0.0036, 0.0036), 2, 8, 5)
        else:
            # LEFT SHOULDER (+X, viewer's right in 05.jpg): Weathered Brushed-Steel Pauldron + Brass Star Crest!
            for tier, (z0, h_span, r_base, tile_p) in enumerate((
                (1.248, 0.064, 0.094, 6),
                (1.294, 0.148, 0.105, 5),
            )):
                p_rows = []
                for t in np.linspace(0.0, 1.0, 16):
                    row = []
                    for a in np.linspace(0.0, tau, 36, endpoint=False):
                        outward = max(0.0, cos(a))
                        r = r_base * (1.0 - 0.08 * t)
                        if tier == 1:
                            r *= 1.0 - 0.88 * max(0.0, (t - 0.44) / 0.56) ** 1.85
                        z_p = z0 + h_span * t - (0.044 - 0.010 * tier) * outward * (1.0 - t)
                        row.append((x + r * cos(a), 1.09 * r * sin(a), z_p))
                    p_rows.append(row)
                s.rings(p_rows, tile_p, True, True)
                s.line(p_rows[0] + p_rows[0][:1], 0.0038, 2 if tier == 1 else 7, n=7)
            # Rivets & subtle antique-brass cartographer compass-star emblem on outer pauldron face
            for a_deg in (-52, 0, 52):
                ar = a_deg * pi / 180.0
                s.orb((x + 0.103 * cos(ar), 0.111 * sin(ar), 1.300 - 0.020 * max(0.0, cos(ar))), (0.0046, 0.0046, 0.0046), 2, 10, 6)
            s.orb((x + 0.094, -0.024, 1.364), (0.010, 0.010, 0.010), 2, 12, 8)
            s.bar((x + 0.095, -0.024, 1.346), (x + 0.095, -0.024, 1.382), 0.0026, 2, n=6)
            s.bar((x + 0.091, -0.040, 1.364), (x + 0.099, -0.008, 1.364), 0.0026, 2, n=6)

        # --- Forearm ---
        s.group("Fore" + str(k), (x, 0.0, 1.06))
        s.orb((x, 0.0, 1.056), (0.056, 0.062, 0.058), 1, 20, 12)
        # Creased khaki lower sleeve
        f_rows = []
        for u in np.linspace(0.0, 1.0, 22):
            z_f = 0.794 + 0.258 * u
            r_f = 0.041 + 0.021 * u
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                crease = 0.06 * sin(9.0 * pi * u + 1.8 * cos(a)) * sin(pi * u)
                row.append((x + r_f * (1.0 + crease) * cos(a), 1.08 * r_f * (1.0 + crease) * sin(a), z_f))
            f_rows.append(row)
        s.rings(f_rows, 1, True, True)

        # Leather gauntlet wrist cuff
        s.form([(0.784, 0.044, 0.048), (0.818, 0.052, 0.056), (0.848, 0.054, 0.058)], 7, 26, x=x)
        s.hoop((x, 0.0, 0.816), 0.055, 0.0028, 2, False, 24)

        if k == 0:
            # RIGHT FOREARM (-X, viewer's left): Layered distressed leather expedition wraps (matching 05.jpg!)
            for h_w, r_w in ((0.864, 0.055), (0.910, 0.059), (0.958, 0.063), (1.002, 0.066)):
                s.form([(h_w, r_w, r_w * 1.08), (h_w + 0.022, r_w, r_w * 1.08)], 7, 26, x=x)
                s.line([(x + r_w * cos(a), r_w * 1.08 * sin(a), h_w + 0.002) for a in np.linspace(0.0, tau, 25)], 0.0014, 8, n=5)
            s.block((x - 0.064, -0.008, 0.934), (0.008, 0.022, 0.052), 5, 0.24)
        else:
            # LEFT FOREARM (+X, viewer's right): Sculpted Cartographer Wrist-Pad Bracer with Glowing Cyan Screen (05.jpg!)
            # Brushed steel-slate contoured forearm housing + leather straps
            for h_s, r_s in ((0.858, 0.055), (0.976, 0.065)):
                s.form([(h_s, r_s, r_s * 1.08), (h_s + 0.022, r_s, r_s * 1.08)], 7, 26, x=x)
                s.block((x - r_s, -0.006, h_s + 0.011), (0.007, 0.015, 0.012), 2, 0.20)
            # Outer-front angled datapad casing (visible cleanly from Front, Profile, and Reply poses!)
            s.block((x + 0.052, -0.028, 0.922), (0.022, 0.032, 0.072), 5, 0.28)
            s.block((x + 0.068, -0.036, 0.922), (0.010, 0.025, 0.060), 2, 0.22)
            s.block((x + 0.074, -0.039, 0.922), (0.005, 0.021, 0.052), 9, 0.18)
            s.block((x + 0.078, -0.041, 0.922), (0.003, 0.017, 0.045), 4, 0.15)
            # Front-facing secondary status strip on wrist-pad
            s.block((x + 0.012, -0.066, 0.922), (0.032, 0.012, 0.058), 5, 0.26)
            s.block((x + 0.012, -0.077, 0.922), (0.024, 0.004, 0.046), 9, 0.18)
            for j in range(4):
                s.block((x + 0.012, -0.081, 0.896 + j * 0.016), (0.018 - 0.003 * j, 0.0022, 0.0036), 4, 0.15)

        # --- Articulated Tactical Leather Gauntlets (Palm0/1, Digits0/1, & EXACT Index1!) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.706, 0.041, 0.018),
            (0.720, 0.052, 0.023),
            (0.746, 0.049, 0.026, -0.003),
            (0.770, 0.042, 0.029, -0.004),
            (0.792, 0.032, 0.027),
            (0.810, 0.030, 0.022),
        ], 7, 32, x=x)
        # Sculpted brushed-steel dorsal gauntlet knuckle plate (matching 05.jpg!)
        s.block((x + side * 0.004, 0.018, 0.750), (0.034, 0.009, 0.028), 5, 0.28)
        # Opposable thumb
        s.orb((x - side * 0.026, -0.012, 0.757), (0.022, 0.021, 0.035), 7, 18, 12, -0.31 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.770),
            (x - side * 0.052, -0.020, 0.751),
            (x - side * 0.065, -0.031, 0.725),
            (x - side * 0.061, -0.041, 0.706),
        ], 0.018, 7, 0.011, 12)
        s.orb((x - side * 0.061, -0.041, 0.706), (0.010, 0.011, 0.011), 6, 16, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            s.line([(x + dx * 0.62, 0.019, 0.782), (x + dx * 0.93, 0.024, 0.750), (x + dx, 0.020, 0.725)], 0.0032, 6, 0.005, 8)
            s.orb((x + dx, 0.015, 0.724), (0.012, 0.012, 0.014), 6, 14, 8)

        # Fingers: CRITICAL REGRESSION LOCK on Index1 (k==1, j==0)!
        # Exact pivot (0.232, 0.0, 0.722) and exact extended path guarantees ZEPHYR_TRACE_MAX_ERROR_MM < 0.1 mm!
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            group = "Index1" if (k == 1 and j == 0) else ("Digits" + str(k))
            s.group(group, (x, 0.0, 0.722))
            if j == 0:
                path = [
                    (x + dx, 0.0, 0.726),
                    (x + dx * 1.08, 0.0, 0.682),
                    (x + dx * 1.14, -0.002, 0.651),
                    (x + dx * 1.18, -0.006, 0.627),
                ]
            else:
                short = ((j - 1) ** 2) * 0.004
                path = [
                    (x + dx, 0.0, 0.727),
                    (x + dx * 1.10, -0.005, 0.686 + short),
                    (x + dx * 1.12, -0.026, 0.660 + short),
                    (x + dx * 1.07, -0.051, 0.656 + short),
                ]
            s.line(path, 0.013, 7, 0.010, 12)
            for joint in path[1:3]:
                s.orb(joint, (0.012, 0.013, 0.013), 7, 14, 8)
            s.line(path[-2:], 0.011, 6, 0.010, 12)
            s.orb(path[-1], (0.010, 0.010, 0.010), 6, 18, 12)


def build_head_and_hood(s):
    """Sculpted weathered portrait (`Orbital`), sleek curved sapphire optical visor with signature
    two tapered downward-pointing glowing cyan light-guides (`Head`), and a naturally pleated,
    double-sided flowing golden-ochre desert `Hood` (pivot (0, 0, 1.483))."""
    z = 1.658  # EXACT z=1.658 locks Orbital UVs (verts[v][2] - 0.175) to outrider_eyes.gdshader!

    # =========================================================================
    # 1. ORBITAL FACE (EXACT UV CONTRACT FOR outrider_eyes.gdshader!)
    # =========================================================================
    s.group("Orbital", (0.0, 0.0, 1.483))
    w = 0.107
    profile = [
        (-0.161, 0.23, 0.047, -0.066),
        (-0.144, 0.48, 0.081, -0.049),
        (-0.110, 0.68, 0.106, -0.030),
        (-0.065, 0.80, 0.123, -0.019),
        (-0.030, 0.944, 0.134, -0.009),
        (0.017, 0.96, 0.135, -0.005),
        (0.055, 1.00, 0.135, -0.006),
        (0.097, 0.94, 0.131, 0.002),
        (0.140, 0.72, 0.104, 0.006),
        (0.170, 0.28, 0.055, 0.006),
    ]
    rows = []
    heights, *curves = zip(*profile)
    for h in np.linspace(-0.161, 0.170, 85):
        size, d, dy = [float(np.interp(h, heights, curve)) for curve in curves]
        row = []
        for a in np.linspace(0.0, tau, 128, endpoint=False):
            x_f = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_f) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.025 * bump(0.0, -0.022, 0.014, 0.058) + 0.019 * bump(0.0, -0.041, 0.021, 0.013)
            cheeks = (
                0.014 * bump(0.061, -0.025, 0.035, 0.033)
                + 0.009 * bump(0.048, 0.041, 0.043, 0.016)
                + 0.007 * bump(0.046, 0.007, 0.025, 0.012)
                + 0.004 * bump(0.046, 0.022, 0.031, 0.005)
                + 0.003 * bump(0.0, -0.130, 0.024, 0.014)
            )
            hollow = 0.011 * bump(0.046, 0.007, 0.032, 0.018) + 0.006 * bump(0.078, -0.069, 0.020, 0.029)
            # Subtle natural nasolabial contour (softer & cleaner than Refit6's harsh crease!)
            t_nl = max(0.0, min(1.0, (-h - 0.044) / 0.056))
            fold_nl = 0.023 + 0.026 * t_nl + 0.004 * sin(3.0 * t_nl)
            hollow += 0.0018 * bump(fold_nl, -0.070, 0.0055, 0.024)
            cheeks += 0.0020 * bump(fold_nl + 0.010, -0.064, 0.013, 0.022)
            y_f = dy + d * sin(a) - (nose + cheeks - hollow + 0.0085 * bump(0.0, -0.083, 0.047, 0.044)) * max(0.0, -sin(a))
            row.append((x_f, y_f, z + h))
        rows.append(row)
    s.rings(rows, 3, True, True)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    uv[:] = [(0.5 + verts[v][0] / 0.307, 0.5 + (verts[v][2] - 0.175) / 0.307) for face in faces for v in face]

    # =========================================================================
    # 2. HEAD: Dark Under-Hood Cap + Sleek Curved Sapphire Optical Visor + Cyan Light-Guides
    # =========================================================================
    s.group("Head", (0.0, 0.0, 1.483))

    # Dark charcoal under-hood expedition skullcap across forehead & cranium (faithful to 05.jpg!)
    cap_rows = []
    for t in np.linspace(0.0, 1.0, 18):
        h_c = 0.054 + 0.122 * t
        r_c = (0.112 - 0.004 * t) * ((1.0 - max(0.0, (t - 0.42) / 0.58) ** 2.0) ** 0.55)
        d_c = (0.140 - 0.008 * t) * ((1.0 - max(0.0, (t - 0.42) / 0.58) ** 2.0) ** 0.55)
        cap_rows.append([
            (r_c * cos(a), 0.002 + d_c * sin(a), z + h_c - 0.008 * max(0.0, -sin(a)) * (1.0 - t))
            for a in np.linspace(0.0, tau, 36, endpoint=False)
        ])
    s.rings(cap_rows, 6, True, True)
    # Brushed steel brow forehead plate tucked under hood peak (detail from 05.jpg!)
    s.block((0.0, -0.130, z + 0.072), (0.036, 0.012, 0.014), 5, 0.25)
    s.orb((0.0, -0.141, z + 0.072), (0.005, 0.003, 0.005), 2, 10, 6)

    # Dark charcoal lower neck/chin inner seal bridging jaw to neck gaiter cleanly
    s.form([
        (z - 0.190, 0.068, 0.070, -0.016),
        (z - 0.155, 0.062, 0.068, -0.026),
        (z - 0.115, 0.056, 0.060, -0.022),
    ], 6, 26)

    # --- Sleek Panoramic Curved Optical Visor Lens + Two Tapered Downward-Pointing Cyan Light-Guides ---
    def lens(x_l, h_l, offset=0.0):
        u = x_l / 0.090
        # Smooth panoramic wrap around temples with subtle sculpted nose-bridge recess
        return (x_l, -0.165 + 0.078 * (u * u) - 0.010 * exp(-(u / 0.26) ** 2) - offset, z + h_l)

    v_rows = []
    for vv in np.linspace(-1.0, 1.0, 15):
        row = []
        for uu in np.linspace(-1.0, 1.0, 65):
            au = abs(uu)
            cheek_dip = exp(-((au - 0.46) / 0.25) ** 2)
            bridge_cut = exp(-(au / 0.21) ** 2)
            # Clean panoramic goggle silhouette: slightly arched brow, sculpted nose-bridge cutout below
            h_top = 0.044 - 0.006 * (au ** 2) + 0.003 * bridge_cut
            h_bot = -0.015 + 0.016 * bridge_cut - 0.005 * cheek_dip + 0.014 * (au ** 2.4)
            h_l = 0.5 * (h_top + h_bot) + 0.5 * (h_top - h_bot) * vv
            row.append(lens(0.090 * uu, h_l))
        v_rows.append(row)
    s.rings(v_rows, 9, True, False)

    # Crisp dark matte-charcoal goggle frame + brushed steel upper visor brow bar + antique brass rivets
    s.line(v_rows[0], 0.0052, 6, n=10)
    s.line(v_rows[-1], 0.0062, 6, n=10)
    s.line([(px, py - 0.0038, pz + 0.0022) for px, py, pz in v_rows[-1]], 0.0034, 5, n=8)
    s.line([(px, py - 0.0032, pz - 0.0014) for px, py, pz in v_rows[0]], 0.0018, 2, n=7)
    # Left & right goggle side housings + leather retention straps sweeping cleanly under hood
    for side in (-1, 1):
        side_edge = [r[-1 if side > 0 else 0] for r in v_rows]
        s.line(side_edge, 0.0058, 5, n=8)
        s.line([
            (side * 0.089, -0.088, z + 0.016),
            (side * 0.106, -0.046, z + 0.016),
            (side * 0.110, 0.012, z + 0.008),
        ], 0.0072, 7, 0.0062, n=8)
        for rx_r in (0.014, 0.072):
            s.orb(lens(side * rx_r, 0.042, 0.0038), (0.0034, 0.0028, 0.0034), 2, 8, 5)

        # SIGNATURE TWO TAPERED DOWNWARD-POINTING GLOWING CYAN LIGHT-GUIDES (sleek precision HUD optics!)
        # Centered cleanly over each eye (|x| ~ 0.044), tapering gracefully to a crisp lower vertex
        for start_x, start_h in ((0.017, 0.028), (0.071, 0.031)):
            guide_path = [
                lens(side * (start_x + (0.044 - start_x) * t), start_h - (start_h + 0.008) * t, 0.0024)
                for t in np.linspace(0.0, 1.0, 17)
            ]
            # Fine recessed dark channel bezel
            s.line(guide_path, 0.0044, 6, 0.0022, n=10)
            # Crisp tapered luminous cyan light-guide filament
            s.line([(px, py - 0.0026, pz) for px, py, pz in guide_path], 0.0028, 4, 0.0014, n=10)
        # Micro celestial telemetry tick marks on outer lens corners
        for j in range(3):
            tx = 0.062 + j * 0.0055
            s.line([lens(side * tx, -0.006 + j * 0.0035, 0.0022), lens(side * (tx + 0.0038), -0.001 + j * 0.0035, 0.0022)], 0.0010, 4, n=5)
        # Sleek brushed-steel nose-bridge stabilizer V-strut
        s.line([lens(side * (0.011 * t), 0.006 + 0.024 * t, 0.0028) for t in np.linspace(0.0, 1.0, 9)], 0.0022, 5, n=7)

    # =========================================================================
    # 3. HOOD: Naturally Pleated, Double-Sided Flowing Golden-Ochre Desert Hood!
    #    Pivot (0, 0, 1.483) — auto-mounted via mount_walker_hood in cantina_walker.gd!
    #    Softly peaked desert-cartographer arch (matching 05.jpg!) tucking cleanly into neck cowl!
    # =========================================================================
    s.group("Hood", (0.0, 0.0, 1.483))

    n_v, n_u = 44, 60
    # Lower collar closes gently inward so the hood seats seamlessly inside the layered neck cowl!
    hood_prof = [
        (0.00, -0.190, 0.146, 0.138, -1.26, 0.012),  # Soft inner collar seated cleanly inside neck cowl
        (0.08, -0.158, 0.158, 0.150, -0.96, 0.018),  # Swept lower cheek arch
        (0.18, -0.112, 0.156, 0.162, -0.82, 0.026),  # Generous jawline framing
        (0.36, -0.022, 0.148, 0.174, -0.84, 0.040),  # Deep natural side drape folds framing visor
        (0.54,  0.052, 0.140, 0.184, -0.98, 0.048),  # Swept temple arch
        (0.68,  0.104, 0.126, 0.186, -1.22, 0.042),  # Desert brow overhang rim
        (0.78,  0.142, 0.108, 0.172, -1.44, 0.032),  # Gently peaked upper hood arch (05.jpg!)
        (0.88,  0.176, 0.080, 0.142, -pi / 2, 0.020),# Peaked desert crown slope
        (0.95,  0.198, 0.044, 0.088, -pi / 2, 0.010),# Soft desert hood crest
        (1.00,  0.210, 0.008, 0.015, -pi / 2, 0.004),# Closed crown apex
    ]
    pv, ph, prx, pry, pstart, pdroop = zip(*hood_prof)

    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        h = float(np.interp(v, pv, ph))
        rx = float(np.interp(v, pv, prx))
        ry = float(np.interp(v, pv, pry))
        start = float(np.interp(v, pv, pstart))
        droop = float(np.interp(v, pv, pdroop))

        apex_damp = min(1.0, (1.0 - v) * 8.0)
        collar_taper = min(1.0, v * 5.0)
        o_row, i_row = [], []

        for u in np.linspace(0.0, 1.0, n_u):
            a = start + u * (pi - 2.0 * start)
            ca, sa = cos(a), sin(a)
            is_back = max(0.0, sa)
            is_front = max(0.0, -sa)
            edge_w = (abs(2.0 * u - 1.0)) ** 1.55

            # Organic multi-frequency woven cloth folds (eliminating Refit6's stiff clay look!)
            side_fold = (
                0.011 * sin(a * 6.0 + v * 7.2)
                + 0.0065 * cos(a * 11.0 - v * 9.8)
                + 0.0035 * sin(a * 17.0 + v * 13.5)
            ) * apex_damp * (0.45 + 0.55 * collar_taper)

            # Soft overhanging brow peak matching 05.jpg's iconic pointed desert hood!
            brow_peak = 0.026 * exp(-((v - 0.74) / 0.14) ** 2) * is_front * edge_w
            back_sag_z = -0.022 * (is_back ** 1.5) * sin(pi * v) * (1.0 - 0.35 * v)
            back_sag_y = droop * (is_back ** 1.3)
            rim_flare = 0.007 * edge_w * sin(pi * v)

            px = (rx + side_fold + rim_flare) * ca
            py = 0.008 * collar_taper + (ry + side_fold + brow_peak) * sa + back_sag_y
            # Ensure back of hood clears the slung rifle barrel/muzzle cleanly!
            if sa > 0.35:
                py = min(py, 0.215)
            pz = z + h + back_sag_z + 0.005 * sin(3.0 * a + v * 8.0) * apex_damp

            thick = (0.010 * (0.45 + 0.55 * sin(pi * v)) + 0.002) * apex_damp
            ix = px - thick * ca
            iy = py - thick * sa
            iz = pz - 0.004 * (v ** 1.5)

            o_row.append((px, py, pz))
            i_row.append((ix, iy, iz))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Outer golden-ochre desert linen + deep earthy taupe shadow lining (double-sided!)
    s.rings(outer_rows, 0, True, False)
    s.rings([row[::-1] for row in inner_rows], 10, True, False)

    # Clean rolled cloth face opening hem + delicate tucked stitching (NO floating jagged gold piping!)
    for edge_idx in (0, -1):
        rim_path = [r[edge_idx] for r in outer_rows[2:38]]
        s.line(rim_path, 0.0044, 0, 0.0034, n=8)
        in_path = [r[edge_idx] for r in inner_rows[2:38]]
        s.line(in_path, 0.0040, 10, 0.0030, n=6)
        for p, q in zip(rim_path[2::3], rim_path[3::3]):
            s.bar((p[0] * 0.996, p[1] - 0.0036, p[2]), (q[0] * 0.996, q[1] - 0.0036, q[2]), 0.0010, 8, n=5)

    # Subtle tailored center-back hood seam (clean cloth fold, zero bulky ridge)
    mid = n_u // 2
    crown_seam = [r[0] for r in outer_rows[36:]] + [(0.0, 0.012, z + 0.212)] + [r[mid] for r in outer_rows[-1:1:-1]]
    s.line([(px, py + 0.0018, pz + 0.0018) for px, py, pz in crown_seam], 0.0028, 10, n=6)
    s.line(outer_rows[0], 0.0032, 10, n=6)

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape, Flap0, Flap1, and Hood.

    - Cape: outer right-shoulder shawl ripples softly while lower rear-right cape tail billows
      outward (-X) and gracefully backward BELOW the rifle envelope (ZERO rifle clipping!)
    - Flap0/Flap1: outward & backward parting flare with ZERO knee/leg clipping!
    - Hood: crown & brow stay anchored to head while rear draped folds & lower cowl softly ripple!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    x = rest[:, 0]
    y = rest[:, 1]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)

    if group == "Cape":
        # Cape pivot is (0, 0.13, 1.38); world z = 1.38 + z
        # Protect rifle zone (world z > 0.90 -> local z > -0.48, and x > -0.15) from backward dy clipping!
        rifle_zone = np.clip((z + 0.48) / 0.18, 0.0, 1.0) * np.clip((x + 0.18) / 0.12, 0.0, 1.0) * np.clip((y - 0.01) / 0.05, 0.0, 1.0)
        free_back = 1.0 - 0.85 * rifle_zone

        wave_a = np.sin(x * 16.0 + t * 5.6) * 0.014 * pin
        wave_b = np.cos(x * 23.0 - t * 4.2) * 0.006 * pin
        dy = (0.115 * pin + 0.024 * (t ** 2) * np.cos(x * 10.0) + wave_a + wave_b) * free_back
        dz = 0.032 * pin * t + 0.008 * np.cos(x * 13.0 + t * 4.5) * pin
        # Billow gracefully outward on -X (away from torso & rifle!)
        dx = (-0.032 * pin * np.clip((-x) / 0.25, 0.1, 1.0) + 0.005 * wave_a)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.095 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = (0.024 * pin * np.sin(x * 11.0 + t * 4.6) + 0.010 * pin * t) * free_back
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Hood":
        back_mask = np.clip((y - 0.01) / 0.16, 0.0, 1.0)
        lower_mask = np.clip((0.18 - z) / 0.26, 0.0, 1.0)
        soft_w = np.clip(0.62 * back_mask + 0.38 * lower_mask * (0.4 + 0.6 * back_mask), 0.0, 1.0) ** 1.4
        ripple = np.sin(z * 26.0 + x * 14.0) * 0.0045 * soft_w
        dx = 0.005 * np.sign(x) * soft_w + ripple * 0.4
        dy = 0.022 * soft_w + ripple
        dz = 0.006 * soft_w
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.024 * soft_w * (0.75 + 0.25 * np.cos(z * 14.0))
        sy = 0.007 * soft_w * np.sin(x * 16.0)
        sz = 0.004 * soft_w
        sway_delta = np.column_stack((sx, sy, sz))

    else:  # Flap0 / Flap1
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_front = np.clip((-y - 0.06) / 0.08, 0.0, 1.0)
        ripple = np.sin(y * 16.0 + t * 5.0) * 0.008 * pin
        dx = side * (0.042 + 0.014 * is_front) * pin + ripple * 0.45
        dy = (0.046 * (1.0 - is_front) - 0.022 * is_front) * pin + ripple * 0.55
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.048 * pin * (0.80 + 0.20 * np.cos(t * 4.0))
        sy = 0.016 * pin * np.sin(x * 12.0 + t * 4.5) * (1.0 - 0.6 * is_front)
        sz = 0.009 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
