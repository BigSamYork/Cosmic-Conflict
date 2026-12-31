"""44 · Chitin-Master Xylos ("The Swarm Scholar") — Wave 3 Rebuild.

Team 3 — Studio Vespera:
- Photorealistic segmented insectoid exoskeleton matching SourceCrops/44.jpg:
  iridescent emerald-jade / verdigris chitin carapace plates shifting into dusky
  violet-plum & bronze-olive edges over a dark charcoal-obsidian striated under-cuticle
- Sculpted mantis-scholar head with iridescent green frontal crest, violet-plum crown,
  delicate swept curved segmented antennae, HUGE glossy multi-faceted cerulean-cyan
  compound eye domes (2048x1536 hexagonal ommatidia normal-map micro-cells + subtle
  tracking Gaze catchlight at Z=1.665), segmented olive-bronze clypeus/snout, paired
  curved ivory-bone outer mandibles, AND articulated speaking inner mandibles/labium
  in Lips (pivot Z=1.592) so speech visibly opens & articulates the insectoid mouthparts
  with zero vanish and zero distortion across all 9 native Godot panels
- High curved sculpted chitin cowl rising behind the striated neck into broad smooth
  beetle-shell shoulder pauldrons, sculpted bilateral pectoral breastplates, and a
  5-tier overlapping V-chevron abdominal carapace tapering cleanly to the waist
- Four Articulated Clawed Scholar Arms:
  * Primary arms (Upper0/1, Fore0/1, Palm0/1, Digits0/1) with sculpted chitin bicep
    plates, serrated dorsal forearm gauntlets, and 3-digit slender clawed scholar hands
  * Secondary lower insectoid arms (Aux0/Aux1, pivots (±0.17, 0.01, 1.18)) emerging from
    lower thoracic sockets and sweeping cleanly clear of primary elbows, forearms, and
    mantle in EVERY pose while elevating forward/upward in coordination with speech &
    raised-arm responses!
- Flowing double-sided weathered parchment-ivory scholar mantle/cape (Cape, pivot
  (0, 0.13, 1.38)) with rich dusky-plum lining & vellum-gold embroidered hem, plus
  flowing split central-front scholar tabard panels (Flap0/Flap1, pivots (±0.095, 0, 0.913)),
  braided scholar shoulder sash & compact brass waist scroll cases, with custom Flow/Sway
  cloth_keys() — ZERO leg/arm clipping across Stride, Step, Bump, Reply & Recovery!
- Sculpted emerald-chitin thigh armor, faceted olive-bronze knee shields, tapered chitin
  greaves with rear spurs, and grounded articulated clawed insectoid feet (Foot0/Foot1)
- Paired with 2048x1536 GIMP 3.2-polished PBR textures (v44_albedo/normal/orm.png)

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2 AND local build_voyager_local.py).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v44.py (2048x1536, 4x3 grid of 512px tiles)
PARCHMENT_CLOTH = 0     # Weathered warm parchment-ivory scholar mantle & front tabard linen
CHITIN_EMERALD = 1      # Hero iridescent emerald-jade / verdigris chitin carapace armor plates
BRASS_BRONZE = 2        # Aged scholar brass / antique bronze clasps, scroll caps & rim trim
CHITIN_PLUM = 3         # Sculpted dark violet-plum & bronze-iridescent secondary chitin
SIGNAL_GLOW = 4         # Luminous cyan-aqua catchlight / scholar glyph accent (emissive slot)
CHITIN_OLIVE_PLATE = 5  # Warm olive-sage & bronze segmented snout, chevron & knee plates
CUTICLE_DARK = 6        # Deep charcoal-obsidian striated insectoid neck, flanks & joint sockets
SCHOLAR_PLUM_CLOTH = 7  # Woven dusky plum-burgundy mantle lining & braided scholar sash
IVORY_MANDIBLE = 8      # Striated pale ivory-bone curved mandibles & serrated fang chitin
COMPOUND_EYE = 9        # Multi-faceted iridescent cerulean-cyan compound eye dome (hex normals!)
CLAW_CHITIN = 10        # Smoky bronze-slate segmented antennae, tarsus & scholar claw chitin
SCROLL_PARCHMENT = 11   # Aged vellum-gold embroidered hem border & rolled scholar scrolls

PALETTE = "c8bea3 6ca383 b89458 58425e 5ce4f4"
FINISH = ["928d70", "25242c", "4c344d", "ddd4be", "3fa8c2", "5a515d", "cdb888"]
SURFACE_KINDS = {
    0: "cloth",
    1: "chitin",
    2: "brass",
    3: "chitin",
    4: "signal",
    5: "chitin",
    6: "rubber",
    7: "cloth",
    8: "skin",
    9: "glass",
    10: "chitin",
    11: "cloth",
}

EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.592 # Upper oral hinge so Lips scale.y opens lower inner mandibles/labium cleanly


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with real thickness and optional embroidered hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _strap_ribbon(s, path, half_w, half_t, tile, edge_tile=None):
    """Build a clean flat beveled cloth/braided sash ribbon along a 3D path with outward winding."""
    pts = [Vector(p) for p in path]
    rows = []
    for j, p in enumerate(pts):
        tang = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        out = Vector((p.x, p.y, 0.0))
        out = Vector((0.0, -1.0, 0.0)) if out.length < 1e-4 else out.normalized()
        out = out - tang * out.dot(tang)
        out = tang.orthogonal().normalized() if out.length < 1e-4 else out.normalized()
        across = tang.cross(out).normalized()
        sec = []
        for u, v in (
            (1.0, -0.55), (0.84, -1.0), (-0.84, -1.0), (-1.0, -0.55),
            (-1.0, 0.55), (-0.84, 1.0), (0.84, 1.0), (1.0, 0.55),
        ):
            sec.append(tuple(p + across * (u * half_w) + out * (v * half_t)))
        rows.append(sec)
    s.rings(rows, tile, True, True)
    if edge_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0016, edge_tile, n=5)


def _curved_taper(s, ctrl_pts, base_r, tip_r=0.0012, tile=CLAW_CHITIN,
                  steps=12, ring_n=9, flat_x=0.78, ridge_z=1.18):
    """Loft a sleek laterally compressed curved insectoid claw, mandible, or chitin spur."""
    pts = [_bezier(ctrl_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((0.0, -1.0, 0.0))
        u_vec = ref.cross(tang).normalized()
        v_vec = tang.cross(u_vec).normalized()
        r = base_r * ((1.0 - t) ** 0.76) + tip_r * t
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            rx = r * flat_x
            rz = r * (ridge_z if sa > 0.0 else 0.86)
            ring.append(tuple(p + u_vec * (rx * ca) + v_vec * (rz * sa)))
        rows.append(ring)
    tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.0022
    rows.append([tuple(tip) for _ in range(ring_n)])
    s.rings(rows, tile, True, True)


def _chitin_plate_shell(s, spine_pts, half_w_fn, thick_fn, out_dir, tile,
                        steps=14, ring_n=12, ridge_amp=0.22):
    """Loft a sculpted convex beetle-like chitin armor plate with a crisp dorsal keel ridge."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()  # right-handed: u_vec x v_vec == +tang
        w = max(0.002, half_w_fn(t))
        h = max(0.0015, thick_fn(t))
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            # Convex arched outer carapace (sa > 0) with subtle central ridge, flatter inner side
            keel = ridge_amp * h * exp(-((ca / 0.34) ** 2)) * max(0.0, sa)
            cup = -0.18 * h * (ca * ca)
            off_u = w * ca
            off_v = (h * (1.05 if sa > 0.0 else 0.42)) * sa + keel + cup
            ring.append(tuple(p + u_vec * off_u + v_vec * off_v))
        rows.append(ring)
    s.rings(rows, tile, True, True)


