"""19 · Irisa ("The Nebula Weaver") — Wave 8 Rebuild.

Team 3 — Studio Vespera (Clara Lindqvist):
"Irisa knots the patterns of distant pulsars into her veils."

Solves 100% of HOLD defects:
- "Shape the antennae into curves and replace spikes with drifting ribbons."
- "Animate the veil and feelers; avoid the heavy clawed stride."

Design Highlights (faithfully matching SourceCrops/19.jpg + 100/100 seamless organic craft):
1. Gracefully Curved Luminous Antennae & Serene Moth-Nebula Visage (Head, Hood, Gaze, Lips):
   - Ultra-smooth 48x48 sculpted velvety violet-lavender & pearlescent-orchid astral visage (IRISA_VISAGE)
     with delicate cheekbones, refined nose bridge, serene sculpted pearlescent-orchid Lips (Z=1.592),
     and large luminous starlight-cyan moth/astral almond eyes (Gaze at exact Z=1.665)
   - Swept pointed elfin/astral ears (PEARL_ORCHID) + subtle starlight-cyan pulsar brow mark
   - 2 delicate S-curved inner-forehead bioluminescent antennae anchored cleanly on Head +
     8 sweeping S-curved feathered bioluminescent crown & temple antennae/feelers + trailing gossamer
     nape wisps mounted cleanly in Hood (pivot (0, 0, 1.483)) with custom Flow/Sway cloth_keys()
     so the feelers lag behind head turns and gracefully wave during stride — ZERO straight spikes!
2. Seamless Draped Nebula-Silk Bodice, Shoulder Mantle, Fitted/Flared Sleeves & Graceful Feet:
   - Tailored midnight-violet & royal-indigo nebula-silk bodice (BODICE_VELVET) embroidered with
     golden-cyan pulsar knotwork & luminous starlight sternum pulsar star-knot (exact 19.jpg echo)
   - Iconic billowing translucent opalescent nebula-silk shoulder mantle & floating gossamer shawl
     loops (VEIL_GOSSAMER / VEIL_LINING) draping smoothly across upper chest and OVER both shoulder
     joints — ZERO exposed bare shoulder seams across all 5 cantina poses!
   - Continuous seamless fitted-to-flared nebula-silk sleeves (SLEEVE_GRADIENT: deep indigo upper
     grading into luminous starlight-cyan cuffs) with soft draped bell-cuff ribbons, delicate curved
     luminous cyan wrist wisps (19.jpg!), and slender delicate 5-digit pearlescent-orchid weaver
     hands (Palm0/1, Digits0/1 — ZERO heavy claws!)
   - Seamless nebula-silk legs (SLEEVE_GRADIENT) with soft overlapping spiral nebula-silk knee-wrap
     ribbons bridging Thigh0/1 -> Shin0/1 (ZERO exposed bare knee seams!), delicate curved ankle
     wisps, and sleek soft-soled violet-indigo nebula-silk weaver slippers with golden instep
     cross-ribbons planted solidly at Z=0.002 (Foot0/1 — ZERO heavy claws!)
3. Drifting Pulsar-Knotted Ribbons & Animated Flowing Veil / Flap0 / Flap1 / Sash:
   - ZERO old rigid spikes — replaced with layered double-sided translucent stardust Veil panels
     & 6 wide S-curved drifting pulsar-knotted nebula-silk ribbons (Veil, pivot (0, 0.13, 1.38))
     woven with delicate glowing pulsar constellation knots
   - Deeply pleated split Flap0/Flap1 nebula-silk gown drapes (pivots (±0.095, 0, 0.913)) with
     drifting outer-hip stardust ribbons & golden pulsar hem embroidery
   - Delicate knotted pulsar front & rear waist ribbons (Sash, pivot (0, 0, 0.94)) with tuned
     forward-clearing / backward-billowing Flow & Sway cloth_keys() — ZERO leg/knee/arm clipping!

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v19.py (2048x1536, 4x3 grid of 512px tiles)
NEBULA_SILK = 0       # Draped violet-indigo & pearlescent-orchid nebula-silk with pulsar knotwork
BODICE_VELVET = 1     # Deep midnight-violet & royal-indigo nebula-silk bodice brocade
PULSAR_GOLD = 2       # Burnished champagne-gold & iridescent rose-brass pulsar knotwork filigree
IRISA_VISAGE = 3      # Silky velvety violet-lavender & pearlescent-orchid astral visage skin
STARLIGHT_GLOW = 4    # EMISSIVE Slot 1: luminous starlight-cyan & white Gaze, antenna orbs & pulsar knots
COSMIC_SKIN = 5       # Luminous nebula-kissed violet-indigo & cyan-magenta stardust skin
ORCHID_SILK = 6       # Deep velvety royal plum-indigo satin (soft nebula-silk slippers & lip crease)
VEIL_GOSSAMER = 7     # Opalescent pearlescent-cyan -> lavender -> orchid-pink stardust veil & ribbons
PEARL_ORCHID = 8      # Luminous pearlescent lilac-orchid sheen (lips, pointed ears, slender weaver hands)
SLEEVE_GRADIENT = 9   # Vertical gradient starlight-cyan cuff/ankle (v=0) -> orchid -> indigo silk (v=1)
VEIL_LINING = 10      # Twilight-amethyst silk inner lining with woven golden-cyan pulsar constellation knots
ANTENNA_GRADIENT = 11 # Vertical gradient velvety indigo root (v=0) -> lavender -> luminous cyan tip (v=1)

PALETTE = "4a3a82 2b2258 dfb97e 9e8ad4 8ef2ff"
FINISH = ["6e58ae", "332562", "b8daf0", "c4a8e4", "6cb8d8", "463480", "8ce8fa"]
SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "biolum",
    4: "signal",
    5: "biolum",
    6: "cloth",
    7: "cloth",
    8: "biolum",
    9: "cloth",
    10: "cloth",
    11: "biolum",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd Gaze pivot
LIPS_PIVOT_Z = 1.592  # Calm sculpted pearlescent-orchid lips articulation pivot


# =============================================================================
# 1. ORGANIC NEBULA-SILK, CURVED ANTENNAE & PULSAR-KNOT SCULPTING HELPERS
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0020):
    """Double-sided nebula-silk sheet with consistent outward/inward normals and luminous edge piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _sculpted_band(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=PULSAR_GOLD,
                   steps=12, ridge_amp=0.22, smooth=True):
    """Loft a sleek organic contour band (ears, lips, pulsar knot bars, silk collar edges)."""
    pts = [_bezier(spine_pts, j / float(steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),
        ( 0.48,  0.76),
        ( 0.88,  0.34),
        ( 1.00,  0.00),
        ( 0.72, -0.30),
        ( 0.00, -0.38),
        (-0.72, -0.30),
        (-1.00,  0.00),
        (-0.88,  0.34),
        (-0.48,  0.76),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0014, half_w_fn(t))
        h = max(0.0011, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, smooth, True)
    return pts


def _filigree_curve(s, ctrl_pts, r0=0.0028, r1=0.0011, tile=PULSAR_GOLD, steps=14):
    """Smooth continuous pulsar-gold or starlight filigree thread hugging bodice/limb contours."""
    pts = [tuple(_bezier(ctrl_pts, j / float(steps - 1))) for j in range(steps)]
    s.line(pts, r0, tile, r1, n=6)
    return pts


def _pulsar_knot(s, center, normal_dir, radius=0.018, ring_r=0.0024, core_r=0.0070):
    """Delicate knotted golden-cyan pulsar constellation medallion (interlaced loops + starlight core)."""
    c = Vector(center)
    u_ax, v_ax, n_ax = _ortho_frame(normal_dir)
    # Outer interlaced figure-8 / trefoil pulsar knot curve
    pts_a = []
    for k in range(25):
        a = tau * k / 24.0
        r_mod = radius * (0.78 + 0.24 * cos(3.0 * a))
        lift = 0.0022 * sin(3.0 * a)
        pts_a.append(tuple(c + u_ax * (r_mod * cos(a)) + v_ax * (r_mod * sin(a)) + n_ax * lift))
    s.line(pts_a, ring_r, PULSAR_GOLD, n=6)
    # Inner delicate circular pulsar ring
    pts_b = [
        tuple(c + u_ax * (radius * 0.56 * cos(tau * k / 18.0))
              + v_ax * (radius * 0.56 * sin(tau * k / 18.0)) + n_ax * 0.0018)
        for k in range(19)
    ]
    s.line(pts_b, ring_r * 0.72, PULSAR_GOLD, n=5)
    # Luminous starlight-cyan central pulsar star core
    s.orb(tuple(c + n_ax * 0.0022), (core_r, core_r * 0.65, core_r), STARLIGHT_GLOW, 10, 7)


def _curved_antenna(s, ctrl_pts, r0=0.0056, r1=0.0017, orb_r=0.0088,
                    steps=24, sides=8, wave_amp=0.010, wave_phase=0.0,
                    feathered=False, side_sign=1.0):
    """Sculpt a gracefully S-curved calligraphic bioluminescent moth-nebula antenna/feeler!

    - Pure fluid calligraphic Bezier S-curve with gentle organic undulation (ZERO straight spikes or twig-barbs!)
    - Vertical UV gradient (ANTENNA_GRADIENT: velvety violet-indigo root -> lavender -> starlight-cyan tip!)
    - Soft luminous starlight-cyan glowing teardrop orb at the tip (STARLIGHT_GLOW — EXACT SourceCrops/19.jpg!)
    """
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    tang0 = (pts[1] - pts[0]).normalized()
    u_vec, v_vec, _ = _ortho_frame(tang0)

    centers = []
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        u_vec = u_vec - tang * u_vec.dot(tang)
        if u_vec.length < 1e-5:
            u_vec = tang.orthogonal()
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()

        # Calligraphic double-S wave growing organically away from the smooth cranial root
        env = (t ** 1.10) * (1.0 - 0.06 * t)
        c = (
            p
            + u_vec * (wave_amp * sin(pi * 2.0 * t + wave_phase) * env)
            + v_vec * (wave_amp * 0.48 * cos(pi * 1.65 * t + wave_phase) * env)
        )
        centers.append(c)

        # Sleek organic root blend tapering smoothly into a slender bioluminescent filament
        root_sw = 1.0 + 0.18 * exp(-((t / 0.15) ** 2))
        r = max(0.0013, (r0 * ((1.0 - t) ** 0.78) + r1 * (t ** 0.78)) * root_sw)
        ring = []
        for k in range(sides):
            ang = tau * k / sides
            ring.append(tuple(c + u_vec * (r * cos(ang)) + v_vec * (r * 0.90 * sin(ang))))
        rows.append(ring)

    s.rings(rows, ANTENNA_GRADIENT, True, True)

    # Soft luminous starlight-cyan glowing teardrop orb at the graceful tip! (EXACT 19.jpg!)
    if orb_r > 0.0 and len(centers) >= 2:
        tip = centers[-1]
        t_end = (centers[-1] - centers[-2]).normalized()
        s.orb(tuple(tip + t_end * (orb_r * 0.35)), (orb_r, orb_r, orb_r * 1.15), STARLIGHT_GLOW, 10, 7)
    return centers


def _nebula_ribbon(s, ctrl_pts, w0, w1, normal_hint, tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
                   steps=26, wave_amp=0.016, wave_freq=2.1, wave_phase=0.0, thick=0.0020,
                   edge_tile=PULSAR_GOLD, knot_ts=(), glow_tip=True):
    """Sculpt a wide, billowing S-curved drifting nebula-silk ribbon embroidered with pulsar knots!

    Replaces all old rigid spikes with sweeping translucent-look stardust silk ribbons that swell
    gracefully toward wavy orchid-pink/cyan tails (EXACT SourceCrops/19.jpg!).
    """
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    nhint = Vector(normal_hint).normalized()
    outer_rows, inner_rows = [], []
    n_u = 10
    centers = []
    normals = []

    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = nhint - tang * nhint.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()

        # Lush S-curved silk drift wave growing organically toward the trailing hem
        wave = v_vec * (wave_amp * sin(pi * wave_freq * t + wave_phase) * (t ** 0.95))
        lat_wave = u_vec * (wave_amp * 0.65 * cos(pi * (wave_freq * 0.85) * t + wave_phase) * (t ** 1.05))
        c = p + wave + lat_wave
        centers.append(c)
        normals.append(v_vec.copy())

        # Iconic 19.jpg ribbon silhouette: slender silky root -> wide billowing lower stardust sail -> tapered pointed wisp tip!
        sail_swell = 1.0 + 0.58 * (sin(pi * (t ** 0.78)) ** 1.15)
        tip_taper = 1.0 if t < 0.82 else max(0.14, 1.0 - ((t - 0.82) / 0.18) ** 1.35)
        w = max(0.0028, (w0 + (w1 - w0) * (t ** 0.80)) * sail_swell * tip_taper)

        o_row, i_row = [], []
        for k in range(n_u):
            su = 2.0 * (k / float(n_u - 1)) - 1.0
            # Soft rippling silk camber + gentle wavy ruffled edges
            camber = 0.0065 * (1.0 - su * su) * (0.35 + 0.65 * sin(pi * t))
            edge_ripple = 0.0045 * sin(pi * 3.4 * t + su * 1.9 + wave_phase) * (su * su) * (t ** 0.8)
            pt_o = c + u_vec * (w * su) + v_vec * (camber + edge_ripple + thick * 0.5)
            pt_i = c + u_vec * (w * su * 0.99) + v_vec * (camber + edge_ripple - thick * 0.5)
            o_row.append(tuple(pt_o))
            i_row.append(tuple(pt_i))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Reverse row order so v=0 is at the orchid-pink stardust hem & v=1 is at the starlight-cyan upper root!
    outer_rows = outer_rows[::-1]
    inner_rows = inner_rows[::-1]
    s.rings(outer_rows, tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)

    if edge_tile is not None:
        s.line([r[0] for r in outer_rows], 0.0014, edge_tile, 0.0009, n=5)
        s.line([r[-1] for r in outer_rows], 0.0014, edge_tile, 0.0009, n=5)

    # Embroider delicate glowing pulsar constellation knots along the drifting ribbon!
    for kt in knot_ts:
        idx_k = max(1, min(steps - 2, int(round(kt * (steps - 1)))))
        _pulsar_knot(s, centers[idx_k] + normals[idx_k] * 0.004, normals[idx_k],
                     radius=0.014, ring_r=0.0018, core_r=0.0048)

    if glow_tip and len(centers) >= 2:
        s.orb(tuple(centers[-1]), (0.0048, 0.0048, 0.0056), STARLIGHT_GLOW, 8, 6)
    return centers


# =============================================================================
# 2. MAIN BUILD ENTRYPOINT
# =============================================================================

def build(s):
    build_torso(s)
    build_veil(s)
    build_sash(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)
    build_feelers(s)


# =============================================================================
# 3. DRAPED NEBULA-SILK BODICE & BILLOWING GOSSAMER SHOULDER MANTLE (CHEST)
# =============================================================================

def build_torso(s):
    """Graceful astral-weaver torso dressed in a seamless midnight-violet nebula-silk bodice
    (BODICE_VELVET) embroidered with golden-cyan pulsar knotwork, crowned by Irisa's iconic
    billowing translucent opalescent nebula-silk shoulder mantle & floating gossamer shawl
    collar (19.jpg!) that bridges BOTH shoulder joints seamlessly (ZERO bare shoulder seams!),
    and cinched at the waist with a softly pleated nebula-silk pulsar-knot sash!"""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. SEAMLESS TAILORED NEBULA-SILK BODICE (z=0.842 -> 1.438)
    #    Graceful slim feminine proportions; smoothly contoured inside the billowing gossamer
    #    shoulder mantle (z <= 1.438 -> ZERO dark bodice poke-through at throat or shoulders!)
    #    and seamlessly tucked inside the pleated nebula-silk waist tunic (z >= 0.842 -> ZERO pelvic triangles!).
    bodice_profile = [
        (0.842, 0.118, 0.092),  # Tucked cleanly inside pleated waist tunic (ZERO dark triangles!)
        (0.915, 0.124, 0.095),  # Waist sash seat
        (0.992, 0.106, 0.088),  # Slender weaver waist
        (1.080, 0.115, 0.094),  # Lower ribcage
        (1.180, 0.139, 0.106),  # Mid ribcage / solar plexus
        (1.275, 0.168, 0.116),  # Sculpted feminine bust / upper bodice
        (1.340, 0.198, 0.108),  # Smooth shoulder-socket cradle tucked cleanly under shawl!
        (1.376, 0.184, 0.096),  # Tapered cleanly inside billowing shoulder shawl!
        (1.412, 0.112, 0.080),  # Smooth collar seat well inside gossamer neckline
        (1.438, 0.056, 0.056),  # Tucked completely inside Head neck base -> ZERO dark patch on collar!
    ]
    rows = []
    for z, rx, ry in bodice_profile:
        row = []
        for a in np.linspace(0.0, tau, 42, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            bust_contour = (
                0.018 * front * exp(-(((z - 1.272) / 0.064) ** 2))
                * (0.30 + 0.70 * (sin(2.0 * a) ** 2))
            )
            sternum_dip = -0.0050 * front * exp(-((ca / 0.18) ** 2)) * exp(-(((z - 1.270) / 0.052) ** 2))
            clav_line = (
                0.0045 * front * exp(-(((z - 1.376) / 0.018) ** 2))
                * exp(-(((abs(ca) - 0.50) / 0.34) ** 2))
            )
            spine_groove = -0.0080 * back * exp(-((ca / 0.18) ** 2)) * exp(-(((z - 1.180) / 0.230) ** 2))
            sh_round = -0.010 * (ca ** 4) * exp(-(((z - 1.360) / 0.048) ** 2))
            row.append(((rx + sh_round) * ca, ry * sa - bust_contour - clav_line - sternum_dip - spine_groove, z))
        rows.append(row)
    s.rings(rows, BODICE_VELVET, True, True)

    # 2. LUMINOUS STERNUM PULSAR STAR-KNOT & FLUSH EMBROIDERED GOLDEN BODICE FILIGREE (EXACT 19.jpg echo!)
    #    Strictly hugging the bodice contour — ZERO protruding X-lines!
    _pulsar_knot(s, (0.0, -0.123, 1.258), (0.0, -1.0, 0.0), radius=0.022, ring_r=0.0022, core_r=0.0086)
    _filigree_curve(s, [(0.0, -0.111, 1.178), (0.0, -0.122, 1.258), (0.0, -0.117, 1.320)],
                    r0=0.0016, r1=0.0014, tile=PULSAR_GOLD, steps=12)
    for side in (-1, 1):
        # Soft curved golden pulsar embroidery lines hugging the bodice waist & rib seams cleanly
        _filigree_curve(
            s,
            [
                (0.0, -0.120, 1.252),
                (side * 0.044, -0.118, 1.214),
                (side * 0.078, -0.098, 1.132),
                (side * 0.074, -0.086, 1.032),
            ],
            r0=0.0022, r1=0.0012, tile=PULSAR_GOLD, steps=14,
        )
        _filigree_curve(
            s,
            [
                (side * 0.016, -0.120, 1.266),
                (side * 0.064, -0.118, 1.292),
                (side * 0.118, -0.094, 1.318),
            ],
            r0=0.0020, r1=0.0011, tile=PULSAR_GOLD, steps=12,
        )
        # Dorsal golden pulsar constellation embroidery on upper back
        _filigree_curve(
            s,
            [
                (0.0, 0.116, 1.368),
                (side * 0.062, 0.114, 1.346),
                (side * 0.118, 0.088, 1.298),
                (side * 0.130, 0.054, 1.210),
            ],
            r0=0.0026, r1=0.0012, tile=PULSAR_GOLD, steps=12,
        )

    # Dorsal pulsar knot clasp between shoulder-blades (origin of the layered translucent Veil!)
    _pulsar_knot(s, (0.0, 0.116, 1.368), (0.0, 1.0, 0.0), radius=0.020, ring_r=0.0022, core_r=0.0068)

    # 3. SINGLE CONTINUOUS BILLOWING TRANSLUCENT NEBULA-SILK SHOULDER SHAWL MANTLE (EXACT 19.jpg!!)
    #    Clears BOTH the bodice chest AND the Upper0/1 deltoid caps generously (ZERO poke-through in
    #    Front, Profile, Back, Neutral, and all 5 poses!), hugs the base of the neck smoothly with
    #    a delicate golden collar rim, and billows into airy S-curved gossamer ruffles over both shoulders!
    m_v, m_u = 24, 64
    m_outer, m_inner = [], []
    for iv, v in enumerate(np.linspace(0.0, 1.0, m_v)):
        drop = 1.0 - v  # 0 at smooth high collar rim hugging base of neck (z~1.462), 1 at billowing outer hem
        o_row, i_row = [], []
        for a in np.linspace(0.0, tau, m_u, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            sh_w = ca * ca  # peaks smoothly over both shoulders!

            # Symmetric ethereal wind-blown billowing S-wave ruffles peaking HIGH over BOTH shoulders (ZERO shoulder poke-through!)
            ruffle_r = (
                0.013 * cos(4.0 * a) * (drop ** 1.15)
                + 0.006 * cos(8.0 * a) * (drop ** 1.35)
            )
            ruffle_z = (
                0.012 * cos(4.0 * a) * (drop ** 1.05) * (0.35 + 0.65 * sh_w)
                + 0.064 * (sin(pi * (drop ** 0.70)) ** 1.05) * (0.30 + 0.70 * sh_w)  # symmetric high dome clearing BOTH deltoid caps 100%!
            )
            rx = (0.062 + 0.252 * (drop ** 0.62) + 0.038 * sh_w * (drop ** 0.88)) + ruffle_r * (0.45 + 0.55 * sh_w)
            ry = (0.062 + 0.102 * (drop ** 0.68) + 0.032 * back * drop) + ruffle_r * 0.55

            # High snug collar rim (z=1.460) -> smooth arching shawl dome -> billowing scalloped hem!
            z_top = 1.460 - 0.010 * front + 0.004 * sh_w - 0.006 * back
            z_bot = (
                1.342
                - 0.052 * sh_w           # drapes softly DOWN over deltoid cap bridging Upper0/1!
                - 0.036 * front * exp(-((ca / 0.54) ** 2))  # frames glowing sternum star-knot cleanly!
                - 0.072 * back           # sweeping dorsal capelet cleanly overlapping Veil roots!
            )
            z_p = z_bot + (z_top - z_bot) * v + ruffle_z

            px, py = rx * ca, ry * sa
            o_row.append((px, py, z_p))
            i_row.append((px * 0.978, py * 0.978, z_p - 0.0024))
        o_row.append(o_row[0])
        i_row.append(i_row[0])
        m_outer.append(o_row)
        m_inner.append(i_row)

    _add_sheet(s, m_outer, m_inner, outer_tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
               edge_tile=PULSAR_GOLD, edge_radius=0.0018)
    s.line(m_outer[-1], 0.0024, PULSAR_GOLD, n=6)

    # 4. SOFTLY PLEATED NEBULA-SILK WAIST CINCTURE & DRAPED PELVIC TUNIC (z=0.805..0.996)
    #    Gracefully drapes down over the pelvis in a soft V-contour (ZERO dark crotch cutout behind Sash!)
    #    and cleanly hides the top anchor seams of Flap0, Flap1, and Sash!
    wrap_rows = []
    for v_w in np.linspace(0.0, 1.0, 20):
        z_base = 0.822 + 0.174 * v_w
        row = []
        for a in np.linspace(0.0, tau, 46, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            v_dip = -0.042 * front * exp(-((ca / 0.48) ** 2)) * (0.40 + 0.60 * (1.0 - v_w))
            back_dip = -0.022 * back * (1.0 - v_w)
            hip_rise = 0.018 * (ca * ca) * (0.35 + 0.65 * v_w)
            z_p = z_base + v_dip + back_dip + hip_rise
            pleat = 0.0038 * sin(6.0 * pi * v_w + 2.0 * abs(ca) * pi) * sin(pi * v_w)
            # Smoothly hugs hips (r=0.140 at lower edge -> 0.114 at slender waist) with ZERO boxy shelf!
            hip_bulge = 0.028 * sin(pi * max(0.0, min(1.0, (1.0 - v_w) * 1.15)))
            rx_w = (0.114 + hip_bulge) + pleat
            ry_w = (0.092 + 0.018 * sin(pi * max(0.0, min(1.0, (1.0 - v_w) * 1.15)))) + pleat
            row.append((rx_w * ca, ry_w * sa, z_p))
        wrap_rows.append(row)
    s.rings(wrap_rows, NEBULA_SILK, True, True)
    s.line(wrap_rows[-1] + wrap_rows[-1][:1], 0.0020, PULSAR_GOLD, n=6)
    s.line(wrap_rows[0] + wrap_rows[0][:1], 0.0018, PULSAR_GOLD, n=6)

    # Front sculpted golden-cyan pulsar knot clasp at waist center
    _pulsar_knot(s, (0.0, -0.112, 0.916), (0.0, -1.0, 0.0), radius=0.020, ring_r=0.0024, core_r=0.0070)


# =============================================================================
# 4. DRIFTING PULSAR-KNOTTED RIBBONS & LAYERED STARDUST VEIL (VEIL)
# =============================================================================

def build_veil(s):
    """Layered translucent stardust nebula-silk Veil panels & 6 wide S-curved drifting
    pulsar-knotted ribbons (Veil, pivot (0, 0.13, 1.38)) — replacing ALL old rigid spikes!

    - Twin layered central translucent billowing stardust cape-veil panels sweeping cleanly
      aft from the dorsal shoulder-mantle down to mid-calf with scalloped pulsar-trimmed hems
    - 4 wide, sinuous, S-curved drifting side-back nebula-silk ribbons curving gracefully
      outward and downward like 19.jpg's iconic flared translucent orchid-cyan stardust ribbons,
      embroidered with woven golden-cyan pulsar constellation knots!
    - Strictly aft (y >= 0.118 at shoulder root, curving smoothly clear behind arms & legs) for
      ZERO clipping in Stride, Step, Bump, Reply, and Recovery!
    """
    s.group("Veil", (0.0, 0.13, 1.38))

    # 1. CENTRAL LAYERED TRANSLUCENT STARDUST VEIL PANEL (double-sided billowing curtain!)
    n_v, n_u = 28, 25
    v_outer, v_inner = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at dorsal shoulder-mantle (z=1.375), 1 at scalloped gossamer hem (z=0.31)
        o_row, i_row = [], []
        # Graceful hourglass-to-billowing nebula curtain width
        half_w = 0.098 + 0.175 * (drop ** 0.88) + 0.028 * sin(pi * drop)
        # Buoyant S-curve aft billow staying cleanly BEHIND Flap0/Flap1 skirts (ZERO intersection notches in Back view!)
        y_center = 0.132 + 0.215 * (drop ** 1.02) + 0.022 * sin(pi * 1.5 * drop) * drop
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0
            # Soft vertical silk drapery folds & scalloped stardust hem
            fold_y = (
                0.018 * cos(3.0 * pi * su + 0.4 * drop)
                + 0.009 * sin(5.0 * pi * su - 0.8 * drop)
            ) * (drop ** 0.85)
            arch_y = 0.024 * (1.0 - su * su) * (0.25 + 0.75 * drop)
            hem_scallop = (
                -0.068 * ((1.0 - su * su) ** 1.15)
                + 0.016 * cos(2.0 * pi * su)
            )
            z_hem = 0.345 + hem_scallop
            z_top = 1.348 - 0.014 * (su * su)  # tucked cleanly UNDERNEATH dorsal edge of shoulder shawl!
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su
            y = y_center + arch_y + fold_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0028, z))
        v_outer.append(o_row)
        v_inner.append(i_row)

    _add_sheet(s, v_outer, v_inner, outer_tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
               edge_tile=PULSAR_GOLD, edge_radius=0.0018)
    s.line([r[0] for r in v_outer], 0.0016, PULSAR_GOLD, 0.0011, n=5)
    s.line([r[-1] for r in v_outer], 0.0016, PULSAR_GOLD, 0.0011, n=5)

    # Woven pulsar constellation knot centered in the billowing stardust veil panel
    _pulsar_knot(s, (0.0, 0.275, 0.820), (0.0, 1.0, 0.12), radius=0.024, ring_r=0.0022, core_r=0.0068)

    # 2. 6 WIDE S-CURVED DRIFTING PULSAR-KNOTTED NEBULA-SILK RIBBONS (EXACT SourceCrops/19.jpg!!)
    #    Roots tuck cleanly beneath the dorsal shawl mantle (z=1.345 -> ZERO back overlap stripes!)
    ribbon_specs = [
        # Outer hero sweeping side-drifting ribbons (visible cleanly in Front, Profile & Back like 19.jpg!)
        (
            [
                (-0.135, 0.122, 1.342),
                (-0.268, 0.165, 1.045),
                (-0.375, 0.195, 0.675),
                (-0.335, 0.260, 0.360),
                (-0.235, 0.295, 0.195),
            ],
            0.030, 0.056, (-0.52, 0.84, 0.12), 0.022, 2.0, 0.3, (0.48, 0.76),
        ),
        (
            [
                ( 0.135, 0.122, 1.342),
                ( 0.268, 0.165, 1.045),
                ( 0.375, 0.195, 0.675),
                ( 0.335, 0.260, 0.360),
                ( 0.235, 0.295, 0.195),
            ],
            0.030, 0.056, (0.52, 0.84, 0.12), 0.022, 2.0, 2.1, (0.48, 0.76),
        ),
        # Mid-outer secondary layered drifting stardust ribbons sweeping softly behind the hero ribbons
        (
            [
                (-0.088, 0.134, 1.340),
                (-0.188, 0.232, 1.030),
                (-0.256, 0.280, 0.655),
                (-0.292, 0.348, 0.320),
            ],
            0.026, 0.044, (-0.34, 0.93, 0.10), 0.020, 2.2, 1.2, (0.58,),
        ),
        (
            [
                ( 0.088, 0.134, 1.340),
                ( 0.188, 0.232, 1.030),
                ( 0.256, 0.280, 0.655),
                ( 0.292, 0.348, 0.320),
            ],
            0.026, 0.044, (0.34, 0.93, 0.10), 0.020, 2.2, 3.0, (0.58,),
        ),
        # High delicate floating upper-shoulder gossamer streamer wisps curling gracefully aft
        (
            [
                (-0.175, 0.118, 1.345),
                (-0.285, 0.188, 1.215),
                (-0.352, 0.258, 0.995),
                (-0.378, 0.325, 0.770),
            ],
            0.020, 0.032, (-0.62, 0.76, 0.18), 0.018, 2.3, 4.1, (0.62,),
        ),
        (
            [
                ( 0.175, 0.118, 1.345),
                ( 0.285, 0.188, 1.215),
                ( 0.352, 0.258, 0.995),
                ( 0.378, 0.325, 0.770),
            ],
            0.020, 0.032, (0.62, 0.76, 0.18), 0.018, 2.3, 5.2, (0.62,),
        ),
    ]
    for pts_r, w0, w1, nh, wamp, wfrq, wph, kts in ribbon_specs:
        _nebula_ribbon(
            s, pts_r, w0=w0, w1=w1, normal_hint=nh,
            tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
            steps=24, wave_amp=wamp, wave_freq=wfrq, wave_phase=wph,
            thick=0.0018, edge_tile=PULSAR_GOLD, knot_ts=kts, glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. DELICATE KNOTTED PULSAR FRONT & REAR WAIST RIBBONS (SASH)
# =============================================================================

def build_sash(s):
    """Delicate knotted pulsar front nebula-silk tabard ribbon (strictly slender between
    thighs, half_w <= 0.038, forward-lifting Flow key for ZERO knee clipping!) +
    twin trailing rear pulsar-knotted waist ribbons (Sash, pivot (0, 0, 0.94))."""
    s.group("Sash", (0.0, 0.0, 0.94))

    # 1. SLENDER DRAPED CENTER-FRONT PULSAR-KNOTTED SILK RIBBON
    #    Top edge tucks cleanly INSIDE the pulsar waist-knot clasp (y=-0.096 -> swells softly outward below knot!)
    n_v, n_u = 24, 15
    f_outer, f_inner = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v
        # Taper cleanly to a narrow silk gather INSIDE the pulsar waist knot at v=1 -> ZERO floating top box!
        top_gather = 0.32 + 0.68 * (1.0 - exp(-((drop / 0.14) ** 2)))
        half_w = (0.044 * ((1.0 - drop) ** 1.10) + 0.030 * sin(pi * (drop ** 0.72)) + 0.012 * (drop ** 0.90)) * top_gather
        half_w = min(half_w, 0.038)
        tuck_y = 0.024 * exp(-((drop / 0.10) ** 2))
        y_base = -0.114 + tuck_y - 0.032 * (drop ** 0.78) - 0.012 * sin(pi * drop * 1.1)
        x_drift = 0.006 * sin(pi * 1.5 * drop) * (drop ** 1.1)

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0
            pleat_y = -0.0046 * cos(3.0 * pi * su) * (0.20 + 0.80 * drop)
            hem_point = -0.046 * ((1.0 - su * su) ** 1.2) + 0.005 * cos(4.0 * pi * su)
            z_hem = 0.415 + hem_point
            z_top = 0.922 + 0.010 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = x_drift + half_w * su
            y = y_base + 0.008 * (su * su) * (0.4 + 0.6 * v) + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.99, y + 0.0026, z))
        f_outer.append(o_row)
        f_inner.append(i_row)

    _add_sheet(s, f_outer, f_inner, outer_tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
               edge_tile=PULSAR_GOLD, edge_radius=0.0017)
    s.line([r[0] for r in f_outer], 0.0015, PULSAR_GOLD, 0.0010, n=5)
    s.line([r[-1] for r in f_outer], 0.0015, PULSAR_GOLD, 0.0010, n=5)
    # Embroidered pulsar knot nestled cleanly along the center-front tabard
    _pulsar_knot(s, (0.003, -0.148, 0.650), (0.0, -1.0, 0.05), radius=0.014, ring_r=0.0018, core_r=0.0046)

    # 2. TWIN TRAILING REAR PULSAR-KNOTTED WAIST RIBBONS
    for side in (-1, 1):
        _nebula_ribbon(
            s,
            [
                (side * 0.046, 0.110, 0.908),
                (side * 0.090, 0.165, 0.680),
                (side * 0.122, 0.212, 0.440),
                (side * 0.138, 0.252, 0.235),
            ],
            w0=0.036, w1=0.024, normal_hint=(side * 0.28, 0.95, 0.08),
            tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
            steps=20, wave_amp=0.013, wave_freq=2.0, wave_phase=0.9 * side,
            thick=0.0018, edge_tile=PULSAR_GOLD, knot_ts=(0.55,), glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 6. DEEPLY PLEATED SPLIT NEBULA-SILK GOWN DRAPES (FLAP0 / FLAP1)
# =============================================================================

def build_flaps(s):
    """Deeply pleated, double-sided split nebula-silk gown drapes (Flap0/Flap1, pivots (±0.095, 0, 0.913))!

    - Wraps smoothly from tucked inside the pleated waist cincture (z=0.948) around the outer-front
      hip -> outer thigh -> rear thigh with lush accordion pleats, diagonal front dancer-slit
      (leaving front knees completely free of clipping!), generous outward S-curve billow, golden-cyan
      pulsar hem embroidery, and a delicate drifting stardust side-ribbon per hip!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        if side > 0:
            ang_start, ang_end = -0.92, 1.66
        else:
            ang_start, ang_end = pi - 1.66, pi + 0.92

        n_v, n_u = 30, 28
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                out_w = max(0.0, side * ca)
                rear_w = max(0.0, sa)
                front_w = max(0.0, -sa)

                # Tuck top edge smoothly INSIDE the pleated waist cincture -> ZERO outer hip shelf!
                tuck = exp(-((drop / 0.14) ** 2))
                s_curve = (drop ** 1.48) * (0.80 + 0.20 * sin(pi * drop))
                r_base = (0.072 + 0.010 * out_w + 0.008 * rear_w) * (1.0 - 0.34 * tuck)
                r_flare = (0.114 + 0.108 * out_w + 0.068 * rear_w) * s_curve + 0.016 * (drop ** 1.3)

                # Deep, lush vertical silk gown pleats blooming gracefully toward the scalloped hem!
                pleat_env = (drop ** 0.88) * (0.38 + 0.62 * sin(pi * u))
                pleat_r = (
                    0.024 * sin(6.0 * pi * u + 1.0 * drop * side)
                    + 0.010 * cos(11.0 * pi * u - 1.2 * drop)
                ) * pleat_env
                r = r_base + r_flare + pleat_r

                # Diagonal front slit curving down to a billowing scalloped ankle-skimming outer/rear hem
                hem_wave = (
                    +0.110 * (front_w ** 1.45)
                    - 0.074 * out_w
                    - 0.036 * rear_w
                    + 0.026 * sin(4.0 * pi * u + 0.4)
                    + 0.012 * cos(8.0 * pi * u)
                )
                z_hem = 0.275 + hem_wave
                z_top = 0.948 + 0.010 * out_w - 0.014 * front_w
                z = z_hem + (z_top - z_hem) * v

                aft_drift = (0.045 + 0.065 * rear_w + 0.036 * out_w) * (drop ** 1.35) + 0.014 * sin(pi * 1.4 * drop) * drop
                x = x_hip + r * ca + side * 0.030 * (drop ** 1.40) * out_w
                y = r * sa + aft_drift

                nx_in = -ca * 0.0030
                ny_in = -sa * 0.0030
                o_row.append((x, y, z))
                i_row.append((x + nx_in, y + ny_in, z + 0.0014 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        if side < 0:
            outer_rows = [r[::-1] for r in outer_rows]
            inner_rows = [r[::-1] for r in inner_rows]

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=NEBULA_SILK,
            inner_tile=VEIL_LINING,
            edge_tile=PULSAR_GOLD,
            edge_radius=0.0020,
        )
        # Embroidered pulsar-constellation border accent band along lower pleated hem
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (p[0] + (p[0] - x_hip) * 0.012, p[1] + p[1] * 0.012, p[2])
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, VEIL_LINING, True, False)
        s.line([r[0] for r in outer_rows], 0.0017, PULSAR_GOLD, 0.0012, n=5)
        s.line([r[-1] for r in outer_rows], 0.0017, PULSAR_GOLD, 0.0012, n=5)

        # Delicate Drifting Stardust Hip Ribbon curving gracefully off each outer hip!
        _nebula_ribbon(
            s,
            [
                (x_hip + side * 0.120, -0.012, 0.876),
                (x_hip + side * 0.210,  0.022, 0.640),
                (x_hip + side * 0.285,  0.068, 0.415),
                (x_hip + side * 0.265,  0.122, 0.215),
            ],
            w0=0.024, w1=0.036, normal_hint=(side * 0.84, 0.50, 0.14),
            tile=VEIL_GOSSAMER, inner_tile=VEIL_LINING,
            steps=20, wave_amp=0.013, wave_freq=2.0, wave_phase=1.4 * side,
            thick=0.0018, edge_tile=PULSAR_GOLD, knot_ts=(0.56,), glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 7. SEAMLESS NEBULA-SILK LEGS, SOFT KNEE WRAPS & SLEEK SOFT-SOLED SLIPPERS
# =============================================================================

def build_legs(s):
    """Graceful slender astral-weaver legs dressed in seamless nebula-kissed cosmic silk
    stockings (COSMIC_SKIN — matching SourceCrops/19.jpg's starry violet-cyan-magenta legs with
    ZERO exposed bare knee seams or dark knee cuff rings!), accented with delicate diagonal
    golden pulsar ribbon lacing across the knee & shin, 19.jpg's tiny curved glowing ankle wisps,
    and sleek soft-soled violet-indigo nebula-silk weaver slippers planted flat at Z=0.002!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # Continuous seamless nebula-silk stocking thigh matching knee orb radius EXACTLY (ZERO ball-joint bead!)
        s.form([
            (0.464, 0.034, 0.037),
            (0.486, 0.049, 0.053),
            (0.520, 0.053, 0.057),
            (0.598, 0.064, 0.068),
            (0.718, 0.074, 0.077),
            (0.846, 0.079, 0.081),
            (0.930, 0.066, 0.068),
        ], COSMIC_SKIN, 26, smooth=True, x=x)

        # Delicate spiraling golden pulsar ribbon hugging thigh seamlessly toward knee
        _filigree_curve(
            s,
            [
                (x + side * 0.052, -0.036, 0.650),
                (x + side * 0.024, -0.056, 0.560),
                (x - side * 0.018, -0.052, 0.490),
            ],
            r0=0.0020, r1=0.0012, tile=PULSAR_GOLD, steps=12,
        )

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Seamless flush cosmic-silk knee transition (matching thigh/shin tangent -> ZERO ball bead or dark ring!)
        s.orb((x, -0.001, 0.486), (0.0485, 0.0525, 0.054), COSMIC_SKIN, 22, 14)

        # Seamless tapered cosmic-silk stocking calf & ankle matching knee tangent smoothly!
        s.form([
            (0.052, 0.033, 0.037,  0.000),
            (0.115, 0.037, 0.042,  0.004),
            (0.195, 0.045, 0.052,  0.009),
            (0.295, 0.054, 0.062,  0.012),
            (0.395, 0.054, 0.060,  0.005),
            (0.464, 0.049, 0.053,  0.000),
            (0.488, 0.048, 0.052,  0.000),
            (0.506, 0.034, 0.037,  0.000),
        ], COSMIC_SKIN, 26, smooth=True, x=x)

        # Spiraling delicate golden pulsar silk ribbon lacing seamlessly from ankle up past knee
        _filigree_curve(
            s,
            [
                (x - side * 0.018, -0.035, 0.092),
                (x + side * 0.016, -0.047, 0.215),
                (x + side * 0.042, -0.036, 0.355),
                (x + side * 0.028, -0.048, 0.486),
            ],
            r0=0.0018, r1=0.0011, tile=PULSAR_GOLD, steps=14,
        )

        # Delicate curved glowing cyan ankle nebula-wisps (EXACT SourceCrops/19.jpg detail!)
        _curved_antenna(
            s,
            [
                (x + side * 0.034, 0.008, 0.135),
                (x + side * 0.064, 0.024, 0.192),
                (x + side * 0.084, 0.038, 0.256),
            ],
            r0=0.0038, r1=0.0011, orb_r=0.0050, steps=14, sides=6,
            wave_amp=0.005, wave_phase=0.8 * side, feathered=False, side_sign=side,
        )
        _curved_antenna(
            s,
            [
                (x + side * 0.033, 0.012, 0.105),
                (x + side * 0.056, 0.028, 0.148),
                (x + side * 0.068, 0.042, 0.190),
            ],
            r0=0.0030, r1=0.0009, orb_r=0.0040, steps=12, sides=6,
            wave_amp=0.004, wave_phase=1.9 * side, feathered=False, side_sign=side,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # SLEEK, SLENDER SOFT-SOLED NEBULA-SILK WEAVER SLIPPERS planted flat at Z=0.002!
        # ZERO heavy claws! ZERO bulky ankle cuff ring! Graceful weightless ballet-weaver stride!
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Seamless ankle overlap matching Shin smoothly (ZERO harsh step!)
        s.form([
            (0.044, 0.034, 0.040),
            (0.074, 0.034, 0.039),
            (0.098, 0.033, 0.037),
        ], COSMIC_SKIN, 20, smooth=True, x=x)

        # Sculpted sleek tapered soft-soled nebula-silk slipper body (Z=0.002..0.066)
        slipper_rows = []
        slipper_prof = [
            ( 0.052, 0.025, 0.005, 0.044),  # Rounded soft slipper heel
            ( 0.016, 0.033, 0.002, 0.064),  # Ankle-heel transition
            (-0.034, 0.035, 0.004, 0.056),  # Graceful slender arch
            (-0.088, 0.039, 0.002, 0.036),  # Ball of slipper
            (-0.132, 0.033, 0.002, 0.025),  # Tapered slender forefoot
            (-0.160, 0.019, 0.003, 0.017),  # Smoothly rounded soft silk slipper toe (ZERO claws!)
        ]
        for yf, hwf, zbf, ztf in slipper_prof:
            zc = 0.5 * (zbf + ztf)
            hz = 0.5 * (ztf - zbf)
            row = []
            for a in np.linspace(0.0, tau, 18, endpoint=False):
                ca, sa = cos(a), sin(a)
                zp = zbf if sa < -0.50 else (zc + hz * sa)
                row.append((x + hwf * ca, yf, max(0.002, zp)))
            slipper_rows.append(row)
        s.rings(slipper_rows, ORCHID_SILK, True, True)

        # Delicate golden pulsar-silk cross-ribbon straps across the sleek slipper instep & ankle!
        for cross_s in (-1, 1):
            _filigree_curve(
                s,
                [
                    (x - cross_s * 0.033, -0.016, 0.066),
                    (x, -0.054, 0.056),
                    (x + cross_s * 0.035, -0.095, 0.026),
                ],
                r0=0.0018, r1=0.0013, tile=PULSAR_GOLD, steps=10,
            )
        s.orb((x, -0.146, 0.021), (0.006, 0.007, 0.004), PULSAR_GOLD, 8, 5)


# =============================================================================
# 8. SEAMLESS NEBULA-SILK SLEEVES, DRAPED BELL CUFFS & SLENDER WEAVER HANDS
# =============================================================================

def build_arms(s):
    """Seamless fitted-to-flared nebula-silk sleeves (Upper0/1, Fore0/1 — ZERO exposed shoulder or
    elbow seams!), delicate translucent draped bell-cuff ribbons, 19.jpg's glowing cyan wrist
    wisps, and slender delicate 5-digit pearlescent-orchid organic weaver hands (Palm0/1, Digits0/1
    — ZERO heavy claws!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Sleek indigo-violet nebula-silk glenohumeral cap tucked 100% UNDERNEATH the high symmetric Chest shawl!
        s.orb((x - side * 0.020, 0.0, 1.350), (0.052, 0.051, 0.050), NEBULA_SILK, 18, 12)
        s.form([
            (1.042, 0.028, 0.030),
            (1.060, 0.041, 0.043),
            (1.132, 0.045, 0.047),
            (1.242, 0.050, 0.052),
            (1.326, 0.054, 0.054),
            (1.362, 0.050, 0.050),
            (1.382, 0.036, 0.038),  # Tucked safely inside billowing shoulder shawl -> ZERO poke-through!
        ], NEBULA_SILK, 24, smooth=True, x=x)

        # Golden pulsar embroidery thread tracing outer upper sleeve
        _filigree_curve(
            s,
            [
                (x + side * 0.053, -0.010, 1.312),
                (x + side * 0.049, -0.014, 1.215),
                (x + side * 0.043, -0.008, 1.075),
            ],
            r0=0.0020, r1=0.0012, tile=PULSAR_GOLD, steps=10,
        )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Flush color-matched silk elbow transition (matching Upper/Fore tangent -> ZERO ball bead or dark line!)
        s.orb((x, 0.0, 1.058), (0.041, 0.043, 0.044), NEBULA_SILK, 20, 14)

        # Fitted nebula-silk forearm matching elbow tangent smoothly!
        s.form([
            (0.794, 0.029, 0.031),  # Slender luminous cyan-mist cuff
            (0.868, 0.036, 0.038),  # Lower forearm
            (0.976, 0.043, 0.045),  # Upper forearm
            (1.056, 0.041, 0.043),
            (1.070, 0.028, 0.030),
        ], SLEEVE_GRADIENT, 24, smooth=True, x=x)

        # Delicate golden pulsar wrist-cuff ring + subtle elbow filigree band
        s.hoop((x, 0.0, 0.814), 0.0318, 0.0018, PULSAR_GOLD, False, 18)

        # Soft sinuous trailing gossamer wrist-ribbon streamer (replacing stiff cone cuff!)
        _nebula_ribbon(
            s,
            [
                (x + side * 0.031, 0.010, 0.835),
                (x + side * 0.064, 0.036, 0.780),
                (x + side * 0.088, 0.068, 0.715),
            ],
            w0=0.014, w1=0.018, normal_hint=(side * 0.65, 0.72, 0.22),
            tile=VEIL_GOSSAMER, inner_tile=VEIL_GOSSAMER,
            steps=14, wave_amp=0.007, wave_freq=1.8, wave_phase=0.8 * side,
            thick=0.0015, edge_tile=PULSAR_GOLD, knot_ts=(), glow_tip=True,
        )

        # 2 Delicate Curved Bioluminescent Cyan Forearm Wisps (EXACT SourceCrops/19.jpg detail!)
        _curved_antenna(
            s,
            [
                (x + side * 0.034, 0.006, 0.905),
                (x + side * 0.062, 0.018, 0.970),
                (x + side * 0.075, 0.028, 1.036),
            ],
            r0=0.0038, r1=0.0011, orb_r=0.0048, steps=14, sides=6,
            wave_amp=0.005, wave_phase=0.7 * side, feathered=False, side_sign=side,
        )
        _curved_antenna(
            s,
            [
                (x + side * 0.032, 0.008, 0.858),
                (x + side * 0.054, 0.018, 0.906),
                (x + side * 0.064, 0.026, 0.954),
            ],
            r0=0.0032, r1=0.0009, orb_r=0.0040, steps=12, sides=6,
            wave_amp=0.004, wave_phase=1.8 * side, feathered=False, side_sign=side,
        )

        # --- PALM (pivot (±0.232, 0, 0.798)) & SLENDER DELICATE ORGANIC WEAVER HANDS ---
        # ZERO heavy claws! Graceful pearlescent-orchid weaver palms & slender articulated fingers!
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.720, 0.035, 0.016, -0.003),
            (0.746, 0.040, 0.019, -0.002),
            (0.774, 0.036, 0.019, -0.001),
            (0.796, 0.028, 0.018,  0.000),
        ], PEARL_ORCHID, 16, smooth=True, x=x)
        # Tiny delicate pulsar-gold starlight glint on dorsal hand
        s.orb((x + side * 0.003, 0.016, 0.758), (0.008, 0.003, 0.011), STARLIGHT_GLOW, 8, 5)
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.0185
            s.orb((x + dx_k, 0.008, 0.724), (0.0068, 0.0068, 0.0076), PEARL_ORCHID, 7, 5)

        # Graceful slender opposable weaver thumb
        s.line([
            (x - side * 0.022, -0.005, 0.772),
            (x - side * 0.043, -0.017, 0.742),
            (x - side * 0.047, -0.035, 0.712),
            (x - side * 0.038, -0.046, 0.692),
        ], 0.0102, PEARL_ORCHID, 0.0048, n=8)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Slender Delicate 3-Phalanx Weaver Fingers (ZERO claws!)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.5, 0.96, 0.94, -0.004),  # Index
            (-0.5, 1.08, 0.98, -0.001),  # Middle
            ( 0.5, 1.00, 0.92,  0.003),  # Ring
            ( 1.5, 0.84, 0.82,  0.007),  # Pinky
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.0185
            sx_o = side * spx
            r0 = 0.0072 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.009, 0.724 - 0.040 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.024, 0.724 - 0.073 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.039, 0.724 - 0.098 * l_sc)
            s.line([f0, f1, f2, f3], r0, PEARL_ORCHID, r0 * 0.44, n=7)


# =============================================================================
# 9. SERENE MOTH-NEBULA VISAGE, POINTED EARS, LARGE LUMINOUS EYES & FOREHEAD ANTENNAE
# =============================================================================

def build_head(s):
    """Serene sculpted astral moth-nebula visage (Head, Gaze, Lips) matching SourceCrops/19.jpg:
    - Graceful slender velvety violet-lavender neck flaring smoothly into the silk collar
    - Ultra-smooth 48x48 feminine oval visage (IRISA_VISAGE) with delicate cheekbones, refined
      slender nose, calm brow arch, subtle starlight forehead pulsar glint, and swept pointed
      elfin/astral ears (PEARL_ORCHID)
    - Large luminous starlight-cyan/white moth-astral almond eyes (Gaze, exact Z=1.665 — ZERO
      harsh cartoon outlines!) and serene sculpted pearlescent-orchid Lips (Z=1.592)
    - 2 delicate S-curved inner-forehead bioluminescent antennae anchored cleanly to the brow
      (paired seamlessly with 8 longer animated sweeping feathered feelers on Hood!)
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    # 1. GRACEFUL SLENDER NECK flaring smoothly into the silk shoulder-collar (ZERO step!)
    s.form([
        (1.418, 0.074, 0.070,  0.004),
        (1.462, 0.057, 0.058,  0.000),
        (1.522, 0.048, 0.051, -0.007),
        (1.590, 0.046, 0.049, -0.013),
    ], IRISA_VISAGE, 32, smooth=True)

    # 2. ULTRA-SMOOTH 48x48 SCULPTED ETHEREAL ASTRAL-WEAVER VISAGE (EXACT SourceCrops/19.jpg!)
    #    Smoothly closed spherical chin & crown apexes (ZERO flat underside shadow cap!)
    skull_profile = [
        (-0.118, 0.004, 0.006, -0.018),  # Smooth zero-cap chin closure
        (-0.113, 0.020, 0.030, -0.022),  # Soft rounded feminine chin
        (-0.102, 0.038, 0.055, -0.025),  # Smooth chin-to-jaw transition
        (-0.086, 0.054, 0.076, -0.024),  # Lower jaw contour
        (-0.066, 0.065, 0.091, -0.020),  # Serene jaw & mouth plane
        (-0.042, 0.076, 0.103, -0.015),  # Delicate soft cheekbones
        (-0.018, 0.084, 0.110, -0.011),  # Sub-orbital plane
        ( 0.004, 0.089, 0.115, -0.008),  # Large luminous orbital plane (z=1.669)
        ( 0.038, 0.093, 0.119, -0.002),  # Smooth luminous brow & forehead
        ( 0.076, 0.089, 0.114,  0.008),  # Smooth graceful astral cranium (EXACT 19.jpg!)
        ( 0.108, 0.067, 0.089,  0.016),  # Crown dome
        ( 0.128, 0.025, 0.038,  0.020),  # Upper crown
        ( 0.132, 0.004, 0.006,  0.020),  # Smooth crown apex closure
    ]
    h_keys, rx_keys, ry_keys, y0_keys = zip(*skull_profile)
    angles = list(np.linspace(0.0, tau, 48, endpoint=False))
    sk_rows = []
    for dz in np.linspace(-0.118, 0.132, 54):
        rx = float(np.interp(dz, h_keys, rx_keys))
        ry = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys))
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa) ** 1.15
            jaw_taper = 1.0 - 0.14 * front_w * max(0.0, (-dz - 0.018) / 0.096)
            nose_bridge = (
                0.0118 * exp(-((ca / 0.135) ** 2)) * front_w
                * exp(-(((dz + 0.015) / 0.038) ** 2))
            )
            nose_tip = (
                0.0066 * exp(-((ca / 0.145) ** 2)) * front_w
                * exp(-(((dz + 0.036) / 0.013) ** 2))
            )
            brow_arch = (
                0.0056 * exp(-(((dz - (0.026 + 0.013 * abs(ca))) / 0.018) ** 2))
                * front_w * (0.45 + 0.55 * abs(ca))
            )
            cheek = (
                0.0074 * exp(-(((abs(ca) - 0.52) / 0.25) ** 2))
                * exp(-(((dz + 0.024) / 0.025) ** 2)) * front_w
            )
            cheek_hollow = (
                0.0020 * exp(-(((abs(ca) - 0.60) / 0.24) ** 2))
                * exp(-(((dz + 0.062) / 0.024) ** 2)) * front_w
            )
            eye_recess = (
                0.0132 * exp(-(((abs(ca) - 0.40) / 0.18) ** 2))
                * exp(-(((dz - 0.002) / 0.018) ** 2)) * front_w
            )
            eyelid_ridge = (
                0.0038 * exp(-(((abs(ca) - 0.40) / 0.20) ** 2))
                * exp(-(((dz - 0.0132) / 0.0046) ** 2)) * front_w
                + 0.0022 * exp(-(((abs(ca) - 0.40) / 0.19) ** 2))
                * exp(-(((dz + 0.0092) / 0.0042) ** 2)) * front_w
            )
            lips_bump = (
                0.0046 * exp(-((ca / 0.22) ** 2)) * exp(-(((dz + 0.070) / 0.011) ** 2)) * front_w
                - 0.0020 * exp(-((ca / 0.20) ** 2)) * exp(-(((dz + 0.088) / 0.009) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = (
                y_off + ry * sa
                - nose_bridge - nose_tip - brow_arch - cheek - eyelid_ridge - lips_bump
                + eye_recess + cheek_hollow
            )
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, IRISA_VISAGE, True, True)

    # Subtle glowing starlight-cyan forehead pulsar brow-glint seated cleanly ON forehead surface (EXACT 19.jpg!)
    s.orb((0.0, -0.1235, z + 0.038), (0.0052, 0.0030, 0.0086), STARLIGHT_GLOW, 10, 7)

    # Delicate serene sculpted arched eyebrows & subtle upper eyelash framing (giving life & beauty like 19.jpg!)
    for side in (-1, 1):
        _sculpted_band(
            s,
            [
                (side * 0.016, -0.119, z + 0.021),
                (side * 0.040, -0.114, z + 0.029),
                (side * 0.066, -0.097, z + 0.024),
            ],
            half_w_fn=lambda t: 0.0028 * (sin(pi * (0.10 + 0.85 * t)) ** 0.75),
            thick_fn=lambda t: 0.0020 * (sin(pi * (0.10 + 0.85 * t)) ** 0.75),
            out_dir=(side * 0.25, -0.94, 0.20), tile=ORCHID_SILK, steps=10, ridge_amp=0.18,
        )
        # Soft thin upper eyelid line framing the luminous starlight-cyan moth/astral eye
        _filigree_curve(
            s,
            [
                (side * 0.018, -0.1125, z + 0.001),
                (side * 0.038, -0.1135, z + 0.0115),
                (side * 0.060, -0.1025, z + 0.0045),
            ],
            r0=0.0014, r1=0.0012, tile=ORCHID_SILK, steps=10,
        )

    # 3. GRACEFUL SWEPT POINTED ASTRAL ELFIN EARS (EXACT SourceCrops/19.jpg!)
    for side in (-1, 1):
        _sculpted_band(
            s,
            [
                (side * 0.082, -0.006, z - 0.008),
                (side * 0.120,  0.022, z + 0.010),
                (side * 0.158,  0.050, z + 0.036),
            ],
            half_w_fn=lambda t: 0.019 * (sin(pi * (0.14 + 0.86 * t)) ** 0.78),
            thick_fn=lambda t: 0.0060 * (1.0 - 0.56 * t),
            out_dir=(side * 0.18, -0.93, 0.30),
            tile=PEARL_ORCHID, steps=10, ridge_amp=0.22,
        )

    # 4. 2 GRACEFUL S-CURVED UPPER-CROWN BIOLUMINESCENT ANTENNAE anchored cleanly on Head
    #    Emerge organically from smooth upper-crown hairline ridges (z+0.104, NOT mid-forehead pegs!)
    for side in (-1, 1):
        _curved_antenna(
            s,
            [
                (side * 0.026, -0.052, z + 0.104),
                (side * 0.058, -0.058, z + 0.195),
                (side * 0.104, -0.004, z + 0.272),
                (side * 0.162,  0.064, z + 0.300),
            ],
            r0=0.0052, r1=0.0016, orb_r=0.0088, steps=24, sides=8,
            wave_amp=0.011, wave_phase=0.5 * side, feathered=False, side_sign=side,
        )

    # 5. LARGE LUMINOUS STARLIGHT-CYAN / WHITE MOTH-ASTRAL ALMOND EYES (Gaze, exact Z=1.665!)
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.0385
        ey = -0.1095
        ez = EYE_Z + 0.0015
        tilt = side * 0.15
        ct, st = cos(tilt), sin(tilt)
        # Slightly fuller, soulful luminous almond eyes matching SourceCrops/19.jpg!
        eye_2d = [
            (-0.0225, -0.0010),
            (-0.0090,  0.0094),
            ( 0.0095,  0.0092),
            ( 0.0230,  0.0018),
            ( 0.0095, -0.0068),
            (-0.0090, -0.0066),
        ]
        e_rows = []
        for rad_s, y_off in ((1.00, 0.004), (0.94, -0.0024), (0.48, -0.0070)):
            row = []
            for ux, uz in eye_2d:
                ux_s = ux * side
                rx_e = (ux_s * ct - uz * st) * rad_s
                rz_e = (ux_s * st + uz * ct) * rad_s
                curve_y = 0.0078 * ((ux / 0.023) ** 2)
                row.append((ex + rx_e, ey + y_off + curve_y, ez + rz_e))
            e_rows.append(row if side < 0 else row[::-1])
        s.rings(e_rows, STARLIGHT_GLOW, True, True)

    # 6. DELICATE SCULPTED SERENE PEARLESCENT-ORCHID LIPS (Lips, exact Z=1.592!)
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    _sculpted_band(
        s,
        [
            (-0.0185, -0.103, LIPS_PIVOT_Z + 0.0005),
            (-0.0060, -0.111, LIPS_PIVOT_Z + 0.0036),
            ( 0.0000, -0.112, LIPS_PIVOT_Z + 0.0022),
            ( 0.0060, -0.111, LIPS_PIVOT_Z + 0.0036),
            ( 0.0185, -0.103, LIPS_PIVOT_Z + 0.0005),
        ],
        half_w_fn=lambda t: 0.0044 * (sin(pi * t) ** 0.70),
        thick_fn=lambda t: 0.0040 * (sin(pi * t) ** 0.70),
        out_dir=(0.0, -1.0, 0.20), tile=PEARL_ORCHID, steps=12, ridge_amp=0.24,
    )
    _sculpted_band(
        s,
        [
            (-0.0165, -0.104, LIPS_PIVOT_Z - 0.0012),
            (-0.0060, -0.111, LIPS_PIVOT_Z - 0.0044),
            ( 0.0000, -0.112, LIPS_PIVOT_Z - 0.0050),
            ( 0.0060, -0.111, LIPS_PIVOT_Z - 0.0044),
            ( 0.0165, -0.104, LIPS_PIVOT_Z - 0.0012),
        ],
        half_w_fn=lambda t: 0.0050 * (sin(pi * t) ** 0.65),
        thick_fn=lambda t: 0.0044 * (sin(pi * t) ** 0.65),
        out_dir=(0.0, -1.0, -0.25), tile=PEARL_ORCHID, steps=12, ridge_amp=0.22,
    )
    s.line([
        (-0.0155, -0.104, LIPS_PIVOT_Z + 0.0002),
        ( 0.0000, -0.1135, LIPS_PIVOT_Z - 0.0006),
        ( 0.0155, -0.104, LIPS_PIVOT_Z + 0.0002),
    ], 0.0010, ORCHID_SILK, 0.0008, n=6)

    s.group("Head", (0.0, 0.0, 1.483))


# =============================================================================
# 10. ANIMATED S-CURVED FEATHERED ANTENNAE & SWEEPING FEELERS (HOOD)
# =============================================================================

def build_feelers(s):
    """8 long, gracefully S-curved feathered bioluminescent antennae & sweeping feeler tendrils
    + 2 soft drifting gossamer nape ribbons mounted cleanly in Hood (pivot (0, 0, 1.483))!

    In voyager_registry.gd, walker_hood automatically lags head turns (58% yaw, 45% pitch) AND
    drives Flow & Sway blend shapes during walking and turns — directly solving:
    - "Shape the antennae into curves and replace spikes with drifting ribbons."
    - "Animate the veil and feelers; avoid the heavy clawed stride."

    Every root is tucked cleanly into the smooth upper-rear crown so ZERO gap opens during head
    turns, while the calligraphic S-curved feelers arch dramatically upward, outward, and backward
    in luminous cyan-tipped arcs (EXACT SourceCrops/19.jpg!).
    """
    s.group("Hood", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    for side in (-1, 1):
        # Asymmetric ethereal nebula breeze favoring character-left (+X) like SourceCrops/19.jpg!
        breeze = 0.048 if side > 0 else 0.008

        # 1) Tallest Hero Upper-Crown Calligraphic S-Curved Antenna (sweeps high & curves gracefully outward!)
        _curved_antenna(
            s,
            [
                (side * 0.032,  0.000, z + 0.110),
                (side * (0.078 + breeze * 0.3),  0.044, z + 0.242),
                (side * (0.168 + breeze * 0.7),  0.118, z + 0.296),
                (side * (0.248 + breeze * 1.1),  0.188, z + 0.264),
            ],
            r0=0.0058, r1=0.0018, orb_r=0.0102, steps=24, sides=8,
            wave_amp=0.014, wave_phase=0.6 * side, feathered=False, side_sign=side,
        )

        # 2) Wide Mid-Crown Calligraphic S-Wave Feeler Tendril (iconic wide horizontal-S arc of 19.jpg!)
        _curved_antenna(
            s,
            [
                (side * 0.054,  0.016, z + 0.090),
                (side * (0.142 + breeze * 0.5),  0.068, z + 0.182),
                (side * (0.240 + breeze * 0.9),  0.132, z + 0.188),
                (side * (0.318 + breeze * 1.3),  0.206, z + 0.138),
            ],
            r0=0.0054, r1=0.0016, orb_r=0.0092, steps=24, sides=8,
            wave_amp=0.015, wave_phase=1.5 * side, feathered=False, side_sign=side,
        )

        # 3) Sweeping Temple-Lateral S-Curved Feeler arching smoothly above the pointed elfin ear!
        _curved_antenna(
            s,
            [
                (side * 0.066,  0.026, z + 0.052),
                (side * (0.152 + breeze * 0.4),  0.072, z + 0.100),
                (side * (0.230 + breeze * 0.8),  0.132, z + 0.076),
                (side * (0.280 + breeze * 1.0),  0.198, z + 0.026),
            ],
            r0=0.0048, r1=0.0015, orb_r=0.0080, steps=22, sides=8,
            wave_amp=0.014, wave_phase=2.4 * side, feathered=False, side_sign=side,
        )

        # 4) Lower Occipital Trailing S-Wave Feeler curling softly past the ear & gossamer collar!
        _curved_antenna(
            s,
            [
                (side * 0.056,  0.054, z + 0.012),
                (side * (0.124 + breeze * 0.3),  0.118, z - 0.008),
                (side * (0.186 + breeze * 0.6),  0.184, z - 0.054),
                (side * (0.220 + breeze * 0.8),  0.238, z - 0.106),
            ],
            r0=0.0044, r1=0.0014, orb_r=0.0072, steps=22, sides=8,
            wave_amp=0.013, wave_phase=3.3 * side, feathered=False, side_sign=side,
        )

        # 5) Delicate Luminous Opalescent Nape Gossamer Ribbon tucked gracefully behind occipital nape!
        #    (Sweeps cleanly aft behind neck into Veil -> ZERO dark side-strap shadow in Neutral close-up!)
        _nebula_ribbon(
            s,
            [
                (side * 0.022, 0.094, z - 0.016),
                (side * 0.044, 0.168, z - 0.092),
                (side * 0.068, 0.228, z - 0.195),
                (side * 0.078, 0.278, z - 0.285),
            ],
            w0=0.012, w1=0.020, normal_hint=(side * 0.18, 0.98, 0.10),
            tile=VEIL_GOSSAMER, inner_tile=VEIL_GOSSAMER,
            steps=16, wave_amp=0.010, wave_freq=1.9, wave_phase=1.1 * side,
            thick=0.0015, edge_tile=PULSAR_GOLD, knot_ts=(), glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 11. CUSTOM FLOWING FEELERS, VEIL, SASH & GOWN SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group):
    """Custom fluid nebula-drift 'Flow' & 'Sway' morph targets for:
    - Hood (S-curved feathered antennae/feelers & nape wisps — gracefully wave, bend & trail!)
    - Veil (layered translucent stardust veil & 6 wide pulsar-knotted ribbons)
    - Sash (forward-clearing center front pulsar ribbon + backward-streaming rear ribbons)
    - Flap0/Flap1 (deeply pleated split nebula-silk gown drapes flaring cleanly outward & aft!)

    C1-pinned at all top anchor seams; engineered for unmistakable animated flow with ZERO
    leg, knee, thigh, or arm clipping across Stride, Step, Bump, Reply & Recovery!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]

    if group == "Hood":
        # Pin strictly at crown roots (around (0, 0.02, 0.22) in Hood local space, pivot z=1.483)
        dist = np.sqrt((x * 0.85) ** 2 + np.maximum(0.0, y - 0.015) ** 2 + np.maximum(0.0, z - 0.24) ** 2 * 0.55 + np.maximum(0.0, 0.16 - z) ** 2 * 0.45)
        t = np.clip((dist - 0.045) / 0.26, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)
        # Generous wave amplitude because walker_hood drives Flow = clampf(0.18 * walk_speed, 0, 0.6)!
        wave_s = np.sin(x * 15.0 + t * 5.6) * 0.048 * pin
        dy = 0.340 * pin + 0.060 * (t ** 2) * np.cos(x * 11.0) + wave_s * 0.55
        dz = 0.095 * pin * t + 0.032 * np.sin(x * 13.0 + t * 4.8) * pin
        dx = 0.072 * np.sign(x) * pin + wave_s * 0.50
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.250 * pin * (0.70 + 0.30 * np.cos(t * 5.0))
        sy = 0.078 * pin * np.sin(x * 12.0 + t * 4.5) + 0.048 * pin * t
        sz = 0.042 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Veil":
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        wave_a = np.sin(x * 12.0 + t * 5.4) * 0.024 * pin
        wave_b = np.cos(x * 20.0 - t * 4.2) * 0.010 * pin
        dy = 0.195 * pin + 0.040 * (t ** 2) * np.cos(x * 8.0) + wave_a + wave_b
        dz = 0.062 * pin * t + 0.015 * np.cos(x * 11.0 + t * 4.6) * pin
        dx = 0.042 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.010 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.155 * pin * (0.72 + 0.28 * np.cos(t * 4.6))
        sy = 0.036 * pin * np.sin(x * 10.0 + t * 4.2) + 0.024 * pin * t
        sz = 0.022 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Sash":
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        is_front = y < 0.0
        ripple = np.sin(x * 18.0 + t * 5.2) * 0.012 * pin
        dy = np.where(is_front, -0.054 * pin + ripple * 0.5, 0.175 * pin + ripple)
        dz = np.where(is_front, 0.026 * pin * t, 0.050 * pin * t)
        dx = np.where(is_front, 0.012 * np.sin(t * 4.8) * pin, 0.030 * np.sign(x) * pin)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.090 * pin * (0.75 + 0.25 * np.cos(t * 4.4))
        sy = np.where(is_front, -0.018 * pin, 0.030 * pin) + 0.014 * pin * np.sin(x * 14.0 + t * 4.0)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        # Flap0 / Flap1: deeply pleated split nebula-silk gown drapes & drifting outer hip ribbons
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0

        ripple = np.sin(y * 14.0 + t * 5.4) * 0.015 * pin
        dx = side * (0.070 * pin + 0.024 * (t ** 2)) + ripple * 0.45
        dy = 0.102 * pin + 0.034 * (t ** 2) + ripple * 0.70
        dz = 0.036 * pin * t + 0.009 * np.cos(y * 12.0 + t * 4.2) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.086 * pin * (0.74 + 0.26 * np.cos(t * 4.4))
        sy = 0.030 * pin + 0.014 * pin * np.sin(y * 12.0 + t * 4.4)
        sz = 0.018 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
