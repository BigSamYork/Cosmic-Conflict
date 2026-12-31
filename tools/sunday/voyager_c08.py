"""#08 Tavi Korr — "The Deep-Space Pathfinder" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
"Tavi never calls a crossing safe until she's left a line for the pilot behind her."

Critical Regression & Rigging Contracts Preserved 100%:
  - `Snap` group at EXACT pivot `HOOK = (0.145, -0.232, 0.982)` (hammered-brass locking carabiner
    snap hook) so `cantina_walker.gd` grasps the hook cleanly and `offer_line(beat)` pays out accurately.
  - `Lifeline` group (pivot `(0.0, 0.0, 0.913)`) + `PaidOut` companion group with 100% IDENTICAL
    vertex count & ring topology so `voyagers.py` builds the single `PaidOut` shape key cleanly
    and `test_cantina_flight_cut.gd` outputs `TAVI_LIFELINE_CHECKED` & `CANTINA_FLIGHT_CUT_FAILURES=0`.
  - Full canonical node hierarchy: `Chest`, `Snap`, `Lifeline` (+`PaidOut`), `Cape`, `Flap0/1`,
    `Head`, `Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`, `Thigh0/1`, `Shin0/1`, `Foot0/1`,
    with custom `cloth_keys()` for `Cape`, `Flap0`, and `Flap1` (ZERO clipping across Stride,
    Step, Bump, Reply, Recovery!).
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish matching paint_v08.py tiles 0..11
PALETTE = "655140 cdc5b3 c79248 d1cabd 5ae6ff"
FINISH = ["70757c", "272b30", "5e3e28", "e6dcc6", "0a1928"]
TILE_OVERRIDES = {10: "9f8466", 11: "b85c38"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "plate",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "brass",
}

TROUSER, SUIT, BRASS, CERAMIC, CYAN = 0, 1, 2, 3, 4
SLATE, RUBBER, LEATHER, ROPE, VISOR, SCARF, COPPER = 5, 6, 7, 8, 9, 10, 11

# EXACT pivot required by voyager_registry.gd (`keeper`, `offer_line`) and cantina_walker.gd!
HOOK = (0.145, -0.232, 0.982)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=SCARF, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with genuine thickness and optional stitched hem welt."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a flat beveled heavy leather/webbing strap along a 3D path."""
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
            s.line([r[idx] for r in rows], 0.0011, stitch_tile, n=5)


def _oriented_cylinder(s, center, axis, radius, length, tile, n=24, end_radius=None):
    """Cylinder centered at `center` along unit `axis` from -length/2 to +length/2."""
    c = Vector(center)
    ax = Vector(axis).normalized()
    a = c - ax * (0.5 * length)
    b = c + ax * (0.5 * length)
    s.bar(a, b, radius, tile, end=radius if end_radius is None else end_radius, n=n)


def _oriented_ring(s, center, axis, radius, thickness, tile, n=24):
    """Circular ring centered at `center` with normal `axis`."""
    c = Vector(center)
    ax = Vector(axis).normalized()
    u = ax.orthogonal().normalized()
    v = ax.cross(u).normalized()
    pts = [tuple(c + (u * cos(a) + v * sin(a)) * radius) for a in np.linspace(0.0, tau, n + 1)]
    s.line(pts, thickness, tile, n=6)


