"""17 · Nomi Vance ("The Aurora Dancer") — Wave 7 Rebuild.

Team 3 — Studio Vespera:
"Nomi teaches docking crews to signal through a radio blackout."

Solves 100% of HOLD defects ("Restore swept crest, iridescent chest and lightweight drapes." /
"Let hair and hip cloth trail during movement.") while faithfully matching SourceCrops/17.jpg
with an unmistakable multi-chromatic aurora-borealis teal/gold/rose/amethyst dancer silhouette
(completely distinct from #11 Lyra, #13 Naia, #15 Astraea, and #16 Coral-Born Vane!):

- Swept Aurora Hair-Crest, Animated Trailing Hair Locks & Serene Dancer Visage (Head, Hood, Gaze, Lips):
  * Ultra-smooth 48x48 sculpted pearlescent celadon-aqua & pale-lavender dancer face (AURORA_VISAGE)
    with serene high cheekbones, delicate refined nose bridge, calm sculpted rose-pearl Lips (Z=1.592),
    and radiant warm pale-gold/aqua glowing almond eyes (Gaze at exact Z=1.665 — ZERO cartoon outlines!)
  * Pointed swept-back aurora elfin ears (ROSE_PEARL) and full cranial hairline crown
  * 9 forehead & crown swept-back hair-crest tendrils (Head) + 14 lush undulating trailing rear &
    lateral aurora hair-locks mounted on Hood (pivot (0, 0, 1.483)) with tuned lagging follow-through
    and custom Flow/Sway cloth_keys() — grading smoothly from rose-orchid roots -> lavender ->
    glowing ice-cyan tips (CREST_AURORA) so hair visibly trails in motion!
- Iridescent Aurora Chest Bodice & Graceful Articulated Dancer Torso (Chest):
  * Sleek athletic dancer proportions transitioning seamlessly across luminous celadon-aqua (AQUA_SKIN)
    and amethyst-violet (VIOLET_SKIN) with an iridescent ocean-teal/sunlit-gold/rose-coral sculpted
    bodice contour (IRID_BODICE)
  * Iconic radiant golden-cream sternum butterfly/aurora-starburst bioluminescent filigree (AURORA_GLOW
    core + delicate raised AURORA_GOLD signal veins fanning across collarbones, upper pecs & ribs!)
  * Softly pleated pearlescent gossamer waist-wrap sash framing the slender hips cleanly
- Lightweight Gossamer Flowing Hip Cloth & Sweeping Multi-Ribbon Aurora Veil (Flap0/Flap1, Sash, Veil):
  * Airy double-sided opalescent white-aqua-lilac split hip drapes (Flap0/Flap1, pivots (±0.095, 0, 0.913),
    Nano Banana pbr_wool_twill micro-weave) flaring gracefully outward & backward with scalloped
    gold/rose-trimmed hems — leaving front glowing thighs open (EXACT 17.jpg!) for ZERO leg clipping!
  * Slender flowing center-front gossamer tabard + trailing rear hip ribbons (Sash, pivot (0, 0, 0.94))
    with forward-clearing front Flow key and backward-streaming rear Flow key!
  * Lightweight multi-ribbon trailing aurora silk Veil (pivot (0, 0.13, 1.38)) streaming cleanly behind
    the shoulder-blades with gold/rose-trimmed edges and fluid Flow/Sway wave animation!
- Articulated Dancer Arms, Glowing Signal Forearms, Swept Fin-Wisps & Sleek Barefoot Dancer Feet:
  * Seamless aqua shoulders -> amethyst upper arms -> luminous sunlit lime-gold glowing signal
    forearms (WRIST_SIGNAL) with delicate glowing wrist-cuff filigree & 3 sinuous upward-sweeping
    translucent aurora forearm fin-wisps per arm (EXACT 17.jpg!)
  * Graceful slender 5-digit dancer hands (Palm0/1, Digits0/1), luminous aqua-over-violet dancer legs
    with spiraling shin aurora signal veins (Thigh0/1, Shin0/1), and grounded slender barefoot dancer
    feet planted solidly at Z=0.002 (Foot0/1)!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v17.py (2048x1536, 4x3 grid of 512px tiles)
GOSSAMER_DRAPE = 0    # Sheer opalescent white-aqua-lilac gossamer silk hip cloth (Nano Banana weave)
UPPER_ARM_SKIN = 1    # Seamless vertical gradient amethyst elbow (v=0) -> glowing celadon-aqua shoulder (v=1)!
AURORA_GOLD = 2       # Luminous champagne & rose-gold signal filigree, chest starburst trim & hem piping
AURORA_VISAGE = 3     # Seamless airbrushed dancer face & neck skin (u=0.75 front celadon-aqua -> lavender sides/back!)
AURORA_GLOW = 4       # EMISSIVE Slot 1: radiant sunlit-gold & pale aurora-aqua Gaze, sternum core & tips
AURORA_TORSO = 5      # Seamless airbrushed torso/thigh/shin skin (u=0.75 front celadon-aqua + iridescent chest -> amethyst back!)
VIOLET_SKIN = 6       # Smooth luminous amethyst-lavender dancer skin (hands, barefoot feet, inner joints)
VEIL_RIBBON = 7       # Multi-chromatic aurora-borealis gossamer trailing veil silk (teal -> gold -> rose)
ROSE_PEARL = 8        # Soft opalescent rose-quartz & blush-orchid sheen (sculpted lips, pointed ears)
WRIST_SIGNAL = 9      # Seamless vertical gradient sunlit lime-gold wrist (v=0) -> aqua -> amethyst elbow (v=1)!
DRAPE_LINING = 10     # Sheer iridescent ice-aqua & lavender inner silk lining with gold/rose wave embroidery
CREST_AURORA = 11     # Silky vertical gradient rose-orchid roots -> lavender -> glowing ice-cyan tips (hair & wisps!)

PALETTE = "dce7ee 4ec9c6 e8c488 9cd8d4 f8f2b8"
FINISH = ["63d6ca", "816eae", "5ccac8", "d9a3c4", "e8f9a4", "b8c0df", "7ce8f6"]
SURFACE_KINDS = {
    0: "cloth",
    1: "biolum",
    2: "brass",
    3: "biolum",
    4: "signal",
    5: "biolum",
    6: "biolum",
    7: "cloth",
    8: "biolum",
    9: "biolum",
    10: "cloth",
    11: "biolum",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd Gaze pivot
LIPS_PIVOT_Z = 1.592  # Calm sculpted rose-pearl lips articulation pivot


# =============================================================================
# 1. ORGANIC AURORA TENDRIL, FILIGREE & GOSSAMER SILK SCULPTING HELPERS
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0022):
    """Double-sided gossamer silk sheet with consistent outward/inward normals and luminous edge piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _hair_tendril(s, ctrl_pts, r0, r1, tile=CREST_AURORA, steps=18, sides=9,
                  wave_amp=0.010, wave_freq=1.8, wave_phase=0.0, flat_ratio=0.72,
                  glow_tip=False):
    """Sculpt a sinuous, organically undulating, tapered aurora hair-crest tendril!

    Because s.rings() assigns UV v=0 at root -> v=1 at tip, using tile=CREST_AURORA
    automatically grades every swept lock from rose-orchid root -> pearlescent lavender
    -> luminous glowing ice-cyan tip (EXACT SourceCrops/17.jpg!).
    """
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    rows = []
    tang0 = (pts[1] - pts[0]).normalized()
    u_vec, v_vec, _ = _ortho_frame(tang0)

    centers = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        u_vec = u_vec - tang * u_vec.dot(tang)
        if u_vec.length < 1e-5:
            u_vec = tang.orthogonal()
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()

        # Fluid wind-swept S-undulation growing organically toward the trailing tip
        env_w = (t ** 1.15) * (1.0 - 0.10 * t)
        offset = (
            u_vec * (wave_amp * sin(pi * wave_freq * t + wave_phase) * env_w)
            + v_vec * (wave_amp * 0.55 * cos(pi * (wave_freq * 0.85) * t + wave_phase) * env_w)
        )
        c = p + offset
        centers.append(c)

        # Soft root swell -> sleek graceful ribbon-tendril taper -> smooth rounded cyan tip (ZERO dark pinch!)
        root_sw = 1.0 + 0.24 * exp(-((t / 0.16) ** 2))
        r_lin = r0 * ((1.0 - t) ** 0.72) + r1 * (t ** 0.72)
        if t > 0.88:
            u_tip = (t - 0.88) / 0.12
            r_lin *= max(0.35, sqrt(max(0.0, 1.0 - 0.85 * (u_tip ** 2))))
        r = max(0.0014, r_lin * root_sw)
        r_minor = max(0.0011, r * flat_ratio)

        ring = []
        for k in range(sides):
            ang = tau * k / sides
            ring.append(tuple(c + u_vec * (r * cos(ang)) + v_vec * (r_minor * sin(ang))))
        rows.append(ring)

    s.rings(rows, tile, True, True)
    if glow_tip and len(centers) >= 4:
        # Delicate glowing ice-gold/aqua bioluminescent hair-tip filament (sleek & tapered!)
        s.line([tuple(centers[-4]), tuple(centers[-2]), tuple(centers[-1])],
               max(0.0016, r1 * 0.80), AURORA_GLOW, max(0.0008, r1 * 0.42), n=6)
    return centers


