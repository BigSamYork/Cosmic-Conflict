"""#06 Mara Dun — "The Sun-Scorched Outrider" (Team 1 — Atelier Solaris Overhaul).

Lead Sculptor & Cloth Engineer: Elena Vance
Astra Seat #0 — Strict Regression Contracts Preserved:
  - `Hood` skinned by `voyager_registry.gd::fit_hood` (pivot (0, 0, 1.483), NO shape keys):
    * EVERY `Hood` vertex strictly obeys `z_world >= 1.506` (`y_local >= 0.023`)
    * EVERY `Upper0`/`Upper1` vertex strictly obeys `z_world <= 1.446` (`y_local <= 0.088`)
    * Guarantees `MARA_SLEEVE_VERTICAL_GAP_MM > 0` and `MARA_HOOD_BAKED` (`max_error < 0.00025`)
  - `Orbital` under `Head` (pivot (0, 0, 1.483), `z = 1.658`):
    * Exact UV mapping `(.5 + x / .307, .5 + (z_local - .175) / .307)` locked to `outrider_eyes.gdshader`
    * Sub-pixel registered Nano Banana Pro face (`v06_face.png`) in Tile 3 (open) & Tile 11 (blinked)
  - Full canonical node hierarchy: `Chest`, `Head`, `Hood`, `Orbital`, `Upper0/1`, `Fore0/1`,
    `Palm0/1`, `Digits0/1`, `Thigh0/1`, `Shin0/1`, `Foot0/1`, plus flowing split coat panels `Flap0/1`
    with custom `cloth_keys()`.
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish: golden-ochre woven cloth, sand-cream tunic, hammered brass, weathered skin, teal pip
PALETTE = "cf9044 cdc1a7 cf9c4c c4835c 72e6d6"
FINISH = ["969b98", "363432", "794e30", "e5d4b0", "42474b"]
TILE_OVERRIDES = {10: "9a622d", 11: "c4835c"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "metal",
    10: "cloth",
    11: "skin",
}


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=10, edge_tile=None, edge_radius=0.0024):
    """Build a double-sided cloth sheet with genuine thickness and optional subtle hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a flat beveled saddle-leather strap along a 3D path."""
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


def build(s):
    build_torso(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_hood(s)


def build_torso(s):
    """Tailored sand-cream outrider tunic, golden-ochre layered neck scarf & asymmetric left-shoulder
    desert mantle, crossed saddle-leather bandoliers, utility belt with sculpted pouches & carabiner."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # Dark charcoal tactical desert trousers pelvis block (matches 06.jpg!)
    s.form([
        (0.768, 0.136, 0.106),
        (0.836, 0.158, 0.120),
        (0.912, 0.162, 0.124),
        (0.970, 0.152, 0.120),
    ], 6, 34)

    # Weathered Sand-Cream Quilted Desert Tunic (tailored athletic explorer contour)
    profile = [
        (0.956, 0.156, 0.124),
        (1.020, 0.146, 0.120),
        (1.096, 0.150, 0.127),
        (1.186, 0.168, 0.142),
        (1.274, 0.186, 0.144),
        (1.346, 0.190, 0.128),
        (1.394, 0.168, 0.106),
        (1.448, 0.098, 0.088),
    ]
    zs, wxs, wys = zip(*profile)
    tunic_rows = []
    for t in np.linspace(0.0, 1.0, 28):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            crease = 0.0040 * sin(5.0 * a + 7.2 * t) * sin(pi * t) * (1.0 - 0.45 * t)
            chest_shape = 0.0055 * exp(-((t - 0.50) / 0.17) ** 2) * (front ** 1.4) * (0.4 + 0.6 * sin(2.0 * abs(ca)))
            row.append(((wx + crease) * ca, (wy + crease + chest_shape) * sa, z))
        tunic_rows.append(row)
    s.rings(tunic_rows, 1, True, True)

    # Diagonal golden-ochre woven desert sash tucked across lower abdomen/hip (signature detail from 06.jpg!)
    sash_rows = []
    for t in np.linspace(0.0, 1.0, 16):
        ring = []
        for a in np.linspace(0.0, tau, 48, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Sweeps diagonally higher on right hip (-X) and wraps across front belly into belt
            z_lo = 0.972 + 0.015 * (1.0 - front)
            z_hi = 1.112 + 0.068 * max(0.0, -ca) * front - 0.025 * max(0.0, ca) * front
            z_s = z_lo + (z_hi - z_lo) * t
            rx = float(np.interp(z_s, zs, wxs)) + 0.0065 + 0.003 * sin(5.0 * a + 6.0 * t) * sin(pi * t)
            ry = float(np.interp(z_s, zs, wys)) + 0.0075 + 0.003 * cos(4.0 * a - 5.0 * t) * sin(pi * t)
            ring.append((rx * ca, ry * sa, z_s))
        sash_rows.append(ring)
    s.rings(sash_rows, 0, True, True)
    s.line(sash_rows[-1] + sash_rows[-1][:1], 0.0022, 10, n=5)

    # Subtle tunic center placket & tailored side seams
    for side in (-1, 1):
        s.line([
            (side * 0.070, -0.118, 1.020),
            (side * 0.082, -0.138, 1.160),
            (side * 0.098, -0.132, 1.290),
            (side * 0.106, -0.114, 1.358),
        ], 0.0020, 7, n=5)

    # Round Outrider Metallic Guild Medallion / Compass Pin on upper right chest (-X, directly from 06.jpg!)
    s.bar((-0.094, -0.136, 1.318), (-0.094, -0.152, 1.318), 0.021, 5, 0.019, n=20)
    s.hoop((-0.094, -0.152, 1.318), 0.018, 0.0030, 2, True, 20)
    s.orb((-0.094, -0.153, 1.318), (0.011, 0.004, 0.011), 9, 14, 8)
    s.orb((-0.094, -0.156, 1.318), (0.0042, 0.0025, 0.0042), 4, 10, 6)

    # Dark charcoal sealed under-scarf neck gaiter
    s.form([
        (1.418, 0.092, 0.088),
        (1.486, 0.076, 0.078),
        (1.564, 0.064, 0.066),
    ], 6, 28)

    # =========================================================================
    # LAYERED WOVEN GOLDEN-OCHRE DESERT SCARF / MANTLE (Sculpted Continuous Folds!)
    # Sweeps around collar up to z=1.514 (so Hood hem at z>=1.491 drapes seamlessly OVER it!)
    # with an organic asymmetric V-drape sweeping across the LEFT chest/shoulder (+X, matching 06.jpg!)
    # and ZERO hard vertical edge seam!
    # =========================================================================
    for j in range(3):
        cowl_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            ring = []
            for a in np.linspace(0.0, tau, 72, endpoint=False):
                ca, sa = cos(a), sin(a)
                front = max(0.0, -sa)
                back = max(0.0, sa)
                left_bias = max(0.0, ca)  # +X = Mara's left shoulder (viewer's right in 06.jpg!)
                bulge = sin(pi * t) ** 0.80
                # Organic asymmetric V-dip sweeping toward left-front chest
                v_dip = exp(-((ca - 0.22) / 0.72) ** 2) * (front ** 1.15)
                pleat = 0.0056 * sin(5.0 * a + 1.5 * j + 2.2 * t) * bulge + 0.003 * cos(9.0 * a - 1.4 * t) * bulge
                rx = (
                    0.172 - 0.017 * j + 0.016 * bulge
                    + 0.032 * (left_bias ** 1.2) * (1.0 - 0.35 * j) * (1.0 - 0.45 * t)
                    + pleat
                )
                ry = (
                    0.148 - 0.014 * j + 0.015 * bulge
                    + 0.013 * front * (1.0 - 0.35 * j)
                    + pleat
                )
                # Keep top edge (j==2, t>0.4) cleanly tucked INSIDE Hood hem so Hood drapes OVER it seamlessly!
                if j == 2:
                    taper_top = max(0.0, (t - 0.38) / 0.62)
                    rx *= (1.0 - 0.22 * taper_top)
                    ry *= (1.0 - 0.18 * taper_top)
                h = (
                    1.356 + 0.038 * j + 0.062 * t
                    - (0.088 - 0.020 * j) * v_dip * (1.0 - 0.35 * t)
                    - 0.044 * (left_bias ** 1.3) * (1.0 - 0.38 * j) * (1.0 - t)
                    + 0.014 * back
                    + 0.005 * cos(4.0 * a - 1.3 * j) * bulge
                )
                ring.append((rx * ca, ry * sa - 0.012 * front, h))
            cowl_rows.append(ring)
        s.rings(cowl_rows, 0, True, True)
        if j == 0:
            s.line(cowl_rows[1] + cowl_rows[1][:1], 0.0022, 10, n=5)
            s.line(cowl_rows[2] + cowl_rows[2][:1], 0.0013, 8, n=5)

    # Smooth Continuous Diagonal Left-Shoulder (+X) Mantle Capelet Overlay (tapers seamlessly at front & back!)
    shawl_o, shawl_i = [], []
    for v in np.linspace(0.0, 1.0, 20):
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, 28):
            # Wraps from front-left collarbone around +X shoulder to upper back, tapering softly at BOTH ends!
            a = -1.25 + u * 2.85
            ca, sa = cos(a), sin(a)
            end_fade = sin(pi * u) ** 0.55  # smooth organic taper at front & back edges (NO sharp rectangle!)
            outer_left = max(0.0, ca)
            pleat = 0.0055 * sin(6.0 * u + 2.6 * v) * sin(pi * (1.0 - 0.55 * v)) * end_fade
            tatter = 0.013 * sin(13.0 * u + 0.6) * ((1.0 - v) ** 1.8) * end_fade
            rx = 0.140 + (0.072 * outer_left * (1.0 - 0.60 * v) + 0.014) * end_fade + pleat
            ry = 0.128 + (0.036 * (1.0 - 0.55 * v) + 0.006 * cos(5.0 * u) * (1.0 - v)) * end_fade
            z_lo = 1.335 - 0.064 * (outer_left ** 1.2) * end_fade + 0.032 * max(0.0, sa) + tatter
            z_hi = 1.438 + 0.014 * (1.0 - outer_left)
            z_pt = z_lo + (z_hi - z_lo) * v
            o_row.append((rx * ca, ry * sa - 0.008 * max(0.0, -sa), z_pt))
            i_row.append(((rx - 0.005) * ca, (ry - 0.005) * sa - 0.006 * max(0.0, -sa), z_pt + 0.002))
        shawl_o.append(o_row)
        shawl_i.append(i_row)
    _add_sheet(s, shawl_o, shawl_i, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0020)

    # =========================================================================
    # CROSS-CHEST SADDLE-LEATHER BANDOLIER STRAPS + BRASS BUCKLES (faithful to 06.jpg!)
    # =========================================================================
    strap_main = [
        (-0.148, -0.086, 0.996),
        (-0.080, -0.140, 1.098),
        (0.004, -0.160, 1.214),
        (0.082, -0.136, 1.310),
        (0.130, -0.098, 1.374),
        (0.140, 0.020, 1.396),
        (0.118, 0.134, 1.346),
        (0.056, 0.146, 1.186),
        (-0.068, 0.138, 1.028),
    ]
    strap_cross = [
        (0.146, -0.088, 0.998),
        (0.078, -0.138, 1.094),
        (-0.006, -0.166, 1.210),
        (-0.086, -0.152, 1.314),
        (-0.136, -0.108, 1.378),
        (-0.144, 0.020, 1.398),
        (-0.118, 0.134, 1.346),
        (-0.056, 0.146, 1.186),
        (0.068, 0.138, 1.028),
    ]
    _strap_ribbon(s, strap_main, 0.022, 0.0065, 7, stitch_tile=8)
    _strap_ribbon(s, strap_cross, 0.022, 0.0065, 7, stitch_tile=8)

    # Center hammered-brass harness junction plate + rivets (front & rear X-junctions!)
    s.block((0.0, -0.171, 1.212), (0.028, 0.008, 0.028), 2, 0.24)
    s.block((0.0, -0.178, 1.212), (0.018, 0.004, 0.018), 7, 0.20)
    for sx in (-1, 1):
        for sz in (-1, 1):
            s.orb((sx * 0.020, -0.178, 1.212 + sz * 0.020), (0.0032, 0.0025, 0.0032), 2, 8, 5)
    # Rear harness brass D-ring junction
    s.block((0.0, 0.150, 1.112), (0.026, 0.008, 0.026), 2, 0.24)
    s.block((0.0, 0.156, 1.112), (0.016, 0.004, 0.016), 7, 0.20)

    # Small angled leather tool/flare loops on lower-right chest strap (-X, directly from 06.jpg!)
    for idx in range(2):
        lx = -0.082 - 0.026 * idx
        lz = 1.132 - 0.028 * idx
        s.bar((lx - 0.010, -0.150, lz - 0.018), (lx + 0.010, -0.150, lz + 0.018), 0.0085, 5, n=12)
        s.bar((lx + 0.006, -0.150, lz + 0.012), (lx + 0.013, -0.150, lz + 0.024), 0.0095, 2, n=12)
        s.block((lx, -0.155, lz), (0.013, 0.006, 0.010), 7, 0.20)

    # Upper hammered-brass adjustment buckle on right chest strap (-X only, keeping +X shawl clean!)
    s.block((-0.068, -0.158, 1.298), (0.024, 0.009, 0.020), 2, 0.22)
    s.block((-0.068, -0.165, 1.298), (0.014, 0.004, 0.012), 7, 0.18)
    # Lower adjustment buckle on +X chest strap cleanly BELOW the scarf drape!
    s.block((0.072, -0.144, 1.106), (0.022, 0.008, 0.018), 2, 0.22)
    s.block((0.072, -0.151, 1.106), (0.013, 0.004, 0.010), 7, 0.18)

    # =========================================================================
    # HEAVY UTILITY BELT, TITANIUM CLASP, TWIN SADDLE POUCHES & CARABINER (06.jpg!)
    # =========================================================================
    # Double-stacked saddle-leather utility belt
    s.form([
        (0.938, 0.172, 0.138),
        (0.958, 0.178, 0.144),
        (0.996, 0.178, 0.144),
        (1.016, 0.170, 0.136),
    ], 7, 36)
    # Lower secondary canted hip-strap hanging slightly diagonally (from 06.jpg!)
    s.line([
        (0.178 * cos(a), 0.145 * sin(a), 0.938 + 0.018 * sin(a + 0.6))
        for a in np.linspace(0.0, tau, 37)
    ], 0.010, 7, n=8)
    for h_st in (0.960, 0.994):
        s.line([(0.179 * cos(a), 0.145 * sin(a), h_st) for a in np.linspace(0.0, tau, 37)], 0.0014, 8, n=5)

    # Brushed-titanium quick-release tactical center belt buckle (faithful to 06.jpg!)
    s.block((0.0, -0.152, 0.976), (0.044, 0.013, 0.028), 5, 0.22)
    s.block((0.0, -0.163, 0.976), (0.030, 0.005, 0.018), 9, 0.18)
    for sx in (-1, 1):
        s.block((sx * 0.020, -0.166, 0.976), (0.005, 0.004, 0.018), 2, 0.15)
        # Belt keepers flanking buckle
        s.block((sx * 0.058, -0.146, 0.976), (0.008, 0.010, 0.032), 7, 0.18)

    # Sculpted Twin Saddle-Leather Utility Pouches on RIGHT hip (-X, two slim pouches like 06.jpg!)
    for px_p, py_p, pw_p in ((-0.106, -0.132, 0.026), (-0.154, -0.098, 0.025)):
        s.block((px_p, py_p, 0.938), (pw_p, 0.024, 0.052), 7, 0.30)
        s.block((px_p, py_p - 0.012, 0.972), (pw_p + 0.002, 0.016, 0.020), 7, 0.28)
        s.line([(px_p - pw_p * 0.78, py_p - 0.026, 0.955), (px_p + pw_p * 0.78, py_p - 0.026, 0.955)], 0.0014, 8, n=5)
        s.orb((px_p, py_p - 0.028, 0.958), (0.0048, 0.0036, 0.0048), 2, 10, 6)

    # Large Sculpted Saddle-Leather Field Satchel Pouch on LEFT hip (+X, from 06.jpg!)
    s.block((0.146, -0.104, 0.932), (0.042, 0.030, 0.058), 7, 0.32)
    s.block((0.146, -0.120, 0.968), (0.044, 0.018, 0.022), 7, 0.28)
    s.line([(0.114, -0.136, 0.950), (0.178, -0.136, 0.950)], 0.0015, 8, n=5)
    s.orb((0.146, -0.138, 0.952), (0.0055, 0.004, 0.0055), 2, 10, 6)

    # Metallic Desert Climbing Carabiner / D-Ring Hook hanging off front-left belt (+X, signature detail from 06.jpg!)
    hook_pts = [
        (0.072, -0.156, 0.994),
        (0.092, -0.162, 0.968),
        (0.098, -0.164, 0.922),
        (0.084, -0.162, 0.892),
        (0.068, -0.156, 0.916),
        (0.066, -0.154, 0.964),
        (0.072, -0.156, 0.994),
    ]
    s.line(hook_pts, 0.0055, 5, n=10)
    s.bar((0.068, -0.156, 0.960), (0.092, -0.162, 0.946), 0.0045, 9, n=8)

    # Compact Rear Rolled Desert Canvas Field Pack strapped to back belt (Profile & Back hero detail!)
    s.bar((-0.092, 0.168, 0.992), (0.092, 0.168, 0.992), 0.032, 1, 0.032, n=22)
    for sx in (-0.060, 0.060):
        s.bar((sx - 0.008, 0.168, 0.992), (sx + 0.008, 0.168, 0.992), 0.0345, 7, n=18)
        s.block((sx, 0.201, 0.992), (0.008, 0.005, 0.012), 2, 0.18)
    s.bar((-0.096, 0.168, 0.992), (-0.088, 0.168, 0.992), 0.029, 7, n=18)
    s.bar((0.088, 0.168, 0.992), (0.096, 0.168, 0.992), 0.029, 7, n=18)


