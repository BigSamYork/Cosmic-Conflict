"""Kaelen Vash (#01 — The Sand-Star Drifter).

Team 1 — Atelier Solaris frontier-realism overhaul:
- Naturally draped, multi-fold double-sided desert nomad Hood (pivot (0, 0, 1.483), auto-mounted
  via mount_walker_hood) + layered multi-fold wrapped desert neck-scarf / shemagh
- Sculpted dark gunmetal & oxidized bronze sand-respirator mask with glowing turquoise storm-goggles
  recessed inside a deep shadowed cowl cavity
- Sun-bleached weathered double-sided flowing nomad Cape / shoulder cloak (pivot (0, 0.13, 1.38))
  with smart backpack-clearing architecture & custom Flow/Sway cloth morph targets
- Deeply pleated, distressed-hem flowing split Flap0/Flap1 desert tunic coat panels + tattered
  cream-linen front tabard with custom Flow/Sway cloth keys (zero stride/knee clipping)
- Rich layered frontier expedition backpack: stitched canvas rucksack, horizontal rolled canvas
  tarp/bedroll with spiral ends, coiled hemp rope, weathered steel/bronze water canteen, brass
  barometer/compass gauge, and angled transceiver radio antenna
- Asymmetric right frayed sand-linen shoulder shawl + left weathered russet leather mantle,
  crossed saddle-leather X-bandolier with chest canisters & steel clasp, heavy utility belt with
  hip leather satchels + iconic weathered olive-sage canvas field-chart pouch
- Bloused sand-linen sleeves, overlapping diagonal linen forearm wraps + bronze wrist compass,
  articulated armored nomad leather gloves, dark bloused trousers, wrapped fabric shin gaiters
  with outer knot ties, and rugged treaded desert boots
- Paired with 2048x1536 photorealistic PBR textures (v01_albedo.png, v01_normal.png, v01_orm.png)
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

PALETTE = "9b886c b9a88c 9e7949 745e49 36d8ef"
FINISH = ["4e565e", "39302a", "68452e", "bda98a", "1c4f5c"]
TILE_OVERRIDES = {10: "674034", 11: "6f7b5d"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "canvas",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "leather",
    11: "canvas",
}


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=10, edge_tile=None, edge_radius=0.0024):
    """Build a double-sided cloth sheet with genuine physical thickness and optional weathered hem."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a crisp flat beveled leather strap along a 3D path."""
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
            s.line([r[idx] for r in rows], 0.0013, stitch_tile, n=5)