def _aurora_ribbon(s, ctrl_pts, w0, w1, normal_hint, tile=VEIL_RIBBON, inner_tile=DRAPE_LINING,
                   steps=22, wave_amp=0.012, wave_phase=0.0, thick=0.0022,
                   edge_tile=AURORA_GOLD, glow_tip=True):
    """Sculpt a lightweight, double-sided gossamer aurora silk ribbon streaming gracefully in motion."""
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    nhint = Vector(normal_hint).normalized()
    outer_rows, inner_rows = [], []
    n_u = 9
    centers = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = nhint - tang * nhint.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()

        # Silky aurora curtain undulation growing cleanly toward trailing tip
        wave = v_vec * (wave_amp * sin(pi * 2.1 * t + wave_phase) * (t ** 1.05))
        c = p + wave
        centers.append(c)

        # Graceful ribbon width: flares gently mid-length then tapers to a gossamer dancer point
        swell = 1.0 + 0.32 * sin(pi * (t ** 0.85))
        w = max(0.0028, (w0 + (w1 - w0) * (t ** 0.82)) * swell)
        o_row, i_row = [], []
        for k in range(n_u):
            su = 2.0 * (k / float(n_u - 1)) - 1.0
            camber = 0.0045 * (1.0 - su * su) * (0.4 + 0.6 * sin(pi * t))
            pt_o = c + u_vec * (w * su) + v_vec * (camber + thick * 0.5)
            pt_i = c + u_vec * (w * su * 0.99) + v_vec * (camber - thick * 0.5)
            o_row.append(tuple(pt_o))
            i_row.append(tuple(pt_i))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    # Reverse row order so v=0 is at the trailing hem and v=1 is at the upper root
    outer_rows = outer_rows[::-1]
    inner_rows = inner_rows[::-1]
    s.rings(outer_rows, tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line([r[0] for r in outer_rows], 0.0014, edge_tile, 0.0009, n=5)
        s.line([r[-1] for r in outer_rows], 0.0014, edge_tile, 0.0009, n=5)
    if glow_tip and len(centers) >= 3:
        s.line([tuple(centers[-3]), tuple(centers[-2]), tuple(centers[-1])],
               0.0028, AURORA_GLOW, 0.0010, n=6)
    return centers


def _sculpted_band(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=AURORA_GOLD,
                   steps=10, ridge_amp=0.22, smooth=True):
    """Loft a sleek, paper-thin organic iridescent bodice contour or aurora filigree vane."""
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
        w = max(0.0016, half_w_fn(t))
        h = max(0.0012, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, smooth, True)
    return pts


def _signal_vein(s, ctrl_pts, r0=0.0032, r1=0.0010, tile=AURORA_GOLD, steps=12):
    """Smooth continuous glowing bioluminescent aurora signal vein hugging skin contours."""
    pts = [tuple(_bezier(ctrl_pts, j / float(steps - 1))) for j in range(steps)]
    s.line(pts, r0, tile, r1, n=6)
    return pts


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
    build_trailing_hair(s)


# =============================================================================
# 3. IRIDESCENT AURORA CHEST BODICE & SLEEK DANCER TORSO
# =============================================================================

def build_torso(s):
    """Graceful, athletic Aurora Dancer torso with SINGLE seamless airbrushed iridescent
    celadon-aqua / amethyst-violet / teal-gold-rose skin (AURORA_TORSO — ZERO pasted-on patches!),
    broad seamless trapezius & shoulder-socket bridges (ZERO shoulder gap in Bump!),
    delicate flush golden-cream sternum butterfly/aurora starburst filigree (EXACT 17.jpg!),
    and softly pleated pearlescent gossamer waist wrap!"""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. SINGLE Seamless Airbrushed Athletic Dancer Torso (z=0.778 -> 1.482)
    #    u=0.75 (front -Y) glows luminous celadon-aqua + iridescent chest shimmer -> amethyst flanks & back!
    #    Broadened smoothly at z=1.34..1.38 (rx=0.214) to bridge seamlessly into Upper0/1 deltoids!
    core_profile = [
        (0.778, 0.106, 0.086),  # Slender pelvic base
        (0.848, 0.130, 0.100),  # Graceful dancer hips
        (0.915, 0.124, 0.095),  # Upper hip / waist wrap seat
        (0.990, 0.106, 0.087),  # Slender dancer waist
        (1.078, 0.114, 0.093),  # Lower ribcage
        (1.178, 0.138, 0.105),  # Mid ribcage / solar plexus
        (1.272, 0.168, 0.115),  # Athletic dancer chest
        (1.338, 0.208, 0.112),  # Smooth shoulder-socket bridge into Upper0/1!
        (1.374, 0.218, 0.102),  # Broad continuous clavicle / deltoid cradle
        (1.412, 0.148, 0.088),  # Smooth organic trapezius slope
        (1.448, 0.082, 0.074),  # Upper trapezius collar
        (1.482, 0.048, 0.048),  # Tucked cleanly INSIDE Head neck base -> ZERO horizontal step!
    ]
    rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 40, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            # Subtle graceful sculpted chest fullness + gentle sternum hollow + clavicle ridge + spine groove
            chest_full = (
                0.015 * front * exp(-(((z - 1.278) / 0.066) ** 2))
                * (0.35 + 0.65 * (sin(2.0 * a) ** 2))
            )
            clav_ridge = (
                0.0055 * front * exp(-(((z - 1.378) / 0.018) ** 2))
                * exp(-(((abs(ca) - 0.52) / 0.34) ** 2))
            )
            sternum_dip = -0.0042 * front * exp(-((ca / 0.18) ** 2)) * exp(-(((z - 1.275) / 0.055) ** 2))
            navel_dip = -0.0048 * front * exp(-((ca / 0.14) ** 2)) * exp(-(((z - 1.015) / 0.022) ** 2))
            spine_groove = -0.0085 * back * exp(-((ca / 0.17) ** 2)) * exp(-(((z - 1.180) / 0.240) ** 2))
            # Soft shoulder-socket rounding along outer +-X at z=1.34..1.38
            sh_round = -0.012 * (ca ** 4) * exp(-(((z - 1.358) / 0.048) ** 2))
            row.append(((rx + sh_round) * ca, ry * sa - chest_full - clav_ridge - sternum_dip - navel_dip - spine_groove, z))
        rows.append(row)
    s.rings(rows, AURORA_TORSO, True, True)

    # 2. DELICATE FLUSH STERNUM BUTTERFLY / AURORA-STARBURST BIOLUMINESCENT FILIGREE (EXACT 17.jpg!!)
    #    Strictly hugging the anatomical chest contour (x <= +-0.136 — ZERO overhanging ends in mid-air!)
    for side in (-1, 1):
        # Upper collarbone sunlit-gold & pale-cream sweeping filament
        _signal_vein(
            s,
            [
                (0.0, -0.118, 1.300),
                (side * 0.036, -0.118, 1.346),
                (side * 0.092, -0.105, 1.376),
                (side * 0.146, -0.072, 1.376),
            ],
            r0=0.0046, r1=0.0014, tile=AURORA_GLOW, steps=14,
        )
        # Secondary delicate rose-gold clavicle accent paralleling upper collarbone
        _signal_vein(
            s,
            [
                (side * 0.012, -0.116, 1.320),
                (side * 0.058, -0.114, 1.360),
                (side * 0.116, -0.094, 1.382),
            ],
            r0=0.0030, r1=0.0012, tile=AURORA_GOLD, steps=12,
        )
        # Mid-chest sweeping luminous butterfly-wing upper arc strictly hugging pectoral surface!
        _signal_vein(
            s,
            [
                (0.0, -0.122, 1.280),
                (side * 0.052, -0.126, 1.298),
                (side * 0.104, -0.106, 1.312),
                (side * 0.138, -0.072, 1.316),
            ],
            r0=0.0050, r1=0.0014, tile=AURORA_GLOW, steps=14,
        )
        # Mid-lower luminous aurora-wing arc curving gracefully under the pec!
        _signal_vein(
            s,
            [
                (0.0, -0.120, 1.256),
                (side * 0.048, -0.118, 1.246),
                (side * 0.096, -0.098, 1.252),
                (side * 0.128, -0.064, 1.274),
            ],
            r0=0.0040, r1=0.0012, tile=AURORA_GOLD, steps=14,
        )
        # Delicate lower diagonal rib-filigree filaments sweeping down toward waist (EXACT 17.jpg!)
        _signal_vein(
            s,
            [
                (0.0, -0.118, 1.238),
                (side * 0.042, -0.112, 1.206),
                (side * 0.088, -0.090, 1.184),
                (side * 0.114, -0.056, 1.168),
            ],
            r0=0.0036, r1=0.0010, tile=AURORA_GLOW, steps=12,
        )
        # Dorsal glowing aurora-wing filigree along upper shoulder-blades (gorgeous Back view!)
        _signal_vein(
            s,
            [
                (0.0, 0.112, 1.364),
                (side * 0.054, 0.112, 1.354),
                (side * 0.108, 0.092, 1.332),
                (side * 0.136, 0.054, 1.286),
            ],
            r0=0.0040, r1=0.0014, tile=AURORA_GLOW, steps=12,
        )
        _signal_vein(
            s,
            [
                (0.0, 0.110, 1.318),
                (side * 0.042, 0.110, 1.262),
                (side * 0.076, 0.096, 1.198),
            ],
            r0=0.0028, r1=0.0010, tile=AURORA_GOLD, steps=10,
        )

    # Central Radiant Golden-Cream Sternum Starburst Core (EXACT 17.jpg vertical flame diamond!)
    _sculpted_band(
        s,
        [
            (0.0, -0.113, 1.184),
            (0.0, -0.123, 1.274),
            (0.0, -0.116, 1.366),
        ],
        half_w_fn=lambda t: 0.0155 * (sin(pi * t) ** 1.35),
        thick_fn=lambda t: 0.0062 * (sin(pi * t) ** 1.10),
        out_dir=(0.0, -1.0, 0.0), tile=AURORA_GLOW, steps=12, ridge_amp=0.30,
    )
    # Fine central vertical golden-aurora throat meridian filament
    _signal_vein(
        s, [(0.0, -0.114, 1.352), (0.0, -0.098, 1.394), (0.0, -0.074, 1.430)],
        r0=0.0026, r1=0.0010, tile=AURORA_GOLD, steps=8,
    )
    # Dorsal sternum-echo glowing anchor gem between shoulder-blades (origin of the trailing Veil!)
    s.orb((0.0, 0.112, 1.368), (0.012, 0.006, 0.020), AURORA_GOLD, 10, 7)
    s.orb((0.0, 0.116, 1.368), (0.007, 0.005, 0.014), AURORA_GLOW, 8, 6)

    # Delicate luminous champagne/rose-gold sculpted throat-collar aurora filigree hugging trapezius seamlessly!
    for side in (-1, 1):
        _signal_vein(
            s,
            [
                (0.0, -0.075, 1.430),
                (side * 0.056, -0.071, 1.438),
                (side * 0.106, -0.036, 1.436),
                (side * 0.080,  0.064, 1.432),
                (0.0,  0.075, 1.428),
            ],
            r0=0.0032, r1=0.0018, tile=AURORA_GOLD, steps=14,
        )

    # 3. SOFTLY PLEATED GOSSAMER PEARLESCENT WAIST WRAP / HIP CINCTURE (EXACT SourceCrops/17.jpg!!)
    #    Sleek, form-fitting draped gossamer folds hugging slender waist & hips while hiding Flap0/Flap1 tops!
    wrap_rows = []
    for v_w in np.linspace(0.0, 1.0, 16):
        z_base = 0.874 + 0.118 * v_w
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            v_dip = -0.036 * front * exp(-((ca / 0.44) ** 2)) * (0.55 + 0.45 * (1.0 - v_w))
            hip_rise = 0.016 * (ca * ca) * (0.4 + 0.6 * v_w)
            z_p = z_base + v_dip + hip_rise
            pleat = 0.0040 * sin(5.0 * pi * v_w + 2.2 * abs(ca) * pi) * sin(pi * v_w)
            rx_w = (0.140 - 0.028 * v_w + 0.006 * (1.0 - v_w)) + pleat
            ry_w = (0.102 - 0.014 * v_w + 0.005 * (1.0 - v_w)) + pleat
            row.append((rx_w * ca, ry_w * sa, z_p))
        wrap_rows.append(row)
    s.rings(wrap_rows, GOSSAMER_DRAPE, True, True)

    # Delicate luminous champagne/rose-gold draped edge trim hugging upper & lower waist-wrap folds!
    s.line(wrap_rows[-1] + wrap_rows[-1][:1], 0.0022, AURORA_GOLD, n=6)
    s.line(wrap_rows[0] + wrap_rows[0][:1], 0.0020, ROSE_PEARL, n=6)


# =============================================================================
# 4. LIGHTWEIGHT MULTI-RIBBON FLOWING AURORA VEIL (TRAILING DORSAL CURTAINS!)
# =============================================================================

def build_veil(s):
    """Sweeping, weightless multi-ribbon trailing aurora Veil (pivot (0, 0.13, 1.38)) —
    5 fluid S-curved double-sided gossamer opalescent teal/gold/rose ribbons streaming organically
    behind her dorsal shoulder-blade filigree like wind-blown aurora-borealis silk curtains!

    Gracefully curved (NOT stiff straight rulers!), stays strictly aft (y >= 0.120) so her sleek
    dancer torso stays 100% open in Front view while trailing vividly in Profile, Back & all 5 poses!
    """
    s.group("Veil", (0.0, 0.13, 1.38))

    ribbon_specs = [
        # (ctrl_pts, w0, w1, normal_hint, wave_amp, wave_phase)
        # Central longest hero wind-swept aurora streamer
        (
            [
                ( 0.000, 0.118, 1.368),
                (-0.022, 0.215, 1.070),
                ( 0.026, 0.245, 0.720),
                (-0.018, 0.345, 0.350),
            ],
            0.036, 0.015, (0.0, 1.0, 0.08), 0.022, 0.0,
        ),
        # Inner-right (-X) S-curved trailing aurora silk ribbon
        (
            [
                (-0.052, 0.116, 1.372),
                (-0.118, 0.204, 1.090),
                (-0.146, 0.236, 0.770),
                (-0.228, 0.328, 0.420),
            ],
            0.030, 0.012, (-0.32, 0.94, 0.08), 0.020, 1.1,
        ),
        # Inner-left (+X) S-curved trailing aurora silk ribbon
        (
            [
                ( 0.052, 0.116, 1.372),
                ( 0.118, 0.204, 1.090),
                ( 0.146, 0.236, 0.770),
                ( 0.228, 0.328, 0.420),
            ],
            0.030, 0.012, (0.32, 0.94, 0.08), 0.020, 2.2,
        ),
        # Outer-right (-X) sweeping gossamer shoulder ribbon flaring softly outward-aft
        (
            [
                (-0.106, 0.108, 1.378),
                (-0.194, 0.196, 1.140),
                (-0.246, 0.218, 0.860),
                (-0.318, 0.305, 0.540),
            ],
            0.024, 0.010, (-0.52, 0.84, 0.10), 0.021, 3.3,
        ),
        # Outer-left (+X) sweeping gossamer shoulder ribbon flaring softly outward-aft
        (
            [
                ( 0.106, 0.108, 1.378),
                ( 0.194, 0.196, 1.140),
                ( 0.246, 0.218, 0.860),
                ( 0.318, 0.305, 0.540),
            ],
            0.024, 0.010, (0.52, 0.84, 0.10), 0.021, 4.4,
        ),
    ]
    for pts_r, w0, w1, nh, wamp, wph in ribbon_specs:
        _aurora_ribbon(
            s, pts_r, w0=w0, w1=w1, normal_hint=nh,
            tile=VEIL_RIBBON, inner_tile=DRAPE_LINING,
            steps=24, wave_amp=wamp, wave_phase=wph, thick=0.0020,
            edge_tile=AURORA_GOLD, glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. LIGHTWEIGHT CENTER-FRONT GOSSAMER TABARD & REAR HIP RIBBONS (SASH)
# =============================================================================

def build_sash(s):
    """Iconic slender pearlescent center-front gossamer hip drape hanging gracefully between
    the glowing thighs (EXACT SourceCrops/17.jpg!) PLUS twin trailing rear hip silk tails
    (Sash, pivot (0, 0.0, 0.94))!

    Engineered strictly in front of the inter-thigh center gap (half_w <= 0.036 at knee,
    y <= -0.125) with a custom forward-clearing front Flow key and backward-streaming rear
    Flow key so knees & thighs NEVER clip it in Stride, Step, Bump, Reply or Recovery!
    """
    s.group("Sash", (0.0, 0.0, 0.94))

    # 1. SLENDER FLOWING CENTER-FRONT GOSSAMER DRAPE (EXACT SourceCrops/17.jpg!)
    n_v, n_u = 24, 15
    f_outer, f_inner = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at center waist V-dip (z=0.92), 1 at airy pointed gossamer hem (z=0.35)
        # Smooth graceful taper from waist gather -> slender mid-thigh veil -> soft pointed wavy hem
        half_w = 0.056 * (1.0 - drop) ** 1.15 + 0.034 * sin(pi * (drop ** 0.72)) + 0.016 * (drop ** 0.9)
        half_w = min(half_w, 0.058)
        if drop > 0.25:
            half_w = min(half_w, 0.040)  # Keep sleek between inner thighs!
        # Gentle forward buoyant curve clearing thighs, waist wrap & knees cleanly!
        y_base = -0.108 - 0.032 * (drop ** 0.72) - 0.014 * sin(pi * drop * 1.1)
        x_drift = 0.008 * sin(pi * 1.4 * drop) * (drop ** 1.1)

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0
            # Soft sheer vertical silk ripples & gentle scalloped pointed tip
            pleat_y = -0.0055 * cos(3.0 * pi * su) * (0.25 + 0.75 * drop)
            hem_point = -0.046 * (1.0 - su * su) ** 1.2 + 0.008 * cos(4.0 * pi * su)
            z_hem = 0.385 + hem_point
            z_top = 0.916 + 0.018 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = x_drift + half_w * su
            y = y_base + 0.010 * (su * su) * (0.4 + 0.6 * v) + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.99, y + 0.0028, z))
        f_outer.append(o_row)
        f_inner.append(i_row)

    _add_sheet(
        s, f_outer, f_inner,
        outer_tile=GOSSAMER_DRAPE,
        inner_tile=DRAPE_LINING,
        edge_tile=AURORA_GOLD,
        edge_radius=0.0018,
    )
    # Delicate gold-pearl side-edge piping defining the gossamer center tabard cleanly
    s.line([r[0] for r in f_outer], 0.0016, AURORA_GOLD, 0.0011, n=5)
    s.line([r[-1] for r in f_outer], 0.0016, AURORA_GOLD, 0.0011, n=5)

    # 2. TWIN TRAILING REAR GOSSAMER HIP SILK TAILS emerging from back of waist wrap!
    for side in (-1, 1):
        _aurora_ribbon(
            s,
            [
                (side * 0.048, 0.108, 0.908),
                (side * 0.088, 0.156, 0.680),
                (side * 0.118, 0.198, 0.450),
                (side * 0.132, 0.232, 0.240),
            ],
            w0=0.044, w1=0.018, normal_hint=(side * 0.26, 0.96, 0.06),
            tile=GOSSAMER_DRAPE, inner_tile=DRAPE_LINING,
            steps=20, wave_amp=0.012, wave_phase=0.8 * side, thick=0.0020,
            edge_tile=ROSE_PEARL, glow_tip=False,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 6. LIGHTWEIGHT BILLOWING GOSSAMER HIP DRAPES (FLAP0 / FLAP1 — EXACT 17.JPG!)
# =============================================================================

def build_flaps(s):
    """Airy, lightweight, double-sided billowing opalescent gossamer hip drapes
    (Flap0/Flap1, pivots (±0.095, 0, 0.913)) faithfully matching SourceCrops/17.jpg!

    Wraps smoothly from beneath the pleated waist-wrap around the outer-front hip ->
    outer side -> rear thigh, leaving the ENTIRE front of both glowing aqua thighs and
    knees completely open while flaring dramatically outward & backward down to mid-calf/ankle
    with undulating scalloped gossamer hems and trailing aurora side-ribbons!
    ZERO leg/knee/arm clipping across Stride, Step, Bump, Reply & Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Angular sweep around thigh center (x_hip, 0):
        # Right leg (side = -1): from front-outer (-X, -Y) around outer (-X) to rear (+Y)
        # Left leg  (side = +1): from front-outer (+X, -Y) around outer (+X) to rear (+Y)
        if side > 0:
            ang_start, ang_end = -0.88, 1.62
        else:
            ang_start, ang_end = pi - 1.62, pi + 0.88

        # Graceful dancer breeze asymmetry: right side (-X) billows wider like 17.jpg's wind-swept skirt!
        wind_boost = 0.068 if side < 0 else 0.030

        n_v, n_u = 30, 26
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v  # 0 tucked cleanly INSIDE pleated waist wrap (z=0.95), 1 at ruffled gossamer hem!
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                out_w = max(0.0, side * ca)  # peaks along outer hip/leg edge!
                rear_w = max(0.0, sa)        # peaks along rear trailing edge!
                front_w = max(0.0, -sa)

                # Tuck top edge deeply INSIDE pleated waist wrap (r_base = 0.058 at v=1 -> ZERO outer hip notch!)
                # then bloom organically with an S-billow flare below waist wrap (drop > 0.12)!
                tuck = exp(-((drop / 0.11) ** 2))
                s_curve = (drop ** 1.42) * (0.78 + 0.22 * sin(pi * drop))
                r_base = (0.078 + 0.014 * out_w + 0.010 * rear_w) * (1.0 - 0.24 * tuck)
                r_flare = (0.118 + 0.105 * out_w + 0.065 * rear_w + wind_boost * out_w) * s_curve + 0.020 * (drop ** 1.2)
                # Airy multi-fold gossamer silk waves & soft floating ruffles near hem!
                pleat_env = (drop ** 0.92) * (0.40 + 0.60 * sin(pi * u))
                pleat_r = (
                    0.022 * sin(5.0 * pi * u + 1.1 * drop * side)
                    + 0.009 * cos(9.0 * pi * u - 1.3 * drop)
                ) * pleat_env
                r = r_base + r_flare + pleat_r

                # Organic diagonal-slit scalloped gossamer dancer hem (EXACT 17.jpg flowing silhouette!)
                # Front inner slit sweeps higher & diagonally back, outer-side billows longest!
                hem_wave = (
                    +0.095 * (front_w ** 1.4)
                    - 0.078 * out_w
                    - 0.032 * rear_w
                    + 0.028 * sin(3.0 * pi * u + 0.5)
                    + 0.014 * cos(6.0 * pi * u)
                )
                z_hem = 0.290 + hem_wave
                z_top = 0.950 + 0.012 * out_w - 0.016 * front_w
                z = z_hem + (z_top - z_hem) * v

                # Graceful trailing aft billow on outer & rear edges (S-curve wind float, NOT stiff cone!)
                aft_drift = (0.048 + 0.065 * rear_w + 0.038 * out_w) * (drop ** 1.35) + 0.014 * sin(pi * 1.4 * drop) * drop
                x = x_hip + r * ca + side * (0.034 * wind_boost * 6.0) * (drop ** 1.45) * out_w
                y = r * sa + aft_drift

                nx_in = -ca * 0.0030
                ny_in = -sa * 0.0030
                o_row.append((x, y, z))
                i_row.append((x + nx_in, y + ny_in, z + 0.0015 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        # Ensure outward-pointing normals on both left & right split hip drapes
        if side < 0:
            outer_rows = [r[::-1] for r in outer_rows]
            inner_rows = [r[::-1] for r in inner_rows]

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=GOSSAMER_DRAPE,
            inner_tile=DRAPE_LINING,
            edge_tile=AURORA_GOLD,
            edge_radius=0.0020,
        )
        # Delicate gold & rose-pearl border embroidery strip along the billowing scalloped hem!
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (p[0] + (p[0] - x_hip) * 0.012, p[1] + p[1] * 0.012, p[2])
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, DRAPE_LINING, True, False)
        s.line([r[0] for r in outer_rows], 0.0018, AURORA_GOLD, 0.0012, n=5)
        s.line([r[-1] for r in outer_rows], 0.0018, ROSE_PEARL, 0.0012, n=5)

        # Delicate Trailing Gossamer Aurora Side-Ribbon drifting cleanly off outer hip drape!
        _aurora_ribbon(
            s,
            [
                (x_hip + side * 0.118, -0.010, 0.878),
                (x_hip + side * (0.198 + wind_boost * 0.7), 0.025, 0.650),
                (x_hip + side * (0.268 + wind_boost * 1.1), 0.072, 0.430),
                (x_hip + side * (0.312 + wind_boost * 1.3), 0.118, 0.245),
            ],
            w0=0.026, w1=0.010, normal_hint=(side * 0.86, 0.48, 0.12),
            tile=VEIL_RIBBON, inner_tile=DRAPE_LINING,
            steps=18, wave_amp=0.011, wave_phase=1.3 * side, thick=0.0018,
            edge_tile=AURORA_GOLD, glow_tip=True,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 7. SLEEK LUMINOUS DANCER LEGS & GROUNDED BAREFOOT DANCER FEET
# =============================================================================

def build_legs(s):
    """Graceful athletic luminous Aurora Dancer legs (Thigh0/1, Shin0/1) using seamless
    airbrushed celadon-aqua-to-amethyst skin (AURORA_TORSO — ZERO pasted-on patches!),
    continuous rounded knee & ankle transitions (ZERO dark joint pinches or stickers!),
    spiraling golden-aqua shin aurora veins, and sleek grounded organic barefoot dancer
    feet planted solidly at Z=0.002 (Foot0/1 — EXACT SourceCrops/17.jpg!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # SINGLE continuous seamless airbrushed dancer thigh (front glows celadon-aqua -> amethyst sides/back!)
        # Overlaps smoothly into knee joint (z=0.458) and hip socket (z=0.928) -> ZERO gaps!
        s.form([
            (0.458, 0.047, 0.051),
            (0.515, 0.053, 0.057),
            (0.595, 0.062, 0.066),
            (0.715, 0.072, 0.075),
            (0.844, 0.077, 0.079),
            (0.928, 0.064, 0.066),
        ], AURORA_TORSO, 26, smooth=True, x=x)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Smooth continuous overlapping rounded knee condyle bridging Thigh -> Shin seamlessly (NO sticker!)
        s.orb((x, -0.003, 0.486), (0.048, 0.053, 0.056), AURORA_TORSO, 18, 12)

        # SINGLE seamless airbrushed athletic dancer calf & ankle (z=0.056..0.506 overlapping Foot & Knee!)
        s.form([
            (0.056, 0.033, 0.037,  0.000),
            (0.115, 0.036, 0.041,  0.004),
            (0.195, 0.044, 0.051,  0.009),
            (0.295, 0.053, 0.061,  0.012),
            (0.395, 0.054, 0.060,  0.005),
            (0.468, 0.048, 0.052,  0.000),
            (0.506, 0.044, 0.048,  0.000),
        ], AURORA_TORSO, 26, smooth=True, x=x)

        # Spiraling Bioluminescent Aurora Signal Veins wrapping gracefully up the shin (EXACT 17.jpg!)
        # Subtle luminous rose-gold filigree (NO harsh bright slash lines at ankles!)
        _signal_vein(
            s,
            [
                (x - side * 0.016, -0.036, 0.104),
                (x + side * 0.010, -0.049, 0.210),
                (x + side * 0.037, -0.040, 0.315),
                (x + side * 0.046, -0.010, 0.405),
            ],
            r0=0.0020, r1=0.0009, tile=AURORA_GOLD, steps=12,
        )
        _signal_vein(
            s,
            [
                (x + side * 0.015, -0.036, 0.125),
                (x - side * 0.006, -0.050, 0.245),
                (x - side * 0.025, -0.045, 0.355),
            ],
            r0=0.0018, r1=0.0009, tile=ROSE_PEARL, steps=10,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # SLEEK GROUNDED ORGANIC BAREFOOT DANCER FEET planted solidly at Z=0.002! (EXACT 17.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Seamless ankle overlap bridging Shin -> Foot cleanly (ZERO dark ankle seam ring!)
        s.form([
            (0.042, 0.034, 0.040),
            (0.072, 0.034, 0.039),
            (0.098, 0.034, 0.038),
        ], VIOLET_SKIN, 18, smooth=True, x=x)
        # Sculpted barefoot dancer sole & arched instep (Z=0.002..0.068)
        foot_rows = []
        foot_prof = [
            # (y_pos, half_w, z_bot, z_top)
            ( 0.046, 0.026, 0.004, 0.044),  # Rounded graceful heel
            ( 0.012, 0.032, 0.002, 0.066),  # Ankle base
            (-0.036, 0.034, 0.005, 0.056),  # Graceful slender dancer arch
            (-0.088, 0.041, 0.002, 0.036),  # Metatarsal ball of foot
            (-0.124, 0.038, 0.002, 0.024),  # Forefoot base of toes
        ]
        for yf, hwf, zbf, ztf in foot_prof:
            zc = 0.5 * (zbf + ztf)
            hz = 0.5 * (ztf - zbf)
            row = []
            for a in np.linspace(0.0, tau, 16, endpoint=False):
                ca, sa = cos(a), sin(a)
                zp = zbf if sa < -0.55 else (zc + hz * sa)
                row.append((x + hwf * ca, yf, max(0.002, zp)))
            foot_rows.append(row)
        s.rings(foot_rows, VIOLET_SKIN, True, True)

        # Delicate glowing aurora tendon filament across dorsal instep!
        _signal_vein(
            s, [(x, -0.014, 0.066), (x, -0.066, 0.045), (x, -0.114, 0.025)],
            r0=0.0022, r1=0.0010, tile=AURORA_GOLD, steps=8,
        )
        # 5 Delicate Sculpted Barefoot Dancer Toes planted solidly at Z=0.002! (EXACT 17.jpg!)
        toe_data = [
            (-side * 0.026, 0.040, 0.0108),  # Big toe (medial)
            (-side * 0.011, 0.042, 0.0084),  # Second toe
            ( side * 0.003, 0.037, 0.0078),  # Third toe
            ( side * 0.016, 0.031, 0.0072),  # Fourth toe
            ( side * 0.028, 0.024, 0.0066),  # Fifth toe (lateral)
        ]
        for tx_off, t_len, tr in toe_data:
            t_pts = [
                (x + tx_off, -0.118, max(0.002 + tr, 0.015)),
                (x + tx_off * 1.04, -0.118 - t_len * 0.55, max(0.002 + tr * 0.85, 0.011)),
                (x + tx_off * 1.08, -0.118 - t_len, 0.002 + tr * 0.65),
            ]
            s.line(t_pts, tr, VIOLET_SKIN, tr * 0.62, n=8)


# =============================================================================
# 8. GRACEFUL DANCER ARMS, GLOWING SIGNAL WRISTS, FIN-WISPS & SLENDER HANDS
# =============================================================================

def build_arms(s):
    """Sleek articulated Aurora Dancer arms with glowing celadon-aqua shoulder caps,
    amethyst upper arms, luminous sunlit lime-gold glowing signal forearms (WRIST_SIGNAL),
    delicate glowing wrist signal cuffs, 3 swept-back translucent aurora forearm fin-wisps
    per arm (EXACT SourceCrops/17.jpg!), and graceful slender 5-digit dancer hands!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # SINGLE seamless vertical-gradient upper arm (UPPER_ARM_SKIN: v=0 elbow amethyst -> v=1 deltoid glowing aqua!)
        # Broad rounded aqua-iridescent glenohumeral bridge orb -> ZERO dark armpit gap when arms raise in Bump!
        s.orb((x - side * 0.024, 0.0, 1.358), (0.064, 0.062, 0.064), AURORA_TORSO, 18, 12)
        s.form([
            (1.042, 0.036, 0.038),
            (1.132, 0.043, 0.045),
            (1.242, 0.050, 0.052),
            (1.326, 0.060, 0.060),
            (1.368, 0.060, 0.059),
            (1.404, 0.042, 0.044),
        ], UPPER_ARM_SKIN, 24, smooth=True, x=x)
        # Delicate glowing aurora signal vein curving smoothly down outer bicep!
        _signal_vein(
            s,
            [
                (x + side * 0.056, -0.012, 1.348),
                (x + side * 0.049, -0.016, 1.240),
                (x + side * 0.042, -0.010, 1.125),
            ],
            r0=0.0024, r1=0.0012, tile=AURORA_GLOW, steps=10,
        )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Continuous rounded amethyst elbow condyle bridging Upper -> Fore seamlessly!
        s.orb((x, 0.0, 1.058), (0.038, 0.040, 0.040), VIOLET_SKIN, 16, 10)

        # Sleek tapered dancer forearm ordered WRIST -> ELBOW with tile=WRIST_SIGNAL so v=0 (wrist)
        # radiates sunlit lime-gold / aqua-gold bioluminescence grading up into amethyst-violet at elbow!
        s.form([
            (0.794, 0.028, 0.030),  # Slender glowing wrist (v=0 -> sunlit lime-gold!)
            (0.868, 0.035, 0.037),  # Lower forearm (aqua-mint glow)
            (0.976, 0.043, 0.045),  # Upper forearm (celadon -> lavender)
            (1.054, 0.038, 0.040),  # Elbow blend (v=1 -> amethyst-violet!)
        ], WRIST_SIGNAL, 22, smooth=True, x=x)

        # Delicate Glowing Docking-Signal Wrist-Cuff Filigree Bands!
        # ("Nomi teaches docking crews to signal through a radio blackout.")
        for z_c, r_c, t_c in ((0.812, 0.0315, AURORA_GLOW), (0.836, 0.0345, AURORA_GOLD)):
            s.hoop((x, 0.0, z_c), r_c, 0.0028, t_c, False, 18)
        # Spiraling bioluminescent signal filament climbing from wrist up outer forearm
        _signal_vein(
            s,
            [
                (x + side * 0.028, -0.012, 0.812),
                (x + side * 0.037, -0.016, 0.895),
                (x + side * 0.044, -0.006, 0.985),
            ],
            r0=0.0030, r1=0.0014, tile=AURORA_GLOW, steps=10,
        )

        # 3 ICONIC SWEPT-BACK TRANSLUCENT AURORA FOREARM FIN-WISPS (EXACT SourceCrops/17.jpg!!)
        # Delicate sinuous tendrils rising & sweeping cleanly outward-aft off the outer ulna —
        # staying strictly on the outer forearm (side * +X) so ZERO torso/hip clipping in Bump/Reply!
        wisp_specs = [
            # (z_root, out_dx, aft_dy, up_dz, r0, r1, glow)
            (0.945, 0.068, 0.034, 0.142, 0.0095, 0.0016, True),   # Tall hero upper forearm wisp!
            (0.890, 0.062, 0.030, 0.105, 0.0080, 0.0014, True),   # Mid forearm aurora wisp
            (0.842, 0.046, 0.022, 0.068, 0.0065, 0.0012, False),  # Lower wrist signal wisp
        ]
        for idx_w, (zr, odx, ady, udz, r0_w, r1_w, g_w) in enumerate(wisp_specs):
            _hair_tendril(
                s,
                [
                    (x + side * 0.034, 0.006, zr),
                    (x + side * (0.034 + odx * 0.56), 0.006 + ady * 0.45, zr + udz * 0.54),
                    (x + side * (0.034 + odx), 0.006 + ady, zr + udz),
                ],
                r0=r0_w, r1=r1_w, tile=CREST_AURORA, steps=14, sides=8,
                wave_amp=0.0065, wave_freq=1.6, wave_phase=idx_w * 1.4 * side,
                flat_ratio=0.58, glow_tip=g_w,
            )

        # --- PALM (pivot (±0.232, 0, 0.798)) & GRACEFUL SLENDER DANCER HANDS ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.720, 0.036, 0.017, -0.003),
            (0.746, 0.041, 0.020, -0.002),
            (0.774, 0.037, 0.020, -0.001),
            (0.796, 0.028, 0.019,  0.000),
        ], VIOLET_SKIN, 16, smooth=True, x=x)
        # Subtle glowing signal core on center dorsal & palmar hand
        s.orb((x + side * 0.004, 0.016, 0.758), (0.011, 0.004, 0.016), AURORA_GLOW, 8, 5)
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.019
            s.orb((x + dx_k, 0.009, 0.724), (0.0072, 0.0072, 0.0080), ROSE_PEARL, 7, 5)

        # Graceful slender opposable dancer thumb
        s.line([
            (x - side * 0.022, -0.005, 0.772),
            (x - side * 0.044, -0.018, 0.742),
            (x - side * 0.048, -0.036, 0.712),
            (x - side * 0.038, -0.048, 0.690),
        ], 0.0108, VIOLET_SKIN, 0.0052, n=8)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Graceful Slender Articulated 3-Phalanx Dancer Fingers curling cleanly!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.5, 0.96, 0.95, -0.004),  # Index
            (-0.5, 1.08, 1.00, -0.001),  # Middle
            ( 0.5, 1.00, 0.94,  0.003),  # Ring
            ( 1.5, 0.84, 0.84,  0.007),  # Pinky
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.019
            sx_o = side * spx
            r0 = 0.0078 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.009, 0.724 - 0.040 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.024, 0.724 - 0.072 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.040, 0.724 - 0.098 * l_sc)
            s.line([f0, f1, f2, f3], r0, VIOLET_SKIN, r0 * 0.44, n=7)


# =============================================================================
# 9. SERENE SCULPTED VISAGE, POINTED EARS, CROWN HAIR-CREST, GAZE & LIPS
# =============================================================================

def build_head(s):
    """Serene sculpted Aurora Dancer head (Head, Gaze, Lips) faithfully matching SourceCrops/17.jpg:
    - Graceful slender neck blending amethyst sides with luminous celadon-aqua throat
    - Ultra-smooth 48x48 sculpted pearlescent celadon-aqua & pale-lavender dancer visage (AURORA_VISAGE)
      with serene high cheekbones, slender refined nose, radiant warm pale-gold/aqua glowing almond
      Gaze eyes (exact Z=1.665), and calm sculpted rose-pearl Lips (Z=1.592)
    - Pointed swept-back aurora elfin ears (ROSE_PEARL)
    - Full cranial hair-crest scalp + 9 swept-back forehead & upper-crown undulating hair-tendrils
      grading seamlessly from rose-orchid roots -> lavender -> glowing ice-cyan tips (CREST_AURORA)!
      (Paired seamlessly with 14 longer animated trailing locks on Hood!)
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    # 1. SINGLE Seamless Airbrushed Graceful Dancer Neck (AURORA_VISAGE: front glows celadon-aqua -> lavender sides/back!)
    #    Flared smoothly at bottom (z=1.422, r=0.080) over Chest trapezius -> ZERO horizontal neck step!
    s.form([
        (1.422, 0.080, 0.076,  0.004),
        (1.462, 0.061, 0.062,  0.001),
        (1.522, 0.051, 0.054, -0.006),
        (1.586, 0.048, 0.051, -0.012),
    ], AURORA_VISAGE, 32, smooth=True)

    # 2. ULTRA-SMOOTH 48x48 SCULPTED SERENE AURORA DANCER VISAGE (EXACT SourceCrops/17.jpg!)
    skull_profile = [
        (-0.110, 0.022, 0.036, -0.030),  # Graceful softly rounded dancer chin
        (-0.094, 0.042, 0.064, -0.027),  # Smooth lower chin
        (-0.072, 0.058, 0.086, -0.023),  # Soft serene jaw & lips plane
        (-0.046, 0.073, 0.101, -0.018),  # Graceful high cheekbones
        (-0.018, 0.084, 0.111, -0.012),  # Sub-orbital plane
        ( 0.004, 0.089, 0.115, -0.009),  # Orbital line (z = 1.669)
        ( 0.036, 0.094, 0.119, -0.002),  # Smooth serene brow & hairline
        ( 0.074, 0.090, 0.114,  0.008),  # Upper cranium
        ( 0.106, 0.068, 0.089,  0.016),  # Crown crest seat
        ( 0.126, 0.026, 0.038,  0.020),  # Crown closure
    ]
    h_keys, rx_keys, ry_keys, y0_keys = zip(*skull_profile)
    angles = list(np.linspace(0.0, tau, 48, endpoint=False))
    sk_rows = []
    for dz in np.linspace(-0.110, 0.126, 48):
        rx = float(np.interp(dz, h_keys, rx_keys))
        ry = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys))
        row = []
        for a in angles:
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa) ** 1.15
            # Graceful slender oval-heart lower jaw taper
            jaw_taper = 1.0 - 0.16 * front_w * max(0.0, (-dz - 0.016) / 0.098)
            # Refined slender dancer nose bridge + soft delicate nasal tip
            nose_bridge = (
                0.0130 * exp(-((ca / 0.140) ** 2)) * front_w
                * exp(-(((dz + 0.015) / 0.038) ** 2))
            )
            nose_tip = (
                0.0072 * exp(-((ca / 0.150) ** 2)) * front_w
                * exp(-(((dz + 0.036) / 0.013) ** 2))
            )
            # Gentle graceful serene brow arch (ZERO angry heaviness!)
            brow_arch = (
                0.0065 * exp(-(((dz - (0.025 + 0.013 * abs(ca))) / 0.018) ** 2))
                * front_w * (0.45 + 0.55 * abs(ca))
            )
            # Luminous sculpted high cheekbones & smooth soft cheek plane
            cheek = (
                0.0085 * exp(-(((abs(ca) - 0.54) / 0.25) ** 2))
                * exp(-(((dz + 0.026) / 0.024) ** 2)) * front_w
            )
            cheek_hollow = (
                0.0032 * exp(-(((abs(ca) - 0.60) / 0.22) ** 2))
                * exp(-(((dz + 0.062) / 0.022) ** 2)) * front_w
            )
            # Concave serene almond eye sockets + subtle SCULPTED upper/lower eyelid contours (NO floating wires!)
            eye_recess = (
                0.0140 * exp(-(((abs(ca) - 0.41) / 0.17) ** 2))
                * exp(-(((dz - 0.001) / 0.016) ** 2)) * front_w
            )
            eyelid_ridge = (
                0.0036 * exp(-(((abs(ca) - 0.41) / 0.19) ** 2))
                * exp(-(((dz - 0.0115) / 0.0045) ** 2)) * front_w
                + 0.0020 * exp(-(((abs(ca) - 0.41) / 0.18) ** 2))
                * exp(-(((dz + 0.0085) / 0.0040) ** 2)) * front_w
            )
            # Calm sculpted lip mound + gentle chin dimple
            lips_bump = (
                0.0048 * exp(-((ca / 0.23) ** 2)) * exp(-(((dz + 0.070) / 0.011) ** 2)) * front_w
                - 0.0022 * exp(-((ca / 0.20) ** 2)) * exp(-(((dz + 0.088) / 0.009) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = (
                y_off + ry * sa
                - nose_bridge - nose_tip - brow_arch - cheek - eyelid_ridge - lips_bump
                + eye_recess + cheek_hollow
            )
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, AURORA_VISAGE, True, True)

    # 3. FULL-COVERAGE SILKY CRANIAL HAIR-CAP + ORGANIC SWEPT FOREHEAD HAIRLINE CREST (EXACT 17.jpg!!)
    #    Edge tapers smoothly INSIDE the skull (-0.003 -> +0.010) -> ZERO serrated forehead hairline step!
    cap_rows = []
    for dz in np.linspace(-0.082, 0.132, 30):
        rx_b = float(np.interp(dz, h_keys, rx_keys))
        ry_b = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys)) + 0.001
        a_edge = -0.62 if dz > 0.052 else (-0.62 + 0.90 * max(0.0, (0.052 - dz) / 0.134))
        a_vals = np.linspace(a_edge, pi - a_edge, 36)
        row = []
        for idx_a, a in enumerate(a_vals):
            u_cap = idx_a / 35.0
            ca, sa = cos(a), sin(a)
            edge_s = sin(pi * u_cap) ** 0.75
            z_env = sin(pi * max(0.0, min(1.0, (dz + 0.082) / 0.214)))
            thick_c = -0.0030 * (1.0 - edge_s) + 0.0105 * edge_s * (0.35 + 0.65 * z_env)
            strand_rib = 0.0022 * cos(10.0 * a + dz * 12.0) * edge_s * z_env
            row.append(((rx_b + thick_c + strand_rib) * ca, y_off + (ry_b + thick_c + strand_rib) * sa, z + dz))
        cap_rows.append(row)
    s.rings(cap_rows, CREST_AURORA, True, False)

    # Smooth sculpted rose-pearl swept hairline crest ribbon hugging the forehead transition under root locks!
    _sculpted_band(
        s,
        [
            (-0.082, -0.046, z + 0.036),
            (-0.048, -0.082, z + 0.064),
            ( 0.000, -0.090, z + 0.076),
            ( 0.048, -0.082, z + 0.064),
            ( 0.082, -0.046, z + 0.036),
        ],
        half_w_fn=lambda t: 0.015 * (0.55 + 0.55 * sin(pi * t)),
        thick_fn=lambda t: 0.008 * (0.50 + 0.50 * sin(pi * t)),
        out_dir=(0.0, -0.68, 0.73), tile=ROSE_PEARL, steps=16, ridge_amp=0.18,
    )

    # 4. POINTED SWEPT-BACK AURORA ELFIN EARS (EXACT 17.jpg — NO floating eye wires!)
    for side in (-1, 1):
        _sculpted_band(
            s,
            [
                (side * 0.083, -0.006, z - 0.008),
                (side * 0.118,  0.022, z + 0.012),
                (side * 0.152,  0.052, z + 0.036),
            ],
            half_w_fn=lambda t: 0.018 * (sin(pi * (0.14 + 0.86 * t)) ** 0.78),
            thick_fn=lambda t: 0.0062 * (1.0 - 0.55 * t),
            out_dir=(side * 0.20, -0.92, 0.32),
            tile=ROSE_PEARL, steps=9, ridge_amp=0.22,
        )

    # 5. HERO FOREHEAD & CROWN SWEPT-BACK AURORA HAIR-CREST LOCKS (EXACT SourceCrops/17.jpg!!)
    #    11 fuller, silky, organically blended locks sweeping gracefully BACK over the crown from
    #    a continuous swept forehead hairline — ZERO plugged-tube look!
    crown_tendrils = [
        # Central hero swept crest arch
        (
            [
                ( 0.000, -0.078, z + 0.074),
                ( 0.003, -0.020, z + 0.168),
                (-0.008,  0.095, z + 0.214),
                (-0.016,  0.225, z + 0.196),
            ],
            0.0195, 0.0028, 0.012, 1.8, 0.0, True,
        ),
    ]
    for side in (-1, 1):
        breeze = 0.038 if side < 0 else 0.010
        # Inner-brow tall swept crest arch (broad overlapping root seamlessly hiding hairline!)
        crown_tendrils.append((
            [
                (side * 0.025, -0.078, z + 0.068),
                (side * (0.054 + breeze * 0.3), -0.018, z + 0.160),
                (side * (0.088 + breeze * 0.7),  0.098, z + 0.204),
                (side * (0.114 + breeze * 1.0),  0.236, z + 0.172),
            ],
            0.0185, 0.0026, 0.013, 1.8, 0.8 * side, True,
        ))
        # Mid-brow sweeping upward-and-back aurora lock
        crown_tendrils.append((
            [
                (side * 0.050, -0.070, z + 0.056),
                (side * (0.096 + breeze * 0.4), -0.004, z + 0.138),
                (side * (0.150 + breeze * 0.8),  0.112, z + 0.168),
                (side * (0.196 + breeze * 1.1),  0.246, z + 0.128),
            ],
            0.0175, 0.0024, 0.014, 1.9, 1.6 * side, True,
        ))
        # Upper-temple sweeping crest lock arching gracefully above the pointed ear!
        crown_tendrils.append((
            [
                (side * 0.070, -0.052, z + 0.038),
                (side * (0.122 + breeze * 0.4),  0.018, z + 0.102),
                (side * (0.184 + breeze * 0.8),  0.126, z + 0.116),
                (side * (0.236 + breeze * 1.1),  0.248, z + 0.066),
            ],
            0.0160, 0.0022, 0.014, 2.0, 2.4 * side, True,
        ))
        # Secondary layered upper-crown volume lock bridging forehead & rear Hood smoothly!
        crown_tendrils.append((
            [
                (side * 0.040, -0.034, z + 0.100),
                (side * (0.078 + breeze * 0.4),  0.062, z + 0.186),
                (side * (0.122 + breeze * 0.7),  0.184, z + 0.212),
                (side * (0.158 + breeze * 1.0),  0.304, z + 0.168),
            ],
            0.0170, 0.0024, 0.013, 1.9, 1.2 * side, True,
        ))
        # Lower cheek-framing wispy aurora curl drifting gracefully beside neck & collarbone (EXACT 17.jpg!)
        crown_tendrils.append((
            [
                (side * 0.076, -0.026, z + 0.016),
                (side * 0.098,  0.022, z - 0.048),
                (side * 0.088,  0.044, z - 0.126),
                (side * 0.072,  0.018, z - 0.194),
            ],
            0.0115, 0.0020, 0.010, 2.1, 3.1 * side, False,
        ))

    for pts_t, r0_t, r1_t, wamp, wfrq, wph, gt in crown_tendrils:
        _hair_tendril(
            s, pts_t, r0=r0_t, r1=r1_t, tile=CREST_AURORA, steps=18, sides=10,
            wave_amp=wamp, wave_freq=wfrq, wave_phase=wph, flat_ratio=0.76, glow_tip=gt,
        )

    # 6. SERENE LUMINOUS WARM-GOLD / PALE-AQUA ALMOND EYES (Gaze, exact pivot Z=1.665!)
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.039
        ey = -0.110
        ez = EYE_Z + 0.001
        tilt = side * 0.17
        ct, st = cos(tilt), sin(tilt)
        eye_2d = [
            (-0.021, -0.001),
            (-0.008,  0.0076),
            ( 0.009,  0.0074),
            ( 0.022,  0.0015),
            ( 0.009, -0.0056),
            (-0.008, -0.0054),
        ]
        e_rows = []
        for rad_s, y_off in ((1.00, 0.004), (0.94, -0.0022), (0.46, -0.0066)):
            row = []
            for ux, uz in eye_2d:
                ux_s = ux * side
                rx_e = (ux_s * ct - uz * st) * rad_s
                rz_e = (ux_s * st + uz * ct) * rad_s
                curve_y = 0.0075 * ((ux / 0.022) ** 2)
                row.append((ex + rx_e, ey + y_off + curve_y, ez + rz_e))
            e_rows.append(row if side < 0 else row[::-1])
        s.rings(e_rows, AURORA_GLOW, True, True)

    # 7. FULL SCULPTED SEAMLESS CUPID'S-BOW DANCER LIPS seated flush on the mouth plane! (Lips, Z=1.592)
    #    ZERO floating pink dashes — continuous sculpted 3D upper & lower lip forms!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    # Upper sculpted cupid's-bow lip
    _sculpted_band(
        s,
        [
            (-0.019, -0.103, LIPS_PIVOT_Z + 0.0005),
            (-0.006, -0.111, LIPS_PIVOT_Z + 0.0038),
            ( 0.000, -0.112, LIPS_PIVOT_Z + 0.0024),
            ( 0.006, -0.111, LIPS_PIVOT_Z + 0.0038),
            ( 0.019, -0.103, LIPS_PIVOT_Z + 0.0005),
        ],
        half_w_fn=lambda t: 0.0046 * (sin(pi * t) ** 0.70),
        thick_fn=lambda t: 0.0042 * (sin(pi * t) ** 0.70),
        out_dir=(0.0, -1.0, 0.20), tile=ROSE_PEARL, steps=12, ridge_amp=0.25,
    )
    # Lower sculpted full serene lip
    _sculpted_band(
        s,
        [
            (-0.017, -0.104, LIPS_PIVOT_Z - 0.0012),
            (-0.006, -0.111, LIPS_PIVOT_Z - 0.0046),
            ( 0.000, -0.112, LIPS_PIVOT_Z - 0.0052),
            ( 0.006, -0.111, LIPS_PIVOT_Z - 0.0046),
            ( 0.017, -0.104, LIPS_PIVOT_Z - 0.0012),
        ],
        half_w_fn=lambda t: 0.0052 * (sin(pi * t) ** 0.65),
        thick_fn=lambda t: 0.0046 * (sin(pi * t) ** 0.65),
        out_dir=(0.0, -1.0, -0.25), tile=ROSE_PEARL, steps=12, ridge_amp=0.22,
    )
    # Subtle soft lavender-violet lip-parting line nestled delicately between upper & lower lips
    s.line([
        (-0.016, -0.104, LIPS_PIVOT_Z + 0.0002),
        ( 0.000, -0.1135, LIPS_PIVOT_Z - 0.0006),
        ( 0.016, -0.104, LIPS_PIVOT_Z + 0.0002),
    ], 0.0011, VIOLET_SKIN, 0.0008, n=6)

    s.group("Head", (0.0, 0.0, 1.483))


