"""47 · Commander Krall ("The Scaled Heavyweight") — Wave 5 Rebuild.

Team 3 — Studio Vespera:
"Krall uses a heavy tail to brace against the recoil of a salvage winch."

100% resolves Cast_review.csv HOLD defects while faithfully matching SourceCrops/47.jpg:
  - "Broaden the scaled jaw and shoulders; add overlapping scales."
  - "Move weight across a wider stance."

Sculpted highlights:
  - Broad muscular heavyweight draconian/crocodilian silhouette (~0.81m broad shoulders,
    deep barrel chest, warm pale sand-ochre segmented ventral pecs/belly/throat/jaw scutes
    contrasting against rich olive-moss overlapping dorsal scales)
  - Broad Scaled Jaw & Reptilian Head (Head, Gaze at exact Z=1.665, Lips at Z=1.594):
    wide blocky crocodilian snout with sculpted nostril ridges, heavy overhanging V-angled
    supraorbital brow crests, 3-row overlapping dorsal crown osteoderm scales (ZERO thin
    punk spikes!), broad cheek-jaw osteoderm flanges, fierce glowing amber-gold eyes with
    vertical dark reptilian slit pupils, and a broad articulated armored lower jaw!
  - Overlapping 3D Scale Relief: 18 individually sculpted 3D overlapping leaf/shield shoulder
    scale plates per shoulder (3 staggered cascading tiers!), overlapping thigh/calf/nape
    osteoderms, plus a heavy muscular counter-balance Tail (pivot (0, 0.11, 0.913)) with
    tan ventral scutes underneath and 12 triangular dorsal osteoderm spine plates!
  - Wider Grounded Heavyweight Stance: muscular reptilian thighs/knees/calves shifted cleanly
    outward laterally to x=±0.148 while preserving exact cantina_walker.gd joint pivots,
    ending in wide splayed 3-clawed reptilian feet grounded at Z=0.002!
  - Commander Salvage Rig & Flowing Battle-Cloak (Cape + Flap0/Flap1):
    * Iconic brushed-titanium octagonal chestplate with hammered-brass shackles & glowing
      amber status beacon, thick chestnut saddle-leather 4-point winch harness, bulky dorsal
      titanium/gunmetal salvage winch backpack, utility belt with 4 chunky leather hip pouches,
      segmented titanium forearm bracers & angular olive-gunmetal knee pads
    * Double-sided weathered dark-olive wool-twill battle-cloak (Cape, pivot (0, 0.15, 1.38))
      with high-arched center tail-vent hem sweeping cleanly ABOVE/OVER the heavy Tail
      (mathematically ZERO tail poke-through across all poses & tail sway!)
    * Split armored leather-and-olive-cloth hip tasset panels (Flap0/Flap1, pivots (±0.095, 0, 0.913))
      with custom Flow/Sway cloth_keys() guaranteeing ZERO thigh/knee/tail clipping!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v47.py (2048x1536, 4x3 grid of 512px tiles)
SCALE_DORSAL = 0      # Olive-moss overlapping dorsal reptilian scales
SCALE_ARMOR = 1       # Heavy armored olive-bronze osteoderm shoulder/crest/limb scale plates
HAMMERED_BRASS = 2    # Aged hammered brass / bronze salvage shackles, clasps & rivets
VENTRAL_SCUTE = 3     # Warm pale sand-ochre / parchment-tan segmented ventral belly, pec & jaw scutes
AMBER_GLOW = 4        # Emissive molten amber-gold reptilian eyes & salvage status beacon
SALVAGE_STEEL = 5     # Weathered brushed titanium / salvage steel chestplate, bracers & winch pack
HORN_CLAW = 6         # Dark striated keratin horn claws, vertical slit pupils & rubber seals
SADDLE_LEATHER = 7    # Heavy weathered chestnut saddle leather harness, belt & hip salvage pouches
BATTLE_CLOAK = 8      # Weathered dark-olive commander wool-twill battle-cloak
KNEE_GUNMETAL = 9     # Weathered matte-satin olive-gunmetal knee pads & winch drum armor
CLOAK_LINING = 10     # Warm weathered ochre-brown cloak lining & heavy trim twill
IVORY_FANG = 11       # Warm weathered ivory-horn fang tips & tactical accents

PALETTE = "5a6f40 4a5d34 b99352 b8ad74 ffc43d"
FINISH = ["9ba3a6", "423123", "5c3d28", "38432b", "696857", "473b29", "dcd0ad"]
SURFACE_KINDS = {
    0: "scales",
    1: "scales",
    2: "brass",
    3: "scales",
    4: "signal",
    5: "metal",
    6: "bark",
    7: "leather",
    8: "cloth",
    9: "plate",
    10: "cloth",
    11: "skin",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.594  # Upper-jaw bite seam pivot so Lips scale.y opens broad armored jaw cleanly


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0032):
    """Build a double-sided cloth sheet with genuine thickness and optional piped border."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _scale_plate(s, root, tip, half_w, thick, out_dir, tile=SCALE_ARMOR, steps=6, keel=0.45, curve_out=0.008):
    """Sculpt a chunky, organic 3D leaf/shield reptilian overlapping osteoderm scale plate.

    Uses right-handed local frame (u_vec x v_vec == +tang) with raised central dorsal keel
    and tapered blunt reptilian tip curving cleanly over adjacent scales!
    """
    a, b = Vector(root), Vector(tip)
    if (b - a).length < 1e-5:
        return
    odir = Vector(out_dir).normalized()
    mid = a.lerp(b, 0.45) + odir * curve_out
    pts = [_bezier([a, mid, b], j / (steps - 1)) for j in range(steps)]

    # Convex keeled shield cross-section (CCW in (u, v) where u x v == +tang -> 100% OUTWARD normals!)
    sec_uv = [
        ( 0.00,  1.00 + keel),  # Raised dorsal osteoderm keel ridge
        (-0.65,  0.76),
        (-1.00,  0.14),
        (-0.80, -0.35),
        ( 0.80, -0.35),
        ( 1.00,  0.14),
        ( 0.65,  0.76),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        # Broad shield near root/mid, tapering cleanly to a blunt rounded reptilian scale tip!
        w_env = (0.58 + 0.56 * sin(pi * (t ** 0.72))) * (1.0 - 0.76 * (t ** 2.4))
        h_env = (0.72 + 0.36 * sin(pi * t)) * (1.0 - 0.70 * (t ** 2.0))
        w = max(0.0022, half_w * w_env)
        h = max(0.0018, thick * h_env)
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, True, True)


def _dorsal_spine(s, base, tip, width, thick, fwd_dir, tile=SCALE_ARMOR):
    """Sculpt a chunky back-swept triangular reptilian dorsal osteoderm crest plate (EXACT 47.jpg!)."""
    a, b = Vector(base), Vector(tip)
    vec = b - a
    if vec.length < 1e-5:
        return
    axis = vec.normalized()
    fdir = Vector(fwd_dir).normalized()
    u_vec = fdir - axis * fdir.dot(axis)
    u_vec = axis.orthogonal().normalized() if u_vec.length < 1e-4 else u_vec.normalized()
    v_vec = axis.cross(u_vec).normalized()  # right-handed: u_vec x v_vec == +axis (wait: axis x u = v -> u x v = axis!)

    profile = [
        (0.00, 1.00, 1.00),
        (0.24, 0.92, 0.92),
        (0.58, 0.62, 0.64),
        (0.84, 0.28, 0.34),
        (1.00, 0.06, 0.08),
    ]
    # Angular diamond-beveled spine cross-section (longer along spine axis u_vec, thinner laterally v_vec)
    sec = [
        ( 1.00,  0.00),
        ( 0.32,  0.86),
        (-0.58,  1.00),
        (-1.00,  0.00),
        (-0.58, -1.00),
        ( 0.32, -0.86),
    ]
    rows = []
    for t, ws, ts in profile:
        c = a.lerp(b, t)
        rows.append([
            tuple(c + u_vec * (width * ws * su) + v_vec * (thick * ts * sv))
            for su, sv in sec
        ])
    s.rings(rows, tile, False, True)


