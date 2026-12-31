"""31 · Matriarch Lyria, The Stellar Weaver ("She threads broken family routes together in a silver loom.").

Team 2 — Forge Meridian flowing-cloth overhaul:
- Precision parametric silver-gold filigree Celestial Star-Loom Halo Crown (double rings, 3 cardinal hollow-diamond stars, 4 diagonal starbursts)
- Serene, dignified matriarchal Orbital human face registered to outrider_eyes.gdshader + delicate V-chevron forehead diadem + dark hairline framing
- Graceful pointed-arch double-sided velvet hood seamlessly transitioning into a two-tier upturned pointed-wing ceremonial shoulder capelet
- Tailored midnight-indigo feminine bodice with sculpted 8-pointed gold chest star, diamond sapphire sternum brooch, V-chevron brocade waist belt, and diamond sapphire-star buckle
- Independently draped, double-sided flowing split gown panels (Flap0 & Flap1) + precision-matched split ceremonial constellation stole with generous radial thigh/knee/calf clearance (ZERO stride clipping!)
- Full-length double-sided flowing velvet back Cape with 7 deep vertical folds, champagne-gold hem border, and custom Flow/Sway cloth morph targets
- Signature flowing wide medieval/celestial bell sleeves (Upper0/1 + Fore0/1) lined in plum-slate silk with gold edge trim, stacked antique gold wrist bangles, and slender articulated bare human hands (Palm0/1, Digits0/1)
- Paired with 2048x1536 photorealistic PBR textures (v31_albedo.png, v31_normal.png, v31_orm.png)
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & finish match paint_v31.py tiles 0..11
PALETTE = "272a43 303352 cbb282 e0bfa9 7aa8f0"
FINISH = ["bcc5d6", "1a1b2a", "221f37", "dcb9a4", "4162a6", "2c2f4c", "e0bfa9"]

VELVET, SILK, GOLD, FACE, STARLIGHT = 0, 1, 2, 3, 4
SILVER, DARK, LINING, HANDSKIN, SAPPHIRE, BROCADE = 5, 6, 7, 8, 9, 10

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "cloth",
    8: "skin",
    9: "crystal",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
UV_SPAN = 0.307


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (stride billow & knee-clear flare) and Sway (turn-lag silk wave) shape keys."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    # Pin upper anchor cleanly under capelet / waist belt; smoothstep release to free lower hem
    pin_band = 0.075 if group_name == "Cape" else 0.065
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        ripple = (0.014 * np.sin(x * 15.0 + t * 5.0) + 0.008 * np.cos(x * 26.0 - t * 3.8)) * pin
        dx = 0.030 * np.sign(x) * np.clip(np.abs(x) / 0.36, 0.0, 1.0) * pin
        dy = 0.140 * pin + 0.025 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 13.0 + t * 4.2) * pin
    elif group_name.startswith("Flap"):
        # Split gown + center stole: keep inner center stole seam near x=0 cohesive while flaring outer folds
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Local x relative to leg pivot (±0.095): front stole lies near world x=0 -> local x ≈ -side*0.095
        world_x = x + side * 0.095
        is_outer = np.clip((np.abs(world_x) - 0.095) / 0.22, 0.0, 1.0)
        is_front = np.clip((-y - 0.12) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.04) / 0.16, 0.0, 1.0)
        ripple = 0.008 * np.sin(world_x * 16.0 + t * 4.5) * pin * is_outer
        # Flare outer gown smoothly outward, keep front stole clear of forward knee, lift rear slightly clear of heel
        dx = side * (0.034 * is_outer + 0.006 * (1.0 - is_outer)) * pin + 0.005 * np.sin(y * 12.0 + t * 3.6) * pin * is_outer
        dy = (-0.016 * is_front + 0.046 * is_rear + 0.018 * is_outer * (1.0 - is_front)) * pin + ripple
        dz = 0.016 * pin * t
    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        dx = 0.012 * np.sin(t * 5.0) * pin
        dy = 0.065 * pin + ripple
        dz = 0.020 * pin * t

    flow_co = rest + np.column_stack((dx, dy, dz))
    flow.data.foreach_set("co", flow_co.astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    s_amp = 0.115 if group_name == "Cape" else 0.044
    sx = s_amp * pin * (0.76 + 0.24 * np.cos(t * 4.4))
    sy = (0.026 if group_name == "Cape" else 0.016) * pin * np.sin(x * 11.0 + t * 4.8)
    sz = 0.014 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway.data.foreach_set("co", sway_co.astype("f4").ravel())


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0032):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _diamond_brooch(s, cx, cy, cz, hw, hh, depth=0.010, star_core=True):
    """Sculpted beveled diamond/rhombus antique-gold & silver sapphire brooch (faithful to 31.jpg)."""
    # Outer beveled gold rhombus frame
    pts_outer = [
        (cx, cy - depth * 0.2, cz + hh),
        (cx + hw, cy + depth * 0.1, cz),
        (cx, cy - depth * 0.2, cz - hh),
        (cx - hw, cy + depth * 0.1, cz),
        (cx, cy - depth * 0.2, cz + hh),
    ]
    pts_inner = [
        (cx, cy - depth * 0.75, cz + hh * 0.72),
        (cx + hw * 0.72, cy - depth * 0.45, cz),
        (cx, cy - depth * 0.75, cz - hh * 0.72),
        (cx - hw * 0.72, cy - depth * 0.45, cz),
        (cx, cy - depth * 0.75, cz + hh * 0.72),
    ]
    # Backing plate & beveled gold frame bars
    s.line(pts_outer, 0.0052, GOLD, n=8)
    s.line(pts_inner, 0.0030, SILVER, n=7)

    # Faceted sapphire diamond crystal (4 triangular facets rising to an apex)
    base_ring = [
        (cx, cy - depth * 0.35, cz + hh * 0.72),
        (cx + hw * 0.72, cy - depth * 0.15, cz),
        (cx, cy - depth * 0.35, cz - hh * 0.72),
        (cx - hw * 0.72, cy - depth * 0.15, cz),
    ]
    mid_ring = [
        (cx, cy - depth * 0.95, cz + hh * 0.40),
        (cx + hw * 0.40, cy - depth * 0.85, cz),
        (cx, cy - depth * 0.95, cz - hh * 0.40),
        (cx - hw * 0.40, cy - depth * 0.85, cz),
    ]
    apex_ring = [
        (cx, cy - depth * 1.25, cz + hh * 0.06),
        (cx + hw * 0.06, cy - depth * 1.25, cz),
        (cx, cy - depth * 1.25, cz - hh * 0.06),
        (cx - hw * 0.06, cy - depth * 1.25, cz),
    ]
    s.rings([base_ring, mid_ring], SAPPHIRE, False, True)
    s.rings([mid_ring, apex_ring], STARLIGHT if star_core else SAPPHIRE, False, True)

    if star_core:
        # Crisp tiny 4-point starlight cross glinting over the sapphire center
        s.bar((cx, cy - depth * 1.32, cz - hh * 0.34), (cx, cy - depth * 1.32, cz + hh * 0.34), 0.0016, GOLD, 0.0005, n=6, hard=True)
        s.bar((cx - hw * 0.34, cy - depth * 1.32, cz), (cx + hw * 0.34, cy - depth * 1.32, cz), 0.0016, GOLD, 0.0005, n=6, hard=True)


def _eight_point_star(s, cx, cy, cz, r_vert, r_horiz, r_diag, thickness=0.0038, tile=GOLD, core_tile=STARLIGHT):
    """Crisp sculpted 8-pointed celestial compass star in proud low relief (matches 31.jpg chest & stole stars!)."""
    # 4 cardinal tapering rays
    for dx, dz in ((0.0, r_vert), (0.0, -r_vert), (r_horiz, 0.0), (-r_horiz, 0.0)):
        s.bar((cx, cy, cz), (cx + dx, cy - 0.002, cz + dz), thickness, tile, 0.0006, n=6, hard=True)
    # 4 diagonal shorter rays
    d_c = r_diag * 0.7071
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            s.bar((cx, cy, cz), (cx + sx * d_c, cy - 0.0015, cz + sz * d_c), thickness * 0.72, tile, 0.0005, n=6, hard=True)
    # Subtle starlight core bead
    s.orb((cx, cy - 0.0025, cz), (thickness * 1.15, thickness * 0.75, thickness * 1.15), core_tile, 10, 6)


def build(s):
    build_torso_and_capelet(s)
    build_cape(s)
    build_gown_flaps_and_stole(s)
    build_legs(s)
    build_arms_and_bell_sleeves(s)
    build_head_hood_and_halo(s)


def build_torso_and_capelet(s):
    """Tailored feminine midnight-indigo bodice, two-tier pointed-wing capelet, diamond brooches & V-belt."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Under-pelvis dark silk foundation (cleanly hidden under Flap0/1 waistband)
    s.form([
        (0.815, 0.125, 0.098),
        (0.895, 0.146, 0.114),
        (0.960, 0.140, 0.110),
    ], DARK, 28)

    # 2. Tailored feminine midnight-indigo velvet bodice (refined hourglass silhouette)
    s.form([
        (0.955, 0.136, 0.106),
        (1.015, 0.126, 0.101),
        (1.085, 0.136, 0.110, -0.003),
        (1.165, 0.156, 0.128, -0.009),
        (1.238, 0.166, 0.136, -0.012),
        (1.310, 0.174, 0.130, -0.006),
        (1.372, 0.178, 0.112),
        (1.428, 0.112, 0.092),
    ], VELVET, 44)

    # Embroidered celestial silk front bodice panel (Tile 1) sitting cleanly proud on sternum/ribs
    b_rows = []
    for v in np.linspace(0.0, 1.0, 20):
        z_b = 0.995 + 0.345 * v
        # Matches bodice contour with slight +3.5mm loft
        w_half = 0.056 + 0.022 * sin(pi * v) + 0.008 * v
        y_center = -0.104 - 0.044 * sin(pi * (v ** 0.85)) - 0.012 * v
        row = []
        for u in np.linspace(-1.0, 1.0, 15):
            row.append((w_half * u, y_center + 0.018 * (u * u), z_b))
        b_rows.append(row)
    s.rings(b_rows, SILK, True, False)
    # Crisp antique gold vertical princess-seam piping framing the front bodice panel
    for edge in (0, -1):
        s.line([r[edge] for r in b_rows], 0.0030, GOLD, n=6)

    # Iconic 8-pointed gold embroidered compass star on center chest — cleanly proud of bodice panel!
    _eight_point_star(s, 0.0, -0.161, 1.222, r_vert=0.052, r_horiz=0.042, r_diag=0.026, thickness=0.0046, tile=GOLD, core_tile=STARLIGHT)

    # 3. High Embroidered Mandarin Stand Collar framing the throat (z = 1.42..1.522)
    collar_rows = []
    for t in np.linspace(0.0, 1.0, 12):
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            front_v = max(0.0, -sin(a)) ** 2.2
            r_x = 0.088 - 0.018 * t
            r_y = 0.084 - 0.016 * t
            z_c = 1.422 + 0.098 * t - 0.022 * front_v * t
            row.append((r_x * cos(a), r_y * sin(a) - 0.004, z_c))
        collar_rows.append(row)
    s.rings(collar_rows, BROCADE, True, True)
    s.line(collar_rows[-1] + collar_rows[-1][:1], 0.0032, GOLD, n=6)
    # Smooth warm alabaster-ivory neck core inside collar so no gap ever shows
    s.form([
        (1.460, 0.056, 0.055, -0.004),
        (1.525, 0.052, 0.052, -0.006),
        (1.568, 0.050, 0.050, -0.006),
    ], HANDSKIN, 28)

    # 4. Signature Two-Tier Upturned Pointed-Wing Ceremonial Shoulder Capelet (from 31.jpg!)
    # Lower tier: sweeps gracefully over upper deltoids (clears Upper0/1 pivots cleanly)
    _build_capelet_tier(
        s,
        z_neck=1.415,
        z_front_v=1.278,
        z_wing=1.258,
        z_back=1.254,
        w_wing=0.288,
        d_front=0.168,
        d_back=0.172,
        upturn=0.018,
        outer_tile=VELVET,
        trim_r=0.0035,
    )
    # Upper tier: iconic sharp upturned pagoda-celestial pointed shoulder wings + crisp front V-chevron
    _build_capelet_tier(
        s,
        z_neck=1.468,
        z_front_v=1.294,
        z_wing=1.404,
        z_back=1.316,
        w_wing=0.280,
        d_front=0.176,
        d_back=0.164,
        upturn=0.048,
        outer_tile=SILK,
        trim_r=0.0042,
    )

    # Upper sternum diamond sapphire brooch anchoring the capelet V-point (z = 1.330)
    _diamond_brooch(s, 0.0, -0.172, 1.330, hw=0.034, hh=0.044, depth=0.011, star_core=True)

    # 5. Ornate V-Chevron Brocade Waist Belt + Large Diamond Sapphire-Star Buckle
    belt_rows = []
    for t in np.linspace(0.0, 1.0, 10):
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            front_v = max(0.0, -sin(a)) ** 2.4
            rx = 0.146 - 0.006 * sin(pi * t)
            ry = 0.120 + 0.004 * front_v
            z_b = 0.968 + 0.072 * t - 0.026 * front_v
            row.append((rx * cos(a), ry * sin(a) - 0.004, z_b))
        belt_rows.append(row)
    s.rings(belt_rows, BROCADE, True, True)
    s.line(belt_rows[0] + belt_rows[0][:1], 0.0036, GOLD, n=6)
    s.line(belt_rows[-1] + belt_rows[-1][:1], 0.0036, GOLD, n=6)

    # Large iconic diamond sapphire-star waist buckle (z = 0.992)
    _diamond_brooch(s, 0.0, -0.130, 0.992, hw=0.046, hh=0.064, depth=0.012, star_core=True)

    # Twin diagonal gold-trimmed hip drape bands sweeping from under buckle over upper hips (from 31.jpg!)
    for side in (-1, 1):
        band_o, band_i = [], []
        for v in np.linspace(0.0, 1.0, 8):
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 18):
                ang = -1.25 + u * 1.45  # front-inner to outer hip
                ca, sa = cos(ang), sin(ang)
                z_lo = 0.935 - 0.095 * (u ** 0.9)
                z_hi = z_lo + 0.042
                z = z_lo + (z_hi - z_lo) * v
                rx = 0.156 + 0.036 * u
                ry = 0.132 + 0.024 * u
                px = side * rx * ca
                py = ry * sa - 0.008
                o_row.append((px, py, z))
                i_row.append((px * 0.955, py * 0.955, z))
            band_o.append(o_row if side > 0 else o_row[::-1])
            band_i.append(i_row if side > 0 else i_row[::-1])
        _add_sheet(s, band_o, band_i, BROCADE, LINING, hem_tile=GOLD, hem_radius=0.0032)
        s.line(band_o[-1], 0.0030, GOLD, n=6)

    # Short upper stole anchor panel right under the waist buckle (strictly z=0.87..0.97, well above knee swing)
    ap_rows = []
    for v in np.linspace(0.0, 1.0, 8):
        z_a = 0.872 + 0.096 * v
        hw = 0.082 - 0.008 * v
        y_a = -0.144 + 0.012 * v
        ap_rows.append([(hw * u, y_a + 0.014 * u * u, z_a) for u in np.linspace(-1.0, 1.0, 11)])
    s.rings(ap_rows, SILK, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in ap_rows], 0.0032, GOLD, n=6)