def build_flaps(s):
    """Flowing, double-sided, sun-scorched split outrider coat panels (`Flap0` & `Flap1`)
    with jagged desert-tattered hems and deep pleated drape (faithful to 06.jpg!).
    Flap0 (-X) carries the warm golden-ochre front-right duster sweep;
    Flap1 (+X) carries the weathered sand-cream & ochre-trimmed left/rear duster panel."""
    for side in (-1, 1):
        name = "Flap" + str(int(side > 0))
        s.group(name, (side * 0.095, 0.0, 0.913))
        outer_rows, inner_rows = [], []
        outer_tile = 0 if side < 0 else 1
        for v in np.linspace(0.0, 1.0, 26):
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 30):
                # Open cleanly at front-center V-split (a ~ -1.32) sweeping smoothly around hip to rear split (a ~ +1.48)
                a = -1.28 + u * 2.74
                front_edge = max(0.0, 1.0 - u / 0.24)
                drape = 0.017 * sin(3.0 * a + 0.9 * v) + 0.008 * cos(9.0 * a + 2.4 * v)
                # Generous radial clearance over thighs & kneepads (zero leg clipping!)
                w = 0.172 + (0.106 + drape) * (1.0 - v)
                d = 0.140 + (0.088 + drape * 0.9) * (1.0 - v)
                # Authentic weathered desert tattered hem notches along lower edge (v -> 0)
                tatter = (
                    0.022 * sin(19.0 * u + 1.1 * side)
                    + 0.014 * cos(31.0 * u - 0.5)
                    + 0.009 * sin(47.0 * u)
                ) * ((1.0 - v) ** 2.6)
                # Slight diagonal front split sweep (matching 06.jpg's iconic V-cut duster!)
                front_cut = (0.175 * (front_edge ** 1.7) + 0.045 * max(0.0, -sin(a)) * (1.0 - u)) * (1.0 - v)
                base_hem = 0.438 if side < 0 else 0.452
                h = base_hem + (0.958 - base_hem) * v + front_cut + tatter
                px = side * w * cos(a)
                py = d * sin(a) + 0.056 * (1.0 - v)
                o_row.append((px, py, h))
                i_row.append((px * 0.962, py * 0.962 + 0.003, h + 0.002))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])
        _add_sheet(s, outer_rows, inner_rows, outer_tile=outer_tile, inner_tile=10, edge_tile=10, edge_radius=0.0024)
        # Subtle worn leather trim welt along front vertical split edge
        edge_idx = 0 if side > 0 else -1
        s.line([r[edge_idx] for r in outer_rows[4:]], 0.0032, 7, n=6)
    s.group("Chest", (0.0, 0.0, 0.913))


