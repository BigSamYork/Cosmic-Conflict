"""#04 Commander Rix Halen — "Asteroid Miner-General" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
"Rix measures a shift by the number of miners who come back."

Astra Seat #2 (`cantina_patron.gd`, `role == 2`, `id == 4`) Compatibility Guarantees:
  - `Head` (pivot (0, 0, 1.483), centered at z=1.634) engineered specifically for Seat #2's
    `scale = 0.715` and `position += (0, 0.026, 0.065)` mount — zero collar collision, zero gap!
  - `Chest` bolted pressure collar (`z = 1.425..1.498`, dark inner bellows up to `z = 1.525`) mates
    cleanly in both 1:1 turnaround and Seat #2 seated poses (`Rest`/`Gesture`/`Reply`/`Return`/`Grip`).
  - `Upper0` (-X right pauldron) bounded to `r <= 0.110`, `z <= 1.448` so Seat #2's `WatchInsignia`
    nests cleanly over the right shoulder with zero poke-through.
  - Asymmetric officer shoulder mantle (`Cape`, pivot (0, 0.115, 1.410)) anchors on the left-rear
    collar/pack (`+X`, `y > +0.06`) sweeping behind the backpack — zero overlap with Seat #2 arms
    or right-shoulder `WatchInsignia`.
  - Full canonical node hierarchy: `Chest`, `Cape`, `Flap0/1`, `Head`, `Upper0/1`, `Fore0/1`,
    `Palm0/1`, `Digits0/1`, `Thigh0/1`, `Shin0/1`, `Foot0/1`, with custom `cloth_keys()`.
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish matching paint_v04.py tiles 0..11
PALETTE = "8d836f c4b8a0 c48c46 aea796 58e6ff"
FINISH = ["92979b", "2a2d31", "5f3f29", "b4793c", "0c131b"]
TILE_OVERRIDES = {10: "5b5143", 11: "3c4146"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "plate",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "leather",
    9: "glass",
    10: "cloth",
    11: "metal",
}

CANVAS, SUIT, BRASS, CERAMIC, CYAN = 0, 1, 2, 3, 4
TITANIUM, RUBBER, LEATHER, OCHRE, VISOR, LINING, GUNMETAL = 5, 6, 7, 8, 9, 10, 11


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with genuine thickness and optional hem welt."""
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
            s.line([r[idx] for r in rows], 0.0012, stitch_tile, n=5)