def _build_capelet_tier(s, z_neck, z_front_v, z_wing, z_back, w_wing, d_front, d_back, upturn, outer_tile, trim_r):
    """Build one sculpted double-sided celestial pointed-wing shoulder capelet tier."""
    n_v, n_u = 18, 76
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, n_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            wing_w = abs(ca) ** 1.65
            front_w = max(0.0, -sa) ** 1.45
            back_w = max(0.0, sa) ** 1.35

            # Hem drops to a crisp V at front center, lifts sharply at pointed shoulder wing tips
            hem_z = (
                z_front_v * front_w
                + z_back * back_w
                + (z_wing + upturn * (abs(ca) ** 3.2)) * wing_w
            ) / max(front_w + back_w + wing_w, 1e-4)

            top_z = z_neck - 0.012 * front_w + 0.008 * back_w
            z = hem_z + (top_z - hem_z) * (v ** 0.92)
            # Soft graceful drape curve from neck out to shoulder tips
            arch = 0.014 * sin(pi * v) * wing_w

            rx_hem = w_wing + 0.012 * (abs(ca) ** 4.0)
            rx_top = 0.092
            ry_hem = d_front * max(0.0, -sa) + d_back * max(0.0, sa) + 0.125 * wing_w
            ry_top = 0.088

            rx = rx_hem + (rx_top - rx_hem) * (v ** 1.15)
            ry = ry_hem + (ry_top - ry_hem) * (v ** 1.10)
            fold = 0.0045 * cos(6.0 * a) * (1.0 - v)

            px = (rx + fold) * ca
            py = (ry + fold) * sa
            o_row.append((px, py, z + arch))
            i_row.append((px * 0.962, py * 0.962, z + arch - 0.0055 * (1.0 - 0.5 * v)))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    s.rings(outer_rows, outer_tile, True, True)
    s.rings([row[::-1] for row in inner_rows], LINING, True, True)
    # Crisp antique gold embroidered border along the pointed capelet edge
    s.line(outer_rows[0] + outer_rows[0][:1], trim_r, GOLD, n=7)