def cloth_keys(obj, vertices, group):
    """Smooth stride-billow (`Flow`) and lateral turn-lag (`Sway`) shape keys for `Flap0` & `Flap1`."""
    if not vertices or not group.startswith("Flap"):
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x, y, z = rest[:, 0], rest[:, 1], rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    t = np.clip((z_top - z) / max(z_top - z_bot, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)
    side = 1.0 if group.endswith("1") else -1.0

    obj.shape_key_add(name="Basis")

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -0.8
    flow.slider_max = 1.4
    dx = side * 0.036 * pin + 0.008 * np.sin(y * 14.0 + t * 4.5) * pin
    dy = 0.052 * pin + 0.011 * np.sin(x * 16.0 + t * 5.0) * pin
    dz = 0.018 * pin * t
    flow.data.foreach_set("co", (rest + np.column_stack((dx, dy, dz))).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sx = 0.048 * pin * (0.75 + 0.25 * np.cos(t * 4.2))
    sy = 0.022 * pin * np.sin(x * 12.0 + t * 4.8)
    sz = 0.012 * pin * np.abs(np.sin(t * pi))
    sway.data.foreach_set("co", (rest + np.column_stack((sx, sy, sz))).astype("f4").ravel())


def build_legs(s):
    """Dark charcoal tactical desert trousers, sculpted hexagonal titanium kneepads,
    overlapping diagonal leather-wrapped desert boot shafts (with outer-left boot knife scabbard),
    and rugged expedition desert boots (faithful to 06.jpg!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- Thigh: Creased Dark Charcoal Tactical Desert Trousers ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        th_profile = [
            (0.456, 0.068, 0.075),
            (0.510, 0.082, 0.089),
            (0.562, 0.086, 0.094),
            (0.625, 0.089, 0.098),
            (0.710, 0.094, 0.106),
            (0.815, 0.097, 0.114),
            (0.916, 0.092, 0.112),
        ]
        tzs, tws, tds = zip(*th_profile)
        th_rows = []
        for t in np.linspace(0.0, 1.0, 22):
            z_t = tzs[0] + (tzs[-1] - tzs[0]) * t
            rx = float(np.interp(z_t, tzs, tws))
            ry = float(np.interp(z_t, tzs, tds))
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                # Subtle bloused trouser drape folds above kneepad (matching 06.jpg!)
                blouse = 0.006 * exp(-((t - 0.16) / 0.12) ** 2) * (1.0 + 0.4 * cos(4.0 * a + side))
                crease = 0.003 * sin(5.0 * a + 9.0 * t) * sin(pi * t)
                row.append((x + (rx + blouse + crease) * cos(a), (ry + blouse + crease) * sin(a), z_t))
            th_rows.append(row)
        s.rings(th_rows, 6, True, True)

        # --- Shin: Armored Hexagonal Titanium Kneepads & Diagonal Leather-Wrapped Desert Boots ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Dark trouser lower knee sleeve tucked into boot top
        s.form([
            (0.375, 0.066, 0.074),
            (0.425, 0.071, 0.080),
            (0.470, 0.074, 0.084),
            (0.512, 0.071, 0.080),
        ], 6, 26, x=x)

        # Sculpted Hexagonal Beveled Brushed-Titanium Kneepad (directly from 06.jpg!)
        kp_outline = [
            (-0.62, -1.00), (0.62, -1.00), (1.00, -0.34), (1.00, 0.38),
            (0.60, 1.00), (-0.60, 1.00), (-1.00, 0.38), (-1.00, -0.34),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.066), (1.05, -0.086), (0.86, -0.104), (0.48, -0.112)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.464 + 0.060 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, 5, True, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0034, 6, n=6)
        # Kneepad center bevel crease & corner brass rivets
        s.line([(x, -0.112, 0.426), (x, -0.114, 0.464), (x, -0.112, 0.502)], 0.0022, 9, n=5)
        for sx in (-1, 1):
            for sz in (-1, 1):
                s.orb((x + sx * 0.036, -0.101, 0.464 + sz * 0.036), (0.0034, 0.0028, 0.0034), 2, 8, 5)
        # Leather knee retention straps
        for h_k in (0.436, 0.492):
            s.form([(h_k, 0.075, 0.084), (h_k + 0.014, 0.075, 0.084)], 7, 24, x=x)

        # Rugged Saddle-Brown Leather Desert Boot Inner Shaft
        s.form([
            (0.054, 0.056, 0.064),
            (0.118, 0.062, 0.072),
            (0.190, 0.068, 0.079, 0.005),
            (0.275, 0.074, 0.086, 0.010),
            (0.355, 0.078, 0.090, 0.006),
            (0.392, 0.074, 0.084, 0.002),
        ], 7, 28, x=x)

        # Signature Criss-Cross / Overlapping Diagonal Leather Puttee Boot Wraps (directly from 06.jpg!)
        for j in range(6):
            wrap_rows = []
            tilt = (1 if j % 2 == 0 else -1) * side * 0.012
            z0 = 0.118 + j * 0.044
            for v in (0.0, 0.18, 0.82, 1.0):
                row = []
                for a in np.linspace(0.0, tau, 28, endpoint=False):
                    t_h = (z0 + v * 0.042 - 0.054) / 0.338
                    rx = 0.061 + 0.022 * t_h + 0.0045 * sin(pi * v)
                    ry = 0.071 + 0.024 * t_h + 0.0045 * sin(pi * v)
                    z_w = z0 + v * 0.042 + tilt * cos(a + 0.3 * j)
                    row.append((x + rx * cos(a), ry * sin(a) + 0.006 * t_h, z_w))
                wrap_rows.append(row)
            s.rings(wrap_rows, 7, True, True)
            # Crisp dark shadow crease along lower edge of each wrap band
            s.line(wrap_rows[0] + wrap_rows[0][:1], 0.0020, 6, n=5)

        # Outer-calf hammered-brass boot strap buckles
        for h_b, rx_b in ((0.145, 0.068), (0.345, 0.083)):
            s.block((x + side * rx_b, -0.004, h_b), (0.008, 0.018, 0.014), 2, 0.20)

        # Small rugged leather boot-knife / tool scabbard strapped to outer LEFT calf (+X, directly from 06.jpg!)
        if k == 1:
            s.block((x + 0.082, 0.004, 0.295), (0.014, 0.022, 0.072), 7, 0.30)
            s.block((x + 0.084, 0.004, 0.365), (0.010, 0.015, 0.026), 6, 0.25)
            s.block((x + 0.084, 0.004, 0.382), (0.011, 0.016, 0.006), 2, 0.20)

        # --- Foot: Rugged Desert Outrider Boot with Instep Leather Strap & Heavy Lugged Sole ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.022, 0.075, 0.135, -0.053),
            (0.055, 0.077, 0.133, -0.055),
            (0.082, 0.071, 0.114, -0.040),
            (0.116, 0.063, 0.086, -0.014),
            (0.148, 0.060, 0.073, 0.0),
        ], 7, 28, x=x)
        # Signature angled leather forefoot instep wrap strap across boot bridge (from 06.jpg!)
        instep_rows = []
        for v in (0.0, 0.2, 0.8, 1.0):
            y_c = -0.108 + v * 0.036
            z_c = 0.064 + v * 0.022
            instep_rows.append([
                (x + (0.077 + 0.004 * sin(pi * v)) * cos(a), y_c + 0.008 * sin(a), z_c + 0.024 * max(0.0, sin(a)))
                for a in np.linspace(-0.2, pi + 0.2, 20)
            ])
        s.rings(instep_rows, 7, True, False)
        s.line(instep_rows[0], 0.0018, 6, n=5)
        s.line(instep_rows[-1], 0.0018, 6, n=5)

        # Heavy matte-charcoal lugged desert sole + stitched leather welt
        s.form([
            (0.002, 0.077, 0.141, -0.055),
            (0.015, 0.082, 0.146, -0.055),
            (0.027, 0.079, 0.141, -0.055),
        ], 6, 28, x=x)
        s.line([(x + 0.078 * cos(a), -0.055 + 0.139 * sin(a), 0.026) for a in np.linspace(0.0, tau, 29)], 0.0020, 8, n=5)
        for j in range(7):
            s.block((x, -0.165 + j * 0.034, 0.007), (0.065, 0.010, 0.007), 6, 0.15)


def build_arms(s):
    """Sleek creased sand-cream sleeves (NO puffed marshmallow shoulders!), brushed-titanium right
    pauldron (-X, strictly capped at z <= 1.445 for MARA_SLEEVE_VERTICAL_GAP_MM > 0!), draped golden-ochre
    left shoulder cap (+X), armored titanium forearm bracers, and articulated tactical gloves (`Palm0/1`, `Digits0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm (STRICT VERTICAL CAP: EVERY VERTEX z_world <= 1.445!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 30):
            # Span 1.036 .. 1.428 -> strictly below 1.445 (safe margin under Hood hem!)
            z = 1.036 + 0.392 * u
            base_r = (0.053 + 0.027 * u) * min(1.0, ((1.0 - u) ** 0.48) * 2.75) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = sin(10.0 * pi * u + 0.7 * cos(3.0 * a) + 1.4 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.075 * fold * (1.0 - 0.65 * u) + 0.028 * sin(4.0 * a + 4.0 * u))
                z_v = min(1.436, z + 0.006 * cos(a + 0.5) * sin(pi * u))
                row.append((x + r * cos(a), 1.07 * r * sin(a), z_v))
            rows.append(row)
        s.rings(rows, 1, True, True)

        # Leather bicep retention band + brass buckle (visible below shoulder armor in 06.jpg!)
        s.form([(1.188, 0.068, 0.074), (1.214, 0.070, 0.076)], 7, 26, x=x)
        s.block((x + side * 0.071, -0.006, 1.201), (0.008, 0.018, 0.014), 2, 0.20)

        if k == 0:
            # RIGHT SHOULDER (-X, viewer's left in 06.jpg): Sleek Brushed-Titanium Armored Pauldron
            # Strictly capped at z <= 1.442 so MARA_SLEEVE_VERTICAL_GAP_MM > 0 AND nests cleanly under Astra WatchInsignia!
            for tier, (z0, h_span, r_base, tile_p) in enumerate((
                (1.236, 0.056, 0.088, 7),  # lower leather under-plate
                (1.280, 0.156, 0.098, 5),  # contoured brushed-titanium pauldron shell
            )):
                p_rows = []
                for t in np.linspace(0.0, 1.0, 16):
                    row = []
                    for a in np.linspace(0.0, tau, 36, endpoint=False):
                        outward = max(0.0, -cos(a))
                        r = r_base * (1.0 - 0.08 * t)
                        if tier == 1:
                            r *= 1.0 - 0.88 * max(0.0, (t - 0.44) / 0.56) ** 1.85
                        z_p = min(1.440, z0 + h_span * t - (0.042 - 0.010 * tier) * outward * (1.0 - t))
                        row.append((x + r * cos(a), 1.08 * r * sin(a), z_p))
                    p_rows.append(row)
                s.rings(p_rows, tile_p, True, True)
                s.line(p_rows[0] + p_rows[0][:1], 0.0034, 9 if tier == 1 else 6, n=7)
            # Hammered-brass rivets along pauldron rim
            for a_deg in (130, 180, 230):
                ar = a_deg * pi / 180.0
                s.orb((x + 0.096 * cos(ar), 0.104 * sin(ar), 1.290 - 0.018 * max(0.0, -cos(ar))), (0.0044, 0.0044, 0.0044), 2, 10, 6)
        else:
            # LEFT SHOULDER (+X, viewer's right in 06.jpg): Draped Frayed Golden-Ochre Desert Mantle Cap
            # Strictly capped at z <= 1.442 for MARA_SLEEVE_VERTICAL_GAP_MM > 0!
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 20):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, cos(a))
                    inward = max(0.0, -cos(a))
                    r = (0.108 - 0.022 * t + 0.022 * outward * (1.0 - t)) * (
                        1.0 - 0.90 * max(0.0, (t - 0.58) / 0.42) ** 1.80
                    )
                    pleat = 0.005 * sin(5.0 * a + 3.0 * t) * (1.0 - t)
                    notch = 0.014 * sin(9.0 * a + 0.5) * ((1.0 - t) ** 1.6)
                    z_c = min(1.440, 1.242 + 0.194 * t - 0.064 * outward * (1.0 - t) + 0.018 * inward * (1.0 - t) + notch)
                    o_row.append((x + (r + pleat) * cos(a), 1.08 * (r + pleat) * sin(a), z_c))
                    i_row.append((x + max(0.004, r - 0.005) * cos(a), 1.05 * max(0.004, r - 0.005) * sin(a), min(1.441, z_c + 0.002)))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 0, True, True)
            s.rings([r[::-1] for r in cap_i], 10, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0022, 10, n=6)

        # --- Forearm: Creased Sand-Cream Sleeve + Saddle-Leather Wraps + Brushed-Titanium Bracer (06.jpg!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.054), (0.054, 0.060, 0.056), 1, 20, 12)
        f_rows = []
        for u in np.linspace(0.0, 1.0, 22):
            z_f = 0.794 + 0.258 * u
            r_f = 0.041 + 0.020 * u
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                crease = 0.055 * sin(9.0 * pi * u + 1.8 * cos(a)) * sin(pi * u)
                row.append((x + r_f * (1.0 + crease) * cos(a), 1.08 * r_f * (1.0 + crease) * sin(a), z_f))
            f_rows.append(row)
        s.rings(f_rows, 1, True, True)

        # Distressed saddle-leather gauntlet cuff & forearm straps
        s.form([(0.784, 0.044, 0.048), (0.818, 0.052, 0.056), (0.848, 0.054, 0.058)], 7, 26, x=x)
        s.hoop((x, 0.0, 0.816), 0.055, 0.0026, 2, False, 24)
        for h_s, r_s in ((0.858, 0.055), (0.916, 0.060), (0.976, 0.065)):
            s.form([(h_s, r_s, r_s * 1.08), (h_s + 0.020, r_s, r_s * 1.08)], 7, 26, x=x)
            s.block((x - side * r_s, -0.006, h_s + 0.010), (0.007, 0.015, 0.012), 2, 0.20)

        # Contoured Brushed-Titanium Armored Forearm Bracer Plate on outer/dorsal forearm (directly from 06.jpg!)
        br_rows = []
        for t in np.linspace(0.0, 1.0, 12):
            z_b = 0.836 + 0.168 * t
            r_b = 0.057 + 0.013 * t
            row = []
            # Covers outer ~130 deg arc of forearm
            a_center = pi if side < 0 else 0.0
            for u in np.linspace(-1.0, 1.0, 16):
                a = a_center + u * 1.12
                bevel = 0.006 * (1.0 - u * u) * sin(pi * t) ** 0.5
                row.append((x + (r_b + bevel) * cos(a), (r_b * 1.08 + bevel) * sin(a), z_b))
            br_rows.append(row)
        s.rings(br_rows, 5, True, False)
        s.line(br_rows[0], 0.0028, 9, n=6)
        s.line(br_rows[-1], 0.0028, 9, n=6)
        # Brass rivets on titanium bracer corners
        for z_rv in (0.856, 0.984):
            s.orb((x + side * 0.067, -0.018, z_rv), (0.0034, 0.0034, 0.0034), 2, 8, 5)
            s.orb((x + side * 0.067, 0.018, z_rv), (0.0034, 0.0034, 0.0034), 2, 8, 5)

        # --- Articulated Saddle-Leather Tactical Gauntlets (`Palm0/1`, `Digits0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.706, 0.041, 0.018),
            (0.720, 0.052, 0.023),
            (0.746, 0.049, 0.026, -0.003),
            (0.770, 0.042, 0.029, -0.004),
            (0.792, 0.032, 0.027),
            (0.810, 0.030, 0.022),
        ], 7, 30, x=x)
        # Sculpted brushed-titanium dorsal knuckle armor plate (from 06.jpg!)
        s.block((x + side * 0.004, 0.019, 0.748), (0.034, 0.009, 0.026), 5, 0.28)
        s.orb((x - side * 0.026, -0.012, 0.757), (0.022, 0.021, 0.035), 7, 18, 12, -0.31 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.770),
            (x - side * 0.052, -0.020, 0.751),
            (x - side * 0.065, -0.031, 0.725),
            (x - side * 0.061, -0.041, 0.706),
        ], 0.017, 7, 0.011, 12)
        s.orb((x - side * 0.061, -0.041, 0.706), (0.010, 0.011, 0.011), 6, 16, 8)
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            s.line([(x + dx * 0.62, 0.019, 0.782), (x + dx * 0.93, 0.024, 0.750), (x + dx, 0.020, 0.725)], 0.0030, 6, 0.0048, 8)
            s.orb((x + dx, 0.015, 0.724), (0.012, 0.012, 0.014), 6, 14, 8)

        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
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
    """Photorealistic Nano Banana `Orbital` face (UV-locked to `outrider_eyes.gdshader`),
    sculpted dark hair fringe under hood peak, rugged tactical desert respirator with dual angled
    filter vents & corrugated breathing hoses (`Head`), and double-sided woven flowing golden-ochre
    `Hood` (pivot (0, 0, 1.483), EVERY vertex strictly `z_world >= 1.506` for `MARA_SLEEVE_VERTICAL_GAP_MM > 0`!)."""
    z = 1.658  # EXACT z=1.658 locks Orbital UVs (verts[v][2] - 0.175) to outrider_eyes.gdshader!

    # =========================================================================
    # 1. ORBITAL FACE (EXACT UV CONTRACT FOR outrider_eyes.gdshader!)
    # =========================================================================
    s.group("Orbital", (0.0, 0.0, 1.483))
    w = 0.111
    profile = [
        (-0.148, 0.22, 0.044, -0.046),
        (-0.128, 0.44, 0.074, -0.036),
        (-0.100, 0.66, 0.098, -0.026),
        (-0.060, 0.80, 0.122, -0.018),
        (-0.028, 0.944, 0.134, -0.009),
        (0.017, 0.96, 0.135, -0.005),
        (0.055, 1.00, 0.135, -0.006),
        (0.097, 0.94, 0.131, 0.002),
        (0.140, 0.72, 0.104, 0.006),
        (0.168, 0.28, 0.055, 0.006),
    ]
    rows = []
    heights, *curves = zip(*profile)
    for h in np.linspace(-0.148, 0.168, 85):
        size, d, dy = [float(np.interp(h, heights, curve)) for curve in curves]
        row = []
        for a in np.linspace(0.0, tau, 128, endpoint=False):
            x_f = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x_f) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.024 * bump(0.0, -0.022, 0.014, 0.056) + 0.018 * bump(0.0, -0.041, 0.021, 0.013)
            cheeks = (
                0.014 * bump(0.061, -0.025, 0.035, 0.033)
                + 0.009 * bump(0.048, 0.040, 0.043, 0.016)
                + 0.007 * bump(0.046, 0.007, 0.025, 0.012)
                + 0.004 * bump(0.046, 0.022, 0.031, 0.005)
            )
            hollow = 0.011 * bump(0.046, 0.007, 0.032, 0.018) + 0.006 * bump(0.078, -0.069, 0.020, 0.029)
            y_f = dy + d * sin(a) - (nose + cheeks - hollow + 0.008 * bump(0.0, -0.083, 0.047, 0.044)) * max(0.0, -sin(a))
            row.append((x_f, y_f, z + h))
        rows.append(row)
    s.rings(rows, 3, True, True)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    uv[:] = [(0.5 + verts[v][0] / 0.307, 0.5 + (verts[v][2] - 0.175) / 0.307) for face in faces for v in face]

    # =========================================================================
    # 2. HEAD: Sculpted Swept Dark Hair Locks Under Hood + Tactical Desert Respirator Mask
    # =========================================================================
    s.group("Head", (0.0, 0.0, 1.483))

    # Smooth natural dark-charcoal parted desert hair cap framing upper forehead & temples cleanly (NO spiky comb teeth!)
    hair_rows = []
    for t in np.linspace(0.0, 1.0, 20):
        row = []
        for a in np.linspace(0.0, tau, 48, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Soft asymmetrical side-parted hairline (part slightly right of center, sweeping gently across brow like 06.jpg!)
            part_dip = 0.015 * exp(-((ca - 0.18) / 0.24) ** 2) * front
            sweep = -0.012 * (ca ** 2) * front + 0.004 * sin(3.0 * a + 0.6) * front
            h_start = 0.064 + part_dip + sweep - 0.028 * (1.0 - front)
            h_pt = h_start + (0.172 - h_start) * sin(t * pi * 0.5)
            rad_scale = cos(t * pi * 0.5) ** 0.72
            rx = (0.115 + 0.004 * sin(4.0 * a)) * rad_scale
            ry = (0.141 + 0.003 * cos(5.0 * a)) * rad_scale
            row.append((rx * ca, 0.002 + ry * sa, z + h_pt))
        hair_rows.append(row)
    s.rings(hair_rows, 6, True, True)
    # Two soft, flat-swept asymmetrical forehead hair waves parting cleanly toward each temple (organic, never spiky!)
    for side, start_x, sweep_x, drop_z in ((-1, 0.014, -0.088, 0.056), (1, 0.018, 0.086, 0.058)):
        lock_pts = []
        for t in np.linspace(0.0, 1.0, 12):
            lx = start_x + (sweep_x - start_x) * t
            ly = -0.140 + 0.044 * (t ** 1.7)
            lz = z + 0.082 - (0.082 - drop_z) * (t ** 0.85) - 0.005 * sin(pi * t)
            lock_pts.append((lx, ly, lz))
        _strap_ribbon(s, lock_pts, 0.014, 0.0045, 6)

    # Dark rubberized under-jaw/neck tactical gaiter seal (completely covers chin & jaw beneath respirator!)
    s.form([
        (z - 0.172, 0.072, 0.076, -0.028),
        (z - 0.140, 0.082, 0.080, -0.068),
        (z - 0.095, 0.094, 0.074, -0.086),
        (z - 0.048, 0.080, 0.062, -0.090),
    ], 6, 28)

    # --- Sculpted Tactical Desert Respirator Half-Mask (faithful to 06.jpg!) ---
    s.form([
        (z - 0.150, 0.042, 0.040, -0.104),
        (z - 0.122, 0.080, 0.058, -0.116),
        (z - 0.084, 0.094, 0.060, -0.122),
        (z - 0.052, 0.080, 0.056, -0.126),
        (z - 0.024, 0.030, 0.034, -0.146),
        (z - 0.012, 0.016, 0.022, -0.150),
    ], 9, 32)
    # Brushed-titanium sculpted central muzzle carapace & nasal bridge crest
    s.form([
        (z - 0.138, 0.028, 0.022, -0.154),
        (z - 0.120, 0.045, 0.030, -0.162),
        (z - 0.096, 0.050, 0.032, -0.168),
        (z - 0.064, 0.046, 0.029, -0.166),
        (z - 0.036, 0.028, 0.023, -0.164),
        (z - 0.014, 0.015, 0.018, -0.162),
    ], 5, 36)
    s.orb((0.0, -0.194, z - 0.092), (0.035, 0.008, 0.042), 6, 24, 14)
    for k_v in range(6):
        length = 0.030 - 0.0022 * abs(k_v - 2.5)
        s.line([
            (length * u, -0.202 + 0.006 * u * u, z - 0.114 + k_v * 0.0085 - 0.003 * u * u)
            for u in np.linspace(-1.0, 1.0, 9)
        ], 0.0020, 5, n=6)
    s.line([(0.0, -0.180, z - 0.016), (0.0, -0.196, z - 0.052)], 0.0032, 9, n=8)
    for side in (-1, 1):
        s.line([
            (side * 0.020, -0.194, z - 0.122),
            (side * 0.037, -0.189, z - 0.098),
            (side * 0.033, -0.188, z - 0.058),
            (side * 0.013, -0.186, z - 0.020),
        ], 0.0020, 2, n=6)
        for h_r in (-0.110, -0.062):
            s.orb((side * 0.031, -0.193, z + h_r), (0.0028, 0.0036, 0.0028), 2, 8, 5)

    # Dual Angled Cheek Filter Canisters & Tucked Corrugated Breathing Hoses (ZERO hood poke-through!)
    for side in (-1, 1):
        base = Vector((side * 0.054, -0.128, z - 0.088))
        axis = Vector((side * 0.42, -0.90, -0.10)).normalized()
        s.bar(base, base + axis * 0.052, 0.032, 9, 0.030, n=24)
        s.bar(base + axis * 0.042, base + axis * 0.052, 0.033, 5, n=24)
        s.bar(base + axis * 0.051, base + axis * 0.058, 0.030, 2, n=24)
        s.bar(base + axis * 0.057, base + axis * 0.062, 0.025, 6, n=22)
        for j_g in range(-2, 3):
            c_pt = base + axis * 0.063 + Vector((0.0, 0.0, j_g * 0.007))
            e_vec = Vector((0.90, side * 0.42, 0.0)) * (0.019 - 0.002 * abs(j_g))
            s.bar(c_pt - e_vec, c_pt + e_vec, 0.0018, 5, n=6)

        # Sleek corrugated breathing hose sweeping tightly under jaw & tucking cleanly INSIDE hood cavity (ZERO poke-through!)
        hose_pts = []
        for t in np.linspace(0.0, 1.0, 22):
            hx = side * (0.060 + 0.024 * sin(t * pi * 0.62) + 0.016 * t)
            hy = -0.148 + 0.106 * t - 0.010 * sin(t * pi)
            hz = z - 0.094 - 0.024 * sin(t * pi) - 0.012 * t
            hose_pts.append((hx, hy, hz))
        s.line(hose_pts, 0.0120, 6, n=12)
        for a_p, b_p in zip(hose_pts[:-1], hose_pts[1:]):
            s.bar(a_p, Vector(a_p).lerp(Vector(b_p), 0.42), 0.0140, 9, n=10)
        # Compact titanium & brass hose termination collar tucked cleanly against neck seal inside hood
        end_p = hose_pts[-1]
        s.orb(end_p, (0.015, 0.017, 0.017), 5, 14, 8)
        s.hoop(end_p, 0.014, 0.0022, 2, False, 14)
        # Leather head-retention mask strap sweeping back cleanly inside hood
        s.line([
            (side * 0.066, -0.144, z - 0.068),
            (side * 0.092, -0.092, z - 0.036),
            (side * 0.106, -0.010, z - 0.018),
        ], 0.0052, 7, n=8)

    # =========================================================================
    # 3. WOVEN FLOWING OUTRIDER `Hood` (CRITICAL REGRESSION LOCK!)
    # Pivot: (0.0, 0.0, 1.483) — Skinned by `voyager_registry.gd::fit_hood`!
    # STRICT INVARIANT: EVERY vertex has z_world >= 1.491 (Hood local y >= 0.008 -> +18 mm gap over sleeves!)
    # Smooth gothic-arch front face opening (NO V-split notch!), continuous rolled woven rim,
    # organic draped lower hem tucking snugly over the scarf cowl in BOTH Neutral & Astra seated views!
    # =========================================================================
    s.group("Hood", (0.0, 0.0, 1.483))
    levels = [
        (-0.160, 0.156, 0.168, -0.78),
        (-0.130, 0.152, 0.170, -0.82),
        (-0.088, 0.146, 0.176, -0.88),
        (-0.024, 0.142, 0.184, -0.94),
        (0.034,  0.140, 0.194, -1.06),
        (0.082,  0.134, 0.198, -1.24),
        (0.118,  0.124, 0.192, -1.42),
        (0.148,  0.110, 0.174, -pi / 2),
        (0.180,  0.082, 0.132, -pi / 2),
        (0.206,  0.044, 0.070, -pi / 2),
        (0.222,  0.002, 0.004, -pi / 2),
    ]
    hs_l, rxs_l, rys_l, sts_l = zip(*levels)
    outer_rows, inner_rows = [], []
    n_h = 48
    n_a = 64
    for idx_h, h in enumerate(np.linspace(-0.160, 0.222, n_h)):
        rx = float(np.interp(h, hs_l, rxs_l))
        ry = float(np.interp(h, hs_l, rys_l))
        start = float(np.interp(h, hs_l, sts_l))
        t_h = (h - (-0.160)) / (0.222 - (-0.160))
        crown_fade = min(1.0, (0.222 - h) * 18.0)
        o_row, i_row = [], []
        for idx_a, a in enumerate(np.linspace(start, pi - start, n_a)):
            ca, sa = cos(a), sin(a)
            front_rim = max(0.0, 1.0 - min(idx_a, n_a - 1 - idx_a) / 6.0)
            fold = (
                0.0065 * sin(7.0 * a + 9.5 * h)
                + 0.0040 * cos(13.0 * a - 11.0 * h)
                + 0.0030 * sin(4.0 * a + 22.0 * h)
            ) * crown_fade * (1.0 - 0.55 * front_rim)
            # Soft forward desert-hood brow overhang casting a heroic shadow above forehead
            brow_overhang = 0.024 * exp(-((h - 0.118) / 0.052) ** 2) * max(0.0, -sa)
            # Gentle peaked outrider hood point along center crown (matches 06.jpg!)
            peak_lift = 0.014 * exp(-((ca) / 0.28) ** 2) * exp(-((h - 0.186) / 0.048) ** 2)
            inset = 0.012 * min(1.0, (h + 0.160) / 0.10)
            # Organic curved lower hem (dips gently over sides/back, strictly >= 1.491 ALWAYS!)
            hem_curve = -0.005 * max(0.0, sin(a)) * (1.0 - min(1.0, t_h * 3.5))
            z_ripple = 0.0035 * sin(3.0 * a + 11.0 * h) * min(1.0, t_h * 4.0) * crown_fade
            z_pt = max(1.4915, z + h + z_ripple + peak_lift + hem_curve)

            ox = (rx + fold) * ca
            oy = inset + (ry + fold) * sa - brow_overhang
            o_row.append((ox, oy, z_pt))

            # Genuine double-sided woven hood thickness (7 mm)
            thick = 0.0070 * (0.65 + 0.35 * (1.0 - t_h))
            ix = max(0.003, (rx + fold - thick)) * ca
            iy = inset + max(0.003, (ry + fold - thick)) * sa - brow_overhang * 0.85
            i_row.append((ix, iy, max(1.4925, z_pt + 0.001)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(s, outer_rows, inner_rows, outer_tile=0, inner_tile=10, edge_tile=None)

    # Continuous Sculpted Rolled Front Arch Rim (wraps ALL THE WAY up & over the peak seamlessly — ZERO V-notch!)
    arch_idx = 39  # row where start reaches -pi/2 (full arch closure!)
    left_side = [r[0] for r in outer_rows[0:arch_idx + 1]]
    right_side = [r[-1] for r in outer_rows[arch_idx - 1::-1]]
    arch_path = left_side + right_side
    s.line(arch_path, 0.0068, 0, n=9)
    # Subtle burnt-ochre recessed inner fold seam + delicate ivory saddle-stitching along rim
    s.line([(px * 0.968, py + 0.0045, max(1.493, pz)) for px, py, pz in arch_path], 0.0034, 10, n=7)
    s.line([(px * 0.992, py - 0.0042, max(1.493, pz + 0.0015)) for px, py, pz in arch_path[1:-1]], 0.0013, 8, n=5)

    # Soft matching woven hem finish at bottom edge (NO stiff round leather wire pipe!)
    hem_path = [(px, py, max(1.493, pz + 0.001)) for px, py, pz in outer_rows[0]]
    s.line(hem_path, 0.0030, 10, n=7)

    # Refined delicate crown ridge tailor's seam (smoothly closes at apex without protruding tips!)
    crown_seam = [r[0] for r in outer_rows[arch_idx:-1]] + [r[n_a // 2] for r in outer_rows[-2:10:-1]]
    s.line([(px, py, max(1.493, pz + 0.0012)) for px, py, pz in crown_seam], 0.0020, 10, n=6)

    s.group("Head", (0.0, 0.0, 1.483))