def _clawed_hand(s, wx, wy, wz, side, scale=1.0, split_digits=False, k_idx=0):
    """Build Xylos's slender, articulated 3-digit clawed insectoid scholar hand (+ opposable thumb).

    When split_digits=True (primary hands), Palm holds metacarpals + opposable thumb and Digits
    holds the 3 articulated clawed fingers (pivot at (wx, 0.0, 0.722)).
    When split_digits=False (Aux0/Aux1), the whole clawed hand is built in the current group.
    """
    # Segmented chitin metacarpal palm
    s.form([
        (wz - 0.082 * scale, 0.036 * scale, 0.017 * scale, wy - 0.004 * scale),
        (wz - 0.060 * scale, 0.044 * scale, 0.022 * scale, wy - 0.003 * scale),
        (wz - 0.030 * scale, 0.040 * scale, 0.024 * scale, wy - 0.001 * scale),
        (wz + 0.002 * scale, 0.031 * scale, 0.022 * scale, wy),
    ], CLAW_CHITIN, 22, x=wx)
    # Sculpted dorsal emerald/olive chitin hand-shield
    s.orb((wx + side * 0.005 * scale, wy + 0.012 * scale, wz - 0.042 * scale),
          (0.030 * scale, 0.014 * scale, 0.036 * scale), CHITIN_EMERALD, 16, 10)
    # Knuckle condyle beads
    for j in range(3):
        dx = side * (j - 1.0) * 0.024 * scale
        s.orb((wx + dx, wy + 0.008 * scale, wz - 0.074 * scale),
              (0.0095 * scale, 0.0095 * scale, 0.011 * scale), CHITIN_OLIVE_PLATE, 10, 6)

    # Articulated opposable insectoid thumb + curved dark-ivory scholar claw
    t0 = (wx - side * 0.024 * scale, wy - 0.008 * scale, wz - 0.032 * scale)
    t1 = (wx - side * 0.046 * scale, wy - 0.022 * scale, wz - 0.058 * scale)
    t2 = (wx - side * 0.054 * scale, wy - 0.040 * scale, wz - 0.088 * scale)
    t3 = (wx - side * 0.046 * scale, wy - 0.054 * scale, wz - 0.106 * scale)
    s.line([t0, t1, t2, t3], 0.0125 * scale, CLAW_CHITIN, 0.0072 * scale, n=9)
    s.orb(t1, (0.012 * scale,) * 3, CHITIN_OLIVE_PLATE, 10, 6)
    s.orb(t2, (0.010 * scale,) * 3, CUTICLE_DARK, 10, 6)
    _curved_taper(
        s,
        [
            t3,
            (t3[0] + side * 0.005 * scale, t3[1] - 0.012 * scale, t3[2] - 0.015 * scale),
            (t3[0] + side * 0.014 * scale, t3[1] - 0.014 * scale, t3[2] - 0.032 * scale),
        ],
        base_r=0.0076 * scale, tip_r=0.0010, tile=CUTICLE_DARK, steps=9, ring_n=7,
    )

    # Switch to Digits group for primary hands so cantina_walker.gd curls the 3 clawed fingers!
    if split_digits:
        s.group("Digits" + str(k_idx), (wx, 0.0, 0.722))

    # Three slender segmented insectoid scholar fingers + sharp curved claws (matches 44.jpg!)
    for j in range(3):
        u_f = (j - 1.0)  # -1 inner, 0 middle (longest), +1 outer
        dx = side * u_f * 0.025 * scale
        len_extra = 0.014 * scale if j == 1 else 0.0
        f0 = (wx + dx, wy - 0.002 * scale, wz - 0.075 * scale)
        f1 = (wx + dx * 1.12, wy - 0.012 * scale, wz - 0.118 * scale - len_extra * 0.4)
        f2 = (wx + dx * 1.16, wy - 0.032 * scale, wz - 0.152 * scale - len_extra * 0.8)
        f3 = (wx + dx * 1.05, wy - 0.050 * scale, wz - 0.168 * scale - len_extra)
        s.line([f0, f1, f2, f3], 0.0105 * scale, CLAW_CHITIN, 0.0064 * scale, n=9)
        s.orb(f1, (0.0102 * scale, 0.0105 * scale, 0.0105 * scale), CHITIN_OLIVE_PLATE, 9, 6)
        s.orb(f2, (0.0086 * scale, 0.0090 * scale, 0.0090 * scale), CUTICLE_DARK, 9, 6)
        # Razor-sharp curved dark-chitin fingertip claw
        _curved_taper(
            s,
            [
                f3,
                (f3[0] - side * 0.004 * scale, f3[1] - 0.012 * scale, f3[2] - 0.016 * scale),
                (f3[0] - side * 0.006 * scale, f3[1] - 0.004 * scale, f3[2] - 0.034 * scale),
            ],
            base_r=0.0066 * scale, tip_r=0.0009, tile=CUTICLE_DARK, steps=9, ring_n=7,
        )


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_aux_arms(s)
    build_head(s)