def build_cape(s):
    """Full-length double-sided flowing midnight-indigo velvet Cape with deep vertical folds & gold hem border.

    Pivot (0, 0.13, 1.38) matches Godot's Chest accessory attachment (-0.913 Y).
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = hem, 1 = shoulder anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Smooth shoulder tuck right under capelet back + full velvety gravity sweep
        y_base = 0.130 + 0.072 * sin(drop * pi * 0.62) + 0.125 * (drop ** 1.18)
        half_w = 0.205 + 0.220 * (drop ** 0.86)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1..+1
            wrap = -0.034 * (su * su) * (0.25 + 0.75 * v)

            # 7 rich velvety vertical drape folds growing organically from shoulders to sweeping hem
            pleat_env = (drop ** 1.08) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.028 * cos(7.0 * pi * u)
                + 0.010 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.0045 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.007 * sin(7.0 * pi * u) * pleat_env

            # Graceful regal arched floor-skimming hem (slightly sweeping lower at center back)
            z_hem = 0.088 + 0.036 * (su * su) + 0.008 * cos(7.0 * pi * u)
            z_top = 1.394 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        # Reverse row order so (d_u x d_v) points outward (+Y back)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=VELVET, inner_tile=LINING, hem_tile=GOLD, hem_radius=0.0038)
    # Parallel inner gold embroidery border stripe 3.5cm above hem + gold side trim
    s.line(outer_rows[2], 0.0020, GOLD, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0030, GOLD, n=6)
    # Soft top shoulder roll tucked cleanly under the capelet
    s.line(outer_rows[-1], 0.008, VELVET, n=8)
    s.group("Chest", (0.0, 0.0, 0.913))


def build_gown_flaps_and_stole(s):
    """Independently draped flowing split gown panels (Flap0 & Flap1) + precision-matched split center stole.

    Mounted on leg pivots (±0.095, 0, 0.913) so both gown halves and stole halves swing organically
    with each striding thigh — guaranteeing ZERO knee, thigh, or calf penetration on every frame!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # --- A. Sweeping A-Line Pleated Ceremonial Gown Panel (wraps outer thigh/knee/calf cleanly) ---
        n_v, n_u = 34, 38
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Angle around leg pivot: front-inner (-1.48) sweeping behind stole around outer hip (0) to rear (+1.52)
                # Gives continuous lush velvet gown behind the pointed stole tip at rest while splitting per-leg on stride!
                ang = -1.48 + u * 3.00
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                # Rich deep vertical gown folds (velvety royal drape matching SourceCrops/31.jpg!)
                pleat_env = drop ** 1.12
                pleat = (
                    0.016 * sin(6.0 * pi * u + 0.35 * drop)
                    + 0.007 * cos(12.0 * pi * u - 0.6 * drop)
                ) * pleat_env

                # Generous radial clearance over slender leg (thigh r<=0.072, knee r<=0.056):
                # +52mm at waist, +135mm at knee, dramatic floor-skimming A-line flare at ankle!
                r_x = 0.118 + 0.122 * (drop ** 0.94) + 0.078 * (drop ** 2.5) + pleat
                r_y = 0.128 + (0.076 + 0.034 * is_back) * (drop ** 0.92) + 0.038 * (drop ** 2.4) + pleat * 0.85

                # Floor-skimming hem (z=0.068) slightly higher at very back for heel clearance
                z_hem = 0.068 + 0.024 * is_back + 0.009 * sin(6.0 * pi * u)
                z_top = 0.972 - 0.010 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.090 + 0.018 * drop)
                cy = 0.004 + 0.014 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                # Keep inner front/back margin right near midline behind the stole (|x| >= 0.005)
                if side * px < 0.005:
                    px = side * 0.005

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.007) * ca
                if side * ix < 0.007:
                    ix = side * 0.007
                i_row.append((ix, cy + max(0.02, r_y - 0.007) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=VELVET, inner_tile=LINING, hem_tile=GOLD, hem_radius=0.0038)
        # Signature vertical champagne-gold gown panel borders flanking the center stole (from 31.jpg!)
        q_idx1 = 4 if side > 0 else (n_u - 5)
        q_idx2 = 10 if side > 0 else (n_u - 11)
        s.line([r[q_idx1] for r in outer_rows], 0.0038, GOLD, n=6)
        s.line([r[q_idx2] for r in outer_rows], 0.0024, GOLD, n=5)

        # --- B. Precision-Matched Split Ceremonial Constellation Center Stole / Tabard ---
        # Left & right halves meet tightly at x = ±0.0012 at rest -> ONE unbroken majestic stole!
        st_outer, st_inner = [], []
        n_sv, n_su = 28, 16
        for v in np.linspace(0.0, 1.0, n_sv):
            drop = 1.0 - v
            o_row, i_row = [], []
            tip_taper = min(1.0, v / 0.19)
            for u in np.linspace(0.0, 1.0, n_su):
                x_inner = 0.0012
                x_outer = (0.082 + 0.024 * (drop ** 0.85)) * (0.04 + 0.96 * tip_taper)
                x = side * (x_inner + (x_outer - x_inner) * u)

                # Floats generously proud (-20mm) in front of gown panel & well clear of striding knee!
                y_front = -0.158 - 0.060 * (drop ** 0.90) - 0.014 * sin(drop * pi)
                curve_back = 0.016 * (u ** 1.7)
                y = y_front + curve_back

                z = 0.175 + (0.962 - 0.175) * v
                o_row.append((x, y, z))
                i_row.append((x, y + 0.0065, z + 0.002 * drop))

            st_outer.append(o_row if side > 0 else o_row[::-1])
            st_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, st_outer, st_inner, outer_tile=SILK, inner_tile=LINING, hem_tile=None)
        # Crisp champagne-gold outer & V-tip border piping (matches 31.jpg!)
        stole_border = [r[-1 if side > 0 else 0] for r in st_outer]
        s.line(stole_border, 0.0046, GOLD, n=7)
        stole_inner_line = [r[-3 if side > 0 else 2] for r in st_outer[3:]]
        s.line(stole_inner_line, 0.0018, GOLD, n=5)

        # Sculpted 3D gold constellation star-lines & star nodes clearly proud on stole face!
        def _stole_pt(u_frac, v_frac, lift=0.0065):
            ri = min(n_sv - 1, max(0, int(round(v_frac * (n_sv - 1)))))
            ci_raw = min(n_su - 1, max(0, int(round(u_frac * (n_su - 1)))))
            ci = ci_raw if side > 0 else (n_su - 1 - ci_raw)
            px, py, pz = st_outer[ri][ci]
            return (px, py - lift, pz)

        const_nodes = [
            (0.08, 0.84), (0.62, 0.78), (0.28, 0.66), (0.70, 0.56),
            (0.18, 0.46), (0.58, 0.36), (0.14, 0.28),
        ]
        const_pts = [_stole_pt(u_f, v_f) for u_f, v_f in const_nodes]
        for a_i, b_i in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (0, 2), (2, 4)):
            s.bar(const_pts[a_i], const_pts[b_i], 0.0020, SILVER, n=5, hard=True)
        for idx_n, pt in enumerate(const_pts):
            rad_n = 0.0056 if idx_n in (1, 3, 5) else 0.0042
            s.orb(pt, (rad_n, 0.0028, rad_n), GOLD if idx_n % 2 == 0 else SILVER, 8, 5)

        # Iconic bottom 8-pointed gold star right above the stole V-tip (bold & cleanly proud!)
        sc_x, sc_y, sc_z = _stole_pt(0.015, 0.165, lift=0.0072)
        s.bar((sc_x, sc_y, sc_z), (sc_x, sc_y - 0.001, sc_z + 0.052), 0.0042, GOLD, 0.0007, n=6, hard=True)
        s.bar((sc_x, sc_y, sc_z), (sc_x, sc_y - 0.001, sc_z - 0.052), 0.0042, GOLD, 0.0007, n=6, hard=True)
        s.bar((sc_x, sc_y, sc_z), (sc_x + side * 0.042, sc_y + 0.003, sc_z), 0.0042, GOLD, 0.0007, n=6, hard=True)
        for sz in (-1.0, 1.0):
            s.bar((sc_x, sc_y, sc_z), (sc_x + side * 0.025, sc_y + 0.0015, sc_z + sz * 0.025), 0.0030, GOLD, 0.0006, n=6, hard=True)
        s.orb((sc_x, sc_y - 0.0025, sc_z), (0.0058, 0.0030, 0.0058), STARLIGHT, 8, 5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Slender feminine midnight-indigo underskirt leggings & pointed celestial slipper-boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # Slender Thigh (max r <= 0.068 so gown panels always clear by +45mm..+135mm!)
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.052, 0.056),
            (0.560, 0.058, 0.062),
            (0.700, 0.064, 0.068),
            (0.840, 0.068, 0.072),
            (0.920, 0.064, 0.068),
        ], DARK, 24, x=x)

        # Slender Shin
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.form([
            (0.055, 0.040, 0.044),
            (0.145, 0.044, 0.048, 0.004),
            (0.275, 0.050, 0.056, 0.008),
            (0.395, 0.050, 0.054, 0.003),
            (0.490, 0.052, 0.056),
        ], DARK, 24, x=x)
        # Delicate gold ankle band on celestial boot
        s.hoop((x, 0.0, 0.145), 0.046, 0.0024, GOLD, False, 20)

        # Sleek pointed-toe dark celestial slipper-boot
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.006, 0.054, 0.112, -0.044),
            (0.028, 0.056, 0.110, -0.044),
            (0.062, 0.050, 0.092, -0.032),
            (0.105, 0.044, 0.064, -0.010),
            (0.142, 0.042, 0.048, 0.0),
        ], DARK, 24, x=x)
        s.orb((x, -0.122, 0.030), (0.046, 0.048, 0.024), DARK, 18, 10)
        s.line([(x + 0.055 * cos(a), -0.044 + 0.111 * sin(a), 0.014) for a in np.linspace(0.0, tau, 25)], 0.0024, GOLD, n=5)


