"""#02 Jaxen "Scrap" Thorne — "The Void Salvager" (Team 1 — Atelier Solaris Overhaul).

Lead PBR Surface, Character Sculptor & GIMP 3.2 Artist: Marcus Korr
"He returns the nameplate from every hull he cuts open."

Key Engineering & Aesthetic Upgrades over Refit3:
- Athletic rugged void-salvager anatomy (taut V-taper torso, natural limbs, realistic 1:7.3 head scale)
- Sleek multi-part dark-titanium salvage helmet & fitted welding respirator mask (`Head`) with
  sagittal brow ridge, machined ear-cup comms, contoured reflective cyan-tinted welding goggles,
  louvered central rebreather snout, dual angled brass-ringed cheek filter canisters & ribbed hoses
- Articulated shoulder-mounted brass & steel salvage searchlight (`Lamp`, pivot (0.18, 0.08, 1.44))
  on a dual-joint servo arm with glowing cyan Fresnel optic — swivels cleanly with glance & focus!
- Sculpted angled V-pectoral gunmetal chestplate with iconic weathered ivory skull medallion (-X)
  and 6-point coral-red starburst insignia (+X), 3 overlapping abdominal armor plates, welded brass
  D-ring shoulder harness, chamfered twin-cylinder salvage backpack, and holstered plasma hull-cutter
- Heavy saddle-leather utility belt with machined steel quick-release buckle, twin double-flap hip
  pouches, diagonal cross-hip strap with dangling brass hull-nameplate trophy fob, and dual drop-leg
  thigh pouches strapped to creased dark-charcoal utility trousers
- Double-sided, naturally pleated oil-weathered heavy canvas split work-apron/utility coat panels
  (`Flap0`/`Flap1`, pivots (±0.095, 0, 0.913)) with custom Flow/Sway cloth morphs & ZERO leg clipping
- Riveted steel pauldrons (coral-red stencil stripe on +X), armored forearm bracers, articulated
  padded rescue gauntlets (`Palm0/1` + `Digits0/1`), hexagonal kneepads, tall shin greaves & heavy boots
- Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 PBR atlases (v02_albedo, v02_normal, v02_orm)
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & Finish matching paint_v02.py tiles 0..11
PALETTE = "3d454f 78828c c4503d 4e5762 5ae8ff"
FINISH = ["a0a9b3", "2e343d", "6e4c33", "4a4138", "132c3a"]
TILE_OVERRIDES = {10: "d6d0c4", 11: "bc9353"}
SURFACE_KINDS = {
    0: "cloth",
    1: "metal",
    2: "plate",
    3: "metal",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "plate",
    11: "brass",
}

SUIT, ARMOR, STENCIL, DARK_TI, LAMP_GLOW = 0, 1, 2, 3, 4
STEEL, RUBBER, LEATHER, CANVAS, GLASS, IVORY, BRASS = 5, 6, 7, 8, 9, 10, 11


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=RUBBER, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with genuine thickness and optional hem binding."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a crisp flat beveled leather/webbing harness strap along a 3D path."""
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


def _oriented_dome(s, center, axis, rx, ry, depth, tile, n=24, steps=10):
    """Smooth elliptical dome oriented along `axis` (ideal for angled curved welding goggle lenses!)."""
    c = Vector(center)
    ax = Vector(axis).normalized()
    ref = Vector((0.0, 0.0, 1.0))
    if abs(ax.dot(ref)) > 0.95:
        ref = Vector((1.0, 0.0, 0.0))
    u = ref.cross(ax).normalized()
    v = ax.cross(u).normalized()
    rings = []
    for j in range(steps + 1):
        phi = (pi * 0.5) * (j / float(steps))
        cp, sp = cos(phi), sin(phi)
        r_scale = max(0.02, cp)
        row = []
        for k in range(n):
            a = tau * k / n
            p = c + u * (rx * r_scale * cos(a)) + v * (ry * r_scale * sin(a)) + ax * (depth * sp)
            row.append(tuple(p))
        rings.append(row)
    s.rings(rings, tile, True, True)


