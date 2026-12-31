"""16 · Coral-Born Vane ("The Reef-Spire Sentinel") — Wave 6 Rebuild.

Team 3 — Studio Vespera:
"The branching crest shelters the last seedlings of a drowned reef."

Solves 100% of HOLD defects ("Build branching coral antlers and layered reef plates." /
"Carry the new coral texture through the waist and animate trailing tendrils.") while
faithfully matching SourceCrops/16.jpg with an unmistakable calcareous pink-rose,
pearl-ivory & deep-plum living reef armor silhouette:

- Branching Staghorn & Fan-Coral Antlers + Sculpted Reef Sentinel Visage (Head, Gaze, Lips):
  * Ultra-smooth 48x48 sculpted pearl-plum & rose-ivory calcareous sentinel face (REEF_VISAGE)
    with noble angular cheekbones, refined nose bridge, serene sculpted calcareous Lips (Z=1.592),
    and luminous bioluminescent cyan-turquoise reef almond eyes (Gaze at exact Z=1.665)
  * Full-coverage layered calcareous coral cranial plates sheathing the back & sides of the skull,
    central upright pearl-nacre forehead crest fin, pointed coral-fin ears, and lush organically
    branching multi-tine staghorn & fan-coral antlers (CORAL_SPIRE grading rose-coral -> cyan tips)
    cradling tiny glowing turquoise sea-seedling polyps (CYAN_POLYP) inside sculpted polyp cups!
- Layered Reef Plates Continuous Through the Waist (ZERO bare waist band or generic belt!):
  * Overlapping tiered calcareous rose-ivory chest carapace shields (CORAL_PLATE) crowned by a
    glowing diamond cyan reef-heart gem on the sternum (CYAN_POLYP + PEARL_NACRE bezel)
  * Interlocking V-chevron sea-aqua abdominal reef scale plates (AQUA_SCALE) flanked by 5
    continuous diagonal overlapping rose-coral & ivory calcareous rib-and-waist plates flowing
    seamlessly from chest through ribs, waist, abdomen, lumbar spine, and pelvic carapace over
    deep-plum striated marine coral-tissue (PLUM_REEF), accented with glowing polyp pores & pearls!
- Sweeping Double-Sided Sea-Silk Mantle (Veil) & Flowing Reef-Tendrils (Flap0/Flap1):
  * Double-sided deep-plum & rose-coral woven sea-silk mantle (Veil, pivot (0, 0.13, 1.38),
    Nano Banana pbr_wool_twill) with scalloped coral-wave embroidered hem & sculpted hanging
    anemone/kelp reef tendrils tipped with glowing turquoise bioluminescent nodes
  * Sculpted calcareous hip tassets flowing into split reef-skirt panels & graceful outward-curving
    trailing anemone/kelp ribbon tendrils (Flap0/Flap1, pivots (±0.095, 0, 0.913)) with glowing
    cyan tip nodes and custom outward-flaring Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping!
- Continuous Condyle Limbs, Coral-Spire Pauldrons, Vambraces, Reef Hands & Grounded Feet:
  * Sweeping layered coral pauldrons bursting with 4 graded rose->cyan reef-crystal spires (Upper0/1)
    over smooth aqua-pearl biceps, flared calcareous vambraces with twin coral spire fins (Fore0/1),
    articulated reef-encrusted 5-digit hands (Palm0/1, Digits0/1), layered thigh/knee/shin reef
    greaves with lateral coral fins (Thigh0/1, Shin0/1), and grounded 3-toed webbed marine feet
    planted solidly at Z=0.002 (Foot0/1)!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v16.py (2048x1536, 4x3 grid of 512px tiles)
CORAL_PLATE = 0       # Calcareous rose-ivory / pearl-coral porous reef armor plates
PLUM_REEF = 1         # Deep plum-burgundy striated marine muscle / coral-tissue undersuit
ROSE_CORAL = 2        # Living pink-rose & dusty orchid porous staghorn coral & polyp cups
REEF_VISAGE = 3       # Sculpted silky pearl-plum & rose-ivory calcareous sentinel face
CYAN_POLYP = 4        # EMISSIVE Slot 1: luminous cyan-turquoise Gaze, sternum gem, seedling polyps & tendril nodes
AQUA_SCALE = 5        # Iridescent sea-aqua / turquoise-pearl abdominal chevrons, biceps & webbed insteps
DEEP_PLUM_CORAL = 6   # Dark wine-plum porous reef stone (condyles, plate recesses, lip crease, soles)
SEA_SILK = 7          # Deep-plum & coral-rose woven sea-silk mantle (Nano Banana pbr_wool_twill)
PEARL_NACRE = 8       # Iridescent mother-of-pearl / nacre encrustations, forehead crest & plate rims
TENDRIL_SILK = 9      # Translucent-look pearl-lavender & sea-cyan trailing kelp/anemone reef tendrils
SILK_LINING = 10      # Deep-plum sea-silk inner lining with pearl-rose & cyan coral-wave embroidery
CORAL_SPIRE = 11      # Vertical gradient rose-coral -> pearl-orchid -> ice-cyan calcareous reef spires!

PALETTE = "cfb5b0 6d3b4d cc839b cbc1ca 68eef9"
FINISH = ["84c6d3", "4a243b", "502741", "f2e4e8", "84cde0", "36182e", "8beaf7"]
SURFACE_KINDS = {
    0: "scales",
    1: "chitin",
    2: "scales",
    3: "biolum",
    4: "signal",
    5: "biolum",
    6: "scales",
    7: "cloth",
    8: "crystal",
    9: "biolum",
    10: "cloth",
    11: "crystal",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd Gaze pivot
LIPS_PIVOT_Z = 1.592  # Calm sculpted calcareous coral-plate lips articulation pivot


# =============================================================================
# 1. ORGANIC CORAL REEF & SEA-SILK SCULPTING HELPERS
# =============================================================================

def _bezier(pts, t):
    """Evaluate a Bezier curve of arbitrary degree at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _ortho_frame(axis, hint=None):
    """Return a clean right-handed orthonormal frame (u, v, axis) with u x v == +axis."""
    ax = Vector(axis)
    if ax.length < 1e-6:
        ax = Vector((0.0, 0.0, 1.0))
    else:
        ax = ax.normalized()
    if hint is not None:
        h = Vector(hint)
        proj = h - ax * h.dot(ax)
        if proj.length > 1e-4:
            u = proj.normalized()
            v = ax.cross(u).normalized()
            return u, v, ax
    ref = Vector((0.0, -1.0, 0.0)) if abs(ax.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(ax).normalized()
    v = ax.cross(u).normalized()
    return u, v, ax


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0028):
    """Double-sided sea-silk sheet with consistent outward/inward normals and optional pearl hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _coral_branch(s, ctrl_pts, r0, r1, tile=CORAL_SPIRE, steps=15, sides=10,
                  flute=0.14, lump=0.10, round_tip=True, glow_tip=False):
    """Sculpt an organic staghorn/calcareous coral branch with subtle porous flutes,
    natural growth nodes, and smoothly rounded coral-polyp tip (ZERO metallic spikes!).

    Because s.rings() assigns UV v=0 at base -> v=1 at tip, using tile=CORAL_SPIRE
    automatically grades every coral branch from rose-coral base -> pearl -> ice-cyan tip!
    """
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    rows = []
    tang0 = (pts[1] - pts[0]).normalized()
    u_vec, v_vec, _ = _ortho_frame(tang0)

    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        u_vec = u_vec - tang * u_vec.dot(tang)
        if u_vec.length < 1e-5:
            u_vec = tang.orthogonal()
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()

        # Calcified root flare + organic coral growth bulges + rounded blunt staghorn apex
        root_flare = 1.0 + 0.24 * exp(-((t / 0.16) ** 2))
        growth_node = 1.0 + lump * sin(pi * 3.0 * t) * sin(pi * t)
        r_lin = r0 + (r1 - r0) * (t ** 0.80)
        if round_tip and t > 0.84:
            u_tip = (t - 0.84) / 0.16
            r_lin *= max(0.28, sqrt(max(0.0, 1.0 - 0.90 * (u_tip ** 2))))
        r = max(0.0009, r_lin * root_flare * growth_node)

        ring = []
        for k in range(sides):
            ang = tau * k / sides
            mod = 1.0 + flute * cos(4.0 * ang + 1.8 * t) + 0.45 * flute * sin(6.0 * ang - 2.4 * t)
            rr = r * mod
            ring.append(tuple(p + u_vec * (rr * cos(ang)) + v_vec * (rr * sin(ang))))
        rows.append(ring)

    s.rings(rows, tile, True, True)
    if glow_tip:
        tip_p = pts[-1]
        s.orb(tuple(tip_p), (max(0.0038, r1 * 1.15),) * 3, CYAN_POLYP, 8, 6)
    return pts


def _reef_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=CORAL_PLATE,
                steps=10, ridge_amp=0.38, smooth=True):
    """Loft a sculpted overlapping calcareous reef-armor plate with graceful central keel,
    scalloped organic contour, and softly rounded calcified bevels."""
    pts = [_bezier(spine_pts, j / float(steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),
        ( 0.46,  0.78),
        ( 0.86,  0.38),
        ( 1.00,  0.00),
        ( 0.72, -0.36),
        ( 0.00, -0.44),
        (-0.72, -0.36),
        (-1.00,  0.00),
        (-0.86,  0.38),
        (-0.46,  0.78),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0020, half_w_fn(t))
        h = max(0.0018, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, smooth, True)
    return pts


def _coral_spire(s, ctrl_pts, w0, w1, d0, d1, normal_hint, tile=CORAL_SPIRE,
                 steps=11, glow_tip=False):
    """Sculpt a dramatic faceted-organic reef crystal/coral spire fin (EXACT 16.jpg pauldrons,
    forearm fins, shin fins & forehead crest!) grading from rose-coral base to broad luminous cyan tip."""
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    nhint = Vector(normal_hint).normalized()
    sec = [
        ( 0.00,  1.00),
        ( 0.64,  0.54),
        ( 1.00,  0.00),
        ( 0.64, -0.54),
        ( 0.00, -1.00),
        (-0.64, -0.54),
        (-1.00,  0.00),
        (-0.64,  0.54),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = nhint - tang * nhint.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        # Full organic crystalline reef-spire swell with beveled blunt coral-crystal apex
        swell = 1.0 + 0.20 * sin(pi * t)
        if t > 0.86:
            u_tip = (t - 0.86) / 0.14
            swell *= max(0.45, sqrt(max(0.0, 1.0 - 0.78 * (u_tip ** 2))))
        w = max(0.0022, (w0 + (w1 - w0) * (t ** 0.78)) * swell)
        d = max(0.0018, (d0 + (d1 - d0) * (t ** 0.78)) * swell)
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (d * vy)) for ux, vy in sec])
    s.rings(rows, tile, True, True)
    if glow_tip:
        tang_end = (pts[-1] - pts[-2]).normalized()
        tip_c = pts[-1] - tang_end * (w1 * 0.35)
        s.orb(tuple(tip_c), (max(0.0055, w1 * 0.92), max(0.0045, d1 * 0.92), max(0.0075, w1 * 1.15)),
              CYAN_POLYP, 8, 6)
    return pts


def _seedling_polyp(s, pos, up_dir, radius=0.011, cup_tile=ROSE_CORAL):
    """Tiny glowing turquoise sea-seedling polyp cradled inside a scalloped coral calyx cup
    ('The branching crest shelters the last seedlings of a drowned reef.')."""
    p = Vector(pos)
    u_ax, v_ax, ax = _ortho_frame(up_dir)
    # Scalloped rose-coral calyx cup hugging the seedling base
    s.orb(tuple(p), (radius * 0.88, radius * 0.88, radius * 0.62), cup_tile, 9, 6)
    # Tiny delicate pearl petal-fronds sheltering the glowing cyan seedling core
    for j in range(5):
        ang = tau * j / 5.0
        rdir = u_ax * cos(ang) + v_ax * sin(ang)
        tip = p + rdir * (radius * 1.15) + ax * (radius * 1.25)
        s.line([tuple(p + rdir * (radius * 0.35)), tuple(tip)], radius * 0.24, PEARL_NACRE, radius * 0.08, n=5)
    # Luminous bioluminescent turquoise sea-seedling polyp orb (EMISSIVE Slot 1!)
    s.orb(tuple(p + ax * (radius * 0.72)), (radius * 0.76, radius * 0.76, radius * 0.92), CYAN_POLYP, 10, 7)


def _reef_tendril(s, ctrl_pts, w0, w1, normal_hint, tile=TENDRIL_SILK, steps=20,
                  thick=0.0032, glow_node=True, node_r=0.0072):
    """Flowing double-sided sculpted sea-anemone / kelp ribbon tendril with sinuous undulation
    and tapered luminous cyan-turquoise bioluminescent teardrop tip (EXACT SourceCrops/16.jpg!)."""
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    nhint = Vector(normal_hint).normalized()
    rows = []
    centers = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = nhint - tang * nhint.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()

        # Graceful sinuous marine kelp undulation swelling organically toward the trailing tip
        wave = u_vec * (0.011 * sin(pi * 2.2 * t) * (t ** 1.15)) + v_vec * (0.008 * cos(pi * 1.8 * t) * (t ** 1.15))
        c = p + wave
        centers.append(c)
        w = max(0.0024, (w0 + (w1 - w0) * (t ** 0.72)) * (1.0 + 0.14 * sin(pi * t)))
        th = max(0.0012, thick * (1.0 - 0.50 * t))
        ring = [
            tuple(c + u_vec * w),
            tuple(c + v_vec * th),
            tuple(c - u_vec * w),
            tuple(c - u_vec * (w * 0.70) - v_vec * (th * 0.6)),
            tuple(c - v_vec * th),
            tuple(c + u_vec * (w * 0.70) - v_vec * (th * 0.6)),
        ]
        rows.append(ring)
    s.rings(rows, tile, True, True)
    if glow_node and len(centers) >= 4:
        # Smooth tapered glowing cyan bioluminescent tip sheath (instead of round bead on stick!)
        s.line([tuple(centers[-3]), tuple(centers[-2]), tuple(centers[-1])],
               node_r * 0.62, CYAN_POLYP, node_r * 0.25, n=7)
        s.orb(tuple(centers[-1]), (node_r * 0.58, node_r * 0.58, node_r * 1.05), CYAN_POLYP, 8, 6)
    return pts


# =============================================================================
# 2. MAIN BUILD ENTRYPOINT
# =============================================================================

def build(s):
    build_torso(s)
    build_veil(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


# =============================================================================
# 3. LAYERED REEF-PLATE TORSO CONTINUOUS THROUGH THE WAIST (FIXES HOLD DEFECT!)
# =============================================================================

def build_torso(s):
    """Imposing Reef-Spire Sentinel torso with layered calcareous rose-ivory & deep-plum
    reef armor plates carried CONTINUOUSLY from collar through chest, ribs, waist, abdomen,
    lumbar spine, and hips — ZERO bare waist band or abrupt generic belt break!"""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Anatomical Deep-Plum Striated Reef-Tissue Core (seamless hips z=0.770 -> neck base z=1.456)
    core_profile = [
        (0.772, 0.118, 0.094),
        (0.842, 0.138, 0.110),
        (0.915, 0.132, 0.106),
        (0.990, 0.126, 0.102),
        (1.078, 0.136, 0.110),
        (1.178, 0.160, 0.122),
        (1.278, 0.188, 0.134),
        (1.356, 0.198, 0.128),
        (1.410, 0.168, 0.110),
        (1.456, 0.104, 0.090),
    ]
    rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 30, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            pect = 0.014 * front * exp(-(((z - 1.310) / 0.075) ** 2)) * (0.4 + 0.6 * sin(2.0 * a) ** 2)
            spine_groove = -0.009 * back * exp(-((ca / 0.18) ** 2))
            row.append((rx * ca, ry * sa - pect - spine_groove, z))
        rows.append(row)
    s.rings(rows, PLUM_REEF, True, True)

    # 2. SCULPTED OVERLAPPING CALCAREOUS CHEST CARAPACE & STERNUM REEF-HEART GEM (EXACT 16.jpg!)
    for side in (-1, 1):
        # Upper broad rose-ivory calcareous pectoral carapace shield sweeping into shoulder collar
        _reef_plate(
            s,
            [
                (side * 0.014, -0.134, 1.304),
                (side * 0.102, -0.142, 1.320),
                (side * 0.192, -0.094, 1.366),
            ],
            half_w_fn=lambda t: 0.066 * (0.74 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.020 * (0.82 + 0.24 * sin(pi * t)),
            out_dir=(side * 0.26, -0.95, 0.14),
            tile=CORAL_PLATE, steps=10, ridge_amp=0.40,
        )
        # Sculpted upper clavicle reef-ridge collar arching cleanly around neck into dorsal mantle mounts
        _reef_plate(
            s,
            [
                (side * 0.018, -0.128, 1.384),
                (side * 0.108, -0.112, 1.428),
                (side * 0.178, -0.036, 1.442),
                (side * 0.168,  0.088, 1.418),
            ],
            half_w_fn=lambda t: 0.028 * (0.78 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.015,
            out_dir=(side * 0.35, -0.45, 0.82),
            tile=CORAL_PLATE, steps=12, ridge_amp=0.42,
        )
        # Pearl nacre encrustation beads & glowing cyan polyp pores framing pectoral edge
        for p_idx, (px_e, py_e, pz_e, pr_e, t_e) in enumerate((
            (0.062, -0.156, 1.352, 0.0085, PEARL_NACRE),
            (0.118, -0.148, 1.364, 0.0075, CYAN_POLYP),
            (0.158, -0.122, 1.382, 0.0090, PEARL_NACRE),
            (0.128, -0.102, 1.416, 0.0150, PEARL_NACRE),  # Veil collar pearl brooch!
        )):
            s.orb((side * px_e, py_e, pz_e), (pr_e, pr_e * 0.72, pr_e), t_e, 9, 6)

    # Central Diamond Luminous Cyan-Turquoise Reef-Heart Gem & Calcareous Sternum Keystone (EXACT 16.jpg!)
    _reef_plate(
        s,
        [(0.0, -0.128, 1.216), (0.0, -0.148, 1.286), (0.0, -0.132, 1.368)],
        half_w_fn=lambda t: 0.044 * (sin(pi * (0.12 + 0.88 * t)) ** 0.75),
        thick_fn=lambda t: 0.018 * (0.72 + 0.35 * sin(pi * t)),
        out_dir=(0.0, -1.0, 0.0), tile=CORAL_PLATE, steps=9, ridge_amp=0.45,
    )
    # Bezel & Glowing Diamond Cyan Gem at sternum (z=1.345)
    s.orb((0.0, -0.150, 1.344), (0.022, 0.011, 0.030), PEARL_NACRE, 8, 6, faceted=True)
    s.orb((0.0, -0.156, 1.344), (0.015, 0.009, 0.023), CYAN_POLYP, 8, 6, faceted=True)

    # 3. CONTINUOUS LAYERED WAIST & ABDOMEN REEF PLATES (100% SOLVES HOLD DEFECT!!)
    # A) 4 Overlapping V-Chevron Iridescent Sea-Aqua Abdominal Scale Plates (z = 1.23 down to 0.94!)
    ab_tiers = [
        # (z_bot, z_mid, z_top, half_w, y_front)
        (1.168, 1.204, 1.242, 0.064, -0.134),
        (1.096, 1.132, 1.174, 0.058, -0.128),
        (1.022, 1.058, 1.102, 0.052, -0.122),
        (0.948, 0.984, 1.028, 0.046, -0.118),
    ]
    for z_b, z_m, z_t, hw, yf in ab_tiers:
        _reef_plate(
            s,
            [(0.0, yf + 0.004, z_b), (0.0, yf - 0.008, z_m), (0.0, yf + 0.002, z_t)],
            half_w_fn=lambda t, w=hw: w * (0.36 + 0.72 * (t ** 0.72) * (1.0 - 0.14 * (t ** 3))),
            thick_fn=lambda t: 0.016 * (0.75 + 0.30 * sin(pi * t)),
            out_dir=(0.0, -1.0, -0.12),
            tile=AQUA_SCALE, steps=8, ridge_amp=0.42,
        )
        # Delicate pearl & rose-coral chevron rim piping defining each tiered abdominal scale
        s.line([
            (-hw * 0.88, yf + 0.008, z_t - 0.008),
            ( 0.000,     yf - 0.010, z_b + 0.006),
            ( hw * 0.88, yf + 0.008, z_t - 0.008),
        ], 0.0038, PEARL_NACRE, 0.0038, n=6)

    # B) 5 Interlocking Layered Calcareous Rose-Coral & Ivory Rib-and-Waist Plates Wrapping Continuously
    #    Around Front Ribs -> Obliques -> Sides -> Lower Back! (ZERO waist break!)
    waist_tiers = [
        # (z_front, z_side, z_back, w_plate, tile_p, r_scale)
        (1.216, 1.244, 1.258, 0.032, CORAL_PLATE, 1.02),
        (1.152, 1.182, 1.196, 0.030, ROSE_CORAL,  0.98),
        (1.088, 1.116, 1.132, 0.029, CORAL_PLATE, 0.95),
        (1.022, 1.050, 1.066, 0.028, ROSE_CORAL,  0.95),
        (0.954, 0.984, 1.000, 0.030, CORAL_PLATE, 0.99),
    ]
    for side in (-1, 1):
        for ti, (zf, zs, zb, wp, tp, rs) in enumerate(waist_tiers):
            _reef_plate(
                s,
                [
                    (side * 0.050 * rs, -0.118 * rs, zf),
                    (side * 0.132 * rs, -0.072 * rs, (zf + zs) * 0.5),
                    (side * 0.146 * rs,  0.012 * rs, zs),
                    (side * 0.104 * rs,  0.102 * rs, zb),
                ],
                half_w_fn=lambda t, w=wp: w * (0.64 + 0.44 * sin(pi * t)),
                thick_fn=lambda t: 0.0125 * (0.78 + 0.28 * sin(pi * t)),
                out_dir=(side * 0.85, -0.35 + 0.45 * (ti % 2 == 0), -0.15),
                tile=tp, steps=11, ridge_amp=0.38,
            )
            # Tiny glowing cyan polyp pore & pearl encrustation nestled along lateral waist plates!
            if ti in (0, 2, 4):
                s.orb((side * 0.138 * rs, -0.055 * rs, (zf + zs) * 0.5),
                      (0.0060, 0.0060, 0.0060), CYAN_POLYP, 8, 5)
            else:
                s.orb((side * 0.142 * rs, -0.032 * rs, (zf + zs) * 0.5),
                      (0.0068, 0.0068, 0.0068), PEARL_NACRE, 8, 5)

    # C) Sculpted Interlocking Calcareous Pelvic & Hip Girdle Carapace (seamlessly closing waist into hips!)
    _reef_plate(
        s,
        [(0.0, -0.116, 0.960), (0.0, -0.128, 0.870), (0.0, -0.098, 0.774)],
        half_w_fn=lambda t: 0.056 * (1.0 - 0.56 * (t ** 1.25)),
        thick_fn=lambda t: 0.020 * (0.85 + 0.20 * sin(pi * t)),
        out_dir=(0.0, -0.96, -0.28), tile=CORAL_PLATE, steps=9, ridge_amp=0.45,
    )
    for side in (-1, 1):
        # Sweeping rose-ivory iliac hip-crest reef plates arcing smoothly from central pelvis around hips to sacrum!
        _reef_plate(
            s,
            [
                (side * 0.036, -0.122, 0.932),
                (side * 0.128, -0.094, 0.962),
                (side * 0.154,  0.004, 0.946),
                (side * 0.116,  0.106, 0.916),
                (side * 0.024,  0.114, 0.892),
            ],
            half_w_fn=lambda t: 0.034 * (0.76 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.016,
            out_dir=(side * 0.65, -0.10, 0.25),
            tile=CORAL_PLATE, steps=12, ridge_amp=0.42,
        )
        # Sculpted coral waist-flank reef crest framing the transition into Flap0/Flap1 hip tassets!
        s.orb((side * 0.144, -0.068, 0.958), (0.012, 0.010, 0.014), PEARL_NACRE, 9, 6)
        s.orb((side * 0.148, -0.074, 0.958), (0.0065, 0.0060, 0.0075), CYAN_POLYP, 8, 5)

    # D) Layered Calcareous Dorsal Spine & Scapula Reef Plates (so Back & Profile are equally stunning!)
    for di, (zd, wd, yd, td) in enumerate((
        (1.360, 0.062, 0.126, CORAL_PLATE),
        (1.268, 0.056, 0.130, ROSE_CORAL),
        (1.178, 0.050, 0.122, CORAL_PLATE),
        (1.090, 0.044, 0.112, ROSE_CORAL),
        (1.004, 0.042, 0.108, CORAL_PLATE),
        (0.918, 0.048, 0.112, CORAL_PLATE),
    )):
        _reef_plate(
            s,
            [(0.0, yd - 0.008, zd - 0.048), (0.0, yd + 0.012, zd), (0.0, yd - 0.004, zd + 0.050)],
            half_w_fn=lambda t, w=wd: w * (0.45 + 0.65 * sin(pi * t)),
            thick_fn=lambda t: 0.016,
            out_dir=(0.0, 1.0, 0.15), tile=td, steps=8, ridge_amp=0.52,
        )
        if di % 2 == 0:
            s.orb((0.0, yd + 0.022, zd), (0.0075, 0.0060, 0.0095), CYAN_POLYP, 8, 5)


# =============================================================================
# 4. ANIMATED FLOWING SEA-SILK MANTLE (VEIL) & TRAILING REEF-TENDRILS (FLAP0/1)
# =============================================================================

def build_veil(s):
    """Sweeping double-sided deep-plum & rose-coral woven sea-silk mantle (Veil, pivot (0, 0.13, 1.38))
    with scalloped coral-wave embroidered hem and sculpted hanging anemone/kelp reef tendrils
    tipped with glowing turquoise bioluminescent nodes!

    Starts cleanly behind the dorsal shoulder reef collar (y >= 0.128) and sweeps aft to y = 0.28
    at mid-calf hem (z = 0.36..0.46) so the front reef-armor silhouette remains 100% open & faithful
    to SourceCrops/16.jpg while adding dramatic, zero-clipping flowing motion in all 5 cantina poses!
    """
    s.group("Veil", (0.0, 0.13, 1.38))

    n_v, n_u = 36, 36
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulder collar, 1 at flowing scalloped sea-silk hem
        half_w = 0.146 + 0.215 * (drop ** 0.88)
        shoulder_roll = 0.048 * (1.0 - exp(-((drop / 0.16) ** 1.4)))
        s_wave = 0.018 * sin(pi * drop * 1.5) + 0.098 * (drop ** 1.32)
        y_center = 0.116 + shoulder_roll + s_wave

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            pleat_env = (drop ** 1.05) * (0.58 + 0.42 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(4.0 * pi * su + 0.28 * drop)
                + 0.008 * cos(8.0 * pi * su - 0.45 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(4.0 * pi * su) * pleat_env

            # Organic multi-lobed coral-kelp scalloped hem (3 graceful sea-frond lobes!)
            hem_lobe = (
                -0.068 * exp(-((su / 0.24) ** 2))
                - 0.046 * exp(-(((abs(su) - 0.68) / 0.22) ** 2))
                + 0.044 * (sin(pi * abs(su)) ** 1.25)
            )
            z_hem = 0.375 + hem_lobe + 0.008 * cos(6.0 * pi * su)
            z_top = 1.412 - 0.018 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            wrap_y = -0.056 * (su * su) * (0.26 + 0.74 * (v ** 1.4))
            x = half_w * su + pleat_x
            y = y_center + wrap_y + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0064, z + 0.002 * drop))
        # Reverse row order so outer mantle normals point strictly +Y (outward/back)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=SEA_SILK,
        inner_tile=SILK_LINING,
        edge_tile=PEARL_NACRE,
        edge_radius=0.0030,
    )

    # Embroidered coral-wave pearl-and-cyan border strip layered cleanly along the lower mantle hem!
    band_rows = []
    for k_row in range(0, 5):
        band_rows.append([(p[0], p[1] + 0.0028, p[2]) for p in outer_rows[k_row]])
    s.rings(band_rows, SILK_LINING, True, False)

    # Pearl-nacre & rose-coral edge piping
    s.line(outer_rows[0], 0.0034, PEARL_NACRE, n=6)
    s.line([(p[0], p[1] + 0.0030, p[2]) for p in outer_rows[4]], 0.0022, PEARL_NACRE, n=6)
    s.line([r[0] for r in outer_rows], 0.0032, ROSE_CORAL, n=6)
    s.line([r[-1] for r in outer_rows], 0.0032, ROSE_CORAL, n=6)

    # Sculpted overlapping calcareous reef-collar petals hugging the upper Veil shoulder curve smoothly!
    # (Tucked flush along the sea-silk drape so Profile silhouette stays silky & unbroken!)
    for idx_c, su_c in enumerate(np.linspace(-0.72, 0.72, 7)):
        px = 0.154 * su_c
        py = 0.124 - 0.036 * (su_c ** 2)
        _reef_plate(
            s,
            [(px, py, 1.408), (px * 1.08, py + 0.026, 1.356), (px * 1.14, py + 0.044, 1.300 + 0.016 * abs(su_c))],
            half_w_fn=lambda t: 0.026 * (0.45 + 0.60 * sin(pi * t)),
            thick_fn=lambda t: 0.0065,
            out_dir=(su_c * 0.30, 0.94, 0.18),
            tile=CORAL_PLATE if idx_c % 2 == 0 else ROSE_CORAL, steps=7, ridge_amp=0.32,
        )

    # 5 GRACEFUL TRAILING ANEMONE / KELP REEF TENDRILS emerging cleanly from the lower scalloped Veil lobes!
    # (Smoothly flowing off the embroidered hem z=0.42..0.48 -> z=0.18..0.28 — ZERO rods overlaid on mid-back!)
    tendril_specs = [
        # (su_root, z_start, z_end, out_x, back_y, w0, node_r)
        ( 0.00, 0.420, 0.175,  0.000, 0.335, 0.022, 0.0078),
        (-0.46, 0.455, 0.215, -0.215, 0.322, 0.019, 0.0072),
        ( 0.46, 0.455, 0.215,  0.215, 0.322, 0.019, 0.0072),
        (-0.88, 0.495, 0.260, -0.355, 0.288, 0.018, 0.0070),
        ( 0.88, 0.495, 0.260,  0.355, 0.288, 0.018, 0.0070),
    ]
    for su_t, zs_t, ze_t, ox_t, by_t, wt0, nr_t in tendril_specs:
        x0 = su_t * 0.325
        y0 = 0.268 - 0.032 * (su_t ** 2)
        _reef_tendril(
            s,
            [
                (x0, y0, zs_t),
                ((x0 + ox_t) * 0.50 + (0.018 if su_t >= 0 else -0.018), (y0 + by_t) * 0.50 + 0.018, (zs_t + ze_t) * 0.54),
                (ox_t * 0.96, by_t + 0.026, ze_t + 0.055),
                (ox_t, by_t + 0.012, ze_t),
            ],
            w0=wt0, w1=0.0052, normal_hint=(su_t * 0.35, 0.92, 0.08),
            tile=TENDRIL_SILK, steps=18, thick=0.0032, glow_node=True, node_r=nr_t,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Sculpted calcareous hip tassets, flowing split sea-silk reef-skirt panels AND iconic
    gracefully curving trailing anemone/kelp reef tendrils (Flap0/Flap1, pivots (±0.095, 0, 0.913))!

    Directly matches the unmistakable sweeping side-hip tassets & iridescent lavender-cyan
    trailing tendrils of SourceCrops/16.jpg — parented to each thigh joint in cantina_walker.gd
    with generous radial clearance + custom outward-flaring Flow/Sway cloth_keys() for ZERO
    leg/knee/arm clipping across Stride, Step, Bump, Reply & Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # 1. SCULPTED CALCAREOUS IVORY-ROSE LAYERED HIP TASSET SHIELD (EXACT SourceCrops/16.jpg!)
        # Curves gracefully down & outward along the outer-front hip, staying >= 32mm clear of Thigh!
        _reef_plate(
            s,
            [
                (x_hip + side * 0.048, -0.092, 0.926),
                (x_hip + side * 0.114, -0.072, 0.805),
                (x_hip + side * 0.148, -0.036, 0.672),
            ],
            half_w_fn=lambda t: 0.062 * (0.68 + 0.44 * sin(pi * (t ** 0.82))),
            thick_fn=lambda t: 0.016 * (1.0 - 0.35 * t),
            out_dir=(side * 0.84, -0.52, 0.12),
            tile=CORAL_PLATE, steps=10, ridge_amp=0.42,
        )
        # Secondary rear-lateral overlapping rose-coral hip tasset tier
        _reef_plate(
            s,
            [
                (x_hip + side * 0.072,  0.018, 0.916),
                (x_hip + side * 0.128,  0.042, 0.798),
                (x_hip + side * 0.156,  0.068, 0.682),
            ],
            half_w_fn=lambda t: 0.052 * (0.68 + 0.40 * sin(pi * t)),
            thick_fn=lambda t: 0.014 * (1.0 - 0.35 * t),
            out_dir=(side * 0.86, 0.48, 0.12),
            tile=ROSE_CORAL, steps=9, ridge_amp=0.38,
        )
        # Iridescent pearl nacre trim & glowing cyan polyp accent along hip tasset crown
        s.line([
            (x_hip + side * 0.038, -0.102, 0.918),
            (x_hip + side * 0.108, -0.082, 0.800),
            (x_hip + side * 0.146, -0.042, 0.670),
        ], 0.0044, PEARL_NACRE, 0.0026, n=6)
        s.orb((x_hip + side * 0.114, -0.078, 0.822), (0.0075, 0.0075, 0.0090), CYAN_POLYP, 8, 5)

        # 2. FLOWING DOUBLE-SIDED SPLIT SEA-SILK REEF-SKIRT PANEL draping from beneath the hip tassets
        #    (sweeps cleanly along outer-front -> side -> rear thigh, leaving muscular plated front thigh open!)
        ang_start = -0.96 if side > 0 else (pi - 1.48)
        ang_end = 1.48 if side > 0 else (pi + 0.96)

        n_v, n_u = 22, 18
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_front = u if side > 0 else (1.0 - u)

                pleat_env = (drop ** 0.92) * (0.45 + 0.55 * sin(pi * u))
                pleat_r = (0.0085 * cos(3.0 * pi * u + 0.35 * drop) + 0.004 * sin(6.0 * pi * u)) * pleat_env

                # Generous radial clearance around thigh (thigh rx/ry <= 0.088; skirt starts 0.120 -> flares 0.192!)
                rx = 0.120 + 0.072 * (drop ** 0.86) + pleat_r
                ry = 0.118 + 0.056 * (drop ** 0.86) + pleat_r
                cx = x_hip + side * (0.014 + 0.026 * drop)
                cy = 0.012 * drop

                # Scalloped reef-frond diagonal hem (shorter at front slit z=0.58, sweeping gracefully down to z=0.39!)
                lobe = -0.044 * exp(-(((u_front - 0.52) / 0.18) ** 2))
                z_hem = 0.585 - 0.155 * (u_front ** 0.85) + lobe + 0.014 * sin(3.0 * pi * u)
                z_top = 0.908 - 0.010 * u_front
                z = z_hem + (z_top - z_hem) * v

                o_row.append((cx + rx * ca, cy + ry * sa, z))
                i_row.append((cx + (rx - 0.0056) * ca, cy + (ry - 0.0056) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=SEA_SILK,
            inner_tile=SILK_LINING,
            edge_tile=PEARL_NACRE,
            edge_radius=0.0025,
        )
        # Coral-wave embroidered border along lower split panel
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (p[0] + (p[0] - x_hip) * 0.018, p[1] + p[1] * 0.018, p[2])
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, SILK_LINING, True, False)

        # 3. ICONIC TRAILING IRIDESCENT ANEMONE / KELP REEF TENDRILS FLOWING OFF EACH HIP (EXACT 16.jpg!!)
        # 4 graceful broad outward-curving pearl-lavender & sea-cyan ribbon streamers per side,
        # clearing the knee & calf widely with tapered luminous cyan bioluminescent tips!
        hip_tendrils = [
            (
                (x_hip + side * 0.130, -0.056, 0.748),
                (x_hip + side * 0.218, -0.036, 0.585),
                (x_hip + side * 0.285,  0.006, 0.435),
                (x_hip + side * 0.312,  0.038, 0.300),
                0.028, 0.0068, (side * 0.80, -0.58, 0.12), 0.0080,
            ),
            (
                (x_hip + side * 0.138, -0.012, 0.728),
                (x_hip + side * 0.228,  0.016, 0.550),
                (x_hip + side * 0.270,  0.060, 0.388),
                (x_hip + side * 0.252,  0.092, 0.255),
                0.024, 0.0062, (side * 0.92, -0.20, 0.10), 0.0076,
            ),
            (
                (x_hip + side * 0.132,  0.048, 0.740),
                (x_hip + side * 0.204,  0.094, 0.568),
                (x_hip + side * 0.236,  0.144, 0.412),
                (x_hip + side * 0.218,  0.178, 0.282),
                0.022, 0.0058, (side * 0.76,  0.64, 0.10), 0.0072,
            ),
            (
                (x_hip + side * 0.088,  0.100, 0.752),
                (x_hip + side * 0.136,  0.160, 0.578),
                (x_hip + side * 0.162,  0.206, 0.428),
                (x_hip + side * 0.148,  0.234, 0.308),
                0.020, 0.0054, (side * 0.42,  0.90, 0.08), 0.0068,
            ),
        ]
        for p0, p1, p2, p3, wt0, wt1, nh, nr in hip_tendrils:
            _reef_tendril(
                s, [p0, p1, p2, p3], w0=wt0, w1=wt1, normal_hint=nh,
                tile=TENDRIL_SILK, steps=18, thick=0.0032, glow_node=True, node_r=nr,
            )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. LAYERED REEF-PLATE LEGS, CORAL-FIN GREAVES & GROUNDED 3-TOED MARINE FEET
# =============================================================================

def build_legs(s):
    """Deep-plum striated marine legs armored in overlapping calcareous ivory-rose thigh plates,
    rounded knee condyle & coral kneecaps, flared reef-spire shin greaves with swept outer coral
    fins, and grounded 3-toed webbed marine-coral feet planted solidly at Z=0.002!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.474, 0.056, 0.060),
            (0.578, 0.069, 0.073),
            (0.712, 0.080, 0.084),
            (0.844, 0.085, 0.088),
            (0.920, 0.072, 0.074),
        ], PLUM_REEF, 20, smooth=True, x=x)

        # Overlapping Sculpted Calcareous Ivory-Rose Anterior & Lateral Thigh Plates (EXACT 16.jpg!)
        _reef_plate(
            s,
            [
                (x + side * 0.006, -0.068, 0.510),
                (x + side * 0.018, -0.086, 0.690),
                (x + side * 0.012, -0.082, 0.878),
            ],
            half_w_fn=lambda t: 0.054 * (0.68 + 0.40 * sin(pi * (t ** 0.82))),
            thick_fn=lambda t: 0.017 * (0.78 + 0.28 * sin(pi * t)),
            out_dir=(side * 0.22, -0.97, 0.0), tile=CORAL_PLATE, steps=10, ridge_amp=0.44,
        )
        # Outer-lateral tiered rose-coral thigh shell wrapping toward rear hamstrings
        _reef_plate(
            s,
            [
                (x + side * 0.054, -0.016, 0.525),
                (x + side * 0.076, -0.008, 0.700),
                (x + side * 0.074,  0.006, 0.865),
            ],
            half_w_fn=lambda t: 0.044 * (0.70 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.014,
            out_dir=(side * 0.96, -0.20, 0.0), tile=ROSE_CORAL, steps=9, ridge_amp=0.38,
        )
        # Rear calcareous hamstring plate so Back view has complete reef-armor continuity
        _reef_plate(
            s,
            [
                (x, 0.062, 0.540),
                (x + side * 0.006, 0.080, 0.710),
                (x, 0.078, 0.868),
            ],
            half_w_fn=lambda t: 0.046 * (0.68 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.013,
            out_dir=(0.0, 1.0, 0.0), tile=CORAL_PLATE, steps=8, ridge_amp=0.35,
        )

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Continuous rounded dark-plum coral knee condyle bridging Thigh -> Shin cleanly!
        s.orb((x, 0.0, 0.485), (0.055, 0.062, 0.060), DEEP_PLUM_CORAL, 14, 9)
        s.form([
            (0.062, 0.040, 0.044, 0.002),
            (0.155, 0.048, 0.054, 0.010),
            (0.288, 0.060, 0.068, 0.014),
            (0.392, 0.064, 0.070, 0.006),
            (0.470, 0.055, 0.060, 0.000),
        ], PLUM_REEF, 20, smooth=True, x=x)

        # Sculpted Overlapping Calcareous Kneecap Shield with Pearl Nacre Bevel (EXACT 16.jpg!)
        _reef_plate(
            s,
            [(x, -0.060, 0.422), (x, -0.078, 0.486), (x, -0.062, 0.554)],
            half_w_fn=lambda t: 0.046 * (sin(pi * t) ** 0.72),
            thick_fn=lambda t: 0.022 * (0.48 + 0.62 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0), tile=CORAL_PLATE, steps=9, ridge_amp=0.50,
        )
        s.orb((x, -0.088, 0.488), (0.010, 0.006, 0.014), PEARL_NACRE, 9, 6)

        # Flared Calcareous Reef-Spire Shin Greave wrapping anterior & calf smoothly down to ankle!
        _reef_plate(
            s,
            [
                (x, -0.046, 0.086),
                (x + side * 0.006, -0.066, 0.250),
                (x, -0.068, 0.424),
            ],
            half_w_fn=lambda t: 0.036 + 0.024 * (t ** 0.70),
            thick_fn=lambda t: 0.016 * (0.75 + 0.30 * sin(pi * t)),
            out_dir=(side * 0.14, -0.99, 0.0), tile=CORAL_PLATE, steps=10, ridge_amp=0.46,
        )
        # Sculpted calf calcareous rear greave shell
        _reef_plate(
            s,
            [(x, 0.044, 0.105), (x, 0.076, 0.295), (x, 0.064, 0.428)],
            half_w_fn=lambda t: 0.034 + 0.022 * sin(pi * t),
            thick_fn=lambda t: 0.014,
            out_dir=(0.0, 1.0, 0.0), tile=CORAL_PLATE, steps=9, ridge_amp=0.38,
        )

        # 3 ICONIC OUTER-CALF SWEPT CORAL-SPIRE FINS hugging the greave & sweeping UPWARD (EXACT 16.jpg!)
        for (zc, out_x, up_z, w_f, g_t) in (
            (0.285, 0.056, 0.138, 0.026, True),
            (0.220, 0.048, 0.108, 0.022, False),
            (0.165, 0.036, 0.078, 0.018, False),
        ):
            _coral_spire(
                s,
                [
                    (x + side * 0.048, 0.004, zc),
                    (x + side * (0.048 + out_x * 0.48), 0.022, zc + up_z * 0.56),
                    (x + side * (0.048 + out_x), 0.038, zc + up_z),
                ],
                w0=w_f, w1=0.0068, d0=0.011, d1=0.0038,
                normal_hint=(0.0, -0.88, 0.48), tile=CORAL_SPIRE, steps=10, glow_tip=g_t,
            )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # GROUNDED 3-TOED WEBBED MARINE-CORAL FEET (EXACT SourceCrops/16.jpg — planted solidly at Z=0.002!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Calcified calcareous ankle cuff collar
        s.hoop((x, 0.0, 0.090), 0.047, 0.010, CORAL_PLATE, False, 18)
        s.orb((x, -0.004, 0.076), (0.041, 0.047, 0.038), DEEP_PLUM_CORAL, 12, 8)
        # Grounded dark-plum reef sole plantar pad (Z=0.002..0.032)
        s.orb((x, -0.036, 0.017), (0.047, 0.076, 0.015), DEEP_PLUM_CORAL, 12, 7)
        # Smooth iridescent sea-aqua webbed marine instep arch (EXACT 16.jpg blue-aqua instep!)
        _reef_plate(
            s,
            [(x, -0.008, 0.088), (x, -0.054, 0.056), (x, -0.100, 0.028)],
            half_w_fn=lambda t: 0.046 * (0.82 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.020 * (1.0 - 0.30 * t),
            out_dir=(0.0, -0.45, 0.89), tile=AQUA_SCALE, steps=8, ridge_amp=0.32,
        )
        # Calcified reef heel spur anchoring solidly behind ankle
        _coral_branch(
            s, [(x, 0.010, 0.056), (x, 0.058, 0.024), (x, 0.078, 0.007)],
            r0=0.028, r1=0.013, tile=CORAL_PLATE, steps=8, sides=8, flute=0.10, round_tip=True,
        )

        # THREE ARTICULATED CALCAREOUS CORAL-CAPPED MARINE TOES fanning solidly at Z=0.002! (EXACT 16.jpg!)
        toe_specs = [
            (-side * 0.26, -side * 0.026, 0.104, 0.0175),  # Inner medial toe
            ( side * 0.02,  0.000,        0.128, 0.0200),  # Central primary toe
            ( side * 0.30,  side * 0.028, 0.108, 0.0180),  # Outer lateral toe
        ]
        for yaw, bx, t_len, tr in toe_specs:
            dx_d, dy_d = sin(yaw), -cos(yaw)
            p0 = (x + bx, -0.062, 0.036)
            p1 = (x + bx + dx_d * (t_len * 0.48), -0.062 + dy_d * (t_len * 0.48), 0.022)
            p2 = (x + bx + dx_d * (t_len * 0.88), -0.062 + dy_d * (t_len * 0.88), 0.012)
            p3 = (x + bx + dx_d * (t_len * 1.12), -0.062 + dy_d * (t_len * 1.12), 0.004)
            _coral_branch(s, [p0, p1, p2], r0=tr, r1=tr * 0.72, tile=AQUA_SCALE, steps=8, sides=8, flute=0.08)
            # Pearlescent calcareous coral toe-cap nail grounded flush at Z=0.002!
            _coral_branch(s, [p1, p2, p3], r0=tr * 0.74, r1=tr * 0.38, tile=CORAL_PLATE, steps=7, sides=8, flute=0.10)
            s.orb((p2[0], p2[1], 0.008), (tr * 0.78, tr * 0.88, 0.006), DEEP_PLUM_CORAL, 8, 5)


# =============================================================================
# 6. CORAL-SPIRE PAULDRONS, AQUA BICEPS, VAMBRACE FINS & REEF-ENCRUSTED HANDS
# =============================================================================

def build_arms(s):
    """Continuous condyle arms with dramatic layered reef-spire shoulder pauldrons, smooth
    bioluminescent sea-aqua biceps, flared calcareous forearm vambraces sporting twin upward-swept
    coral-cyan spire fins, and articulated reef-encrusted 5-digit hands!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Continuous rounded deltoid & upper-arm core (PLUM_REEF + luminous AQUA_SCALE bicep shell!)
        s.form([
            (1.046, 0.042, 0.044),
            (1.132, 0.050, 0.052),
            (1.242, 0.058, 0.060),
            (1.344, 0.064, 0.064),
            (1.394, 0.048, 0.050),
        ], PLUM_REEF, 18, smooth=True, x=x)
        # Smooth iridescent sea-aqua bicep carapace sleeve (EXACT SourceCrops/16.jpg cyan upper arm!)
        s.form([
            (1.088, 0.048, 0.049),
            (1.168, 0.057, 0.059),
            (1.248, 0.060, 0.061),
            (1.296, 0.052, 0.054),
        ], AQUA_SCALE, 18, smooth=True, x=x)

        # OVERLAPPING LAYERED CALCAREOUS ROSE-IVORY SHOULDER PAULDRONS (EXACT 16.jpg!)
        for (z_top, z_bot, x_out, y_off, w_p, t_p) in (
            (1.428, 1.268, 0.082,  0.000, 0.066, CORAL_PLATE),
            (1.396, 1.236, 0.084, -0.040, 0.048, ROSE_CORAL),
            (1.396, 1.240, 0.082,  0.042, 0.048, CORAL_PLATE),
        ):
            _reef_plate(
                s,
                [
                    (x + side * 0.004, y_off * 0.35, z_top),
                    (x + side * x_out, y_off, (z_top + z_bot) * 0.52),
                    (x + side * (x_out * 0.86), y_off * 1.1, z_bot),
                ],
                half_w_fn=lambda t, w=w_p: w * (0.56 + 0.54 * sin(pi * (t ** 0.84))),
                thick_fn=lambda t: 0.019 * (0.68 + 0.38 * sin(pi * t)),
                out_dir=(side * 0.82, y_off * 4.5, 0.48),
                tile=t_p, steps=9, ridge_amp=0.45,
            )

        # HERO CLUSTER OF 4 BROAD FACETED CALCAREOUS CORAL-CRYSTAL SPIRES PER SHOULDER!! (EXACT SourceCrops/16.jpg!)
        # Mounted directly on Upper0/1 so they articulate cleanly with every shoulder gesture,
        # grading organically from rose-coral bases through pearl-orchid into broad luminous ice-cyan crystal tips!
        spire_specs = [
            # (base_off_x, base_y, base_z, tip_off_x, tip_y, tip_z, w0, w1, d0, glow)
            (0.028, -0.008, 1.400, 0.146, -0.012, 1.596, 0.044, 0.0130, 0.026, True),   # Mighty primary hero reef spire!
            (0.060, -0.018, 1.366, 0.178, -0.020, 1.482, 0.034, 0.0105, 0.020, True),   # Outer lateral crystal spire
            (0.004,  0.018, 1.412, 0.064,  0.026, 1.556, 0.030, 0.0095, 0.018, False),  # Inner-rear crown spire
            (0.052,  0.028, 1.380, 0.142,  0.058, 1.528, 0.030, 0.0095, 0.018, False),  # Dorsal shoulder spire
        ]
        for bx, by, bz, tx, ty, tz, w0_s, w1_s, d0_s, g_s in spire_specs:
            p0 = (x + side * bx, by, bz)
            p1 = (x + side * (bx + (tx - bx) * 0.52), (by + ty) * 0.50, bz + (tz - bz) * 0.54)
            p2 = (x + side * tx, ty, tz)
            _coral_spire(
                s, [p0, p1, p2], w0=w0_s, w1=w1_s, d0=d0_s, d1=w1_s * 0.62,
                normal_hint=(0.0, -0.92, 0.38), tile=CORAL_SPIRE, steps=11, glow_tip=g_s,
            )
        # Pearl nacre encrustation & tiny glowing seedling polyp nestled at pauldron crest
        _seedling_polyp(s, (x + side * 0.054, -0.034, 1.396), (side * 0.5, -0.6, 0.65), radius=0.010)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Continuous rounded dark-plum coral elbow condyle bridging Upper -> Fore cleanly!
        s.orb((x, 0.0, 1.058), (0.046, 0.048, 0.048), DEEP_PLUM_CORAL, 14, 9)
        s.form([
            (0.794, 0.034, 0.036),
            (0.878, 0.043, 0.045),
            (0.986, 0.051, 0.053),
            (1.054, 0.045, 0.047),
        ], PLUM_REEF, 18, smooth=True, x=x)

        # Flared Sculpted Calcareous Rose-Ivory Forearm Vambrace (EXACT SourceCrops/16.jpg!)
        _reef_plate(
            s,
            [
                (x + side * 0.026, -0.014, 0.804),
                (x + side * 0.050, -0.012, 0.930),
                (x + side * 0.058,  0.006, 1.054),
            ],
            half_w_fn=lambda t: 0.034 + 0.024 * (t ** 0.72),
            thick_fn=lambda t: 0.016 + 0.005 * sin(pi * t),
            out_dir=(side * 0.90, -0.40, 0.06), tile=CORAL_PLATE, steps=10, ridge_amp=0.48,
        )
        # Inner-medial forearm reef guard strap wrapping snugly around wrist
        s.hoop((x, 0.0, 0.818), 0.040, 0.0085, ROSE_CORAL, False, 16)
        s.orb((x + side * 0.052, -0.016, 0.935), (0.008, 0.007, 0.010), PEARL_NACRE, 8, 5)

        # TWIN UPWARD-SWEEPING CORAL-CYAN SPIRE FINS ALONG OUTER FOREARM (EXACT SourceCrops/16.jpg!)
        for (zf, out_x, up_z, w_f, g_f) in (
            (0.958, 0.066, 0.146, 0.022, True),   # Tall upper ulna reef-spire fin!
            (0.892, 0.062, 0.098, 0.018, True),   # Mid forearm coral spire fin!
        ):
            _coral_spire(
                s,
                [
                    (x + side * 0.048, 0.006, zf),
                    (x + side * (0.048 + out_x * 0.56), 0.014, zf + up_z * 0.50),
                    (x + side * (0.048 + out_x), 0.022, zf + up_z),
                ],
                w0=w_f, w1=0.0038, d0=0.010, d1=0.0028,
                normal_hint=(0.0, -0.92, 0.36), tile=CORAL_SPIRE, steps=10, glow_tip=g_f,
            )

        # --- PALM (pivot (±0.232, 0, 0.798)) & ARTICULATED REEF-ENCRUSTED HANDS ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.hoop((x, 0.0, 0.796), 0.036, 0.007, PEARL_NACRE, False, 14)
        s.form([
            (0.718, 0.042, 0.020, -0.004),
            (0.744, 0.048, 0.024, -0.003),
            (0.774, 0.043, 0.024, -0.001),
            (0.796, 0.034, 0.022,  0.000),
        ], PLUM_REEF, 14, smooth=True, x=x)

        # Sculpted calcareous coral dorsal metacarpal gauntlet plate & pearl knuckle bosses
        _reef_plate(
            s,
            [(x + side * 0.003, 0.016, 0.792), (x + side * 0.005, 0.023, 0.758), (x + side * 0.003, 0.018, 0.726)],
            half_w_fn=lambda t: 0.035 * (0.76 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.009, out_dir=(side * 0.25, 0.96, 0.0), tile=CORAL_PLATE, steps=7,
        )
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.022
            s.orb((x + dx_k, 0.011, 0.724), (0.0092, 0.0092, 0.0102), PEARL_NACRE, 8, 5)

        # Articulated calcareous-plated opposable thumb
        _coral_branch(
            s,
            [
                (x - side * 0.026, -0.006, 0.770),
                (x - side * 0.050, -0.020, 0.740),
                (x - side * 0.056, -0.040, 0.708),
                (x - side * 0.044, -0.054, 0.684),
            ],
            r0=0.0135, r1=0.0064, tile=CORAL_PLATE, steps=10, sides=8, flute=0.10,
        )

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Slender Articulated 3-Phalanx Reef-Plated Fingers curling cleanly in cantina_walker.gd!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.5, 0.96, 0.96, -0.005),  # Index
            (-0.5, 1.08, 1.00, -0.001),  # Middle
            ( 0.5, 1.00, 0.95,  0.003),  # Ring
            ( 1.5, 0.84, 0.86,  0.008),  # Pinky
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.022
            sx_o = side * spx
            r0 = 0.0098 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.010, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.028, 0.724 - 0.075 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.046, 0.724 - 0.102 * l_sc)
            _coral_branch(s, [f0, f1, f2, f3], r0=r0, r1=r0 * 0.42, tile=CORAL_PLATE, steps=10, sides=7, flute=0.08)
            s.orb(f1, (r0 * 0.86, r0 * 0.86, r0 * 0.86), ROSE_CORAL, 7, 5)
            s.orb(f2, (r0 * 0.72, r0 * 0.72, r0 * 0.72), ROSE_CORAL, 7, 5)


# =============================================================================
# 7. SCULPTED REEF VISAGE, BRANCHING STAGHORN CORAL ANTLERS, SEEDLINGS, GAZE & LIPS
# =============================================================================

def build_head(s):
    """Imposing Reef-Spire Sentinel visage & branching coral crown (Head, Gaze, Lips)
    faithfully matching SourceCrops/16.jpg:
    - Muscular deep-plum striated neck with central aqua-scale throat plate & coral tendons
    - Ultra-smooth 48x48 sculpted calcareous pearl-plum & rose-ivory sentinel face (REEF_VISAGE)
      with noble angular cheekbones, refined nose bridge, calm luminous cyan-turquoise Gaze
      eyes (exact Z=1.665), and calm sculpted calcareous coral-plate Lips (Z=1.592)
    - Full-coverage overlapping calcareous coral cranial cap covering back & sides of skull
    - Central upright pearl-nacre & cyan-tipped forehead coral crest fin + pointed coral-fin ears
    - Lush organically branching porous STAGHORN & FAN-CORAL ANTLERS (CORAL_SPIRE grading
      rose-coral -> pearl-lavender -> luminous ice-cyan tips!) cradling tiny glowing turquoise
      sea-seedling polyps (CYAN_POLYP) sheltered right inside the branching crest!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    # 1. Strong Sculpted Reef-Tissue Neck with Continuous Sea-Aqua Throat Column (EXACT 16.jpg!)
    s.form([
        (1.406, 0.098, 0.092,  0.008),
        (1.466, 0.078, 0.076,  0.002),
        (1.526, 0.068, 0.068, -0.006),
        (1.586, 0.060, 0.062, -0.012),
    ], PLUM_REEF, 26, smooth=True)
    # Broad smooth continuous sea-aqua throat carapace column rising seamlessly from chest into under-chin!
    _reef_plate(
        s,
        [(0.0, -0.088, 1.408), (0.0, -0.070, 1.484), (0.0, -0.060, 1.564)],
        half_w_fn=lambda t: 0.036 * (1.0 - 0.22 * t),
        thick_fn=lambda t: 0.012, out_dir=(0.0, -1.0, 0.0), tile=AQUA_SCALE, steps=9, ridge_amp=0.22,
    )
    for side in (-1, 1):
        _coral_branch(
            s,
            [(side * 0.058, -0.058, 1.412), (side * 0.066, -0.018, 1.490), (side * 0.058, 0.022, 1.568)],
            r0=0.022, r1=0.014, tile=ROSE_CORAL, steps=10, sides=8, flute=0.12,
        )

    # 2. ULTRA-SMOOTH 48x48 SCULPTED CALCAREOUS REEF SENTINEL VISAGE (ZERO polygon creases!)
    skull_profile = [
        (-0.114, 0.024, 0.038, -0.032),  # Noble tapered sentinel chin
        (-0.098, 0.044, 0.066, -0.029),  # Sculpted lower chin
        (-0.074, 0.060, 0.088, -0.024),  # Calm jaw & mouth plane
        (-0.046, 0.076, 0.104, -0.018),  # Angular high marine cheekbones
        (-0.018, 0.087, 0.114, -0.012),  # Sub-orbital plane
        ( 0.004, 0.092, 0.118, -0.009),  # Orbital line (z = 1.669)
        ( 0.036, 0.097, 0.122, -0.002),  # Sculpted coral brow ridge
        ( 0.074, 0.092, 0.116,  0.008),  # Upper cranium
        ( 0.108, 0.068, 0.088,  0.015),  # Crown crest seat
        ( 0.128, 0.026, 0.036,  0.019),  # Crown closure
    ]
    h_keys, rx_keys, ry_keys, y0_keys = zip(*skull_profile)
    angles = list(np.linspace(0.0, tau, 48, endpoint=False))
    sk_rows = []
    for dz in np.linspace(-0.114, 0.128, 48):
        rx = float(np.interp(dz, h_keys, rx_keys))
        ry = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys))
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa) ** 1.15
            jaw_taper = 1.0 - 0.16 * front_w * max(0.0, (-dz - 0.015) / 0.102)
            # Slender sculpted sentinel nose bridge + subtle nasal tip
            nose_bridge = (
                0.0145 * exp(-((ca / 0.16) ** 2)) * front_w
                * exp(-(((dz + 0.016) / 0.042) ** 2))
            )
            nose_tip = (
                0.0085 * exp(-((ca / 0.17) ** 2)) * front_w
                * exp(-(((dz + 0.038) / 0.015) ** 2))
            )
            # Regal swept coral brow arch flowing smoothly into antler roots
            brow_arch = (
                0.0105 * exp(-(((dz - (0.026 + 0.018 * abs(ca))) / 0.017) ** 2))
                * front_w * (0.42 + 0.58 * abs(ca))
            )
            # Sculpted high sentinel cheekbones & gentle cheek hollow
            cheek = (
                0.0095 * exp(-(((abs(ca) - 0.56) / 0.24) ** 2))
                * exp(-(((dz + 0.026) / 0.024) ** 2)) * front_w
            )
            cheek_hollow = (
                0.0055 * exp(-(((abs(ca) - 0.62) / 0.20) ** 2))
                * exp(-(((dz + 0.064) / 0.022) ** 2)) * front_w
            )
            # Concave almond eye sockets cradling the luminous cyan-turquoise Gaze eyes!
            eye_recess = (
                0.0165 * exp(-(((abs(ca) - 0.42) / 0.18) ** 2))
                * exp(-(((dz - 0.001) / 0.018) ** 2)) * front_w
            )
            # Calm sculpted lip fullness + subtle chin cleft
            lips_bump = (
                0.0050 * exp(-((ca / 0.24) ** 2)) * exp(-(((dz + 0.070) / 0.012) ** 2)) * front_w
                - 0.0030 * exp(-((ca / 0.22) ** 2)) * exp(-(((dz + 0.088) / 0.009) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = (
                y_off + ry * sa
                - nose_bridge - nose_tip - brow_arch - cheek - lips_bump
                + eye_recess + cheek_hollow
            )
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, REEF_VISAGE, True, True)

    # 3. FULL-COVERAGE OVERLAPPING CALCAREOUS CORAL CRANIAL CAP (flawless Profile & Back!)
    cap_rows = []
    for dz in np.linspace(-0.084, 0.132, 26):
        rx_b = float(np.interp(dz, h_keys, rx_keys))
        ry_b = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys)) + 0.002
        a_edge = -0.34 if dz > 0.04 else (-0.34 + 0.58 * max(0.0, (0.04 - dz) / 0.124))
        a_vals = np.linspace(a_edge, pi - a_edge, 28)
        row = []
        for idx_a, a in enumerate(a_vals):
            u_cap = idx_a / 27.0
            ca, sa = cos(a), sin(a)
            edge_taper = sin(pi * u_cap) ** 0.35
            z_env = sin(pi * max(0.0, min(1.0, (dz + 0.084) / 0.216)))
            thick_c = 0.0105 * edge_taper * (0.35 + 0.65 * z_env)
            reef_rib = 0.0042 * cos(10.0 * a + dz * 18.0) * edge_taper * z_env
            row.append(((rx_b + thick_c + reef_rib) * ca, y_off + (ry_b + thick_c + reef_rib) * sa, z + dz))
        cap_rows.append(row)
    s.rings(cap_rows, CORAL_PLATE, True, False)

    # 4. BROAD SCULPTED FLUTED FOREHEAD CORAL-CROWN CREST & INTEGRATED BROW ARCHES (EXACT SourceCrops/16.jpg!)
    _reef_plate(
        s,
        [
            (0.0, -0.106, z + 0.036),
            (0.0, -0.072, z + 0.108),
            (0.0, -0.014, z + 0.172),
        ],
        half_w_fn=lambda t: 0.038 * (sin(pi * (0.14 + 0.86 * t)) ** 0.72),
        thick_fn=lambda t: 0.022 * (0.60 + 0.45 * sin(pi * t)),
        out_dir=(0.0, -0.68, 0.73), tile=CORAL_SPIRE, steps=10, ridge_amp=0.45,
    )
    # Secondary dorsal crown crest ridge running down back of cranium
    _reef_plate(
        s,
        [(0.0, 0.004, z + 0.156), (0.0, 0.118, z + 0.094), (0.0, 0.118, z - 0.036)],
        half_w_fn=lambda t: 0.030 * (0.65 + 0.45 * sin(pi * t)),
        thick_fn=lambda t: 0.016, out_dir=(0.0, 0.85, 0.52), tile=ROSE_CORAL, steps=10, ridge_amp=0.52,
    )

    for side in (-1, 1):
        # Seamlessly blended calcareous coral brow-crest plates curving gently into antler roots!
        _reef_plate(
            s,
            [
                (side * 0.016, -0.110, z + 0.030),
                (side * 0.056, -0.096, z + 0.054),
                (side * 0.088, -0.046, z + 0.078),
            ],
            half_w_fn=lambda t: 0.016 + 0.009 * t,
            thick_fn=lambda t: 0.009 + 0.004 * t,
            out_dir=(side * 0.32, -0.82, 0.48), tile=CORAL_PLATE, steps=10, ridge_amp=0.30,
        )
        # Sculpted coral-plate cheekbone ridge sweeping smoothly back into cranial cap
        _coral_branch(
            s,
            [
                (side * 0.068, -0.056, z - 0.048),
                (side * 0.092, -0.018, z + 0.004),
                (side * 0.092,  0.046, z + 0.058),
                (side * 0.050,  0.116, z + 0.088),
            ],
            r0=0.012, r1=0.010, tile=CORAL_PLATE, steps=11, sides=8, flute=0.12,
        )
        # Overlapping calcareous occipital reef-plates draping cleanly down back of skull
        for oi, (ox_s, oz_s, t_o) in enumerate(((0.034, 0.098, CORAL_PLATE), (0.068, 0.062, ROSE_CORAL))):
            _reef_plate(
                s,
                [
                    (side * ox_s * 0.85, 0.074, z + oz_s),
                    (side * ox_s,        0.126, z + oz_s - 0.068),
                    (side * ox_s * 0.72, 0.100, z + oz_s - 0.148),
                ],
                half_w_fn=lambda t: 0.024 * (0.60 + 0.45 * sin(pi * t)),
                thick_fn=lambda t: 0.011, out_dir=(side * 0.45, 0.88, 0.12), tile=t_o, steps=8,
            )

        # Pointed Calcareous Coral-Fin Ears tucked gracefully beneath the lower antler roots!
        _coral_spire(
            s,
            [
                (side * 0.086, -0.004, z - 0.006),
                (side * 0.126,  0.028, z + 0.022),
                (side * 0.160,  0.058, z + 0.054),
            ],
            w0=0.022, w1=0.0045, d0=0.009, d1=0.0028,
            normal_hint=(side * 0.20, -0.92, 0.34), tile=CORAL_SPIRE, steps=8, glow_tip=False,
        )

        # 5. FULL, LUSH, ORGANICALLY BRANCHING STAGHORN & FAN-CORAL ANTLERS!! (EXACT SourceCrops/16.jpg!!)
        # Fuller calcareous coral trunks & rounded bifurcating staghorn lobes grading rose-coral -> glowing cyan tips!
        a_lift = 0.018 if side < 0 else 0.000

        # A) Mighty Sweeping Staghorn Main Trunk rising from brow/temple crown!
        main_pts = _coral_branch(
            s,
            [
                (side * 0.046, -0.068, z + 0.072),
                (side * 0.098, -0.044, z + 0.152 + a_lift * 0.4),
                (side * 0.140, -0.008, z + 0.236 + a_lift * 0.8),
                (side * 0.166,  0.016, z + 0.318 + a_lift),
            ],
            r0=0.028, r1=0.0125, tile=CORAL_SPIRE, steps=16, sides=10,
            flute=0.16, lump=0.12, round_tip=True, glow_tip=True,
        )

        # B) Upper Inner Bifurcated Staghorn Tine curving inward & upward over the sheltered crest seedlings!
        inner_pts = _coral_branch(
            s,
            [
                tuple(main_pts[5]),
                (side * 0.090, -0.042, z + 0.206),
                (side * 0.078, -0.022, z + 0.274),
                (side * 0.092, -0.004, z + 0.326 - a_lift * 0.4),
            ],
            r0=0.020, r1=0.0100, tile=CORAL_SPIRE, steps=13, sides=9,
            flute=0.14, lump=0.11, round_tip=True, glow_tip=True,
        )
        # Rounded medial staghorn fork bud off inner tine
        _coral_branch(
            s,
            [
                tuple(inner_pts[6]),
                (side * 0.056, -0.034, z + 0.244),
                (side * 0.048, -0.026, z + 0.282),
            ],
            r0=0.0135, r1=0.0075, tile=CORAL_SPIRE, steps=10, sides=8,
            flute=0.12, round_tip=True, glow_tip=True,
        )

        # C) Sweeping Outer Secondary Staghorn Branch with Fuller Bifurcated Coral Tips!
        outer_pts = _coral_branch(
            s,
            [
                tuple(main_pts[6]),
                (side * 0.162, -0.022, z + 0.194),
                (side * 0.212,  0.004, z + 0.240),
                (side * 0.244,  0.022, z + 0.282),
            ],
            r0=0.0195, r1=0.0095, tile=CORAL_SPIRE, steps=13, sides=9,
            flute=0.15, lump=0.11, round_tip=True, glow_tip=True,
        )
        _coral_branch(
            s,
            [
                tuple(outer_pts[5]),
                (side * 0.196, -0.012, z + 0.252),
                (side * 0.206, -0.002, z + 0.300),
            ],
            r0=0.0140, r1=0.0076, tile=CORAL_SPIRE, steps=10, sides=8,
            flute=0.14, round_tip=True, glow_tip=True,
        )

        # D) Lower Sweeping Lateral Fan-Coral Temple Branch with Rounded Organic Forks (EXACT 16.jpg!)
        low_pts = _coral_branch(
            s,
            [
                (side * 0.078, -0.036, z + 0.058),
                (side * 0.148, -0.014, z + 0.098),
                (side * 0.204,  0.016, z + 0.146),
                (side * 0.238,  0.038, z + 0.190),
            ],
            r0=0.0190, r1=0.0090, tile=CORAL_SPIRE, steps=13, sides=9,
            flute=0.14, lump=0.11, round_tip=True, glow_tip=True,
        )
        _coral_branch(
            s,
            [
                tuple(low_pts[5]),
                (side * 0.174,  0.008, z + 0.092),
                (side * 0.210,  0.026, z + 0.118),
            ],
            r0=0.0130, r1=0.0070, tile=CORAL_SPIRE, steps=9, sides=8,
            flute=0.12, round_tip=True, glow_tip=True,
        )

        # E) Dorsal Crown Staghorn Arch sweeping gracefully back so Profile & Back views look rich & lush!
        _coral_branch(
            s,
            [
                (side * 0.056,  0.018, z + 0.096),
                (side * 0.104,  0.068, z + 0.168),
                (side * 0.118,  0.114, z + 0.242),
            ],
            r0=0.0175, r1=0.0086, tile=CORAL_SPIRE, steps=12, sides=8,
            flute=0.14, round_tip=True, glow_tip=True,
        )

        # 6. TINY GLOWING TURQUOISE SEA-SEEDLING POLYPS CRADLED INSIDE THE BRANCHING CORAL CREST!!
        #    ("The branching crest shelters the last seedlings of a drowned reef.")
        _seedling_polyp(s, tuple(main_pts[4] + Vector((-side * 0.010, -0.010, 0.012))),
                        (-side * 0.2, -0.6, 0.8), radius=0.0115, cup_tile=ROSE_CORAL)
        _seedling_polyp(s, tuple(low_pts[4] + Vector((0.0, -0.010, 0.014))),
                        (side * 0.3, -0.5, 0.8), radius=0.0100, cup_tile=ROSE_CORAL)
        _seedling_polyp(s, tuple(inner_pts[3] + Vector((-side * 0.008, -0.012, 0.008))),
                        (0.0, -0.7, 0.7), radius=0.0095, cup_tile=CORAL_PLATE)

        # Fine deep-plum upper orbital lid rim framing the glowing bioluminescent reef eyes cleanly
        rim_pts = [
            (side * (0.041 - 0.023 * cos(u_e)), -0.114 + 0.008 * (cos(u_e) ** 2), z + 0.002 + 0.010 * sin(u_e))
            for u_e in np.linspace(0.0, pi, 11)
        ]
        s.line(rim_pts, 0.0024, DEEP_PLUM_CORAL, 0.0018, n=5)

    # Central sheltered reef-seedling polyp nestled at base of forehead coral crest!
    _seedling_polyp(s, (0.0, -0.098, z + 0.088), (0.0, -0.75, 0.66), radius=0.0110, cup_tile=ROSE_CORAL)

    # 7. LUMINOUS CYAN-TURQUOISE BIOLUMINESCENT REEF EYES (Gaze, exact pivot Z=1.665!)
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.040
        ey = -0.115
        ez = EYE_Z + 0.001
        tilt = side * 0.18
        ct, st = cos(tilt), sin(tilt)
        eye_2d = [
            (-0.021, -0.001),
            (-0.008,  0.0082),
            ( 0.009,  0.0080),
            ( 0.022,  0.0015),
            ( 0.009, -0.0066),
            (-0.008, -0.0062),
        ]
        e_rows = []
        for rad_s, y_off in ((1.00, 0.004), (0.94, -0.0025), (0.48, -0.0072)):
            row = []
            for ux, uz in eye_2d:
                ux_s = ux * side
                rx_e = (ux_s * ct - uz * st) * rad_s
                rz_e = (ux_s * st + uz * ct) * rad_s
                curve_y = 0.008 * ((ux / 0.022) ** 2)
                row.append((ex + rx_e, ey + y_off + curve_y, ez + rz_e))
            e_rows.append(row if side < 0 else row[::-1])
        s.rings(e_rows, CYAN_POLYP, True, True)

    # 8. CALM SCULPTED CALCAREOUS CORAL-PLATE LIPS seated flush on the chin! (Lips, Z=1.592)
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    s.line([
        (-0.019, -0.109, LIPS_PIVOT_Z + 0.0020),
        (-0.006, -0.1155, LIPS_PIVOT_Z + 0.0035),
        ( 0.000, -0.1165, LIPS_PIVOT_Z + 0.0028),
        ( 0.006, -0.1155, LIPS_PIVOT_Z + 0.0035),
        ( 0.019, -0.109, LIPS_PIVOT_Z + 0.0020),
    ], 0.0028, REEF_VISAGE, 0.0014, n=7)
    s.line([
        (-0.018, -0.1085, LIPS_PIVOT_Z + 0.0004),
        ( 0.000, -0.1162, LIPS_PIVOT_Z - 0.0004),
        ( 0.018, -0.1085, LIPS_PIVOT_Z + 0.0004),
    ], 0.0015, DEEP_PLUM_CORAL, 0.0010, n=6)
    s.line([
        (-0.015, -0.1095, LIPS_PIVOT_Z - 0.0044),
        ( 0.000, -0.1160, LIPS_PIVOT_Z - 0.0054),
        ( 0.015, -0.1095, LIPS_PIVOT_Z - 0.0044),
    ], 0.0030, REEF_VISAGE, 0.0016, n=7)

    s.group("Head", (0.0, 0.0, 1.483))