def build_arms_and_bell_sleeves(s):
    """Graceful fitted upper sleeves, dramatic flowing silk-lined bell sleeves, gold wrist bangles & slender bare hands."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm (Upper0/1, pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.354 * u
            # Smoothly tapers at elbow to match Fore0/1 bell root (zero stepped seam!)
            base_r = (0.049 + 0.015 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.004
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.038 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.04 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, VELVET, True, True)

        # --- Forearm + Flowing Wide Celestial Bell Sleeve (Fore0/1, pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Smooth elbow cap & fitted inner forearm sleeve down to wrist
        s.orb((x, 0.0, 1.058), (0.052, 0.054, 0.054), VELVET, 20, 12)
        s.form([
            (0.804, 0.030, 0.032),
            (0.856, 0.036, 0.038),
            (0.952, 0.046, 0.049),
            (1.052, 0.051, 0.053),
        ], VELVET, 26, x=x)

        # Three stacked burnished antique gold wrist bangles (faithful to SourceCrops/31.jpg!)
        for idx_b, (zb, rb) in enumerate(((0.806, 0.036), (0.822, 0.0385), (0.838, 0.0405))):
            s.hoop((x, 0.0, zb), rb, 0.0048, GOLD if idx_b != 1 else SILVER, False, 24)

        # Signature Flowing Wide Medieval/Celestial Bell Sleeve (double-sided velvet outer + plum-silk inner!)
        # Blends seamlessly over elbow (z=1.062) and drapes into an iconic sweeping pendulous bell wing!
        n_sv, n_su = 30, 46
        bell_o, bell_i = [], []
        for v in np.linspace(0.0, 1.0, n_sv):  # 0 = flowing bell hem, 1 = elbow root
            drop = 1.0 - v
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, n_su, endpoint=False):
                ca, sa = cos(a), sin(a)
                out_w = max(0.0, side * ca)
                back_w = max(0.0, sa)
                front_w = max(0.0, -sa)
                drape_w = np.clip(0.55 * back_w + 0.68 * out_w + 0.25 * (out_w * back_w), 0.0, 1.0) ** 1.12

                # Oblique bell opening: clean at front wrist (z=0.852) so gold bangles & hands shine,
                # plunging gracefully down to z=0.515 along the sweeping pendulous bell wing!
                z_hem = 0.856 - 0.335 * drape_w - 0.022 * (1.0 - front_w)
                z_top = 1.062
                z = z_hem + (z_top - z_hem) * v

                flute = (0.009 * cos(5.0 * a + side * 0.4) + 0.004 * sin(9.0 * a)) * (drop ** 1.32)
                r_top = 0.052
                r_hem = 0.048 + 0.088 * out_w + 0.080 * back_w + 0.015 * front_w
                r = r_top + (r_hem - r_top) * (drop ** 1.22) + flute

                shift_x = side * (0.056 * (drop ** 1.35) * (0.35 + 0.65 * drape_w))
                shift_y = 0.048 * (drop ** 1.35) * (0.25 + 0.75 * back_w)

                px = x + shift_x + r * ca
                py = shift_y + r * sa
                o_row.append((px, py, z))
                ri = max(0.026, r - 0.0055)
                i_row.append((x + shift_x + ri * ca, shift_y + ri * sa, z + 0.003 * drop))
            bell_o.append(o_row)
            bell_i.append(i_row)

        s.rings(bell_o, VELVET, True, True)
        s.rings([row[::-1] for row in bell_i], LINING, True, True)
        # Crisp antique gold hem piping tracing the entire sweeping bell sleeve opening!
        s.line(bell_o[0] + bell_o[0][:1], 0.0038, GOLD, n=7)
        s.line(bell_o[3] + bell_o[3][:1], 0.0018, GOLD, n=5)

        # --- Slender Articulated Bare Human Hands (Palm0/1 + Digits0/1, clean matched Tile 8 skin!) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Graceful slender feminine wrist & palm
        s.form([
            (0.716, 0.033, 0.015),
            (0.734, 0.039, 0.018),
            (0.758, 0.037, 0.020, -0.002),
            (0.784, 0.031, 0.021, -0.002),
            (0.808, 0.029, 0.022),
        ], HANDSKIN, 26, x=x)

        # Slender articulated opposable thumb
        s.orb((x - side * 0.022, -0.008, 0.764), (0.015, 0.014, 0.024), HANDSKIN, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.024, -0.008, 0.768),
            (x - side * 0.044, -0.018, 0.744),
            (x - side * 0.053, -0.030, 0.720),
            (x - side * 0.048, -0.040, 0.703),
        ], 0.0115, HANDSKIN, 0.0072, 10)
        s.orb((x - side * 0.048, -0.040, 0.703), (0.0072, 0.0072, 0.0075), HANDSKIN, 10, 6)

        # Four slender tapered feminine fingers in Digits0/1
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0195
            short = ((j - 1.25) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.724),
                (x + dx * 1.07, -0.006, 0.686 + short),
                (x + dx * 1.09, -0.020, 0.656 + short),
                (x + dx * 1.05, -0.036, 0.635 + short),
            ]
            s.line(f_path, 0.0088, HANDSKIN, 0.0058, 10)
            s.orb(f_path[-1], (0.0058, 0.0058, 0.0062), HANDSKIN, 10, 6)


def _orbital_face(s, z):
    """High-resolution dignified feminine human face registered to outrider_eyes.gdshader."""
    s.group("Orbital", HEAD_PIVOT)
    w = 0.109  # Poised soft-oval feminine facial width
    profile = [
        (-0.140, 0.20, 0.042, -0.056),
        (-0.124, 0.41, 0.071, -0.042),
        (-0.096, 0.60, 0.095, -0.026),
        (-0.060, 0.76, 0.115, -0.016),
        (-0.026, 0.90, 0.128, -0.007),
        ( 0.016, 0.95, 0.132, -0.005),
        ( 0.056, 0.98, 0.132, -0.005),
        ( 0.098, 0.92, 0.128,  0.002),
        ( 0.138, 0.71, 0.102,  0.006),
        ( 0.164, 0.27, 0.054,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.140, 0.164, 59):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.022 * bump(0.0, -0.020, 0.012, 0.050) + 0.016 * bump(0.0, -0.039, 0.017, 0.012)
            cheeks = (
                0.013 * bump(0.056, -0.022, 0.033, 0.031)
                + 0.0075 * bump(0.046, 0.039, 0.038, 0.015)
                + 0.0055 * bump(0.046, 0.007, 0.023, 0.011)
                + 0.0038 * bump(0.046, 0.022, 0.028, 0.005)
            )
            hollow = 0.0105 * bump(0.046, 0.007, 0.030, 0.016) + 0.0075 * bump(0.068, -0.066, 0.019, 0.027)
            mouth_chin = (
                0.0072 * bump(0.0, -0.084, 0.032, 0.013)
                + 0.0046 * bump(0.0, -0.118, 0.020, 0.015)
                - 0.0035 * bump(0.0, -0.102, 0.022, 0.008)
            )
            y = dy + d * sin(a) - (nose + cheeks - hollow + mouth_chin) * max(0.0, -sin(a))
            row.append((x, y, z + h))
        rows.append(row)

    s.rings(rows, FACE, True, True)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    n_ang = len(angles)
    uv.clear()
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx += (side * 0.144 - vx) * min(1.0, 4.0 * rear)
            uv.append((0.5 + vx / UV_SPAN, 0.5 + (vz - 0.175) / UV_SPAN))
    s.group("Head", HEAD_PIVOT)


def build_head_hood_and_halo(s):
    """Serene Orbital portrait, dark inner hair framing, forehead filigree V-diadem, pointed-arch hood & Celestial Halo Crown."""
    s.group("Head", HEAD_PIVOT)
    z = BRIDGE_Z
    _orbital_face(s, z)

    # 1. Soft dark hair / inner wimple framing temples & forehead inside the hood (ZERO bald forehead!)
    h_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        phi = t * (pi * 0.5)
        cphi, sphi = cos(phi), sin(phi)
        row = []
        for a in np.linspace(0.0, tau, 56, endpoint=False):
            front = max(0.0, -sin(a))
            side_w = abs(cos(a))
            # Center-parted hairline framing forehead gracefully above the V-diadem
            part = 0.012 * exp(-((a + pi * 0.5) / 0.22) ** 2)
            hairline = 0.068 + part - 0.028 * (side_w ** 2.0) * (1.0 - 0.4 * front) - 0.14 * max(0.0, sin(a))
            h = hairline + (0.172 - hairline) * (sphi ** 0.90)
            rx = 0.114 * cphi
            ry = 0.135 * cphi
            row.append((rx * cos(a), 0.006 + ry * sin(a), z + h))
        h_rows.append(row)
    s.rings(h_rows, DARK, True, True)

    # 2. Delicate Silver-Gold Forehead Filigree V-Diadem & Center Diamond Setting (faithful to 31.jpg!)
    for side in (-1, 1):
        band = [
            (0.0, -0.141, z + 0.062),
            (side * 0.028, -0.135, z + 0.076),
            (side * 0.062, -0.118, z + 0.088),
            (side * 0.092, -0.086, z + 0.092),
        ]
        s.line(band, 0.0036, GOLD, 0.0022, n=7)
        s.line([(px, py - 0.001, pz + 0.0055) for px, py, pz in band], 0.0018, SILVER, 0.0012, n=6)
    _diamond_brooch(s, 0.0, -0.140, z + 0.076, hw=0.017, hh=0.021, depth=0.006, star_core=False)
    s.orb((0.0, -0.147, z + 0.076), (0.0046, 0.0025, 0.0046), STARLIGHT, 10, 6)

    # 3. Graceful Pointed-Arch Double-Sided Velvet Hood (faithful to SourceCrops/31.jpg!)
    # Closely frames her cheeks & temples (no corner hair gaps!) and slopes organically down the back into the capelet
    hood_o, hood_i = [], []
    levels = [
        # (h_rel, r_x, d_y, edge_ang, front_y_pull)
        (-0.222, 0.168, 0.168, -0.84,  0.016),
        (-0.155, 0.146, 0.166, -0.92,  0.008),
        (-0.075, 0.132, 0.164, -0.98,  0.000),
        ( 0.005, 0.126, 0.164, -1.02, -0.005),
        ( 0.068, 0.120, 0.162, -1.12, -0.008),
        ( 0.118, 0.104, 0.152, -1.26, -0.007),
        ( 0.158, 0.072, 0.126, -1.42, -0.004),
        ( 0.188, 0.032, 0.074, -1.53,  0.000),
        ( 0.204, 0.005, 0.012, -pi * 0.5, 0.002),
    ]
    hs = [p[0] for p in levels]
    n_hv, n_hu = 38, 56
    for h in np.linspace(-0.222, 0.204, n_hv):
        rx, dy, start, y_pull = [np.interp(h, hs, [p[k] for p in levels]) for k in (1, 2, 3, 4)]
        o_row, i_row = [], []
        for a in np.linspace(start, pi - start, n_hu):
            ca, sa = cos(a), sin(a)
            top_w = exp(-((h - 0.152) / 0.052) ** 2)
            peak_z = 0.016 * top_w * max(0.0, -sa)
            fold = (0.0040 * sin(5.0 * a + h * 14.0) + 0.0022 * cos(11.0 * a - h * 18.0)) * min(1.0, (0.204 - h) * 14.0)
            # Organic sloped back drape easing smoothly toward the shoulder capelet (no boxy rear cliff!)
            back_slope = max(0.0, (-0.04 - h) / 0.182) * max(0.0, sa) * 0.022
            back_fall = max(0.0, (-0.11 - h) / 0.112) * max(0.0, sa) * 0.022
            px = (rx + fold) * ca
            py = 0.010 + y_pull + (dy + fold - back_slope) * sa
            pz = z + h + peak_z - back_fall
            o_row.append((px, py, pz))
            i_row.append((px * 0.946, py - 0.0065 * sa, pz - 0.004 * max(0.0, (h + 0.05) / 0.26)))
        hood_o.append(o_row)
        hood_i.append(i_row)

    _add_sheet(s, hood_o, hood_i, outer_tile=VELVET, inner_tile=LINING, hem_tile=None)

    # Crisp antique gold braided trim piping along the entire pointed-arch front opening of the hood!
    for edge in (0, -1):
        rim = [r[edge] for r in hood_o]
        s.line(rim, 0.0052, GOLD, n=7)
        rim_in = [r[2 if edge == 0 else -3] for r in hood_o[3:-2]]
        s.line(rim_in, 0.0020, GOLD, n=5)

    # Delicate diagonal gold chevron embroidery threads across the upper hood crown (from 31.jpg!)
    for side in (-1, 1):
        for j in range(3):
            s.line([
                (0.0, -0.098 + 0.028 * j, z + 0.172 - 0.014 * j),
                (side * (0.070 + 0.015 * j), -0.068 + 0.028 * j, z + 0.128 - 0.022 * j),
                (side * (0.114 + 0.007 * j), -0.012 + 0.028 * j, z + 0.066 - 0.030 * j),
            ], 0.0018, GOLD, n=5)

    # Soft draped hood base piping sealing cleanly into the shoulder capelet
    s.line(hood_o[0], 0.0040, GOLD, n=6)

    # 4. Precision CAD-Grade Celestial Silver-Gold Star-Loom Halo Crown — positioned cleanly behind hood in Profile!
    _build_celestial_halo(s, cx=0.0, cy=0.146, cz=z + 0.034)


def _build_celestial_halo(s, cx, cy, cz):
    """Precision filigree silver-gold Celestial Star-Loom Halo Crown faithful to SourceCrops/31.jpg.

    Features:
    - Concentric burnished silver outer ring (r=0.214) & antique champagne-gold inner ring (r=0.194)
    - 24 fine radial loom-spokes & gold pearl nodes bridging the twin rings
    - 3 majestic elongated 4-point hollow-diamond cardinal stars (12 o'clock tallest, 9 & 3 o'clock)
    - 4 smaller diagonal pointed compass starburst rays (45°, 135°, 225°, 315°)
    - Slender curved rear filigree anchors connecting seamlessly into the back of the hood
    """
    r_outer = 0.214
    r_inner = 0.194

    # Twin concentric filigree rings (silver outer + champagne-gold inner)
    s.hoop((cx, cy, cz), r_outer, 0.0050, SILVER, vertical=True, n=64)
    s.hoop((cx, cy, cz), r_inner, 0.0034, GOLD, vertical=True, n=64)

    # Radial loom-spokes & tiny filigree gold pearl nodes around the double ring
    for k in range(24):
        ang = tau * k / 24.0
        # Skip lower neck zone (around -pi/2) where halo tucks behind hood
        if sin(ang) < -0.78:
            continue
        ca, sa = cos(ang), sin(ang)
        p0 = (cx + r_inner * ca, cy, cz + r_inner * sa)
        p1 = (cx + r_outer * ca, cy, cz + r_outer * sa)
        s.bar(p0, p1, 0.0018, GOLD if k % 2 == 0 else SILVER, n=6, hard=True)
        if k % 2 == 1:
            r_mid = 0.5 * (r_inner + r_outer)
            s.orb((cx + r_mid * ca, cy - 0.001, cz + r_mid * sa), (0.0038, 0.0032, 0.0038), GOLD, 8, 5)

    # Helper to construct a crisp 3D beveled hollow-diamond celestial star ray at angle `ang`
    def _hollow_diamond_star(ang, r_base, r_tip, half_w, with_cross=True):
        ca, sa = cos(ang), sin(ang)
        tx, tz = -sa, ca  # tangent perpendicular to ray
        r_mid = r_base + 0.36 * (r_tip - r_base)

        p_base = (cx + r_base * ca, cy, cz + r_base * sa)
        p_tip = (cx + r_tip * ca, cy, cz + r_tip * sa)
        p_left = (cx + r_mid * ca + half_w * tx, cy, cz + r_mid * sa + half_w * tz)
        p_right = (cx + r_mid * ca - half_w * tx, cy, cz + r_mid * sa - half_w * tz)

        # Crisp beveled outer gold rhombus frame
        s.line([p_base, p_left, p_tip, p_right, p_base], 0.0040, GOLD, n=7)

        # Inner silver filigree rhombus outline (creates genuine hollow-filigree star aesthetic!)
        def _lerp(a, b, f):
            return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)
        center = (cx + r_mid * ca, cy, cz + r_mid * sa)
        i_base = _lerp(center, p_base, 0.62)
        i_tip = _lerp(center, p_tip, 0.62)
        i_left = _lerp(center, p_left, 0.60)
        i_right = _lerp(center, p_right, 0.60)
        s.line([i_base, i_left, i_tip, i_right, i_base], 0.0022, SILVER, n=6)

        # Dark faceted sapphire recess & pinpoint starlight center bead
        s.rings([[i_base, i_left, i_tip, i_right], [
            (center[0], center[1] - 0.0025, center[2] + 0.002),
            (center[0] + 0.002, center[1] - 0.0025, center[2]),
            (center[0], center[1] - 0.0025, center[2] - 0.002),
            (center[0] - 0.002, center[1] - 0.0025, center[2]),
        ]], SAPPHIRE, False, True)
        s.orb((center[0], center[1] - 0.0032, center[2]), (0.0040, 0.0025, 0.0040), STARLIGHT, 8, 5)

        if with_cross:
            # Tiny secondary side needle barbs at base of the cardinal diamond (iconic in 31.jpg!)
            for sgn in (-1.0, 1.0):
                b0 = (cx + (r_base + 0.010) * ca, cy, cz + (r_base + 0.010) * sa)
                b1 = (cx + (r_base + 0.022) * ca + sgn * (half_w * 1.15) * tx, cy,
                      cz + (r_base + 0.022) * sa + sgn * (half_w * 1.15) * tz)
                s.bar(b0, b1, 0.0024, SILVER, 0.0006, n=6, hard=True)

    # 3 Majestic Cardinal Hollow-Diamond Stars: Top (90° tallest), Left (0°), Right (180°)
    _hollow_diamond_star(pi * 0.5, r_base=r_inner - 0.004, r_tip=0.354, half_w=0.032, with_cross=True)
    _hollow_diamond_star(0.0,      r_base=r_inner - 0.004, r_tip=0.326, half_w=0.026, with_cross=True)
    _hollow_diamond_star(pi,       r_base=r_inner - 0.004, r_tip=0.326, half_w=0.026, with_cross=True)

    # 4 Diagonal Compass Starburst Rays (45°, 135°, 225°, 315°)
    for deg in (45.0, 135.0, 215.0, 325.0):
        ang = deg * pi / 180.0
        ca, sa = cos(ang), sin(ang)
        tx, tz = -sa, ca
        # Primary tapered silver-gold ray spike
        s.bar((cx + r_inner * ca, cy, cz + r_inner * sa),
              (cx + 0.282 * ca, cy, cz + 0.282 * sa), 0.0058, GOLD, 0.0006, n=6, hard=True)
        # Flanking tiny filigree side barbs
        for sgn in (-1.0, 1.0):
            s.bar((cx + r_outer * ca, cy, cz + r_outer * sa),
                  (cx + 0.244 * ca + sgn * 0.018 * tx, cy, cz + 0.244 * sa + sgn * 0.018 * tz),
                  0.0024, SILVER, 0.0005, n=5, hard=True)
        # Small sapphire-gold jewel bead at base of diagonal ray
        s.orb((cx + (r_outer - 0.008) * ca, cy - 0.002, cz + (r_outer - 0.008) * sa), (0.0058, 0.0038, 0.0058), GOLD, 8, 5)
        s.orb((cx + (r_outer - 0.008) * ca, cy - 0.004, cz + (r_outer - 0.008) * sa), (0.0032, 0.0020, 0.0032), STARLIGHT, 8, 5)

    # Twin discreet curved silver filigree anchor struts joining halo into back of hood (zero floating parts!)
    for side in (-1, 1):
        s.line([
            (cx + side * 0.068, cy - 0.036, cz - 0.048),
            (cx + side * 0.130, cy - 0.012, cz - 0.032),
            (cx + side * r_inner * cos(0.28), cy, cz - r_inner * sin(0.28)),
        ], 0.0036, SILVER, 0.0028, n=6)