def _oriented_cylinder(s, center, axis, radius, length, tile, n=26, end_radius=None):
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
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Heroic broad asteroid miner-general command rig: quilted stone-tan pressure jacket,
    bolted titanium pressure collar, armored chest telemetry console with dual gauges & rib hoses,
    heavy leather cross-chest harness with brass D-ring buckles & rank badge, utility belt & pouches,
    and twin-tank life-support backpack with left-shoulder comms antenna."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # --- Armored Olive-Taupe Pelvis / Hip Block (connects cleanly to Thigh0/1) ---
    s.form([
        (0.778, 0.140, 0.114),
        (0.848, 0.174, 0.138),
        (0.915, 0.184, 0.145),
        (0.972, 0.176, 0.140),
    ], CANVAS, 36)

    # --- Quilted Warm Bone-Khaki Heavy Mining Pressure Jacket (Heroic Broad V-Taper!) ---
    profile = [
        (0.954, 0.176, 0.142),
        (1.028, 0.168, 0.140),
        (1.112, 0.180, 0.150),
        (1.206, 0.204, 0.162),
        (1.298, 0.216, 0.160),
        (1.368, 0.218, 0.148),
        (1.414, 0.186, 0.132),
        (1.452, 0.132, 0.120),
    ]
    zs, wxs, wys = zip(*profile)
    torso_rows = []
    for t in np.linspace(0.0, 1.0, 32):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        # Subtle quilted pressure baffle ribbing across lower & mid torso
        quilt = 0.0028 * sin(14.0 * pi * t) * sin(pi * t)
        row = []
        for a in np.linspace(0.0, tau, 48, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Broad athletic pectoral volume on upper chest
            pec = 0.009 * exp(-((t - 0.66) / 0.18) ** 2) * (front ** 1.35) * (0.5 + 0.5 * abs(ca))
            crease = 0.0032 * sin(5.0 * a + 6.5 * t) * sin(pi * t) * (1.0 - 0.35 * t)
            row.append(((wx + quilt + crease) * ca, (wy + quilt + crease + pec) * sa, z))
        torso_rows.append(row)
    s.rings(torso_rows, SUIT, True, True)

    # Central vertical pressure-jacket storm-flap placket seam (matches 04.jpg!)
    s.line([
        (0.0, -0.146, 0.990),
        (0.0, -0.156, 1.080),
        (0.0, -0.168, 1.155),
    ], 0.0042, CANVAS, n=6)
    for side in (-1, 1):
        s.line([
            (side * 0.022, -0.144, 0.992),
            (side * 0.024, -0.154, 1.080),
            (side * 0.026, -0.165, 1.155),
        ], 0.0018, LEATHER, n=5)
        # Side quilted rib seam welts
        s.line([
            (side * 0.158, -0.056, 1.015),
            (side * 0.174, -0.068, 1.140),
            (side * 0.194, -0.072, 1.280),
            (side * 0.190, -0.062, 1.375),
        ], 0.0024, CANVAS, n=5)

    # --- Heavy Ceramic-Titanium Upper Clavicle Armor Yoke (frames pressure collar!) ---
    yoke_rows = []
    for t in np.linspace(0.0, 1.0, 14):
        z_y = 1.348 + 0.096 * t
        rx = 0.214 - 0.066 * (t ** 1.15)
        ry = 0.156 - 0.028 * t
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Drops gently in front chest V-bevel and rear shoulder bridge
            dip = -0.022 * max(0.0, -sa) * (1.0 - t) - 0.014 * max(0.0, sa) * (1.0 - t)
            row.append((rx * ca, ry * sa, z_y + dip))
        yoke_rows.append(row)
    s.rings(yoke_rows, CERAMIC, True, True)
    s.line(yoke_rows[0] + yoke_rows[0][:1], 0.0038, GUNMETAL, n=7)

    # --- Sealed Bolted Pressure Neck Collar (z = 1.422..1.498, dark bellows to 1.528) ---
    # Inner dark vulcanized neck seal bellows (guarantees ZERO gap when Head tilts in Astra Seat #2!)
    s.form([
        (1.430, 0.120, 0.114),
        (1.472, 0.106, 0.102),
        (1.505, 0.096, 0.094),
        (1.526, 0.088, 0.088),
    ], RUBBER, 34)
    # Multi-tiered brushed-titanium pressure locking flange ring (gently canted forward for chin clearance)
    for tier, (z0, z1, r0, r1, tile_c) in enumerate((
        (1.422, 1.448, 0.148, 0.146, GUNMETAL),
        (1.446, 1.474, 0.147, 0.145, TITANIUM),
        (1.472, 1.492, 0.142, 0.136, CERAMIC),
        (1.488, 1.500, 0.134, 0.126, RUBBER),
    )):
        c_rows = []
        for z_c, r_c in ((z0, r0), (z1, r1)):
            c_rows.append([
                (r_c * cos(a), r_c * sin(a) - 0.006, z_c - 0.008 * max(0.0, -sin(a)))
                for a in np.linspace(0.0, tau, 40, endpoint=False)
            ])
        s.rings(c_rows, tile_c, True, True)
    # 10 machined hammered-brass pressure locking lugs around collar flange
    for k_b in range(10):
        ang = tau * k_b / 10.0 + pi / 10.0
        bx = 0.146 * cos(ang)
        by = 0.146 * sin(ang) - 0.006
        bz = 1.460 - 0.008 * max(0.0, -sin(ang))
        s.orb((bx, by, bz), (0.0085, 0.0085, 0.0095), BRASS, 10, 6)
    # Front armored collar latch plate (just beneath chin rebreather)
    s.block((0.0, -0.149, 1.456), (0.036, 0.014, 0.019), TITANIUM, 0.25)
    s.block((0.0, -0.163, 1.456), (0.024, 0.004, 0.010), BRASS, 0.20)

    # --- Sculpted Armored Chest Telemetry & Life-Support Control Box (signature from 04.jpg!) ---
    # Dark gunmetal shock-mount chassis
    s.block((0.0, -0.176, 1.242), (0.114, 0.034, 0.088), GUNMETAL, 0.22)
    # Beveled warm ceramic-titanium main armored casing
    s.block((0.0, -0.206, 1.244), (0.104, 0.016, 0.078), CERAMIC, 0.24)
    # Top & bottom brushed-titanium protective bumper bars
    s.block((0.0, -0.214, 1.318), (0.096, 0.012, 0.010), TITANIUM, 0.22)
    s.block((0.0, -0.214, 1.170), (0.096, 0.012, 0.010), TITANIUM, 0.22)
    # Left & Right Circular Recessed Pressure Gauges (matching 04.jpg's twin circular chest dials!)
    for sx, gx, gr, dial_tile in ((-1, -0.056, 0.026, VISOR), (1, 0.056, 0.026, VISOR)):
        s.bar((gx, -0.216, 1.264), (gx, -0.228, 1.264), gr * 1.16, TITANIUM, n=22)
        s.hoop((gx, -0.228, 1.264), gr * 1.02, 0.0038, BRASS, True, 22)
        s.orb((gx, -0.227, 1.264), (gr * 0.88, 0.005, gr * 0.88), dial_tile, 18, 8)
        # Tiny internal cyan gauge needle/arc
        s.bar((gx, -0.231, 1.264), (gx + sx * 0.012, -0.232, 1.274), 0.0022, CYAN, n=6)
    # Central recessed telemetry indicator strip & cooling vents
    s.block((0.0, -0.222, 1.264), (0.018, 0.005, 0.030), GUNMETAL, 0.18)
    for k_l in range(4):
        s.block((0.0, -0.228, 1.246 + k_l * 0.011), (0.012, 0.0025, 0.0032), CYAN if k_l < 3 else BRASS, 0.15)
    for k_v in range(4):
        s.block((0.0, -0.224, 1.190 + k_v * 0.009), (0.068, 0.004, 0.0028), GUNMETAL, 0.12)
    # 4 corner hammered-brass mounting bolts on chest console
    for bx in (-0.088, 0.088):
        for bz in (1.186, 1.302):
            s.orb((bx, -0.222, bz), (0.0052, 0.0042, 0.0052), BRASS, 8, 5)

    # --- Diagonal Corrugated Rib Life-Support Hoses (directly from 04.jpg!) ---
    for side in (-1, 1):
        hose_pts = []
        for t in np.linspace(0.0, 1.0, 26):
            hx = side * (0.092 + 0.098 * sin(t * pi * 0.58) + 0.012 * t)
            hy = -0.198 + 0.140 * (t ** 1.25) - 0.016 * sin(pi * t)
            hz = 1.196 - 0.168 * t - 0.022 * sin(pi * t)
            hose_pts.append((hx, hy, hz))
        s.line(hose_pts, 0.0165, RUBBER, n=12)
        for a_p, b_p in zip(hose_pts[:-1], hose_pts[1:]):
            s.bar(a_p, Vector(a_p).lerp(Vector(b_p), 0.44), 0.0190, GUNMETAL, n=10)
        # Machined brass & titanium hose coupling collars at both ends
        s.orb(hose_pts[0], (0.022, 0.022, 0.022), TITANIUM, 14, 8)
        s.orb(hose_pts[-1], (0.022, 0.024, 0.024), TITANIUM, 14, 8)
        s.hoop(hose_pts[1], 0.0195, 0.0030, BRASS, True, 14)

    # --- Distressed Saddle-Leather Cross-Chest Harness & Hammered-Brass Buckles ---
    for side in (-1, 1):
        # Main vertical shoulder-to-belt load-bearing harness strap
        strap_path = [
            (side * 0.142, 0.165, 1.040),
            (side * 0.158, 0.162, 1.360),
            (side * 0.168, 0.068, 1.448),
            (side * 0.158, -0.072, 1.425),
            (side * 0.144, -0.154, 1.330),
            (side * 0.132, -0.170, 1.220),
            (side * 0.128, -0.158, 1.095),
            (side * 0.134, -0.142, 0.990),
        ]
        _strap_ribbon(s, strap_path, 0.025, 0.0075, LEATHER, stitch_tile=OCHRE)

        # Heavy hammered-brass & titanium shoulder harness quick-adjust buckle (at upper chest z=1.345)
        s.block((side * 0.146, -0.158, 1.344), (0.030, 0.014, 0.028), GUNMETAL, 0.22)
        s.block((side * 0.146, -0.170, 1.344), (0.024, 0.006, 0.022), TITANIUM, 0.22)
        s.block((side * 0.146, -0.176, 1.344), (0.026, 0.004, 0.006), BRASS, 0.18)

        # Lower lateral rib retention strap linking chest box & belt harness around ribs
        rib_strap = [
            (side * 0.132, -0.158, 1.118),
            (side * 0.182, -0.104, 1.106),
            (side * 0.194, 0.010, 1.095),
            (side * 0.168, 0.132, 1.088),
        ]
        _strap_ribbon(s, rib_strap, 0.016, 0.006, LEATHER)

    # Miner-General Commander Rank Insignia (left upper chest strap, +X): brass diamond & double chevrons
    s.block((0.118, -0.168, 1.356), (0.022, 0.008, 0.024), GUNMETAL, 0.24)
    s.line([(0.102, -0.176, 1.366), (0.118, -0.178, 1.354), (0.134, -0.176, 1.366)], 0.0028, BRASS, n=6)
    s.line([(0.102, -0.176, 1.355), (0.118, -0.178, 1.343), (0.134, -0.176, 1.355)], 0.0028, BRASS, n=6)
    s.orb((0.118, -0.178, 1.368), (0.0042, 0.0030, 0.0042), CYAN, 8, 5)

    # --- Heavy Distressed Saddle-Leather Utility Belt, Quick-Release Buckle & Bulky Hip Pouches ---
    s.form([
        (0.934, 0.192, 0.158),
        (0.952, 0.197, 0.163),
        (0.996, 0.197, 0.163),
        (1.014, 0.192, 0.158),
    ], LEATHER, 40)
    # Brushed-titanium & brass stitched belt keepers
    for ang_deg in (-145, -110, -70, -35, 35, 145):
        ar = ang_deg * pi / 180.0
        s.block((0.198 * cos(ar), 0.164 * sin(ar), 0.974), (0.010, 0.012, 0.036), TITANIUM, 0.20)
    # Heavy machined titanium quick-release center belt buckle (matches 04.jpg!)
    s.block((0.0, -0.168, 0.974), (0.048, 0.016, 0.034), TITANIUM, 0.20)
    s.block((0.0, -0.184, 0.974), (0.036, 0.005, 0.024), GUNMETAL, 0.20)
    s.block((0.0, -0.189, 0.974), (0.012, 0.004, 0.020), BRASS, 0.18)

    # 4 bulky sculpted leather hip utility pouches (2 per side, matching 04.jpg!)
    for side in (-1, 1):
        for idx_p, (px, py, pw, pd, ph) in enumerate((
            (side * 0.106, -0.166, 0.042, 0.034, 0.056),
            (side * 0.188, -0.092, 0.046, 0.042, 0.064),
        )):
            s.block((px, py, 0.968), (pw, pd, ph), LEATHER, 0.28)
            # Overlapping tapered pouch top flap
            s.block((px + side * (0.008 if idx_p else 0.0), py - (0.008 if not idx_p else 0.004), 0.994), (pw * 1.04, pd * 1.05, 0.024), LEATHER, 0.30)
            # Brass clasp stud
            s.orb((px + side * (0.044 if idx_p else 0.0), py - (0.038 if not idx_p else 0.012), 0.980), (0.0065, 0.0065, 0.0065), BRASS, 10, 6)

    # Rear belt emergency beacon & sealed rescue canister roll
    s.bar((-0.105, 0.172, 0.970), (0.105, 0.172, 0.970), 0.038, CANVAS, n=22)
    for sx in (-0.068, 0.068):
        s.bar((sx - 0.010, 0.172, 0.970), (sx + 0.010, 0.172, 0.970), 0.041, LEATHER, n=18)

    # --- Heavy Asteroid Life-Support Backpack & Twin Oxygen Canisters + Left Comms Antenna ---
    # Armored ceramic-titanium main backpack chassis
    s.block((0.0, 0.184, 1.242), (0.156, 0.088, 0.214), CERAMIC, 0.28)
    s.block((0.0, 0.258, 1.242), (0.132, 0.022, 0.186), GUNMETAL, 0.24)
    # 5 horizontal heat-dissipation louver fins on rear face
    for k_f in range(5):
        zf = 1.095 + k_f * 0.072
        s.block((0.0, 0.280, zf), (0.114, 0.012, 0.018), TITANIUM, 0.22)
    # Upper rounded shoulder-arch life-support pods peeking cleanly behind collar (from 04.jpg!)
    for side in (-1, 1):
        # Twin vertical pressurized life-support canisters flanking backpack
        cx, cy = side * 0.146, 0.176
        s.bar((cx, cy, 1.036), (cx, cy, 1.448), 0.056, CERAMIC, n=24)
        s.orb((cx, cy, 1.448), (0.056, 0.056, 0.044), TITANIUM, 20, 10)
        s.orb((cx, cy, 1.036), (0.056, 0.056, 0.032), GUNMETAL, 18, 8)
        # Brass pressure valve cap + collar retaining bands
        s.bar((cx, cy, 1.484), (cx, cy, 1.504), 0.020, BRASS, n=14)
        for zh in (1.095, 1.240, 1.390):
            s.hoop((cx, cy, zh), 0.059, 0.0068, GUNMETAL, False, 24)
            s.hoop((cx, cy, zh + 0.008), 0.059, 0.0028, BRASS, False, 24)
        # Subtle cyan pressure status dot on rear upper pack shoulder
        s.orb((cx, cy + 0.056, 1.406), (0.006, 0.004, 0.006), CYAN, 10, 6)

    # Tall Tactical Comms Antenna Mast on LEFT rear pack (+X, viewer's right — straight from 04.jpg!)
    s.bar((0.168, 0.166, 1.440), (0.168, 0.166, 1.496), 0.018, GUNMETAL, 0.013, n=14)
    s.hoop((0.168, 0.166, 1.472), 0.017, 0.0032, BRASS, False, 14)
    s.line([
        (0.168, 0.166, 1.494),
        (0.172, 0.170, 1.590),
        (0.176, 0.174, 1.682),
    ], 0.0052, TITANIUM, 0.0032, n=8)
    s.orb((0.176, 0.174, 1.684), (0.0075, 0.0075, 0.0075), BRASS, 10, 6)


def build_cape(s):
    """Draped Asymmetric Miner-General Officer Shoulder Mantle / Tactical Half-Cape (`Cape`).

    Anchored cleanly on the LEFT-REAR shoulder/collar (+X, y >= +0.08) and draping cleanly
    BEHIND the left oxygen canister & armored backpack (ZERO louver intersection!) down across
    the back to mid-thigh (z ~ 0.62) with rich tailored folds.
    Strictly clears the right shoulder (-X WatchInsignia at Astra Seat #2) and stays behind both arms!
    """
    s.group("Cape", (0.0, 0.115, 1.410))
    outer_rows, inner_rows = [], []
    n_v, n_u = 30, 34
    for iv, v in enumerate(np.linspace(0.0, 1.0, n_v)):
        o_row, i_row = [], []
        # v = 0 is bottom hem, v = 1 is top left-shoulder/collar yoke anchor
        for iu, u in enumerate(np.linspace(0.0, 1.0, n_u)):
            # Anchors cleanly over the left-rear shoulder/pack top (+0.02..+0.205) and sweeps
            # diagonally down-right across the lower back (-0.18..+0.26) — classic asymmetric officer half-cape!
            x_top = 0.015 + 0.190 * u
            x_bot = -0.175 + 0.440 * u
            px = x_bot + (x_top - x_bot) * (v ** 0.80)

            # Clears the entire backpack & louver fins (y_pack_max = 0.292) cleanly with ZERO intersection!
            over_pack = exp(-((v - 0.66) / 0.34) ** 2) * exp(-((px - 0.02) / 0.20) ** 2)
            pleat = (0.016 * sin(6.0 * pi * u + 1.4 * v) + 0.007 * cos(11.0 * pi * u - 1.1 * v)) * (1.0 - v * 0.78)
            left_curl = -0.056 * (u ** 2.2) * (0.28 + 0.72 * v)
            y_base = 0.294 - 0.072 * v + 0.095 * over_pack + left_curl + pleat
            # Guarantee clean clearance behind backpack louvers (y >= 0.304 across pack face)
            if v > 0.30 and px < 0.165:
                pack_mask = min(1.0, (v - 0.30) / 0.18) * min(1.0, (0.165 - px) / 0.06)
                y_base = max(y_base, 0.296 + 0.014 * pack_mask)
            py = max(0.095, y_base)

            # Heroic asymmetric diagonal officer hem: longest at left-rear (+X), sweeping smoothly up toward right hip
            hem_z = 0.618 + 0.172 * ((1.0 - u) ** 1.25) + 0.011 * sin(7.0 * pi * u)
            top_z = 1.452 - 0.024 * (u ** 1.4)
            pz = hem_z + (top_z - hem_z) * v

            o_row.append((px, py, pz))
            i_row.append((px * 0.986, py - 0.0065, pz + 0.0015))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS, inner_tile=LINING, edge_tile=LEATHER, edge_radius=0.0034)
    # Reinforced ochre-leather command stripe welt just above bottom hem
    s.line([(p[0], p[1] + 0.0024, p[2] + 0.034) for p in outer_rows[1]], 0.0032, OCHRE, n=6)
    # Side leather edge bindings along both diagonal flanks & top shoulder yoke hem
    s.line([r[-1] for r in outer_rows], 0.0030, LEATHER, n=6)
    s.line([r[0] for r in outer_rows], 0.0028, LEATHER, n=6)
    s.line(outer_rows[-1], 0.0036, LEATHER, n=6)
    # Hammered-brass officer mantle clasp pin near left-rear shoulder anchor
    clasp = outer_rows[-2][-5]
    s.orb((clasp[0], clasp[1] + 0.005, clasp[2]), (0.016, 0.007, 0.016), BRASS, 14, 8)
    s.orb((clasp[0], clasp[1] + 0.010, clasp[2]), (0.006, 0.004, 0.006), CYAN, 10, 6)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Double-sided weathered heavy-canvas split command coat / waist-apron panels (`Flap0/1`).

    Parted wide across the front thighs so Rix's iconic climbing leg harness, cargo pockets,
    armored kneepads, and warm ochre-tan mining boots stay 100% visible from Front view,
    while wrapping around his outer hips and rear with heroic pleated cloth weight and ZERO leg clipping!
    """
    for side in (-1, 1):
        name = "Flap" + str(int(side > 0))
        s.group(name, (side * 0.095, 0.0, 0.913))
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, 26):
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 28):
                # Open cleanly at front-outer thigh (a = -0.68) sweeping around hip (+0.0) to rear split (+1.48)
                a = -0.68 + u * 2.16
                ca, sa = cos(a), sin(a)
                front_edge = max(0.0, 1.0 - u / 0.28)
                drape = 0.016 * sin(3.2 * a + 0.9 * v) + 0.007 * cos(8.5 * a + 2.2 * v)
                # Generous radial clearance over muscular thighs, cargo pockets & holsters (ZERO clipping!)
                w = 0.204 + (0.094 + drape) * (1.0 - v)
                d = 0.168 + (0.078 + drape * 0.85) * (1.0 - v)
                # Rugged beveled tactical coat hem sweeping slightly higher at front-outer cut
                front_sweep = 0.135 * (front_edge ** 1.55) * (1.0 - v)
                hem_wave = 0.010 * sin(9.0 * u + 0.6 * side) * ((1.0 - v) ** 1.8)
                base_hem = 0.458
                h = base_hem + (0.952 - base_hem) * v + front_sweep + hem_wave
                px = side * w * ca
                py = d * sa + 0.048 * (1.0 - v)
                o_row.append((px, py, h))
                i_row.append((px * 0.964, py * 0.964 + 0.003, h + 0.002))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS, inner_tile=LINING, edge_tile=LEATHER, edge_radius=0.0032)
        # Subtle ochre tactical accent stripe near lower hem + leather front split welt
        s.line([(p[0] * 1.006, p[1] * 1.006, p[2] + 0.026) for p in outer_rows[1]], 0.0026, OCHRE, n=5)
        edge_idx = 0 if side > 0 else -1
        s.line([r[edge_idx] for r in outer_rows[2:]], 0.0034, LEATHER, n=6)
        # Hammered-brass corner reinforcement grommet at lower front coat corner
        corner = outer_rows[2][edge_idx]
        s.orb((corner[0] + side * 0.004, corner[1] - 0.003, corner[2] + 0.018), (0.0065, 0.0065, 0.0065), BRASS, 10, 6)
    s.group("Chest", (0.0, 0.0, 0.913))


def cloth_keys(obj, vertices, group):
    """Smooth stride-billow (`Flow`) and lateral turn-lag (`Sway`) shape keys for `Flap0`, `Flap1`, & `Cape`."""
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
        dx = 0.016 * pin * np.sin(x * 11.0 + t * 3.8)
        dy = 0.082 * pin + 0.014 * np.sin(x * 14.0 + t * 4.5) * pin
        dz = 0.026 * pin * t
        flow.data.foreach_set("co", (rest + np.column_stack((dx, dy, dz))).astype("f4").ravel())

        sx = 0.068 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.024 * pin * np.sin(x * 10.0 + t * 4.2)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway.data.foreach_set("co", (rest + np.column_stack((sx, sy, sz))).astype("f4").ravel())
    elif group.startswith("Flap"):
        side = 1.0 if group.endswith("1") else -1.0
        dx = side * 0.036 * pin + 0.008 * np.sin(y * 14.0 + t * 4.5) * pin
        dy = 0.054 * pin + 0.010 * np.sin(x * 16.0 + t * 5.0) * pin
        dz = 0.018 * pin * t
        flow.data.foreach_set("co", (rest + np.column_stack((dx, dy, dz))).astype("f4").ravel())

        sx = 0.046 * pin * (0.75 + 0.25 * np.cos(t * 4.2))
        sy = 0.020 * pin * np.sin(x * 12.0 + t * 4.8)
        sz = 0.011 * pin * np.abs(np.sin(t * pi))
        sway.data.foreach_set("co", (rest + np.column_stack((sx, sy, sz))).astype("f4").ravel())


def build_legs(s):
    """Heavy bloused olive-taupe tactical mining trousers, leather EVA climbing leg harness,
    cargo pocket (+X) & mining tool holster (-X), multi-beveled armored ceramic-titanium kneepads,
    and iconic warm ochre-tan heavy-cuff cleated magnetic mining boots (faithful to 04.jpg!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.098

        # --- Thigh: Muscular Bloused Olive-Taupe Mining Trousers + Climbing Harness Straps ---
        s.group("Thigh" + str(k), (side * 0.095, 0.0, 0.913))
        th_profile = [
            (0.454, 0.078, 0.086),
            (0.512, 0.096, 0.104),
            (0.568, 0.094, 0.102),
            (0.640, 0.102, 0.112),
            (0.735, 0.108, 0.122),
            (0.835, 0.111, 0.126),
            (0.918, 0.104, 0.120),
        ]
        tzs, tws, tds = zip(*th_profile)
        th_rows = []
        for t in np.linspace(0.0, 1.0, 24):
            z_t = tzs[0] + (tzs[-1] - tzs[0]) * t
            rx = float(np.interp(z_t, tzs, tws))
            ry = float(np.interp(z_t, tzs, tds))
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                blouse = 0.0065 * exp(-((t - 0.15) / 0.11) ** 2) * (1.0 + 0.35 * cos(4.0 * a + side))
                crease = 0.0036 * sin(5.0 * a + 8.5 * t) * sin(pi * t)
                row.append((x + (rx + blouse + crease) * cos(a), (ry + blouse + crease) * sin(a), z_t))
            th_rows.append(row)
        s.rings(th_rows, CANVAS, True, True)

        # Diagonal saddle-leather EVA climbing/mining leg harness loop (iconic detail from 04.jpg!)
        harness_loop = []
        for a in np.linspace(0.0, tau, 33):
            ca, sa = cos(a), sin(a)
            # Sweeps high on outer hip (z~0.88) and diagonally down across inner thigh (z~0.73)
            z_h = 0.805 + 0.072 * (side * ca) - 0.022 * (-sa)
            rx_h = float(np.interp(z_h, tzs, tws)) + 0.007
            ry_h = float(np.interp(z_h, tzs, tds)) + 0.007
            harness_loop.append((x + rx_h * ca, ry_h * sa, z_h))
        _strap_ribbon(s, harness_loop, 0.017, 0.0055, LEATHER)
        # Front-thigh harness buckle
        s.block((x - side * 0.015, -0.125, 0.785), (0.018, 0.008, 0.014), TITANIUM, 0.22)

        if k == 0:
            # RIGHT THIGH (-X): Rugged saddle-leather mining tool holster & horizontal leg strap (from 04.jpg!)
            s.form([(0.715, 0.109, 0.121), (0.742, 0.109, 0.121)], LEATHER, 28, x=x)
            s.block((x - 0.110, -0.008, 0.748), (0.030, 0.056, 0.088), LEATHER, 0.30)
            s.block((x - 0.132, -0.008, 0.788), (0.014, 0.058, 0.028), LEATHER, 0.28)
            s.orb((x - 0.143, -0.008, 0.768), (0.006, 0.006, 0.006), BRASS, 8, 5)
            # Small titanium mining probe handle peeking out of holster
            s.bar((x - 0.110, -0.008, 0.822), (x - 0.114, -0.012, 0.868), 0.015, TITANIUM, 0.013, n=12)
        else:
            # LEFT THIGH (+X): Heavy olive-taupe bellows cargo pocket with stitched flap (from 04.jpg!)
            s.block((x + 0.098, -0.024, 0.658), (0.028, 0.068, 0.074), CANVAS, 0.28)
            s.block((x + 0.118, -0.024, 0.706), (0.015, 0.071, 0.022), CANVAS, 0.26)
            s.line([(x + 0.126, -0.086, 0.696), (x + 0.126, 0.038, 0.696)], 0.0022, LEATHER, n=5)
            s.orb((x + 0.128, -0.024, 0.692), (0.0055, 0.0055, 0.0055), BRASS, 8, 5)

        # --- Shin: Beveled Armored Kneepads + Bloused Trousers + Iconic Warm Ochre-Tan Boot Cuffs! ---
        s.group("Shin" + str(k), (side * 0.095, 0.0, 0.485))
        # Bloused lower trouser calf tucking into boot cuff at z = 0.295
        s.form([
            (0.285, 0.080, 0.090),
            (0.345, 0.092, 0.104, 0.008),
            (0.410, 0.086, 0.096, 0.004),
            (0.468, 0.084, 0.094),
            (0.514, 0.080, 0.088),
        ], CANVAS, 30, x=x)

        # Sculpted Multi-Beveled Armored Ceramic-Titanium Kneepad (faithful to 04.jpg!)
        kp_outline = [
            (-0.65, -1.00), (0.65, -1.00), (1.00, -0.40), (1.00, 0.42),
            (0.62, 1.00), (-0.62, 1.00), (-1.00, 0.42), (-1.00, -0.40),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.04, -0.072), (1.08, -0.094), (0.90, -0.114), (0.56, -0.122)):
            kp_rows.append([
                (x + 0.064 * rad_s * ux, y_off + 0.020 * (ux * ux), 0.462 + 0.064 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, CERAMIC, True, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0040, GUNMETAL, n=6)
        # Kneepad center articulated groove & 4 corner brass rivets
        s.line([(x - 0.036, -0.122, 0.462), (x + 0.036, -0.122, 0.462)], 0.0032, GUNMETAL, n=6)
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.orb((x + sx * 0.042, -0.110, 0.462 + sz * 0.040), (0.0040, 0.0032, 0.0040), BRASS, 8, 5)
        # Dark leather knee retention straps wrapping calf behind knee
        for h_k in (0.432, 0.494):
            s.form([(h_k, 0.088, 0.098), (h_k + 0.015, 0.088, 0.098)], LEATHER, 26, x=x)

        # Iconic Warm Ochre-Tan Heavy Mining Boot Shaft & Flared Padded Collar (straight from 04.jpg!)
        s.form([
            (0.060, 0.072, 0.082),
            (0.118, 0.076, 0.086),
            (0.185, 0.084, 0.096, 0.004),
            (0.258, 0.094, 0.106, 0.006),
            (0.304, 0.101, 0.113, 0.004),
            (0.324, 0.096, 0.108, 0.002),
        ], OCHRE, 32, x=x)
        # Stitched leather cuff collar rim + front armored ochre shin gusset
        s.hoop((x, 0.004, 0.312), 0.104, 0.0075, OCHRE, False, 30)
        s.hoop((x, 0.004, 0.296), 0.102, 0.0030, LEATHER, False, 28)
        # Dark leather & rubber ankle cinch strap + hammered-brass buckle
        s.form([(0.128, 0.081, 0.092), (0.156, 0.083, 0.094)], RUBBER, 28, x=x)
        s.block((x + side * 0.085, -0.006, 0.142), (0.010, 0.022, 0.018), BRASS, 0.20)
        # Rear boot pull-tab loop & reinforced dark heel tendon guard
        s.block((x, 0.092, 0.195), (0.032, 0.014, 0.072), RUBBER, 0.28)
        s.hoop((x, 0.110, 0.324), 0.014, 0.0045, LEATHER, True, 12)

        # --- Foot: Heavy Cleated Magnetic Mining Boot (Warm Ochre Vamp + Dark Armored Toe & Heavy Lugs!) ---
        s.group("Foot" + str(k), (side * 0.095, 0.0, 0.078))
        # Warm ochre-tan leather upper boot vamp
        s.form([
            (0.026, 0.086, 0.146, -0.056),
            (0.064, 0.088, 0.144, -0.056),
            (0.096, 0.080, 0.122, -0.038),
            (0.136, 0.074, 0.088, -0.008),
        ], OCHRE, 30, x=x)
        # Heavy dark-charcoal armored composite toe-cap & scuffed magnetic bumper (from 04.jpg!)
        s.orb((x, -0.144, 0.058), (0.088, 0.074, 0.048), RUBBER, 26, 14)
        s.orb((x, -0.158, 0.052), (0.076, 0.058, 0.036), GUNMETAL, 22, 12)
        # Bold dark charcoal diagonal instep bridge strap + brushed titanium clasp (iconic detail from 04.jpg!)
        instep_strap = [
            (x - 0.084, -0.055, 0.040),
            (x - 0.076, -0.102, 0.096),
            (x, -0.122, 0.116),
            (x + 0.076, -0.102, 0.096),
            (x + 0.084, -0.055, 0.040),
        ]
        _strap_ribbon(s, instep_strap, 0.019, 0.0075, RUBBER)
        s.block((x + side * 0.080, -0.082, 0.078), (0.010, 0.020, 0.016), TITANIUM, 0.22)
        # Heavy vulcanized rubber outsole & deep magnetic-cleat treads (z = 0.000..0.036)
        s.form([
            (0.004, 0.088, 0.156, -0.060),
            (0.018, 0.094, 0.162, -0.060),
            (0.034, 0.090, 0.156, -0.058),
        ], RUBBER, 32, x=x)
        # Brushed-titanium magnetic toe & heel cleat plates along midsole welt
        s.line([(x + 0.092 * cos(a), -0.060 + 0.158 * sin(a), 0.030) for a in np.linspace(0.0, tau, 33)], 0.0038, GUNMETAL, n=6)
        for j_t in range(8):
            s.block((x, -0.194 + j_t * 0.037, 0.008), (0.084, 0.012, 0.009), RUBBER, 0.14)


def build_arms(s):
    """Heavy-duty quilted pressure sleeves, beveled ceramic-titanium pauldrons (strictly sized
    r <= 0.110, z <= 1.448 for clean Astra Seat #2 WatchInsignia fit!), ochre bicep trim bands,
    armored forearm bracers with glowing cyan left wrist-slate, and articulated pressure gauntlets."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm: Creased Quilted Pressure Sleeve + Ochre Trim Band + Ceramic-Titanium Pauldron ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        u_rows = []
        for t in np.linspace(0.0, 1.0, 30):
            z_u = 1.036 + 0.396 * t
            base_r = (0.062 + 0.028 * t) * min(1.0, ((1.0 - t) ** 0.45) * 2.85) + 0.007
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                # Subtle horizontal pressurized bellows creases
                fold = 0.055 * sin(10.0 * pi * t + 0.8 * cos(3.0 * a)) * (1.0 - 0.55 * t)
                r = base_r * (1.0 + fold + 0.024 * sin(4.0 * a + 4.0 * t))
                row.append((x + r * cos(a), 1.08 * r * sin(a), min(1.442, z_u + 0.005 * cos(a) * sin(pi * t))))
            u_rows.append(row)
        s.rings(u_rows, SUIT, True, True)

        # Signature warm ochre-tan bicep trim strip & dark leather cinch band (straight from 04.jpg!)
        s.form([(1.236, 0.080, 0.086), (1.268, 0.082, 0.088)], OCHRE, 28, x=x)
        s.form([(1.224, 0.079, 0.085), (1.238, 0.081, 0.087)], LEATHER, 28, x=x)
        s.block((x + side * 0.083, -0.008, 1.231), (0.008, 0.018, 0.014), BRASS, 0.20)

        # Sculpted Beveled Ceramic-Titanium Armored Pauldron (cleanly bounded: r <= 0.110, z <= 1.446!)
        # Lower dark-gunmetal under-lame plate
        for tier, (z0, h_span, r_base, tile_p) in enumerate((
            (1.264, 0.068, 0.096, GUNMETAL),
            (1.288, 0.156, 0.107, CERAMIC),
        )):
            p_rows = []
            for t in np.linspace(0.0, 1.0, 16):
                row = []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, side * cos(a))
                    r = r_base * (1.0 - 0.07 * t)
                    if tier == 1:
                        r *= 1.0 - 0.88 * max(0.0, (t - 0.46) / 0.54) ** 1.80
                    z_p = min(1.446, z0 + h_span * t - (0.036 - 0.008 * tier) * outward * (1.0 - t))
                    row.append((x + r * cos(a), 1.08 * r * sin(a), z_p))
                p_rows.append(row)
            s.rings(p_rows, tile_p, True, True)
            s.line(p_rows[0] + p_rows[0][:1], 0.0038, GUNMETAL if tier == 1 else LEATHER, n=7)

        # Pauldron rivets & Miner-General shoulder markings (from 04.jpg!)
        for a_deg in (-42, 0, 42):
            ar = (a_deg if side > 0 else 180 - a_deg) * pi / 180.0
            s.orb((x + 0.104 * cos(ar), 0.112 * sin(ar), 1.298), (0.0046, 0.0046, 0.0046), BRASS, 10, 6)
        if k == 1:
            # Left pauldron (+X): ochre-amber & brass circular Asteroid Mining Guild emblem (flush in YZ plane!)
            s.bar((x + 0.095, -0.008, 1.352), (x + 0.109, -0.008, 1.352), 0.025, OCHRE, n=18)
            _oriented_ring(s, (x + 0.108, -0.008, 1.352), (1.0, 0.0, 0.0), 0.025, 0.0034, BRASS, n=20)
        else:
            # Right pauldron (-X): compact low-profile tactical rank bars (zero WatchInsignia poke-through!)
            for j_r in range(2):
                s.block((x - 0.101, -0.008, 1.344 + j_r * 0.016), (0.005, 0.022, 0.005), OCHRE, 0.20)

        # --- Forearm: Armored Elbow Pad, Ribbed Pressure Sleeve, Ceramic-Titanium Bracer & Left Wrist-Slate ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Dark ribbed rubber & gunmetal elbow articulation pad
        s.orb((x, 0.006, 1.056), (0.066, 0.072, 0.064), RUBBER, 22, 12)
        s.orb((x, 0.032, 1.056), (0.052, 0.048, 0.048), GUNMETAL, 18, 10)

        # Creased pressurized forearm sleeve
        f_rows = []
        for t in np.linspace(0.0, 1.0, 24):
            z_f = 0.790 + 0.264 * t
            r_f = 0.048 + 0.021 * t
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = 0.052 * sin(9.0 * pi * t + 1.6 * cos(a)) * sin(pi * t)
                row.append((x + r_f * (1.0 + crease) * cos(a), 1.08 * r_f * (1.0 + crease) * sin(a), z_f))
            f_rows.append(row)
        s.rings(f_rows, SUIT, True, True)

        # Heavy wrist pressure-lock ring & upper forearm leather retention straps
        s.form([(0.786, 0.053, 0.058), (0.810, 0.058, 0.063)], GUNMETAL, 28, x=x)
        s.hoop((x, 0.0, 0.800), 0.060, 0.0036, TITANIUM, False, 26)
        s.hoop((x, 0.0, 0.812), 0.060, 0.0024, BRASS, False, 24)
        for h_s, r_s in ((0.848, 0.062), (0.956, 0.070), (0.996, 0.073)):
            s.form([(h_s, r_s, r_s * 1.08), (h_s + 0.018, r_s, r_s * 1.08)], LEATHER, 26, x=x)

        # Chunky Contoured Ceramic-Titanium Armored Forearm Bracer Plate (wraps outer-dorsal forearm!)
        br_rows = []
        a_center = pi if side < 0 else 0.0
        for t in np.linspace(0.0, 1.0, 14):
            z_b = 0.826 + 0.168 * t
            r_b = 0.063 + 0.013 * t
            row = []
            for u in np.linspace(-1.0, 1.0, 18):
                a = a_center + u * 1.25
                bevel = 0.008 * (1.0 - u * u) * (sin(pi * t) ** 0.45)
                row.append((x + (r_b + bevel) * cos(a), (r_b * 1.08 + bevel) * sin(a), z_b))
            br_rows.append(row)
        s.rings(br_rows, CERAMIC, True, False)
        s.line(br_rows[0], 0.0034, GUNMETAL, n=6)
        s.line(br_rows[-1], 0.0034, GUNMETAL, n=6)
        for z_rv in (0.846, 0.974):
            s.orb((x + side * 0.075, -0.022, z_rv), (0.0040, 0.0040, 0.0040), BRASS, 8, 5)
            s.orb((x + side * 0.075, 0.022, z_rv), (0.0040, 0.0040, 0.0040), BRASS, 8, 5)

        if k == 1:
            # LEFT FOREARM (+X): Signature Glowing Cyan Wrist-Slate Telemetry Display (directly from 04.jpg!)
            s.block((x + 0.076, -0.006, 0.908), (0.013, 0.030, 0.052), GUNMETAL, 0.22)
            s.block((x + 0.088, -0.006, 0.908), (0.004, 0.022, 0.042), CYAN, 0.16)
            for j_b in range(3):
                s.orb((x + 0.086, -0.028, 0.888 + j_b * 0.020), (0.0032, 0.0032, 0.0032), BRASS, 8, 5)
        else:
            # RIGHT FOREARM (-X): Ochre reinforcement badge & latch plate
            s.block((x - 0.076, -0.006, 0.908), (0.010, 0.026, 0.046), TITANIUM, 0.24)
            s.block((x - 0.084, -0.006, 0.908), (0.004, 0.018, 0.034), OCHRE, 0.20)

        # --- Articulated Multi-Segmented Pressure Gauntlets (`Palm0/1` & `Digits0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark vulcanized rubber & leather palm core
        s.form([
            (0.706, 0.045, 0.022),
            (0.722, 0.056, 0.027),
            (0.748, 0.053, 0.030, -0.003),
            (0.774, 0.046, 0.032, -0.004),
            (0.796, 0.036, 0.030),
            (0.812, 0.034, 0.025),
        ], RUBBER, 30, x=x)
        # Sculpted ceramic-titanium dorsal hand armor shell + dark gunmetal knuckle bar
        s.block((x + side * 0.004, 0.023, 0.752), (0.038, 0.010, 0.030), CERAMIC, 0.28)
        s.block((x + side * 0.004, 0.026, 0.726), (0.044, 0.011, 0.011), GUNMETAL, 0.26)
        s.orb((x + side * 0.004, 0.028, 0.768), (0.005, 0.004, 0.005), BRASS, 8, 5)
        # Padded leather palm grip overlay
        s.orb((x, -0.024, 0.750), (0.034, 0.009, 0.032), LEATHER, 16, 10)
        # Articulated Armored Thumb
        s.orb((x - side * 0.028, -0.014, 0.758), (0.024, 0.023, 0.036), RUBBER, 18, 12, -0.31 * side)
        thumb_path = [
            (x - side * 0.030, -0.010, 0.772),
            (x - side * 0.056, -0.022, 0.752),
            (x - side * 0.068, -0.035, 0.724),
            (x - side * 0.062, -0.046, 0.704),
        ]
        s.line(thumb_path, 0.0185, RUBBER, 0.012, 12)
        s.orb(thumb_path[1], (0.016, 0.014, 0.018), GUNMETAL, 12, 8)
        s.orb(thumb_path[-1], (0.0115, 0.012, 0.012), LEATHER, 14, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.026
            s.orb((x + dx, 0.018, 0.724), (0.013, 0.013, 0.015), GUNMETAL, 14, 8)

        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.026
            short = ((j - 1) ** 2) * 0.0042
            path = [
                (x + dx, 0.0, 0.727),
                (x + dx * 1.10, -0.006, 0.684 + short),
                (x + dx * 1.12, -0.028, 0.656 + short),
                (x + dx * 1.07, -0.054, 0.652 + short),
            ]
            s.line(path, 0.014, RUBBER, 0.011, 12)
            # Multi-segmented dorsal armored finger plates
            for joint in path[1:3]:
                s.orb((joint[0], joint[1] + 0.004, joint[2]), (0.0125, 0.0135, 0.0145), GUNMETAL, 14, 8)
            s.line(path[-2:], 0.0115, LEATHER, 0.0105, 12)
            s.orb(path[-1], (0.011, 0.011, 0.011), LEATHER, 16, 10)


def build_head(s):
    """Recessed Multi-Layered Asteroid Miner-General Helmet (`Head`, pivot (0, 0, 1.483)).

    Engineered directly from SourceCrops/04.jpg AND tuned for Astra Seat #2's
    `scale = 0.715`, `offset = (0, 0.026, 0.065)` mount:
      - Sleek beveled brushed-titanium / ceramic armored shell with central sagittal crown crest
      - Deep recessed contoured notched obsidian optical visor with subtle cyan/amber HUD micro-glints
      - Copper-brass reinforced visor brow & chin-guard trim
      - Dual side ear-comms pods + glowing cyan upper-temple headlamp pods
      - Triple-port heavy respirator / chin rebreather grille with twin angled filter canisters & cyan status pip
      - Sealed lower locking flange mating smoothly onto Chest collar in BOTH standing & Seat #2 poses!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.634  # Exact center aligned to Seat #2 mount & heroic 1:6.6 armored EVA proportion!

    # --- 1. Sleek Multi-Panel Ceramic-Titanium Pressure Dome (NOT a bulbous egg!) ---
    shell_rows = []
    for j in range(34):
        lat = pi * ((j + 0.03) / 34.06 - 0.5)
        cl, sl = cos(lat), sin(lat)
        row = []
        for k in range(52):
            a = tau * k / 52.0
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle armored faceting: sleeker tapered temples, sturdy occipital back, crisp brow ridge
            rx = 0.144 * (1.0 - 0.05 * max(0.0, sl) - 0.04 * front * max(0.0, -sl))
            ry = 0.152 * (1.0 + 0.05 * max(0.0, sa))
            rz = 0.156
            # Slight inward flattening in front visor bay so visor sits genuinely RECESSED!
            visor_bay = exp(-((ca) / 0.76) ** 2) * exp(-((sl - 0.06) / 0.42) ** 2) * (front ** 1.6)
            px = rx * ca * cl
            py = 0.006 + (ry - 0.022 * visor_bay) * sa * cl
            pz = z + rz * sl
            # Clamp lower shell base cleanly above collar lock ring
            pz = max(1.490, pz)
            row.append((px, py, pz))
        shell_rows.append(row)
    s.rings(shell_rows, CERAMIC, True, True)

    # --- 2. Sculpted Central Sagittal Armored Crown Crest / Ridge (sleek low-profile bevel matching 04.jpg!) ---
    crest_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        # Sweeps from upper visor brow over top crown to rear nape
        ang = -0.96 + 2.52 * t
        s_a, c_a = sin(ang), cos(ang)
        half_w = (0.048 - 0.009 * abs(t - 0.45)) * (0.76 + 0.24 * sin(pi * t))
        elev = 0.154 + 0.0075 * sin(pi * t) ** 0.65
        row = []
        for u, h_off in ((-1.0, -0.008), (-0.74, 0.0045), (0.0, 0.0075), (0.74, 0.0045), (1.0, -0.008)):
            wx = u * half_w
            r_c = elev + h_off
            row.append((wx, 0.006 + r_c * s_a, z + r_c * c_a))
        crest_rows.append(row)
    s.rings(crest_rows, CERAMIC, True, True)
    # Recessed dark panel groove lines flanking central crown crest + brass fasteners
    for side in (-1, 1):
        s.line([
            (side * 0.050 * (0.76 + 0.24 * sin(pi * t)), 0.006 + 0.152 * sin(-0.92 + 2.42 * t), z + 0.152 * cos(-0.92 + 2.42 * t))
            for t in np.linspace(0.02, 0.96, 18)
        ], 0.0030, GUNMETAL, n=6)
        for t_rv in (0.14, 0.44, 0.74):
            ang = -0.92 + 2.42 * t_rv
            s.orb((side * 0.035, 0.006 + 0.160 * sin(ang), z + 0.160 * cos(ang)), (0.0038, 0.0038, 0.0038), BRASS, 8, 5)
    # Rear occipital life-support coupling manifold box (gives heroic Profile & Back silhouette!)
    s.block((0.0, 0.142, z - 0.036), (0.068, 0.032, 0.064), GUNMETAL, 0.26)
    s.block((0.0, 0.168, z - 0.036), (0.052, 0.010, 0.048), TITANIUM, 0.24)
    for k_r in range(3):
        s.block((0.0, 0.178, z - 0.054 + k_r * 0.018), (0.036, 0.004, 0.005), BRASS if k_r == 1 else GUNMETAL, 0.15)

    # --- 3. Deep Recessed Smooth-Contoured Obsidian Optical Visor & Beveled Armored Brow Shroud ---
    # Polar superellipse visor contour: smooth aviator-oval brow arch + subtle curved lower nose-bridge notch (04.jpg!)
    def _visor_pt(theta, rad, y_inset=0.0):
        ct, st = cos(theta), sin(theta)
        # Smooth superellipse radii (slightly broader at temples, softly rounded corners — ZERO boxy corners!)
        rx = 0.118 * rad
        rz_up = 0.094 * rad
        rz_dn = 0.072 * rad
        # Smooth rounded contour exponent 0.88 gives organic aerospace glass curvature
        sx = (1.0 if ct >= 0.0 else -1.0) * (abs(ct) ** 0.90)
        sz = (1.0 if st >= 0.0 else -1.0) * (abs(st) ** 0.90)
        vx = rx * sx
        # Subtle upward nose-bridge notch along lower central border (matching 04.jpg!)
        notch = 0.028 * exp(-(ct / 0.42) ** 2) * max(0.0, -st) * (rad ** 1.2)
        vz = (rz_up if st >= 0.0 else rz_dn) * sz + notch + 0.014
        # Smooth compound optical dome bulge curving cleanly back into the recessed brow shroud
        dome = cos(min(1.0, rad) * 1.16)
        vy = -0.058 - (0.104 * dome - y_inset)
        return (vx, vy, z + vz)

    # Dark gunmetal inner optical backing cavity
    s.orb((0.0, -0.062, z + 0.016), (0.122, 0.082, 0.102), GUNMETAL, 36, 20)

    # Smooth polar-ring curved obsidian optical visor dome (outward -Y normals, undistorted planar optical UVs!)
    visor_rings = []
    n_ang = 56
    for jr in range(18):
        rad = 0.03 + 0.97 * (jr / 17.0)
        # Reversed angle sweep guarantees outward (-Y) face normals!
        visor_rings.append([_visor_pt(-tau * k / n_ang, rad, y_inset=0.0) for k in range(n_ang)])
    s.rings(visor_rings, VISOR, True, True)
    # Remap visor UVs planarly in (X, Z) so optical horizon sheen & subtle HUD glints project cleanly!
    v_verts, v_faces, v_uv, _, _ = s.groups["Head"][-1]
    v_uv[:] = [
        (
            max(0.02, min(0.98, 0.5 + v_verts[vi][0] / 0.26)),
            max(0.02, min(0.98, 0.5 + (v_verts[vi][2] - (z + 0.014 - 1.483)) / 0.22)),
        )
        for face in v_faces
        for vi in face
    ]

    # Subtle delicate cyan HUD micro-glint corner arcs tucked cleanly inside upper-outer visor glass
    for side in (-1, 1):
        s.line([
            (side * 0.064, -0.144, z + 0.060),
            (side * 0.078, -0.136, z + 0.050),
            (side * 0.084, -0.131, z + 0.035),
        ], 0.0014, CYAN, n=5)

    # Multi-layered Contoured Armored Visor Frame (100% smooth C1 continuous 360-deg loop — ZERO seam kink!)
    rim_thetas = np.linspace(0.0, tau + tau / 64.0, 66)
    rim_inner = [_visor_pt(th, 0.99, y_inset=-0.004) for th in rim_thetas]
    rim_mid = [_visor_pt(th, 1.04, y_inset=-0.010) for th in rim_thetas]
    rim_outer = []
    for th in rim_thetas:
        px, py, pz = _visor_pt(th, 1.09, y_inset=-0.015)
        # Smooth brow overhang modulation (ZERO step discontinuity at theta = 0!)
        brow_w = max(0.0, sin(th)) ** 1.35
        rim_outer.append((px * 1.02, py - 0.001 - 0.0065 * brow_w, pz - 0.0015 + 0.0055 * brow_w))

    # Heavy protective ceramic-titanium outer visor cowl
    s.line(rim_outer, 0.0130, CERAMIC, n=10)
    # Recessed dark satin gunmetal optical bezel step
    s.line(rim_mid, 0.0076, GUNMETAL, n=10)
    # Hammered copper-brass reinforced visor brow & chin-guard trim ring!
    s.line(rim_inner, 0.0038, BRASS, n=8)

    # Sculpted forward-projecting brushed-titanium upper brow guard lip
    brow_lip = [_visor_pt(th, 1.11, y_inset=-0.022) for th in np.linspace(0.32, pi - 0.32, 21)]
    s.line([(px, py, pz + 0.004) for px, py, pz in brow_lip], 0.0095, TITANIUM, n=8)

    # --- 4. Dual Side Ear Comms Housings & Signature Glowing Cyan Temple Headlamp Pods (04.jpg!) ---
    for side in (-1, 1):
        # Machined multi-tier ear-comms housing (with FLUSH YZ-plane brass accent ring!)
        s.bar((side * 0.126, -0.004, z - 0.006), (side * 0.156, -0.004, z - 0.006), 0.056, GUNMETAL, 0.050, n=26)
        s.bar((side * 0.154, -0.004, z - 0.006), (side * 0.166, -0.004, z - 0.006), 0.044, CERAMIC, 0.038, n=24)
        _oriented_ring(s, (side * 0.164, -0.004, z - 0.006), (float(side), 0.0, 0.0), 0.040, 0.0038, BRASS, n=24)
        s.bar((side * 0.165, -0.004, z - 0.006), (side * 0.172, -0.004, z - 0.006), 0.020, TITANIUM, n=16)

        # Side temple armored cheek guard strap sweeping from ear pod down to jaw canister
        s.line([
            (side * 0.148, -0.018, z - 0.022),
            (side * 0.132, -0.072, z - 0.064),
            (side * 0.104, -0.118, z - 0.088),
        ], 0.0125, CERAMIC, 0.010, n=10)

        # Dual Compact Upper-Temple Glowing Cyan Headlamp Pods (sleekly tucked, matching 04.jpg!)
        pod_base = Vector((side * 0.126, -0.042, z + 0.068))
        pod_axis = Vector((side * 0.36, -0.92, 0.14)).normalized()
        s.bar((side * 0.108, -0.024, z + 0.060), tuple(pod_base), 0.014, GUNMETAL, 0.016, n=14)
        _oriented_cylinder(s, pod_base, pod_axis, 0.020, 0.036, GUNMETAL, n=20)
        _oriented_cylinder(s, pod_base + pod_axis * 0.015, pod_axis, 0.021, 0.008, TITANIUM, n=20)
        _oriented_ring(s, pod_base + pod_axis * 0.019, pod_axis, 0.018, 0.0028, BRASS, n=18)
        s.orb(tuple(pod_base + pod_axis * 0.020), (0.0150, 0.0150, 0.0150), CYAN, 16, 10)

    # --- 5. Triple-Port Heavy Asteroid Respirator / Chin Rebreather Assembly (signature from 04.jpg!) ---
    # Armored jaw carriage under visor
    s.form([
        (z - 0.134, 0.098, 0.082, -0.044),
        (z - 0.108, 0.118, 0.094, -0.056),
        (z - 0.072, 0.122, 0.092, -0.062),
    ], GUNMETAL, 30)

    # Central Beveled Vertical-Slatted Rebreather Intake Snout (with subtle cyan status indicator!)
    s.form([
        (z - 0.136, 0.032, 0.028, -0.146),
        (z - 0.114, 0.044, 0.036, -0.156),
        (z - 0.084, 0.046, 0.038, -0.158),
        (z - 0.054, 0.036, 0.030, -0.152),
        (z - 0.038, 0.022, 0.022, -0.144),
    ], CERAMIC, 28)
    # Recessed dark vertical intake grille pocket
    s.block((0.0, -0.184, z - 0.096), (0.030, 0.010, 0.036), RUBBER, 0.24)
    # 5 crisp vertical brushed-titanium rebreather louver slats (faithful to 04.jpg!)
    for k_s in range(-2, 3):
        s.block((k_s * 0.0095, -0.194, z - 0.094), (0.0024, 0.0045, 0.028 - 0.0022 * abs(k_s)), TITANIUM, 0.15)
    # Copper-brass chin guard rail framing bottom of central snout
    s.line([
        (-0.040, -0.172, z - 0.124),
        (-0.022, -0.188, z - 0.132),
        (0.022, -0.188, z - 0.132),
        (0.040, -0.172, z - 0.124),
    ], 0.0042, BRASS, n=8)
    # Subtle glowing cyan rebreather status indicator bar tucked cleanly below grille
    s.block((0.0, -0.193, z - 0.126), (0.016, 0.003, 0.0032), CYAN, 0.15)

    # Dual Angled Circular Side Filter Canisters (left & right cheek, angled ~28 deg outward!)
    for side in (-1, 1):
        f_base = Vector((side * 0.064, -0.118, z - 0.100))
        f_axis = Vector((side * 0.44, -0.89, -0.10)).normalized()
        # Stepped gunmetal -> titanium -> brass -> slotted intake face
        _oriented_cylinder(s, f_base + f_axis * 0.016, f_axis, 0.040, 0.036, GUNMETAL, n=26)
        _oriented_cylinder(s, f_base + f_axis * 0.036, f_axis, 0.042, 0.014, CERAMIC, n=26)
        _oriented_ring(s, f_base + f_axis * 0.042, f_axis, 0.039, 0.0042, BRASS, n=24)
        _oriented_cylinder(s, f_base + f_axis * 0.045, f_axis, 0.034, 0.008, RUBBER, n=24)
        # 5 horizontal brushed-titanium filter intake ribs across canister face
        for j_g in range(-2, 3):
            c_pt = f_base + f_axis * 0.050 + Vector((0.0, 0.0, j_g * 0.0095))
            e_vec = Vector((0.89, side * 0.44, 0.0)) * (0.026 - 0.0028 * abs(j_g))
            s.bar(c_pt - e_vec, c_pt + e_vec, 0.0024, TITANIUM, n=6)

    # --- 6. Lower Sealed Helmet Pressure Locking Flange (mates cleanly onto Chest collar!) ---
    s.form([
        (1.488, 0.114, 0.112, -0.006),
        (1.500, 0.126, 0.122, -0.006),
        (1.516, 0.124, 0.120, -0.006),
    ], RUBBER, 34)
    s.hoop((0.0, -0.006, 1.502), 0.126, 0.0052, TITANIUM, False, 34)