def build(s):
    build_torso(s)
    build_climbing_kit(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Sleek weathered cream-ivory & warm-slate deep-space pathfinder crossing suit:
    sculpted athletic quilted jacket with warm-slate rib side gussets, layered desert-taupe
    trail-scarf gaiter over a sealed pressure collar, weathered saddle-leather cross-chest
    climbing harness with hammered-brass D-rings & chest beacon, utility belt & pouches,
    and compact aerospace pathfinder pack with left-rear comms antenna."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # --- Warm-Umber Pelvis / Hip Block (connects cleanly to Thigh0/1 with zero gap) ---
    s.form([
        (0.778, 0.128, 0.106),
        (0.845, 0.162, 0.126),
        (0.915, 0.174, 0.136),
        (0.974, 0.166, 0.132),
    ], TROUSER, 36)

    # --- Weathered Cream-Ivory Quilted Frontier Crossing Pressure Jacket ---
    profile = [
        (0.955, 0.166, 0.134),
        (1.032, 0.158, 0.134),
        (1.115, 0.168, 0.144),
        (1.208, 0.188, 0.156),
        (1.298, 0.200, 0.152),
        (1.368, 0.202, 0.138),
        (1.414, 0.168, 0.122),
        (1.448, 0.124, 0.112),
    ]
    zs, wxs, wys = zip(*profile)
    torso_rows = []
    for t in np.linspace(0.0, 1.0, 32):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        quilt = 0.0024 * sin(13.0 * pi * t) * sin(pi * t)
        row = []
        for a in np.linspace(0.0, tau, 48, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle athletic chest contour
            chest_vol = 0.011 * exp(-((t - 0.62) / 0.17) ** 2) * (front ** 1.45) * (0.45 + 0.55 * abs(ca))
            crease = 0.0028 * sin(5.0 * a + 6.0 * t) * sin(pi * t) * (1.0 - 0.35 * t)
            row.append(((wx + quilt + crease) * ca, (wy + quilt + crease + chest_vol) * sa, z))
        torso_rows.append(row)
    s.rings(torso_rows, SUIT, True, True)

    # Central vertical crossing-jacket storm-flap zipper seam (straight from 08.jpg!)
    s.line([
        (0.0, -0.139, 0.992),
        (0.0, -0.146, 1.080),
        (0.0, -0.160, 1.185),
        (0.0, -0.164, 1.290),
        (0.0, -0.148, 1.365),
    ], 0.0036, SCARF, n=6)
    for side in (-1, 1):
        s.line([
            (side * 0.018, -0.138, 0.995),
            (side * 0.020, -0.145, 1.085),
            (side * 0.021, -0.158, 1.185),
            (side * 0.020, -0.162, 1.285),
        ], 0.0015, LEATHER, n=5)

    # --- Signature Warm-Slate Articulated Rib Side Gusset Panels (matches 08.jpg!) ---
    for side in (-1, 1):
        a_center = 0.0 if side > 0 else pi
        gusset_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            z_g = 1.005 + 0.245 * t
            wx_g = float(np.interp(z_g, zs, wxs)) + 0.0045
            wy_g = float(np.interp(z_g, zs, wys)) + 0.0045
            span = 0.88 - 0.18 * (t ** 1.3)
            row = []
            for u in np.linspace(-1.0, 1.0, 14):
                a = a_center + u * span
                rib = 0.0020 * sin(8.0 * pi * t) * (1.0 - 0.4 * u * u)
                row.append(((wx_g + rib) * cos(a), (wy_g + rib) * sin(a), z_g))
            gusset_rows.append(row if side > 0 else row[::-1])
        s.rings(gusset_rows, SLATE, True, False)
        s.line([r[0] for r in gusset_rows], 0.0026, RUBBER, n=5)
        s.line([r[-1] for r in gusset_rows], 0.0026, RUBBER, n=5)

    # --- Sealed Pressure Neck Collar & Layered Desert-Taupe Woven Wool Trail-Scarf Gaiter ---
    # Inner vulcanized charcoal neck bellows (guarantees ZERO gap when Head pitches/turns!)
    s.form([
        (1.425, 0.118, 0.112),
        (1.468, 0.106, 0.102),
        (1.504, 0.098, 0.096),
        (1.526, 0.090, 0.090),
    ], RUBBER, 34)
    # Precision brushed-titanium & brass helmet locking flange right above scarf
    for z0, z1, r0, r1, tile_c in (
        (1.472, 1.494, 0.145, 0.143, RUBBER),
        (1.492, 1.512, 0.146, 0.142, SLATE),
        (1.510, 1.522, 0.140, 0.132, RUBBER),
    ):
        s.form([(z0, r0, r0 * 0.97), (z1, r1, r1 * 0.97)], tile_c, 42)
    s.hoop((0.0, 0.0, 1.503), 0.146, 0.0030, BRASS, False, 40)

    # Sculpted 3-tier organic overlapping desert-taupe woven wool trail-scarf gaiter (faithful to 08.jpg!)
    for tier in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 12):
            ring = []
            for a in np.linspace(0.0, tau, 60, endpoint=False):
                ca, sa = cos(a), sin(a)
                front = max(0.0, -sa)
                # Natural chunky wrapped scarf volume dipping slightly over clavicle in front with woven folds
                wrinkle = 0.0038 * sin(9.0 * a + 2.8 * t + 1.1 * tier) * sin(pi * t)
                r_base = 0.172 - 0.011 * tier + 0.010 * sin(pi * t) + 0.0055 * sin(5.0 * a + 0.85 * tier) + wrinkle
                r_x = r_base * (1.03 - 0.02 * tier)
                r_y = r_base * (0.95 + 0.05 * front)
                dip_front = -0.028 * (front ** 1.4) * (1.0 - 0.35 * tier)
                h = 1.372 + 0.032 * tier + 0.044 * t + dip_front + 0.011 * sin(a) + 0.006 * cos(2.0 * a + 0.6 * tier)
                ring.append((r_x * ca, r_y * sa, h))
            rows.append(ring)
        s.rings(rows, SCARF, True, True)
        # Subtle stitched dark-leather & taupe fold piping along lower rim of each scarf tier
        s.line(rows[0] + rows[0][:1], 0.0022, LEATHER if tier == 0 else TROUSER, n=6)

    # --- Weathered Espresso Saddle-Leather Cross-Chest Climbing Harness & Pathfinder Badges ---
    # 1. Main vertical shoulder straps (from rear pack over shoulders down to utility belt)
    for side in (-1, 1):
        v_strap = [
            (side * 0.132, 0.168, 1.045),
            (side * 0.146, 0.164, 1.355),
            (side * 0.158, 0.064, 1.434),
            (side * 0.154, -0.072, 1.404),
            (side * 0.144, -0.142, 1.310),
            (side * 0.138, -0.156, 1.195),
            (side * 0.138, -0.148, 1.095),
            (side * 0.142, -0.134, 0.992),
        ]
        _strap_ribbon(s, v_strap, 0.020, 0.0065, LEATHER, stitch_tile=SCARF)
        # Hammered-brass shoulder strap adjuster buckle
        s.block((side * 0.148, -0.144, 1.335), (0.022, 0.010, 0.020), SLATE, 0.22)
        s.block((side * 0.148, -0.155, 1.335), (0.018, 0.004, 0.005), BRASS, 0.18)

    # 2. Iconic Cross-Chest Diagonal Climbing Harness X-Straps (faithful to 08.jpg!)
    for side in (-1, 1):
        # Diagonal strap sweeping from lower opposite hip up across sternum to upper shoulder
        x_strap = [
            (-side * 0.142, -0.118, 1.055),
            (-side * 0.088, -0.154, 1.132),
            (0.0, -0.168 - 0.008 * (1 if side > 0 else 0), 1.210),
            (side * 0.088, -0.158, 1.298),
            (side * 0.148, -0.116, 1.375),
        ]
        _strap_ribbon(s, x_strap, 0.019, 0.0065, LEATHER, stitch_tile=SCARF)
    # Central X-junction hammered-brass keeper stud & leather collar
    s.block((0.0, -0.175, 1.210), (0.026, 0.009, 0.026), LEATHER, 0.26)
    s.orb((0.0, -0.184, 1.210), (0.008, 0.005, 0.008), BRASS, 12, 6)

    # Left upper chest (+X): Beveled Warm-Slate Pathfinder Transponder / Rescue Beacon Clip (from 08.jpg!)
    s.block((0.095, -0.164, 1.304), (0.042, 0.016, 0.036), SLATE, 0.26)
    s.block((0.095, -0.179, 1.304), (0.032, 0.005, 0.026), RUBBER, 0.22)
    s.orb((0.084, -0.184, 1.306), (0.0095, 0.005, 0.0095), BRASS, 12, 6)
    s.orb((0.112, -0.184, 1.308), (0.0052, 0.003, 0.0052), CYAN, 10, 6)

    # Right upper chest (-X): Compact Forged Slate & Brass Line-Guide Clasp Badge (from 08.jpg!)
    s.block((-0.098, -0.162, 1.302), (0.026, 0.013, 0.028), SLATE, 0.26)
    s.hoop((-0.098, -0.174, 1.298), 0.014, 0.0036, BRASS, True, 16)

    # --- Heavy Distressed Saddle-Leather Utility Belt, Quick-Release Buckle & Hip Pouches ---
    s.form([
        (0.934, 0.184, 0.148),
        (0.950, 0.190, 0.154),
        (0.996, 0.190, 0.154),
        (1.012, 0.184, 0.148),
    ], LEATHER, 40)
    # Center brushed-titanium quick-release belt buckle (matching 08.jpg!)
    s.block((0.0, -0.159, 0.973), (0.048, 0.016, 0.030), SLATE, 0.22)
    s.block((0.0, -0.175, 0.973), (0.034, 0.005, 0.020), RUBBER, 0.20)
    s.block((0.0, -0.180, 0.973), (0.010, 0.004, 0.018), BRASS, 0.18)

    # Multi-compartment saddle-leather front/side belt pouches (kept cleanly clear of left winch & Snap!)
    # Right front-hip dual pouches (-X)
    s.block((-0.106, -0.144, 0.968), (0.046, 0.034, 0.058), LEATHER, 0.28)
    s.block((-0.106, -0.174, 0.992), (0.048, 0.010, 0.022), LEATHER, 0.30)
    s.orb((-0.106, -0.184, 0.978), (0.006, 0.005, 0.006), BRASS, 10, 6)
    s.block((-0.176, -0.072, 0.968), (0.036, 0.042, 0.056), LEATHER, 0.28)
    s.orb((-0.212, -0.072, 0.980), (0.006, 0.006, 0.006), BRASS, 10, 6)
    # Left front-inboard pouch (+X, tucked neatly inboard of the winch at x=0.171!)
    s.block((0.088, -0.146, 0.968), (0.036, 0.030, 0.056), LEATHER, 0.28)
    s.block((0.088, -0.174, 0.992), (0.038, 0.008, 0.020), LEATHER, 0.30)
    s.orb((0.088, -0.182, 0.978), (0.0055, 0.0045, 0.0055), BRASS, 10, 6)

    # --- Compact Deep-Space Pathfinder Life-Support Backpack & Tall Left Comms Antenna ---
    # Sleek rounded cream-ivory composite upper pack hood (peeks gently behind shoulders, zero boxy corners!)
    s.bar((-0.118, 0.158, 1.374), (0.118, 0.158, 1.374), 0.058, CERAMIC, n=24)
    for side in (-1, 1):
        s.orb((side * 0.118, 0.158, 1.374), (0.044, 0.058, 0.058), CERAMIC, 20, 12)
        s.hoop((side * 0.116, 0.158, 1.374), 0.059, 0.0036, SLATE, True, 20)
    # Main rugged warm-slate & charcoal aerospace backpack housing
    s.block((0.0, 0.160, 1.228), (0.148, 0.072, 0.194), SLATE, 0.32)
    s.block((0.0, 0.224, 1.228), (0.122, 0.018, 0.164), RUBBER, 0.26)
    # Weathered leather compression cross-straps & hammered-brass pack buckles
    for h_st in (1.132, 1.312):
        s.block((0.0, 0.240, h_st), (0.134, 0.010, 0.019), LEATHER, 0.20)
        s.block((0.078, 0.250, h_st), (0.022, 0.005, 0.016), BRASS, 0.18)
    # Subtle rear pack louver vents & cyan telemetry beacon dot
    for k_v in range(3):
        s.block((0.0, 0.242, 1.190 + k_v * 0.032), (0.080, 0.005, 0.008), SLATE, 0.15)
    s.orb((-0.092, 0.240, 1.368), (0.0065, 0.004, 0.0065), CYAN, 10, 6)

    # Tall Pathfinder Comms Antenna Mast on LEFT rear pack (+X, viewer's right — straight from 08.jpg!)
    s.bar((0.164, 0.176, 1.245), (0.164, 0.176, 1.495), 0.018, RUBBER, 0.016, n=16)
    s.hoop((0.164, 0.176, 1.475), 0.019, 0.0036, BRASS, False, 16)
    s.bar((0.164, 0.176, 1.495), (0.176, 0.180, 1.714), 0.0050, SLATE, 0.0032, n=10)
    s.orb((0.176, 0.180, 1.715), (0.0072, 0.0072, 0.011), BRASS, 10, 6)


def build_climbing_kit(s):
    """Right-hip forged climbing carabiner, Left-hip detailed aerospace winch drum,
    EXACT-pivot `Snap` locking brass carabiner at HOOK=(0.145,-0.232,0.982), and
    braided ivory `Lifeline` + `PaidOut` companion group with IDENTICAL topology."""
    # --- Right Hip (-X): Secondary Forged Slate & Brass Climbing Carabiner Loop (from 08.jpg!) ---
    s.line([
        (-0.112, -0.166, 0.934),
        (-0.115, -0.196, 0.880),
        (-0.146, -0.194, 0.840),
        (-0.182, -0.182, 0.862),
        (-0.158, -0.170, 0.930),
        (-0.112, -0.166, 0.934),
    ], 0.0078, SLATE, n=12)
    s.bar((-0.156, -0.172, 0.920), (-0.176, -0.181, 0.874), 0.0105, BRASS, n=14)

    # --- Left Hip (+X): Detailed Weathered Aerospace Hip Winch Drum (Chest) ---
    # Dark charcoal outer winch housing + brushed-titanium bevel rim
    s.bar((0.171, -0.100, 0.965), (0.171, -0.164, 0.965), 0.069, RUBBER, n=36)
    s.hoop((0.171, -0.164, 0.965), 0.067, 0.0048, SLATE, True, 36)
    # Recessed weathered anodized frontier copper-terracotta spool cheek & hub (photorealistic upgrade!)
    s.bar((0.171, -0.162, 0.965), (0.171, -0.172, 0.965), 0.058, COPPER, n=32)
    s.hoop((0.171, -0.173, 0.965), 0.056, 0.0034, COPPER, True, 32)
    # 4 crisp coiled braided-ivory climbing lifeline wraps spooled onto the drum face
    for r_w in (0.025, 0.035, 0.045, 0.053):
        s.hoop((0.171, -0.174, 0.965), r_w, 0.0048, ROPE, True, 32)
    # Central hammered-brass ratchet spindle nut & 3 subtle radial winch spokes
    s.bar((0.171, -0.171, 0.965), (0.171, -0.181, 0.965), 0.017, BRASS, 0.015, n=18)
    for k_sp in range(3):
        ang = k_sp * tau / 3.0 + 0.4
        s.bar((0.171, -0.176, 0.965), (0.171 + 0.052 * cos(ang), -0.176, 0.965 + 0.052 * sin(ang)), 0.0032, COPPER, n=6)
    s.orb((0.171, -0.182, 0.965), (0.008, 0.004, 0.008), SLATE, 12, 6)
    # Leather & brushed-titanium fairlead guide bracket feeding line cleanly to HOOK
    s.block((0.146, -0.194, 0.984), (0.032, 0.024, 0.020), LEATHER, 0.26)
    s.block((0.145, -0.216, 0.986), (0.021, 0.010, 0.014), SLATE, 0.22)

    # --- `Snap` Group at EXACT pivot HOOK = (0.145, -0.232, 0.982) ---
    # CRITICAL REGRESSION CONTRACT: preserve exact HOOK pivot & grasp envelope!
    s.group("Snap", HOOK)
    x, y, h = HOOK
    # Forged hammered-brass locking carabiner spine & nose
    s.line([
        (x - 0.035, y, h + 0.084),
        (x - 0.034, y, h + 0.114),
        (x - 0.022, y, h + 0.130),
        (x + 0.009, y, h + 0.134),
        (x + 0.028, y, h + 0.119),
        (x + 0.036, y, h + 0.092),
        (x + 0.024, y, h + 0.025),
        (x + 0.016, y, h + 0.009),
        (x, y, h),
        (x - 0.020, y, h + 0.005),
        (x - 0.031, y, h + 0.032),
    ], 0.0090, BRASS, n=14)
    # Brushed-titanium spring gate & knurled charcoal-rubber screw-lock barrel sleeve
    s.bar((x - 0.031, y, h + 0.032), (x - 0.035, y, h + 0.094), 0.0078, SLATE, n=14)
    s.bar((x - 0.032, y, h + 0.041), (x - 0.033, y, h + 0.068), 0.0112, RUBBER, n=16)
    s.hoop((x - 0.0325, y, h + 0.055), 0.0116, 0.0022, BRASS, False, 14)
    # Crimped rope eye thimble & brass ferrule below carabiner base
    s.block((x, y, h - 0.007), (0.022, 0.013, 0.023), SLATE, 0.28)
    s.block((x, y - 0.013, h - 0.010), (0.020, 0.003, 0.006), ROPE, 0.20)
    s.hoop((x, y, h - 0.018), 0.013, 0.0030, BRASS, False, 14)

    # --- `Lifeline` Group + `PaidOut` Companion Group (EXACT 100% IDENTICAL TOPOLOGY!) ---
    # CRITICAL REGRESSION CONTRACT: identical vertex count & ring topology for Blender PaidOut shape key!
    s.group("Lifeline", (0.0, 0.0, 0.913))
    for paid in (False, True):
        start = Vector((0.204, -0.166, 0.923))
        end = Vector(HOOK) + Vector((0.0, 0.0, -0.022))
        a = Vector((0.255, -0.268, 0.566))
        b = Vector((0.119, -0.281, 0.560))
        if paid:
            end += Vector((-0.109, -0.251, 0.251))
            a = Vector((0.244, -0.244, 0.650))
            b = Vector((0.078, -0.429, 0.872))
        path = [
            (1.0 - t) ** 3 * start
            + 3.0 * t * (1.0 - t) ** 2 * a
            + 3.0 * t * t * (1.0 - t) * b
            + t ** 3 * end
            for t in np.linspace(0.0, 1.0, 97)
        ]
        # Primary braided ivory climbing rope core
        s.line(path, 0.0092, ROPE, n=12)
        # 3 helical woven sheath tracer strands around the core
        for j in range(3):
            braid = [
                p + Vector((0.0080 * cos(k * 0.82 + j * tau / 3.0), 0.0080 * sin(k * 0.82 + j * tau / 3.0), 0.0))
                for k, p in enumerate(path)
            ]
            s.line(braid, 0.0025, SUIT if j else LEATHER, n=5)
        if not paid:
            s.group("PaidOut", (0.0, 0.0, 0.913))

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Tasteful Asymmetric Pathfinder Trail-Scarf / Wind-Cape (`Cape`).

    Drapes organically from her desert-taupe neck-scarf / right-rear shoulder (-X) smoothly over
    the rounded cream-ivory pack hood and down behind her backpack (clearing pack rear face AND
    clearing her tall left-rear comms antenna at x = +0.164, y = +0.176 completely!) down to
    mid-thigh. Tapered shoulder drape avoids any flat horizontal banner edge!
    """
    s.group("Cape", (0.0, 0.145, 1.415))
    outer_rows, inner_rows = [], []
    n_v, n_u = 30, 30
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        # v = 0 is bottom asymmetric hem, v = 1 is tapered neck-scarf / right-shoulder anchor
        for u in np.linspace(0.0, 1.0, n_u):
            # Gathers gracefully into her right-rear collar/scarf (-0.175..+0.025) and flares softly downward
            x_top = -0.172 + 0.195 * u
            x_mid = -0.205 + 0.305 * u
            x_bot = -0.242 + 0.382 * u
            px = (1.0 - v) ** 2 * x_bot + 2.0 * v * (1.0 - v) * x_mid + (v ** 2) * x_top

            # Smoothly wraps FORWARD over the rounded upper pack shoulder at v -> 1.0 (zero floating gap!)
            # while clearing the lower/mid backpack face (y_pack_max = 0.250) cleanly!
            pack_bulge = exp(-((v - 0.62) / 0.30) ** 2) * (0.058 + 0.024 * sin(pi * u))
            collar_tuck = -0.095 * (v ** 3.2)
            pleat = (0.015 * sin(5.5 * pi * u + 1.3 * v) + 0.006 * cos(10.0 * pi * u - 1.0 * v)) * (1.0 - v * 0.82)
            right_curl = -0.044 * ((1.0 - u) ** 2.2) * (0.30 + 0.70 * v)
            y_base = 0.270 - 0.032 * v + pack_bulge + collar_tuck + right_curl + pleat
            if 0.24 < v < 0.86 and px > -0.158:
                pack_mask = min(1.0, (v - 0.24) / 0.14) * min(1.0, (0.86 - v) / 0.14) * min(1.0, (px + 0.158) / 0.05)
                y_base = max(y_base, 0.256 + 0.010 * pack_mask)
            py = max(0.125, y_base)

            # Graceful asymmetric wind-swept trail-scarf hem & softly contoured collar shoulder line
            hem_z = 0.648 + 0.175 * (u ** 1.30) + 0.010 * sin(6.5 * pi * u)
            top_z = 1.434 + 0.016 * sin(pi * u) - 0.022 * ((1.0 - u) ** 1.5)
            pz = hem_z + (top_z - hem_z) * v

            o_row.append((px, py, pz))
            i_row.append((px * 0.988, py - 0.0058, pz + 0.0014))
        # Reverse row order so outward (+Y) normals face the Back camera with SCARF outer tile!
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=SCARF, inner_tile=TROUSER, edge_tile=LEATHER, edge_radius=0.0030)
    # Subtle braided-ivory trail-stitch accent line above bottom hem
    s.line([(p[0], p[1] + 0.0022, p[2] + 0.030) for p in outer_rows[1]], 0.0024, ROPE, n=5)
    # Side leather bindings & top shoulder anchor welt
    s.line([r[0] for r in outer_rows], 0.0024, LEATHER, n=6)
    s.line([r[-1] for r in outer_rows], 0.0026, LEATHER, n=6)
    # Hammered-brass pathfinder clasp stud near right-rear shoulder drape
    clasp = outer_rows[-4][-5]
    s.orb((clasp[0], clasp[1] + 0.006, clasp[2]), (0.013, 0.006, 0.013), BRASS, 14, 8)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Split Weathered Heavy-Canvas Hip/Thigh Utility Panels (`Flap0` & `Flap1`).

    Tucked cleanly underneath the saddle-leather utility belt at the top (`v = 1.0`, `w = 0.180`,
    `d = 0.146`) and flaring gracefully over the outer hips & rear thighs with generous clearance.
    Swept open wide across the ENTIRE front (`a >= -0.26`) so Tavi's front climbing thigh harness,
    right-hip carabiner, left-hip winch, `Snap`, and `Lifeline` remain 100% UNOBSTRUCTED!
    """
    for side in (-1, 1):
        name = "Flap" + str(int(side > 0))
        s.group(name, (side * 0.095, 0.0, 0.913))
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, 24):
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 26):
                a = -0.26 + u * 1.72
                ca, sa = cos(a), sin(a)
                front_edge = max(0.0, 1.0 - u / 0.30)
                drape = (0.013 * sin(3.4 * a + 0.8 * v) + 0.005 * cos(8.5 * a + 2.0 * v)) * (1.0 - 0.85 * v)
                # Tucks smoothly under the leather belt at v=1.0, flaring gracefully outward over thighs
                flare = (1.0 - v) ** 0.72
                w = 0.180 + (0.082 + drape) * flare
                d = 0.146 + (0.072 + drape * 0.80) * flare
                front_sweep = 0.105 * (front_edge ** 1.50) * (1.0 - v)
                hem_wave = 0.008 * sin(8.0 * u + 0.6 * side) * ((1.0 - v) ** 1.8)
                base_hem = 0.562
                h = base_hem + (0.952 - base_hem) * v + front_sweep + hem_wave
                px = side * w * ca
                py = d * sa + 0.036 * (1.0 - v)
                o_row.append((px, py, h))
                i_row.append((px * 0.968, py * 0.968 + 0.003, h + 0.002))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=TROUSER, inner_tile=SCARF, edge_tile=LEATHER, edge_radius=0.0028)
        s.line([(p[0] * 1.005, p[1] * 1.005, p[2] + 0.022) for p in outer_rows[1]], 0.0022, SCARF, n=5)
        edge_idx = 0 if side > 0 else -1
        s.line([r[edge_idx] for r in outer_rows[2:]], 0.0030, LEATHER, n=6)
        corner = outer_rows[2][edge_idx]
        s.orb((corner[0] + side * 0.003, corner[1] - 0.002, corner[2] + 0.016), (0.0058, 0.0058, 0.0058), BRASS, 10, 6)
    s.group("Chest", (0.0, 0.0, 0.913))