def build(s):
    build_torso_and_pack(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_hood(s)


def build_torso_and_pack(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic desert-drifter under-pelvis & dark trouser waist seal
    s.form([
        (0.775, 0.140, 0.112),
        (0.840, 0.156, 0.122),
        (0.918, 0.158, 0.125),
        (0.978, 0.152, 0.121),
    ], 6, 32)

    # 2. Inner sun-washed cream linen desert tunic with realistic athletic V-taper
    s.form([
        (0.955, 0.156, 0.126),
        (1.022, 0.148, 0.122),
        (1.100, 0.154, 0.128),
        (1.190, 0.174, 0.142),
        (1.275, 0.190, 0.147),
        (1.348, 0.196, 0.136),
        (1.402, 0.176, 0.112),
        (1.452, 0.104, 0.092),
    ], 1, 44)

    # Dark balaclava / neck gaiter liner beneath shemagh
    s.form([
        (1.425, 0.094, 0.090),
        (1.495, 0.082, 0.084),
        (1.568, 0.070, 0.074),
    ], 6, 28)

    # Sculpted diagonal cross-wrap linen tunic fold across front sternum (matches 01.jpg V-wrap)
    wrap_rows = []
    for t in np.linspace(0.0, 1.0, 12):
        row = []
        for u in np.linspace(0.0, 1.0, 16):
            # Sweeps from upper-right chest (-X) diagonally across to lower-left waist (+X)
            px = (-0.115 + 0.175 * u) * (1.0 - 0.18 * t) + 0.045 * t
            z_w = 1.005 + 0.310 * u + 0.055 * t * (1.0 - 0.35 * u)
            py = -0.148 - 0.008 * sin(pi * u) + 0.032 * ((px / 0.17) ** 2) - 0.005 * sin(pi * t)
            row.append((px, py, z_w))
        wrap_rows.append(row)
    s.rings(wrap_rows, 1, True, False)
    s.line(wrap_rows[0], 0.0038, 0, n=6)
    s.line(wrap_rows[-1], 0.0035, 8, n=6)

    # Outer weathered dusty-umber quilted desert vest flanks framing the cream inner tunic (01.jpg!)
    for side in (-1, 1):
        v_rows = []
        for v in np.linspace(0.0, 1.0, 18):
            z_v = 0.992 + 0.375 * v
            rx = 0.156 + 0.044 * sin(pi * (v * 0.72 + 0.08))
            ry = 0.130 + 0.022 * sin(pi * (v * 0.75 + 0.10))
            row = []
            # Wraps from front-chest flank around ribcage to back (leaves center V open!)
            a_start = -1.10 + 0.18 * v
            a_end = 1.48
            for u in np.linspace(0.0, 1.0, 22):
                a = a_start + u * (a_end - a_start)
                quilt = 0.0028 * sin(6.0 * pi * v + 2.0 * u) * sin(pi * u)
                px = side * (rx + quilt) * cos(a)
                py = (ry + quilt) * sin(a)
                row.append((px, py, z_v))
            v_rows.append(row if side > 0 else row[::-1])
        s.rings(v_rows, 3, True, False)
        front_trim = [r[0 if side > 0 else -1] for r in v_rows]
        s.line(front_trim, 0.0042, 7, n=6)

    # 3. Crossed X-bandolier straps in cracked sun-baked saddle leather + harness over shoulders
    for side in (-1, 1):
        front_x = [
            (-side * 0.140, -0.092, 0.998),
            (-side * 0.072, -0.142, 1.108),
            (0.0, -0.160 - 0.004 * side, 1.210),
            (side * 0.082, -0.152, 1.318),
            (side * 0.136, -0.108, 1.396),
            (side * 0.144, 0.028, 1.424),
            (side * 0.120, 0.155, 1.368),
            (side * 0.124, 0.168, 1.078),
        ]
        _strap_ribbon(s, front_x, 0.019, 0.0072, 7, stitch_tile=8)

    # Secondary vertical left backpack shoulder harness strap visible in 01.jpg (+X)
    left_harness = [
        (0.148, -0.102, 1.005),
        (0.152, -0.118, 1.180),
        (0.154, -0.106, 1.335),
        (0.152, -0.055, 1.402),
        (0.142, 0.085, 1.415),
    ]
    _strap_ribbon(s, left_harness, 0.016, 0.0065, 7, stitch_tile=8)
    s.block((0.152, -0.116, 1.275), (0.018, 0.008, 0.016), 2, 0.24)

    # Upper Right Chest (-X): Twin small leather/steel sample canisters tucked below cowl (01.jpg!)
    for idx, (cx, cy, cz) in enumerate(((-0.112, -0.148, 1.305), (-0.084, -0.158, 1.298))):
        s.bar((cx, cy, cz - 0.032), (cx, cy, cz + 0.022), 0.013, 5, n=16)
        s.bar((cx, cy, cz + 0.022), (cx, cy, cz + 0.030), 0.011, 2, n=16)
        s.hoop((cx, cy, cz - 0.006), 0.0145, 0.0032, 7, False, 16)
    s.block((-0.098, -0.146, 1.302), (0.034, 0.014, 0.022), 7, 0.28)

    # Upper Left Chest (+X): Worn brushed-steel rectangular compass/data-tag clasp on strap (01.jpg!)
    s.block((0.068, -0.162, 1.298), (0.032, 0.010, 0.018), 5, 0.22)
    s.block((0.068, -0.171, 1.298), (0.022, 0.004, 0.011), 6, 0.18)
    s.orb((0.056, -0.173, 1.298), (0.0055, 0.0035, 0.0055), 2, 10, 6)
    s.orb((0.079, -0.173, 1.298), (0.0038, 0.0030, 0.0038), 4, 10, 6)

    # 4. Multi-Fold Draped Desert Neck-Scarf / Shemagh (replaces Refit5's stiff collar!)
    _build_desert_shemagh(s)

    # 5. Multi-Layered Heavy Cracked-Leather Utility Belt & Hip Satchels
    s.form([
        (0.950, 0.168, 0.135),
        (0.964, 0.174, 0.140),
        (1.012, 0.172, 0.138),
        (1.028, 0.165, 0.132),
    ], 6, 36)
    s.form([
        (0.958, 0.178, 0.143),
        (1.006, 0.177, 0.142),
    ], 7, 36)
    for h_st in (0.963, 1.001):
        s.hoop((0.0, 0.0, h_st), 0.160, 0.0020, 8, False, 32)
    # Brushed steel center rectangular buckle + keeper clip (01.jpg!)
    s.block((0.0, -0.149, 0.982), (0.036, 0.014, 0.026), 5, 0.18)
    s.block((0.0, -0.162, 0.982), (0.024, 0.004, 0.016), 6, 0.15)
    s.block((-0.006, -0.166, 0.982), (0.004, 0.003, 0.020), 5, 0.14)
    # Secondary metal buckle keeper on left-front belt (+X)
    s.block((0.068, -0.142, 0.982), (0.018, 0.010, 0.025), 5, 0.20)
    s.block((0.068, -0.151, 0.982), (0.010, 0.003, 0.015), 2, 0.18)
    for side in (-1, 1):
        for k in range(2):
            s.orb((side * (0.046 + 0.052 * k), -0.146 + 0.012 * k, 0.982), (0.0042, 0.0040, 0.0042), 2, 8, 5)

    # Angled secondary lower hip leather strap (exact detail from 01.jpg)
    hip_strap = []
    for u in np.linspace(0.0, 1.0, 26):
        ang = -pi * 0.88 + u * pi * 1.24
        z_s = 0.935 + 0.040 * sin(ang * 0.80 + 0.45)
        hip_strap.append((0.182 * cos(ang), 0.148 * sin(ang), z_s))
    _strap_ribbon(s, hip_strap, 0.013, 0.0058, 7)

    # Right Hip (-X): Rugged stitched brown leather box field satchel (cleared outside thigh!)
    s.block((-0.172, -0.094, 0.898), (0.040, 0.036, 0.062), 7, 0.30)
    s.block((-0.175, -0.128, 0.928), (0.042, 0.010, 0.030), 7, 0.28)
    s.block((-0.175, -0.138, 0.908), (0.009, 0.005, 0.012), 2, 0.22)
    s.line([(-0.208, -0.132, 0.902), (-0.175, -0.138, 0.895), (-0.142, -0.132, 0.902)], 0.0020, 8, n=5)
    # Leather belt hanger loop
    s.block((-0.172, -0.096, 0.968), (0.014, 0.014, 0.022), 7, 0.22)

    # Left Hip (+X): Matching brown leather box satchel
    s.block((0.170, -0.096, 0.904), (0.042, 0.036, 0.060), 7, 0.30)
    s.block((0.172, -0.130, 0.932), (0.044, 0.010, 0.028), 7, 0.28)
    s.block((0.172, -0.140, 0.912), (0.009, 0.005, 0.012), 2, 0.22)
    s.block((0.170, -0.098, 0.972), (0.014, 0.014, 0.022), 7, 0.22)

    # Signature Weathered Olive-Sage Canvas Field-Chart / Star-Well Map Case (left front thigh, 01.jpg!)
    # Sculpted tilted flat canvas folio pouch hanging cleanly forward/outward of left thigh
    map_rows = []
    for t in np.linspace(0.0, 1.0, 8):
        z_m = 0.778 + 0.138 * t
        # Tilts gently outward (+X) and hangs clear in front of Thigh1
        cx_m = 0.122 - 0.016 * t
        cy_m = -0.158 + 0.008 * t
        # Flat rounded rectangular cross-section rotated ~22 deg outward
        ang_m = 0.38
        ca_m, sa_m = cos(ang_m), sin(ang_m)
        hw = 0.048 * (0.94 + 0.06 * sin(pi * t))
        ht = 0.015 * (0.85 + 0.15 * sin(pi * t))
        row = []
        for a in np.linspace(0.0, tau, 16, endpoint=False):
            lx = hw * cos(a)
            ly = ht * sin(a)
            row.append((cx_m + lx * ca_m - ly * sa_m, cy_m + lx * sa_m + ly * ca_m, z_m))
        map_rows.append(row)
    s.rings(map_rows, 11, True, True)
    # Angled leather tie-strap & bronze clasp across olive-sage map pouch
    s.line([(0.072, -0.172, 0.892), (0.122, -0.168, 0.862), (0.164, -0.146, 0.895)], 0.0055, 7, n=7)
    s.orb((0.122, -0.171, 0.860), (0.0065, 0.0045, 0.0065), 2, 10, 6)
    s.line([(0.095, -0.162, 0.916), (0.105, -0.148, 0.968)], 0.007, 7, n=6)

    # 6. Rich Layered Frontier Expedition Backpack (Bedroll + Rucksack + Rope + Canteen + Compass + Antenna)
    _build_expedition_backpack(s)


def _build_desert_shemagh(s):
    """Multi-fold naturally draped sun-bleached desert neck-scarf / shemagh with asymmetric right shawl."""
    # 3 overlapping soft cloth-wrap folds framing throat & collarbones (zero rigid tube look)
    for j in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 14):
            ring = []
            for a in np.linspace(0.0, tau, 68, endpoint=False):
                front_drop = max(0.0, -sin(a)) ** 1.30
                back_lift = max(0.0, sin(a)) ** 1.25
                bulge = sin(pi * t) ** 0.82
                r_x = 0.168 - 0.018 * j + 0.016 * bulge + 0.006 * sin(4.0 * a + 1.1 * j)
                r_y = 0.156 - 0.015 * j + 0.015 * bulge + 0.006 * cos(3.0 * a - 0.8 * j)
                # Deeper V-drape down the front chest echoing the iconic folded shemagh in 01.jpg
                h = (
                    1.366 + 0.030 * j + 0.056 * t
                    - 0.052 * front_drop * (1.0 - 0.28 * j)
                    + 0.012 * back_lift
                    + 0.006 * sin(5.0 * a + 0.9 * j) * bulge
                )
                ring.append((r_x * cos(a), r_y * sin(a) - 0.012 * front_drop, h))
            rows.append(ring)
        s.rings(rows, 0, True, True)

    # Asymmetric draped sand-linen shawl sweeping low over right shoulder (-X) with ragged edge (01.jpg!)
    outer_rows, inner_rows = [], []
    n_v, n_u = 26, 76
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            right_bias = 0.5 - 0.5 * ca  # 1 at -X (right shoulder), 0 at +X (left russet mantle)
            front_bias = max(0.0, -sa)
            back_bias = max(0.0, sa)

            ragged = (
                0.015 * sin(8.0 * a + 0.4)
                + 0.009 * cos(17.0 * a - 0.6)
                + 0.005 * sin(25.0 * a)
            ) * ((1.0 - v) ** 1.50)

            hem_z = (
                1.388
                - 0.140 * (right_bias ** 1.35) * (0.45 + 0.55 * front_bias)
                - 0.055 * (right_bias ** 1.2) * back_bias
                - 0.045 * front_bias * (1.0 - right_bias)
                + ragged
            )
            top_z = 1.464 - 0.014 * front_bias + 0.014 * back_bias
            z = hem_z + (top_z - hem_z) * v

            pleat = (
                0.008 * sin(3.0 * pi * v + 2.0 * ca + 1.0 * sa) * sin(pi * v)
                + 0.0045 * cos(7.0 * a + 3.8 * v) * (1.0 - 0.5 * v)
            )
            wx = 0.210 - 0.082 * v + 0.024 * (right_bias ** 1.25) * (1.0 - 0.35 * v) + pleat
            wy = 0.180 - 0.058 * v + 0.016 * front_bias * (1.0 - v) + 0.006 * back_bias * (1.0 - v) + pleat

            px = wx * ca
            py = wy * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.962, py * 0.962, z + 0.004 * (1.0 - v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)
    s.rings(outer_rows, 0, True, True)
    s.rings([row[::-1] for row in inner_rows], 10, True, True)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0024, 8, n=6)