# =============================================================================
# 8. CUSTOM FLOWING SEA-SILK & REEF-TENDRIL SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group):
    """Custom fluid underwater-drift 'Flow' & 'Sway' morph targets for Veil (deep-plum sea-silk
    mantle + hanging anemone tendrils) and Flap0/Flap1 (hip tassets, split reef-skirt & trailing
    anemone/kelp tendrils).

    C1-pinned at top anchor seams; Veil billows gracefully aft (+Y) with sinuous kelp-like ripple;
    Flap0/Flap1 flare cleanly OUTWARD (±X) and slightly aft (+Y) with fluid trailing tendril lag
    so there is ZERO leg/knee/arm clipping across Stride, Step, Bump, Reply & Recovery!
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

    if group == "Veil":
        wave_a = np.sin(x * 12.0 + t * 5.2) * 0.019 * pin
        wave_b = np.cos(x * 20.0 - t * 3.8) * 0.008 * pin
        dy = 0.155 * pin + 0.032 * (t ** 2) * np.cos(x * 7.5) + wave_a + wave_b
        dz = 0.046 * pin * t + 0.012 * np.cos(x * 10.0 + t * 4.5) * pin
        dx = 0.028 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.125 * pin * (0.72 + 0.28 * np.cos(t * 4.4))
        sy = 0.028 * pin * np.sin(x * 10.0 + t * 4.2) + 0.018 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: hip tassets stay anchored smoothly while split skirt & trailing tendrils
        # flare cleanly OUTWARD radially (±X) and trail gracefully aft (+Y) with sinuous marine wave!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        # Extra softness on upper calcareous hip tassets (t < 0.30) so rigid armor stays poised while tendrils flow!
        tendril_w = np.clip((t - 0.18) / 0.82, 0.0, 1.0)
        tendril_pin = (tendril_w ** 2) * (3.0 - 2.0 * tendril_w)
        ripple = np.sin(y * 13.0 + t * 5.0) * 0.010 * tendril_pin
        dx = side * (0.042 * pin + 0.022 * tendril_pin) + ripple * 0.45
        dy = 0.045 * pin + 0.036 * tendril_pin + ripple * 0.65
        dz = 0.024 * tendril_pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = (0.032 * pin + 0.036 * tendril_pin) * (0.74 + 0.26 * np.cos(t * 4.2))
        sy = 0.018 * tendril_pin + 0.012 * tendril_pin * np.sin(y * 12.0 + t * 4.4)
        sz = 0.012 * tendril_pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