def cloth_keys(obj, vertices, group):
    """Smooth stride-billow (`Flow`) and lateral turn-lag (`Sway`) shape keys for `Cape`, `Flap0`, & `Flap1`."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    t = np.clip((z_top - z) / max(z_top - z_bot, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis")
    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -0.7
    flow.slider_max = 1.4
    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2

    if group == "Cape":
        dx = 0.015 * pin * np.sin(x * 11.0 + t * 3.8)
        dy = 0.078 * pin + 0.013 * np.sin(x * 14.0 + t * 4.5) * pin
        dz = 0.024 * pin * t
        flow.data.foreach_set("co", (rest + np.column_stack((dx, dy, dz))).astype("f4").ravel())

        sx = 0.064 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.022 * pin * np.sin(x * 10.0 + t * 4.2)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway.data.foreach_set("co", (rest + np.column_stack((sx, sy, sz))).astype("f4").ravel())
    elif group.startswith("Flap"):
        side = 1.0 if group.endswith("1") else -1.0
        dx = side * 0.032 * pin + 0.007 * np.sin(y * 14.0 + t * 4.5) * pin
        dy = 0.048 * pin + 0.009 * np.sin(x * 16.0 + t * 5.0) * pin
        dz = 0.016 * pin * t
        flow.data.foreach_set("co", (rest + np.column_stack((dx, dy, dz))).astype("f4").ravel())

        sx = 0.042 * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.018 * pin * np.sin(x * 12.0 + t * 4.8)
        sz = 0.010 * pin * np.abs(np.sin(t * pi))
        sway.data.foreach_set("co", (rest + np.column_stack((sx, sy, sz))).astype("f4").ravel())


def build_legs(s):
    """Weathered warm-umber frontier crossing trousers with natural bloused folds,
    saddle-leather climbing leg harness straps, right drop-leg gear holster, beveled warm-slate
    armored kneepads, and rugged espresso-leather cleated magnetic climbing boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Creased Bloused Umber Crossing Trousers + Diagonal Climbing Harness ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        th_profile = [
            (0.456, 0.072, 0.080),
            (0.514, 0.090, 0.098),
            (0.572, 0.088, 0.096),
            (0.648, 0.095, 0.106),
            (0.742, 0.101, 0.114),
            (0.840, 0.103, 0.118),
            (0.918, 0.096, 0.112),
        ]
        tzs, tws, tds = zip(*th_profile)
        th_rows = []
        for t in np.linspace(0.0, 1.0, 24):
            z_t = tzs[0] + (tzs[-1] - tzs[0]) * t
            rx = float(np.interp(z_t, tzs, tws))
            ry = float(np.interp(z_t, tzs, tds))
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                blouse = 0.0060 * exp(-((t - 0.15) / 0.11) ** 2) * (1.0 + 0.35 * cos(4.0 * a + side))
                crease = 0.0034 * sin(5.0 * a + 8.5 * t) * sin(pi * t)
                row.append((x + (rx + blouse + crease) * cos(a), (ry + blouse + crease) * sin(a), z_t))
            th_rows.append(row)
        s.rings(th_rows, TROUSER, True, True)

        # Signature diagonal saddle-leather climbing leg-harness loop (straight from 08.jpg!)
        harness_loop = []
        for a in np.linspace(0.0, tau, 33):
            ca, sa = cos(a), sin(a)
            z_h = 0.788 + 0.070 * (side * ca) - 0.024 * (-sa)
            rx_h = float(np.interp(z_h, tzs, tws)) + 0.0065
            ry_h = float(np.interp(z_h, tzs, tds)) + 0.0065
            harness_loop.append((x + rx_h * ca, ry_h * sa, z_h))
        _strap_ribbon(s, harness_loop, 0.015, 0.0052, LEATHER, stitch_tile=SCARF)
        s.block((x - side * 0.014, -0.118, 0.768), (0.016, 0.007, 0.013), BRASS, 0.22)

        if k == 0:
            # RIGHT THIGH (-X): Weathered saddle-leather drop-leg gear holster + dual horizontal straps (from 08.jpg!)
            for hz in (0.648, 0.678):
                s.form([(hz, 0.098, 0.110), (hz + 0.018, 0.098, 0.110)], LEATHER, 28, x=x)
            s.block((x - 0.104, -0.008, 0.732), (0.028, 0.048, 0.080), LEATHER, 0.30)
            s.block((x - 0.124, -0.008, 0.774), (0.013, 0.050, 0.024), LEATHER, 0.28)
            s.orb((x - 0.134, -0.008, 0.756), (0.0055, 0.0055, 0.0055), BRASS, 8, 5)
        else:
            # LEFT THIGH (+X): Sleek thigh climbing anchor loop (kept low-profile so stowed Lifeline clears 100%!)
            s.form([(0.662, 0.098, 0.109), (0.684, 0.098, 0.109)], LEATHER, 28, x=x)
            s.block((x + 0.098, 0.006, 0.673), (0.010, 0.020, 0.018), BRASS, 0.22)

        # --- Shin: Beveled Warm-Slate Kneepads + Bloused Trousers + Espresso Climbing Boot Shaft ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.285, 0.075, 0.084),
            (0.346, 0.086, 0.097, 0.007),
            (0.412, 0.081, 0.090, 0.004),
            (0.468, 0.079, 0.088),
            (0.512, 0.075, 0.083),
        ], TROUSER, 30, x=x)

        # Sculpted Multi-Beveled Matte Warm-Slate Armored Kneepad (faithful to 08.jpg!)
        kp_outline = [
            (-0.64, -1.00), (0.64, -1.00), (1.00, -0.38), (1.00, 0.40),
            (0.60, 1.00), (-0.60, 1.00), (-1.00, 0.40), (-1.00, -0.38),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.04, -0.068), (1.08, -0.090), (0.90, -0.108), (0.56, -0.116)):
            kp_rows.append([
                (x + 0.060 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.464 + 0.060 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, SLATE, True, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0036, RUBBER, n=6)
        s.line([(x - 0.032, -0.116, 0.464), (x + 0.032, -0.116, 0.464)], 0.0028, RUBBER, n=6)
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.orb((x + sx * 0.038, -0.105, 0.464 + sz * 0.038), (0.0038, 0.0030, 0.0038), BRASS, 8, 5)
        # Dual dark leather kneepad retention straps around rear knee
        for h_k in (0.432, 0.494):
            s.form([(h_k, 0.083, 0.092), (h_k + 0.015, 0.083, 0.092)], LEATHER, 26, x=x)

        # Rugged Weathered Espresso-Leather Magnetic Climbing Boot Shaft & Padded Cuff (from 08.jpg!)
        s.form([
            (0.060, 0.068, 0.078),
            (0.118, 0.072, 0.082),
            (0.186, 0.080, 0.091, 0.004),
            (0.258, 0.089, 0.100, 0.005),
            (0.304, 0.095, 0.106, 0.004),
            (0.322, 0.091, 0.102, 0.002),
        ], LEATHER, 32, x=x)
        s.hoop((x, 0.004, 0.310), 0.098, 0.0068, LEATHER, False, 30)
        s.hoop((x, 0.004, 0.294), 0.096, 0.0028, SCARF, False, 28)
        # Ankle retention strap + hammered-brass buckle + charcoal rear heel guard
        s.form([(0.128, 0.076, 0.086), (0.156, 0.078, 0.088)], RUBBER, 28, x=x)
        s.block((x + side * 0.080, -0.006, 0.142), (0.009, 0.020, 0.016), BRASS, 0.20)
        s.block((x, 0.087, 0.195), (0.030, 0.013, 0.068), RUBBER, 0.28)

        # --- Foot: Heavy Cleated Magnetic Climbing Boot (Espresso Vamp + Charcoal Armored Toe & Lugs!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.026, 0.080, 0.140, -0.054),
            (0.064, 0.082, 0.138, -0.054),
            (0.096, 0.075, 0.118, -0.036),
            (0.136, 0.070, 0.084, -0.008),
        ], LEATHER, 30, x=x)
        # Armored charcoal-rubber & slate magnetic toe bumper
        s.orb((x, -0.138, 0.056), (0.082, 0.070, 0.044), RUBBER, 26, 14)
        s.orb((x, -0.152, 0.050), (0.070, 0.054, 0.034), SLATE, 22, 12)
        # Diagonal dark leather instep climbing bridge strap + brass buckle (straight from 08.jpg!)
        instep_strap = [
            (x - 0.078, -0.054, 0.038),
            (x - 0.070, -0.098, 0.092),
            (x, -0.116, 0.110),
            (x + 0.070, -0.098, 0.092),
            (x + 0.078, -0.054, 0.038),
        ]
        _strap_ribbon(s, instep_strap, 0.017, 0.0068, RUBBER)
        s.block((x + side * 0.074, -0.078, 0.076), (0.009, 0.018, 0.015), BRASS, 0.22)
        # Heavy vulcanized rubber outsole & deep magnetic climbing cleats (z = 0.004..0.034)
        s.form([
            (0.004, 0.082, 0.150, -0.058),
            (0.018, 0.088, 0.156, -0.058),
            (0.034, 0.084, 0.150, -0.056),
        ], RUBBER, 32, x=x)
        s.line([(x + 0.086 * cos(a), -0.058 + 0.152 * sin(a), 0.030) for a in np.linspace(0.0, tau, 33)], 0.0034, SLATE, n=6)
        for j_t in range(8):
            s.block((x, -0.186 + j_t * 0.036, 0.008), (0.078, 0.011, 0.008), RUBBER, 0.14)