def _build_expedition_backpack(s):
    """Rich layered frontier desert expedition pack mounted cleanly on Chest back."""
    # Main structured weathered canvas rucksack body (soft contoured pillow shape, zero blocky cube!)
    p_rows = []
    for t in np.linspace(0.0, 1.0, 18):
        z_p = 1.055 + 0.335 * t
        env = 0.86 + 0.14 * sin(pi * (t ** 0.85))
        hw = 0.132 * env * (1.0 - 0.08 * t)
        hd = 0.056 * env * (1.0 + 0.10 * (1.0 - t))
        cy = 0.202 + 0.008 * sin(pi * t)
        row = []
        for a in np.linspace(0.0, tau, 28, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Rounded superellipse cross-section for authentic stuffed canvas rucksack
            sx = np.sign(ca) * (abs(ca) ** 0.62)
            sy = np.sign(sa) * (abs(sa) ** 0.68)
            sag = 0.004 * sin(4.0 * pi * t + 2.0 * ca) * sin(pi * t)
            row.append(((hw + sag) * sx, cy + (hd + sag) * sy, z_p))
        p_rows.append(row)
    s.rings(p_rows, 3, True, True)

    # Reinforced cracked saddle-leather pack base boot & top storm-flap hood
    s.block((0.0, 0.206, 1.072), (0.128, 0.058, 0.030), 7, 0.32)
    s.block((0.0, 0.214, 1.352), (0.134, 0.062, 0.044), 3, 0.34)
    s.block((0.0, 0.258, 1.318), (0.126, 0.014, 0.022), 7, 0.30)

    # Twin vertical leather cinch straps with oxidized bronze buckles down back of rucksack
    for side in (-1, 1):
        sx = side * 0.072
        s.block((sx, 0.258, 1.215), (0.015, 0.010, 0.145), 7, 0.22)
        for hz in (1.148, 1.298):
            s.block((sx, 0.268, hz), (0.019, 0.007, 0.016), 2, 0.22)
            s.block((sx, 0.273, hz), (0.011, 0.003, 0.009), 5, 0.18)

    # Lower rear field pocket + brass barometer / star-well compass housing
    s.block((0.0, 0.264, 1.158), (0.088, 0.024, 0.056), 11, 0.30)
    s.block((0.0, 0.284, 1.178), (0.090, 0.008, 0.022), 7, 0.26)
    # Recessed oxidized-bronze expedition compass/barometer dial mounted on pack back
    s.bar((0.0, 0.255, 1.248), (0.0, 0.278, 1.248), 0.026, 2, n=22)
    s.hoop((0.0, 0.279, 1.248), 0.023, 0.0042, 5, True, 22)
    s.orb((0.0, 0.277, 1.248), (0.020, 0.007, 0.020), 9, 16, 8)
    s.orb((0.0, 0.283, 1.254), (0.0045, 0.0030, 0.0045), 4, 10, 6)

    # HORIZONTAL ROLLED CANVAS TARP / BEDROLL strapped across top of pack (iconic in 01.jpg!)
    # Peeks out visibly behind BOTH shoulders from Front & 3/4 views!
    br_y, br_z = 0.214, 1.434
    br_rows = []
    for u in np.linspace(-1.0, 1.0, 22):
        bx = 0.198 * u
        # Slight organic cloth pinch at the two leather binding straps (|u| ≈ 0.56)
        pinch = 1.0 - 0.10 * exp(-((abs(u) - 0.56) / 0.11) ** 2)
        end_taper = 1.0 - 0.06 * (u ** 4)
        rad = 0.048 * pinch * end_taper
        row = []
        for a in np.linspace(0.0, tau, 26, endpoint=False):
            wrinkle = 0.0022 * sin(5.0 * a + 6.0 * u)
            row.append((bx, br_y + (rad + wrinkle) * cos(a), br_z + (rad + wrinkle) * sin(a)))
        br_rows.append(row)
    s.rings(br_rows, 0, True, True)
    # Sculpted rolled-spiral canvas end-caps on BOTH sides of bedroll (exact detail from 01.jpg!)
    for side in (-1, 1):
        ex = side * 0.200
        for r_sp, tile_sp, dx_sp in ((0.040, 1, 0.001), (0.030, 6, 0.003), (0.020, 0, 0.005), (0.010, 6, 0.007)):
            s.line(
                [(ex + side * dx_sp, br_y + r_sp * cos(a), br_z + r_sp * sin(a)) for a in np.linspace(0.0, tau, 25)],
                0.0034, tile_sp, n=6,
            )
    # Twin leather bedroll cinch straps + bronze buckles
    for side in (-1, 1):
        sx = side * 0.112
        s.line(
            [(sx, br_y + 0.048 * cos(a), br_z + 0.048 * sin(a)) for a in np.linspace(0.0, tau, 25)],
            0.0085, 7, n=8,
        )
        s.block((sx, br_y + 0.052, br_z + 0.006), (0.016, 0.008, 0.018), 2, 0.22)

    # COILED EXPEDITION HEMP ROPE lashed to right side of backpack (-X flank)
    rc_x, rc_y, rc_z = -0.144, 0.214, 1.242
    for coil in range(4):
        rx_c = rc_x - 0.011 * coil
        r_loop = 0.048 - 0.002 * abs(coil - 1.5)
        s.line(
            [(rx_c + 0.003 * sin(3.0 * a), rc_y + r_loop * 0.85 * cos(a), rc_z + r_loop * 1.18 * sin(a))
             for a in np.linspace(0.0, tau, 29)],
            0.0078, 8, n=7,
        )
    # Leather lashing strap securing the rope coil
    s.block((rc_x - 0.018, rc_y, rc_z + 0.046), (0.036, 0.016, 0.012), 7, 0.24)
    s.orb((rc_x - 0.034, rc_y, rc_z + 0.046), (0.005, 0.005, 0.005), 2, 8, 5)

    # WEATHERED STEEL & OXIDIZED BRONZE WATER CANTEEN hooked to left side of pack (+X flank)
    ct_x, ct_y, ct_z = 0.148, 0.218, 1.168
    s.orb((ct_x, ct_y, ct_z), (0.030, 0.044, 0.052), 5, 22, 12)
    # Leather canteen sling band
    s.form([(ct_z - 0.014, 0.033, 0.047), (ct_z + 0.014, 0.033, 0.047)], 7, 22, x=ct_x, y=ct_y)
    # Threaded oxidized bronze canteen neck & cap + keeper chain
    s.bar((ct_x, ct_y, ct_z + 0.048), (ct_x, ct_y, ct_z + 0.068), 0.012, 2, n=16)
    s.bar((ct_x, ct_y, ct_z + 0.066), (ct_x, ct_y, ct_z + 0.078), 0.015, 2, n=16)
    s.line([(ct_x, ct_y, ct_z + 0.072), (ct_x - 0.016, ct_y + 0.022, ct_z + 0.092), (0.125, 0.235, 1.270)], 0.0032, 7, n=6)

    # ANGLED TRANSCEIVER RADIO ANTENNA rising behind left shoulder (+X, iconic silhouette in 01.jpg!)
    ant_base = (0.156, 0.218, 1.448)
    ant_mid = (0.180, 0.222, 1.565)
    ant_tip = (0.204, 0.226, 1.682)
    s.bar((0.150, 0.216, 1.415), ant_base, 0.013, 5, n=14)
    s.hoop(ant_base, 0.0135, 0.0035, 2, False, 14)
    s.line([ant_base, ant_mid, ant_tip], 0.0068, 5, end=0.0030, n=10)
    s.orb(ant_tip, (0.0072, 0.0072, 0.0072), 2, 10, 6)


def build_cape(s):
    """Sun-bleached weathered double-sided flowing nomad Cape / shoulder cloak.

    Pivot (0, 0.13, 1.38) matches Godot Chest accessory attachment.
    Upper back tucks cleanly UNDER the expedition backpack (so the full pack + bedroll + rope
    + canteen remain 100% unobstructed from Back/Profile views!), while the outer shoulder wings
    frame the flanks and the full cloak cascades out from beneath the pack in deep sun-bleached
    windswept desert pleats with a distressed, frayed nomad hem!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 54
    outer_rows = []
    inner_rows = []
    vs = np.linspace(0.0, 1.0, n_v)   # 0 = hem, 1 = shoulder attachment
    us = np.linspace(0.0, 1.0, n_u)   # 0 = -X (right side), 1 = +X (left side)

    for v in vs:
        drop = 1.0 - v
        # Keep upper center back neatly tucked against the upper spine (y ~ 0.145..0.158, inside pack)
        # and cascade gracefully backward once clear below the backpack (z < 1.06)!
        below_pack = max(0.0, (drop - 0.34) / 0.66)
        y_center = (
            0.144
            + 0.016 * min(1.0, drop / 0.35)
            + 0.068 * (below_pack ** 1.15)
            + 0.048 * (below_pack ** 1.85)
        )

        # Wide desert-drifter silhouette framing shoulders and billowing gracefully past calves
        x_left = -0.188 - 0.115 * (drop ** 0.88)
        x_right = 0.188 + 0.125 * (drop ** 0.88)

        o_row = []
        i_row = []
        for u in us:
            s_u = 2.0 * u - 1.0  # -1..+1
            wing = min(1.0, max(0.0, (abs(s_u) - 0.52) / 0.48))
            # Soft inward flank wrap at shoulders, flaring free below pack
            wrap = -0.022 * (s_u ** 2) * (0.28 + 0.72 * v)

            # Deep vertical desert-wind pleats growing smoothly below the backpack & along outer wings
            pleat_env = max(below_pack ** 1.15, 0.32 * wing * (drop ** 1.1))
            pleat_y = (
                0.021 * cos(7.0 * pi * u + 0.25 * drop)
                + 0.009 * sin(13.0 * pi * u - 0.70 * drop)
                + 0.004 * cos(21.0 * pi * u + 1.0 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u + 0.25 * drop) * pleat_env

            # Organic weathered / frayed desert-nomad ragged hem (echoing 01.jpg's distressed hems!)
            fray = (
                0.030 * sin(6.0 * pi * u + 0.35)
                + 0.018 * cos(13.0 * pi * u - 0.6)
                + 0.011 * sin(23.0 * pi * u + 0.2)
            )
            z_hem = 0.385 + 0.045 * (s_u ** 2) + fray
            z_top = 1.405 - 0.016 * (s_u ** 2)
            z = z_hem + (z_top - z_hem) * v

            x = x_left + (x_right - x_left) * u + pleat_x
            y = y_center + wrap + pleat_y

            o_row.append((x, y, z))
            # Double-sided inner weathered russet-brown shadow lining offset forward by 7mm
            i_row.append((x * 0.992, y - 0.0070, z + 0.003 * drop))

        # Reverse outer row so face normal points outward (+Y)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=0, inner_tile=10, edge_tile=8, edge_radius=0.0028)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Deeply pleated, distressed-hem split Flap0/Flap1 desert tunic coat panels + tattered front tabard.

    Pivots (+-0.095, 0, 0.913) follow each leg and deform via custom Flow/Sway cloth keys for
    ZERO thigh, knee, or cape clipping across Stride, Step, Bump, Reply, and Recovery.
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 1. Outer weathered dusty-umber desert coat side-panels (matches darker ragged coat-tails in 01.jpg!)
        n_v, n_u = 30, 36
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Wraps from front-inner opening (-1.10) around outer thigh (0) to rear (+1.56)
                ang = -1.10 + u * 2.66
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                # Deep organic desert coat pleats
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.45 * drop)
                    + 0.006 * cos(13.0 * pi * u - 0.85 * drop)
                ) * (drop ** 1.15)

                # Generous A-line flare clears bloused trousers cleanly; back stays comfortably inside Cape!
                r_x = 0.124 + 0.092 * (drop ** 0.88) + pleat
                r_y = 0.130 + (0.058 - 0.024 * is_back) * (drop ** 0.92) + pleat * (0.85 - 0.45 * is_back)

                # Authentic weathered/jagged desert nomad distressed hem (signature look of 01.jpg!)
                ragged = (
                    0.026 * sin(9.0 * pi * u + 0.6 * side)
                    + 0.016 * cos(17.0 * pi * u - 0.4)
                    + 0.009 * sin(29.0 * pi * u)
                ) * (drop ** 1.2)
                # Sweeps lowest at outer-front and rear-outer points, rising slightly toward front slit
                z_hem = 0.435 + 0.098 * ((2.0 * u - 1.0) ** 2) + 0.036 * max(0.0, -sa) + ragged
                z_top = 0.954 - 0.010 * max(0.0, -sa)
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.092 + 0.028 * drop)
                cy = 0.002 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0065) * ca, cy + (r_y - 0.0065) * sa, z + 0.003 * drop))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=3, inner_tile=10, edge_tile=8, edge_radius=0.0024)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0030, 7, n=6)

        # 2. Inner split sun-washed cream linen tattered front tabard (iconic lighter center apron in 01.jpg!)
        t_outer, t_inner = [], []
        for v in np.linspace(0.0, 1.0, 24):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 18):
                # Clean midline seam right below buckle, gently parting on stride
                x_in = 0.004 + 0.006 * (drop ** 1.35)
                x_out = 0.104 + 0.010 * v - 0.010 * (drop ** 1.15)
                x = side * (x_in + (x_out - x_in) * u)

                fold = 0.0065 * cos(3.5 * pi * u + 0.65 * drop) * (drop ** 1.1)
                # Curves cleanly forward over upper thighs so knees never clip
                y = -0.148 - 0.034 * sin(drop * pi * 0.68) + 0.022 * (u ** 1.7) + fold

                ragged_t = (
                    0.020 * sin(9.0 * pi * u + 0.9 * side)
                    + 0.012 * cos(19.0 * pi * u)
                ) * (drop ** 1.2)
                z_hem = 0.518 + 0.056 * (u ** 1.25) + ragged_t
                z_top = 0.954
                z = z_hem + (z_top - z_hem) * v

                o_row.append((x, y, z))
                i_row.append((x, y + 0.0055, z + 0.003 * drop))
            t_outer.append(o_row if side > 0 else o_row[::-1])
            t_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, t_outer, t_inner, outer_tile=1, inner_tile=6, edge_tile=8, edge_radius=0.0020)
        outer_border = [r[-1 if side > 0 else 0] for r in t_outer]
        s.line(outer_border, 0.0026, 8, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Bloused dark-umber nomad trousers, knee-high wrapped fabric gaiters with knot ties, & rugged desert boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Loose, bloused dark charcoal-umber nomad trousers gathering above knee wraps (01.jpg!) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 28):
            z = 0.445 + 0.485 * t
            # Authentic bloused nomad trouser silhouette: fuller above the knee binding, tapering cleanly to hip & knee
            blouse = 0.022 * sin(pi * (t ** 0.72)) + 0.014 * exp(-((t - 0.24) / 0.16) ** 2)
            rx = 0.064 + 0.026 * (t ** 0.65) + blouse
            ry = 0.070 + 0.032 * (t ** 0.70) + blouse * 0.92
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = (
                    0.048 * sin(7.0 * pi * t + 1.8 * cos(a) + side * 0.7)
                    + 0.022 * cos(4.0 * a + 5.0 * t)
                ) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, 6, True, True)

        # --- Shin: Wrapped fabric desert gaiters / leg bindings + outer calf tie-ribbons (01.jpg!) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Dark trouser knee-cap tucked into top of gaiter wraps
        s.form([
            (0.390, 0.064, 0.070),
            (0.445, 0.068, 0.075),
            (0.488, 0.072, 0.078),
            (0.520, 0.066, 0.072),
        ], 6, 26, x=x)

        # Core inner shin boot-liner shaft
        s.form([
            (0.065, 0.054, 0.062),
            (0.160, 0.060, 0.069, 0.004),
            (0.275, 0.068, 0.079, 0.011),
            (0.385, 0.071, 0.080, 0.006),
            (0.422, 0.066, 0.074, 0.002),
        ], 7, 28, x=x)

        # 8 crisp overlapping diagonal wrapped linen fabric gaiter bandages from ankle to knee!
        for j in range(8):
            w_rows = []
            for v_w in (0.0, 0.16, 0.84, 1.0):
                row = []
                for a in np.linspace(0.0, tau, 30, endpoint=False):
                    tt = (j + v_w * 1.32) / 8.0
                    calf = 0.011 * sin(pi * (tt ** 0.85))
                    r_x = 0.057 + 0.015 * tt + calf + 0.0038 * sin(pi * v_w)
                    r_y = 0.065 + 0.016 * tt + calf + 0.0038 * sin(pi * v_w)
                    z_w = 0.118 + 0.296 * tt + 0.012 * cos(a + side * (0.95 * j + 0.4))
                    row.append((x + r_x * cos(a), r_y * sin(a) + 0.008 * sin(pi * tt), z_w))
                w_rows.append(row)
            # Subtle alternation of ochre & sun-washed sand linen bands for tactile depth
            s.rings(w_rows, 0 if j % 3 != 1 else 1, True, True)

        # Leather ankle strap & top knee-wrap tie cord with fluttering outer knot tails (exact detail in 01.jpg!)
        s.form([(0.106, 0.062, 0.074, 0.003), (0.126, 0.063, 0.075, 0.003)], 7, 24, x=x)
        s.block((x + side * 0.064, -0.008, 0.116), (0.008, 0.016, 0.013), 2, 0.22)
        s.hoop((x, 0.003, 0.398), 0.077, 0.0048, 8, False, 26)
        # Outer calf tied cloth knot & twin short tails
        kx = x + side * 0.079
        s.orb((kx, 0.002, 0.396), (0.010, 0.011, 0.010), 0, 10, 6)
        s.line([(kx, 0.002, 0.394), (kx + side * 0.016, -0.008, 0.362), (kx + side * 0.022, -0.012, 0.332)], 0.0065, 0, 0.0032, 7)
        s.line([(kx, 0.004, 0.394), (kx + side * 0.013, 0.014, 0.368), (kx + side * 0.016, 0.020, 0.344)], 0.0058, 1, 0.0028, 7)

        # --- Foot: Rugged weathered saddle-leather desert boots with instep straps & lugged tread soles ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Main contoured leather boot vamp & heel counter
        s.form([
            (0.020, 0.072, 0.128, -0.050),
            (0.052, 0.074, 0.126, -0.052),
            (0.078, 0.068, 0.108, -0.038),
            (0.110, 0.060, 0.082, -0.012),
            (0.142, 0.058, 0.068, 0.0),
        ], 7, 28, x=x)
        # Reinforced rounded-tapered desert leather toe cap
        s.orb((x, -0.136, 0.046), (0.068, 0.056, 0.035), 7, 22, 12)
        # Diagonal leather instep straps over vamp (matches 01.jpg!)
        s.bar((x - 0.062, -0.088, 0.064), (x + 0.062, -0.106, 0.068), 0.010, 7, n=10)
        s.bar((x - 0.064, -0.066, 0.082), (x + 0.064, -0.074, 0.086), 0.010, 7, n=10)
        s.block((x + side * 0.068, -0.074, 0.084), (0.008, 0.014, 0.012), 2, 0.22)
        # Stitched raw-hemp welt & thick dark charcoal-rubber lugged desert sole
        s.form([
            (0.002, 0.074, 0.135, -0.052),
            (0.014, 0.078, 0.139, -0.052),
            (0.026, 0.076, 0.135, -0.052),
        ], 6, 28, x=x)
        s.line([(x + 0.075 * cos(a), -0.052 + 0.133 * sin(a), 0.026) for a in np.linspace(0.0, tau, 29)], 0.0028, 8, n=5)
        for j in range(7):
            s.block((x, -0.158 + j * 0.033, 0.007), (0.062, 0.010, 0.007), 6, 0.15)


def build_arms(s):
    """Bloused sand-linen sleeves, asymmetric right shawl + left russet leather mantle,
    wrapped linen forearm bandages + right bronze wrist compass, & articulated nomad leather gloves."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Natural bloused desert-linen upper sleeve gathering softly above elbow (ZERO Michelin-man bulbs!)
        rows = []
        for u in np.linspace(0.0, 1.0, 32):
            z = 1.040 + 0.365 * u
            # Loose bloused gather near elbow (u~0.22), tapering cleanly under shoulder cap at u->1
            blouse = 0.018 * sin(pi * (u ** 0.70)) + 0.012 * exp(-((u - 0.18) / 0.16) ** 2)
            base_r = (0.054 + 0.024 * u + blouse) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                fold = sin(10.0 * pi * u + 0.8 * cos(3.0 * a) + 1.4 * sin(a + u * 4.0)) ** 3
                r = base_r * (1.0 + 0.085 * fold * (1.0 - 0.55 * u) + 0.032 * sin(4.0 * a + 3.5 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.008 * cos(a + 0.5) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, 0, True, True)

        if k == 0:
            # RIGHT SHOULDER (-X): Ragged draped sand-linen shawl cap (matches 01.jpg viewer's left!)
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 20):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, -cos(a))
                    inward = max(0.0, cos(a))
                    r = (0.104 - 0.008 * t) * (1.0 - 0.90 * max(0.0, (t - 0.62) / 0.38) ** 1.85)
                    pleat = 0.006 * sin(5.0 * a + 3.0 * t) * (1.0 - t)
                    fray = (0.015 * sin(8.0 * a + 0.3) + 0.008 * cos(17.0 * a)) * ((1.0 - t) ** 1.55)
                    z = 1.242 + 0.205 * t - 0.056 * outward * (1.0 - t) + 0.016 * inward * (1.0 - t) + fray
                    px = x + (r + pleat) * cos(a)
                    py = 1.10 * (r + pleat) * sin(a)
                    o_row.append((px, py, z))
                    i_row.append((x + max(0.004, r - 0.006) * cos(a), 1.07 * max(0.004, r - 0.006) * sin(a), z + 0.002))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 0, True, True)
            s.rings([r[::-1] for r in cap_i], 10, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0024, 8, n=6)
        else:
            # LEFT SHOULDER (+X): Weathered russet/oxblood leather shoulder mantle with frayed hem (01.jpg!)
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 20):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, cos(a))
                    inward = max(0.0, -cos(a))
                    r = (0.104 - 0.007 * t) * (1.0 - 0.90 * max(0.0, (t - 0.62) / 0.38) ** 1.85)
                    fray = (0.016 * sin(7.0 * a - 0.5) + 0.009 * cos(15.0 * a + 0.4)) * ((1.0 - t) ** 1.55)
                    z = 1.246 + 0.200 * t - 0.054 * outward * (1.0 - t) + 0.016 * inward * (1.0 - t) + fray
                    px = x + r * cos(a)
                    py = 1.10 * r * sin(a)
                    o_row.append((px, py, z))
                    i_row.append((x + max(0.004, r - 0.0065) * cos(a), 1.07 * max(0.004, r - 0.0065) * sin(a), z + 0.002))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 10, True, True)
            s.rings([r[::-1] for r in cap_i], 6, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0026, 7, n=6)
            # Subtle embossed bronze studs along russet leather shoulder mantle crest
            for a_deg in (-42, 0, 42):
                ar = a_deg * pi / 180.0
                s.orb((x + 0.102 * cos(ar), 0.110 * sin(ar), 1.326 - 0.016 * max(0.0, cos(ar))), (0.0048, 0.0048, 0.0048), 2, 8, 5)

        # --- Forearm: Tightly wound overlapping diagonal linen forearm wraps (01.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.06))
        # Soft bloused elbow sleeve cuff gathering into wraps
        s.orb((x, 0.0, 1.058), (0.062, 0.068, 0.060), 0, 22, 12)
        s.form([
            (0.790, 0.039, 0.043),
            (0.845, 0.046, 0.050),
            (0.945, 0.056, 0.061),
            (1.040, 0.062, 0.067),
        ], 6, 26, x=x)

        # 7 crisp overlapping diagonal desert-linen forearm bandage wraps
        for j in range(7):
            w_rows = []
            for v_w in (0.0, 0.18, 0.82, 1.0):
                row = []
                for a in np.linspace(0.0, tau, 28, endpoint=False):
                    tt = (j + v_w * 1.30) / 7.0
                    r_w = 0.044 + 0.019 * tt + 0.0034 * sin(pi * v_w)
                    z_w = 0.812 + 0.214 * tt + 0.009 * cos(a + side * (0.90 * j + 0.3))
                    row.append((x + r_w * cos(a), 1.07 * r_w * sin(a), z_w))
                w_rows.append(row)
            s.rings(w_rows, 1 if j % 2 == 0 else 0, True, True)

        # Leather wrist cinch band
        s.form([(0.800, 0.047, 0.051), (0.818, 0.048, 0.052)], 7, 24, x=x)

        if k == 0:
            # RIGHT WRIST (-X): Compact oxidized-bronze & steel field compass / gauge (visible in 01.jpg!)
            gx = x - 0.048
            s.bar((gx + 0.010, -0.012, 0.828), (gx - 0.008, -0.014, 0.828), 0.019, 5, n=18)
            s.hoop((gx - 0.008, -0.014, 0.828), 0.016, 0.0032, 2, True, 18)
            s.orb((gx - 0.007, -0.014, 0.828), (0.006, 0.014, 0.014), 9, 14, 8)
            s.orb((gx - 0.012, -0.014, 0.831), (0.0025, 0.0035, 0.0035), 4, 8, 5)

        # --- Articulated Wrapped Nomad Leather Gloves (Palm0/1 + Digits0/1) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.710, 0.042, 0.020),
            (0.728, 0.050, 0.025),
            (0.754, 0.048, 0.028, -0.003),
            (0.782, 0.040, 0.030, -0.003),
            (0.806, 0.036, 0.028),
        ], 7, 28, x=x)
        # Brushed-steel dorsal hand guard plate + bronze rivets (visible on both hands in 01.jpg!)
        s.block((x + side * 0.005, 0.018, 0.754), (0.030, 0.010, 0.026), 5, 0.30)
        s.block((x + side * 0.005, 0.026, 0.754), (0.018, 0.004, 0.016), 6, 0.24)
        for dy_r in (-0.008, 0.008):
            s.orb((x + side * 0.005, 0.029, 0.754 + dy_r), (0.0035, 0.0028, 0.0035), 2, 8, 5)
        # Leather wrist-wrap strap on back of glove
        s.form([(0.784, 0.043, 0.032), (0.798, 0.042, 0.031)], 0, 22, x=x)

        # Articulated opposable thumb
        s.orb((x - side * 0.026, -0.010, 0.760), (0.020, 0.019, 0.030), 7, 16, 10, -0.28 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.768),
            (x - side * 0.052, -0.022, 0.744),
            (x - side * 0.062, -0.036, 0.716),
            (x - side * 0.054, -0.048, 0.698),
        ], 0.0155, 7, 0.010, 12)
        s.orb((x - side * 0.054, -0.048, 0.698), (0.0095, 0.010, 0.010), 6, 12, 8)

        # Reinforced steel knuckle beads
        for j in range(4):
            dx = side * (j - 1.5) * 0.024
            s.orb((x + dx, 0.014, 0.724), (0.011, 0.011, 0.013), 5, 12, 8)

        # Four segmented, naturally curled nomad glove fingers
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.024
            short = ((j - 1.2) ** 2) * 0.0055
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.008, 0.684 + short),
                (x + dx * 1.08, -0.028, 0.654 + short),
                (x + dx * 1.02, -0.048, 0.646 + short),
            ]
            s.line(f_path, 0.0122, 7, 0.0088, 12)
            for joint in f_path[1:3]:
                s.orb(joint, (0.0112, 0.0118, 0.0118), 6, 12, 8)