def build(s):
    build_torso(s)
    build_backpack(s)
    build_lamp(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Rugged athletic void-salvager torso: dark charcoal flight suit, angled V-pectoral armor,
    skull & starburst emblems, 3 abdominal plates, leather harness, utility belt, pouches & nameplate."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Pelvis & Under-Suit Waist (weathered dark charcoal utility trousers)
    s.form([
        (0.768, 0.144, 0.116),
        (0.836, 0.160, 0.128),
        (0.914, 0.162, 0.130),
        (0.974, 0.154, 0.125),
    ], SUIT, 34)
    # Tailored front trouser fly & hip gusset seams
    s.line([(0.0, -0.130, 0.950), (0.0, -0.128, 0.852), (0.0, -0.116, 0.782)], 0.0042, DARK_TI, n=6)
    for side in (-1, 1):
        s.line([(side * 0.036, -0.125, 0.948), (side * 0.076, -0.114, 0.860)], 0.0030, DARK_TI, n=5)

    # 2. Rugged V-Taper Utility Flight-Suit Torso Core (natural creases, lean waist, broad chest)
    suit_rows = []
    profile = [
        (0.955, 0.154, 0.126),
        (1.022, 0.146, 0.122),
        (1.102, 0.154, 0.130),
        (1.192, 0.178, 0.144),
        (1.284, 0.200, 0.150),
        (1.356, 0.204, 0.136),
        (1.406, 0.178, 0.112),
        (1.456, 0.106, 0.094),
    ]
    zs, wxs, wys = zip(*profile)
    for t in np.linspace(0.0, 1.0, 26):
        z = zs[0] + (zs[-1] - zs[0]) * t
        wx = float(np.interp(z, zs, wxs))
        wy = float(np.interp(z, zs, wys))
        row = []
        for a in np.linspace(0.0, tau, 42, endpoint=False):
            ca, sa = cos(a), sin(a)
            crease = 0.0032 * sin(5.0 * a + 8.0 * t) * sin(pi * t)
            row.append(((wx + crease) * ca, (wy + crease) * sa, z))
        suit_rows.append(row)
    s.rings(suit_rows, SUIT, True, True)

    # 3. Thick Wrapped Ribbed Salvage Neck Gaiter / Seal Collar (anchors helmet cleanly, zero gap!)
    s.form([
        (1.420, 0.098, 0.094),
        (1.490, 0.086, 0.086),
        (1.555, 0.078, 0.078),
    ], RUBBER, 28)
    for j in range(3):
        rows = []
        for t in np.linspace(0.0, 1.0, 11):
            ring = []
            for a in np.linspace(0.0, tau, 52, endpoint=False):
                front_drop = max(0.0, -sin(a)) ** 1.3
                bulge = sin(pi * t) ** 0.85
                rx = 0.140 - 0.014 * j + 0.014 * bulge + 0.004 * sin(4.0 * a + j)
                ry = 0.132 - 0.012 * j + 0.014 * bulge + 0.004 * cos(3.0 * a - j)
                h = 1.394 + 0.030 * j + 0.044 * t - 0.022 * front_drop * (1.0 - 0.25 * j)
                ring.append((rx * cos(a), ry * sin(a) - 0.008 * front_drop, h))
            rows.append(ring)
        s.rings(rows, SUIT if j != 1 else DARK_TI, True, True)
    # Sealed metallic collar gasket ring at base of helmet
    s.hoop((0.0, -0.004, 1.494), 0.104, 0.0075, DARK_TI, False, 32)
    s.hoop((0.0, -0.004, 1.500), 0.100, 0.0032, STEEL, False, 32)

    # 4. Sculpted Angled V-Pectoral Gunmetal Steel Chestplate (exact silhouette of 02.jpg!)
    # Base armored cuirass backing frame hugging upper ribcage
    s.form([
        (1.200, 0.168, 0.142),
        (1.248, 0.194, 0.158),
        (1.335, 0.210, 0.160),
        (1.388, 0.184, 0.134),
        (1.425, 0.136, 0.108),
    ], DARK_TI, 36)

    # Twin sculpted beveled gunmetal pectoral plates (-X and +X) meeting at a clean sternum bevel
    for side in (-1, 1):
        pec_rows = []
        v_prof = [
            (0.00, 0.00),
            (0.08, 0.85),
            (0.24, 1.00),
            (0.55, 1.00),
            (0.86, 0.94),
            (0.95, 0.72),
            (1.00, 0.05),
        ]
        for v, bv in v_prof:
            row = []
            for u in np.linspace(0.0, 1.0, 18):
                ang = -pi * 0.5 + side * (0.055 + u * 1.18)
                ca, sa = cos(ang), sin(ang)
                # Crisp tactical V-cut bottom edge dipping down at sternum and sweeping sharply up toward flanks!
                z_bot = 1.214 + 0.056 * (u ** 1.05)
                z_top = 1.384 + 0.018 * sin(pi * u) - 0.024 * (u ** 1.7)
                z = z_bot + (z_top - z_bot) * v
                bu = min(1.0, u / 0.10, (1.0 - u) / 0.12)
                bevel = bv * bu
                wx = 0.200 + 0.017 * bevel
                wy = 0.160 + 0.020 * bevel
                row.append((wx * ca, wy * sa, z))
            pec_rows.append(row if side > 0 else row[::-1])
        s.rings(pec_rows, ARMOR, False, False)
        # Beveled dark edge outline & recessed panel seams
        s.line(pec_rows[0], 0.0044, DARK_TI, n=6)
        s.line(pec_rows[-1], 0.0042, DARK_TI, n=6)
        # Machined steel rivets near corners of each pectoral plate
        for rx_s, ry_s, rz_s in (
            (side * 0.032, -0.175, 1.246),
            (side * 0.140, -0.136, 1.280),
            (side * 0.148, -0.128, 1.366),
            (side * 0.038, -0.160, 1.374),
        ):
            s.orb((rx_s, ry_s, rz_s), (0.0042, 0.0042, 0.0042), STEEL, 10, 6)

    # Crisp recessed vertical center sternum plate & channel
    s.line([(0.0, -0.174, 1.214), (0.0, -0.176, 1.312), (0.0, -0.150, 1.388)], 0.0068, DARK_TI, n=8)
    s.line([(0.0, -0.180, 1.220), (0.0, -0.182, 1.312), (0.0, -0.156, 1.384)], 0.0024, STEEL, n=6)

    # 5. ICONIC RIGHT-CHEST (-X, viewer's left) WEATHERED IVORY SKULL MEDALLION (exact match to 02.jpg!)
    sx, sy, sz = -0.098, -0.164, 1.334
    ax_s = Vector((-0.38, -0.92, 0.08)).normalized()
    u_s = Vector((0.0, 0.0, 1.0)).cross(ax_s).normalized()
    v_s = ax_s.cross(u_s).normalized()
    _oriented_cylinder(s, (sx, sy, sz), ax_s, 0.033, 0.012, DARK_TI, n=26)
    _oriented_ring(s, Vector((sx, sy, sz)) + ax_s * 0.005, ax_s, 0.031, 0.0034, STEEL, n=24)
    # Sculpted domed ivory skull cranium & lower jaw
    _oriented_dome(s, Vector((sx, sy, sz)) + ax_s * 0.003 + v_s * 0.003, ax_s, 0.025, 0.021, 0.009, IVORY, n=22, steps=8)
    jaw_c = Vector((sx, sy, sz)) + ax_s * 0.006 - v_s * 0.015
    _oriented_dome(s, jaw_c, ax_s, 0.013, 0.010, 0.0065, IVORY, n=14, steps=5)
    # Recessed dark skull eye sockets, nasal cavity & 3 crisp jaw teeth notches
    for ex_o in (-0.0085, 0.0085):
        ep = Vector((sx, sy, sz)) + ax_s * 0.0105 + u_s * ex_o + v_s * 0.0045
        s.orb(tuple(ep), (0.0056, 0.0046, 0.0056), RUBBER, 12, 8)
    np_c = Vector((sx, sy, sz)) + ax_s * 0.0115 - v_s * 0.0045
    s.orb(tuple(np_c), (0.0030, 0.0035, 0.0042), RUBBER, 10, 6)
    for tx_o in (-0.006, 0.0, 0.006):
        tp = jaw_c + ax_s * 0.006 + u_s * tx_o - v_s * 0.004
        s.bar(tp - v_s * 0.004, tp + v_s * 0.004, 0.0014, RUBBER, n=6)

    # 6. ICONIC LEFT-CHEST (+X, viewer's right) 6-POINT CORAL-RED STARBURST INSIGNIA (exact match to 02.jpg!)
    bx, by, bz = 0.098, -0.165, 1.334
    ax_b = Vector((0.38, -0.92, 0.08)).normalized()
    u_b = Vector((0.0, 0.0, 1.0)).cross(ax_b).normalized()
    v_b = ax_b.cross(u_b).normalized()
    base_b = Vector((bx, by, bz)) + ax_b * 0.0065
    # 6 crisp tapered starburst rays in weathered coral-red enamel (STENCIL)
    for k in range(6):
        ang = k * (tau / 6.0) + pi / 6.0
        dir_r = u_b * cos(ang) + v_b * sin(ang)
        r_len = 0.033 if k % 2 == 0 else 0.026
        s.bar(base_b, base_b + dir_r * r_len, 0.0068, STENCIL, end=0.0014, n=8, hard=True)
    # Bright ivory/steel center starburst core stud
    s.orb(tuple(base_b + ax_b * 0.0035), (0.0115, 0.0075, 0.0115), STENCIL, 14, 8)
    s.orb(tuple(base_b + ax_b * 0.0080), (0.0060, 0.0045, 0.0060), IVORY, 12, 6)

    # 7. Three Crisp Faceted Overlapping Abdominal Armor Plates (tapering sharply into waist — 02.jpg!)
    ab_specs = [
        (1.168, 0.056, 0.146, 0.148, ARMOR),
        (1.106, 0.056, 0.130, 0.140, ARMOR),
        (1.044, 0.056, 0.114, 0.132, DARK_TI),
    ]
    for z0, h_ab, wx_ab, wy_ab, tile_ab in ab_specs:
        ab_rows = []
        v_ab = [(0.00, 0.10), (0.14, 0.92), (0.35, 1.00), (0.78, 0.96), (0.92, 0.78), (1.00, 0.12)]
        for v, bv in v_ab:
            row = []
            for u in np.linspace(-1.0, 1.0, 20):
                ang = -pi * 0.5 + u * 1.14
                ca, sa = cos(ang), sin(ang)
                bu = min(1.0, (1.0 - abs(u)) / 0.14)
                bevel = bv * bu
                # Crisp armored chevron point dipping at center front
                z_dip = -0.020 * (1.0 - abs(u))
                z = z0 + h_ab * v + z_dip
                rx = wx_ab + 0.011 * bevel
                ry = wy_ab + 0.013 * bevel
                row.append((rx * ca, ry * sa, z))
            ab_rows.append(row)
        s.rings(ab_rows, tile_ab, False, False)
        s.line(ab_rows[0], 0.0038, DARK_TI, n=6)
        s.line(ab_rows[-1], 0.0030, STEEL if tile_ab == ARMOR else DARK_TI, n=5)
        # Side dark-titanium rib flank plates wrapping cleanly around obliques
        for side in (-1, 1):
            s.block((side * (wx_ab + 0.012), -0.042, z0 + 0.5 * h_ab), (0.018, 0.056, 0.022), DARK_TI, 0.28)

    # 8. Layered Saddle-Leather Shoulder Harness Straps & Welded Hammered-Brass D-Rings
    for side in (-1, 1):
        harness = [
            (side * 0.158, -0.088, 1.028),
            (side * 0.168, -0.098, 1.158),
            (side * 0.162, -0.124, 1.296),
            (side * 0.146, -0.106, 1.384),
            (side * 0.142, 0.012, 1.428),
            (side * 0.126, 0.132, 1.380),
            (side * 0.120, 0.172, 1.140),
        ]
        _strap_ribbon(s, harness, 0.020, 0.0075, LEATHER, stitch_tile=IVORY)
        # Machined steel ladder-lock buckle on collarbone strap
        s.block((side * 0.156, -0.124, 1.348), (0.022, 0.009, 0.016), STEEL, 0.22)
        s.block((side * 0.156, -0.131, 1.348), (0.014, 0.004, 0.010), DARK_TI, 0.18)
        # Welded hammered-brass salvage D-ring on upper-chest harness
        _oriented_ring(s, (side * 0.162, -0.136, 1.278), (side * 0.35, -0.94, 0.0), 0.014, 0.0036, BRASS, n=16)
        # Lower side torso adjustment cinch strap linking front & back cuirass
        s.block((side * 0.160, -0.020, 1.145), (0.014, 0.044, 0.015), LEATHER, 0.22)
        s.block((side * 0.172, -0.020, 1.145), (0.005, 0.018, 0.016), BRASS, 0.20)

    # 9. Heavy Saddle-Leather Utility Belt + Machined Steel Quick-Release Buckle + Twin Double Pouches
    s.form([
        (0.940, 0.170, 0.136),
        (0.956, 0.176, 0.141),
        (1.004, 0.175, 0.140),
        (1.020, 0.168, 0.134),
    ], RUBBER, 36)
    s.form([
        (0.950, 0.180, 0.145),
        (0.998, 0.179, 0.144),
    ], LEATHER, 36)
    for h_st in (0.956, 0.992):
        s.hoop((0.0, 0.0, h_st), 0.162, 0.0018, IVORY, False, 34)

    # Crisp machined brushed-steel quick-release tactical buckle at center front (02.jpg!)
    s.block((0.0, -0.152, 0.974), (0.044, 0.014, 0.028), STEEL, 0.20)
    s.block((0.0, -0.164, 0.974), (0.028, 0.006, 0.018), DARK_TI, 0.16)
    for side in (-1, 1):
        s.block((side * 0.026, -0.162, 0.974), (0.008, 0.008, 0.024), STEEL, 0.18)
        s.block((side * 0.048, -0.154, 0.974), (0.008, 0.009, 0.028), LEATHER, 0.20)

    # Left & Right Twin Double-Flap Saddle-Leather Utility Belt Pouches (faithful to 02.jpg!)
    for side in (-1, 1):
        # Inner front hip double pouch (2 distinct compartments side-by-side)
        for j, (ox, oy, pw, pd) in enumerate((
            (side * 0.106, -0.142, 0.028, 0.032),
            (side * 0.162, -0.116, 0.028, 0.034),
        )):
            # Main rounded leather pouch body
            s.block((ox, oy, 0.968), (pw, pd, 0.056), LEATHER, 0.30)
            # Contoured overlapping flap lid
            s.block((ox + side * 0.003 * j, oy - 0.028 + 0.006 * j, 0.992), (pw + 0.003, 0.010, 0.028), LEATHER, 0.28)
            # Hammered-brass snap fastener stud & vertical strap
            s.block((ox + side * 0.003 * j, oy - 0.036 + 0.006 * j, 0.964), (0.009, 0.005, 0.024), DARK_TI, 0.22)
            s.orb((ox + side * 0.003 * j, oy - 0.040 + 0.006 * j, 0.974), (0.0058, 0.0040, 0.0058), BRASS, 10, 6)
        # Outer hip side pouch wrapping toward flank
        s.block((side * 0.194, -0.050, 0.964), (0.026, 0.038, 0.052), LEATHER, 0.32)
        s.block((side * 0.218, -0.050, 0.986), (0.008, 0.040, 0.024), LEATHER, 0.28)
        s.orb((side * 0.224, -0.050, 0.970), (0.004, 0.006, 0.006), BRASS, 10, 6)

    # 10. Diagonal Cross-Hip Leather Strap + Dangling Hull-Nameplate Trophy Fob & Key Ring (02.jpg!)
    cross_hip = []
    for u in np.linspace(0.0, 1.0, 26):
        # Slants from left hip (+X, z=0.962) across front pelvis to right upper thigh/hip (-X, z=0.872)
        ang = -pi * 0.10 - u * pi * 0.88
        z_s = 0.966 - 0.094 * (u ** 0.95)
        rx = 0.186
        ry = 0.150
        cross_hip.append((rx * cos(ang), ry * sin(ang), z_s))
    _strap_ribbon(s, cross_hip, 0.015, 0.0065, LEATHER, stitch_tile=IVORY)
    # Dangling brass key ring & salvaged hull-nameplate tag hanging on front-right hip (-X)!
    fx, fy, fz = -0.096, -0.146, 0.882
    _oriented_ring(s, (fx, fy, fz), (0.25, -0.97, 0.0), 0.013, 0.0032, STEEL, n=16)
    # Salvaged hammered-brass ship hull nameplate plaque hanging cleanly below the steel ring
    s.block((fx - 0.006, fy - 0.006, fz - 0.036), (0.014, 0.004, 0.026), BRASS, 0.22)
    s.block((fx - 0.006, fy - 0.010, fz - 0.036), (0.009, 0.002, 0.016), IVORY, 0.18)
    # Second tiny steel hull-key hanging alongside the nameplate
    s.bar((fx + 0.010, fy - 0.004, fz - 0.008), (fx + 0.016, fy - 0.005, fz - 0.052), 0.0038, STEEL, 0.0030, n=8)
    s.block((fx + 0.020, fy - 0.005, fz - 0.044), (0.006, 0.003, 0.009), STEEL, 0.15)

    # 11. Holstered Compact Hull-Cutter Plasma Torch on Rear-Right Belt (-X, +Y)
    tx, ty, tz = -0.168, 0.094, 0.946
    # Leather open-top tool holster sleeve
    s.block((tx, ty, tz - 0.020), (0.032, 0.030, 0.068), LEATHER, 0.30)
    s.block((tx - 0.018, ty, tz + 0.014), (0.016, 0.032, 0.012), STEEL, 0.20)
    # Plasma cutter handle & angled brass/steel cutting nozzle rising above holster
    s.bar((tx, ty, tz - 0.056), (tx - 0.018, ty + 0.016, tz + 0.062), 0.019, DARK_TI, 0.016, n=16)
    s.bar((tx - 0.018, ty + 0.016, tz + 0.062), (tx - 0.036, ty + 0.024, tz + 0.106), 0.014, BRASS, 0.008, n=16)
    s.hoop((tx - 0.014, ty + 0.014, tz + 0.044), 0.020, 0.004, STEEL, False, 14)
    s.orb((tx - 0.028, ty + 0.026, tz + 0.054), (0.0055, 0.0055, 0.0055), LAMP_GLOW, 10, 6)


def build_backpack(s):
    """Sleek chamfered industrial salvage rig backpack with twin pressurized cylinders,
    armored heat-shield louvers, hull-nameplate rack, and braided oxygen conduit."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # Chamfered main dark-titanium pack chassis (contoured & slim, NOT Refit3's flat gray slab!)
    s.block((0.0, 0.156, 1.242), (0.132, 0.054, 0.184), DARK_TI, 0.34)
    s.block((0.0, 0.194, 1.248), (0.104, 0.024, 0.154), ARMOR, 0.30)

    # Central vertical armored spine & 4 recessed cooling louver slats
    for h_l in (1.148, 1.198, 1.248, 1.298):
        s.block((0.0, 0.218, h_l), (0.074, 0.009, 0.016), DARK_TI, 0.24)
        s.block((0.0, 0.226, h_l), (0.062, 0.004, 0.008), RUBBER, 0.18)
        for sx in (-0.076, 0.076):
            s.orb((sx, 0.216, h_l), (0.0045, 0.0045, 0.0045), STEEL, 8, 5)

    # Top angled manifold cap & bolted brass hull-nameplate trophy bar
    s.block((0.0, 0.182, 1.414), (0.118, 0.044, 0.028), DARK_TI, 0.34)
    s.block((0.0, 0.222, 1.374), (0.068, 0.007, 0.018), BRASS, 0.22)
    s.block((0.0, 0.228, 1.374), (0.052, 0.003, 0.010), IVORY, 0.16)
    # Subtle cyan pressure gauge indicator on upper pack
    s.orb((-0.078, 0.220, 1.374), (0.011, 0.006, 0.011), STEEL, 14, 8)
    s.orb((-0.078, 0.225, 1.374), (0.0065, 0.003, 0.0065), LAMP_GLOW, 10, 6)

    # Twin Pressurized Salvage Oxygen/Fuel Cylinders flanking left & right edges of backpack!
    for side in (-1, 1):
        cx = side * 0.128
        cy = 0.186
        s.bar((cx, cy, 1.078), (cx, cy, 1.372), 0.036, ARMOR, n=22)
        s.orb((cx, cy, 1.372), (0.036, 0.036, 0.024), ARMOR, 20, 10)
        s.orb((cx, cy, 1.078), (0.036, 0.036, 0.022), DARK_TI, 20, 10)
        # Hammered-brass valve necks & pressure caps on top of each cylinder
        s.bar((cx, cy, 1.388), (cx, cy, 1.424), 0.016, BRASS, 0.013, n=16)
        s.hoop((cx, cy, 1.410), 0.019, 0.004, STEEL, False, 16)
        # Brushed-steel mounting clamp bands around cylinders
        for h_cl in (1.132, 1.242, 1.340):
            s.hoop((cx, cy, h_cl), 0.0385, 0.0055, STEEL if h_cl != 1.242 else BRASS, False, 20)

    # Lower pack stabilizer bar & red hazard stencil stripe
    s.block((0.0, 0.208, 1.092), (0.092, 0.014, 0.020), STENCIL, 0.22)
    s.block((0.0, 0.214, 1.092), (0.026, 0.004, 0.012), IVORY, 0.18)

    # Ribbed braided oxygen conduit routing cleanly from upper pack into rear neck collar
    hose = [
        (-0.088, 0.194, 1.404),
        (-0.082, 0.156, 1.452),
        (-0.046, 0.118, 1.472),
        (0.0, 0.098, 1.466),
    ]
    s.line(hose, 0.0135, RUBBER, n=12)
    for k in range(len(hose) - 1):
        mid = Vector(hose[k]).lerp(Vector(hose[k + 1]), 0.5)
        s.orb(tuple(mid), (0.016, 0.016, 0.016), STEEL, 10, 6)

    # Stationary armored turret mount base for the articulated left-shoulder Searchlight (`Lamp`)
    # Meets Lamp pivot (0.18, 0.08, 1.44) seamlessly so ZERO gap opens when Lamp swivels!
    s.block((0.148, 0.114, 1.402), (0.036, 0.036, 0.026), DARK_TI, 0.28)
    s.bar((0.154, 0.104, 1.410), (0.180, 0.080, 1.440), 0.022, DARK_TI, 0.018, n=18)
    s.hoop((0.180, 0.080, 1.440), 0.022, 0.0042, BRASS, False, 18)


def build_lamp(s):
    """Articulated left-shoulder brass & steel salvage searchlight (`Lamp`, pivot (0.18, 0.08, 1.44)).

    Animated by voyager_registry.gd to swivel smoothly with glance & focus!
    Matches SourceCrops/02.jpg: dual-joint servo arm + chunky beveled rectangular camera/lamp
    housing with a bold glowing circular cyan optical lens on its inner-front face!
    """
    s.group("Lamp", (0.18, 0.08, 1.44))

    # Swivel ball-joint turret collar right at pivot (0.18, 0.08, 1.44)
    s.orb((0.180, 0.080, 1.440), (0.023, 0.023, 0.023), STEEL, 18, 10)

    # Lower articulated servo strut -> elbow hinge knuckle -> upper pedestal riser
    p0 = (0.180, 0.080, 1.440)
    p1 = (0.228, 0.068, 1.498)
    p2 = (0.240, 0.048, 1.568)
    s.bar(p0, p1, 0.0135, DARK_TI, 0.0125, n=14)
    # Parallel hydraulic micro-piston rod for industrial realism
    s.bar((0.188, 0.096, 1.446), (0.236, 0.082, 1.498), 0.0055, BRASS, 0.0055, n=10)
    # Elbow hinge drum with steel bolt cap
    _oriented_cylinder(s, p1, (0.0, 1.0, 0.0), 0.020, 0.032, DARK_TI, n=18)
    _oriented_cylinder(s, p1, (0.0, 1.0, 0.0), 0.011, 0.038, STEEL, n=14)
    s.bar(p1, p2, 0.0145, STEEL, 0.0135, n=14)
    # Under-housing gimbal yoke
    s.block((0.244, 0.036, 1.574), (0.038, 0.030, 0.014), DARK_TI, 0.24)

    # Main Chamfered Industrial Searchlight / Scanner Housing (centered at (0.244, 0.014, 1.616))
    hx, hy, hz = 0.244, 0.014, 1.616
    s.block((hx, hy, hz), (0.066, 0.060, 0.044), ARMOR, 0.22)
    # Darker armored top hood & side protective roll-rails
    s.block((hx, hy - 0.006, hz + 0.040), (0.062, 0.062, 0.008), DARK_TI, 0.22)
    s.block((hx, hy - 0.054, hz), (0.060, 0.010, 0.038), DARK_TI, 0.20)
    # Rear heatsink battery pack cap
    s.block((hx, hy + 0.060, hz), (0.054, 0.010, 0.034), DARK_TI, 0.22)
    for j in range(-1, 2):
        s.block((hx, hy + 0.070, hz + j * 0.012), (0.040, 0.004, 0.004), STEEL, 0.15)
    # Brass corner housing bolts
    for sx in (-0.052, 0.052):
        for sz in (-0.030, 0.030):
            s.orb((hx + sx, hy - 0.061, hz + sz), (0.0042, 0.0032, 0.0042), BRASS, 8, 5)

    # ICONIC GLOWING CYAN CIRCULAR SEARCHLIGHT OPTIC on inner-front face (x = 0.212, full lens in close-up!)
    lx, ly, lz = 0.212, hy - 0.062, hz
    s.bar((lx, ly + 0.010, lz), (lx, ly - 0.012, lz), 0.031, DARK_TI, 0.029, n=26)
    s.hoop((lx, ly - 0.012, lz), 0.028, 0.0048, BRASS, True, 26)
    s.hoop((lx, ly - 0.015, lz), 0.024, 0.0026, STEEL, True, 24)
    # Recessed luminous cyan Fresnel optical lens (tile 4 emissive!)
    s.orb((lx, ly - 0.010, lz), (0.0235, 0.0085, 0.0235), LAMP_GLOW, 22, 12)

    # Right-front half: secondary dark optical rangefinder + horizontal steel cooling louvers
    s.bar((0.272, ly + 0.004, hz + 0.014), (0.272, ly - 0.007, hz + 0.014), 0.011, STEEL, n=16)
    s.orb((0.272, ly - 0.007, hz + 0.014), (0.008, 0.004, 0.008), GLASS, 14, 8)
    for j in range(4):
        s.block((0.272, ly - 0.004, hz - 0.024 + j * 0.008), (0.022, 0.004, 0.0028), STEEL, 0.14)
    # Outer side sensor drum & red stencil warning bar
    s.bar((hx + 0.062, hy + 0.006, hz), (hx + 0.076, hy + 0.006, hz), 0.018, DARK_TI, 0.015, n=16)
    s.bar((hx + 0.075, hy + 0.006, hz), (hx + 0.080, hy + 0.006, hz), 0.011, BRASS, n=14)
    s.block((hx + 0.067, hy - 0.024, hz + 0.016), (0.004, 0.016, 0.008), STENCIL, 0.15)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Double-sided, naturally pleated oil-weathered heavy canvas utility work-apron / hip panels
    (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913)).

    Tucks snugly beneath the leather utility belt with ZERO top gap, drapes downward under gravity
    with rich vertical canvas folds around the outer & rear hips (narrow tailored center rear slit),
    keeps the front belt buckle, diagonal strap, thigh pouches & kneepads 100% unobstructed, and
    clears the legs cleanly across every pose!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 28, 36
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Wraps cleanly from outer-front hip behind thigh pouch (-0.22 rad) around outer hip
                # across back thigh to tight tailored rear center split (+1.72 rad)!
                front_clear = 0.22 * (drop ** 0.95) * ((1.0 - u) ** 1.35)
                ang = -0.22 + front_clear + u * (1.94 - front_clear)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                # Rich heavy oil-weathered canvas gravity pleats
                pleat = (
                    0.012 * sin(7.0 * pi * u + 0.45 * drop)
                    + 0.006 * cos(13.0 * pi * u - 0.75 * drop)
                ) * (drop ** 1.25)

                # Snug at belt waist (drop=0), gentle vertical gravity drape (NO stiff cone wedge!)
                gravity_flare = 0.036 * (drop ** 0.85) * (1.0 - 0.35 * drop)
                r_x = 0.106 + gravity_flare + pleat
                r_y = 0.128 + (0.028 + 0.010 * is_back) * (drop ** 0.90) + pleat

                # Gently curved utility work-apron hem dipping gracefully at rear
                hem_curve = -0.088 * (u ** 1.05) + 0.010 * sin(6.0 * pi * u + side * 0.5)
                z_hem = 0.654 + hem_curve
                z_top = 0.962
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.072 + 0.014 * drop)
                cy = 0.006 + 0.008 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                o_row.append((px, py, z))
                i_row.append((cx + side * (r_x - 0.0062) * ca, cy + (r_y - 0.0062) * sa, z + 0.003 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS, inner_tile=RUBBER, edge_tile=LEATHER, edge_radius=0.0034)
        # Reinforced stitched leather front-outer hem trim + waxed stitching + brass corner grommet
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0038, LEATHER, n=6)
        s.line([(x, y - 0.0020, z) for x, y, z in front_edge[2:-2]], 0.0014, IVORY, n=5)
        gx, gy, gz = front_edge[2]
        s.orb((gx + side * 0.002, gy, gz + 0.008), (0.0052, 0.0052, 0.0052), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Creased dark-charcoal utility trousers, dual saddle-leather drop-leg thigh pouches & straps,
    hexagonal weathered steel kneepads, tall contoured steel shin greaves, and heavy armored boots."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH: Creased Utility Trousers + Drop-Leg Saddle-Leather Thigh Pouch & Dual Straps ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        rows = []
        for t in np.linspace(0.0, 1.0, 26):
            z = 0.456 + 0.474 * t
            rx = 0.070 + 0.030 * (t ** 0.76) + 0.007 * sin(pi * t)
            ry = 0.076 + 0.036 * (t ** 0.78) + 0.007 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                # Rugged work-trouser cloth creases gathering above knee
                crease = (
                    0.044 * sin(8.0 * pi * t + 1.8 * cos(a) + side * 0.7) * sin(pi * t)
                    + 0.024 * cos(4.0 * a - 6.0 * t) * (1.0 - t)
                )
                row.append((x + rx * cos(a) * (1.0 + crease), ry * sin(a) * (1.0 + crease), z))
            rows.append(row)
        s.rings(rows, SUIT, True, True)

        # Dual horizontal dark-brown saddle-leather thigh rig straps + steel buckles (exact match to 02.jpg!)
        for h_st, rx_st, ry_st in ((0.640, 0.092, 0.100), (0.742, 0.100, 0.110)):
            s.form([(h_st, rx_st, ry_st), (h_st + 0.024, rx_st + 0.002, ry_st + 0.002)], LEATHER, 28, x=x)
            s.block((x, -(ry_st + 0.002), h_st + 0.012), (0.020, 0.006, 0.016), STEEL, 0.20)
            s.block((x, -(ry_st + 0.006), h_st + 0.012), (0.010, 0.003, 0.010), DARK_TI, 0.16)

        # Heavy Saddle-Leather Drop-Leg Thigh Pouch strapped snugly to outer-front thigh (clears gauntlets!)
        px = x + side * 0.088
        py = -0.036
        pz = 0.712
        s.block((px, py, pz), (0.025, 0.044, 0.076), LEATHER, 0.32)
        # Contoured top pouch flap + brass snap fastener + stitched perimeter
        s.block((px + side * 0.022, py, pz + 0.032), (0.009, 0.046, 0.036), LEATHER, 0.28)
        s.block((px + side * 0.029, py, pz + 0.004), (0.004, 0.012, 0.030), DARK_TI, 0.20)
        s.orb((px + side * 0.033, py, pz + 0.010), (0.0040, 0.0062, 0.0062), BRASS, 10, 6)
        # Vertical leather hanger strap connecting pouch up toward hip belt
        s.line([(px - side * 0.008, py, pz + 0.074), (x + side * 0.088, py + 0.006, 0.892)], 0.010, LEATHER, n=8)

        # --- SHIN: Bloused Calf + Hexagonal Steel Kneepad + Tall Contoured Armored Shin Greave ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Bloused dark charcoal trouser calf tucked cleanly into tall shin greave
        calf_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.318 + 0.198 * t
            blouse = 0.015 * exp(-((t - 0.42) / 0.28) ** 2)
            rx = 0.068 + blouse + 0.005 * sin(pi * t)
            ry = 0.076 + blouse + 0.006 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                wrinkle = 0.045 * sin(6.0 * pi * t + 2.1 * cos(a)) * sin(pi * t)
                row.append((x + rx * cos(a) * (1.0 + wrinkle), ry * sin(a) * (1.0 + wrinkle), z))
            calf_rows.append(row)
        s.rings(calf_rows, SUIT, True, True)

        # Sculpted Beveled Hexagonal/Octagonal Weathered Steel Kneepad (02.jpg!)
        oct_pts = [
            (-0.48, 1.00), (0.48, 1.00), (0.98, 0.48), (0.98, -0.48),
            (0.48, -1.00), (-0.48, -1.00), (-0.98, -0.48), (-0.98, 0.48),
        ]
        # Dark padded backing cushion behind knee armor
        s.orb((x, -0.070, 0.470), (0.064, 0.036, 0.068), DARK_TI, 18, 10)
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.072), (1.06, -0.094), (0.86, -0.110), (0.50, -0.118)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.020 * (ux * ux), 0.470 + 0.062 * rad_s * uz)
                for ux, uz in oct_pts
            ])
        s.rings(kp_rows, ARMOR, False, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0038, DARK_TI, n=6)
        # 4 steel corner rivets + dual rear leather knee straps
        for ux, uz in ((-0.52, 0.60), (0.52, 0.60), (-0.52, -0.60), (0.52, -0.60)):
            s.orb((x + 0.050 * ux, -0.106 + 0.010 * ux * ux, 0.470 + 0.054 * uz), (0.0038, 0.0038, 0.0038), STEEL, 8, 5)
        for h_k in (0.436, 0.494):
            s.form([(h_k, 0.076, 0.084), (h_k + 0.016, 0.076, 0.084)], LEATHER, 24, x=x)

        # Dark armored boot shaft core beneath tall shin greave
        s.form([
            (0.058, 0.060, 0.068),
            (0.118, 0.064, 0.074),
            (0.185, 0.069, 0.080, 0.004),
            (0.265, 0.074, 0.086, 0.008),
            (0.345, 0.079, 0.090, 0.005),
            (0.376, 0.074, 0.084, 0.002),
        ], DARK_TI, 30, x=x)

        # Tall Contoured Weathered Steel Shin Greave with Central Ridge & Flared Upper Collar (02.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z_g = 0.118 + 0.258 * t
            # Flared shield top tapering cleanly toward ankle
            w_flare = 0.064 + 0.022 * (t ** 0.85) + 0.008 * exp(-((t - 0.88) / 0.16) ** 2)
            d_depth = 0.078 + 0.018 * (t ** 0.75)
            row = []
            for u in np.linspace(-1.0, 1.0, 18):
                ang = -pi * 0.5 + u * 1.32
                ca, sa = cos(ang), sin(ang)
                # Crisp armored vertical shin crest ridge along dead-center front (u = 0)
                crest = 0.012 * exp(-((u / 0.30) ** 2)) * sin(pi * (0.10 + 0.80 * t))
                # Subtle scalloped top edge dipping at center like 02.jpg's boot greaves!
                z_edge = z_g + (0.018 * (abs(u) ** 1.4) - 0.008) * (t ** 2.0)
                row.append((x + w_flare * ca, (d_depth + crest) * sa, z_edge))
            greave_rows.append(row)
        s.rings(greave_rows, ARMOR, True, False)
        s.line(greave_rows[0], 0.0040, DARK_TI, n=6)
        s.line(greave_rows[-1], 0.0042, STEEL, n=6)
        # Ankle rivets & dual rear leather shin-greave cinch straps with steel buckles
        for h_b, rx_b, ry_b in ((0.156, 0.072, 0.084), (0.298, 0.082, 0.094)):
            s.form([(h_b, rx_b, ry_b, 0.004), (h_b + 0.022, rx_b, ry_b, 0.004)], LEATHER, 26, x=x)
            s.block((x + side * rx_b, 0.002, h_b + 0.011), (0.009, 0.020, 0.016), STEEL, 0.22)
        for sx_r in (-0.046, 0.046):
            for sz_r in (0.148, 0.348):
                s.orb((x + sx_r, -0.072, sz_r), (0.0040, 0.0040, 0.0040), STEEL, 8, 5)

        # --- FOOT: Heavy Armored Salvage Work Boot with Steel Toe-Cap, Instep Strap & Lugged Sole ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.024, 0.076, 0.136, -0.054),
            (0.054, 0.078, 0.134, -0.056),
            (0.082, 0.072, 0.116, -0.042),
            (0.116, 0.064, 0.088, -0.014),
            (0.146, 0.061, 0.074, 0.0),
        ], DARK_TI, 28, x=x)
        # Reinforced gunmetal steel armored toe-cap
        s.orb((x, -0.144, 0.050), (0.072, 0.062, 0.038), ARMOR, 22, 12)
        # Wide dark-brown leather instep bridge strap + brushed steel clasp (02.jpg!)
        s.form([(0.064, 0.082, 0.046), (0.088, 0.080, 0.042)], LEATHER, 22, x=x, y=-0.088)
        s.block((x + side * 0.079, -0.088, 0.076), (0.008, 0.016, 0.014), STEEL, 0.20)
        # Thick cleated vulcanized rubber sole + heel lugs
        s.form([
            (0.001, 0.079, 0.142, -0.056),
            (0.016, 0.084, 0.146, -0.056),
            (0.030, 0.080, 0.140, -0.056),
        ], RUBBER, 28, x=x)
        s.line([(x + 0.080 * cos(a), -0.056 + 0.140 * sin(a), 0.029) for a in np.linspace(0.0, tau, 29)], 0.0024, STEEL, n=5)
        for j in range(7):
            s.block((x, -0.168 + j * 0.035, 0.008), (0.068, 0.011, 0.008), RUBBER, 0.15)


def build_arms(s):
    """Riveted contoured steel plate pauldrons (coral-red stencil stripe on +X), creased flight-suit
    sleeves, heavy armored forearm bracers, and articulated padded rescue gauntlets (Palm0/1 + Digits0/1)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM: Creased Flight-Suit Sleeve + Bicep Armor Cuff + Riveted Steel Pauldron ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 28):
            z = 1.036 + 0.388 * u
            base_r = (0.056 + 0.031 * u) * min(1.0, ((1.0 - u) ** 0.45) * 2.8) + 0.008
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = sin(10.0 * pi * u + 0.7 * cos(3.0 * a) + 1.5 * sin(a + u * 4.5)) ** 3
                r = base_r * (1.0 + 0.075 * fold * (1.0 - 0.65 * u) + 0.025 * sin(4.0 * a + 4.0 * u))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z + 0.007 * cos(a + 0.5) * sin(pi * u)))
            rows.append(row)
        s.rings(rows, SUIT, True, True)

        # Secondary lower bicep segmented dark-titanium armor cuff + leather cinch strap (02.jpg!)
        s.form([(1.186, 0.074, 0.080), (1.210, 0.075, 0.081)], LEATHER, 26, x=x)
        s.block((x + side * 0.076, -0.006, 1.198), (0.008, 0.018, 0.015), STEEL, 0.20)
        b_rows = []
        for t in np.linspace(0.0, 1.0, 10):
            row = []
            for a in np.linspace(0.0, tau, 32, endpoint=False):
                outward = max(0.0, side * cos(a))
                r = 0.092 * (1.0 - 0.06 * t) + 0.008 * outward
                z_b = 1.224 + 0.066 * t - 0.022 * outward * (1.0 - t)
                row.append((x + r * cos(a), 1.08 * r * sin(a), z_b))
            b_rows.append(row)
        s.rings(b_rows, DARK_TI, True, True)
        s.line(b_rows[0] + b_rows[0][:1], 0.0036, STEEL, n=6)

        # Contoured Riveted Gunmetal Steel Shoulder Pauldron (exact curved silhouette from 02.jpg!)
        p_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            row = []
            for a in np.linspace(0.0, tau, 38, endpoint=False):
                outward = max(0.0, side * cos(a))
                r = (0.114 - 0.010 * t + 0.012 * outward * (1.0 - 0.5 * t)) * (
                    1.0 - 0.90 * max(0.0, (t - 0.44) / 0.56) ** 1.80
                )
                z_p = 1.280 + 0.168 * t - 0.048 * outward * (1.0 - t)
                row.append((x + r * cos(a), 1.10 * r * sin(a), z_p))
            p_rows.append(row)
        s.rings(p_rows, ARMOR, True, True)
        # Beveled dark-titanium lower pauldron trim lip & machined steel rivets
        s.line(p_rows[0] + p_rows[0][:1], 0.0046, DARK_TI, n=7)
        for a_deg in (-55, 0, 55):
            ar = (a_deg * pi / 180.0) if side > 0 else (pi - a_deg * pi / 180.0)
            out_r = max(0.0, side * cos(ar))
            s.orb((x + 0.116 * cos(ar), 0.124 * sin(ar), 1.298 - 0.024 * out_r), (0.0048, 0.0048, 0.0048), STEEL, 10, 6)

        # Raised outer pauldron center spine ridge
        s.line([
            (x + side * 0.118, 0.0, 1.268),
            (x + side * 0.110, 0.0, 1.356),
            (x + side * 0.068, 0.0, 1.426),
        ], 0.0060, DARK_TI, 0.0042, n=8)

        if k == 1:
            # LEFT PAULDRON (+X, viewer's right): Weathered Coral-Red Salvage Stencil Markings (02.jpg!)
            st_rows = []
            for t in np.linspace(0.32, 0.56, 7):
                row = []
                for a in np.linspace(-0.78, 0.42, 14):
                    outward = max(0.0, cos(a))
                    r = (0.119 - 0.010 * t + 0.012 * outward * (1.0 - 0.5 * t)) * (
                        1.0 - 0.90 * max(0.0, (t - 0.44) / 0.56) ** 1.80
                    )
                    z_p = 1.280 + 0.168 * t - 0.048 * outward * (1.0 - t)
                    row.append((x + r * cos(a), 1.10 * r * sin(a), z_p))
                st_rows.append(row)
            s.rings(st_rows, STENCIL, True, False)
            # Crisp pale ivory tactical unit hash marks over the red stencil
            for dz_h in (-0.006, 0.006):
                s.bar((x + 0.104, -0.056, 1.348 + dz_h), (x + 0.116, -0.036, 1.344 + dz_h), 0.0028, IVORY, n=6)

        # --- FOREARM: Armored Gunmetal Vambrace Bracer + Dual Leather Straps + Red Left Bar ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Dark ribbed elbow joint guard
        s.orb((x, 0.0, 1.058), (0.060, 0.066, 0.062), RUBBER, 20, 12)
        s.form([
            (0.790, 0.040, 0.044),
            (0.848, 0.048, 0.052),
            (0.950, 0.060, 0.066),
            (1.046, 0.064, 0.070),
        ], SUIT, 26, x=x)

        # Contoured Armored Gunmetal Forearm Vambrace Shell
        v_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z_v = 0.812 + 0.208 * t
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                outer_ridge = max(0.0, side * cos(a)) ** 2.1
                r = 0.050 + 0.021 * t + 0.012 * outer_ridge * sin(pi * (0.15 + 0.7 * t))
                row.append((x + r * cos(a), 1.08 * r * sin(a), z_v))
            v_rows.append(row)
        s.rings(v_rows, ARMOR, True, True)
        s.line(v_rows[0] + v_rows[0][:1], 0.0038, DARK_TI, n=6)
        s.line(v_rows[-1] + v_rows[-1][:1], 0.0038, DARK_TI, n=6)

        # Twin saddle-leather forearm cinch straps + machined steel buckles
        for h_st, r_st in ((0.858, 0.058), (0.960, 0.068)):
            s.form([(h_st, r_st, r_st * 1.08), (h_st + 0.020, r_st, r_st * 1.08)], LEATHER, 26, x=x)
            s.block((x - side * r_st, -0.008, h_st + 0.010), (0.007, 0.016, 0.014), STEEL, 0.20)

        # Heavy outer-forearm armored guard plate (02.jpg!)
        s.block((x + side * 0.066, -0.004, 0.916), (0.014, 0.032, 0.084), DARK_TI, 0.26)
        if k == 1:
            # LEFT BRACER (+X, viewer's right): Vertical weathered coral-red status stencil bar (02.jpg!)
            s.block((x + 0.079, -0.006, 0.914), (0.004, 0.018, 0.064), STENCIL, 0.18)
            for dz_r in (-0.024, 0.0, 0.024):
                s.block((x + 0.083, -0.006, 0.914 + dz_r), (0.0025, 0.014, 0.004), IVORY, 0.15)
        else:
            # RIGHT BRACER (-X): Heavy riveted steel breaker ribs
            for dz_r in (-0.036, 0.0, 0.036):
                s.block((x - 0.079, -0.004, 0.916 + dz_r), (0.005, 0.024, 0.010), STEEL, 0.18)

        # --- ARTICULATED PADDED RESCUE GAUNTLETS (`Palm0/1` + `Digits0/1`) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Ergonomic dark rubber & armored leather rescue gauntlet palm
        s.form([
            (0.706, 0.043, 0.019),
            (0.722, 0.054, 0.024),
            (0.748, 0.050, 0.028, -0.003),
            (0.772, 0.043, 0.030, -0.004),
            (0.794, 0.034, 0.028),
            (0.812, 0.032, 0.024),
        ], RUBBER, 30, x=x)
        # Heavy segmented gunmetal steel dorsal hand armor + knuckle guard plate
        s.block((x + side * 0.004, 0.020, 0.754), (0.038, 0.010, 0.030), ARMOR, 0.28)
        s.block((x + side * 0.004, 0.026, 0.726), (0.044, 0.009, 0.013), DARK_TI, 0.24)
        # Crisp opposing padded rescue thumb with armored thumb knuckle guard
        s.orb((x - side * 0.028, -0.012, 0.758), (0.023, 0.022, 0.036), RUBBER, 18, 12, -0.32 * side)
        s.line([
            (x - side * 0.030, -0.009, 0.770),
            (x - side * 0.055, -0.021, 0.750),
            (x - side * 0.068, -0.034, 0.724),
            (x - side * 0.063, -0.046, 0.704),
        ], 0.018, RUBBER, 0.0115, 12)
        s.orb((x - side * 0.054, -0.016, 0.750), (0.013, 0.012, 0.015), ARMOR, 14, 8)
        s.orb((x - side * 0.063, -0.046, 0.704), (0.011, 0.011, 0.011), DARK_TI, 14, 8)
        # Segmented steel knuckle plates across metacarpals
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            s.line([(x + dx * 0.65, 0.020, 0.782), (x + dx * 0.94, 0.026, 0.750), (x + dx, 0.022, 0.725)], 0.0036, STEEL, 0.0050, 8)
            s.orb((x + dx, 0.018, 0.725), (0.0125, 0.0125, 0.014), ARMOR, 14, 8)

        # Articulated Padded Fingers (`Digits0` / `Digits1`, pivot (x, 0, 0.722))
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.025
            short = ((j - 1) ** 2) * 0.0045
            if j == 0:
                path = [
                    (x + dx, 0.0, 0.726),
                    (x + dx * 1.08, -0.003, 0.683),
                    (x + dx * 1.13, -0.016, 0.653),
                    (x + dx * 1.11, -0.036, 0.638),
                ]
            else:
                path = [
                    (x + dx, 0.0, 0.727),
                    (x + dx * 1.10, -0.006, 0.686 + short),
                    (x + dx * 1.12, -0.026, 0.660 + short),
                    (x + dx * 1.07, -0.050, 0.654 + short),
                ]
            s.line(path, 0.0138, RUBBER, 0.0102, 12)
            # Segmented steel-knuckle finger armor caps on proximal & middle phalanges
            for joint in path[1:3]:
                s.orb(joint, (0.0125, 0.0135, 0.0135), ARMOR, 14, 8)
            s.line(path[-2:], 0.0112, DARK_TI, 0.0102, 12)
            s.orb(path[-1], (0.0102, 0.0102, 0.0102), RUBBER, 16, 10)