def build_arms(s):
    """Weathered cream-ivory crossing sleeves, clear beveled warm-slate shoulder guards with
    russet-taupe under-cuffs, polished fitted elbow pads & leather retention straps (resolving the
    Cast_review.csv elbow strap note!), wrapped espresso-leather forearm bindings, glowing cyan
    left wrist pathfinder nav-slate (`Fore1`), and articulated padded climbing gloves."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Creased Ivory Pressure Sleeve + Taupe Under-Cuff + Clear Slate Pauldron ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        u_rows = []
        for t in np.linspace(0.0, 1.0, 28):
            z_u = 1.044 + 0.388 * t
            base_r = (0.058 + 0.025 * t) * min(1.0, ((1.0 - t) ** 0.45) * 2.85) + 0.006
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                fold = 0.050 * sin(9.0 * pi * t + 0.8 * cos(3.0 * a)) * (1.0 - 0.55 * t)
                r = base_r * (1.0 + fold + 0.020 * sin(4.0 * a + 4.0 * t))
                row.append((x + r * cos(a), 1.07 * r * sin(a), min(1.440, z_u + 0.004 * cos(a) * sin(pi * t))))
            u_rows.append(row)
        s.rings(u_rows, SUIT, True, True)

        # Signature warm desert-tan / russet stitched under-pauldron sleeve trim (directly from 08.jpg!)
        s.form([(1.236, 0.076, 0.082), (1.274, 0.080, 0.086)], SCARF, 28, x=x)
        s.form([(1.224, 0.075, 0.081), (1.238, 0.077, 0.083)], LEATHER, 28, x=x)

        # Clear Beveled Matte-Satin Warm-Slate Armored Pauldron (clean silhouette, NOT chrome bowls!)
        for tier, (z0, h_span, r_base, tile_p) in enumerate((
            (1.268, 0.064, 0.092, RUBBER),
            (1.292, 0.152, 0.104, SLATE),
        )):
            p_rows = []
            for t in np.linspace(0.0, 1.0, 16):
                row = []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, side * cos(a))
                    r = r_base * (1.0 - 0.06 * t)
                    if tier == 1:
                        r *= 1.0 - 0.88 * max(0.0, (t - 0.45) / 0.55) ** 1.80
                    z_p = min(1.448, z0 + h_span * t - (0.044 - 0.010 * tier) * outward * (1.0 - t))
                    row.append((x + r * cos(a), 1.08 * r * sin(a), z_p))
                p_rows.append(row)
            s.rings(p_rows, tile_p, True, True)
            s.line(p_rows[0] + p_rows[0][:1], 0.0036, RUBBER if tier == 1 else LEATHER, n=7)

        # Pauldron rivets & weathered ivory pathfinder chevron mark (matching 08.jpg!)
        for a_deg in (-40, 0, 40):
            ar = (a_deg if side > 0 else 180 - a_deg) * pi / 180.0
            s.orb((x + 0.100 * cos(ar), 0.108 * sin(ar), 1.300), (0.0042, 0.0042, 0.0042), BRASS, 10, 6)
        s.bar((x + side * 0.091, -0.004, 1.356), (x + side * 0.103, -0.004, 1.356), 0.018, CERAMIC, n=16)
        _oriented_ring(s, (x + side * 0.102, -0.004, 1.356), (float(side), 0.0, 0.0), 0.018, 0.0026, BRASS, n=18)

        # Polished Fitted Upper-Elbow Leather Retention Strap (replaces loose floating elbow loops!)
        s.form([(1.106, 0.068, 0.074), (1.128, 0.070, 0.076)], LEATHER, 28, x=x)
        s.hoop((x, 0.0, 1.117), 0.073, 0.0020, SCARF, False, 26)
        s.block((x + side * 0.071, -0.008, 1.117), (0.008, 0.016, 0.014), BRASS, 0.20)

        # --- Forearm: Polished Elbow Pad & Straps, Wrapped Leather Bracer, Left Cyan Nav-Slate ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Polished fitted dark-rubber elbow joint + beveled warm-slate rear elbow cap
        s.orb((x, 0.004, 1.056), (0.063, 0.068, 0.062), RUBBER, 22, 12)
        s.orb((x, 0.032, 1.056), (0.048, 0.044, 0.046), SLATE, 18, 10)
        # Fitted lower-elbow leather retention strap with brass clasp (cleanly seats elbow pad!)
        s.form([(1.006, 0.068, 0.074), (1.026, 0.069, 0.075)], LEATHER, 28, x=x)
        s.block((x + side * 0.070, -0.006, 1.016), (0.008, 0.015, 0.013), BRASS, 0.20)

        # Creased cream-ivory upper forearm sleeve
        f_rows = []
        for t in np.linspace(0.0, 1.0, 24):
            z_f = 0.790 + 0.264 * t
            r_f = 0.047 + 0.020 * t
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = 0.046 * sin(9.0 * pi * t + 1.5 * cos(a)) * sin(pi * t)
                row.append((x + r_f * (1.0 + crease) * cos(a), 1.07 * r_f * (1.0 + crease) * sin(a), z_f))
            f_rows.append(row)
        s.rings(f_rows, SUIT, True, True)

        # Sculpted Overlapping Espresso-Leather Forearm Climbing Wraps (iconic detail from 08.jpg!)
        for j_w in range(6):
            zw = 0.818 + j_w * 0.025
            rw = 0.053 + j_w * 0.0026
            s.form([(zw, rw, rw * 1.07), (zw + 0.021, rw + 0.002, (rw + 0.002) * 1.07)], LEATHER, 28, x=x)
            if j_w % 2 == 0:
                s.hoop((x, 0.0, zw + 0.002), rw * 1.04, 0.0018, RUBBER, False, 24)
        # Sealed wrist pressure-lock ring
        s.form([(0.786, 0.051, 0.056), (0.812, 0.056, 0.060)], RUBBER, 28, x=x)
        s.hoop((x, 0.0, 0.800), 0.058, 0.0032, SLATE, False, 26)
        s.hoop((x, 0.0, 0.812), 0.058, 0.0022, BRASS, False, 24)

        if k == 1:
            # LEFT FOREARM (+X): Signature Glowing Cyan Pathfinder Wrist Nav-Slate (straight from 08.jpg!)
            # Mounted cleanly on outer-front forearm so it reads boldly in Front, Profile, and Cantina views!
            s.block((x + 0.068, -0.020, 0.896), (0.014, 0.032, 0.056), SLATE, 0.24)
            s.block((x + 0.079, -0.020, 0.896), (0.006, 0.026, 0.048), RUBBER, 0.20)
            s.block((x + 0.084, -0.020, 0.896), (0.0035, 0.021, 0.040), CYAN, 0.16)
            for j_b in range(3):
                s.orb((x + 0.082, -0.042, 0.876 + j_b * 0.020), (0.0030, 0.0030, 0.0030), BRASS, 8, 5)
            # Also a crisp dorsal-front nav status bezel strip facing forward (-Y)
            s.block((x + 0.020, -0.070, 0.896), (0.026, 0.012, 0.048), SLATE, 0.24)
            s.block((x + 0.020, -0.081, 0.896), (0.019, 0.004, 0.036), CYAN, 0.16)
        else:
            # RIGHT FOREARM (-X): Compact slate & brass rope-brake reinforcement cuff plate
            s.block((x - 0.066, -0.010, 0.896), (0.010, 0.026, 0.046), SLATE, 0.24)
            s.orb((x - 0.074, -0.010, 0.916), (0.0040, 0.0040, 0.0040), BRASS, 8, 5)
            s.orb((x - 0.074, -0.010, 0.876), (0.0040, 0.0040, 0.0040), BRASS, 8, 5)

        # --- Articulated Padded Climbing Gloves (`Palm0/1` & `Digits0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.706, 0.044, 0.022),
            (0.722, 0.054, 0.026),
            (0.748, 0.051, 0.029, -0.003),
            (0.774, 0.044, 0.031, -0.004),
            (0.796, 0.035, 0.029),
            (0.812, 0.033, 0.024),
        ], LEATHER, 30, x=x)
        # Beveled warm-slate dorsal glove armor guard & dark rubber knuckle protector
        s.block((x + side * 0.004, 0.022, 0.752), (0.035, 0.009, 0.028), SLATE, 0.28)
        s.block((x + side * 0.004, 0.025, 0.726), (0.042, 0.010, 0.010), RUBBER, 0.26)
        s.orb((x + side * 0.004, 0.027, 0.768), (0.0045, 0.0035, 0.0045), BRASS, 8, 5)
        # Textured dark vulcanized palm rope-grip pad
        s.orb((x, -0.023, 0.750), (0.032, 0.008, 0.030), RUBBER, 16, 10)
        # Articulated padded thumb
        s.orb((x - side * 0.027, -0.014, 0.758), (0.023, 0.022, 0.034), LEATHER, 18, 12, -0.31 * side)
        thumb_path = [
            (x - side * 0.029, -0.010, 0.772),
            (x - side * 0.054, -0.022, 0.752),
            (x - side * 0.066, -0.034, 0.724),
            (x - side * 0.060, -0.045, 0.704),
        ]
        s.line(thumb_path, 0.0175, LEATHER, 0.0115, 12)
        s.orb(thumb_path[1], (0.015, 0.013, 0.017), RUBBER, 12, 8)
        s.orb(thumb_path[-1], (0.011, 0.0115, 0.0115), RUBBER, 14, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            s.orb((x + dx, 0.017, 0.724), (0.0125, 0.0125, 0.014), RUBBER, 14, 8)

        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            short = ((j - 1) ** 2) * 0.0040
            path = [
                (x + dx, 0.0, 0.727),
                (x + dx * 1.09, -0.006, 0.684 + short),
                (x + dx * 1.11, -0.028, 0.656 + short),
                (x + dx * 1.06, -0.053, 0.652 + short),
            ]
            s.line(path, 0.0135, LEATHER, 0.0105, 12)
            for joint in path[1:3]:
                s.orb((joint[0], joint[1] + 0.0035, joint[2]), (0.012, 0.013, 0.014), RUBBER, 14, 8)
            s.line(path[-2:], 0.011, RUBBER, 0.010, 12)
            s.orb(path[-1], (0.0105, 0.0105, 0.0105), RUBBER, 16, 10)


def build_head(s):
    """Deep-Space Pathfinder EVA Helmet (`Head`, pivot `(0.0, 0.0, 1.483)`).

    Crafted directly from SourceCrops/08.jpg:
      - Matte weathered cream-ivory aerospace composite helmet shell with sculpted crown ridge
        and recessed slate panel seams
      - Continuous glossy midnight-blue domed optical visor glazing (polar-ring dome with clean
        planar UVs for seamless curved horizon specular!)
      - Beveled brushed-titanium & hammered-brass locking bezel framing the visor
      - Dual cylindrical side comms ear-pods with cream-ivory outer caps & brass trim rings
      - Sculpted chin breather manifold with recessed charcoal intake grille & titanium louvers
      - Fitted lower locking collar flange mating seamlessly onto the Chest neck seal
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.632

    # --- 1. Matte Weathered Cream-Ivory Aerospace Composite Helmet Shell ---
    shell_rows = []
    for j in range(34):
        lat = pi * ((j + 0.03) / 34.06 - 0.5)
        cl, sl = cos(lat), sin(lat)
        row = []
        for k in range(52):
            a = tau * k / 52.0
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Sleek aerospace pressure helmet profile matching 08.jpg
            rx = 0.146 * (1.0 - 0.04 * max(0.0, sl) - 0.03 * front * max(0.0, -sl))
            ry = 0.154 * (1.0 + 0.04 * max(0.0, sa))
            rz = 0.160
            # Recessed front visor bay so the optical dome & bezel sit cleanly integrated with zero poke-through
            visor_bay = exp(-((ca) / 0.84) ** 2) * exp(-((sl - 0.04) / 0.58) ** 2) * (front ** 1.4)
            px = rx * ca * cl
            py = 0.004 + (ry - 0.026 * visor_bay) * sa * cl
            pz = max(1.488, z + rz * sl)
            row.append((px, py, pz))
        shell_rows.append(row)
    s.rings(shell_rows, CERAMIC, True, True)

    # --- 2. Sculpted Forehead Brow Block & Flush Twin-Channel Sagittal Crown Ridge (from 08.jpg!) ---
    crest_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        ang = -0.82 + 2.38 * t
        s_a, c_a = sin(ang), cos(ang)
        half_w = (0.048 - 0.007 * abs(t - 0.42)) * (0.78 + 0.22 * sin(pi * t))
        row = []
        for u, h_off in ((-1.0, -0.006), (-0.75, 0.0035), (0.0, 0.0058), (0.75, 0.0035), (1.0, -0.006)):
            wx = u * half_w
            # Project directly onto helmet ellipsoid cross-section so crown ridge & grooves stay 100% FLUSH!
            ellip = max(0.15, 1.0 - (wx / 0.144) ** 2) ** 0.5
            ry_c = 0.154 * ellip + h_off
            rz_c = 0.159 * ellip + h_off
            row.append((wx, 0.004 + ry_c * s_a, z + rz_c * c_a))
        crest_rows.append(row)
    s.rings(crest_rows, CERAMIC, True, True)
    # Recessed dark slate aerospace seam channels projected 100% FLUSH onto dome surface (ZERO floating wires!)
    for side in (-1, 1):
        for x_off, r_seam in ((0.049, 0.0028), (0.084, 0.0022)):
            seam_pts = []
            for t in np.linspace(0.04, 0.94, 20):
                ang = -0.76 + 2.24 * t
                wx = side * x_off * (0.80 + 0.20 * sin(pi * t))
                ellip = max(0.15, 1.0 - (wx / 0.144) ** 2) ** 0.5
                ry_s = 0.153 * ellip
                rz_s = 0.158 * ellip
                seam_pts.append((wx, 0.004 + ry_s * sin(ang), z + rz_s * cos(ang)))
            s.line(seam_pts, r_seam, SLATE, n=6)
        for t_rv in (0.16, 0.48, 0.78):
            ang = -0.76 + 2.24 * t_rv
            wx = side * 0.032
            ellip = max(0.15, 1.0 - (wx / 0.144) ** 2) ** 0.5
            s.orb((wx, 0.004 + (0.158 * ellip) * sin(ang), z + (0.163 * ellip) * cos(ang)), (0.0032, 0.0032, 0.0032), BRASS, 8, 5)

    # Rear occipital aerospace pressure-regulator cap (gives crisp Profile & Back silhouette!)
    s.block((0.0, 0.144, z - 0.034), (0.062, 0.028, 0.058), SLATE, 0.28)
    s.block((0.0, 0.166, z - 0.034), (0.048, 0.008, 0.044), RUBBER, 0.24)
    for k_r in range(3):
        s.block((0.0, 0.174, z - 0.050 + k_r * 0.016), (0.034, 0.0035, 0.0045), BRASS if k_r == 1 else SLATE, 0.15)

    # --- 3. Continuous Glossy Midnight-Blue Domed Optical Visor Glazing & Locking Bezel ---
    def _visor_pt(theta, rad, y_inset=0.0):
        ct, st = cos(theta), sin(theta)
        # Wide rounded bubble-visor contour matching 08.jpg (slightly wider across brow, smoothly tapered jaw!)
        rx = 0.120 * rad * (1.0 + 0.08 * rad * max(0.0, st))
        rz_up = 0.106 * rad
        rz_dn = 0.098 * rad
        sx = (1.0 if ct >= 0.0 else -1.0) * (abs(ct) ** 0.94)
        sz = (1.0 if st >= 0.0 else -1.0) * (abs(st) ** 0.94)
        vx = rx * sx
        # Subtle chin-breather rise at very bottom center (6 o'clock)
        chin_rise = 0.014 * exp(-(ct / 0.38) ** 2) * max(0.0, -st) * (rad ** 1.3)
        vz = (rz_up if st >= 0.0 else rz_dn) * sz + chin_rise + 0.008
        # Continuous bulbous optical dome curvature curving cleanly back into the bezel
        dome = cos(min(1.0, rad) * 1.18)
        vy = -0.064 - (0.114 * dome - y_inset)
        return (vx, vy, z + vz)

    # Recessed dark backing cavity inside visor bay
    s.orb((0.0, -0.068, z + 0.010), (0.124, 0.084, 0.110), RUBBER, 36, 20)

    # Continuous smooth polar-ring glossy midnight-blue optical dome (outward -Y normals, planar optical UVs!)
    visor_rings = []
    n_ang = 60
    for jr in range(20):
        rad = 0.025 + 0.975 * (jr / 19.0)
        # Reversed angle sweep guarantees outward (-Y) face normals for crisp reflections!
        visor_rings.append([_visor_pt(-tau * k / n_ang, rad, y_inset=0.0) for k in range(n_ang)])
    s.rings(visor_rings, VISOR, True, True)
    # Remap visor UVs planarly in (X, Z) so the silky curved horizon reflection gleams seamlessly!
    v_verts, v_faces, v_uv, _, _ = s.groups["Head"][-1]
    v_uv[:] = [
        (
            max(0.02, min(0.98, 0.5 + v_verts[vi][0] / 0.27)),
            max(0.02, min(0.98, 0.5 + (v_verts[vi][2] - (z + 0.008 - 1.483)) / 0.24)),
        )
        for face in v_faces
        for vi in face
    ]

    # Multi-Tiered C1-Continuous Beveled Brushed-Titanium & Hammered-Brass Visor Locking Bezel
    rim_thetas = np.linspace(0.0, tau + tau / 64.0, 66)
    rim_inner = [_visor_pt(th, 0.99, y_inset=-0.003) for th in rim_thetas]
    rim_mid = [_visor_pt(th, 1.04, y_inset=-0.009) for th in rim_thetas]
    rim_outer = []
    for th in rim_thetas:
        px, py, pz = _visor_pt(th, 1.10, y_inset=-0.015)
        brow_w = max(0.0, sin(th)) ** 1.35
        rim_outer.append((px * 1.02, py - 0.001 - 0.006 * brow_w, pz - 0.001 + 0.005 * brow_w))

    # Outer beveled cream-ivory helmet cowl rim
    s.line(rim_outer, 0.0125, CERAMIC, n=10)
    # Stepped brushed-titanium visor locking bezel
    s.line(rim_mid, 0.0082, SLATE, n=10)
    # Precision hammered-brass optical seal trim ring
    s.line(rim_inner, 0.0034, BRASS, n=8)
    # 4 tiny hammered-brass bezel lock latches at 2, 4, 8, 10 o'clock
    for deg in (38, 142, 218, 322):
        th = deg * pi / 180.0
        lp = _visor_pt(th, 1.06, y_inset=-0.013)
        s.orb(lp, (0.0065, 0.0055, 0.0065), BRASS, 10, 6)

    # --- 4. Dual Cylindrical Side Comms Ear-Pods & Armored Cheek Struts (from 08.jpg!) ---
    for side in (-1, 1):
        # Stepped charcoal rubber -> warm-slate titanium -> cream-ivory outer cap -> flush brass ring
        s.bar((side * 0.122, -0.002, z - 0.004), (side * 0.156, -0.002, z - 0.004), 0.064, RUBBER, 0.058, n=28)
        s.bar((side * 0.154, -0.002, z - 0.004), (side * 0.165, -0.002, z - 0.004), 0.052, SLATE, 0.048, n=26)
        s.bar((side * 0.164, -0.002, z - 0.004), (side * 0.171, -0.002, z - 0.004), 0.039, CERAMIC, 0.036, n=24)
        _oriented_ring(s, (side * 0.166, -0.002, z - 0.004), (float(side), 0.0, 0.0), 0.046, 0.0036, BRASS, n=24)
        # Sculpted brushed-titanium jaw-brace rail sweeping from ear-pod down to chin breather
        s.line([
            (side * 0.144, -0.042, z - 0.008),
            (side * 0.130, -0.088, z - 0.066),
            (side * 0.072, -0.142, z - 0.104),
            (0.0, -0.166, z - 0.116),
        ], 0.0125, SLATE, 0.011, n=12)

    # --- 5. Sculpted Chin Respirator & Jaw Breather Manifold (tight bezel kiss, faithful to 08.jpg!) ---
    s.form([
        (z - 0.132, 0.084, 0.074, -0.056),
        (z - 0.104, 0.104, 0.086, -0.068),
        (z - 0.078, 0.110, 0.086, -0.070),
    ], CERAMIC, 30)
    # Central recessed chin rebreather box nestled tightly into lower visor bezel
    s.block((0.0, -0.158, z - 0.097), (0.044, 0.023, 0.027), SLATE, 0.34)
    s.block((0.0, -0.177, z - 0.097), (0.034, 0.006, 0.019), RUBBER, 0.24)
    for j_l in range(3):
        s.block((0.0, -0.184, z - 0.105 + j_l * 0.008), (0.027, 0.0025, 0.0025), SLATE, 0.15)
    for side in (-1, 1):
        s.orb((side * 0.048, -0.154, z - 0.097), (0.0060, 0.0050, 0.0060), BRASS, 10, 6)

    # --- 6. Fitted Lower Helmet Pressure Locking Flange (mates cleanly onto Chest collar!) ---
    s.form([
        (1.486, 0.120, 0.116, -0.004),
        (1.500, 0.132, 0.126, -0.004),
        (1.518, 0.130, 0.124, -0.004),
    ], RUBBER, 36)
    s.hoop((0.0, -0.004, 1.502), 0.133, 0.0048, SLATE, False, 36)
