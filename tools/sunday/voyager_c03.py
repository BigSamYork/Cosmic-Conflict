"""High Navigator Orin Voss (#03 — The Solar-Wind Pathfinder).

Team 1 — Atelier Solaris gold-standard overhaul:
- Precision FreeCAD 26.3 Solar-Wind Compass astrolabe halo (cad/v03_compass_crown.obj)
- Sculpted antique hammered-brass respirator mask & fitted ribbed dome helm with curved optical glass goggles
- Draped asymmetric burgundy wool shoulder mantle with brass sun-compass clasp & left brushed-steel pauldron
- Multi-pleat, double-sided naturally draped flowing Cape with custom Flow/Sway cloth morph targets
- Split flowing desert-linen Flap0/Flap1 ceremonial coat panels + split front tabard (zero stride clipping)
- Asymmetric left forearm bronze astrolabe gauntlet with recessed luminous cyan plasma crystals
- Refined athletic navigator proportions, articulated armored gloves, hexagonal steel knee guards & laced frontier boots
- Paired with 2048x1536 photorealistic PBR textures (v03_albedo.png, v03_normal.png, v03_orm.png)
"""
from math import cos, exp, pi, sin, tau
from pathlib import Path

from mathutils import Vector
import numpy as np

PALETTE = "623c42 958b75 bd9250 523d30 40d0ec"
FINISH = ["818683", "3c332e", "704b33", "c5b799", "b2cdd5"]
TILE_OVERRIDES = {10: "44262b", 11: "917242"}
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "brass",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "brass",
}