def build_head(s):
    """Sleek multi-part dark-titanium salvage helmet & fitted welding respirator mask (`Head`).

    Pivot (0, 0, 1.483). Anatomically realistic head scale (NO bobblehead!), sculpted sagittal
    crown ridge, recessed brow overhang, machined ear-cup comms housings, contoured reflective
    cyan-tinted optical welding goggles, vertical louvered rebreather snout, dual angled
    brass-ringed cheek filter canisters, and ribbed oxygen intake tubes!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.638

    # 1. Dark Sealed Under-Mask Balaclava & Lower Jaw Seal (zero gaps from any angle!)
    s.orb((0.0, 0.006, z - 0.004), (0.114, 0.124, 0.144), RUBBER, 34, 20)
    s.form([
        (z - 0.168, 0.078, 0.082, -0.016),
        (z - 0.130, 0.088, 0.088, -0.032),
        (z - 0.080, 0.104, 0.098, -0.036),
        (z + 0.010, 0.110, 0.108, -0.026),
    ], RUBBER, 32)

    # 2. Sleek Armored Gunmetal Helmet Dome Shell (matches 02.jpg's rounded-tactical profile!)
    dome_rows = []
    for t in np.linspace(0.0, 1.0, 32):
        # t = 0 lower occiput/temple rim, t = 1 crown apex
        phi = -0.34 * pi + t * 0.84 * pi  # -61 deg up to +90 deg
        cp, sp = cos(phi), sin(phi)
        r_lat = max(0.006, cp)
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Subtle brow overhang lip curving cleanly down over the goggle bridge (02.jpg!)
            brow_dip = -0.024 * (front ** 2.2) * exp(-((t - 0.34) / 0.20) ** 2)
            brow_out = 0.010 * (front ** 1.8) * exp(-((t - 0.34) / 0.22) ** 2)
            # Subtle cheek-guard flare wrapping cleanly forward beneath ear cups
            cheek_cut = -0.016 * front * max(0.0, 0.28 - t) / 0.28
            rx = (0.124 + 0.006 * (1.0 - t)) * r_lat + cheek_cut
            ry = (0.134 + brow_out) * r_lat
            hz = z + 0.010 + 0.148 * sp + brow_dip
            row.append((rx * ca, 0.006 + ry * sa, hz))
        dome_rows.append(row)
    s.rings(dome_rows, ARMOR, True, True)

    # 3. Sculpted Raised Central Sagittal Crown Armor Ridge & Side Panel Seam Grooves (iconic 02.jpg detail!)
    ridge_rows = []
    for t in np.linspace(0.0, 1.0, 26):
        # Sweeps from front forehead brow (-1.08 rad) over crown (0) down occiput (+1.78 rad)
        ang = -1.04 + t * 2.86
        row = []
        for u in np.linspace(-1.0, 1.0, 11):
            # Wider sculpted flat-topped armored crest band across forehead & crown
            hw = 0.044 - 0.010 * abs(t - 0.35)
            x_r = u * hw
            loft = 0.0095 * (1.0 - 0.72 * (u ** 4))
            y_r = 0.006 + (0.137 + loft) * sin(ang)
            z_r = z + 0.010 + (0.151 + loft) * cos(ang)
            # Conform laterally onto sphere curvature
            y_r -= 0.014 * (u * u) * sin(ang)
            z_r -= 0.012 * (u * u) * cos(ang)
            row.append((x_r, y_r, z_r))
        ridge_rows.append(row)
    s.rings(ridge_rows, ARMOR, True, False)
    # Crisp dark recessed armor seam lines framing the central sagittal brow-to-occiput band!
    for edge_i in (0, -1):
        s.line([r[edge_i] for r in ridge_rows], 0.0038, DARK_TI, n=6)
    # Armored brow visor rim framing top of the goggles with subtle veteran salvage scowl
    brow_rim = [
        (0.114 * sin(u), -0.120 + 0.056 * (u * u), z + 0.060 - 0.018 * (u * u) - 0.008 * exp(-(u / 0.35) ** 2))
        for u in np.linspace(-1.0, 1.0, 25)
    ]
    s.line(brow_rim, 0.0072, DARK_TI, n=8)
    # Tiny brow steel bolts
    for sx in (-0.068, 0.068):
        s.orb((sx, -0.104, z + 0.076), (0.0042, 0.0042, 0.0042), STEEL, 8, 5)

    # 4. Sculpted Cheek/Temple Armor Plates & Machined Circular Ear-Cup Comms Housings
    for side in (-1, 1):
        # Cheek/temple forward armor flare framing outer edge of goggles & cheek canisters
        s.line([
            (side * 0.114, -0.048, z + 0.054),
            (side * 0.118, -0.088, z + 0.008),
            (side * 0.106, -0.094, z - 0.056),
            (side * 0.092, -0.046, z - 0.108),
        ], 0.014, DARK_TI, 0.011, n=10)
        # Machined circular ear-cup comms housing
        s.bar((side * 0.108, 0.006, z - 0.004), (side * 0.138, 0.006, z - 0.004), 0.044, DARK_TI, 0.038, n=26)
        s.bar((side * 0.136, 0.006, z - 0.004), (side * 0.146, 0.006, z - 0.004), 0.030, STEEL, 0.026, n=24)
        s.bar((side * 0.145, 0.006, z - 0.004), (side * 0.151, 0.006, z - 0.004), 0.014, BRASS, 0.012, n=16)
        _oriented_ring(s, (side * 0.136, 0.006, z - 0.004), (side, 0.0, 0.0), 0.036, 0.0038, ARMOR, n=24)

    # 5. CONTOURED TWIN ROUND REFLECTIVE CYAN-TINTED WELDING GOGGLES (sleek & menacing like 02.jpg!)
    # Sculpted dark armored goggle mask faceframe tying both lenses into the helmet brow
    s.form([
        (z - 0.036, 0.088, 0.052, -0.096),
        (z + 0.014, 0.106, 0.058, -0.102),
        (z + 0.056, 0.096, 0.046, -0.096),
    ], DARK_TI, 30)
    # Sculpted armored bridge plate between the two goggle cups
    s.block((0.0, -0.144, z + 0.018), (0.018, 0.016, 0.024), ARMOR, 0.24)
    s.block((0.0, -0.156, z + 0.018), (0.010, 0.006, 0.014), STEEL, 0.18)

    for side in (-1, 1):
        # Slightly canted outward along cheek curve (~13 deg) for sleek focused salvage silhouette
        g_center = Vector((side * 0.049, -0.123, z + 0.014))
        g_axis = Vector((side * 0.23, -0.97, 0.02)).normalized()
        # Stepped dark-titanium outer goggle barrel
        _oriented_cylinder(s, g_center, g_axis, 0.044, 0.048, DARK_TI, n=32, end_radius=0.042)
        # Beveled brushed-steel front clamping bezel + thin hammered-brass accent lip
        _oriented_ring(s, g_center + g_axis * 0.023, g_axis, 0.0405, 0.0052, STEEL, n=32)
        _oriented_ring(s, g_center + g_axis * 0.027, g_axis, 0.0365, 0.0024, BRASS, n=28)
        # Deeply recessed dark optical cavity backing
        _oriented_cylinder(s, g_center + g_axis * 0.016, g_axis, 0.036, 0.008, RUBBER, n=28)
        # Smooth curved GLOSSY DARK CYAN-TINTED REFLECTIVE WELDING LENS (tile 9 = GLASS!)
        _oriented_dome(s, g_center + g_axis * 0.019, g_axis, 0.0355, 0.0345, 0.0155, GLASS, n=30, steps=12)

    # 6. CENTRAL VERTICAL LOUVERED REBREATHER SNOUT (exact shape from 02.jpg!)
    # Sculpted dark-titanium face-mask jaw shell + chin armor guard wrapping down into neck collar
    s.form([
        (z - 0.154, 0.046, 0.044, -0.088),
        (z - 0.118, 0.078, 0.058, -0.098),
        (z - 0.072, 0.094, 0.062, -0.094),
        (z - 0.034, 0.076, 0.048, -0.104),
    ], DARK_TI, 28)
    s.block((0.0, -0.132, z - 0.144), (0.034, 0.018, 0.014), ARMOR, 0.30)
    # Tapered armored central rebreather snout housing
    s.form([
        (z - 0.136, 0.025, 0.024, -0.138),
        (z - 0.104, 0.040, 0.034, -0.146),
        (z - 0.064, 0.039, 0.034, -0.142),
        (z - 0.024, 0.024, 0.026, -0.136),
    ], ARMOR, 24)
    # Recessed circular/oval dark grille cavity + crisp machined-steel horizontal & vertical filter louvers
    s.orb((0.0, -0.172, z - 0.086), (0.027, 0.010, 0.032), RUBBER, 20, 12)
    s.hoop((0.0, -0.176, z - 0.086), 0.026, 0.0036, STEEL, True, 24)
    for j in range(-2, 3):
        hw_l = 0.022 - 0.0020 * (j * j)
        s.block((0.0, -0.180, z - 0.086 + j * 0.0085), (hw_l, 0.0028, 0.0024), STEEL, 0.15)
    # Central vertical steel rebreather divider bar + nose-bridge bolt
    s.bar((0.0, -0.181, z - 0.110), (0.0, -0.181, z - 0.062), 0.0028, DARK_TI, n=8)
    s.orb((0.0, -0.168, z - 0.044), (0.0050, 0.0040, 0.0050), BRASS, 10, 6)

    # 7. DUAL ANGLED CHEEK RESPIRATOR FILTER CANISTERS + RIBBED OXYGEN INTAKE HOSES (02.jpg!)
    for side in (-1, 1):
        c_base = Vector((side * 0.056, -0.098, z - 0.088))
        c_axis = Vector((side * 0.56, -0.82, -0.10)).normalized()
        u_c = c_axis.orthogonal().normalized()
        v_c = c_axis.cross(u_c).normalized()

        # Stepped dark-titanium canister barrel + hammered-brass knurled lock-ring + steel front cap
        s.bar(c_base, c_base + c_axis * 0.052, 0.035, DARK_TI, 0.034, n=26)
        s.bar(c_base + c_axis * 0.038, c_base + c_axis * 0.050, 0.0375, BRASS, 0.0375, n=26)
        s.bar(c_base + c_axis * 0.050, c_base + c_axis * 0.064, 0.0345, ARMOR, 0.032, n=26)
        # Recessed dark filter intake face + crisp machined-steel concentric bezel & louver slats
        s.bar(c_base + c_axis * 0.062, c_base + c_axis * 0.067, 0.026, RUBBER, n=24)
        _oriented_ring(s, c_base + c_axis * 0.066, c_axis, 0.029, 0.0038, STEEL, n=24)
        for j in range(-2, 3):
            half_slat = 0.021 - 0.0020 * (j * j)
            ctr = c_base + c_axis * 0.068 + Vector((0.0, 0.0, j * 0.0072))
            slat_dir = Vector((0.82, side * 0.56, 0.0)).normalized()
            s.bar(ctr - slat_dir * half_slat, ctr + slat_dir * half_slat, 0.0022, STEEL, n=6, hard=True)

        # Ribbed vulcanized-rubber oxygen intake tube sweeping cleanly from cheek canister back to ear/jaw seal!
        tube_pts = [
            (side * 0.072, -0.106, z - 0.098),
            (side * 0.106, -0.078, z - 0.106),
            (side * 0.118, -0.032, z - 0.094),
            (side * 0.114, 0.012, z - 0.062),
        ]
        s.line(tube_pts, 0.0115, RUBBER, 0.0105, n=12)
        for j in range(1, len(tube_pts) - 1):
            t_dir = (Vector(tube_pts[j + 1]) - Vector(tube_pts[j - 1])).normalized()
            _oriented_ring(s, tube_pts[j], t_dir, 0.013, 0.0026, DARK_TI, n=14)


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Flap0 & Flap1 (ZERO knee/leg clipping!)."""
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    x = rest[:, 0]
    y = rest[:, 1]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)

    side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
    ripple = np.sin(y * 15.0 + t * 5.0) * 0.007 * pin

    # Flow: flares gently outward and trails cleanly rearward during stride so knees/thighs NEVER clip!
    dx = side * (0.044 * pin) + ripple * 0.45
    dy = 0.058 * pin + ripple
    dz = 0.020 * pin * t
    flow_delta = np.column_stack((dx, dy, dz))

    # Sway: subtle heavy-canvas inertial turn lag
    sx = 0.056 * pin * (0.80 + 0.20 * np.cos(t * 3.8))
    sy = 0.018 * pin * np.sin(x * 12.0 + t * 4.0)
    sz = 0.010 * pin * np.abs(np.sin(t * pi))
    sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis")
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.slider_min = -1.0
    k_flow.slider_max = 1.5
    k_flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.slider_min = -1.5
    k_sway.slider_max = 1.5
    k_sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())
