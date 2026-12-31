"""45 · Captain Peregrine ("The Avian Astro-Pilot") — Wave 2 Rebuild.

Team 3 — Studio Vespera:
- Proud sculpted peregrine-falcon head with 3-tier layered curved 3D crown, nape & cheek plumage
- Hooked aquiline striated-keratin upper beak (Head) + articulated speaking lower beak mandible
  placed in the Lips group (pivot (0, -0.145, 1.624)) with dark recessed inner buccal cavity
  so speech visibly opens & articulates the avian beak cleanly (zero human mouth!)
- Precision twin-sun aged-brass & dark-steel optical filter astro-pilot goggles with reflective
  tinted glass lenses, glowing cyan twin-sun filter rings, leather head strap & ear filter pods,
  paired with sharp tracking amber-gold/cyan avian irises in Gaze (exact pivot Z = 1.665)
- Tailored ivory astro-pilot flight suit with dark ribbed side gussets, weathered saddle-brown
  leather harness, quick-release steel buckles, chest telemetry, oxygen hose & dorsal flight pack
  with tall vertical comms antenna
- Flowing double-sided weathered rust-ochre aviator scarf in Cape (pivot (0, 0.13, 1.38)) and
  flowing split flight-coat tails + 12 layered sculpted 3D fanned raptor tail feathers in
  Flap0/Flap1 (pivots (±0.095, 0, 0.913)) with custom Flow/Sway cloth_keys() — ZERO leg clipping
- Brushed-steel shoulder pauldrons, weathered leather forearm gauntlets with sculpted 3D feathered
  wing-vane bracer plumes, left-wrist glowing cyan nav-chronometer, and scaled fingerless-gloved
  avian hands with curved dark-keratin claws
- Flight trousers with thigh harness & cargo pouches, brushed-steel knee pads, true digitigrade
  feathered-to-scaled avian shins with ribbed steel ankle greaves, and grounded articulated
  three-forward + one-rear curved raptor talons (Foot0/Foot1)
- Paired with 2048x1536 photorealistic PBR textures (v45_albedo.png, v45_normal.png, v45_orm.png)

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2 AND local build_voyager_local.py).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v45.py (2048x1536, 4x3 grid of 512px tiles)
FLIGHT_SUIT = 0     # Off-white / warm ivory aerospace canvas flight suit
PLUMAGE_LIGHT = 1   # Cream-ochre / golden-buff raptor crown, cheek & neck feathers
BRASS = 2           # Aged aviator brass / bronze-copper goggle rims, buckles & rivets
PLUMAGE_DARK = 3    # Slate-brown / chestnut barred falcon flight, bracer & tail feathers
SIGNAL = 4          # Emissive twin-sun ice-cyan optical filter & wrist nav dial
STEEL = 5           # Brushed aerospace slate-titanium (pauldrons, knees, greaves, pack)
DARK_TRIM = 6       # Deep charcoal ribbed gussets, dark keratin claws, goggle cup & throat
LEATHER = 7         # Weathered saddle-brown aviator leather (harness, belt, pouches, gauntlets)
KERATIN_BEAK = 8    # Striated warm-ochre to dark-horn falcon beak keratin
GLASS = 9           # Reflective twin-sun tinted dark-teal optical filter glass
AVIAN_SCALES = 10   # Scutellate golden-ochre avian tarsus, toe & hand scales
SCARF_CLOTH = 11    # Weathered rust-ochre woven aviator scarf & coat-tail lining

PALETTE = "dad3c4 e2cca0 bd9150 856544 5ce8ff"
FINISH = ["75808b", "242830", "68442c", "9e7d4f", "16485a", "bd9454", "914d31"]
SURFACE_KINDS = {
    0: "canvas",
    1: "cloth",
    2: "brass",
    3: "cloth",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "skin",
    9: "glass",
    10: "scales",
    11: "cloth",
}

EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.624 # Upper jaw hinge line so Lips scale.y cleanly opens lower beak downward


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0026):
    """Build a double-sided cloth sheet with genuine thickness and optional hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a crisp flat beveled leather strap along a 3D path (guaranteed outward winding)."""
    pts = [Vector(p) for p in path]
    rows = []
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x, p.y, 0.0))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent))
        if outward.length < 1e-4:
            outward = tangent.orthogonal()
        outward = outward.normalized()
        across = tangent.cross(outward).normalized()
        # Right-handed frame (outward, across, tangent) => outward x across = tangent
        sec = []
        for u, v in (
            (1.0, -0.55), (0.82, -1.0), (-0.82, -1.0), (-1.0, -0.55),
            (-1.0, 0.55), (-0.82, 1.0), (0.82, 1.0), (1.0, 0.55),
        ):
            sec.append(tuple(p + across * (u * half_w) + outward * (v * half_t)))
        rows.append(sec)
    s.rings(rows, tile, True, True)
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0013, stitch_tile, n=5)


def _feather(s, spine_pts, base_w, max_w, thick, vane_dir, tile,
             rachis_tile=None, steps=14, ring_n=10, camber=0.18):
    """Loft a graceful cambered 3D avian feather plume with raised rachis & tapered ovate vane.

    Uses a right-handed local frame (u_vec, v_vec, tang) so outward normals are guaranteed.
    """
    vdir = Vector(vane_dir).normalized()
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    rachis_pts = []

    for j, p in enumerate(pts):
        t = j / (steps - 1)
        p0 = pts[max(0, j - 1)]
        p1 = pts[min(steps - 1, j + 1)]
        tang = (p1 - p0).normalized()
        u_vec = vdir - tang * vdir.dot(tang)
        if u_vec.length < 1e-5:
            u_vec = tang.orthogonal()
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()  # u_vec x v_vec == +tang (right-handed outward!)

        # Ovate raptor feather width profile: swells early, tapers to a crisp pointed tip
        env = sin(pi * (t ** 0.72)) ** 0.68
        w = max(0.0009, base_w * (1.0 - t) ** 1.4 + max_w * env)
        h = max(0.0006, thick * (1.0 - 0.78 * (t ** 1.1)) * (0.45 + 0.55 * sin(pi * max(0.04, t)) ** 0.45))

        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            # Subtle raised central shaft (rachis) + natural aerodynamic vane camber
            shaft_bump = 0.45 * h * exp(-((ca / 0.28) ** 2)) * (1.0 - 0.7 * t)
            vane_cup = -camber * w * (ca * ca) * (0.3 + 0.7 * sin(pi * t))
            off_u = w * ca
            off_v = (h * (0.55 + 0.45 * (1.0 - ca * ca)) + shaft_bump) * sa + vane_cup
            ring.append(tuple(p + u_vec * off_u + v_vec * off_v))
        rows.append(ring)
        rachis_pts.append(tuple(p + v_vec * (h * 0.95)))

    # Close cleanly at pointed feather tip
    tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.0025
    rows.append([tuple(tip) for _ in range(ring_n)])
    s.rings(rows, tile, True, True)
    if rachis_tile is not None:
        s.line(rachis_pts[:-1], max(thick * 0.42, 0.0014), rachis_tile, 0.0007, n=5)


def _curved_claw(s, pts, base_r, tip_r=0.0012, tile=DARK_TRIM, steps=12, ring_n=8):
    """Loft a sharp, laterally compressed curved raptor talon/claw with outward normals."""
    c_pts = [_bezier(pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    for j, p in enumerate(c_pts):
        t = j / (steps - 1)
        p0 = c_pts[max(0, j - 1)]
        p1 = c_pts[min(steps - 1, j + 1)]
        tang = (p1 - p0).normalized()
        up = Vector((0.0, 0.0, 1.0))
        u_vec = up.cross(tang)
        if u_vec.length < 1e-4:
            u_vec = Vector((1.0, 0.0, 0.0))
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()
        r = base_r * ((1.0 - t) ** 0.78) + tip_r * t
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            # Laterally compressed sharp dorsal ridge & concave underside like a real hawk talon
            rx = r * 0.74
            rz = r * (1.18 if sa > 0 else 0.86)
            ring.append(tuple(p + u_vec * (rx * ca) + v_vec * (rz * sa)))
        rows.append(ring)
    tip = c_pts[-1] + (c_pts[-1] - c_pts[-2]).normalized() * 0.002
    rows.append([tuple(tip) for _ in range(ring_n)])
    s.rings(rows, tile, True, True)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Tailored ivory astro-pilot flight suit, weathered leather harness, oxygen hose & backpack."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Under-pelvis & lower hip seal (ivory flight-suit base)
    s.form([
        (0.768, 0.146, 0.114),
        (0.835, 0.162, 0.126),
        (0.915, 0.164, 0.128),
        (0.972, 0.156, 0.124),
    ], FLIGHT_SUIT, 32)

    # 2. Tailored athletic V-taper astro-pilot flight jacket/suit (ivory canvas with subtle pleats)
    torso_profile = [
        (0.955, 0.160, 0.128),
        (1.025, 0.150, 0.124),
        (1.105, 0.158, 0.129),
        (1.195, 0.178, 0.142),
        (1.285, 0.198, 0.148),
        (1.358, 0.204, 0.138),
        (1.406, 0.180, 0.116),
        (1.448, 0.116, 0.102),
    ]
    t_rows = []
    for z, rx, ry in torso_profile:
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle tailored chest fullness & natural flight-suit side taper
            pec = 0.008 * exp(-((z - 1.285) / 0.085) ** 2) * max(0.0, -sa) * (0.4 + 0.6 * abs(ca))
            crease = 0.0025 * sin(5.0 * a + z * 16.0) * (1.0 - abs(z - 1.18) * 2.0)
            row.append(((rx + crease) * ca, (ry + pec + crease) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, FLIGHT_SUIT, True, True)

    # Dark charcoal-slate ribbed stretch side-gusset panels along ribs/waist (signature detail in 45.jpg!)
    for side in (-1, 1):
        gusset_rows = []
        for v in np.linspace(0.0, 1.0, 14):
            z = 0.995 + 0.305 * v
            rx = 0.152 + 0.044 * (v ** 1.1)
            ry = 0.126 + 0.022 * v
            row = []
            for u in np.linspace(-0.46, 0.46, 12):
                ang = (0.0 if side > 0 else pi) + u
                row.append(((rx + 0.0035) * cos(ang), (ry + 0.0035) * sin(ang), z))
            gusset_rows.append(row if side > 0 else row[::-1])
        s.rings(gusset_rows, DARK_TRIM, True, False)

    # Center vertical flight-suit zipper placket & tailored princess seam lines
    s.line([
        (0.0, -0.130, 0.985),
        (0.0, -0.136, 1.105),
        (0.0, -0.152, 1.235),
        (0.0, -0.154, 1.320),
        (0.0, -0.126, 1.402),
    ], 0.0048, DARK_TRIM, n=7)
    s.line([
        (0.0, -0.134, 0.988),
        (0.0, -0.140, 1.105),
        (0.0, -0.156, 1.235),
        (0.0, -0.158, 1.320),
        (0.0, -0.130, 1.402),
    ], 0.0022, STEEL, n=6)
    for side in (-1, 1):
        s.line([
            (side * 0.054, -0.122, 0.995),
            (side * 0.068, -0.138, 1.150),
            (side * 0.088, -0.146, 1.300),
        ], 0.0026, DARK_TRIM, n=5)

    # 3. High padded ivory standing astro-pilot collar + brushed-steel neck-seal ring
    s.form([
        (1.404, 0.122, 0.114),
        (1.425, 0.118, 0.110),
        (1.454, 0.112, 0.106),
        (1.474, 0.106, 0.100),
        (1.480, 0.094, 0.090),
    ], FLIGHT_SUIT, 36)
    # Recessed dark inner collar seal & clean full-wrap leather base ring
    s.hoop((0.0, 0.0, 1.474), 0.104, 0.0042, STEEL, False, 32)
    s.form([
        (1.406, 0.126, 0.119),
        (1.418, 0.125, 0.118),
    ], LEATHER, 36)
    # Small brass front collar latch
    s.block((0.0, -0.110, 1.450), (0.018, 0.008, 0.014), BRASS, 0.25)

    # 4. Weathered Saddle-Brown Leather Pilot Harness (EXACT match to 45.jpg!)
    for side in (-1, 1):
        # Vertical shoulder-to-waist harness strap curving smoothly over chest, shoulder & into backpack
        v_strap = [
            (side * 0.086, -0.128, 0.992),
            (side * 0.094, -0.142, 1.115),
            (side * 0.100, -0.154, 1.245),
            (side * 0.108, -0.148, 1.335),
            (side * 0.124, -0.102, 1.410),
            (side * 0.128, 0.025, 1.442),
            (side * 0.112, 0.135, 1.395),
            (side * 0.105, 0.155, 1.195),
        ]
        _strap_ribbon(s, v_strap, 0.023, 0.0085, LEATHER, stitch_tile=BRASS)

        # Curved lower rib-cage stabilizer strap sweeping from vertical harness around outer ribs to backpack
        side_strap = [
            (side * 0.102, -0.152, 1.245),
            (side * 0.158, -0.114, 1.188),
            (side * 0.186, -0.025, 1.158),
            (side * 0.165, 0.095, 1.155),
            (side * 0.112, 0.152, 1.155),
        ]
        _strap_ribbon(s, side_strap, 0.017, 0.0072, LEATHER)

        # Compact brushed-steel & brass upper chest telemetry block on each vertical strap
        s.block((side * 0.107, -0.156, 1.348), (0.025, 0.010, 0.024), STEEL, 0.24)
        s.block((side * 0.107, -0.165, 1.348), (0.016, 0.004, 0.016), DARK_TRIM, 0.20)
        s.orb((side * 0.107, -0.169, 1.351), (0.0065, 0.003, 0.0065), SIGNAL, 12, 6)
        # Lower chest strap D-ring & brass buckle
        s.block((side * 0.098, -0.160, 1.278), (0.025, 0.008, 0.018), BRASS, 0.25)

    # Horizontal leather chest cross-strap + machined steel quick-release center flight buckle
    chest_cross = [
        (-0.104, -0.157, 1.278),
        (-0.052, -0.166, 1.278),
        (0.0, -0.169, 1.278),
        (0.052, -0.166, 1.278),
        (0.104, -0.157, 1.278),
    ]
    _strap_ribbon(s, chest_cross, 0.017, 0.0075, LEATHER)
    s.block((0.0, -0.174, 1.278), (0.036, 0.012, 0.024), STEEL, 0.20)
    s.block((0.0, -0.185, 1.278), (0.022, 0.005, 0.015), DARK_TRIM, 0.16)
    s.block((0.0, -0.188, 1.278), (0.005, 0.004, 0.019), BRASS, 0.15)

    # 5. Corrugated dark oxygen/comms hose from right backpack manifold (-X) over collar to brass chest regulator
    hose_pts = [
        _bezier([
            (-0.118, 0.175, 1.385),
            (-0.155, 0.115, 1.462),
            (-0.158, -0.055, 1.438),
            (-0.125, -0.155, 1.348),
        ], j / 24.0)
        for j in range(25)
    ]
    s.line(hose_pts, 0.0095, DARK_TRIM, n=10)
    for j in range(1, 24, 2):
        s.bar(hose_pts[j], hose_pts[j].lerp(hose_pts[j + 1], 0.45), 0.0115, STEEL, n=8)
    s.bar((-0.124, -0.148, 1.348), (-0.124, -0.170, 1.348), 0.014, BRASS, n=14)

    # 6. Weathered Leather Utility Waist Belt, Steel Buckle & 4 Stitched Belt Pouches
    s.form([
        (0.946, 0.173, 0.139),
        (0.960, 0.179, 0.145),
        (1.002, 0.177, 0.143),
        (1.016, 0.170, 0.137),
    ], LEATHER, 36)
    for h_b in (0.955, 0.996):
        s.hoop((0.0, 0.0, h_b), 0.161, 0.0022, DARK_TRIM, False, 32)
    # Center brushed-steel aviator belt buckle
    s.block((0.0, -0.149, 0.980), (0.042, 0.014, 0.029), STEEL, 0.20)
    s.block((0.0, -0.162, 0.980), (0.028, 0.005, 0.019), DARK_TRIM, 0.16)
    s.block((-0.007, -0.166, 0.980), (0.005, 0.004, 0.022), BRASS, 0.15)
    # Paired leather hip/waist utility pouches (matching 45.jpg)
    for side in (-1, 1):
        # Front-side pouch
        s.block((side * 0.138, -0.118, 0.966), (0.036, 0.028, 0.048), LEATHER, 0.30)
        s.block((side * 0.140, -0.145, 0.984), (0.037, 0.009, 0.020), LEATHER, 0.26)
        s.block((side * 0.140, -0.154, 0.972), (0.009, 0.004, 0.011), BRASS, 0.20)
        # Outer-hip utility pouch
        s.block((side * 0.184, -0.025, 0.960), (0.026, 0.036, 0.046), LEATHER, 0.30)
        s.block((side * 0.209, -0.025, 0.978), (0.008, 0.035, 0.018), LEATHER, 0.26)
        s.block((side * 0.216, -0.025, 0.966), (0.004, 0.010, 0.010), BRASS, 0.20)

    # 7. Contoured Brushed Slate-Steel Astro-Pilot Life-Support Backpack & Tall Comms Antenna (45.jpg!)
    # Main chamfered dorsal casing
    s.block((0.0, 0.178, 1.242), (0.128, 0.058, 0.184), STEEL, 0.30)
    s.block((0.0, 0.228, 1.248), (0.102, 0.018, 0.142), DARK_TRIM, 0.26)
    # Twin rounded life-support pressure canister domes on upper pack
    for side in (-1, 1):
        s.bar((side * 0.068, 0.188, 1.095), (side * 0.068, 0.188, 1.388), 0.050, STEEL, n=20)
        s.orb((side * 0.068, 0.188, 1.392), (0.050, 0.048, 0.044), STEEL, 18, 10)
        for h_r in (1.160, 1.325):
            s.hoop((side * 0.068, 0.188, h_r), 0.052, 0.0055, BRASS, False, 18)
    # Horizontal rear radiator cooling vents & tiny status gauge
    for k in range(4):
        s.block((0.0, 0.244, 1.175 + k * 0.036), (0.072, 0.007, 0.010), STEEL, 0.18)
    s.orb((0.0, 0.246, 1.345), (0.014, 0.007, 0.014), BRASS, 14, 8)
    s.orb((0.0, 0.251, 1.345), (0.008, 0.004, 0.008), SIGNAL, 12, 6)
    # Tall tapered vertical comms antenna rising on character's LEFT (+X, matching 45.jpg!)
    s.bar((0.118, 0.194, 1.375), (0.124, 0.194, 1.448), 0.015, DARK_TRIM, 0.011, n=12)
    s.bar((0.124, 0.194, 1.446), (0.132, 0.196, 1.742), 0.0065, STEEL, 0.0022, n=10)
    s.orb((0.132, 0.196, 1.748), (0.007, 0.007, 0.007), SIGNAL, 10, 6)


def build_cape(s):
    """Asymmetric swept-back weathered rust-ochre aviator scarf flanking the flight pack.

    Pivot (0, 0.13, 1.38) matches Godot's Chest accessory attachment.
    Wraps snugly around the collar & right shoulder (-X), then streams asymmetrically down
    the right-rear flank so the brushed-steel twin-canister flight pack, cooling vents &
    tall vertical comms antenna (+X) stay proudly visible with ZERO floating gap!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    # 1. Snugly wrapped aviator neck-scarf fold tucked flush around collar & right shoulder (-X)
    neck_roll = []
    for t in np.linspace(0.0, 1.0, 10):
        ring = []
        for a in np.linspace(0.28, pi + 0.18, 28):
            ca, sa = cos(a), sin(a)
            bulge = sin(pi * t) ** 0.85
            rx = 0.126 + 0.014 * bulge
            ry = 0.120 + 0.013 * bulge
            z = 1.404 + 0.048 * t + 0.004 * sin(5.0 * a) * bulge
            ring.append((rx * ca, ry * sa + 0.004, z))
        neck_roll.append(ring)
    s.rings(neck_roll, SCARF_CLOTH, True, False)

    # 2. Asymmetric twin fluttering aviator scarf streamers sweeping past the right side (-X) of backpack
    streamers = [
        # Primary broad scarf ribbon draping over right-rear shoulder & trailing behind right hip (-X)
        (-0.155, -0.025, -0.265, -0.035, 1.434, 0.540, 0.000, 5.0),
        # Shorter layered secondary wind-streamer fluttering beside it
        (-0.085,  0.025, -0.150,  0.035, 1.428, 0.725, 0.014, 4.0),
    ]
    for s_idx, (xtl, xtr, xbl, xbr, z_top, z_bot, y_off, freq) in enumerate(streamers):
        n_v, n_u = 34, 24
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            # Hugs tightly over the right upper pack shoulder at top (zero air gap!) then cascades cleanly back
            y_base = (
                0.130 + y_off
                + 0.132 * sin(min(1.0, drop * 2.8) * pi * 0.5)
                + 0.072 * (drop ** 1.35)
            )
            xl = xtl + (xbl - xtl) * (drop ** 0.90)
            xr = xtr + (xbr - xtr) * (drop ** 0.90)
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                su = 2.0 * u - 1.0
                pleat_env = (drop ** 1.15) * (0.75 + 0.25 * (1.0 - su * su))
                pleat_y = (
                    0.015 * cos(freq * pi * u + 0.65 * drop + s_idx)
                    + 0.007 * sin((freq * 2.0 + 1.0) * pi * u - 0.9 * drop)
                ) * pleat_env
                pleat_x = 0.006 * sin(freq * pi * u + 0.4 * drop) * pleat_env
                notch = 0.020 * sin(7.0 * pi * u + s_idx) + 0.009 * cos(15.0 * pi * u)
                z_hem = z_bot + (0.044 * u if s_idx == 0 else -0.032 * u) + notch
                z = z_hem + (z_top - z_hem) * v
                x = xl + (xr - xl) * u + pleat_x
                y = y_base - 0.010 * (su * su) * v + pleat_y
                o_row.append((x, y, z))
                i_row.append((x * 0.994, y - 0.0062, z + 0.002 * drop))
            outer_rows.append(o_row[::-1])
            inner_rows.append(i_row[::-1])
        _add_sheet(s, outer_rows, inner_rows, outer_tile=SCARF_CLOTH, inner_tile=LEATHER,
                   edge_tile=BRASS, edge_radius=0.0022)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Sleek split rear flight-coat tails + 12 layered 3D fanned raptor tail feathers!

    Flap0 (pivot (-0.095, 0, 0.913)) and Flap1 (pivot (+0.095, 0, 0.913)) strictly clear
    front thighs & knees (zero clipping!) while matching the iconic fanned avian tail
    plumage silhouette of SourceCrops/45.jpg.
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 1. Sleek tailored split rear flight-coat tail panel (hugs rear hip cleanly, zero stiff side-fins!)
        n_v, n_u = 18, 20
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Wraps strictly around rear-outer hip (0.38 rad back-outer to 1.54 rad rear) -> clean Front silhouette
                ang = 0.38 + u * 1.16
                ca, sa = cos(ang), sin(ang)
                pleat = 0.007 * sin(4.0 * pi * u + 0.5 * drop) * (drop ** 1.2)
                r_x = 0.106 + 0.032 * (drop ** 0.95) + pleat
                r_y = 0.128 + 0.058 * (drop ** 0.95) + pleat
                z_hem = 0.688 + 0.068 * ((1.0 - u) ** 1.35) + 0.010 * sin(7.0 * pi * u)
                z_top = 0.952
                z = z_hem + (z_top - z_hem) * v
                cx = side * (0.084 + 0.010 * drop)
                cy = 0.014 + 0.018 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0055) * ca, cy + (r_y - 0.0055) * sa, z + 0.002 * drop))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])
        _add_sheet(s, outer_rows, inner_rows, outer_tile=FLIGHT_SUIT, inner_tile=SCARF_CLOTH,
                   edge_tile=LEATHER, edge_radius=0.0024)

        # 2. Iconic Fanned Raptor Tail Plumage (6 layered curved 3D tail feathers per side = 12 total!)
        # Fans dramatically downward, backward & outward behind the outer thighs/knees (exact 45.jpg silhouette!)
        for j in range(6):
            u_f = j / 5.0  # 0 = inner-center tail feather, 1 = outermost wide-fanned tail feather
            root_x = side * (0.026 + 0.068 * u_f)
            root_y = 0.125 + 0.018 * (1.0 - u_f)
            root_z = 0.885 - 0.018 * u_f

            # Graceful fan sweep: outer feathers splay wider so they frame the thighs/knees in Front view!
            tip_x = side * (0.062 + 0.258 * (u_f ** 0.92))
            tip_y = 0.348 - 0.062 * u_f + 0.018 * (j % 2)
            tip_z = 0.355 + 0.175 * (u_f ** 1.15)

            mid_x = root_x + (tip_x - root_x) * 0.52
            mid_y = root_y + (tip_y - root_y) * 0.58 + 0.022
            mid_z = root_z + (tip_z - root_z) * 0.48

            # Vane lies broadly across the fan plane
            vane_dir = (side * 0.85, 0.42 * (1.0 - 0.4 * u_f), 0.18)
            tile_f = PLUMAGE_DARK if j % 2 == 0 else PLUMAGE_LIGHT
            _feather(
                s,
                [(root_x, root_y, root_z), (mid_x, mid_y, mid_z), (tip_x, tip_y, tip_z)],
                base_w=0.018,
                max_w=0.044 - 0.005 * u_f,
                thick=0.0068,
                vane_dir=vane_dir,
                tile=tile_f,
                rachis_tile=PLUMAGE_LIGHT if tile_f == PLUMAGE_DARK else KERATIN_BEAK,
                steps=16,
                ring_n=10,
                camber=0.14,
            )

        # Upper tail covert feathers neatly layering over the tail feather roots
        for j in range(4):
            u_c = j / 3.0
            rx = side * (0.032 + 0.062 * u_c)
            tx = side * (0.058 + 0.138 * u_c)
            _feather(
                s,
                [(rx, 0.146, 0.910), (side * (0.048 + 0.105 * u_c), 0.215, 0.785), (tx, 0.268, 0.675 + 0.045 * u_c)],
                base_w=0.015, max_w=0.034, thick=0.0055,
                vane_dir=(side * 0.88, 0.36, 0.15),
                tile=PLUMAGE_LIGHT if j % 2 == 0 else PLUMAGE_DARK,
                steps=12, ring_n=8, camber=0.12,
            )

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Flight trousers with thigh pouches, steel knee pads, digitigrade feathered-to-scaled shins,
    ribbed steel ankle greaves, and grounded 3-forward + 1-rear curved raptor talons."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH: Tailored ivory flight trousers + leather thigh harness & cargo pouch ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.468 + 0.462 * t
            rx = 0.066 + 0.029 * (t ** 0.72) + 0.005 * sin(pi * t)
            ry = 0.072 + 0.036 * (t ** 0.75) + 0.006 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = 0.034 * sin(8.0 * pi * t + 1.6 * cos(a) + side * 0.5) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, FLIGHT_SUIT, True, True)

        # Diagonal V-shaped flight-harness strap (from inner upper hip across thigh to outer pouch — EXACT 45.jpg!)
        v_thigh_strap = []
        for u_t in np.linspace(0.0, 1.0, 18):
            ang_t = (-pi * 0.72 if side > 0 else -pi * 0.28) + side * u_t * pi * 0.85
            z_t = 0.892 - 0.215 * u_t
            rx_t = 0.098 - 0.006 * u_t
            ry_t = 0.111 - 0.008 * u_t
            v_thigh_strap.append((x + rx_t * cos(ang_t), ry_t * sin(ang_t), z_t))
        _strap_ribbon(s, v_thigh_strap, 0.013, 0.0055, LEATHER)
        # Lower horizontal thigh garter strap
        s.form([(0.628, 0.088, 0.098), (0.648, 0.089, 0.099)], LEATHER, 26, x=x)
        # Sculpted stitched outer-thigh brown leather flight cargo pouch with brass clasp
        s.block((x + side * 0.096, -0.012, 0.692), (0.026, 0.044, 0.064), LEATHER, 0.30)
        s.block((x + side * 0.120, -0.012, 0.724), (0.009, 0.045, 0.026), LEATHER, 0.26)
        s.block((x + side * 0.128, -0.012, 0.706), (0.004, 0.011, 0.012), BRASS, 0.20)
        # Subtle dark trouser inner-seam piping
        s.line([(x - side * 0.066, -0.015, 0.495), (x - side * 0.082, -0.018, 0.720), (x - side * 0.086, -0.015, 0.895)],
               0.0026, DARK_TRIM, n=5)

        # --- SHIN: Beveled brushed-steel knee armor + TRUE DIGITIGRADE avian feathered-to-scaled lower leg ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Short ivory trouser cuff tucked under the brushed-steel knee guard
        s.form([
            (0.415, 0.064, 0.072),
            (0.468, 0.069, 0.078),
            (0.515, 0.066, 0.074),
        ], FLIGHT_SUIT, 26, x=x)

        # Sculpted beveled hexagonal brushed-steel knee armor plate (crisp metallic specular highlight, exact 45.jpg!)
        hex_k = [
            (0.0, 1.0), (0.86, 0.52), (0.86, -0.52),
            (0.0, -1.0), (-0.86, -0.52), (-0.86, 0.52),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.02, -0.064), (1.06, -0.084), (0.86, -0.098), (0.48, -0.105)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.015 * (ux * ux), 0.474 + 0.064 * rad_s * uz)
                for ux, uz in hex_k
            ])
        s.rings(kp_rows, STEEL, False, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0042, LEATHER, n=7)
        for h_ks in (0.438, 0.498):
            s.form([(h_ks, 0.072, 0.080), (h_ks + 0.014, 0.072, 0.080)], LEATHER, 24, x=x)

        # 1. Upper Digitigrade Tibiotarsus (feathered raptor upper shin curving BACKWARD to intertarsal hock!)
        # Curves cleanly from knee (y=0.0, z=0.45) BACK to avian hock joint (y=+0.052, z=0.282)
        s.form([
            (0.275, 0.042, 0.048, 0.052),
            (0.305, 0.049, 0.056, 0.042),
            (0.352, 0.058, 0.066, 0.024),
            (0.402, 0.064, 0.072, 0.008),
            (0.448, 0.065, 0.072, 0.000),
        ], PLUMAGE_DARK, 28, x=x)

        # Sculpted downward-pointing feathered leg-cuff plumes cascading over the hock joint!
        for j in range(7):
            ang = tau * j / 7.0 + side * 0.25
            ca, sa = cos(ang), sin(ang)
            r0 = 0.054
            _feather(
                s,
                [
                    (x + r0 * ca, 0.022 + r0 * sa, 0.378),
                    (x + (r0 + 0.008) * ca, 0.044 + (r0 + 0.008) * sa, 0.318),
                    (x + (r0 + 0.004) * ca, 0.056 + (r0 + 0.004) * sa, 0.268),
                ],
                base_w=0.012, max_w=0.021, thick=0.0042,
                vane_dir=(-sa, ca, 0.0),
                tile=PLUMAGE_DARK if j % 2 == 0 else PLUMAGE_LIGHT,
                steps=10, ring_n=8, camber=0.14,
            )

        # 2. Lower Digitigrade Tarsometatarsus (scaled golden-ochre avian ankle angling FORWARD to foot!)
        # Curves gracefully forward from hock (y=+0.052, z=0.282) down to ankle joint (y=+0.006, z=0.074)
        s.form([
            (0.064, 0.036, 0.042, 0.004),
            (0.112, 0.033, 0.038, 0.016),
            (0.168, 0.034, 0.040, 0.030),
            (0.228, 0.038, 0.045, 0.044),
            (0.282, 0.045, 0.054, 0.054),
        ], AVIAN_SCALES, 26, x=x)
        # Distinct bony avian hock heel knob at the rear of the intertarsal joint
        s.orb((x, 0.072, 0.282), (0.034, 0.034, 0.034), AVIAN_SCALES, 16, 10)

        # 3. Ribbed Brushed-Steel Front Ankle/Shin Greave Plate (exact match to SourceCrops/45.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            z_g = 0.108 + 0.142 * t
            y_center = 0.014 + 0.032 * t
            w_g = 0.037 + 0.007 * sin(pi * t)
            rib_bump = 0.0028 * sin(6.0 * tau * t)
            row = []
            for a in np.linspace(-pi * 0.88, -pi * 0.12, 14):
                row.append((
                    x + w_g * cos(a),
                    y_center + (0.045 + rib_bump) * sin(a),
                    z_g,
                ))
            greave_rows.append(row)
        s.rings(greave_rows, STEEL, False, False)
        # Dark horizontal ribbed trim bars & rear leather buckle straps securing the greave
        for j in range(5):
            tg = 0.14 + j * 0.18
            zg = 0.108 + 0.142 * tg
            yc = 0.014 + 0.032 * tg
            s.line([
                (x - 0.036, yc - 0.022, zg),
                (x, yc - 0.048, zg),
                (x + 0.036, yc - 0.022, zg),
            ], 0.0032, DARK_TRIM, n=6)
        for tg in (0.22, 0.78):
            zg = 0.108 + 0.142 * tg
            yc = 0.014 + 0.032 * tg
            s.form([(zg - 0.007, 0.039, 0.045, yc), (zg + 0.007, 0.039, 0.045, yc)], LEATHER, 20, x=x)

        # --- FOOT: Articulated Digitigrade Raptor Talons (3 Forward + 1 Rear, Grounded Cleanly!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))

        # Scaled metatarsal ankle transition & grounded plantar foot cushion (z = 0.006..0.088)
        s.form([
            (0.006, 0.042, 0.048, -0.010),
            (0.026, 0.046, 0.052, -0.008),
            (0.052, 0.040, 0.046, 0.000),
            (0.086, 0.037, 0.043, 0.005),
        ], AVIAN_SCALES, 24, x=x)

        # Three robust articulated forward toes: (yaw_angle_rad, length, base_r)
        # Medial toe stays safely away from centerline (x=0) so left & right talons never touch!
        forward_toes = [
            (-side * 0.44, 0.118, 0.0185),  # Inner (medial) toe
            (0.0,          0.144, 0.0215),  # Center (longest) toe
            (side * 0.48,  0.122, 0.0190),  # Outer (lateral) toe
        ]
        for yaw, length, br in forward_toes:
            sx, sy = sin(yaw), -cos(yaw)  # direction in XY (front is -Y)
            p0 = (x + sx * 0.022, -0.010 + sy * 0.022, 0.034)
            p1 = (x + sx * (length * 0.42), -0.010 + sy * (length * 0.42), 0.032)
            p2 = (x + sx * (length * 0.78), -0.010 + sy * (length * 0.78), 0.023)
            p3 = (x + sx * length,          -0.010 + sy * length,          0.017)
            # Scaled phalangeal toe segments with sculpted knuckle joints & grounded toe pads
            s.line([p0, p1, p2, p3], br, AVIAN_SCALES, br * 0.62, n=12)
            for idx_j, jp in enumerate((p1, p2)):
                kr = br * (1.06 - 0.14 * idx_j)
                s.orb(jp, (kr, kr * 1.05, kr * 0.96), AVIAN_SCALES, 12, 8)
                # Soft plantar pad resting solidly on deck
                s.orb((jp[0], jp[1], 0.010), (kr * 0.88, kr * 0.95, 0.008), DARK_TRIM, 10, 6)
            # Sharp, curved dark-keratin raptor talon claw arching down to z = 0.002!
            c0 = p3
            c1 = (p3[0] + sx * 0.026, p3[1] + sy * 0.026, 0.021)
            c2 = (p3[0] + sx * 0.044, p3[1] + sy * 0.044, 0.010)
            c3 = (p3[0] + sx * 0.050, p3[1] + sy * 0.050, 0.002)
            _curved_claw(s, [c0, c1, c2, c3], base_r=br * 0.66, tip_r=0.0014, tile=DARK_TRIM)

        # One Rear Hallux Toe (hind talon) angling backward and slightly inward for authentic raptor balance
        hx, hy = -side * 0.20, 0.98
        h0 = (x + hx * 0.015, 0.014 + hy * 0.015, 0.036)
        h1 = (x + hx * 0.048, 0.014 + hy * 0.048, 0.026)
        h2 = (x + hx * 0.076, 0.014 + hy * 0.076, 0.018)
        s.line([h0, h1, h2], 0.018, AVIAN_SCALES, 0.012, n=12)
        s.orb(h1, (0.018, 0.019, 0.016), AVIAN_SCALES, 12, 8)
        s.orb((h1[0], h1[1], 0.010), (0.015, 0.016, 0.008), DARK_TRIM, 10, 6)
        _curved_claw(
            s,
            [
                h2,
                (h2[0] + hx * 0.020, h2[1] + hy * 0.020, 0.019),
                (h2[0] + hx * 0.034, h2[1] + hy * 0.034, 0.010),
                (h2[0] + hx * 0.039, h2[1] + hy * 0.039, 0.003),
            ],
            base_r=0.0125, tip_r=0.0014, tile=DARK_TRIM,
        )