def build_torso(s):
    """Segmented iridescent emerald-plum insectoid thorax, high curved cowl, 5-tier chevron
    abdominal carapace, braided scholar sash, and compact brass waist scroll cases."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Dark charcoal-obsidian striated insectoid under-cuticle torso core (athletic V-taper!)
    core_profile = [
        (0.775, 0.122, 0.098),
        (0.845, 0.136, 0.108),
        (0.915, 0.132, 0.106),
        (0.985, 0.126, 0.104),
        (1.065, 0.132, 0.108),
        (1.155, 0.150, 0.118),
        (1.245, 0.172, 0.128),
        (1.335, 0.186, 0.126),
        (1.398, 0.168, 0.110),
        (1.448, 0.108, 0.095),
    ]
    c_rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle anatomical lateral rib-cuticle segmentation along flanks
            flank = (abs(ca) ** 1.6) * max(0.0, 1.0 - abs(z - 1.08) * 3.8)
            rib = 0.0045 * sin((z - 0.92) * 86.0) * flank
            row.append(((rx + rib) * ca, (ry + rib * 0.6) * sa, z))
        c_rows.append(row)
    s.rings(c_rows, CUTICLE_DARK, True, True)

    # 2. High Curved Sculpted Insectoid Chitin Cowl / Collar (SIGNATURE silhouette of SourceCrops/44.jpg!)
    # Sweeps high behind the dark striated neck (z=1.545) and wraps forward around the collarbones!
    cowl_rows = []
    n_cv, n_cu = 16, 36
    for v in np.linspace(0.0, 1.0, n_cv):
        row = []
        for u in np.linspace(0.0, 1.0, n_cu):
            # Angle wraps around back (+Y, ang=pi/2) from front-right (-0.42 rad) to front-left (pi+0.42 rad)
            ang = -0.34 + u * (pi + 0.68)
            ca, sa = cos(ang), sin(ang)
            back_w = max(0.0, sa) ** 0.85
            side_w = abs(ca)
            # Rises dramatically behind neck and slopes gracefully forward to the collarbone notch
            z_low = 1.355 + 0.035 * back_w
            z_high = 1.425 + 0.132 * back_w + 0.038 * side_w
            z = z_low + (z_high - z_low) * v
            flare = 0.028 * (v ** 1.25) * (0.45 + 0.55 * back_w)
            rx = 0.156 - 0.024 * v + flare * (0.75 + 0.25 * side_w)
            ry = 0.118 - 0.006 * v + flare * (0.95 * back_w + 0.25)
            row.append((rx * ca, ry * sa + 0.012 * v * back_w, z))
        cowl_rows.append(row)
    # Build outer plum-iridescent shell & inner dark-cuticle lining so cowl has rich thickness!
    cowl_inner = [
        [(p[0] * 0.91, p[1] * 0.91 - 0.005, p[2] - 0.003) for p in row]
        for row in cowl_rows
    ]
    s.rings(cowl_rows, CHITIN_PLUM, True, False)
    s.rings([row[::-1] for row in cowl_inner], CUTICLE_DARK, True, False)
    # Sculpted iridescent emerald-bronze bevel rim around top edge of cowl
    s.line(cowl_rows[-1], 0.0075, CHITIN_OLIVE_PLATE, n=8)
    s.line([(p[0] * 1.01, p[1] * 1.01, p[2] + 0.003) for p in cowl_rows[-1]], 0.0032, BRASS_BRONZE, n=6)

    # 3. Bold Sculpted Bilateral Pectoral Chitin Breastplates (EXACT 44.jpg chest silhouette!)
    for side in (-1, 1):
        # Main emerald-jade pectoral carapace plate sweeping from central sternum out under cowl/pauldron
        pec_rows = []
        for v in np.linspace(0.0, 1.0, 14):
            row = []
            for u in np.linspace(0.0, 1.0, 16):
                # u=0 at central sternal cleft (x ~ ±0.008), u=1 wrapping around lateral chest
                ang = (-pi * 0.5 + side * (0.06 + u * 1.18))
                ca, sa = cos(ang), sin(ang)
                # Shield contour: dips to a bold V-point near sternum bottom, rises toward collarbone
                z_bot = 1.225 + 0.032 * (u ** 0.85) - 0.018 * sin(pi * u)
                z_top = 1.372 + 0.036 * sin(pi * (u ** 0.8)) - 0.015 * (u ** 2)
                z = z_bot + (z_top - z_bot) * v
                dome = sin(pi * u) ** 0.65 * sin(pi * v) ** 0.65
                rx = 0.168 + 0.022 * v + 0.016 * dome
                ry = 0.132 + 0.012 * v + 0.026 * dome
                row.append((rx * ca, ry * sa - 0.006 * dome, z))
            pec_rows.append(row if side > 0 else row[::-1])
        s.rings(pec_rows, CHITIN_EMERALD, True, False)
        # Beveled plum-bronze carapace border edging each pectoral plate
        s.line(pec_rows[0], 0.0055, CHITIN_PLUM, n=7)
        s.line(pec_rows[-1], 0.0055, CHITIN_PLUM, n=7)
        s.line([r[0] for r in pec_rows], 0.0042, CHITIN_PLUM, n=6)

        # Secondary lower-lateral pectoral wing-plate wrapping under chest toward Aux socket
        _chitin_plate_shell(
            s,
            [
                (side * 0.030, -0.145, 1.210),
                (side * 0.125, -0.118, 1.235),
                (side * 0.185, -0.020, 1.258),
            ],
            half_w_fn=lambda t: 0.032 * (0.65 + 0.35 * sin(pi * t)),
            thick_fn=lambda t: 0.014 * (0.7 + 0.3 * sin(pi * t)),
            out_dir=(side * 0.5, -0.82, -0.15),
            tile=CHITIN_OLIVE_PLATE,
            steps=12, ring_n=10, ridge_amp=0.25,
        )

    # Central sternal bronze-emerald keystone crest between pectoral plates
    s.orb((0.0, -0.152, 1.270), (0.018, 0.014, 0.042), CHITIN_PLUM, 14, 8)
    s.orb((0.0, -0.161, 1.276), (0.009, 0.008, 0.016), BRASS_BRONZE, 12, 6)

    # 4. Five-Tier Overlapping V-Chevron Abdominal Carapace Sternites (EXACT 44.jpg!)
    # Each sternite forms a crisp downward-pointing V-plate tapering smoothly down to the waist/pelvis!
    chevrons = [
        # (z_center, half_span_ang, rx, ry, v_drop, height_band, tile)
        (1.190, 0.92, 0.158, 0.132, 0.042, 0.048, CHITIN_OLIVE_PLATE),
        (1.132, 0.84, 0.146, 0.126, 0.040, 0.046, CHITIN_EMERALD),
        (1.076, 0.78, 0.138, 0.122, 0.038, 0.044, CHITIN_OLIVE_PLATE),
        (1.022, 0.74, 0.134, 0.118, 0.036, 0.042, CHITIN_EMERALD),
        (0.968, 0.72, 0.136, 0.118, 0.034, 0.042, CHITIN_OLIVE_PLATE),
    ]
    for zc, span_a, rx, ry, vdrop, hband, tile_c in chevrons:
        ch_rows = []
        for v in np.linspace(0.0, 1.0, 8):
            row = []
            for u in np.linspace(-1.0, 1.0, 22):
                ang = -pi * 0.5 + u * span_a
                ca, sa = cos(ang), sin(ang)
                # Crisp V-chevron dipping down at centerline (u=0) and sweeping up along flanks
                v_shape = -vdrop * (1.0 - abs(u)) ** 1.15
                z = zc + v_shape + (v - 0.5) * hband * (1.0 - 0.28 * abs(u))
                lip = 0.011 * (1.0 - v * 0.55) * (1.0 - 0.45 * (u * u)) + 0.005 * exp(-((u / 0.22) ** 2))
                row.append(((rx + lip) * ca, (ry + lip) * sa, z))
            ch_rows.append(row)
        s.rings(ch_rows, tile_c, True, False)
        # Crisp dark-plum lower overlap rim under each sternite for deep shadow separation!
        s.line(ch_rows[0], 0.0045, CHITIN_PLUM, n=6)

    # 5. Sculpted V-Pointed Pelvic Carapace Plate & Waist Rim (anchors front scholar tabard cleanly!)
    pelv_rows = []
    for v in np.linspace(0.0, 1.0, 10):
        row = []
        for u in np.linspace(-1.0, 1.0, 24):
            ang = -pi * 0.5 + u * 1.18
            ca, sa = cos(ang), sin(ang)
            v_pt = -0.058 * (1.0 - abs(u)) ** 1.25
            z = 0.905 + v_pt + (v - 0.35) * 0.058 * (1.0 - 0.20 * abs(u))
            bulge = 0.012 * (1.0 - 0.4 * (u * u)) * (0.4 + 0.6 * sin(pi * v))
            row.append(((0.144 + bulge) * ca, (0.118 + bulge) * sa, z))
        pelv_rows.append(row)
    s.rings(pelv_rows, CHITIN_EMERALD, True, False)
    s.line(pelv_rows[-1], 0.0052, CHITIN_PLUM, n=7)
    # Waist tabard clasp brooch in aged bronze
    s.block((0.0, -0.128, 0.902), (0.026, 0.010, 0.020), BRASS_BRONZE, 0.26)
    s.orb((0.0, -0.138, 0.902), (0.008, 0.004, 0.008), CHITIN_EMERALD, 10, 6)

    # 6. Sculpted Dorsal Beetle-Carapace Back Plates & Spinal Ridge (clean silhouette above cape!)
    for idx_b, (zb, rx_b, ry_b, tile_b) in enumerate((
        (1.310, 0.165, 0.134, CHITIN_EMERALD),
        (1.225, 0.155, 0.128, CHITIN_PLUM),
        (1.140, 0.142, 0.120, CHITIN_EMERALD),
        (1.055, 0.134, 0.114, CHITIN_PLUM),
    )):
        b_rows = []
        for v in np.linspace(0.0, 1.0, 6):
            row = []
            for u in np.linspace(-1.0, 1.0, 18):
                ang = pi * 0.5 + u * 0.95
                ca, sa = cos(ang), sin(ang)
                z = zb - 0.024 * (1.0 - abs(u)) + (v - 0.5) * 0.056
                ridge = 0.010 * exp(-((u / 0.25) ** 2))
                row.append(((rx_b + 0.006) * ca, (ry_b + 0.008 + ridge) * sa, z))
            b_rows.append(row)
        s.rings(b_rows, tile_b, True, False)

    # 7. Subtle Braided Scholar Shoulder Sash & Compact Brass Hip Scroll Cases ("The Swarm Scholar")
    # Tasteful braided plum-gold scholar cord sweeping from right shoulder (-X) diagonally to left waist (+X)
    sash_pts = [
        (-0.135, -0.095, 1.385),
        (-0.088, -0.148, 1.305),
        (-0.015, -0.152, 1.195),
        ( 0.068, -0.140, 1.075),
        ( 0.128, -0.096, 0.968),
        ( 0.148, -0.015, 0.935),
        ( 0.135,  0.082, 0.942),
    ]
    _strap_ribbon(s, sash_pts, 0.0125, 0.0046, SCHOLAR_PLUM_CLOTH, edge_tile=BRASS_BRONZE)
    # Small scholar reed-boat insignia clasp on upper sash
    s.orb((-0.098, -0.148, 1.320), (0.013, 0.007, 0.013), BRASS_BRONZE, 14, 8)
    s.orb((-0.098, -0.154, 1.320), (0.0055, 0.003, 0.0055), SIGNAL_GLOW, 10, 6)

    # Compact aged-brass & rolled-vellum scholar scroll cases tucked cleanly at the rear-side hips
    # (clear of primary arms, Aux arms, and thighs!)
    for side in (-1, 1):
        sx = side * 0.144
        sy = 0.056
        sz = 0.935
        a_pt = (sx - side * 0.010, sy - 0.022, sz + 0.036)
        b_pt = (sx + side * 0.012, sy + 0.026, sz - 0.044)
        s.bar(a_pt, b_pt, 0.0185, SCHOLAR_PLUM_CLOTH, 0.0185, n=16)
        # Aged brass end-caps & protruding parchment scroll roll at top
        s.bar(a_pt, tuple(Vector(a_pt).lerp(Vector(b_pt), 0.18)), 0.0205, BRASS_BRONZE, 0.0205, n=16)
        s.bar(tuple(Vector(a_pt).lerp(Vector(b_pt), 0.82)), b_pt, 0.0205, BRASS_BRONZE, 0.0205, n=16)
        top_scroll = tuple(Vector(a_pt) + (Vector(a_pt) - Vector(b_pt)).normalized() * 0.016)
        s.bar(a_pt, top_scroll, 0.0145, SCROLL_PARCHMENT, 0.0135, n=14)


def build_cape(s):
    """Flowing double-sided weathered parchment-ivory scholar mantle/cape with dusky-plum
    interior lining & vellum-gold embroidered hem border.

    Pivot (0, 0.13, 1.38) matches Godot's Chest accessory attachment.
    Hugs smoothly behind the cowl/dorsal carapace (y >= 0.155 at z=1.12 -> ZERO Aux arm clip!)
    and flares dramatically behind the outer thighs/shins like SourceCrops/44.jpg so the warm
    parchment tails frame both sides of the legs in Front view with ZERO leg clipping!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 36, 38
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulder cowl attachment, 1 at flowing mid-shin hem
        # Width flares gracefully from shoulder cowl (0.175) out to dramatic framing tails (0.375)
        half_w = 0.170 + 0.210 * (drop ** 0.82)
        # Depth clears dorsal carapace (y=0.145) AND Aux upper arm (y_back=0.124) AND striding calves!
        y_center = 0.145 + 0.052 * sin(min(1.0, drop * 2.2) * pi * 0.5) + 0.095 * (drop ** 1.15)
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            # Natural organic scholar mantle pleats (4 soft cascading vertical drapery folds)
            pleat_env = (drop ** 1.10) * (0.65 + 0.35 * (1.0 - su * su))
            pleat_y = (
                0.019 * cos(4.0 * pi * su + 0.35 * drop)
                + 0.009 * cos(8.0 * pi * su - 0.5 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(4.0 * pi * su) * pleat_env

            # Signature 44.jpg mantle hem: sweeps gently higher at center-back & dips to graceful pointed
            # outer parchment tails behind the calves!
            hem_arch = 0.095 * exp(-((su / 0.42) ** 2))
            z_hem = 0.335 + hem_arch + 0.012 * cos(6.0 * pi * su)
            z_top = 1.405 - 0.025 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            # Gentle wrap curve around shoulders at top, opening into a broad graceful fan at hem
            wrap_y = -0.058 * (su * su) * (0.35 + 0.65 * v)
            x = half_w * su + pleat_x
            y = y_center + wrap_y + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0068, z + 0.002 * drop))
        # Reverse row order so outward normals point toward +Y (back) on outer parchment face
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=PARCHMENT_CLOTH,
        inner_tile=SCHOLAR_PLUM_CLOTH,
        edge_tile=SCROLL_PARCHMENT,
        edge_radius=0.0038,
    )
    # Embroidered vellum-gold scholar border band running cleanly along the lower hem & side edges
    s.line(outer_rows[2], 0.0046, SCROLL_PARCHMENT, n=6)
    s.line(outer_rows[0], 0.0024, BRASS_BRONZE, n=6)
    s.line([r[0] for r in outer_rows], 0.0034, SCROLL_PARCHMENT, n=6)
    s.line([r[-1] for r in outer_rows], 0.0034, SCROLL_PARCHMENT, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Flowing split central-front weathered parchment scholar tabard / loincloth (EXACT 44.jpg!).

    Flap0 (pivot (-0.095, 0, 0.913)) and Flap1 (pivot (+0.095, 0, 0.913)) each parent to their
    own thigh joint in cantina_walker.gd, so the twin central-front scholar tabard panels swing
    naturally WITH each striding thigh — guaranteeing ZERO thigh/knee clipping across every pose!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # Sculpted hanging front parchment scholar tabard half (meets cleanly near x = ±0.004 at waist,
        # drapes organically down between/in front of the thighs to z = 0.395 with soft linen pleats!)
        n_v, n_u = 26, 16
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # u=0 at inner centerline edge (x ≈ side * 0.003), u=1 at outer tabard edge (x ≈ side * 0.096)
                x_top = side * (0.003 + 0.072 * u)
                x_bot = side * (0.005 + 0.104 * u)
                x = x_top + (x_bot - x_top) * (drop ** 0.92)

                # Soft natural vertical drapery folds (EXACT vertical folds seen in SourceCrops/44.jpg!)
                pleat_env = (drop ** 0.85) * (0.45 + 0.55 * sin(pi * u))
                pleat_y = (-0.009 * cos(2.5 * pi * u + 0.3 * drop) - 0.004 * sin(5.0 * pi * u)) * pleat_env

                # Generous forward clearance (-Y) ahead of thighs & knees (thigh front is y ≈ -0.090)
                # Curves cleanly from waist clasp (y=-0.122) forward to y=-0.146 at lower hem!
                curve_back = 0.020 * (u ** 1.7)
                y = -0.122 - 0.026 * (drop ** 0.85) + curve_back + pleat_y

                # Tapered pointed scholar tabard hem (longest near inner-center u=0.25, sweeping slightly up outside)
                z_hem = 0.395 + 0.056 * (u ** 1.4) + 0.014 * (1.0 - u) * (1.0 - u)
                z_top = 0.892 + 0.018 * u
                z = z_hem + (z_top - z_hem) * v

                o_row.append((x, y, z))
                i_row.append((x, y + 0.0058, z + 0.002 * drop))
            # Outward normal faces -Y (FRONT) for both sides!
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=PARCHMENT_CLOTH,
            inner_tile=SCHOLAR_PLUM_CLOTH,
            edge_tile=SCROLL_PARCHMENT,
            edge_radius=0.0026,
        )
        # Subtle embroidered border trim along outer edge & lower hem of tabard
        s.line([r[-1 if side > 0 else 0] for r in outer_rows], 0.0024, SCROLL_PARCHMENT, n=5)
        s.line(outer_rows[2], 0.0022, BRASS_BRONZE, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Articulated insectoid legs: dark striated under-cuticle, sculpted emerald-jade armored
    thigh plates, faceted bronze-olive knee shields, tapered chitin greaves with rear spurs,
    and grounded 2-forward + 1-rear clawed insectoid scholar feet (z = 0.002)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # Dark charcoal-obsidian insectoid thigh musculature core
        s.form([
            (0.472, 0.052, 0.056),
            (0.560, 0.064, 0.068),
            (0.690, 0.076, 0.080),
            (0.835, 0.082, 0.084),
            (0.918, 0.070, 0.072),
        ], CUTICLE_DARK, 26, x=x)

        # Sculpted iridescent emerald-jade front-outer armored thigh carapace plate (EXACT 44.jpg!)
        th_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.505 + 0.395 * t
            env = sin(pi * max(0.04, t)) ** 0.42
            rx = (0.062 + 0.025 * (t ** 0.72)) * (0.94 + 0.06 * env)
            ry = (0.066 + 0.026 * (t ** 0.72)) * (0.94 + 0.06 * env)
            row = []
            # Wraps from front-inner to outer-rear thigh leaving inner dark cuticle visible
            for u in np.linspace(0.0, 1.0, 16):
                ang = (-pi * 0.68 if side > 0 else -pi * 0.32) + side * u * (pi * 1.12)
                ca, sa = cos(ang), sin(ang)
                ridge = 0.008 * exp(-(((u - 0.38) / 0.24) ** 2)) * env
                row.append((x + (rx + ridge) * ca, (ry + ridge) * sa, z))
            th_rows.append(row if side > 0 else row[::-1])
        s.rings(th_rows, CHITIN_EMERALD, True, False)
        # Plum-bronze armored thigh plate rim
        s.line([r[0] for r in th_rows], 0.0042, CHITIN_PLUM, n=6)
        s.line([r[-1] for r in th_rows], 0.0042, CHITIN_PLUM, n=6)
        s.line(th_rows[-1], 0.0048, CHITIN_PLUM, n=6)

        # Subtle upper-outer hip carapace flange
        s.orb((x + side * 0.056, -0.015, 0.878), (0.036, 0.048, 0.054), CHITIN_PLUM, 14, 10)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Dark articulated knee ball & sleek tapered lower-leg cuticle core
        s.orb((x, 0.0, 0.485), (0.055, 0.060, 0.058), CUTICLE_DARK, 18, 12)
        s.form([
            (0.066, 0.035, 0.040, 0.002),
            (0.145, 0.040, 0.046, 0.012),
            (0.265, 0.050, 0.058, 0.014),
            (0.375, 0.058, 0.066, 0.006),
            (0.465, 0.054, 0.060, 0.000),
        ], CUTICLE_DARK, 24, x=x)

        # Faceted Olive-Bronze Diamond/Pentagonal Knee Carapace Shield (EXACT 44.jpg!)
        diamond_k = [
            (0.0, 1.0), (0.82, 0.34), (0.64, -0.68),
            (0.0, -1.0), (-0.64, -0.68), (-0.82, 0.34),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.052), (1.04, -0.072), (0.80, -0.086), (0.36, -0.094)):
            kp_rows.append([
                (x + 0.048 * rad_s * ux, y_off + 0.014 * (ux * ux), 0.482 + 0.062 * rad_s * uz)
                for ux, uz in diamond_k
            ])
        s.rings(kp_rows, CHITIN_OLIVE_PLATE, False, True)
        s.line(kp_rows[1] + kp_rows[1][:1], 0.0038, CHITIN_PLUM, n=6)

        # Sleek Tapered Iridescent Emerald-Jade Armored Chitin Greave (front + outer calf)
        gr_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.095 + 0.345 * t
            yc = 0.004 + 0.012 * sin(pi * t)
            rx = 0.040 + 0.025 * (t ** 0.78) + 0.006 * sin(pi * t)
            ry = 0.045 + 0.026 * (t ** 0.78) + 0.006 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 16):
                ang = (-pi * 0.85 if side > 0 else -pi * 0.15) + side * u * (pi * 1.32)
                ca, sa = cos(ang), sin(ang)
                shin_crest = 0.009 * exp(-(((u - 0.30) / 0.20) ** 2)) * sin(pi * max(0.05, t))
                row.append((x + (rx + shin_crest) * ca, yc + (ry + shin_crest) * sa, z))
            gr_rows.append(row if side > 0 else row[::-1])
        s.rings(gr_rows, CHITIN_EMERALD, True, False)
        s.line(gr_rows[-1], 0.0042, CHITIN_PLUM, n=6)
        s.line(gr_rows[0], 0.0038, BRASS_BRONZE, n=6)

        # Delicate sculpted insectoid rear-outer tibial spurs along lower calf (matches 44.jpg!)
        for j, (zs, spur_len) in enumerate(((0.205, 0.032), (0.315, 0.028))):
            _curved_taper(
                s,
                [
                    (x + side * 0.038, 0.048, zs),
                    (x + side * (0.048 + spur_len * 0.45), 0.068 + spur_len * 0.35, zs + 0.012),
                    (x + side * (0.052 + spur_len * 0.75), 0.082 + spur_len * 0.55, zs + 0.024),
                ],
                base_r=0.0095 - 0.001 * j, tip_r=0.0012, tile=CHITIN_PLUM, steps=8, ring_n=7,
            )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # Grounded segmented insectoid tarsus + 2 bold forward curved claws + rear spur (EXACT 44.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Segmented ankle-to-tarsus bridge resting solidly down to z = 0.004
        s.form([
            (0.005, 0.042, 0.052, -0.014),
            (0.026, 0.046, 0.056, -0.012),
            (0.052, 0.040, 0.048, -0.004),
            (0.086, 0.036, 0.042,  0.002),
        ], CLAW_CHITIN, 24, x=x)
        # Segmented dorsal olive-bronze tarsal armor bands
        for hz, dyz, rw in ((0.038, -0.026, 0.044), (0.062, -0.012, 0.040)):
            s.orb((x, dyz, hz), (rw, 0.024, 0.015), CHITIN_OLIVE_PLATE, 14, 8)
        # Grounded plantar sole cushion (z = 0.002..0.014)
        s.orb((x, -0.022, 0.009), (0.044, 0.054, 0.007), CUTICLE_DARK, 16, 6)

        # Two bold forward splayed insectoid tarsal toes + curved claws (EXACT 44.jpg silhouette!)
        # Medial toe stays safely clear of centerline x=0 so left/right feet never collide!
        for yaw, length, br in ((-side * 0.34, 0.118, 0.0185), (side * 0.38, 0.124, 0.0190)):
            sx, sy = sin(yaw), -cos(yaw)
            p0 = (x + sx * 0.024, -0.014 + sy * 0.024, 0.030)
            p1 = (x + sx * (length * 0.50), -0.014 + sy * (length * 0.50), 0.025)
            p2 = (x + sx * length, -0.014 + sy * length, 0.015)
            s.line([p0, p1, p2], br, CLAW_CHITIN, br * 0.62, n=12)
            s.orb(p1, (br * 1.04, br * 1.08, br * 0.92), CHITIN_OLIVE_PLATE, 12, 8)
            s.orb((p1[0], p1[1], 0.008), (br * 0.85, br * 0.95, 0.006), CUTICLE_DARK, 10, 6)
            # Curved grounded dark-ivory tarsal claw tip touching z = 0.002
            _curved_taper(
                s,
                [
                    p2,
                    (p2[0] + sx * 0.024, p2[1] + sy * 0.024, 0.016),
                    (p2[0] + sx * 0.044, p2[1] + sy * 0.044, 0.008),
                    (p2[0] + sx * 0.052, p2[1] + sy * 0.052, 0.002),
                ],
                base_r=br * 0.65, tip_r=0.0014, tile=CHITIN_OLIVE_PLATE, steps=10, ring_n=8,
            )

        # Grounded rear balancing tarsal spur/heel claw (angles backward cleanly)
        hx, hy = -side * 0.14, 0.99
        h0 = (x + hx * 0.016, 0.016 + hy * 0.016, 0.030)
        h1 = (x + hx * 0.056, 0.016 + hy * 0.056, 0.018)
        s.line([h0, h1], 0.016, CLAW_CHITIN, 0.011, n=10)
        _curved_taper(
            s,
            [
                h1,
                (h1[0] + hx * 0.024, h1[1] + hy * 0.024, 0.013),
                (h1[0] + hx * 0.040, h1[1] + hy * 0.040, 0.003),
            ],
            base_r=0.0115, tip_r=0.0014, tile=CUTICLE_DARK, steps=8, ring_n=7,
        )