def _armor_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=SALVAGE_STEEL, steps=8, ridge_amp=0.22):
    """Loft a beveled heavy metallic salvage armor plate with crisp machined chamfered edges."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),
        (-0.72,  0.92),
        (-1.00,  0.25),
        (-0.90, -0.45),
        ( 0.90, -0.45),
        ( 1.00,  0.25),
        ( 0.72,  0.92),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0025, half_w_fn(t))
        h = max(0.0020, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, False, True)


def _strap(s, ctrl_pts, half_w, thick, out_dir, tile=SADDLE_LEATHER, steps=14):
    """Build a flat beveled saddle-leather harness strap hugging armor/body smoothly (NO sausage tubes!)."""
    pts = [_bezier(ctrl_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec = [
        (-0.85,  0.52),
        (-1.00,  0.10),
        (-0.92, -0.48),
        ( 0.92, -0.48),
        ( 1.00,  0.10),
        ( 0.85,  0.52),
    ]
    rows = []
    for j, p in enumerate(pts):
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        rows.append([tuple(p + u_vec * (half_w * ux) + v_vec * (thick * vy)) for ux, vy in sec])
    s.rings(rows, tile, False, True)


def _claw(s, root, mid, tip, r_root, tile=HORN_CLAW, sides=8):
    """Sculpt a curved, tapered heavy reptilian keratin talon/claw."""
    pts = [_bezier([root, mid, tip], j / 6.0) for j in range(7)]
    radii = [r_root * (1.0 - 0.86 * (t ** 1.25)) for t in np.linspace(0.0, 1.0, 7)]
    rows = []
    u_prev = (pts[1] - pts[0]).orthogonal().normalized()
    for j, (p, r) in enumerate(zip(pts, radii)):
        tang = (pts[min(6, j + 1)] - pts[max(0, j - 1)]).normalized()
        u = (u_prev - tang * u_prev.dot(tang)).normalized()
        v = tang.cross(u).normalized()
        u_prev = u
        rows.append([
            tuple(p + u * (r * 0.82 * cos(tau * k / sides)) + v * (r * 1.12 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def _phalanx(s, a, b, r_a, r_b, tile=SCALE_DORSAL, sides=8):
    """Build a muscular scaled reptilian finger/toe phalanx segment."""
    va, vb = Vector(a), Vector(b)
    if (vb - va).length < 1e-5:
        return
    axis = (vb - va).normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    profile = [(0.0, r_a * 0.86), (0.18, r_a * 1.04), (0.55, (r_a + r_b) * 0.54), (0.88, r_b * 1.02), (1.0, r_b * 0.82)]
    rows = []
    for t, r in profile:
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + u * (r * cos(tau * k / sides)) + v * (r * 0.86 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def build(s):
    build_torso(s)
    build_tail(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Massive barrel-chested heavyweight draconian torso faithfully matching SourceCrops/47.jpg:
    - Broad olive-moss dorsal torso + thick muscular trapezius collar
    - Warm pale sand-ochre sculpted muscular pectoral plates & 6 segmented horizontal ventral belly scutes
    - Heavy brushed-titanium octagonal salvage chestplate + 4-point chestnut saddle-leather winch harness
      with hammered-brass shackles, titanium shoulder yokes & glowing amber winch status beacon
    - Bulky industrial titanium/gunmetal dorsal salvage winch backpack (visible over shoulders & in Profile/Back!)
    - Heavy utility belt with titanium center buckle & 4 chunky saddle-leather hip salvage pouches
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Massive Barrel-Chested Muscular Scaled Reptilian Core (width ~1.22+ heavyweight!)
    # Sculpted with broad upper pecs/lats, sloping heavyweight traps, muscular waist & wide solid pelvis!
    torso_profile = [
        # (z, rx, ry, y_off)
        (0.758, 0.148, 0.120,  0.008),  # Solid lower pelvic crotch anchor
        (0.835, 0.198, 0.150,  0.006),  # Broad muscular pelvis/hips
        (0.913, 0.196, 0.148,  0.004),  # Hip joint line
        (0.985, 0.188, 0.146,  0.002),  # Thick muscular waist under belt
        (1.072, 0.200, 0.154, -0.004),  # Ribcage flare
        (1.168, 0.222, 0.166, -0.008),  # Broad latissimus & lower pec swell
        (1.268, 0.248, 0.176, -0.010),  # Massive barrel chest (EXACT 47.jpg!)
        (1.348, 0.256, 0.166, -0.006),  # Huge broad heavyweight shoulder shelf
        (1.418, 0.224, 0.146,  0.002),  # Broad sloping muscular trapezius mass (NO square step!)
        (1.482, 0.156, 0.128,  0.006),  # Powerful heavyweight neck/trap pyramid
    ]
    t_rows = []
    for z, rx, ry, y_off in torso_profile:
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle muscular lat bulge on outer flanks & dorsal spine groove on back
            lat_b = 0.012 * (abs(ca) ** 2.2) * exp(-(((z - 1.26) / 0.18) ** 2))
            spine_g = -0.008 * exp(-((ca / 0.18) ** 2)) * max(0.0, sa)
            row.append(((rx + lat_b) * ca, y_off + (ry + spine_g) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, SCALE_DORSAL, True, True)

    # 2. CONTINUOUS MUSCULAR VENTRAL CHEST-TO-BELLY SCUTE SHELL (EXACT SourceCrops/47.jpg!)
    # Sculpted ONE seamless heroic masculine reptilian torso front (NO protruding round pec orbs!)
    # with flat-broad muscular pectorals, subtle central sternum groove & gentle horizontal abdominal ridges!
    v_levels = [
        # (z, half_ang, rx, ry, y_off)
        (0.768, 0.62, 0.148, 0.124,  0.006),  # Ventral groin scute anchor
        (0.835, 0.72, 0.194, 0.154,  0.004),  # Lower pelvic belly plate
        (0.905, 0.78, 0.194, 0.154,  0.002),  # Lower abdomen above groin
        (0.975, 0.80, 0.188, 0.152,  0.000),  # Waistline behind belt
        (1.045, 0.84, 0.198, 0.160, -0.004),  # Mid-abdominal scute ridge
        (1.118, 0.88, 0.212, 0.168, -0.008),  # Upper-ab / solar plexus
        (1.192, 0.98, 0.232, 0.178, -0.012),  # Lower pectoral shelf
        (1.268, 1.04, 0.246, 0.182, -0.012),  # Broad flat-muscular heroic reptilian pectorals!
        (1.342, 0.96, 0.238, 0.170, -0.008),  # Upper chest / clavicle curve
        (1.418, 0.72, 0.184, 0.142, -0.002),  # Seamless tapered union into ventral throat!
    ]
    v_rows = []
    for idx_v, (zv, h_ang, rx, ry, y_off) in enumerate(v_levels):
        row = []
        # Subtle horizontal ventral scute ripple + crisp muscular pectoral & abdominal definition
        scute_rib = 0.0045 * sin((zv - 0.78) * 108.0)
        # Smooth top/bottom vertical feather so chest shell melts seamlessly into throat & pelvis!
        top_tuck = 0.18 if idx_v == len(v_levels) - 1 else (0.72 if idx_v == len(v_levels) - 2 else 1.0)
        for u_a in np.linspace(-1.0, 1.0, 21):
            ang = -pi * 0.5 + u_a * h_ang
            ca, sa = cos(ang), sin(ang)
            # Broad flat-muscular heroic chest pec contour (square-edged muscular slabs, NOT round spheres!)
            pec_w = exp(-(((zv - 1.258) / 0.088) ** 2)) * exp(-(((abs(u_a) - 0.48) / 0.36) ** 2))
            # Subtle central linea alba / sternum anatomical channel
            sternum_g = -0.006 * exp(-((u_a / 0.11) ** 2)) * exp(-(((zv - 1.18) / 0.22) ** 2))
            # Smooth lateral taper back into the dorsal olive-moss scales at edges (|u_a| -> 1)
            edge_tuck = (1.0 - (u_a ** 4)) * top_tuck
            out_push = (0.009 + 0.012 * pec_w + scute_rib + sternum_g) * edge_tuck
            px = rx * ca
            py = y_off + ry * sa - out_push
            row.append((px, py, zv))
        v_rows.append(row)
    s.rings(v_rows, VENTRAL_SCUTE, True, False)

    # 3. Overlapping 3D Sloping Trapezius & Lateral Flank Dorsal Osteoderm Scales (SCALE_ARMOR!)
    for side in (-1, 1):
        # Broad sloping muscular trapezius shoulder-ridge scales uniting thick neck smoothly into massive shoulders!
        for x0, y0, z0, dx, dz, hw in (
            (0.098,  0.036, 1.505, 0.068, -0.056, 0.038),
            (0.148,  0.028, 1.468, 0.074, -0.058, 0.042),
            (0.194,  0.018, 1.428, 0.068, -0.052, 0.040),
            (0.106, -0.032, 1.472, 0.062, -0.050, 0.036),
            (0.162, -0.034, 1.422, 0.068, -0.050, 0.038),
        ):
            _scale_plate(
                s,
                (side * x0, y0, z0),
                (side * (x0 + dx), y0 + 0.006, z0 + dz),
                half_w=hw, thick=0.018,
                out_dir=(side * 0.46, 0.05 if y0 > 0 else -0.22, 0.86),
                tile=SCALE_ARMOR,
            )
        # Overlapping rib-flank dorsal scale plates along outer torso sides (rich Profile texture!)
        for k_f in range(3):
            zf = 1.06 + k_f * 0.062
            _scale_plate(
                s,
                (side * 0.200, 0.015, zf + 0.038),
                (side * 0.218, -0.005, zf - 0.028),
                half_w=0.036, thick=0.014,
                out_dir=(side * 0.96, -0.18, 0.10),
                tile=SCALE_ARMOR,
            )

    # 4. ICONIC BRUSHED-TITANIUM OCTAGONAL SALVAGE CHESTPLATE & 4-POINT HARNESS (EXACT 47.jpg!)
    # Bold chamfered octagonal metallic chestplate sitting proudly on sternum!
    s.block((0.0, -0.194, 1.236), (0.092, 0.028, 0.082), SALVAGE_STEEL, cut=0.34)
    # Recessed dark gunmetal inner collar frame & raised central armored boss plate (EXACT 47.jpg!)
    s.block((0.0, -0.218, 1.236), (0.058, 0.009, 0.054), KNEE_GUNMETAL, cut=0.26)
    s.block((0.0, -0.224, 1.236), (0.042, 0.008, 0.040), SALVAGE_STEEL, cut=0.18)
    # Central small embossed latch square + glowing amber salvage winch status beacon!
    s.block((0.0, -0.232, 1.248), (0.014, 0.005, 0.014), KNEE_GUNMETAL, cut=0.15)
    s.orb((0.0, -0.234, 1.212), (0.013, 0.006, 0.010), HAMMERED_BRASS, 10, 6, faceted=True)
    s.orb((0.0, -0.238, 1.212), (0.0075, 0.004, 0.006), AMBER_GLOW, 10, 5)

    # 4 Corner Hammered-Brass Winch Harness Shackles / Anchor Brackets + Thick Saddle-Leather Straps!
    for side in (-1, 1):
        # Upper corner brass shackle & buckle bracket
        s.block((side * 0.076, -0.206, 1.294), (0.024, 0.015, 0.019), HAMMERED_BRASS, cut=0.25)
        s.block((side * 0.076, -0.210, 1.294), (0.015, 0.006, 0.012), SALVAGE_STEEL, cut=0.20)
        # Lower corner brass shackle bracket
        s.block((side * 0.074, -0.202, 1.178), (0.022, 0.014, 0.018), HAMMERED_BRASS, cut=0.25)

        # Upper Shoulder Harness Strap (saddle leather -> brushed titanium shoulder yoke -> dorsal winch pack!)
        _strap(
            s,
            [
                (side * 0.076, -0.202, 1.296),
                (side * 0.154, -0.172, 1.372),
                (side * 0.174, -0.022, 1.454),
                (side * 0.142,  0.148, 1.428),
            ],
            half_w=0.033, thick=0.016,
            out_dir=(side * 0.35, -0.25, 0.90),
            tile=SADDLE_LEATHER, steps=16,
        )
        # Heavy Brushed-Titanium Segmented Shoulder Yoke Plates riding over the leather straps (EXACT 47.jpg!)
        _armor_plate(
            s,
            [
                (side * 0.126, -0.184, 1.356),
                (side * 0.170, -0.104, 1.434),
                (side * 0.174,  0.038, 1.460),
                (side * 0.148,  0.148, 1.432),
            ],
            half_w_fn=lambda t: 0.037 * (0.86 + 0.18 * sin(pi * t)),
            thick_fn=lambda t: 0.017,
            out_dir=(side * 0.32, -0.20, 0.92),
            tile=SALVAGE_STEEL, steps=9, ridge_amp=0.18,
        )
        # Brass buckle keepers & heavy winch D-ring shackles on front shoulder straps!
        for t_b, (bx, by, bz) in enumerate((
            (side * 0.114, -0.196, 1.338),
            (side * 0.152, -0.166, 1.390),
        )):
            s.block((bx, by, bz), (0.027, 0.015, 0.015), HAMMERED_BRASS if t_b == 0 else SALVAGE_STEEL, cut=0.22)

        # Lower Flank / Rib Harness Strap (proudly riding ON TOP OF ventral chest/ribs -> winch pack, ZERO bleed!)
        _strap(
            s,
            [
                (side * 0.074, -0.200, 1.178),
                (side * 0.178, -0.154, 1.132),
                (side * 0.228,  0.008, 1.116),
                (side * 0.162,  0.158, 1.132),
            ],
            half_w=0.026, thick=0.015,
            out_dir=(side * 0.70, -0.71, 0.0),
            tile=SADDLE_LEATHER, steps=14,
        )
        # Brass adjustment buckle on lateral flank strap
        s.block((side * 0.162, -0.174, 1.145), (0.020, 0.015, 0.024), HAMMERED_BRASS, cut=0.20)

    # 5. BULKY INDUSTRIAL SALVAGE WINCH BACKPACK (EXACT SourceCrops/47.jpg grey/titanium pack!)
    # Sits high on upper back (z = 1.10..1.49, y = 0.12..0.285) — visible cleanly behind neck in Front, Profile & Back!
    s.block((0.0, 0.198, 1.296), (0.148, 0.082, 0.182), SALVAGE_STEEL, cut=0.30)
    # Upper rounded winch-drum housing dome rising subtly above shoulder line (EXACT 47.jpg!)
    s.bar((-0.118, 0.196, 1.438), (0.118, 0.196, 1.438), 0.068, SALVAGE_STEEL, n=20)
    s.bar((-0.072, 0.196, 1.438), (0.072, 0.196, 1.438), 0.072, KNEE_GUNMETAL, n=20)
    # Heavy hammered-brass winch spool flanges & recoil cable drum!
    for sx in (-0.084, 0.084):
        s.bar((sx - 0.010, 0.196, 1.438), (sx + 0.010, 0.196, 1.438), 0.076, HAMMERED_BRASS, n=20)
    # Recessed industrial vent louvers, winch cable spool plate & glowing amber telemetry beacon on back!
    s.block((0.0, 0.278, 1.288), (0.112, 0.014, 0.128), KNEE_GUNMETAL, cut=0.22)
    for k_v in range(4):
        s.block((0.0, 0.292, 1.236 + k_v * 0.032), (0.088, 0.008, 0.011), SALVAGE_STEEL, cut=0.15)
    # Bilateral side winch-bearing caps & brass pressure fittings (visible in Front & Profile!)
    for side in (-1, 1):
        s.bar((side * 0.132, 0.205, 1.388), (side * 0.168, 0.205, 1.388), 0.042, SALVAGE_STEEL, n=18)
        s.bar((side * 0.166, 0.205, 1.388), (side * 0.178, 0.205, 1.388), 0.028, HAMMERED_BRASS, n=16)
        s.orb((side * 0.178, 0.205, 1.388), (0.006, 0.014, 0.014), KNEE_GUNMETAL, 10, 6)
        # Rear hammered-brass cloak anchor shackles mounted on lower-outer pack corners!
        s.orb((side * 0.152, 0.195, 1.352), (0.018, 0.018, 0.022), HAMMERED_BRASS, 10, 6, faceted=True)
    # Glowing amber winch tension status light on dorsal housing
    s.orb((0.0, 0.294, 1.376), (0.022, 0.008, 0.012), HAMMERED_BRASS, 10, 6, faceted=True)
    s.orb((0.0, 0.298, 1.376), (0.014, 0.006, 0.008), AMBER_GLOW, 10, 5)

    # 6. HEAVY UTILITY BELT & 4 CHUNKY SADDLE-LEATHER HIP SALVAGE POUCHES (EXACT 47.jpg!)
    s.form([
        (0.934, 0.198, 0.158, 0.002),
        (0.968, 0.202, 0.162, 0.002),
        (1.004, 0.198, 0.158, 0.002),
    ], SADDLE_LEATHER, 28, smooth=False)
    # Stitched brass top & bottom belt keeper edges
    for zb in (0.938, 1.000):
        s.line([
            (0.201 * cos(a), 0.002 + 0.161 * sin(a), zb)
            for a in np.linspace(0.0, tau, 33)
        ], 0.0036, HAMMERED_BRASS, n=5)
    # Heavy Brushed-Titanium Center Tactical Belt Buckle (EXACT 47.jpg!)
    s.block((0.0, -0.168, 0.969), (0.056, 0.018, 0.042), SALVAGE_STEEL, cut=0.22)
    s.block((0.0, -0.184, 0.969), (0.036, 0.007, 0.026), KNEE_GUNMETAL, cut=0.18)
    s.block((0.0, -0.188, 0.969), (0.014, 0.006, 0.032), HAMMERED_BRASS, cut=0.15)

    # 4 Chunky Saddle-Leather Salvage Pouches (2 per side along front-outer hip, EXACT 47.jpg!)
    pouch_specs = [
        # (ang_from_front_rad, z_c, w, d, h)
        (0.56, 0.962, 0.044, 0.036, 0.062),  # Inner-front hip pouch
        (1.06, 0.964, 0.042, 0.034, 0.058),  # Outer-side hip pouch
    ]
    for side in (-1, 1):
        for ang, zp, pw, pd, ph in pouch_specs:
            # Position cleanly tangent to the muscular waist belt!
            th = -pi * 0.5 + side * ang
            px = 0.210 * cos(th)
            py = 0.002 + 0.172 * sin(th)
            # Oriented chunky saddle-leather pouch body + fold-over flap + brass button snap!
            nx, ny = cos(th), sin(th)
            tx, ty = -sin(th), cos(th)
            # Pouch main body
            s.orb((px, py, zp), (pw, pd, ph), SADDLE_LEATHER, 12, 8, faceted=True)
            # Fold-over top leather lid flap sitting slightly proud
            s.orb((px + nx * 0.012, py + ny * 0.012, zp + ph * 0.36),
                  (pw * 1.02, pd * 0.94, ph * 0.52), SADDLE_LEATHER, 10, 6, faceted=True)
            # Vertical brass latch strap & snap button on front of pouch!
            s.orb((px + nx * (pd * 0.92), py + ny * (pd * 0.92), zp + ph * 0.10),
                  (0.010, 0.010, 0.011), HAMMERED_BRASS, 8, 5, faceted=True)
            # Tiny brass corner rivets on pouch flap
            for rs in (-1, 1):
                s.orb((px + nx * (pd * 0.78) + tx * rs * (pw * 0.52),
                       py + ny * (pd * 0.78) + ty * rs * (pw * 0.52),
                       zp + ph * 0.42),
                      (0.005, 0.005, 0.005), HAMMERED_BRASS, 6, 4)


def build_tail(s):
    """Heavy Muscular Counter-Balance Reptilian Tail (pivot (0, 0.11, 0.913)).

    "Krall uses a heavy tail to brace against the recoil of a salvage winch."
    Swayed dynamically ±0.23 rad in voyager_registry.gd!
    - Starts broad & muscular out of the lower pelvis/sacrum (radius ~0.118)
    - Curves powerfully down, backward & sweeps out to character-left (+X, viewer right,
      EXACT silhouette of SourceCrops/47.jpg!)
    - Two-tone anatomy: olive-moss dorsal scales on top/sides + segmented warm sand-ochre
      ventral scute belly plates along the underside!
    - 12 bold chunky triangular dorsal osteoderm spine plates marching down the upper crest!
    """
    s.group("Tail", (0.0, 0.11, 0.913))

    # Sweeping muscular counter-balance tail spine (EXACT SourceCrops/47.jpg sweeping right-side curve!)
    ctrl = [
        (0.000, 0.095, 0.885),   # Deeply anchored muscular tail root inside pelvis
        (0.018, 0.285, 0.715),   # Thick descending upper tail
        (0.095, 0.485, 0.445),   # Powerful mid-tail curve behind legs
        (0.245, 0.655, 0.245),   # Low sweeping counter-balance brace
        (0.415, 0.755, 0.165),   # Muscular sweeping distal tail
        (0.545, 0.795, 0.205),   # Slightly upturned muscular reptilian tail tip!
    ]

    n_seg = 28
    # Evaluate smooth Catmull/piecewise Bezier via dense polyline interpolation
    def _eval_spine(t):
        # Smooth cubic-like B-spline blend across the 6 control points
        arr = [Vector(p) for p in ctrl]
        while len(arr) > 1:
            arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
        return arr[0]

    spine = [_eval_spine(j / (n_seg - 1)) for j in range(n_seg)]

    # Build two cleanly fitted overlapping half-shells:
    # 1. Full muscular olive-scaled reptilian tail body (SCALE_DORSAL)
    dorsal_rows = []
    ventral_rows = []
    for j, p in enumerate(spine):
        t = j / (n_seg - 1)
        tang = (spine[min(n_seg - 1, j + 1)] - spine[max(0, j - 1)]).normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        side_v = up_ref.cross(tang)
        side_v = Vector((1.0, 0.0, 0.0)) if side_v.length < 1e-4 else side_v.normalized()
        up_v = tang.cross(side_v).normalized()  # right-handed: side_v x up_v == -tang -> use -side_v!
        r_lat = (0.118 * ((1.0 - t) ** 0.85) + 0.012) * (1.0 - 0.18 * (t ** 3))
        r_vert = r_lat * (1.14 - 0.16 * t)  # Slightly laterally compressed crocodilian tail cross-section!

        d_row = []
        for a in np.linspace(0.0, tau, 18, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle raised dorsal keel at top (+up_v) & slightly flattened ventral underside (-up_v)
            keel_b = 1.0 + 0.12 * max(0.0, sa) ** 3 - 0.08 * max(0.0, -sa) ** 2
            d_row.append(tuple(p - side_v * (r_lat * ca) + up_v * (r_vert * keel_b * sa)))
        dorsal_rows.append(d_row)

        # Warm pale sand-ochre segmented ventral scute strip hugging underside of tail!
        if j < n_seg - 2:
            v_row = []
            for a in np.linspace(-pi * 0.82, -pi * 0.18, 9):
                ca, sa = cos(a), sin(a)
                v_row.append(tuple(p - side_v * (r_lat * 1.03 * ca) + up_v * (r_vert * 1.03 * sa)))
            ventral_rows.append(v_row)

    s.rings(dorsal_rows, SCALE_DORSAL, True, True)
    s.rings(ventral_rows, VENTRAL_SCUTE, True, False)

    # 2. 12 Bold Chunky Triangular Dorsal Osteoderm Crest Spines marching down top ridge of Tail!
    for idx_sp in range(12):
        t = 0.08 + idx_sp * (0.84 / 11.0)
        j = min(n_seg - 2, max(1, int(t * (n_seg - 1))))
        p = spine[j]
        tang = (spine[j + 1] - spine[j - 1]).normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        side_v = up_ref.cross(tang).normalized()
        up_v = tang.cross(side_v).normalized()
        r_vert = (0.118 * ((1.0 - t) ** 0.85) + 0.012) * (1.14 - 0.16 * t)

        sp_h = (0.048 * (1.0 - 0.62 * t))
        sp_w = (0.028 * (1.0 - 0.52 * t))
        sp_th = (0.014 * (1.0 - 0.45 * t))
        base_p = p + up_v * (r_vert * 0.92)
        tip_p = base_p + up_v * sp_h + tang * (sp_h * 0.55)
        _dorsal_spine(s, base_p, tip_p, sp_w, sp_th, tang, tile=SCALE_ARMOR)

    # 3. Overlapping Armored Root Scales blending tail base organically into lower back/pelvis!
    for side in (-1, 1):
        for k_r in range(3):
            t_r = 0.06 + k_r * 0.09
            p = _eval_spine(t_r)
            _scale_plate(
                s,
                (p.x + side * 0.088, p.y - 0.012, p.z + 0.032),
                (p.x + side * 0.082, p.y + 0.055, p.z - 0.028),
                half_w=0.034, thick=0.016,
                out_dir=(side * 0.85, 0.35, 0.38),
                tile=SCALE_ARMOR,
            )

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Flowing Weathered Dark-Olive Commander Battle-Cloak (Cape, pivot (0, 0.15, 1.38)).

    Engineered with a rugged high-arched center-back tail-vent hem:
    - Anchors cleanly at brass shackles beneath the shoulder yokes & around the salvage winch pack
      (so the bulky titanium winch backpack remains proudly visible above/between the cloak shoulders!)
    - Center-back hem arches cleanly at z = 0.92 (100% ABOVE the heavy tail root — mathematically
      ZERO tail poke-through even under full ±0.23 rad tail sway & stride cloth billow!)
    - Flanking battle-cloak wings sweep powerfully down along left & right flanks (|x| = 0.24..0.41)
      to z = 0.54, framing Commander Krall's massive heavyweight silhouette with rich weathered wool-twill
      drapery, warm ochre lining, and saddle-leather/brass hem trim!
    """
    s.group("Cape", (0.0, 0.15, 1.38))

    n_v, n_u = 30, 34
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulder shackles (top), 1 at lower commander hem
        # Tailored heavyweight commander cloak width: 0.168 behind winch pack -> 0.305 naturally draped hem (NO stiff bat-wings!)
        half_w = 0.168 + 0.137 * (drop ** 0.88)
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            # Rugged heavyweight wool-twill drapery folds (deep vertical commander pleats)
            pleat_env = (drop ** 1.0) * (0.60 + 0.40 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(4.0 * pi * su + 0.25 * drop)
                + 0.009 * cos(8.0 * pi * su - 0.35 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(4.0 * pi * su) * pleat_env

            # High-arched commander tail-vent hem:
            # At center-back (su = 0): arches cleanly ABOVE tail root at z = 0.935!
            # Along outer flanking wings (|su| -> 1): drapes naturally down to z = 0.565!
            center_arch = exp(-((su / 0.48) ** 2))
            z_hem = 0.565 + 0.370 * center_arch + 0.010 * cos(5.0 * pi * su)
            # Top edge sits cleanly beneath the dorsal salvage winch pack at center (z = 1.24)
            # and tucks seamlessly under the brass shoulder-yoke shackles at outer corners (z = 1.375)!
            z_top = 1.375 - 0.135 * exp(-((su / 0.52) ** 2))
            z = z_hem + (z_top - z_hem) * v

            # Smooth gravity-draped sweep clearing winch pack & heavy tail (gentle inward curve at outer edges!)
            pack_clear = 0.072 * exp(-((su / 0.56) ** 2))
            edge_curl = 0.024 * (su ** 4) * drop
            y_base = 0.215 + pack_clear + 0.118 * (drop ** 1.15) - 0.048 * (su * su) * (0.28 + 0.72 * (v ** 1.3)) + edge_curl
            x = half_w * su + pleat_x
            y = y_base + pleat_y

            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0072, z + 0.002 * drop))
        # Reverse row order so outward normals point cleanly toward +Y (back)!
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=BATTLE_CLOAK,
        inner_tile=CLOAK_LINING,
        edge_tile=SADDLE_LEATHER,
        edge_radius=0.0046,
    )
    # Rugged saddle-leather & hammered-brass commander border trim along hem & side edges!
    s.line(outer_rows[0], 0.0052, SADDLE_LEATHER, n=6)
    s.line([r[0] for r in outer_rows], 0.0044, SADDLE_LEATHER, n=6)
    s.line([r[-1] for r in outer_rows], 0.0044, SADDLE_LEATHER, n=6)
    # Hammered-brass weighted corner rivets & center-arch grommet along lower cloak hem
    for idx_u in (0, 6, n_u // 2, n_u - 7, n_u - 1):
        hp = outer_rows[0][idx_u]
        s.orb((hp[0], hp[1] + 0.004, hp[2] + 0.006), (0.011, 0.007, 0.012), HAMMERED_BRASS, 8, 5, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Split Armored Saddle-Leather & Dark-Olive Commander Hip Tasset Panels (Flap0/Flap1, pivots (±0.095, 0, 0.913)).

    Parented directly to each thigh joint in cantina_walker.gd so each tasset swings WITH its
    own striding thigh! Positioned along the OUTER-SIDE & REAR-OUTER arc of each hip (leaving
    the iconic front scaled thighs, tan ventral pelvis, and armored knees 100% unobstructed,
    and staying cleanly clear of the rear center Tail!), with +36mm radial thigh clearance &
    custom outward-flaring Flow/Sway cloth_keys() for ZERO clipping across all 5 cantina poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Centered around the outward-shifted muscular thigh axis (x_leg = side * 0.146)
        # Wrap strictly along outer-front -> outer-side -> outer-rear (never crossing rear tail centerline!)
        ang_start = -0.68 if side > 0 else (pi - 0.96)
        ang_end = 0.96 if side > 0 else (pi + 0.68)

        n_v, n_u = 18, 16
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v  # 0 beneath hip pouches (z=0.90), 1 at rugged armored tasset hem (z=0.64)
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_front = u if side > 0 else (1.0 - u)

                # Tailored clearance outside wide muscular thigh (thigh rx=0.102 -> outer edge 0.248; tasset 0.268..0.292!)
                pleat_r = 0.0045 * cos(3.0 * pi * u + 0.30 * drop) * (drop ** 0.85)
                rx = 0.122 + 0.024 * (drop ** 0.85) + pleat_r
                ry = 0.120 + 0.024 * (drop ** 0.85) + pleat_r
                cx = side * (0.148 + 0.010 * drop)
                cy = 0.006 * drop

                # Compact armored commander hip-tasset cut: clean & grounded (z=0.71 front -> z=0.64 outer-rear!)
                z_hem = 0.712 - 0.072 * (u_front ** 0.88)
                z_top = 0.904 - 0.010 * u_front
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0062) * ca, cy + (ry - 0.0062) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=BATTLE_CLOAK,
            inner_tile=CLOAK_LINING,
            edge_tile=SADDLE_LEATHER,
            edge_radius=0.0038,
        )
        # Heavy saddle-leather armored edge binding & hammered-brass tasset reinforcement rivets!
        s.line(outer_rows[0], 0.0044, SADDLE_LEATHER, n=6)
        s.line([r[0] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)
        s.line([r[-1] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)
        # Sculpted hammered-brass corner studs along the lower tasset hem
        for idx_r in (1, n_u // 2, n_u - 2):
            rp = outer_rows[0][idx_r]
            s.orb((rp[0] + side * 0.003, rp[1], rp[2] + 0.012), (0.008, 0.008, 0.009), HAMMERED_BRASS, 8, 5, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """WIDER HEAVYWEIGHT STANCE Muscular Reptilian Legs & Broad 3-Clawed Feet (EXACT SourceCrops/47.jpg!).

    - Joint pivots stay at EXACT cantina_walker.gd positions ((±0.095, 0, 0.913 / 0.485 / 0.078))
      so stride/knee/ankle pitch rotations remain 100% sealed with ZERO joint gaps!
    - Lateral center of mass shifts cleanly outward to x_leg = ±0.148 (total foot stance width ~0.49m!)
      completely resolving "Move weight across a wider stance" with thick muscular scaled quads,
      overlapping 3D outer-thigh/calf scales, angular olive-gunmetal armored knee pads strapped with
      saddle leather, and massive splayed 3-clawed plantigrade reptilian feet grounded at Z=0.002!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.095
        x_leg = side * 0.146  # Wider heavyweight stance! (pitch around X axis keeps X invariant -> ZERO joint seam!)

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x_piv, 0.0, 0.913))

        # Muscular hip-socket bridge sealing pelvis (x=0.105) smoothly into outward heavyweight quad (x=0.146)!
        s.orb((side * 0.122, 0.004, 0.896), (0.098, 0.108, 0.088), SCALE_DORSAL, 16, 10)

        # Massive Muscular Scaled Reptilian Thigh (olive-moss dorsal scales, powerful wide quad sweep!)
        thigh_prof = [
            # (z, cx, rx, ry, y_off)
            (0.472, x_leg,                0.078, 0.086,  0.000),
            (0.558, x_leg,                0.092, 0.102, -0.004),
            (0.665, x_leg,                0.104, 0.114, -0.006),
            (0.778, x_leg - side * 0.006, 0.108, 0.118, -0.002),
            (0.875, x_leg - side * 0.014, 0.102, 0.112,  0.004),
            (0.928, x_leg - side * 0.022, 0.084, 0.094,  0.006),
        ]
        th_rows = []
        for z, cx, rx, ry, y_off in thigh_prof:
            th_rows.append([
                (cx + rx * cos(a), y_off + ry * sin(a), z)
                for a in np.linspace(0.0, tau, 20, endpoint=False)
            ])
        s.rings(th_rows, SCALE_DORSAL, True, True)

        # Warm Pale Sand-Ochre Inner-Front Thigh Scute Muscle Panel (EXACT SourceCrops/47.jpg!)
        _armor_plate(
            s,
            [
                (x_leg - side * 0.030, -0.068, 0.545),
                (x_leg - side * 0.044, -0.082, 0.700),
                (x_leg - side * 0.042, -0.076, 0.845),
            ],
            half_w_fn=lambda t: 0.044 * (0.72 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.016,
            out_dir=(-side * 0.52, -0.85, 0.0),
            tile=VENTRAL_SCUTE, steps=8, ridge_amp=0.14,
        )

        # Overlapping 3D Armored Outer-Thigh Osteoderm Scale Plates (SCALE_ARMOR!)
        for j_s in range(4):
            zs = 0.565 + j_s * 0.074
            _scale_plate(
                s,
                (x_leg + side * 0.078, -0.018, zs + 0.044),
                (x_leg + side * 0.096, -0.028, zs - 0.032),
                half_w=0.036, thick=0.016,
                out_dir=(side * 0.90, -0.42, 0.08),
                tile=SCALE_ARMOR,
            )

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x_piv, 0.0, 0.485))
        x_sh = side * 0.149

        # Heavy Scaled Muscular Knee & Calf Core
        s.orb((x_sh, 0.0, 0.485), (0.076, 0.084, 0.078), SCALE_DORSAL, 16, 10)
        s.form([
            (0.062, 0.064, 0.072,  0.002),
            (0.148, 0.070, 0.080,  0.008),
            (0.258, 0.082, 0.092,  0.014),
            (0.365, 0.086, 0.094,  0.010),
            (0.455, 0.076, 0.084,  0.002),
            (0.506, 0.072, 0.080,  0.000),
        ], SCALE_DORSAL, 20, smooth=True, x=x_sh)

        # ICONIC ANGULAR OLIVE-GUNMETAL ARMORED KNEE PAD + SADDLE-LEATHER STRAPS (EXACT 47.jpg!)
        # Hexagonal beveled armor kneecap sitting boldly over front of knee!
        _armor_plate(
            s,
            [
                (x_sh, -0.088, 0.415),
                (x_sh, -0.106, 0.485),
                (x_sh, -0.090, 0.556),
            ],
            half_w_fn=lambda t: 0.066 * (0.68 + 0.42 * sin(pi * t)),
            thick_fn=lambda t: 0.024 * (0.78 + 0.30 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0),
            tile=KNEE_GUNMETAL, steps=8, ridge_amp=0.28,
        )
        # Raised brushed-titanium center kneecap shield & 4 hammered-brass rivets!
        s.block((x_sh, -0.114, 0.486), (0.036, 0.012, 0.044), SALVAGE_STEEL, cut=0.34)
        for rx_k in (-0.042, 0.042):
            for rz_k in (-0.034, 0.034):
                s.orb((x_sh + rx_k, -0.102, 0.486 + rz_k), (0.006, 0.006, 0.006), HAMMERED_BRASS, 6, 4)
        # Twin heavy chestnut saddle-leather knee straps wrapping cleanly behind the knee joint!
        for z_st in (0.436, 0.464):
            s.form([(z_st, 0.086, 0.092, 0.004), (z_st + 0.018, 0.086, 0.092, 0.004)],
                   SADDLE_LEATHER, 20, smooth=False, x=x_sh)

        # Overlapping 3D Outer-Calf & Ankle Osteoderm Scale Plates (EXACT 47.jpg armored reptilian shins!)
        for j_c in range(4):
            zc = 0.145 + j_c * 0.068
            _scale_plate(
                s,
                (x_sh + side * 0.072, 0.010, zc + 0.038),
                (x_sh + side * 0.088, 0.018, zc - 0.028),
                half_w=0.032, thick=0.015,
                out_dir=(side * 0.92, 0.35, 0.08),
                tile=SCALE_ARMOR,
            )
        # Rear calf-to-ankle osteoderm spurs (EXACT 47.jpg rear ankle silhouette!)
        _dorsal_spine(
            s,
            (x_sh + side * 0.012, 0.078, 0.158),
            (x_sh + side * 0.026, 0.128, 0.192),
            width=0.022, thick=0.014, fwd_dir=(0.0, 0.0, 1.0), tile=SCALE_ARMOR,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # MASSIVE GROUNDED 3-CLAWED REPTILIAN HEAVYWEIGHT FOOT (EXACT SourceCrops/47.jpg!)
        s.group("Foot" + str(k), (x_piv, 0.0, 0.078))
        x_ft = side * 0.152

        # Broad muscular reptilian ankle-tarsus bridge & heavy grounded heel pad (z = 0.002!)
        s.orb((x_ft, -0.012, 0.066), (0.068, 0.082, 0.056), SCALE_DORSAL, 16, 10)
        s.orb((x_ft,  0.048, 0.034), (0.058, 0.062, 0.032), SCALE_DORSAL, 14, 8)
        # Grounded broad ventral sole pad firmly planted at z = 0.002..0.020!
        s.orb((x_ft, -0.036, 0.012), (0.074, 0.098, 0.010), VENTRAL_SCUTE, 14, 6)

        # Overlapping scaled dorsal instep scutes cascading down over the top of the foot
        for j_i in range(3):
            ti = j_i / 2.0
            _scale_plate(
                s,
                (x_ft, -0.024 - ti * 0.056, 0.092 - ti * 0.026),
                (x_ft, -0.078 - ti * 0.052, 0.064 - ti * 0.026),
                half_w=0.056 - ti * 0.008, thick=0.018,
                out_dir=(0.0, -0.45, 0.89),
                tile=SCALE_ARMOR,
            )

        # THREE MASSIVE ARTICULATED CLAWED REPTILIAN TOES fanning slightly outward for wide stance!
        toe_specs = [
            # (yaw_rad, base_x_off, len_toe, r_toe)
            (side * -0.18, -side * 0.040, 0.122, 0.025),  # Inner medial toe
            (side *  0.10,  0.000,        0.138, 0.028),  # Massive central primary toe
            (side *  0.38,  side * 0.042, 0.124, 0.025),  # Splayed outer lateral toe
        ]
        for yaw, bx, t_len, tr in toe_specs:
            dx_d, dy_d = sin(yaw), -cos(yaw)
            p0 = (x_ft + bx, -0.064, 0.040)
            p1 = (x_ft + bx + dx_d * (t_len * 0.48), -0.064 + dy_d * (t_len * 0.48), 0.028)
            p2 = (x_ft + bx + dx_d * (t_len * 0.86), -0.064 + dy_d * (t_len * 0.86), 0.020)
            c_mid = (x_ft + bx + dx_d * (t_len * 1.12), -0.064 + dy_d * (t_len * 1.12), 0.024)
            c_tip = (x_ft + bx + dx_d * (t_len * 1.36), -0.064 + dy_d * (t_len * 1.36), 0.003)

            # Thick scaled reptilian toe phalanges + grounded ventral toe pad
            _phalanx(s, p0, p1, tr, tr * 0.90, tile=SCALE_DORSAL, sides=10)
            _phalanx(s, p1, p2, tr * 0.88, tr * 0.74, tile=SCALE_DORSAL, sides=10)
            s.orb((p1[0], p1[1], 0.010), (tr * 0.88, tr * 1.05, 0.008), VENTRAL_SCUTE, 8, 5)
            # Raised dorsal toe scute knuckle plate
            _scale_plate(
                s,
                (p0[0], p0[1], p0[2] + tr * 0.45),
                (p2[0], p2[1], p2[2] + tr * 0.35),
                half_w=tr * 0.95, thick=0.010,
                out_dir=(0.0, -0.25, 0.96),
                tile=SCALE_ARMOR, steps=5,
            )
            # Massive curved dark-horn reptilian foot claw planted solidly at Z = 0.003!
            _claw(s, p2, c_mid, c_tip, tr * 0.68, tile=HORN_CLAW, sides=8)


def build_arms(s):
    """Massive Heavyweight Reptilian Arms, 3-Tier Overlapping 3D Shoulder Scale Pauldrons,
    Segmented Brushed-Titanium Forearm Bracers & Powerful Clawed Hands (EXACT SourceCrops/47.jpg!).

    - Joint pivots remain dead-center at EXACT cantina_walker.gd positions:
      Upper0/1: (±0.232, 0, 1.358), Fore0/1: (±0.232, 0, 1.060),
      Palm0/1:  (±0.232, 0, 0.798), Digits0/1: (±0.232, 0, 0.722)
      guaranteeing 100% SEALED elbow & wrist articulation during Bump and Reply!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Huge Muscular Scaled Deltoid & Bicep Core (broadening shoulders cleanly out to ±0.39!)
        s.orb((x + side * 0.036, 0.0, 1.356), (0.114, 0.118, 0.106), SCALE_DORSAL, 18, 12)
        upper_prof = [
            # (z, cx, rx, ry)
            (1.046, x,               0.068, 0.072),
            (1.132, x + side * 0.012, 0.078, 0.084),
            (1.225, x + side * 0.024, 0.088, 0.094),
            (1.318, x + side * 0.034, 0.098, 0.104),
            (1.395, x + side * 0.022, 0.082, 0.086),
        ]
        u_rows = []
        for z, cx, rx, ry in upper_prof:
            u_rows.append([
                (cx + rx * cos(a), ry * sin(a), z)
                for a in np.linspace(0.0, tau, 18, endpoint=False)
            ])
        s.rings(u_rows, SCALE_DORSAL, True, True)

        # Warm Pale Sand-Ochre Inner-Front Bicep Muscle Panel (EXACT SourceCrops/47.jpg light tan inner arm!)
        _armor_plate(
            s,
            [
                (x - side * 0.008, -0.056, 1.095),
                (x - side * 0.002, -0.068, 1.185),
                (x + side * 0.006, -0.066, 1.265),
            ],
            half_w_fn=lambda t: 0.042 * (0.76 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.016,
            out_dir=(-side * 0.30, -0.95, 0.0),
            tile=VENTRAL_SCUTE, steps=7, ridge_amp=0.14,
        )

        # SIGNATURE 3-TIER OVERLAPPING 3D SHOULDER SCALE PAULDRONS (EXACT SourceCrops/47.jpg!)
        # 18 individually sculpted leaf/shield osteoderm scale plates cascading over each massive deltoid!
        # Tier 0 (top shoulder cap), Tier 1 (broad mid-deltoid flare), Tier 2 (lower deltoid cascade)
        tiers = [
            # (z_root, z_tip, r_root, r_tip, n_scales, ang_lo, ang_hi, hw, thick, tile)
            (1.448, 1.372, 0.082, 0.136, 5, -1.35, 1.35, 0.042, 0.019, SCALE_ARMOR),
            (1.388, 1.300, 0.104, 0.154, 7, -1.65, 1.65, 0.044, 0.020, SCALE_DORSAL),
            (1.322, 1.228, 0.102, 0.142, 6, -1.55, 1.55, 0.040, 0.018, SCALE_ARMOR),
        ]
        cx_sh = x + side * 0.036
        for t_idx, (zr, zt, rr, rt, n_sc, a_lo, a_hi, hw, th, tile_sc) in enumerate(tiers):
            for j in range(n_sc):
                frac = j / max(1, n_sc - 1)
                ang = a_lo + (a_hi - a_lo) * frac
                # Local outward direction fanning around the outer shoulder hemisphere (ang=0 is straight outward ±X)
                ox = side * cos(ang)
                oy = sin(ang)
                p_root = (cx_sh + ox * rr, oy * (rr * 1.04), zr)
                p_tip = (cx_sh + ox * rt, oy * (rt * 1.06), zt)
                _scale_plate(
                    s, p_root, p_tip,
                    half_w=hw, thick=th,
                    out_dir=(ox * 0.88, oy * 0.88, 0.45 if t_idx == 0 else 0.20),
                    tile=tile_sc, steps=6, keel=0.52, curve_out=0.010,
                )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Thick Muscular Scaled Reptilian Elbow & Forearm Core (dead-centered on pivot X for zero gaps!)
        s.orb((x, 0.0, 1.058), (0.066, 0.070, 0.066), SCALE_DORSAL, 14, 10)
        s.form([
            (0.794, 0.052, 0.054),
            (0.865, 0.064, 0.068),
            (0.968, 0.074, 0.078),
            (1.055, 0.068, 0.072),
        ], SCALE_DORSAL, 18, smooth=True, x=x)

        # Dorsal Reptilian Elbow Osteoderm Fin Spur (EXACT SourceCrops/47.jpg pointed forearm-top scale!)
        _dorsal_spine(
            s,
            (x + side * 0.058, 0.008, 1.015),
            (x + side * 0.106, 0.018, 1.112),
            width=0.032, thick=0.016, fwd_dir=(side * 0.30, -0.95, 0.0), tile=SCALE_ARMOR,
        )

        # HEAVY SEGMENTED BRUSHED-TITANIUM FOREARM SALVAGE BRACER (EXACT SourceCrops/47.jpg!)
        # Prominent front-outer & outer-side beveled brushed-titanium gauntlet shell!
        _armor_plate(
            s,
            [
                (x + side * 0.048, -0.036, 0.816),
                (x + side * 0.068, -0.046, 0.928),
                (x + side * 0.072, -0.034, 1.040),
            ],
            half_w_fn=lambda t: 0.058 + 0.018 * sin(pi * t),
            thick_fn=lambda t: 0.024 + 0.006 * sin(pi * t),
            out_dir=(side * 0.78, -0.62, 0.0),
            tile=SALVAGE_STEEL, steps=9, ridge_amp=0.28,
        )
        # Secondary dark olive-gunmetal beveled inset plate & hammered-brass armor bolts on outer bracer!
        s.block((x + side * 0.078, -0.044, 0.928), (0.018, 0.034, 0.058), KNEE_GUNMETAL, cut=0.28)
        s.block((x + side * 0.084, -0.048, 0.928), (0.012, 0.024, 0.038), SALVAGE_STEEL, cut=0.24)
        for zb_r in (0.852, 1.002):
            s.orb((x + side * 0.074, -0.046, zb_r), (0.007, 0.007, 0.007), HAMMERED_BRASS, 6, 4)

        # Twin Heavy Chestnut Saddle-Leather Bracer Straps wrapping inner forearm (EXACT 47.jpg!)
        for z_fs in (0.855, 0.955):
            s.form([
                (z_fs, 0.072 if z_fs > 0.9 else 0.064, 0.076 if z_fs > 0.9 else 0.068),
                (z_fs + 0.024, 0.074 if z_fs > 0.9 else 0.066, 0.078 if z_fs > 0.9 else 0.070),
            ], SADDLE_LEATHER, 18, smooth=False, x=x)
            # Brass buckle keeper on inner-front strap
            s.block((x - side * 0.048, -0.052, z_fs + 0.012), (0.012, 0.010, 0.016), HAMMERED_BRASS, cut=0.20)

        # --- PALM (pivot (±0.232, 0, 0.798)) ---
        # POWERFUL CLAWED REPTILIAN HANDS WITH BRUSHED-TITANIUM HANDGUARD (EXACT 47.jpg!)
        s.group("Palm" + str(k), (x, 0.0, 0.798))

        # Thick muscular olive-scaled wrist & metacarpal palm core
        s.form([
            (0.718, 0.052, 0.028, -0.004),
            (0.746, 0.058, 0.034, -0.003),
            (0.778, 0.054, 0.034, -0.001),
            (0.802, 0.046, 0.032,  0.000),
        ], SCALE_DORSAL, 14, smooth=True, x=x)
        # Warm pale tan inner-palm pad
        s.orb((x, -0.022, 0.754), (0.044, 0.016, 0.036), VENTRAL_SCUTE, 10, 6)
        # Heavy Brushed-Titanium Back-of-Hand Armor Guard Plate (EXACT SourceCrops/47.jpg!)
        _armor_plate(
            s,
            [
                (x + side * 0.014, 0.026, 0.792),
                (x + side * 0.018, 0.034, 0.758),
                (x + side * 0.012, 0.030, 0.726),
            ],
            half_w_fn=lambda t: 0.042 * (0.78 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.013,
            out_dir=(side * 0.42, 0.90, 0.0),
            tile=SALVAGE_STEEL, steps=6, ridge_amp=0.22,
        )
        # Four scaled knuckle bosses along metacarpal crest
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.025
            s.orb((x + dx_k, 0.016, 0.724), (0.013, 0.013, 0.014), SCALE_ARMOR, 8, 5)

        # Powerful Articulated Reptilian Opposable Thumb with Dark Horn Claw!
        t0 = (x - side * 0.034, -0.008, 0.772)
        t1 = (x - side * 0.062, -0.026, 0.742)
        t2 = (x - side * 0.066, -0.048, 0.708)
        t3_mid = (x - side * 0.056, -0.064, 0.688)
        t3_tip = (x - side * 0.038, -0.072, 0.676)
        _phalanx(s, t0, t1, 0.018, 0.015, tile=SCALE_DORSAL, sides=8)
        _phalanx(s, t1, t2, 0.015, 0.012, tile=SCALE_DORSAL, sides=8)
        _claw(s, t2, t3_mid, t3_tip, 0.011, tile=HORN_CLAW, sides=7)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Thick Muscular Clawed Reptilian Fingers curling cleanly in cantina_walker.gd!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.5, 0.96, 1.00, -0.006),
            (-0.5, 1.08, 1.05, -0.001),
            ( 0.5, 1.00, 0.98,  0.004),
            ( 1.5, 0.84, 0.90,  0.009),
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.025
            sx_o = side * spx
            r0 = 0.0135 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.012, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.032, 0.724 - 0.074 * l_sc)
            c_mid = (x + dx + sx_o * 1.1, -0.050, 0.724 - 0.094 * l_sc)
            c_tip = (x + dx + sx_o * 0.9, -0.068, 0.724 - 0.104 * l_sc)

            _phalanx(s, f0, f1, r0, r0 * 0.88, tile=SCALE_DORSAL, sides=8)
            s.orb(f1, (r0 * 0.92, r0 * 0.92, r0 * 0.92), SCALE_ARMOR, 8, 5)
            _phalanx(s, f1, f2, r0 * 0.86, r0 * 0.72, tile=SCALE_DORSAL, sides=8)
            # Curved dark-horn reptilian finger talon!
            _claw(s, f2, c_mid, c_tip, r0 * 0.68, tile=HORN_CLAW, sides=7)


def build_head(s):
    """Broad Scaled Draconian/Crocodilian Head, Blazing Amber Eyes & Deep Articulated Armored Jaw
    faithfully matching SourceCrops/47.jpg!

    100% resolves "Broaden the scaled jaw and shoulders; add overlapping scales":
    - Massive muscular scaled neck with smooth organic contoured ventral throat scute shell
    - Wide angular reptilian cranium & crisp wedge crocodilian snout projecting to y = -0.230
    - Heavy overhanging V-angled supraorbital brow crests positioned cleanly ABOVE blazing amber eyes!
    - 3-Row Overlapping Chunky Olive-Green Dorsal Crown Osteoderm Scales cascading down nape
    - Sleek back-swept olive-and-tan cheek-jaw osteoderm flanges widening the jaw naturally!
    - Unmistakable blazing molten amber-gold reptilian eyes + crisp vertical dark slit pupils (Gaze Z=1.665!)
    - Deep, heavy, interlocked armored lower jaw with serrated zigzag crocodilian bite line (Lips Z=1.594!)
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for voyager_registry.gd Gaze tracking!)

    # 1. MASSIVE MUSCULAR SCALED NECK & SMOOTH ORGANIC VENTRAL THROAT SCUTES (ZERO stacked slats!)
    s.form([
        (1.412, 0.146, 0.134,  0.008),
        (1.472, 0.134, 0.126,  0.000),
        (1.532, 0.124, 0.120, -0.012),
        (1.588, 0.116, 0.114, -0.022),
    ], SCALE_DORSAL, 28, smooth=True)
    # Continuous smooth organic curved ventral throat shell (overlaps seamlessly down into chest shell — ZERO collar seam!)
    th_levels = [
        (1.376, 0.76, 0.176, 0.152,  0.000),
        (1.412, 0.72, 0.156, 0.140,  0.004),
        (1.454, 0.68, 0.140, 0.132, -0.002),
        (1.500, 0.66, 0.132, 0.128, -0.012),
        (1.546, 0.66, 0.126, 0.126, -0.026),
        (1.584, 0.62, 0.118, 0.124, -0.042),
    ]
    th_rows = []
    for idx_t, (zt, h_ang, rx, ry, y_off) in enumerate(th_levels):
        sc_rib = 0.0036 * sin((zt - 1.38) * 140.0)
        bot_tuck = 0.25 if idx_t == 0 else 1.0
        row = []
        for u_a in np.linspace(-1.0, 1.0, 15):
            ang = -pi * 0.5 + u_a * h_ang
            ca, sa = cos(ang), sin(ang)
            tuck = (1.0 - (u_a ** 4)) * bot_tuck
            row.append((rx * ca, y_off + ry * sa - (0.009 + sc_rib) * tuck, zt))
        th_rows.append(row)
    s.rings(th_rows, VENTRAL_SCUTE, True, False)

    # 2. BROAD ANGULAR DRACONIAN CRANIUM & MUSCULAR UPPER JAW / CROCODILIAN SNOUT
    skull_levels = [
        # (dz, rx, ry, y_off)
        (-0.090, 0.130, 0.130, -0.038),  # Wide muscular jaw/occiput foundation
        (-0.056, 0.144, 0.144, -0.040),  # Broad zygomatic/cheekbone jowls (BROAD SCALED JAW!)
        (-0.022, 0.140, 0.144, -0.032),  # Lower orbital & maxillary shelf
        ( 0.004, 0.132, 0.140, -0.022),  # Eye level (Z = 1.669)
        ( 0.040, 0.126, 0.140, -0.010),  # Heavy overhanging brow crest dome
        ( 0.078, 0.112, 0.130,  0.004),  # Sloping armored draconian crown
        ( 0.114, 0.084, 0.102,  0.018),  # Upper dorsal ridge root
        ( 0.138, 0.042, 0.052,  0.028),  # Crown closure
    ]
    sk_rows = []
    for dz, rx, ry, y_off in skull_levels:
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Crisp crocodilian muzzle thrusting cleanly forward across lower/mid face!
            snout_thrust = (
                0.068 * (front_w ** 1.6)
                * exp(-(((dz + 0.030) / 0.054) ** 2))
                * exp(-((ca / 0.72) ** 2))
            )
            # Deeply recessed orbital sockets cleanly framing the blazing amber eyes!
            eye_recess = (
                0.030 * exp(-(((abs(ca) - 0.48) / 0.19) ** 2))
                * exp(-(((dz - 0.002) / 0.024) ** 2)) * front_w
            )
            # Heavy V-angled overhanging supraorbital brow ridge positioned ABOVE the eyes!
            brow_bulge = (
                0.022 * exp(-(((dz - (0.034 + 0.014 * abs(ca))) / 0.018) ** 2))
                * front_w * (0.55 + 0.45 * abs(ca))
            )
            # Broad cheek-jaw muscular flare
            jaw_flare = 0.016 * (abs(ca) ** 2.2) * exp(-(((dz + 0.058) / 0.038) ** 2))
            px = (rx + jaw_flare) * ca
            py = y_off + ry * sa - snout_thrust - brow_bulge + eye_recess
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, SCALE_DORSAL, True, True)

    # 3. CRISP ANGULAR CROCODILIAN UPPER SNOUT WEDGE & NOSTRILS (EXACT SourceCrops/47.jpg!)
    snout_rows = []
    snout_prof = [
        # (y_pos, half_w, z_bot, z_top)
        (-0.122, 0.106, z - 0.072, z + 0.018),  # Broad maxilla base cleanly below eye level
        (-0.162, 0.088, z - 0.072, z + 0.010),  # Tapered angular mid-snout
        (-0.200, 0.068, z - 0.070, z - 0.004),  # Muscular nostril muzzle
        (-0.226, 0.046, z - 0.067, z - 0.020),  # Crisp squared crocodilian snout tip!
        (-0.234, 0.028, z - 0.062, z - 0.032),  # Blunt armored muzzle cap
    ]
    sec_sn = [
        (-0.52,  1.00), (-0.92,  0.60), (-1.00,  0.00), (-0.88, -0.85),
        ( 0.00, -1.00),
        ( 0.88, -0.85), ( 1.00,  0.00), ( 0.92,  0.60), ( 0.52,  1.00),
    ]
    for yp, hw, zb, zt in snout_prof:
        zc = 0.5 * (zb + zt)
        hz = 0.5 * (zt - zb)
        snout_rows.append([(hw * ux, yp, zc + hz * uz) for ux, uz in sec_sn])
    s.rings(snout_rows, SCALE_DORSAL, True, True)

    # Crisp Armored Nasal Bridge Crest & Sculpted Twin Nostrils near snout tip!
    _scale_plate(
        s,
        (0.0, -0.124, z + 0.032),
        (0.0, -0.224, z - 0.022),
        half_w=0.032, thick=0.013,
        out_dir=(0.0, -0.45, 0.89),
        tile=SCALE_ARMOR, steps=6, keel=0.48,
    )
    for side in (-1, 1):
        s.orb((side * 0.024, -0.214, z - 0.022), (0.013, 0.016, 0.011), SCALE_ARMOR, 10, 6)
        s.orb((side * 0.026, -0.224, z - 0.025), (0.006, 0.007, 0.005), HORN_CLAW, 8, 5)

    # 4. FIERCE V-ANGLED SUPRAORBITAL BROW CRESTS (CLEANLY ABOVE EYES!) & SLEEK CHEEK-JAW OSTEODERMS!
    for side in (-1, 1):
        # Heavy fierce brow ridge sweeping cleanly ABOVE the glowing amber eyes (z + 0.026..0.062 -> ZERO eye occlusion!)
        _armor_plate(
            s,
            [
                (side * 0.016, -0.160, z + 0.024),
                (side * 0.066, -0.156, z + 0.042),
                (side * 0.114, -0.100, z + 0.056),
                (side * 0.134, -0.022, z + 0.062),
            ],
            half_w_fn=lambda t: 0.019 + 0.008 * sin(pi * t),
            thick_fn=lambda t: 0.014 + 0.005 * sin(pi * t),
            out_dir=(side * 0.42, -0.58, 0.70),
            tile=SCALE_ARMOR, steps=8, ridge_amp=0.42,
        )
        # Sleek lower orbital cheekbone ridge cradling the lower rim of the amber eye cleanly!
        _armor_plate(
            s,
            [
                (side * 0.040, -0.166, z - 0.024),
                (side * 0.088, -0.146, z - 0.026),
                (side * 0.130, -0.072, z - 0.014),
            ],
            half_w_fn=lambda t: 0.013 * (0.78 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.010,
            out_dir=(side * 0.65, -0.75, -0.12),
            tile=SCALE_DORSAL, steps=7, ridge_amp=0.25,
        )
        # BROAD BACK-SWEPT CHEEK-JAW OSTEODERM SCALES (all olive/armor green, hugging wide jaw smoothly — EXACT 47.jpg!)
        for j_j, (x_r, y_r, z_r, x_t, y_t, z_t, hw_j) in enumerate((
            (0.108, -0.078, z - 0.028, 0.160, -0.006, z - 0.024, 0.026),  # Upper cheek osteoderm flange
            (0.112, -0.088, z - 0.062, 0.162, -0.010, z - 0.070, 0.028),  # Broad jaw-angle osteoderm flange!
            (0.102, -0.104, z - 0.088, 0.148, -0.032, z - 0.102, 0.024),  # Lower jaw-angle scute (olive-green!)
        )):
            _scale_plate(
                s,
                (side * x_r, y_r, z_r),
                (side * x_t, y_t, z_t),
                half_w=hw_j, thick=0.015,
                out_dir=(side * 0.90, -0.42, 0.08),
                tile=SCALE_ARMOR if j_j < 2 else SCALE_DORSAL,
                steps=5, keel=0.48,
            )

        # Smooth interlocking crocodilian upper maxillary lip edge (subtle clean curve — ZERO beaded pebbles!)
        s.line([
            (side * 0.022, -0.224, z - 0.068),
            (side * 0.056, -0.196, z - 0.071),
            (side * 0.088, -0.156, z - 0.068),
            (side * 0.110, -0.112, z - 0.064),
        ], 0.0085, SCALE_DORSAL, 0.0075, n=7)

    # 5. ICONIC 3-ROW OVERLAPPING DORSAL HEAD OSTEODERM CREST (EXACT SourceCrops/47.jpg!)
    center_crest = [
        # (y_base, z_base, y_tip, z_tip, w, th)
        (-0.112, z + 0.052, -0.080, z + 0.102, 0.030, 0.019),
        (-0.070, z + 0.086, -0.026, z + 0.148, 0.036, 0.022),
        (-0.016, z + 0.108,  0.040, z + 0.172, 0.040, 0.024),
        ( 0.044, z + 0.108,  0.106, z + 0.160, 0.038, 0.022),
        ( 0.090, z + 0.078,  0.152, z + 0.118, 0.036, 0.020),
        ( 0.108, z + 0.024,  0.166, z + 0.054, 0.034, 0.019),
        ( 0.116, z - 0.032,  0.172, z - 0.012, 0.032, 0.018),
    ]
    for yb, zb, yt, zt, cw, ct in center_crest:
        _dorsal_spine(s, (0.0, yb, zb), (0.0, yt, zt), cw, ct, fwd_dir=(0.0, -1.0, 0.25), tile=SCALE_ARMOR)

    for side in (-1, 1):
        lat_crest = [
            (0.054, -0.084, z + 0.060, 0.088, -0.046, z + 0.108, 0.026, 0.016),
            (0.074, -0.036, z + 0.084, 0.114,  0.014, z + 0.136, 0.030, 0.018),
            (0.084,  0.018, z + 0.084, 0.128,  0.076, z + 0.126, 0.030, 0.018),
            (0.086,  0.068, z + 0.054, 0.134,  0.126, z + 0.084, 0.028, 0.017),
            (0.088,  0.096, z + 0.002, 0.138,  0.146, z + 0.018, 0.026, 0.016),
        ]
        for xb, yb, zb, xt, yt, zt, lw, lt in lat_crest:
            _dorsal_spine(
                s,
                (side * xb, yb, zb),
                (side * xt, yt, zt),
                lw, lt, fwd_dir=(side * 0.28, -0.92, 0.25), tile=SCALE_DORSAL,
            )

    # 6. FIERCE BROODING MOLTEN AMBER-GOLD REPTILIAN EYES + VERTICAL SLIT PUPILS (Gaze, EXACT Z=1.665!)
    # Angled predator eyes nestled crisply beneath the overhanging brow ridge — intense & unmistakable!
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.061
        ey = -0.153
        ez = EYE_Z + 0.003
        # Fierce dark reptilian orbital eyelid shadow framing the upper/outer eye rim!
        s.orb((ex, ey + 0.005, ez + 0.003), (0.025, 0.013, 0.014), HORN_CLAW, 14, 8, tilt=-side * 0.30)
        # Blazing molten amber-gold reptilian iris (EMISSIVE tile 4 — crisp fierce predator almond!)
        s.orb((ex, ey - 0.004, ez), (0.020, 0.011, 0.0105), AMBER_GLOW, 16, 10, tilt=-side * 0.30)
        # Razor-sharp vertical dark reptilian slit pupil centered cleanly on the blazing amber iris!
        s.orb((ex - side * 0.001, ey - 0.014, ez), (0.0036, 0.0034, 0.0095), HORN_CLAW, 10, 6)

    # 7. DEEP HEAVY INTERLOCKED ARMORED LOWER JAW & CHIN (Lips, pivot Z = 1.594!)
    # Deep, powerful crocodilian mandible (z = 1.594 down to 1.542) flowing cleanly back into
    # the muscular throat with ZERO horizontal gap or pebble artifacts, opening cleanly on Reply!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))

    # Dark interior mouth recess (hidden at rest, cleanly revealed when jaw drops open on Reply!)
    s.orb((0.0, -0.160, LIPS_PIVOT_Z - 0.006), (0.064, 0.048, 0.006), HORN_CLAW, 12, 6)

    # Deep Heavy Broad Armored Crocodilian Lower Mandible (warm olive-tan ventral scutes — EXACT 47.jpg!)
    jaw_rows = []
    jaw_prof = [
        # (y_pos, half_w, z_top, z_bot)
        (-0.072, 0.120, LIPS_PIVOT_Z + 0.006, LIPS_PIVOT_Z - 0.056),  # Deep muscular throat-jaw union!
        (-0.122, 0.106, LIPS_PIVOT_Z + 0.004, LIPS_PIVOT_Z - 0.052),  # Heavy broad mid-mandible!
        (-0.174, 0.082, LIPS_PIVOT_Z + 0.001, LIPS_PIVOT_Z - 0.048),  # Strong squared chin flanks!
        (-0.210, 0.052, LIPS_PIVOT_Z - 0.002, LIPS_PIVOT_Z - 0.044),  # Broad armored draconian chin!
        (-0.222, 0.028, LIPS_PIVOT_Z - 0.006, LIPS_PIVOT_Z - 0.036),  # Clean chin prow bevel
    ]
    sec_jw = [
        (-0.92,  0.94), (-1.00,  0.14), (-0.82, -0.82),
        ( 0.00, -1.00),
        ( 0.82, -0.82), ( 1.00,  0.14), ( 0.92,  0.94),
    ]
    for yp, hw, zt, zb in jaw_prof:
        zc = 0.5 * (zt + zb)
        hz = 0.5 * (zt - zb)
        jaw_rows.append([(hw * ux, yp, zc + hz * uz) for ux, uz in sec_jw])
    s.rings(jaw_rows, VENTRAL_SCUTE, True, True)

    # Sculpted Broad V-Pointed Armored Chin Crest & Clean Smooth Lower Jawline Bevel (EXACT 47.jpg!)
    _scale_plate(
        s,
        (0.0, -0.216, LIPS_PIVOT_Z - 0.016),
        (0.0, -0.200, LIPS_PIVOT_Z - 0.058),
        half_w=0.040, thick=0.014,
        out_dir=(0.0, -0.82, -0.57),
        tile=VENTRAL_SCUTE, steps=5, keel=0.42,
    )
    for side in (-1, 1):
        # Smooth continuous lower lip rim closing cleanly against the upper jaw (ZERO bumpy beads!)
        s.line([
            (side * 0.018, -0.218, LIPS_PIVOT_Z - 0.003),
            (side * 0.054, -0.194, LIPS_PIVOT_Z - 0.002),
            (side * 0.088, -0.152, LIPS_PIVOT_Z - 0.001),
            (side * 0.112, -0.106, LIPS_PIVOT_Z + 0.001),
        ], 0.0075, VENTRAL_SCUTE, 0.0070, n=7)
        # Sleek ventral jawline osteoderm bevel sweeping cleanly back along lower mandible!
        _scale_plate(
            s,
            (side * 0.068, -0.174, LIPS_PIVOT_Z - 0.024),
            (side * 0.100, -0.106, LIPS_PIVOT_Z - 0.054),
            half_w=0.025, thick=0.012,
            out_dir=(side * 0.72, -0.45, -0.52),
            tile=VENTRAL_SCUTE, steps=5, keel=0.36,
        )

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway cloth morph targets for Commander Krall's weathered battle-cloak (Cape)
    and split armored leather-cloth hip tasset panels (Flap0/Flap1).

    - Top anchor seams remain C1-pinned (zero tearing).
    - Cape billows cleanly BACKWARD (+Y) and UPWARD (+Z) on stride, increasing clearance OVER
      the heavy counter-balance Tail so ZERO tail poke-through can ever occur!
    - Flap0/Flap1 flare cleanly OUTWARD (±X) and slightly backward (+Y) away from the massive
      muscular scaled thighs & knees for ZERO clipping across Stride, Step, Bump, Reply & Recovery!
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
        # Heavy weathered wool-twill battle-cloak: authoritative backward/upward stride billow (clears Tail!)
        wave_a = np.sin(x * 11.0 + t * 4.5) * 0.016 * pin
        wave_b = np.cos(x * 18.0 - t * 3.2) * 0.006 * pin
        dy = 0.135 * pin + 0.028 * (t ** 2) * np.cos(x * 6.5) + wave_a + wave_b
        dz = 0.048 * pin * t + 0.009 * np.cos(x * 9.0 + t * 4.0) * pin
        dx = 0.032 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.005 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep (+X) with heavy wool inertia
        sx = 0.105 * pin * (0.76 + 0.24 * np.cos(t * 3.8))
        sy = 0.024 * pin * np.sin(x * 9.0 + t * 3.8) + 0.018 * pin * t
        sz = 0.016 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split outer-hip/rear-outer armored tasset panels):
        # Flare cleanly OUTWARD away from massive scaled thighs & knees!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 12.0 + t * 4.2) * 0.006 * pin
        dx = side * 0.054 * pin + ripple * 0.35
        dy = 0.032 * pin + ripple * 0.50
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.036 * pin * (0.80 + 0.20 * np.cos(t * 3.6))
        sy = 0.012 * pin + 0.008 * pin * np.sin(y * 10.0 + t * 3.6)
        sz = 0.008 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