def build_arms(s):
    """Ivory flight sleeves, brushed-steel pauldrons, weathered leather gauntlets with sculpted
    3D feathered wing-vane forearm plumes, left-wrist cyan chronometer & clawed avian hands."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Creased ivory flight-suit upper sleeve (tucked cleanly under steel shoulder pauldron apex!)
        rows = []
        for u in np.linspace(0.0, 1.0, 30):
            z = 1.036 + 0.368 * u
            base_r = (0.056 + 0.029 * u) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = sin(10.0 * pi * u + 0.8 * cos(3.0 * a) + 1.5 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.075 * fold * (1.0 - 0.65 * u) + 0.030 * sin(4.0 * a + 3.5 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.007 * cos(a + 0.4) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, FLIGHT_SUIT, True, True)

        # Curved brushed slate-steel shoulder pauldron fully capping the shoulder (zero sleeve poke-through!)
        p_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            row = []
            for a in np.linspace(0.0, tau, 36, endpoint=False):
                outward = max(0.0, side * cos(a))
                r = 0.106 * (1.0 - 0.05 * t) * (1.0 - 0.90 * max(0.0, (t - 0.48) / 0.52) ** 1.80)
                z_p = 1.284 + 0.168 * t - 0.044 * outward * (1.0 - t)
                row.append((x + r * cos(a), 1.09 * r * sin(a), z_p))
            p_rows.append(row)
        s.rings(p_rows, STEEL, True, True)
        # Weathered leather border piping & brass rivets around pauldron rim
        s.line(p_rows[0] + p_rows[0][:1], 0.0052, LEATHER, n=8)
        for a_deg in (-55, 0, 55):
            ar = (a_deg if side > 0 else 180 - a_deg) * pi / 180.0
            s.orb((x + 0.103 * cos(ar), 0.111 * sin(ar), 1.304 - 0.018 * max(0.0, side * cos(ar))),
                  (0.0050, 0.0050, 0.0050), BRASS, 10, 6)
        # Embossed brass squadron-wing insignia patch on outer upper sleeve
        s.block((x + side * 0.082, 0.0, 1.228), (0.006, 0.022, 0.018), LEATHER, 0.28)
        s.block((x + side * 0.087, 0.0, 1.228), (0.003, 0.014, 0.009), BRASS, 0.22)

        # --- FOREARM: Weathered leather aviator gauntlet + 3D Feathered Wing-Vane Bracer Plumes! ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Ivory elbow sleeve joint
        s.orb((x, 0.0, 1.058), (0.058, 0.064, 0.062), FLIGHT_SUIT, 20, 12)
        s.form([
            (0.955, 0.058, 0.063),
            (1.045, 0.062, 0.068),
        ], FLIGHT_SUIT, 26, x=x)

        # Weathered saddle-brown leather aviator gauntlet shaft
        s.form([
            (0.796, 0.044, 0.048),
            (0.848, 0.051, 0.056),
            (0.922, 0.061, 0.066),
            (0.985, 0.068, 0.074),
            (1.000, 0.064, 0.070),
        ], LEATHER, 28, x=x)
        # Gauntlet cuff straps & brass buckles
        for h_g, r_g in ((0.818, 0.050), (0.902, 0.062), (0.978, 0.071)):
            s.hoop((x, 0.0, h_g), r_g, 0.0046, DARK_TRIM if h_g < 0.95 else BRASS, False, 24)
            s.block((x + side * (r_g + 0.002), -0.014, h_g), (0.006, 0.015, 0.011), BRASS, 0.22)

        # Sculpted 3D Feathered Wing-Vane Forearm Plumes sweeping UP the outer gauntlet (EXACT 45.jpg!)
        for j in range(5):
            u_p = j / 4.0
            base_z = 0.845 + 0.026 * j
            tip_z = 0.975 + 0.036 * j
            # Slight fan outward & backward along outer forearm ridge (+X on left, -X on right)
            p0 = (x + side * 0.052, 0.006 + 0.004 * j, base_z)
            p1 = (x + side * (0.074 + 0.008 * j), 0.014 + 0.006 * j, (base_z + tip_z) * 0.52)
            p2 = (x + side * (0.088 + 0.012 * j), 0.024 + 0.007 * j, tip_z)
            _feather(
                s, [p0, p1, p2],
                base_w=0.012, max_w=0.024 - 0.002 * u_p, thick=0.0048,
                vane_dir=(side * 0.25, 0.95, 0.12),
                tile=PLUMAGE_LIGHT if j % 2 == 0 else PLUMAGE_DARK,
                rachis_tile=KERATIN_BEAK,
                steps=12, ring_n=8, camber=0.16,
            )

        # Left Forearm (+X, k == 1): Iconic Glowing Cyan Circular Astro-Nav Chronometer (45.jpg!)
        if k == 1:
            wx, wy, wz = x + 0.044, -0.038, 0.854
            s.bar((wx - 0.012, wy + 0.010, wz), (wx + 0.010, wy - 0.012, wz), 0.031, STEEL, n=24)
            s.hoop((wx + 0.009, wy - 0.011, wz), 0.028, 0.0045, BRASS, True, 24)
            s.orb((wx + 0.012, wy - 0.014, wz), (0.021, 0.012, 0.021), SIGNAL, 18, 10)
            # Small telemetry pips around dial housing
            for dz in (-0.026, 0.026):
                s.orb((wx + 0.004, wy - 0.006, wz + dz), (0.004, 0.004, 0.004), BRASS, 8, 5)

        # --- PALM & DIGITS: Scaled Avian Hands + Fingerless Leather Flight Wraps + Curved Claws ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Scaled golden-ochre avian metacarpal palm
        s.form([
            (0.712, 0.040, 0.019),
            (0.730, 0.048, 0.024),
            (0.758, 0.046, 0.027, -0.002),
            (0.786, 0.039, 0.028),
            (0.806, 0.036, 0.027),
        ], AVIAN_SCALES, 26, x=x)
        # Fitted fingerless weathered-leather palm flight-glove wrap + brass knuckle studs
        s.form([
            (0.736, 0.050, 0.026, -0.002),
            (0.766, 0.049, 0.029, -0.002),
            (0.786, 0.043, 0.030),
        ], LEATHER, 24, x=x)
        s.block((x + side * 0.004, 0.020, 0.756), (0.030, 0.009, 0.022), STEEL, 0.28)

        # Articulated opposable scaled avian thumb + curved dark-keratin thumb claw
        t_pts = [
            (x - side * 0.026, -0.008, 0.766),
            (x - side * 0.048, -0.020, 0.742),
            (x - side * 0.058, -0.036, 0.714),
            (x - side * 0.052, -0.048, 0.696),
        ]
        s.line(t_pts, 0.0145, AVIAN_SCALES, 0.0092, n=10)
        s.orb(t_pts[1], (0.014, 0.014, 0.014), AVIAN_SCALES, 10, 6)
        _curved_claw(
            s,
            [
                t_pts[-1],
                (t_pts[-1][0] + side * 0.004, t_pts[-1][1] - 0.012, t_pts[-1][2] - 0.012),
                (t_pts[-1][0] + side * 0.010, t_pts[-1][1] - 0.014, t_pts[-1][2] - 0.026),
            ],
            base_r=0.0085, tip_r=0.0012, tile=DARK_TRIM, steps=9, ring_n=7,
        )

        # Knuckle beads along palm edge
        for j in range(4):
            dx = side * (j - 1.5) * 0.023
            s.orb((x + dx, 0.014, 0.724), (0.010, 0.010, 0.012), AVIAN_SCALES, 10, 6)

        # Four segmented naturally curled scaled avian fingers + sharp curved raptor claws (Digits0/1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.023
            short = ((j - 1.2) ** 2) * 0.006
            f0 = (x + dx, 0.0, 0.725)
            f1 = (x + dx * 1.08, -0.010, 0.684 + short)
            f2 = (x + dx * 1.08, -0.028, 0.654 + short)
            f3 = (x + dx * 1.00, -0.044, 0.642 + short)
            s.line([f0, f1, f2, f3], 0.0115, AVIAN_SCALES, 0.0078, n=10)
            for jp in (f1, f2):
                s.orb(jp, (0.0105, 0.011, 0.011), AVIAN_SCALES, 10, 6)
            # Curved dark-keratin raptor fingertip claw
            _curved_claw(
                s,
                [
                    f3,
                    (f3[0], f3[1] - 0.010, f3[2] - 0.010),
                    (f3[0], f3[1] - 0.006, f3[2] - 0.024),
                ],
                base_r=0.0076, tip_r=0.0011, tile=DARK_TRIM, steps=9, ring_n=7,
            )


def build_head(s):
    """Proud sculpted falcon head, 3-tier layered crown/nape/cheek plumage, bold hooked upper
    keratin beak, articulated speaking lower beak mandible in Lips, twin-sun brass-rimmed optical
    goggles, and sharp tracking amber-gold/cyan avian irises in Gaze."""
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for Gaze tracking!)

    # 1. Sleek Feathered Avian Neck tapering organically from flight collar up into raptor skull
    s.form([
        (1.425, 0.090, 0.088, 0.008),
        (1.472, 0.083, 0.083, 0.004),
        (1.522, 0.077, 0.080, -0.002),
        (1.568, 0.077, 0.082, -0.008),
        (1.606, 0.084, 0.090, -0.010),
    ], PLUMAGE_LIGHT, 36)

    # Delicate, slender, overlapping buff-ochre neck plumage hackles (all PLUMAGE_LIGHT — zero chunky dark bands!)
    for tier, (z0, z1, r_base, n_h) in enumerate((
        (1.526, 1.466, 0.083, 14),
        (1.576, 1.512, 0.081, 14),
    )):
        for j in range(n_h):
            ang = tau * (j + 0.5 * tier) / n_h
            ca, sa = cos(ang), sin(ang)
            _feather(
                s,
                [
                    (r_base * ca, r_base * sa - 0.003, z0),
                    ((r_base + 0.007) * ca, (r_base + 0.007) * sa - 0.004, (z0 + z1) * 0.5),
                    ((r_base + 0.004) * ca, (r_base + 0.004) * sa - 0.003, z1),
                ],
                base_w=0.010, max_w=0.016, thick=0.0030,
                vane_dir=(-sa, ca, 0.0),
                tile=PLUMAGE_LIGHT,
                steps=8, ring_n=7, camber=0.08,
            )

    # 2. Sleek, Fierce Aerodynamic Peregrine-Falcon Cranium (tapers cleanly into beak — zero puffy chin!)
    cranium_levels = [
        (-0.096, 0.056, 0.068, -0.014),  # Sleek feathered throat blending cleanly behind lower mandible
        (-0.066, 0.074, 0.090, -0.018),  # Tapered falcon jaw / lower cheeks
        (-0.034, 0.094, 0.114, -0.018),  # Cheekbone contour framing beak base
        ( 0.000, 0.106, 0.128, -0.014),  # Ocular line (z = EYE_Z = 1.665)
        ( 0.036, 0.108, 0.132, -0.010),  # Fierce supraorbital brow ridge
        ( 0.070, 0.098, 0.122,  0.002),  # Aerodynamic swept forehead/crown
        ( 0.100, 0.072, 0.094,  0.014),  # Crown apex
        ( 0.118, 0.030, 0.044,  0.020),  # Top closure
    ]
    c_rows = []
    for dz, rx, ry, y_off in cranium_levels:
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            brow_bump = 0.011 * exp(-((dz - 0.034) / 0.022) ** 2) * front_w * (0.45 + 0.55 * abs(ca))
            cheek_pad = 0.008 * exp(-((dz + 0.040) / 0.024) ** 2) * exp(-((abs(ca) - 0.70) / 0.26) ** 2) * front_w
            taper_x = 1.0 - 0.22 * front_w * (1.0 - abs(ca)) * max(0.0, 1.0 - abs(dz + 0.025) * 9.0)
            px = (rx * taper_x + cheek_pad) * ca
            py = y_off + ry * sa - brow_bump
            row.append((px, py, z + dz))
        c_rows.append(row)
    s.rings(c_rows, PLUMAGE_LIGHT, True, True)

    # 3. Dramatic 3-Tier Layered Swept-Back Raptor Crest & Cheek Plumage (slender sharp plumes matching 45.jpg!)
    # Tier A: Hero Crown Crest Fan (9 slender, sharp, staggered plumes sweeping UP & BACK!)
    crown_specs = [
        # (x_root, y_root, z_root, x_tip, y_tip, z_tip, max_w, tile)
        ( 0.000, -0.058, z + 0.092,  0.000,  0.158, z + 0.258, 0.023, PLUMAGE_LIGHT),
        (-0.024, -0.050, z + 0.088, -0.048,  0.172, z + 0.242, 0.022, PLUMAGE_LIGHT),
        ( 0.024, -0.050, z + 0.088,  0.048,  0.172, z + 0.242, 0.022, PLUMAGE_LIGHT),
        (-0.048, -0.038, z + 0.076, -0.096,  0.184, z + 0.214, 0.021, PLUMAGE_LIGHT),
        ( 0.048, -0.038, z + 0.076,  0.096,  0.184, z + 0.214, 0.021, PLUMAGE_LIGHT),
        (-0.068, -0.022, z + 0.060, -0.136,  0.190, z + 0.174, 0.020, PLUMAGE_LIGHT),
        ( 0.068, -0.022, z + 0.060,  0.136,  0.190, z + 0.174, 0.020, PLUMAGE_LIGHT),
        (-0.016,  0.008, z + 0.100, -0.028,  0.216, z + 0.228, 0.021, PLUMAGE_DARK),
        ( 0.016,  0.008, z + 0.100,  0.028,  0.216, z + 0.228, 0.021, PLUMAGE_DARK),
    ]
    for xr, yr, zr, xt, yt, zt, mw, tile_c in crown_specs:
        xm = xr + (xt - xr) * 0.48
        ym = yr + (yt - yr) * 0.44 - 0.015
        zm = zr + (zt - zr) * 0.56 + 0.020
        vane_d = (1.0, 0.0, 0.0) if abs(xr) < 0.01 else (cos(0.45), 0.18, -sin(0.45) * (1 if xr > 0 else -1))
        _feather(
            s, [(xr, yr, zr), (xm, ym, zm), (xt, yt, zt)],
            base_w=0.011, max_w=mw, thick=0.0054,
            vane_dir=vane_d, tile=tile_c, rachis_tile=KERATIN_BEAK,
            steps=14, ring_n=10, camber=0.15,
        )

    # Tier B: Mid-Temple & Nape Swept Plumes (5 slender layered plumes per side sweeping back behind goggles)
    for side in (-1, 1):
        for j in range(5):
            u_n = j / 4.0
            xr = side * (0.086 - 0.008 * u_n)
            yr = -0.010 + 0.036 * u_n
            zr = z + 0.042 - 0.032 * j
            xt = side * (0.156 - 0.024 * u_n)
            yt = 0.198 + 0.015 * sin(pi * u_n)
            zt = z + 0.120 - 0.052 * j
            xm = xr + (xt - xr) * 0.50
            ym = yr + (yt - yr) * 0.46
            zm = zr + (zt - zr) * 0.54 + 0.010
            _feather(
                s, [(xr, yr, zr), (xm, ym, zm), (xt, yt, zt)],
                base_w=0.010, max_w=0.020 - 0.002 * u_n, thick=0.0046,
                vane_dir=(side * 0.25, 0.15, 0.95),
                tile=PLUMAGE_LIGHT if j % 2 == 0 else PLUMAGE_DARK,
                rachis_tile=KERATIN_BEAK,
                steps=12, ring_n=8, camber=0.14,
            )

        # Tier C: Layered Lower Cheek / Jaw Plumes curving tightly around lower cheek
        for j in range(4):
            u_c = j / 3.0
            xr = side * (0.078 - 0.010 * u_c)
            yr = -0.064 + 0.026 * j
            zr = z - 0.040 - 0.014 * j
            xt = side * (0.114 - 0.014 * u_c)
            yt = 0.086 + 0.024 * j
            zt = z - 0.064 - 0.020 * j
            _feather(
                s, [(xr, yr, zr), ((xr + xt) * 0.52, (yr + yt) * 0.48, (zr + zt) * 0.5), (xt, yt, zt)],
                base_w=0.009, max_w=0.016, thick=0.0040,
                vane_dir=(side * 0.30, 0.10, 0.94),
                tile=PLUMAGE_LIGHT if j < 2 else PLUMAGE_DARK,
                steps=10, ring_n=8, camber=0.13,
            )

    # Rear central nape feathers filling the back of the skull seamlessly
    for j in range(4):
        zr = z + 0.072 - 0.044 * j
        _feather(
            s,
            [(0.0, 0.098, zr), (0.0, 0.168, zr + 0.020), (0.0, 0.212, zr - 0.012)],
            base_w=0.014, max_w=0.025, thick=0.0050,
            vane_dir=(1.0, 0.0, 0.0),
            tile=PLUMAGE_DARK if j % 2 == 0 else PLUMAGE_LIGHT,
            steps=10, ring_n=8, camber=0.12,
        )

    # 4. BOLD HOOKED UPPER KERATIN BEAK (Head) — Proud Aquiline Falcon Maxilla + Cere + Nares!
    beak_culmen = [
        (0.0, -0.114, z - 0.007),  # Strong cere root directly under brass goggle bridge (z=1.658)
        (0.0, -0.188, z - 0.008),  # Proud arched raptor bridge (z=1.657)
        (0.0, -0.226, z - 0.042),  # Bold aquiline curve descending (z=1.623)
        (0.0, -0.214, z - 0.090),  # Razor-sharp hooked falcon tip (z=1.575)
    ]
    beak_tomium = [
        (0.0, -0.118, z - 0.048),  # Mouthline commissure (z=1.617)
        (0.0, -0.172, z - 0.054),  # Classic falcon tomial notch zone (z=1.611)
        (0.0, -0.204, z - 0.062),  # Sweeping down toward hook (z=1.603)
        (0.0, -0.214, z - 0.090),  # Meets hooked tip cleanly (z=1.575)
    ]
    ub_rows = []
    n_ub, ring_ub = 20, 18
    for j in range(n_ub):
        t = j / (n_ub - 1)
        p_top = _bezier(beak_culmen, t)
        p_bot = _bezier(beak_tomium, t)
        center = p_top.lerp(p_bot, 0.48)
        half_h = max(0.0014, (p_top - p_bot).length * 0.50)
        # Proud raptor beak width tapering from bold cere base (0.044) to razor hook
        half_w = max(0.0014, 0.044 * ((1.0 - t) ** 0.72) + 0.006 * sin(pi * t) * (1.0 - t))
        tooth = 0.0044 * exp(-((t - 0.46) / 0.12) ** 2)
        tang = (_bezier(beak_culmen, min(1.0, t + 0.04)) - _bezier(beak_culmen, max(0.0, t - 0.04))).normalized()
        up_v = (p_top - p_bot)
        up_v = up_v.normalized() if up_v.length > 1e-4 else Vector((0.0, 0.2, 1.0)).normalized()
        right_v = up_v.cross(tang)
        right_v = right_v.normalized() if right_v.length > 1e-4 else Vector((-1.0, 0.0, 0.0))
        up_v = tang.cross(right_v).normalized()

        ring = []
        for m in range(ring_ub):
            a = tau * m / ring_ub
            ca, sa = cos(a), sin(a)
            if sa >= 0.0:
                w_m = half_w * (abs(ca) ** 0.86) * (1.0 if ca >= 0 else -1.0)
                h_m = half_h * (sa ** 0.82)
            else:
                w_m = half_w * ca * (0.96 - 0.18 * (-sa))
                h_m = half_h * sa * 0.78 - tooth * (1.0 - abs(ca)) * (-sa)
            ring.append(tuple(center + right_v * w_m + up_v * h_m))
        ub_rows.append(ring)
    s.rings(ub_rows, KERATIN_BEAK, True, True)

    # Sculpted cere band & recessed oval falcon nares (nostrils) at upper beak base
    s.form([
        (z - 0.028, 0.044, 0.024, -0.124),
        (z - 0.014, 0.039, 0.022, -0.128),
        (z - 0.002, 0.026, 0.018, -0.126),
    ], AVIAN_SCALES, 22)
    for side in (-1, 1):
        s.orb((side * 0.021, -0.144, z - 0.020), (0.0052, 0.0068, 0.0040), DARK_TRIM, 10, 6)

    # Deep dark recessed inner buccal/throat cavity tucked 100% INSIDE the closed beak (zero peek at rest!)
    s.orb((0.0, -0.146, z - 0.046), (0.018, 0.022, 0.010), DARK_TRIM, 14, 8)

    # 5. TWIN-SUN BRASS-RIMMED OPTICAL FILTER ASTRO-PILOT GOGGLES (EXACT 45.jpg + Brief!)
    s.line([
        (-0.046, -0.150, z + 0.014),
        (-0.018, -0.156, z + 0.022),
        ( 0.000, -0.158, z + 0.024),
        ( 0.018, -0.156, z + 0.022),
        ( 0.046, -0.150, z + 0.014),
    ], 0.0058, BRASS, n=8)
    s.line([
        (-0.044, -0.146, z + 0.028),
        ( 0.000, -0.151, z + 0.032),
        ( 0.044, -0.146, z + 0.028),
    ], 0.0044, DARK_TRIM, n=7)

    # Weathered leather & steel goggle head-strap wrapping cleanly around temples & occiput under crest
    strap_back = [
        (-0.090, -0.114, z + 0.006),
        (-0.112, -0.026, z + 0.006),
        (-0.110,  0.068, z + 0.004),
        (-0.064,  0.126, z + 0.002),
        ( 0.000,  0.138, z + 0.000),
        ( 0.064,  0.126, z + 0.002),
        ( 0.110,  0.068, z + 0.004),
        ( 0.112, -0.026, z + 0.006),
        ( 0.090, -0.114, z + 0.006),
    ]
    _strap_ribbon(s, strap_back, 0.015, 0.0062, LEATHER, stitch_tile=BRASS)

    for side in (-1, 1):
        ang_g = side * 0.24
        fwd = Vector((sin(ang_g), -cos(ang_g), 0.0)).normalized()
        right_g = Vector((cos(ang_g), sin(ang_g), 0.0)).normalized()
        up_g = Vector((0.0, 0.0, 1.0))
        gc = Vector((side * 0.050, -0.128, z + 0.002))

        # Deep machined dark-slate optical barrel housing + stepped steel ring
        s.bar(gc - fwd * 0.010, gc + fwd * 0.024, 0.039, DARK_TRIM, 0.036, n=28)
        s.bar(gc + fwd * 0.018, gc + fwd * 0.027, 0.037, STEEL, 0.035, n=28)
        # Raised beveled aged-brass outer twin-sun filter bezel ring + 6 micro-rivets
        bezel_pts = [
            tuple(gc + fwd * 0.026 + right_g * (0.0335 * cos(a)) + up_g * (0.0335 * sin(a)))
            for a in np.linspace(0.0, tau, 31)
        ]
        s.line(bezel_pts, 0.0052, BRASS, n=8)
        for r_idx in range(6):
            ra = tau * r_idx / 6.0 + 0.3
            rp = gc + fwd * 0.029 + right_g * (0.035 * cos(ra)) + up_g * (0.035 * sin(ra))
            s.orb(rp, (0.0030, 0.0030, 0.0030), BRASS, 8, 5)

        # Curved reflective twin-sun tinted dark-teal optical filter glass outer lens (GLASS tile 9)
        lens_rows = []
        for rv in np.linspace(1.0, 0.04, 10):
            dome = 0.011 * (1.0 - rv * rv)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                lp = gc + fwd * (0.021 + dome) + right_g * (0.030 * rv * cos(a)) + up_g * (0.030 * rv * sin(a))
                row.append(tuple(lp))
            lens_rows.append(row)
        s.rings(lens_rows, GLASS, True, False)

        # Soft recessed twin-sun cyan optical filter lens glow (smooth optical gradient like 45.jpg, NO bullseye ring!)
        s.orb(gc + fwd * 0.0295, (0.0205, 0.0068, 0.0205), SIGNAL, 22, 10)

        # Sculpted brushed-steel & brass circular temple audio/filter ear-pod on goggle strap
        s.bar((side * 0.100, -0.022, z + 0.005), (side * 0.122, -0.022, z + 0.005), 0.027, STEEL, n=22)
        s.bar((side * 0.120, -0.022, z + 0.005), (side * 0.128, -0.022, z + 0.005), 0.019, BRASS, n=18)
        s.bar((side * 0.126, -0.022, z + 0.005), (side * 0.132, -0.022, z + 0.005), 0.011, DARK_TRIM, n=14)
        s.line([
            tuple(gc + right_g * (side * 0.036) + fwd * 0.010),
            (side * 0.098, -0.092, z + 0.005),
            (side * 0.116, -0.034, z + 0.005),
        ], 0.0085, STEEL, 0.0070, n=8)

    # 6. SHARP TRACKING AVIAN EYES / OPTICAL RETICLE CORES (Gaze group, exact pivot Z = 1.665!)
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ang_g = side * 0.24
        fwd = Vector((sin(ang_g), -cos(ang_g), 0.0)).normalized()
        right_g = Vector((cos(ang_g), sin(ang_g), 0.0)).normalized()
        up_g = Vector((0.0, 0.0, 1.0))
        ec = Vector((side * 0.050, -0.128, EYE_Z + 0.002)) + fwd * 0.0338
        # Rich amber-gold sculpted raptor iris disc framed inside the glowing cyan optical filter lens
        s.orb(ec, (0.0115, 0.0042, 0.0115), BRASS, 18, 8)
        # Sharp obsidian falcon pupil
        s.orb(ec + fwd * 0.0026, (0.0062, 0.0026, 0.0062), DARK_TRIM, 14, 6)
        # Crisp twin-sun specular star catchlight
        s.orb(ec + fwd * 0.0042 - right_g * 0.0038 + up_g * 0.0038, (0.0026, 0.0016, 0.0026), SIGNAL, 8, 5)

    # 7. ARTICULATED SPEAKING LOWER BEAK MANDIBLE (Lips group — ZERO separate human mouth!)
    # Pivot at (0.0, -0.145, LIPS_PIVOT_Z=1.624): all mandible vertices sit at dz = -0.007..-0.022.
    # At speech=0 (scale.y=1.0), lower mandible tucks cleanly inside the bold hooked upper beak.
    # At speech>0 (Reply), Lips scales on Y by (1.0 + speech*1.35), visibly articulating the beak open!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))

    lb_top = [
        (0.0, -0.116, LIPS_PIVOT_Z - 0.0075),  # Rear jaw hinge (z=1.6165)
        (0.0, -0.156, LIPS_PIVOT_Z - 0.0100),  # Mid lower cutting edge (z=1.6140)
        (0.0, -0.190, LIPS_PIVOT_Z - 0.0140),  # Forward taper (z=1.6100)
        (0.0, -0.204, LIPS_PIVOT_Z - 0.0185),  # Lower beak tip tucked neatly inside upper hook (z=1.6055)
    ]
    lb_bot = [
        (0.0, -0.114, LIPS_PIVOT_Z - 0.0215),  # Rear chin keel (z=1.6025)
        (0.0, -0.154, LIPS_PIVOT_Z - 0.0230),  # Mid chin keel (z=1.6010)
        (0.0, -0.188, LIPS_PIVOT_Z - 0.0225),  # Sweeping up toward lower tip (z=1.6015)
        (0.0, -0.204, LIPS_PIVOT_Z - 0.0185),  # Meets lower tip (z=1.6055)
    ]
    lb_rows = []
    n_lb, ring_lb = 16, 16
    for j in range(n_lb):
        t = j / (n_lb - 1)
        p_t = _bezier(lb_top, t)
        p_b = _bezier(lb_bot, t)
        center = p_t.lerp(p_b, 0.50)
        half_h = max(0.0012, (p_t - p_b).length * 0.50)
        half_w = max(0.0014, 0.034 * ((1.0 - t) ** 0.72) + 0.005 * sin(pi * t) * (1.0 - t))
        tang = (_bezier(lb_top, min(1.0, t + 0.05)) - _bezier(lb_top, max(0.0, t - 0.05))).normalized()
        up_v = (p_t - p_b)
        up_v = up_v.normalized() if up_v.length > 1e-4 else Vector((0.0, 0.0, 1.0))
        right_v = up_v.cross(tang)
        right_v = right_v.normalized() if right_v.length > 1e-4 else Vector((-1.0, 0.0, 0.0))
        up_v = tang.cross(right_v).normalized()

        ring = []
        for m in range(ring_lb):
            a = tau * m / ring_lb
            ca, sa = cos(a), sin(a)
            w_m = half_w * ca * (0.94 if sa > 0 else 0.86)
            h_m = half_h * (sa * 0.80 if sa > 0 else -((-sa) ** 0.85))
            ring.append(tuple(center + right_v * w_m + up_v * h_m))
        lb_rows.append(ring)
    s.rings(lb_rows, KERATIN_BEAK, True, True)

    # Dark inner buccal liner & pointed avian tongue nestled inside the lower mandible trough
    s.orb((0.0, -0.156, LIPS_PIVOT_Z - 0.0115), (0.020, 0.024, 0.0036), DARK_TRIM, 14, 6)
    s.orb((0.0, -0.166, LIPS_PIVOT_Z - 0.0108), (0.010, 0.018, 0.0026), SCARF_CLOTH, 12, 6)

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape (aviator scarf) and Flap0/Flap1
    (split flight-coat tails + fanned raptor tail feathers).

    Top attachment edges stay C1-pinned (zero tear/detachment) while lower scarf & tail feathers
    billow backward and outward cleanly with ZERO leg, knee, or backpack clipping.
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    if group == "Cape":
        # Flowing aviator scarf: buoyant backward wind-stream (+Y in Blender) + sinuous flutter wave
        wave_a = np.sin(x * 16.0 + t * 6.2) * 0.018 * pin
        wave_b = np.cos(x * 24.0 - t * 4.5) * 0.008 * pin
        dy = 0.165 * pin + 0.036 * (t ** 2) * np.cos(x * 9.0) + wave_a + wave_b
        dz = 0.052 * pin * t + 0.012 * np.cos(x * 12.0 + t * 5.0) * pin
        dx = 0.022 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.008 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral whip (+X) with delicate ribbon flutter
        sx = 0.135 * pin * (0.74 + 0.26 * np.cos(t * 4.6))
        sy = 0.034 * pin * np.sin(x * 11.0 + t * 5.0) + 0.018 * pin * t
        sz = 0.022 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split rear coat tails + fanned raptor tail feathers):
        # Flare cleanly backward (+Y) and outward (side * +X) with graceful feather fan bounce -> ZERO leg clip!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(x * 14.0 + t * 4.5) * 0.008 * pin
        dx = side * 0.034 * pin + ripple * 0.4
        dy = 0.062 * pin + ripple * 0.6
        dz = 0.026 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.048 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.020 * pin * np.sin(x * 10.0 + t * 4.2) + 0.010 * pin * t
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