COMPASS_OBJ = Path(__file__).resolve().parent / "cad" / "v03_compass_crown.obj"


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=10, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with genuine visual thickness and optional hem piping."""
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
            s.line([r[idx] for r in rows], 0.0014, stitch_tile, n=5)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head_and_compass(s)


def build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # Lean athletic under-pelvis & waist seal (dark charcoal twill)
    s.form([
        (0.768, 0.145, 0.114),
        (0.835, 0.162, 0.126),
        (0.915, 0.164, 0.128),
        (0.975, 0.156, 0.124),
    ], 6, 32)

    # Quilted aged desert-linen navigator tunic with refined athletic V-taper
    s.form([
        (0.955, 0.162, 0.128),
        (1.020, 0.150, 0.124),
        (1.095, 0.154, 0.128),
        (1.185, 0.174, 0.142),
        (1.275, 0.194, 0.149),
        (1.350, 0.202, 0.138),
        (1.402, 0.184, 0.114),
        (1.452, 0.108, 0.094),
    ], 1, 44)

    # Dark ribbed neck under-collar / tunic liner
    s.form([
        (1.428, 0.096, 0.092),
        (1.495, 0.084, 0.084),
        (1.568, 0.072, 0.074),
    ], 6, 28)

    # Sculpted vertical quilted seam ridges & V-piping on front tunic
    for side in (-1, 1):
        s.line([
            (side * 0.044, -0.126, 0.985),
            (side * 0.072, -0.142, 1.135),
            (side * 0.098, -0.152, 1.275),
            (side * 0.112, -0.126, 1.375),
        ], 0.0042, 8, n=7)
        s.line([
            (side * 0.096, -0.106, 0.990),
            (side * 0.128, -0.116, 1.150),
            (side * 0.146, -0.114, 1.300),
        ], 0.0032, 7, n=6)

    # Crossed distressed leather chest baldrics meeting at the astrolabe medallion
    for side in (-1, 1):
        front_strap = [
            (-side * 0.142, -0.092, 0.995),
            (-side * 0.082, -0.136, 1.105),
            (0.0, -0.158 - 0.004 * side, 1.248),
            (side * 0.086, -0.148, 1.340),
            (side * 0.138, -0.106, 1.402),
            (side * 0.146, 0.032, 1.426),
            (side * 0.118, 0.146, 1.372),
        ]
        _strap_ribbon(s, front_strap, 0.022, 0.0085, 7, stitch_tile=8)
        # Small tarnished brass buckle on upper front strap
        s.block((side * 0.076, -0.155, 1.326), (0.022, 0.009, 0.020), 11, 0.25)
        s.block((side * 0.076, -0.163, 1.326), (0.014, 0.004, 0.013), 5, 0.20)

    # Central circular brass astrolabe chest medallion (iconic from concept art)
    mx, my, mz = 0.0, -0.164, 1.250
    s.bar((mx, my + 0.014, mz), (mx, my - 0.010, mz), 0.056, 3, n=32)
    s.bar((mx, my + 0.006, mz), (mx, my - 0.014, mz), 0.050, 2, n=32)
    s.hoop((mx, my - 0.015, mz), 0.044, 0.0065, 2, True, 32)
    s.hoop((mx, my - 0.017, mz), 0.028, 0.0038, 11, True, 24)
    # Recessed luminous solar-wind cyan compass crystal core + crosshairs
    s.orb((mx, my - 0.015, mz), (0.024, 0.009, 0.024), 4, 22, 12)
    for ang in (0.0, pi * 0.5, pi * 0.25, pi * 0.75):
        r0 = 0.029 if ang in (0.0, pi * 0.5) else 0.021
        s.bar(
            (mx - r0 * cos(ang), my - 0.021, mz - r0 * sin(ang)),
            (mx + r0 * cos(ang), my - 0.021, mz + r0 * sin(ang)),
            0.0024 if ang in (0.0, pi * 0.5) else 0.0017,
            2, n=8, hard=True,
        )
    for k in range(8):
        a = tau * k / 8.0
        s.orb((mx + 0.042 * cos(a), my - 0.019, mz + 0.042 * sin(a)), (0.0036, 0.0032, 0.0036), 5, 10, 6)

    # Layered weathered burgundy neck cowl & asymmetric right-shoulder mantle
    _build_asymmetric_mantle(s)

    # Ornate round embossed brass sun-compass clasp pinned on left collarbone (+X)
    cx, cy, cz = 0.124, -0.162, 1.394
    s.bar((cx, cy + 0.014, cz), (cx, cy - 0.010, cz), 0.040, 3, n=28)
    s.hoop((cx, cy - 0.011, cz), 0.036, 0.0062, 2, True, 28)
    s.orb((cx, cy - 0.009, cz), (0.026, 0.008, 0.026), 11, 20, 10)
    s.orb((cx, cy - 0.016, cz), (0.013, 0.006, 0.013), 4, 16, 8)
    for k in range(8):
        a = tau * k / 8.0
        s.orb((cx + 0.032 * cos(a), cy - 0.016, cz + 0.032 * sin(a)), (0.0032, 0.0032, 0.0032), 2, 8, 5)

    # Layered utility belt + steel rectangular center buckle + diagonal secondary hip strap
    s.form([
        (0.950, 0.174, 0.138),
        (0.965, 0.179, 0.142),
        (1.008, 0.176, 0.140),
        (1.024, 0.170, 0.135),
    ], 6, 36)
    s.form([
        (0.958, 0.182, 0.144),
        (0.999, 0.181, 0.144),
    ], 7, 36)
    for h in (0.962, 0.995):
        s.hoop((0.0, 0.0, h), 0.163, 0.0022, 8, False, 32)
    # Brushed steel rectangular buckle
    s.block((0.0, -0.149, 0.979), (0.044, 0.015, 0.028), 5, 0.18)
    s.block((0.0, -0.163, 0.979), (0.030, 0.005, 0.018), 6, 0.15)
    s.block((-0.008, -0.167, 0.979), (0.005, 0.004, 0.022), 5, 0.15)
    for side in (-1, 1):
        for k in range(3):
            px = side * (0.068 + 0.036 * k)
            py = -0.146 + 0.016 * k
            s.block((px, py, 0.979), (0.009, 0.009, 0.027), 11 if k == 0 else 5, 0.22)

    # Diagonal secondary hip strap (matches concept art 03.jpg)
    hip_strap = []
    for u in np.linspace(0.0, 1.0, 26):
        ang = -pi * 0.85 + u * pi * 1.15
        z_s = 0.942 + 0.042 * sin(ang * 0.75 + 0.35)
        r_x = 0.186
        r_y = 0.150
        hip_strap.append((r_x * cos(ang), r_y * sin(ang), z_s))
    _strap_ribbon(s, hip_strap, 0.015, 0.0065, 7)

    # Right-hip (-X) large navigator's leather field satchel pouch (cleared above/outside thigh)
    s.block((-0.168, -0.098, 0.908), (0.042, 0.038, 0.068), 7, 0.34)
    s.block((-0.172, -0.134, 0.940), (0.044, 0.011, 0.032), 7, 0.30)
    s.block((-0.172, -0.145, 0.918), (0.010, 0.005, 0.014), 2, 0.25)
    s.line([(-0.206, -0.139, 0.912), (-0.172, -0.145, 0.904), (-0.138, -0.139, 0.912)], 0.0022, 8, n=5)
    # Left-hip (+X) twin stacked leather utility pouches
    s.block((0.158, -0.106, 0.922), (0.044, 0.034, 0.056), 7, 0.30)
    s.block((0.158, -0.140, 0.946), (0.046, 0.010, 0.026), 7, 0.28)
    s.block((0.140, -0.150, 0.930), (0.008, 0.004, 0.011), 2, 0.20)
    s.block((0.176, -0.150, 0.930), (0.008, 0.004, 0.011), 2, 0.20)
    # Secondary smaller lower side pouch tucked toward outer hip
    s.block((0.184, -0.052, 0.878), (0.028, 0.034, 0.046), 7, 0.32)
    s.block((0.208, -0.052, 0.896), (0.008, 0.032, 0.020), 11, 0.24)


def _build_asymmetric_mantle(s):
    """Draped layered burgundy wool neck cowl and asymmetric diagonal chest shawl."""
    # 1. Softly wrapped multi-fold burgundy wool neck cowl (continuous cloth folds, zero tube-stacking)
    for j in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 14):
            ring = []
            for a in np.linspace(0.0, tau, 72, endpoint=False):
                front_drop = max(0.0, -sin(a)) ** 1.35
                back_lift = max(0.0, sin(a)) ** 1.2
                # Smooth overlapping bell profile so each fold melts into the next
                bulge = sin(pi * t) ** 0.85
                r_x = 0.172 - 0.017 * j + 0.016 * bulge + 0.006 * sin(4.0 * a + 1.0 * j)
                r_y = 0.162 - 0.015 * j + 0.016 * bulge + 0.006 * cos(3.0 * a - 0.7 * j)
                h = (
                    1.384 + 0.032 * j + 0.056 * t
                    - 0.034 * front_drop * (1.0 - 0.30 * j)
                    + 0.010 * back_lift
                    + 0.006 * sin(5.0 * a + 0.8 * j) * bulge
                )
                ring.append((r_x * cos(a), r_y * sin(a) - 0.010 * front_drop, h))
            rows.append(ring)
        s.rings(rows, 0, True, True)

    # 2. Asymmetric diagonal burgundy shawl sweeping low over right chest/shoulder (-X)
    #    and pulling up diagonally toward the brass sun-compass brooch on left clavicle (+X).
    #    Covers upper baldric straps cleanly and blends seamlessly into Upper0's shoulder shawl cap.
    outer_rows, inner_rows = [], []
    n_v, n_u = 30, 80
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            right_bias = 0.5 - 0.5 * ca  # 1 at -X (right shoulder), 0 at +X (left pauldron)
            front_bias = max(0.0, -sa)
            back_bias = max(0.0, sa)

            ragged = (
                0.015 * sin(7.0 * a + 0.4)
                + 0.008 * cos(15.0 * a - 0.7)
                + 0.005 * sin(23.0 * a)
            ) * ((1.0 - v) ** 1.55)
            hem_z = (
                1.386
                - 0.178 * (right_bias ** 1.35) * (0.48 + 0.52 * front_bias)
                - 0.088 * (right_bias ** 1.15) * back_bias
                - 0.042 * front_bias * (1.0 - right_bias)
                + ragged
            )
            top_z = 1.472 - 0.016 * front_bias + 0.014 * back_bias
            z = hem_z + (top_z - hem_z) * v

            pleat = (
                0.008 * sin(3.0 * pi * v + 2.2 * ca + 1.1 * sa) * sin(pi * v)
                + 0.0045 * cos(7.0 * a + 4.2 * v) * (1.0 - 0.5 * v)
            )
            # Generous front depth clears upper baldric straps; smooth shoulder bridge on -X
            wx = 0.218 - 0.084 * v + 0.022 * (right_bias ** 1.2) * (1.0 - 0.35 * v) + pleat
            wy = 0.190 - 0.058 * v + 0.016 * front_bias * (1.0 - v) + 0.012 * back_bias * (1.0 - v) + pleat

            px = wx * ca
            py = wy * sa
            o_row.append((px, py, z))
            i_row.append((px * 0.960, py * 0.960, z + 0.004 * (1.0 - v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)
    s.rings(outer_rows, 0, True, True)
    s.rings([row[::-1] for row in inner_rows], 10, True, True)
    s.line(outer_rows[0] + outer_rows[0][:1], 0.0028, 10, n=6)


def build_cape(s):
    """Multi-fold, naturally draped flowing burgundy wool Cape with organic scalloped hem.

    Pivot (0, 0.13, 1.38) matches Godot's Chest accessory attachment (-0.913 Y).
    Clears the upper tunic back and rear Flap0/Flap1 panels cleanly with ZERO poke-through,
    cascading naturally with gravity and sweeping asymmetrically behind the left calf (+X).
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 56
    outer_rows = []
    inner_rows = []
    vs = np.linspace(0.0, 1.0, n_v)   # 0 = hem, 1 = shoulder attachment
    us = np.linspace(0.0, 1.0, n_u)   # 0 = -X (right side), 1 = +X (left side)

    for v in vs:
        drop = 1.0 - v  # 0 at shoulders, 1 at hem
        # Generous upper-back clearance (y>=0.168 at shoulder blades) + soft vertical gravity cascade
        y_center = (
            0.162
            + 0.056 * sin(drop * pi * 0.58)
            + 0.058 * (drop ** 1.30)
        )
        # Asymmetric sweep echoing 03.jpg: tighter on -X, flowing gracefully outward behind left leg (+X)
        x_left_edge = -0.195 - 0.075 * (drop ** 0.85)
        x_right_edge = 0.200 + 0.185 * (drop ** 0.88)

        o_row = []
        i_row = []
        for u in us:
            s_u = 2.0 * u - 1.0  # -1..+1 across width
            # Gentle back wrap that never pinches inward into the tunic or rear coat flaps
            wrap_curve = -0.024 * (s_u ** 2) * (0.25 + 0.75 * v)

            # Deep, velvety multi-frequency vertical drape pleats growing smoothly from shoulders to hem
            pleat_env = (drop ** 1.25) * (0.88 + 0.12 * (1.0 - s_u * s_u))
            pleat_y = (
                0.020 * cos(7.0 * pi * u + 0.30 * drop)
                + 0.009 * sin(13.0 * pi * u - 0.75 * drop)
                + 0.004 * cos(21.0 * pi * u + 1.1 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u + 0.30 * drop) * pleat_env

            # Organic weathered / notched frontier hem (higher on -X, sweeping lower behind +X leg)
            hem_notch = (
                0.032 * sin(5.0 * pi * u + 0.4)
                + 0.017 * cos(11.0 * pi * u - 0.5)
                + 0.010 * sin(19.0 * pi * u + 0.2)
            )
            z_hem = 0.425 - 0.105 * u + hem_notch
            z_top = 1.416 - 0.018 * (s_u ** 2)
            z = z_hem + (z_top - z_hem) * v

            x = x_left_edge + (x_right_edge - x_left_edge) * u + pleat_x
            y = y_center + wrap_curve + pleat_y

            o_row.append((x, y, z))
            # Inner lining offset cleanly forward (-Y) by 7.5mm for zero z-fighting & true cloth volume
            i_row.append((x * 0.992, y - 0.0075, z + 0.003 * drop))

        # Reverse row order on outer face so (d_u x d_v) faces +Y (outward back)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=0, inner_tile=10, edge_tile=10, edge_radius=0.0032)

    # Soft curved shoulder clasp roll tucked under the burgundy cowl along top back of Cape
    s.line([p for p in outer_rows[-1]], 0.009, 0, n=8)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Flowing split ceremonial linen coat panels + split center tabard mounted on legs.

    Flap0 (pivot (-0.095, 0, 0.913)) and Flap1 (pivot (+0.095, 0, 0.913)) move with each leg
    and deform via Flow/Sway cloth morph targets for ZERO thigh/knee/cape clipping.
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 1. Sweeping pleated side/outer ceremonial coat-tail panel (wraps around outer thigh & knee)
        n_v, n_u = 28, 34
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Angle around hip: front-inner (-1.12) around outer side (0) to rear (+1.58)
                ang = -1.12 + u * 2.70
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.013 * sin(6.0 * pi * u + 0.5 * drop)
                    + 0.005 * cos(13.0 * pi * u - 0.9 * drop)
                ) * (drop ** 1.2)

                # Sweeping pointed A-line outer flare; rear edge stays comfortably inside the Cape!
                r_x = 0.122 + 0.100 * (drop ** 0.90) + pleat
                r_y = 0.128 + (0.056 - 0.026 * is_back) * (drop ** 0.95) + pleat * (0.85 - 0.45 * is_back)

                notch = (
                    0.022 * sin(9.0 * pi * u + 0.5 * side)
                    + 0.011 * cos(17.0 * pi * u)
                )
                z_hem = 0.362 + 0.122 * ((2.0 * u - 1.0) ** 2) + 0.052 * max(0.0, -sa) + notch
                z_top = 0.956 - 0.012 * max(0.0, -sa)
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.090 + 0.030 * drop)
                cy = 0.002 + 0.012 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0065) * ca, cy + (r_y - 0.0065) * sa, z + 0.003 * drop))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=1, inner_tile=6, edge_tile=8, edge_radius=0.0026)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0032, 8, n=6)

        # 2. Tapered split front ceremonial tabard half (tight natural seam under belt, clean stride parting)
        t_outer, t_inner = [], []
        for v in np.linspace(0.0, 1.0, 22):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 18):
                # Nearly meets at midline under the belt buckle (0.005) and tapers gracefully to notched point
                x_inner = 0.005 + 0.007 * (drop ** 1.35)
                x_outer = 0.096 + 0.012 * v - 0.014 * (drop ** 1.2)
                x = side * (x_inner + (x_outer - x_inner) * u)

                fold = 0.0055 * cos(3.0 * pi * u + 0.7 * drop) * (drop ** 1.1)
                y = -0.146 - 0.030 * sin(drop * pi * 0.65) + 0.022 * (u ** 1.8) + fold

                z_hem = 0.478 + 0.078 * (u ** 1.25) + 0.015 * sin(11.0 * pi * u + side)
                z_top = 0.956
                z = z_hem + (z_top - z_hem) * v

                o_row.append((x, y, z))
                i_row.append((x, y + 0.0055, z + 0.003 * drop))
            t_outer.append(o_row if side > 0 else o_row[::-1])
            t_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, t_outer, t_inner, outer_tile=1, inner_tile=6, edge_tile=8, edge_radius=0.0022)
        outer_border = [r[-1 if side > 0 else 0] for r in t_outer]
        s.line(outer_border, 0.0032, 8, n=6)
        # Subtle stitched vertical center seam & weathered hem trim
        mid_seam = [r[9] for r in t_outer[3:-1]]
        s.line(mid_seam, 0.0018, 8, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Athletic dark-twill trousers, hexagonal brushed-steel knee guards, & contoured frontier boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Thigh: sculpted dark charcoal-brown heavy twill trousers with natural quad taper & creases
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.458 + 0.475 * t
            rx = 0.068 + 0.028 * (t ** 0.72) + 0.005 * sin(pi * t)
            ry = 0.074 + 0.036 * (t ** 0.75) + 0.006 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                crease = 0.035 * sin(7.0 * pi * t + 1.8 * cos(a) + side * 0.6) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, 6, True, True)

        # Diagonal leather thigh garter strap + brass buckle (matches 03.jpg)
        for h_strap in (0.645,):
            s.form([(h_strap, 0.090, 0.100), (h_strap + 0.022, 0.091, 0.101)], 7, 26, x=x)
            s.block((x + side * 0.091, -0.015, h_strap + 0.011), (0.009, 0.020, 0.018), 11, 0.22)

        # Shin: sculpted hexagonal brushed-steel knee guard + tall contoured laced leather frontier boot
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Upper trouser knee sleeve beneath boot cuff
        s.form([
            (0.365, 0.064, 0.072),
            (0.428, 0.068, 0.076),
            (0.482, 0.070, 0.078),
            (0.518, 0.066, 0.074),
        ], 6, 26, x=x)

        # Hexagonal sculpted brushed-steel knee guard (distinctive feature of 03.jpg!)
        hex_pts = [
            (0.0, 1.0), (0.88, 0.50), (0.88, -0.50),
            (0.0, -1.0), (-0.88, -0.50), (-0.88, 0.50),
        ]
        kp_rows = []
        for depth_t, rad_scale, y_off in (
            (0.0, 1.00, -0.070),
            (0.35, 1.05, -0.088),
            (0.75, 0.86, -0.104),
            (1.0, 0.52, -0.111),
        ):
            kp_rows.append([
                (x + 0.056 * rad_scale * ux, y_off + 0.016 * (ux * ux), 0.470 + 0.068 * rad_scale * uz)
                for ux, uz in hex_pts
            ])
        s.rings(kp_rows, 5, False, True)
        # Beveled brass outer rim & leather knee straps
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0042, 11, n=7)
        for h_k in (0.438, 0.496):
            s.form([(h_k, 0.074, 0.082), (h_k + 0.015, 0.074, 0.082)], 7, 24, x=x)

        # Tall contoured leather frontier boot shaft with flared turned cuff & calf contour
        s.form([
            (0.055, 0.056, 0.064),
            (0.115, 0.061, 0.070),
            (0.165, 0.066, 0.076, 0.004),
            (0.235, 0.071, 0.084, 0.012),
            (0.305, 0.078, 0.094, 0.016),
            (0.355, 0.079, 0.092, 0.010),
            (0.392, 0.083, 0.095, 0.004),
            (0.408, 0.076, 0.086, 0.002),
        ], 7, 32, x=x)

        # Flared V-notched top leather boot cuff collar with brass rivets
        cuff_rows = []
        for t in (0.0, 0.45, 1.0):
            row = []
            for a in np.linspace(0.0, tau, 32, endpoint=False):
                front_v = max(0.0, -sin(a)) ** 1.5
                r = 0.082 + 0.006 * t + 0.004 * front_v
                z_c = 0.358 + 0.044 * t + 0.016 * front_v
                row.append((x + r * cos(a), (r + 0.011) * sin(a), z_c))
            cuff_rows.append(row)
        s.rings(cuff_rows, 7, True, True)
        s.line(cuff_rows[2] + cuff_rows[2][:1], 0.0032, 8, n=6)
        for dx in (-0.036, 0.036):
            s.orb((x + dx, -0.093, 0.388), (0.0045, 0.004, 0.0045), 2, 8, 5)

        # Embossed front leather shin plate & crossed boot lacing with brass eyelets
        s.form([
            (0.145, 0.046, 0.016),
            (0.240, 0.052, 0.018),
            (0.345, 0.054, 0.017),
        ], 7, 16, x=x, y=-0.076)
        for j in range(5):
            h_l = 0.165 + j * 0.032
            s.bar((x - 0.026, -0.086, h_l), (x + 0.026, -0.088, h_l + 0.024), 0.0028, 8, n=6)
            s.bar((x + 0.026, -0.086, h_l), (x - 0.026, -0.088, h_l + 0.024), 0.0028, 8, n=6)
            for edge in (-1, 1):
                s.orb((x + edge * 0.030, -0.083, h_l + 0.008), (0.0042, 0.0038, 0.0042), 2, 8, 5)

        # Ankle & upper calf buckled cinch straps
        for h_b, rx_b, ry_b in ((0.132, 0.068, 0.082), (0.330, 0.082, 0.097)):
            s.form([(h_b, rx_b, ry_b, 0.006), (h_b + 0.020, rx_b, ry_b, 0.006)], 6, 26, x=x)
            s.block((x + side * rx_b, 0.0, h_b + 0.010), (0.009, 0.022, 0.015), 2, 0.22)
            s.block((x + side * (rx_b + 0.006), 0.0, h_b + 0.010), (0.005, 0.014, 0.009), 5, 0.20)

        # Foot: contoured frontier boot with tapered toe box, instep strap, welt & lugged sole
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Main leather boot vamp & ankle collar
        s.form([
            (0.020, 0.074, 0.132, -0.052),
            (0.052, 0.076, 0.130, -0.054),
            (0.078, 0.070, 0.112, -0.040),
            (0.112, 0.062, 0.086, -0.014),
            (0.146, 0.059, 0.072, 0.0),
        ], 7, 28, x=x)
        # Reinforced rounded-tapered leather toe cap
        s.orb((x, -0.140, 0.048), (0.070, 0.058, 0.036), 7, 22, 12)
        # Instep leather bridge strap & brass heel spur guard
        s.form([(0.064, 0.078, 0.042), (0.084, 0.076, 0.038)], 6, 22, x=x, y=-0.082)
        s.block((x + side * 0.075, -0.082, 0.074), (0.008, 0.016, 0.012), 2, 0.20)
        # Stitched leather welt & thick dark rubber lugged sole + heel block
        s.form([
            (0.002, 0.075, 0.138, -0.054),
            (0.014, 0.080, 0.142, -0.054),
            (0.026, 0.078, 0.138, -0.054),
        ], 6, 28, x=x)
        s.line([(x + 0.077 * cos(a), -0.054 + 0.136 * sin(a), 0.026) for a in np.linspace(0.0, tau, 29)], 0.0028, 8, n=5)
        for j in range(7):
            s.block((x, -0.162 + j * 0.034, 0.007), (0.064, 0.010, 0.007), 6, 0.15)