def build_arms(s):
    """Primary articulated insectoid arms (Upper0/1, Fore0/1, Palm0/1, Digits0/1):
    smooth broad domed beetle-shell pauldrons (ZERO spikes!), segmented emerald-chitin
    upper arm, serrated dorsal forearm gauntlet, and 3-digit slender clawed scholar hands."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Dark charcoal-obsidian insectoid under-arm core
        s.form([
            (1.048, 0.038, 0.040),
            (1.135, 0.043, 0.046),
            (1.245, 0.052, 0.055),
            (1.345, 0.060, 0.062),
            (1.390, 0.042, 0.044),
        ], CUTICLE_DARK, 24, x=x)

        # Sculpted iridescent emerald-jade bicep carapace sleeve
        bi_rows = []
        for t in np.linspace(0.0, 1.0, 14):
            z = 1.095 + 0.205 * t
            rx = 0.046 + 0.014 * sin(pi * t)
            ry = 0.049 + 0.014 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 24, endpoint=False):
                ca, sa = cos(a), sin(a)
                out_ridge = 0.006 * max(0.0, side * ca) * sin(pi * t)
                row.append((x + (rx + out_ridge) * ca, ry * sa, z))
            bi_rows.append(row)
        s.rings(bi_rows, CHITIN_EMERALD, True, True)

        # Broad Smooth Sculpted Beetle-Shell Pauldron (EXACT 44.jpg — ZERO cartoon spikes!)
        p_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            row = []
            for a in np.linspace(0.0, tau, 36, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                inward = max(0.0, -side * ca)
                # Sweeps high over shoulder and flares gracefully outward like a beetle wing-case!
                flare_out = 1.0 + 0.28 * outward * (1.0 - t * 0.72) - 0.16 * inward
                r = 0.096 * flare_out * (1.0 - 0.88 * max(0.0, (t - 0.44) / 0.56) ** 1.75)
                z_p = 1.288 + 0.156 * t - 0.056 * outward * (1.0 - t) + 0.018 * inward * (1.0 - t)
                row.append((x + r * ca, 1.06 * r * sa, z_p))
            p_rows.append(row)
        s.rings(p_rows, CHITIN_EMERALD, True, True)
        # Beveled plum-bronze pauldron rim & subtle central carapace seam
        s.line(p_rows[0] + p_rows[0][:1], 0.0060, CHITIN_PLUM, n=8)
        s.line([(p[0], p[1], p[2] - 0.002) for p in p_rows[0] + p_rows[0][:1]], 0.0024, BRASS_BRONZE, n=6)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Dark articulated insectoid elbow ball joint + olive-bronze elbow guard
        s.orb((x, 0.0, 1.058), (0.044, 0.046, 0.046), CUTICLE_DARK, 18, 12)
        s.orb((x + side * 0.016, 0.024, 1.058), (0.032, 0.026, 0.034), CHITIN_OLIVE_PLATE, 14, 8)
        s.form([
            (0.794, 0.032, 0.034),
            (0.875, 0.040, 0.042),
            (0.985, 0.048, 0.050),
            (1.052, 0.042, 0.044),
        ], CUTICLE_DARK, 22, x=x)

        # Tapered Iridescent Emerald-Jade Chitin Forearm Gauntlet (EXACT 44.jpg!)
        fg_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.808 + 0.228 * t
            rx = 0.037 + 0.019 * (t ** 0.72) + 0.005 * sin(pi * t)
            ry = 0.039 + 0.019 * (t ** 0.72) + 0.005 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Crisp outer-dorsal forearm ridge crest
                crest = 0.010 * (max(0.0, side * ca) ** 2.2) * (0.25 + 0.75 * sin(pi * t))
                row.append((x + (rx + crest) * ca, ry * sa, z))
            fg_rows.append(row)
        s.rings(fg_rows, CHITIN_EMERALD, True, True)
        s.line(fg_rows[0] + fg_rows[0][:1], 0.0040, CHITIN_PLUM, n=6)
        s.line(fg_rows[-1] + fg_rows[-1][:1], 0.0045, CHITIN_PLUM, n=6)

        # Signature 3-tooth dorsal chitin serration ridge along outer forearm gauntlet (EXACT 44.jpg!)
        for j in range(3):
            zf = 0.905 + j * 0.038
            _curved_taper(
                s,
                [
                    (x + side * 0.048, 0.008, zf),
                    (x + side * (0.068 + 0.004 * j), 0.014, zf + 0.016),
                    (x + side * (0.076 + 0.005 * j), 0.018, zf + 0.034),
                ],
                base_r=0.0085, tip_r=0.0012, tile=CHITIN_EMERALD if j < 2 else CHITIN_PLUM,
                steps=8, ring_n=7,
            )

        # --- PALM & DIGITS (pivots (±0.232, 0, 0.798) & (±0.232, 0, 0.722)) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        _clawed_hand(s, x, 0.0, 0.798, side, scale=1.0, split_digits=True, k_idx=k)


def build_aux_arms(s):
    """Secondary lower articulated insectoid arms (Aux0/Aux1, pivots (±0.17, 0.01, 1.18)).

    Mounted under Chest in voyager_registry.gd and animated via:
        piece.rotation.x = -.08 * swing - .19 * speech
    Negative rotation.x swings the hanging secondary arms FORWARD & UPWARD during speech,
    coordinating cleanly with the raised primary arms in Bump & Reply!

    Carefully routed with +28mm clearance behind primary upper arm (y_mid=+0.098 vs +0.044)
    and +21mm clearance ahead of the scholar cape (y_cape>=0.145), sweeping out to elbows at
    (±0.328, 0.088, 1.028) and forward-downward to clawed hands at (±0.348, -0.058, 0.828)
    so ALL FOUR CLAWED HANDS are cleanly readable with ZERO clipping in every single pose!
    """
    for k, side in enumerate((-1, 1)):
        # Sculpted thoracic socket collar on Chest before switching to Aux group
        s.group("Chest", (0.0, 0.0, 0.913))
        s.orb((side * 0.144, 0.044, 1.182), (0.036, 0.042, 0.042), CHITIN_PLUM, 16, 10)
        s.orb((side * 0.156, 0.050, 1.178), (0.028, 0.032, 0.032), CUTICLE_DARK, 14, 8)

        s.group("Aux" + str(k), (side * 0.17, 0.01, 1.18))

        p_root = (side * 0.148, 0.050, 1.180)
        p_mid_u = (side * 0.238, 0.100, 1.106)   # Cleanly clears primary upper arm & cape!
        p_elbow = (side * 0.328, 0.086, 1.026)   # Clearly outside primary arm (|x|=0.284)
        p_mid_f = (side * 0.354, 0.016, 0.928)
        p_wrist = (side * 0.348, -0.058, 0.828)

        # 1. Secondary Upper Arm: dark cuticle core + sculpted iridescent emerald-jade upper carapace
        u_pts = [_bezier([p_root, p_mid_u, p_elbow], j / 12.0) for j in range(13)]
        s.line(u_pts, 0.030, CUTICLE_DARK, 0.025, n=14)
        _chitin_plate_shell(
            s, [p_root, p_mid_u, p_elbow],
            half_w_fn=lambda t: 0.031 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.018 * (0.75 + 0.30 * sin(pi * t)),
            out_dir=(side * 0.55, 0.45, 0.70),
            tile=CHITIN_EMERALD,
            steps=14, ring_n=12, ridge_amp=0.22,
        )
        # Small sculpted plum shoulder cap over Aux socket
        s.orb((side * 0.178, 0.068, 1.168), (0.034, 0.034, 0.028), CHITIN_PLUM, 14, 8)

        # 2. Secondary Articulated Elbow Ball & Olive-Bronze Joint Cap
        s.orb(p_elbow, (0.034, 0.036, 0.036), CUTICLE_DARK, 16, 10)
        s.orb((p_elbow[0] + side * 0.012, p_elbow[1] + 0.018, p_elbow[2]),
              (0.024, 0.022, 0.026), CHITIN_OLIVE_PLATE, 12, 8)

        # 3. Secondary Forearm Gauntlet: sleek emerald chitin + 2 delicate dorsal serration spines
        f_pts = [_bezier([p_elbow, p_mid_f, p_wrist], j / 12.0) for j in range(13)]
        s.line(f_pts, 0.028, CUTICLE_DARK, 0.023, n=14)
        _chitin_plate_shell(
            s, [p_elbow, p_mid_f, p_wrist],
            half_w_fn=lambda t: 0.033 * (1.0 - 0.28 * t) * (0.78 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.020 * (1.0 - 0.26 * t) * (0.80 + 0.25 * sin(pi * t)),
            out_dir=(side * 0.86, 0.28, 0.42),
            tile=CHITIN_EMERALD,
            steps=14, ring_n=12, ridge_amp=0.26,
        )
        # Two crisp dorsal serration spines on outer secondary forearm
        for j, tf in enumerate((0.30, 0.54)):
            sp = _bezier([p_elbow, p_mid_f, p_wrist], tf)
            _curved_taper(
                s,
                [
                    (sp.x + side * 0.024, sp.y + 0.008, sp.z),
                    (sp.x + side * 0.044, sp.y + 0.018, sp.z + 0.016),
                    (sp.x + side * 0.052, sp.y + 0.024, sp.z + 0.030),
                ],
                base_r=0.0072, tip_r=0.0010, tile=CHITIN_PLUM, steps=7, ring_n=6,
            )
        # Aged-bronze scholar wrist ring on secondary gauntlet
        s.orb((p_wrist[0], p_wrist[1], p_wrist[2] + 0.008), (0.027, 0.027, 0.008), BRASS_BRONZE, 14, 6)

        # 4. Secondary Three-Digit Slender Clawed Scholar Hand (88% scale, crisp & expressive!)
        _clawed_hand(s, p_wrist[0], p_wrist[1], p_wrist[2], side, scale=0.88, split_digits=False)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_head(s):
    """Sculpted mantis-scholar insectoid head matching SourceCrops/44.jpg:
    dark striated neck, violet-plum cranium with iridescent emerald frontal crest,
    delicate swept curved segmented antennae, HUGE glossy multi-faceted cerulean-cyan
    compound eye domes (hexagonal normal-map cells + subtle Gaze shimmer), segmented
    olive-bronze snout/clypeus, paired curved ivory-bone outer mandibles, and articulated
    speaking lower mandibles/labium in Lips."""
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for Gaze tracking!)

    # 1. Dark Charcoal-Obsidian Striated Insectoid Neck (tucked cleanly into high chitin cowl!)
    neck_rows = []
    for t in np.linspace(0.0, 1.0, 14):
        zn = 1.428 + 0.162 * t
        rx = 0.072 - 0.010 * sin(pi * t) - 0.005 * t
        ry = 0.074 - 0.008 * sin(pi * t) - 0.004 * t
        y_off = 0.008 - 0.018 * t
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Anatomical dark vertical insectoid neck sinews/tendons (exact 44.jpg!)
            tendon = 0.0042 * sin(8.0 * a) * sin(pi * t)
            row.append(((rx + tendon) * ca, y_off + (ry + tendon) * sa, zn))
        neck_rows.append(row)
    s.rings(neck_rows, CUTICLE_DARK, True, True)

    # 2. Sculpted Insectoid Cranium (violet-plum occiput & temples tapering into mantis jaw!)
    cranium_levels = [
        (-0.112, 0.046, 0.062, -0.022),  # Lower chin / throat taper
        (-0.082, 0.066, 0.088, -0.022),  # Tapered lower cheek / mandible base
        (-0.046, 0.086, 0.110, -0.018),  # Sub-orbital cheek contour
        (-0.006, 0.104, 0.128, -0.010),  # Wide orbital line (z ≈ 1.659)
        ( 0.036, 0.110, 0.132, -0.002),  # High brow & temple bulge
        ( 0.074, 0.102, 0.124,  0.008),  # Rounded upper cranium
        ( 0.104, 0.076, 0.096,  0.016),  # Crown dome
        ( 0.122, 0.034, 0.046,  0.020),  # Apex closure
    ]
    c_rows = []
    for dz, rx, ry, y_off in cranium_levels:
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Subtle mantis-like triangular face narrowing below the eyes
            jaw_taper = 1.0 - 0.18 * front_w * max(0.0, (-dz - 0.015) / 0.10)
            brow_ridge = 0.009 * exp(-((dz - 0.044) / 0.022) ** 2) * front_w * (0.4 + 0.6 * abs(ca))
            # Shallow eye-socket indentation so compound eyes sit naturally embedded!
            socket = 0.010 * exp(-((abs(ca) - 0.68) / 0.24) ** 2) * exp(-((dz - 0.002) / 0.044) ** 2) * front_w
            px = rx * jaw_taper * ca
            py = y_off + ry * sa - brow_ridge + socket
            row.append((px, py, z + dz))
        c_rows.append(row)
    s.rings(c_rows, CHITIN_PLUM, True, True)

    # 3. Iridescent Emerald-Jade Central Frontal Crest Plate (EXACT 44.jpg green forehead!)
    crest_rows = []
    for v in np.linspace(0.0, 1.0, 16):
        row = []
        for u in np.linspace(-1.0, 1.0, 16):
            # Runs from between eyes (dz=0.012) up over forehead to crown (dz=0.118)
            dz = 0.012 + 0.106 * v
            w_env = 0.048 * (0.42 + 0.68 * sin(pi * (v ** 0.72)))
            ang = -pi * 0.5 + u * (w_env / 0.110) * 1.45
            ca, sa = cos(ang), sin(ang)
            dome = 0.011 * (1.0 - u * u) * sin(pi * max(0.05, v))
            # Follows cranium contour proud by ~4mm
            rx_c = 0.108 * (1.0 - 0.42 * (v ** 2.2))
            ry_c = 0.132 * (1.0 - 0.34 * (v ** 2.0))
            y_off = -0.010 + 0.028 * v
            row.append((rx_c * ca * 0.96, y_off + (ry_c + 0.006 + dome) * sa, z + dz))
        crest_rows.append(row)
    s.rings(crest_rows, CHITIN_EMERALD, True, False)
    # Three subtle insectoid ocelli (simple forehead light-organs) in aged bronze/olive!
    s.orb((0.0, -0.141, z + 0.046), (0.0065, 0.0045, 0.0065), BRASS_BRONZE, 10, 6)
    for side in (-1, 1):
        s.orb((side * 0.015, -0.137, z + 0.062), (0.0052, 0.0040, 0.0052), BRASS_BRONZE, 10, 6)

    # 4. Delicate Swept Curved Segmented Antennae (EXACT graceful arch of SourceCrops/44.jpg!)
    for side in (-1, 1):
        # Antennal socket scape boss right on upper brow between the compound eyes
        sc0 = (side * 0.022, -0.122, z + 0.054)
        s.orb(sc0, (0.013, 0.013, 0.014), CHITIN_PLUM, 12, 8)
        s.orb((side * 0.025, -0.126, z + 0.060), (0.0095, 0.0095, 0.010), BRASS_BRONZE, 10, 6)

        ant_ctrl = [
            (side * 0.025, -0.124, z + 0.060),
            (side * 0.046, -0.118, z + 0.145),
            (side * 0.092, -0.065, z + 0.212),
            (side * 0.158, -0.010, z + 0.244),
        ]
        ant_pts = [_bezier(ant_ctrl, j / 20.0) for j in range(21)]
        s.line(ant_pts, 0.0072, CLAW_CHITIN, 0.0020, n=10)
        # Fine segmented flagellomere ring beads along the antenna shaft
        for j in (3, 6, 9, 12, 15, 18):
            p = ant_pts[j]
            r_b = 0.0076 * (1.0 - 0.58 * (j / 20.0))
            s.orb(p, (r_b, r_b, r_b), BRASS_BRONZE if j == 3 else CHITIN_OLIVE_PLATE, 9, 6)

    # 5. HUGE MULTI-FACETED IRIDESCENT CERULEAN-CYAN COMPOUND EYES (HERO FEATURE!!)
    # High-resolution smooth oval domes paired with hexagonal ommatidia normal map (COMPOUND_EYE tile 9!)
    for side in (-1, 1):
        # Angled cleanly outward & forward to wrap the upper-sides of the mantis head (EXACT 44.jpg!)
        yaw = side * 0.44
        pitch = -0.10
        roll = side * 0.36  # Tilts upper outer corner up & inner lower corner down toward snout!
        ec = Vector((side * 0.072, -0.100, z + 0.006))

        # Build clean local right-handed frame (right_e x up_e == +fwd) so dome normals face OUTWARD!
        fwd = Vector((sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))).normalized()
        up0 = Vector((0.0, 0.0, 1.0))
        right0 = up0.cross(fwd).normalized()
        up0 = fwd.cross(right0).normalized()
        # Apply roll around fwd so oval tilts expressively like 44.jpg (upper outer corner up!)
        right_e = (right0 * cos(roll) + up0 * sin(roll)).normalized()
        up_e = (-right0 * sin(roll) + up0 * cos(roll)).normalized()

        # Sculpted dark-plum/bronze orbital bezel rim cradling the compound eye into the cranium
        bezel_pts = [
            tuple(ec - fwd * 0.004 + right_e * (0.056 * cos(a)) + up_e * (0.043 * sin(a)))
            for a in np.linspace(0.0, tau, 33)
        ]
        s.line(bezel_pts, 0.0085, CUTICLE_DARK, n=9)
        outer_rim = [
            tuple(ec - fwd * 0.008 + right_e * (0.062 * cos(a)) + up_e * (0.048 * sin(a)))
            for a in np.linspace(0.0, tau, 33)
        ]
        s.line(outer_rim, 0.0065, CHITIN_PLUM, n=8)

        # High-res 32x20 glossy compound-eye dome with clean pole-free spherical UV mapping for hex cells!
        eye_rows = []
        n_lat, n_lon = 18, 32
        for j in range(n_lat + 1):
            # lat from -0.25*pi (embedded socket rim) to +0.49*pi (glossy dome apex)
            lat = -0.18 * pi + (0.67 * pi) * (j / float(n_lat))
            cl, sl = cos(lat), sin(lat)
            row = []
            for m in range(n_lon):
                a = tau * m / n_lon
                ca, sa = cos(a), sin(a)
                # Right-handed outward winding: as m increases, ring goes around +fwd
                p = (
                    ec
                    + right_e * (0.054 * cl * ca)
                    + up_e * (0.041 * cl * sa)
                    + fwd * (0.038 * sl)
                )
                row.append(tuple(p))
            eye_rows.append(row)
        s.rings(eye_rows, COMPOUND_EYE, True, False)

    # 6. SEGMENTED OLIVE-BRONZE CHITIN SNOUT / CLYPEUS + PAIRED CURVED IVORY MANDIBLES (EXACT 44.jpg!)
    # Sculpted 3-tier segmented insectoid clypeus/labrum bridge descending between and below the eyes
    snout_tiers = [
        # (z_bot, z_top, half_w_bot, half_w_top, y_front)
        (z - 0.036, z + 0.008, 0.028, 0.024, -0.146),  # Inter-ocular nasal bridge
        (z - 0.068, z - 0.032, 0.036, 0.031, -0.155),  # Mid clypeus shield
        (z - 0.098, z - 0.064, 0.028, 0.034, -0.154),  # Lower labrum plate
    ]
    for zb, zt, wb, wt, yf in snout_tiers:
        st_rows = []
        for v in np.linspace(0.0, 1.0, 6):
            zs = zb + (zt - zb) * v
            ws = wb + (wt - wb) * v
            bulge = 0.006 * sin(pi * v)
            row = []
            for u in np.linspace(-1.0, 1.0, 14):
                row.append((ws * u, yf - bulge + 0.022 * (u * u), zs))
            st_rows.append(row)
        s.rings(st_rows, CHITIN_OLIVE_PLATE, True, False)
        s.line(st_rows[0], 0.0030, CUTICLE_DARK, n=5)
    # Dark recessed inner oral cavity behind lower labrum & mandibles (visible when Lips opens!)
    s.orb((0.0, -0.130, z - 0.088), (0.026, 0.022, 0.018), CUTICLE_DARK, 14, 8)

    # Iconic Paired Curved Ivory-Bone Outer Mandibles flanking the snout (EXACT 44.jpg!)
    # Sculpted solidly onto Head so they NEVER vanish in the cantina rig and NEVER stretch weirdly!
    for side in (-1, 1):
        # Articulated mandible condyle hinge housing on lower cheek
        s.orb((side * 0.052, -0.118, z - 0.054), (0.018, 0.020, 0.022), CHITIN_PLUM, 12, 8)
        s.orb((side * 0.058, -0.124, z - 0.056), (0.008, 0.008, 0.008), BRASS_BRONZE, 10, 6)

        # Bold, razor-clean downward-and-inward curving ivory mandible tusk
        _curved_taper(
            s,
            [
                (side * 0.048, -0.126, z - 0.054),
                (side * 0.052, -0.152, z - 0.082),
                (side * 0.042, -0.160, z - 0.110),
                (side * 0.026, -0.154, z - 0.132),
            ],
            base_r=0.0155, tip_r=0.0014, tile=IVORY_MANDIBLE,
            steps=14, ring_n=10, flat_x=0.72, ridge_z=1.18,
        )
        # Subtle inner chitin serration tooth on the mandible
        _curved_taper(
            s,
            [
                (side * 0.042, -0.148, z - 0.086),
                (side * 0.030, -0.152, z - 0.094),
                (side * 0.022, -0.150, z - 0.100),
            ],
            base_r=0.0055, tip_r=0.0010, tile=CHITIN_OLIVE_PLATE, steps=6, ring_n=6,
        )

    # 7. SUBTLE TRACKING COMPOUND-EYE SHIMMER CATCHLIGHT (Gaze group, exact pivot Z = 1.665!)
    # Gives a crisp, living specular highlight glide across the faceted cerulean compound eyes!
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        yaw = side * 0.44
        pitch = -0.10
        roll = side * 0.36
        ec = Vector((side * 0.072, -0.100, EYE_Z + 0.006))
        fwd = Vector((sin(yaw) * cos(pitch), -cos(yaw) * cos(pitch), sin(pitch))).normalized()
        up0 = Vector((0.0, 0.0, 1.0))
        right0 = up0.cross(fwd).normalized()
        up0 = fwd.cross(right0).normalized()
        right_e = (right0 * cos(roll) + up0 * sin(roll)).normalized()
        up_e = (-right0 * sin(roll) + up0 * cos(roll)).normalized()
        # Subtle curved specular sheen bead perched gracefully on the upper-inner facet dome
        glint_p = ec + fwd * 0.0365 - right_e * (side * 0.010) + up_e * 0.012
        s.orb(glint_p, (0.0065, 0.0022, 0.0042), SIGNAL_GLOW, 10, 6)

    # 8. ARTICULATED SPEAKING LOWER INNER MANDIBLES & LABIUM (Lips group, pivot Z = 1.592!)
    # At speech=0 (scale.y=1.0), tucks cleanly between the outer ivory tusks.
    # At speech>0 (Reply), Lips scales vertically (1 + speech*1.35), visibly opening & articulating
    # Xylos's lower insectoid mouthparts & inner mandible pincers!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    # Lower segmented chitin labium chin-plate (dz = -0.006..-0.022 below pivot)
    s.form([
        (LIPS_PIVOT_Z - 0.022, 0.020, 0.016, -0.140),
        (LIPS_PIVOT_Z - 0.014, 0.025, 0.018, -0.146),
        (LIPS_PIVOT_Z - 0.006, 0.022, 0.016, -0.144),
    ], CHITIN_OLIVE_PLATE, 18)
    # Paired articulated inner maxilla/labial palps curving inward beneath the labrum
    for side in (-1, 1):
        _curved_taper(
            s,
            [
                (side * 0.024, -0.144, LIPS_PIVOT_Z - 0.007),
                (side * 0.022, -0.156, LIPS_PIVOT_Z - 0.014),
                (side * 0.010, -0.158, LIPS_PIVOT_Z - 0.021),
            ],
            base_r=0.0068, tip_r=0.0012, tile=IVORY_MANDIBLE, steps=8, ring_n=7,
        )

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape (scholar mantle) and Flap0/Flap1
    (split central-front parchment scholar tabard).

    Top attachment edges stay C1-pinned (zero seam tear), Cape billows gracefully backward (+Y)
    and outward, and Flap0/Flap1 flare cleanly FORWARD (-Y) and slightly outward during stride
    so thighs & knees NEVER clip through the parchment tabard!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)
    x = rest[:, 0]

    if group == "Cape":
        # Flowing scholar mantle: buoyant backward wind-billow (+Y in Blender) + soft linen ripple
        wave_a = np.sin(x * 13.0 + t * 5.2) * 0.018 * pin
        wave_b = np.cos(x * 21.0 - t * 3.8) * 0.007 * pin
        dy = 0.148 * pin + 0.032 * (t ** 2) * np.cos(x * 7.5) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.010 * np.cos(x * 10.0 + t * 4.5) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.007 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep (+X) with delicate hem flutter
        sx = 0.118 * pin * (0.74 + 0.26 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 10.0 + t * 4.4) + 0.016 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split central-front parchment scholar tabard):
        # Flare cleanly FORWARD (-Y) and gently outward so striding knees have massive clearance!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(x * 16.0 + t * 4.8) * 0.006 * pin
        dx = side * 0.018 * pin + ripple * 0.35
        dy = -0.044 * pin + ripple * 0.55
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.034 * pin * (0.78 + 0.22 * np.cos(t * 3.6))
        sy = -0.014 * pin + 0.010 * pin * np.sin(x * 12.0 + t * 4.0)
        sz = 0.009 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