def build_head_and_hood(s):
    """Sleek gunmetal/bronze sand-respirator mask with glowing turquoise goggles + naturally draped Hood."""
    # =========================================================================
    # 1. HEAD: Dark Balaclava/Helm + Sculpted Sand-Respirator + Glowing Turquoise Storm-Goggles
    # =========================================================================
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.635  # Eye/optic center height

    # Fitted dark charcoal-umber balaclava / under-helm cranium (sleek so it never clips Hood!)
    s.form([
        (z - 0.140, 0.068, 0.074, 0.004),
        (z - 0.100, 0.092, 0.102, 0.002),
        (z - 0.048, 0.106, 0.118, -0.002),
        (z + 0.010, 0.112, 0.124, -0.004),
        (z + 0.068, 0.108, 0.120, -0.002),
        (z + 0.112, 0.088, 0.098, 0.002),
        (z + 0.138, 0.052, 0.060, 0.004),
        (z + 0.150, 0.012, 0.014, 0.004),
    ], 6, 40)

    # Sculpted dark gunmetal-steel brow dome & faceplate shell hugging front of helmet (01.jpg!)
    s.form([
        (z - 0.124, 0.046, 0.050, -0.064),
        (z - 0.088, 0.078, 0.074, -0.056),
        (z - 0.045, 0.098, 0.094, -0.042),
        (z + 0.008, 0.108, 0.106, -0.032),
        (z + 0.062, 0.105, 0.104, -0.026),
        (z + 0.104, 0.084, 0.084, -0.018),
        (z + 0.132, 0.044, 0.046, -0.010),
    ], 5, 36)

    # Crisp brow armor ridge & central forehead seam crest (exact sculpted look of 01.jpg!)
    brow_ridge = [
        (0.102 * cos(t), -0.028 - 0.104 * sin(t), z + 0.054 + 0.016 * sin(t))
        for t in np.linspace(0.12, pi - 0.12, 32)
    ]
    s.line(brow_ridge, 0.0095, 5, n=10)
    s.line([(0.0, -0.132, z + 0.068), (0.0, -0.120, z + 0.108), (0.0, -0.074, z + 0.138)], 0.0055, 2, 0.0032, n=8)
    s.orb((0.0, -0.136, z + 0.066), (0.012, 0.007, 0.009), 2, 12, 8)

    # --- GLOWING TURQUOISE STORM-GOGGLES (sleekly recessed into dark brow, NOT frog eyes!) ---
    for side in (-1, 1):
        gx = side * 0.044
        gy = -0.124
        gz = z + 0.012
        # Deep dark vulcanized socket ring
        s.bar((gx, gy + 0.024, gz), (gx, gy - 0.016, gz), 0.037, 6, n=28)
        # Sculpted gunmetal outer goggle housing + oxidized bronze inner bezel
        s.hoop((gx, gy - 0.016, gz), 0.034, 0.0062, 5, True, 30)
        s.hoop((gx, gy - 0.020, gz), 0.029, 0.0034, 2, True, 28)
        # Outer curved turquoise-tinted optical glass dome (Tile 9)
        s.orb((gx, gy - 0.015, gz), (0.029, 0.011, 0.028), 9, 24, 12, tilt=-side * 0.10)
        # Luminous glowing turquoise storm-goggle optical core (Tile 4, emissive!)
        s.orb((gx, gy - 0.023, gz), (0.020, 0.006, 0.019), 4, 22, 10, tilt=-side * 0.10)
        # Subtle bright specular optical dot on upper-right of each lens
        s.orb((gx - 0.006, gy - 0.028, gz + 0.006), (0.0038, 0.0022, 0.0038), 8, 10, 6)
        # Sleek temple goggle retention strap tucking cleanly inside hood
        s.line([
            (gx + side * 0.030, gy - 0.004, gz + 0.004),
            (side * 0.094, -0.090, gz + 0.006),
            (side * 0.112, -0.018, gz + 0.008),
        ], 0.0075, 7, n=8)

    # Sculpted steel & bronze nose-bridge connecting both goggle bezels
    s.bar((-0.020, -0.140, z + 0.022), (0.020, -0.140, z + 0.022), 0.0085, 5, n=12)
    s.bar((-0.015, -0.144, z + 0.022), (0.015, -0.144, z + 0.022), 0.0042, 2, n=10)

    # --- SLEEK SAND-RESPIRATOR SNOUT & TWIN CHEEK FILTER CANISTERS (faithful to 01.jpg!) ---
    # Lower dark vulcanized rubber mask body sealing jaw & cheeks
    s.form([
        (z - 0.128, 0.042, 0.036, -0.088),
        (z - 0.102, 0.072, 0.056, -0.098),
        (z - 0.064, 0.086, 0.060, -0.102),
        (z - 0.032, 0.072, 0.052, -0.106),
        (z - 0.005, 0.024, 0.028, -0.124),
    ], 6, 26)

    # Contoured central gunmetal respirator snout housing
    s.form([
        (z - 0.124, 0.026, 0.022, -0.132),
        (z - 0.104, 0.038, 0.028, -0.142),
        (z - 0.076, 0.042, 0.030, -0.146),
        (z - 0.044, 0.034, 0.026, -0.144),
        (z - 0.012, 0.018, 0.020, -0.140),
    ], 5, 28)

    # Central sculpted nasal crest & recessed vertical vent grille
    s.crest((0.0, -0.148, z + 0.016), (0.0, -0.168, z - 0.062), 0.014, 5, back=-0.006, hard=False)
    s.orb((0.0, -0.171, z - 0.086), (0.028, 0.008, 0.034), 6, 22, 12)
    s.hoop((0.0, -0.174, z - 0.086), 0.026, 0.0036, 2, True, 24)
    # 5 crisp vertical brushed-steel respirator intake slats
    for k in range(-2, 3):
        s.block((k * 0.0082, -0.178, z - 0.086), (0.0022, 0.0028, 0.021 - 0.0025 * abs(k)), 5, 0.12)

    # Twin angled round cheek filter canisters with oxidized bronze rims (tucked cleanly inside hood!)
    for side in (-1, 1):
        base = Vector((side * 0.048, -0.114, z - 0.074))
        axis = Vector((side * 0.48, -0.87, -0.10)).normalized()
        s.bar(base, base + axis * 0.038, 0.028, 5, n=22)
        s.bar(base + axis * 0.034, base + axis * 0.043, 0.029, 2, n=22)
        s.bar(base + axis * 0.042, base + axis * 0.047, 0.023, 6, n=22)
        # Fine grille bars across each cheek canister face
        for j in range(-2, 3):
            u_bar = Vector((0.87, side * 0.48, 0.0)) * (0.018 - 0.002 * abs(j))
            c_bar = base + axis * 0.049 + Vector((0.0, 0.0, j * 0.0055))
            s.bar(c_bar - u_bar, c_bar + u_bar, 0.0018, 5, n=6)
        # Sleek compact dark corrugated return hose tucking along lower jawline INSIDE hood!
        hose = [
            (side * (0.056 + 0.046 * sin(t * pi * 0.72)), -0.112 + 0.108 * t, z - 0.078 - 0.018 * sin(t * pi) + 0.038 * t)
            for t in np.linspace(0.0, 1.0, 18)
        ]
        s.line(hose, 0.0115, 6, n=10)
        for a_p, b_p in zip(hose[:-1], hose[1:]):
            s.bar(a_p, Vector(a_p).lerp(Vector(b_p), 0.42), 0.0132, 5, n=8)
        # Compact ear-seal hub tucked neatly under hood side wall
        s.bar((side * 0.098, -0.004, z - 0.020), (side * 0.114, -0.004, z - 0.020), 0.024, 5, n=16)
        s.hoop((side * 0.114, -0.004, z - 0.020), 0.020, 0.0032, 2, True, 16)

    # =========================================================================
    # 2. HOOD: Naturally Draped, Multi-Fold Double-Sided Desert Nomad Hood
    #    Pivot (0, 0, 1.483) — auto-mounted by cantina_walker.gd via mount_walker_hood!
    #    Follows 58% head yaw & 45% pitch + drives Flow/Sway cloth morph targets!
    # =========================================================================
    s.group("Hood", (0.0, 0.0, 1.483))

    # Carefully sculpted pointed-arch nomad hood (A-frame desert cowl framing a dark face shadow cavity!)
    # Generous clearance (~2.5cm around helmet cheeks & brow) guarantees ZERO clipping during head turns!
    levels = [
        # (dh from z, width_rx, depth_ry, front_opening_angle_start, front_overhang_y)
        (-0.215, 0.172, 0.178, -0.68, -0.006),   # Lower cowl skirt tucking smoothly into Chest shemagh
        (-0.172, 0.162, 0.174, -0.76, -0.004),   # Lower cheek drape
        (-0.112, 0.152, 0.176, -0.86, -0.002),   # Mid jaw drape (wide shadowed opening)
        (-0.042, 0.146, 0.184, -0.98, -0.004),   # Cheek / goggle level
        (0.022,  0.144, 0.194, -1.14, -0.012),   # Brow overhang begins
        (0.072,  0.134, 0.198, -1.36, -0.020),   # Dramatic pointed desert cowl brow
        (0.110,  0.114, 0.188, -pi / 2, -0.022), # Arching upper hood crest
        (0.148,  0.084, 0.158, -pi / 2, -0.014), # Soft nomad peak taper
        (0.176,  0.046, 0.112, -pi / 2, -0.002), # Upper soft point
        (0.192,  0.010, 0.036, -pi / 2,  0.010), # Rounded apex seam
    ]
    hs = np.linspace(-0.215, 0.192, 44)
    l_h, l_rx, l_ry, l_st, l_oy = zip(*levels)

    outer_rows = []
    inner_rows = []
    for h in hs:
        rx = float(np.interp(h, l_h, l_rx))
        ry = float(np.interp(h, l_h, l_ry))
        start = float(np.interp(h, l_h, l_st))
        oy = float(np.interp(h, l_h, l_oy))

        apex_damp = min(1.0, max(0.0, (0.192 - h) / 0.075))
        hem_flare = max(0.0, (-0.125 - h) / 0.090)

        o_row = []
        i_row = []
        for a in np.linspace(start, pi - start, 56):
            ca, sa = cos(a), sin(a)
            # Natural vertical desert-linen drape folds down cheeks & back of hood
            fold = (
                0.0085 * sin(5.0 * a + h * 9.0)
                + 0.0050 * cos(11.0 * a - h * 12.0)
                + 0.0032 * sin(17.0 * a + h * 18.0)
            ) * apex_damp
            # Gentle outward cowl flare at lower collar so it drapes softly over the shemagh
            flare_r = 0.014 * (hem_flare ** 1.3) * (0.65 + 0.35 * abs(ca))
            # Soft downward drape curve at sides/back
            z_wave = (
                0.006 * sin(4.0 * a + h * 11.0) * apex_damp
                - 0.018 * (hem_flare ** 1.4) * (0.45 + 0.55 * max(0.0, -sa))
            )
            # Slight rear slack fold behind occiput (authentic draped nomad hood, NOT tight ski-mask!)
            back_slack = 0.016 * (max(0.0, sa) ** 1.6) * sin(pi * np.clip((h + 0.16) / 0.34, 0.0, 1.0))

            px = (rx + fold + flare_r) * ca
            py = oy + (ry + fold + flare_r + back_slack) * sa
            pz = z + h + z_wave
            o_row.append((px, py, pz))

            # Deep shadowed inner lining (offset inward by 9mm -> genuine thick draped linen fold!)
            in_rx = max(0.004, rx + fold + flare_r - 0.009)
            in_ry = max(0.004, ry + fold + flare_r + back_slack - 0.009)
            i_row.append((in_rx * ca, oy + in_ry * sa, pz - 0.002 * (1.0 - apex_damp)))

        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Outer sun-bleached ochre desert linen + deep dark shadow inner lining
    s.rings(outer_rows, 0, True, False)
    s.rings([row[::-1] for row in inner_rows], 10, True, False)

    # Soft thick rolled cloth front opening hem (wraps smoothly around the entire A-frame cowl face!)
    left_edge = [r[0] for r in outer_rows[1:-1]]
    right_edge = [r[-1] for r in outer_rows[-2:0:-1]]
    front_arch = left_edge + [(0.0, -0.022, z + 0.194)] + right_edge
    s.line(front_arch, 0.0082, 0, n=9)
    # Delicate inner-edge raw-hemp seam piping tucked slightly inside the rolled brim
    inner_arch = [r[0] for r in inner_rows[2:-2]] + [r[-1] for r in inner_rows[-3:1:-1]]
    s.line(inner_arch, 0.0030, 8, n=6)

    # Soft lower collar cloth edge roll where Hood meets Chest shemagh
    s.line(outer_rows[0], 0.0055, 0, n=7)

    # Close soft crown peak cleanly inside
    s.orb((0.0, 0.012, z + 0.162), (0.048, 0.072, 0.032), 0, 18, 8)
    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape, Flap0, Flap1, and Hood.

    Produces realistic desert-wind ripples, stride billow, and turn-lag sway with ZERO
    penetration into the backpack, helmet, thighs, or knees.
    """
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]

    if group == "Cape":
        # Group-local Z: pivot is at z_world = 1.38, so backpack bottom (z_world = 1.05) is z_local = -0.33!
        # Pin central back strictly behind the backpack (z_local > -0.30, |x| < 0.15) so Cape NEVER clips pack!
        z_bot = float(np.min(z))
        # Local drop below backpack bottom (-0.30)
        t_pack = np.clip((-0.28 - z) / max(-0.28 - z_bot, 0.10), 0.0, 1.0)
        # Outer flanks (|x| > 0.155) can ripple gently even slightly higher
        wing_free = np.clip((np.abs(x) - 0.150) / 0.08, 0.0, 1.0) * np.clip((-0.02 - z) / 0.45, 0.0, 1.0) * 0.35
        t = np.maximum(t_pack, wing_free)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        wave_a = np.sin(x * 15.0 + t * 5.4) * 0.018 * pin
        wave_b = np.cos(x * 23.0 - t * 4.2) * 0.008 * pin
        dy = 0.145 * pin + 0.030 * (t ** 2) * np.cos(x * 9.0) + wave_a + wave_b
        dz = 0.042 * pin * t + 0.010 * np.cos(x * 13.0 + t * 4.5) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.120 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.030 * pin * np.sin(x * 11.0 + t * 4.6) + 0.014 * pin * t
        sz = 0.016 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Hood":
        # Pivot is (0, 0, 1.483); upper crown (z_local > 0.20) stays pinned cleanly over helmet,
        # while the lower cowl drapes & rear hood tail flow gently in desert wind & head turns!
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        # Keep front-upper brow pinned; allow rear slack & lower cowl hem to breathe/flutter subtly
        pin = (t ** 2.2) * (3.0 - 2.0 * t)
        is_back = np.clip((y + 0.02) / 0.16, 0.15, 1.0)

        ripple = np.sin(x * 18.0 + t * 4.5) * 0.0045 * pin
        dy = (0.022 * is_back * pin) + ripple
        dx = 0.006 * np.sign(x) * pin + 0.003 * ripple
        dz = 0.005 * pin * is_back
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.024 * pin * (0.65 + 0.35 * is_back)
        sy = 0.008 * pin * np.sin(x * 14.0 + t * 3.8)
        sz = 0.004 * pin
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        # Flap0 / Flap1: outward + stride-clearing parting flare (zero knee/thigh clipping!)
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Keep front cream tabard (y < -0.10) flaring gently forward/outward so it NEVER clips backward into thighs!
        is_front = np.clip((-y - 0.09) / 0.08, 0.0, 1.0)
        ripple = np.sin(y * 16.0 + t * 4.8) * 0.009 * pin
        dx = side * (0.042 + 0.014 * is_front) * pin + ripple * 0.5
        dy = (0.044 * (1.0 - is_front) - 0.028 * is_front) * pin + ripple * 0.6
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.052 * pin * (0.80 + 0.20 * np.cos(t * 4.0))
        sy = 0.018 * pin * np.sin(x * 12.0 + t * 4.5) * (1.0 - 0.6 * is_front)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