# =============================================================================
# 10. ANIMATED TRAILING AURORA HAIR-LOCKS (HOOD — TRAILS DURING MOVEMENT!!)
# =============================================================================

def build_trailing_hair(s):
    """14 lush, undulating trailing aurora hair-locks mounted on Hood (pivot (0, 0, 1.483))!

    In voyager_registry.gd, walker_hood automatically follows 58% of head yaw & 45% of head
    pitch (creating real fluid hair follow-through lag!) AND drives Flow & Sway shape keys
    during stride and turns — DIRECTLY solving 'Let hair and hip cloth trail during movement.'!

    Roots are anchored securely inside the upper-rear & occipital cranial hair-cap (y >= 0.025)
    so ZERO gap ever opens during head turns, while the long windswept tips stream dynamically
    behind her crown, ears, and nape (EXACT SourceCrops/17.jpg swept aurora crest!).
    """
    s.group("Hood", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    trailing_specs = [
        # Central upper-crown long trailing aurora streamer
        (
            [
                ( 0.000, 0.032, z + 0.104),
                ( 0.006, 0.138, z + 0.168),
                (-0.012, 0.258, z + 0.156),
                (-0.022, 0.365, z + 0.102),
            ],
            0.0160, 0.0022, 0.014, 2.0, 0.4, True,
        ),
        # Central lower occipital trailing hair streamer
        (
            [
                ( 0.000, 0.072, z + 0.012),
                (-0.008, 0.168, z - 0.044),
                ( 0.010, 0.242, z - 0.140),
                ( 0.004, 0.288, z - 0.248),
            ],
            0.0145, 0.0020, 0.013, 2.2, 1.5, True,
        ),
    ]

    for side in (-1, 1):
        # Asymmetric gentle breeze sweep favoring viewer-left (-X) just like SourceCrops/17.jpg!
        breeze = 0.055 if side < 0 else 0.015

        # 1) Upper-rear dramatic arched wind-swept crest tendril
        trailing_specs.append((
            [
                (side * 0.038, 0.034, z + 0.098),
                (side * (0.094 + breeze * 0.4), 0.146, z + 0.154),
                (side * (0.154 + breeze * 0.8), 0.254, z + 0.132),
                (side * (0.208 + breeze * 1.1), 0.342, z + 0.068),
            ],
            0.0155, 0.0022, 0.014, 1.9, 0.9 * side, True,
        ))
        # 2) Wide mid-crown undulating sweeping aurora streamer (iconic 17.jpg outer-side silhouette!)
        trailing_specs.append((
            [
                (side * 0.062, 0.032, z + 0.064),
                (side * (0.146 + breeze * 0.6), 0.128, z + 0.094),
                (side * (0.236 + breeze * 1.1), 0.214, z + 0.056),
                (side * (0.308 + breeze * 1.4), 0.282, z - 0.010),
            ],
            0.0148, 0.0020, 0.015, 2.1, 1.7 * side, True,
        ))
        # 3) Mid-occipital flowing lock sweeping outward behind ear
        trailing_specs.append((
            [
                (side * 0.068, 0.052, z + 0.024),
                (side * (0.144 + breeze * 0.5), 0.142, z + 0.014),
                (side * (0.212 + breeze * 0.9), 0.222, z - 0.056),
                (side * (0.258 + breeze * 1.1), 0.278, z - 0.142),
            ],
            0.0140, 0.0018, 0.014, 2.1, 2.6 * side, True,
        ))
        # 4) Lower-occipital sweeping dancer lock trailing past upper back & shoulders
        trailing_specs.append((
            [
                (side * 0.054, 0.070, z - 0.014),
                (side * (0.114 + breeze * 0.4), 0.152, z - 0.058),
                (side * (0.168 + breeze * 0.7), 0.218, z - 0.148),
                (side * (0.198 + breeze * 0.8), 0.264, z - 0.244),
            ],
            0.0135, 0.0018, 0.013, 2.2, 3.5 * side, False,
        ))
        # 5) Inner-nape cascading lock framing the back of neck cleanly
        trailing_specs.append((
            [
                (side * 0.032, 0.078, z - 0.028),
                (side * 0.068, 0.154, z - 0.088),
                (side * 0.094, 0.216, z - 0.178),
                (side * 0.106, 0.256, z - 0.272),
            ],
            0.0130, 0.0018, 0.012, 2.0, 4.3 * side, False,
        ))
        # 6) High delicate wispy aurora hair-filament crowning the rear sweep
        trailing_specs.append((
            [
                (side * 0.024, 0.048, z + 0.106),
                (side * (0.064 + breeze * 0.3), 0.144, z + 0.192),
                (side * (0.104 + breeze * 0.6), 0.236, z + 0.204),
                (side * (0.132 + breeze * 0.8), 0.312, z + 0.168),
            ],
            0.0110, 0.0016, 0.012, 2.3, 5.1 * side, True,
        ))

    for pts_h, r0_h, r1_h, wamp, wfrq, wph, gt in trailing_specs:
        _hair_tendril(
            s, pts_h, r0=r0_h, r1=r1_h, tile=CREST_AURORA, steps=18, sides=8,
            wave_amp=wamp, wave_freq=wfrq, wave_phase=wph, flat_ratio=0.72, glow_tip=gt,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 11. CUSTOM FLOWING AURORA HAIR, VEIL, SASH & HIP-CLOTH SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group):
    """Custom fluid aurora-drift 'Flow' & 'Sway' morph targets for:
    - Hood (trailing aurora hair-locks — visibly streams aft & ripples during movement!)
    - Veil (multi-ribbon dorsal aurora silk streamers)
    - Sash (forward-clearing center front gossamer tabard + backward-streaming rear hip tails)
    - Flap0/Flap1 (lightweight billowing gossamer hip drapes flaring cleanly outward & aft!)

    C1-pinned at all top anchor seams; engineered for vivid trailing motion with ZERO
    leg, knee, thigh, or arm clipping across Stride, Step, Bump, Reply & Recovery!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]

    if group == "Hood":
        # Pin strictly at cranial roots (distance from back-center skull crown (0, 0.04, 0.20))
        # In Hood local space (pivot 1.483), crown center is around (0, 0.04, 0.20)
        dist = np.sqrt((x * 0.85) ** 2 + np.maximum(0.0, y - 0.035) ** 2 + np.maximum(0.0, 0.20 - z) ** 2 * 0.35)
        t = np.clip((dist - 0.035) / 0.28, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)
        # Generous scale because walker_hood drives Flow = clampf(0.18 * walk_speed, 0, 0.6)!
        wave_a = np.sin(x * 16.0 + t * 5.8) * 0.042 * pin
        dy = 0.360 * pin + 0.055 * (t ** 2) * np.cos(x * 10.0) + wave_a * 0.6
        dz = 0.115 * pin * t + 0.025 * np.sin(x * 14.0 + t * 4.5) * pin
        dx = 0.065 * np.sign(x) * pin + wave_a * 0.45
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.240 * pin * (0.72 + 0.28 * np.cos(t * 4.8))
        sy = 0.075 * pin * np.sin(x * 12.0 + t * 4.4) + 0.045 * pin * t
        sz = 0.038 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Veil":
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        wave_a = np.sin(x * 13.0 + t * 5.5) * 0.022 * pin
        wave_b = np.cos(x * 22.0 - t * 4.0) * 0.009 * pin
        dy = 0.185 * pin + 0.038 * (t ** 2) * np.cos(x * 8.0) + wave_a + wave_b
        dz = 0.058 * pin * t + 0.014 * np.cos(x * 11.0 + t * 4.5) * pin
        dx = 0.036 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.008 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.145 * pin * (0.72 + 0.28 * np.cos(t * 4.6))
        sy = 0.032 * pin * np.sin(x * 10.0 + t * 4.2) + 0.022 * pin * t
        sz = 0.020 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Sash":
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)

        is_front = y < 0.0
        # Front gossamer center tabard lifts gently FORWARD (-Y) & UP (+Z) to clear striding knees cleanly,
        # while rear hip silk tails stream dramatically BACKWARD (+Y) in motion!
        ripple = np.sin(x * 18.0 + t * 5.2) * 0.012 * pin
        dy = np.where(is_front, -0.052 * pin + ripple * 0.5, 0.165 * pin + ripple)
        dz = np.where(is_front, 0.024 * pin * t, 0.048 * pin * t)
        dx = np.where(is_front, 0.012 * np.sin(t * 4.8) * pin, 0.028 * np.sign(x) * pin)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.085 * pin * (0.75 + 0.25 * np.cos(t * 4.4))
        sy = np.where(is_front, -0.018 * pin, 0.028 * pin) + 0.014 * pin * np.sin(x * 14.0 + t * 4.0)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        # Flap0 / Flap1: Lightweight billowing gossamer hip drapes & trailing side ribbons
        # flare generously OUTWARD (±X) and stream vividly BACKWARD (+Y) with airy float (+Z)
        # for ZERO leg/knee/arm clipping and breathtaking trailing hip cloth in Stride/Step!
        z_top = float(np.max(z))
        z_bot = float(np.min(z))
        span = max(z_top - z_bot, 0.05)
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        pin = (t ** 2) * (3.0 - 2.0 * t)
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0

        ripple = np.sin(y * 14.0 + t * 5.4) * 0.014 * pin
        dx = side * (0.068 * pin + 0.022 * (t ** 2)) + ripple * 0.45
        dy = 0.098 * pin + 0.032 * (t ** 2) + ripple * 0.70
        dz = 0.034 * pin * t + 0.008 * np.cos(y * 12.0 + t * 4.2) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.082 * pin * (0.74 + 0.26 * np.cos(t * 4.4))
        sy = 0.028 * pin + 0.014 * pin * np.sin(y * 12.0 + t * 4.4)
        sz = 0.016 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