def build_arms(s):
    """Athletic sleeves, asymmetric right shawl cap + left brushed-steel pauldron,
    signature left bronze astrolabe gauntlet with cyan plasma lenses, & articulated gloves."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Natural creased desert-linen upper sleeve (tucks cleanly under right shawl cap / left pauldron at apex)
        rows = []
        z_span = 0.376 if k == 0 else 0.398
        for u in np.linspace(0.0, 1.0, 32):
            z = 1.036 + z_span * u
            base_r = (0.056 + 0.030 * u) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                fold = sin(11.0 * pi * u + 0.7 * cos(3.0 * a) + 1.5 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.085 * fold * (1.0 - 0.65 * u) + 0.035 * sin(4.0 * a + 4.0 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.009 * cos(a + 0.5) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, 1, True, True)
        # Bicep leather cinch strap
        s.form([(1.186, 0.072, 0.078), (1.210, 0.073, 0.079)], 7, 26, x=x)
        s.block((x + side * 0.074, 0.0, 1.198), (0.008, 0.018, 0.014), 11, 0.22)

        if k == 0:
            # RIGHT SHOULDER (-X): Full-coverage draped burgundy wool shawl cap (zero khaki poke-through!)
            cap_o, cap_i = [], []
            for t in np.linspace(0.0, 1.0, 20):
                o_row, i_row = [], []
                for a in np.linspace(0.0, tau, 38, endpoint=False):
                    outward = max(0.0, -cos(a))
                    inward = max(0.0, cos(a))
                    # Smooth full dome over shoulder crest so linen sleeve is 100% enclosed above z=1.24
                    r = (0.108 - 0.008 * t) * (1.0 - 0.92 * max(0.0, (t - 0.64) / 0.36) ** 1.85)
                    pleat = 0.005 * sin(5.0 * a + 3.0 * t) * (1.0 - t)
                    notch = 0.011 * sin(9.0 * a) * ((1.0 - t) ** 1.6)
                    z = 1.236 + 0.224 * t - 0.062 * outward * (1.0 - t) + 0.018 * inward * (1.0 - t) + notch
                    px = x + (r + pleat) * cos(a)
                    py = (1.11 * (r + pleat)) * sin(a)
                    o_row.append((px, py, z))
                    i_row.append((x + max(0.004, r - 0.006) * cos(a), 1.08 * max(0.004, r - 0.006) * sin(a), z + 0.002))
                cap_o.append(o_row)
                cap_i.append(i_row)
            s.rings(cap_o, 0, True, True)
            s.rings([r[::-1] for r in cap_i], 10, True, True)
            s.line(cap_o[0] + cap_o[0][:1], 0.0028, 10, n=6)
        else:
            # LEFT SHOULDER (+X): Sculpted weathered brushed-steel/pewter layered pauldron (from 03.jpg!)
            for tier, (z0, h_span, r_base, tile_p) in enumerate((
                (1.258, 0.072, 0.098, 5),
                (1.305, 0.145, 0.108, 5),
            )):
                p_rows = []
                for t in np.linspace(0.0, 1.0, 16):
                    row = []
                    for a in np.linspace(0.0, tau, 36, endpoint=False):
                        outward = max(0.0, cos(a))
                        r = r_base * (1.0 - 0.08 * t)
                        if tier == 1:
                            r *= 1.0 - 0.88 * max(0.0, (t - 0.42) / 0.58) ** 1.85
                        z = z0 + h_span * t - (0.048 - 0.012 * tier) * outward * (1.0 - t)
                        row.append((x + r * cos(a), 1.09 * r * sin(a), z))
                    p_rows.append(row)
                s.rings(p_rows, tile_p, True, True)
                s.line(p_rows[0] + p_rows[0][:1], 0.0042, 2 if tier == 1 else 11, n=8)
            # Corner steel/brass rivets along pauldron rim
            for a_deg in (-55, 0, 55):
                ar = a_deg * pi / 180.0
                s.orb((x + 0.106 * cos(ar), 0.114 * sin(ar), 1.312 - 0.022 * max(0.0, cos(ar))), (0.0055, 0.0055, 0.0055), 2, 10, 6)

        # --- Forearm ---
        s.group("Fore" + str(k), (x, 0.0, 1.06))
        # Elbow joint cap
        s.orb((x, 0.0, 1.058), (0.060, 0.066, 0.064), 1, 20, 12)
        # Linen inner forearm sleeve
        s.form([
            (0.790, 0.040, 0.044),
            (0.845, 0.048, 0.052),
            (0.945, 0.060, 0.065),
            (1.045, 0.064, 0.070),
        ], 1, 28, x=x)

        if k == 0:
            # RIGHT FOREARM (-X): Wrapped distressed leather bracer with brass cuff & buckles
            for j in range(6):
                w_rows = []
                for v_w in (0.0, 0.18, 0.82, 1.0):
                    row = []
                    for a in np.linspace(0.0, tau, 28, endpoint=False):
                        tt = (j + v_w * 1.28) / 6.0
                        r = 0.048 + 0.020 * tt + 0.003 * sin(pi * v_w)
                        z_w = 0.818 + 0.195 * tt + 0.007 * cos(a + 0.85 * j)
                        row.append((x + r * cos(a), 1.08 * r * sin(a), z_w))
                    w_rows.append(row)
                s.rings(w_rows, 7 if j % 2 == 0 else 6, True, True)
            s.form([(0.805, 0.050, 0.054), (0.822, 0.053, 0.057)], 2, 26, x=x)
            s.form([(0.996, 0.068, 0.074), (1.015, 0.069, 0.075)], 7, 26, x=x)
            for h_s in (0.865, 0.945):
                s.block((x - 0.062, -0.014, h_s), (0.008, 0.018, 0.014), 5, 0.22)
        else:
            # LEFT FOREARM (+X): Signature Ornate Bronze Astrolabe Gauntlet with 2 Glowing Cyan Plasma Vials!
            # Contoured bronze & steel bracer shell with swept outer navigation crest
            g_rows = []
            for t in np.linspace(0.0, 1.0, 24):
                z_g = 0.808 + 0.224 * t
                row = []
                for a in np.linspace(0.0, tau, 32, endpoint=False):
                    # Crest flares along outer-front edge (+X, -Y)
                    crest_w = max(0.0, cos(a + 0.45)) ** 2.6
                    crest_profile = sin(pi * (t ** 0.85)) ** 1.15
                    r_base = 0.050 + 0.022 * t + 0.004 * sin(pi * t)
                    r = r_base + 0.028 * crest_w * crest_profile
                    row.append((x + r * cos(a), 1.08 * r * sin(a), z_g))
                g_rows.append(row)
            s.rings(g_rows, 2, True, True)
            # Dark leather under-straps & steel trim bands
            for h_band, r_b in ((0.818, 0.055), (0.915, 0.068), (1.012, 0.074)):
                s.hoop((x, 0.0, h_band), r_b, 0.0052, 5 if h_band > 0.9 else 11, False, 28)
            # Pointed sculpted bronze dorsal fin tip above the upper crystal (exact silhouette from 03.jpg!)
            s.crest((x + 0.044, -0.052, 0.968), (x + 0.072, -0.062, 1.054), 0.025, 2, back=0.006, hard=False)
            # TWO large recessed glowing solar-wind cyan oval plasma crystals angled cleanly toward front-outer view
            for h_c, rx_c, rz_c in ((0.948, 0.018, 0.030), (0.870, 0.017, 0.027)):
                cx_c = x + 0.044
                cy_c = -0.054
                s.orb((cx_c - 0.002, cy_c + 0.004, h_c), (rx_c * 1.38, rx_c * 1.24, rz_c * 1.24), 3, 18, 10, tilt=0.0)
                s.orb((cx_c, cy_c, h_c), (rx_c * 1.22, rx_c * 1.12, rz_c * 1.14), 2, 18, 10, tilt=0.0)
                s.orb((cx_c + 0.006, cy_c - 0.009, h_c), (rx_c * 0.92, rx_c * 0.86, rz_c * 0.90), 4, 18, 10, tilt=0.0)

        # --- Articulated Armored Leather Gloves (Palm0/1 + Digits0/1) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Sculpted wrist cuff & palm metacarpals
        s.form([
            (0.710, 0.042, 0.020),
            (0.728, 0.051, 0.025),
            (0.754, 0.048, 0.028, -0.003),
            (0.782, 0.040, 0.030, -0.003),
            (0.806, 0.036, 0.028),
        ], 7, 28, x=x)
        # Steel dorsal knuckle armor plate & glowing cyan node on left glove (+X) / steel compass stud on right
        s.block((x + side * 0.006, 0.018, 0.752), (0.034, 0.011, 0.028), 5, 0.30)
        if k == 1:
            s.block((x + 0.012, 0.026, 0.752), (0.017, 0.005, 0.015), 2, 0.25)
            s.block((x + 0.014, 0.030, 0.752), (0.011, 0.003, 0.010), 4, 0.20)
        else:
            s.block((x - 0.010, 0.026, 0.752), (0.015, 0.005, 0.014), 2, 0.25)
            s.block((x - 0.011, 0.030, 0.752), (0.009, 0.003, 0.009), 9, 0.20)

        # Articulated opposable thumb
        s.orb((x - side * 0.026, -0.010, 0.760), (0.020, 0.019, 0.030), 7, 16, 10, -0.28 * side)
        s.line([
            (x - side * 0.028, -0.009, 0.768),
            (x - side * 0.052, -0.022, 0.744),
            (x - side * 0.062, -0.036, 0.716),
            (x - side * 0.054, -0.048, 0.698),
        ], 0.016, 7, 0.010, 12)
        s.orb((x - side * 0.054, -0.048, 0.698), (0.0095, 0.010, 0.010), 6, 12, 8)

        # Knuckle beads along palm edge
        for j in range(4):
            dx = side * (j - 1.5) * 0.024
            s.orb((x + dx, 0.014, 0.724), (0.011, 0.011, 0.013), 5, 12, 8)

        # Four segmented naturally curled fingers in Digits0 / Digits1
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
            s.line(f_path, 0.0125, 7, 0.009, 12)
            for joint in f_path[1:3]:
                s.orb(joint, (0.0115, 0.012, 0.012), 5 if j in (0, 1) and k == 1 else 6, 12, 8)


def build_head_and_compass(s):
    """Engraved antique hammered-brass respirator helm, curved glass goggles, & FreeCAD Compass halo."""
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.638  # Crown/optic center height

    # 1. Sleek fitted ribbed antique bronze helmet dome (NO giant brown sausage rolls!)
    s.form([
        (z - 0.148, 0.072, 0.078, 0.005),
        (z - 0.110, 0.098, 0.106, 0.004),
        (z - 0.055, 0.118, 0.128, 0.002),
        (z + 0.005, 0.128, 0.138, 0.002),
        (z + 0.068, 0.126, 0.136, 0.002),
        (z + 0.118, 0.104, 0.114, 0.002),
        (z + 0.148, 0.064, 0.072, 0.002),
        (z + 0.162, 0.014, 0.016, 0.002),
    ], 3, 44)

    # Outer hammered brass dome shell with longitudinal temple ribs
    s.form([
        (z - 0.010, 0.131, 0.136, -0.004),
        (z + 0.055, 0.133, 0.140, -0.004),
        (z + 0.112, 0.112, 0.120, -0.002),
        (z + 0.148, 0.068, 0.076, 0.0),
        (z + 0.166, 0.012, 0.014, 0.0),
    ], 2, 44)

    # Refined tightly wrapped dark-bronze/linen occiput wraps strictly behind the ear hubs (clean jaw silhouette!)
    for j in range(4):
        z_band = z - 0.084 + 0.035 * j
        path = [
            (0.128 * cos(t), 0.010 + 0.138 * sin(t), z_band + 0.010 * sin(t * 2.0 + j * 0.5))
            for t in np.linspace(0.22, pi - 0.22, 32)
        ]
        s.line(path, 0.013, 3 if j % 2 == 0 else 7, n=10)

    # Ornate raised fluted brass diadem / brow crown band (contoured flush along dome curvature!)
    brow_arc = [
        (0.134 * cos(t), -0.006 - 0.135 * sin(t), z + 0.074 + 0.022 * sin(t))
        for t in np.linspace(-0.12, pi + 0.12, 42)
    ]
    s.line(brow_arc, 0.014, 2, n=12)
    # Chased curved vertical armor flutes hugging the hammered brass dome seamlessly
    for k in range(-5, 6):
        if k == 0:
            continue
        ang = pi * 0.5 + k * 0.185
        flute_pts = [
            (r_f * cos(ang), -0.004 - (r_f + 0.004) * sin(ang), z + dz_f + 0.016 * sin(ang))
            for r_f, dz_f in ((0.131, 0.072), (0.122, 0.095), (0.106, 0.118), (0.082, 0.138))
        ]
        s.line(flute_pts, 0.0042, 11, 0.0022, n=7)
    # Central circular brow medallion: burnished brass bezel + frosted cyan-silver jewel
    s.bar((0.0, -0.130, z + 0.096), (0.0, -0.152, z + 0.096), 0.024, 2, n=24)
    s.hoop((0.0, -0.153, z + 0.096), 0.020, 0.0042, 11, True, 24)
    s.orb((0.0, -0.153, z + 0.096), (0.016, 0.007, 0.016), 9, 18, 10)
    s.orb((0.0, -0.158, z + 0.096), (0.0065, 0.003, 0.0065), 4, 12, 6)

    # Side circular brass ear-resonator hubs + temple trim
    for side in (-1, 1):
        s.bar((side * 0.116, 0.004, z + 0.002), (side * 0.144, 0.004, z + 0.002), 0.042, 3, n=26)
        s.bar((side * 0.142, 0.004, z + 0.002), (side * 0.150, 0.004, z + 0.002), 0.032, 2, n=24)
        s.bar((side * 0.149, 0.004, z + 0.002), (side * 0.155, 0.004, z + 0.002), 0.015, 5, n=16)

    # 2. Sculpted Antique Brass Aviator / Respirator Faceplate (faithful to 03.jpg!)
    # Smooth cheek & brow carapace hugging front of cranium
    s.form([
        (z - 0.135, 0.044, 0.048, -0.072),
        (z - 0.105, 0.074, 0.070, -0.064),
        (z - 0.065, 0.098, 0.092, -0.046),
        (z - 0.018, 0.118, 0.112, -0.030),
        (z + 0.035, 0.124, 0.118, -0.025),
        (z + 0.078, 0.112, 0.108, -0.020),
    ], 2, 36)

    # Contoured central respirator muzzle / breather snout descending from nose bridge to chin
    s.form([
        (z - 0.138, 0.032, 0.026, -0.114),
        (z - 0.116, 0.048, 0.042, -0.126),
        (z - 0.078, 0.056, 0.048, -0.128),
        (z - 0.042, 0.046, 0.042, -0.126),
        (z - 0.008, 0.024, 0.028, -0.130),
        (z + 0.034, 0.018, 0.022, -0.134),
    ], 2, 28)

    # Crisp sculpted nasal spine bridge between the goggles
    s.crest((0.0, -0.145, z + 0.058), (0.0, -0.168, z - 0.068), 0.018, 2, back=-0.010, hard=False)
    # Recessed lower respirator grille housing + 5 crisp dark-bronze vertical vent slots
    s.block((0.0, -0.162, z - 0.108), (0.034, 0.012, 0.028), 3, 0.28)
    s.block((0.0, -0.171, z - 0.108), (0.028, 0.004, 0.022), 11, 0.24)
    for k in range(-2, 3):
        s.block((k * 0.0095, -0.175, z - 0.108), (0.0026, 0.003, 0.017), 6, 0.10)

    # Recessed Round/Teardrop Antique Optical Goggles (reflective frosted silver-cyan glass!)
    for side in (-1, 1):
        gx = side * 0.050
        gy = -0.136
        gz = z + 0.004
        # Deep dark-bronze recessed socket ring
        s.bar((gx, gy + 0.022, gz), (gx, gy - 0.016, gz), 0.041, 3, n=28)
        # Raised beveled burnished-brass goggle bezel
        s.hoop((gx, gy - 0.016, gz), 0.036, 0.0068, 2, True, 30)
        s.hoop((gx, gy - 0.020, gz), 0.031, 0.0032, 11, True, 28)
        # Domed antique frosted icy-silver/blue optical glass lens (Tile 9)
        s.orb((gx, gy - 0.014, gz), (0.032, 0.015, 0.031), 9, 26, 14, tilt=-side * 0.12)
        # Subtle delicate brow ridge + cheek trim line curving cleanly around the goggle
        s.line([
            (0.0, -0.156, z + 0.040),
            (side * 0.052, -0.150, z + 0.048),
            (side * 0.104, -0.114, z + 0.040),
            (side * 0.134, -0.022, z + 0.036),
        ], 0.0085, 2, 0.005, 10)
        # Lower cheek respirator intake conduit + small brass breather valve
        s.line([
            (side * 0.036, -0.158, z - 0.052),
            (side * 0.072, -0.132, z - 0.068),
            (side * 0.102, -0.088, z - 0.060),
            (side * 0.122, -0.026, z - 0.026),
        ], 0.0085, 11, 0.005, 9)
        s.bar((side * 0.056, -0.130, z - 0.088), (side * 0.068, -0.146, z - 0.094), 0.015, 3, n=18)
        s.hoop((side * 0.068, -0.147, z - 0.094), 0.012, 0.0032, 2, True, 16)
        # Temple rivets
        s.orb((side * 0.098, -0.112, z + 0.012), (0.0042, 0.0042, 0.0042), 5, 8, 5)
        s.orb((side * 0.088, -0.118, z - 0.038), (0.0042, 0.0042, 0.0042), 5, 8, 5)

    # Compact rear brass gimbal bracket on Head connecting dome occiput to Compass crown plane
    for side in (-1, 1):
        s.line([
            (side * 0.126, 0.022, z + 0.004),
            (side * 0.148, 0.058, z + 0.004),
            (side * 0.158, 0.086, z + 0.004),
        ], 0.0075, 11, 0.006, 10)
    s.line([
        (0.0, 0.112, z + 0.118),
        (0.0, 0.126, z + 0.148),
        (0.0, 0.092, z + 0.162),
    ], 0.008, 11, 0.006, 10)

    # 3. Precision FreeCAD 26.3 Solar-Wind Compass Crown (mounted closely behind ears/crown!)
    cy = 0.088
    s.group("Compass", (0.0, cy, z))
    if COMPASS_OBJ.is_file():
        s.import_obj(COMPASS_OBJ, tile=2, scale=1.0, offset=(0.0, cy, z), smooth=False)
    else:
        # High-res parametric fallback if OBJ ever missing
        for r, th in ((0.164, 0.008), (0.213, 0.009)):
            s.hoop((0.0, cy, z), r, th, 2, True, 48)
        for k in range(8):
            a = k * tau / 8.0
            r_end = 0.340 if k == 2 else 0.305 if k in (0, 4) else 0.245 if k == 6 else 0.270
            s.bar((0.164 * cos(a), cy, z + 0.164 * sin(a)), (r_end * cos(a), cy, z + r_end * sin(a)), 0.011, 2, 0.001, 8, True)

    # Multi-material steel & tarnished-bronze precision accents on the Compass cardinal hubs
    for k in range(8):
        a = k * tau / 8.0
        r_riv = 0.213
        s.orb((r_riv * cos(a), cy - 0.010, z + r_riv * sin(a)), (0.0065 if k % 2 == 0 else 0.0048,) * 3, 5 if k % 2 == 0 else 11, 10, 6)
    # Subtle glowing solar-wind cyan zenith jewel embedded in the North compass hub
    s.orb((0.0, cy - 0.011, z + 0.213), (0.0075, 0.0055, 0.0075), 4, 12, 6)


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape, Flap0, and Flap1.

    Produces organic traveling wind-waves, backward stride billow, and turn-lag sway
    strictly pinned at the shoulder/waist attachment line with ZERO body penetration.
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    # Smooth C1 pin: zero displacement & zero slope at attachment line, full flow at hem
    pin = (t ** 2) * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    if group == "Cape":
        # Natural backward billow (+Y in Blender) + traveling sinuous pleat ripple + gentle hem lift
        wave_a = np.sin(x * 15.0 + t * 5.6) * 0.017 * pin
        wave_b = np.cos(x * 23.0 - t * 4.2) * 0.007 * pin
        dy = 0.148 * pin + 0.032 * (t ** 2) * np.cos(x * 9.5) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.011 * np.cos(x * 13.0 + t * 4.5) * pin
        dx = 0.024 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sway (+X) with soft helical ripple across pleats
        sx = 0.125 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.032 * pin * np.sin(x * 11.0 + t * 4.8) + 0.014 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: outward + slightly backward parting flare so panels clear knees cleanly
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Keep front tabard portion (y < -0.10) flaring gently forward/outward so it NEVER clips backward into thighs!
        is_front = np.clip((-y - 0.09) / 0.08, 0.0, 1.0)
        ripple = np.sin(y * 16.0 + t * 4.8) * 0.009 * pin
        dx = side * (0.040 + 0.012 * is_front) * pin + ripple * 0.5
        dy = (0.046 * (1.0 - is_front) - 0.026 * is_front) * pin + ripple * 0.6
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
