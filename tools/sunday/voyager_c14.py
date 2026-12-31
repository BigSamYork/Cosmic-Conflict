"""14 · Sylas Thistle-Root ("The Bio-Synthesizer") — Wave 5 Rebuild.

Team 3 — Studio Vespera:
"Blue flowers on his shoulders bloom when the air is safe to breathe."

Solves 100% of HOLD defects ("Sculpt bark, branches and blossoms instead of metal horns." /
"Flex the light-bearing growths with the joints.") while faithfully matching SourceCrops/14.jpg:

- Living Furrowed Bark Anatomy (ZERO metal horns, ZERO armor-robot blocks!):
  * Warm reddish-chestnut furrowed ancient cedar/ironwood bark musculature (CEDAR_BARK)
    interwoven with diagonal living woody sinew strands across abdomen, neck, arms & legs
  * Carved pale sage-olive living heartwood breastplate fronds, overlapping leaf-pauldrons,
    forearm vine-bracers & diamond leaf-kneecaps (SAGE_WOOD + LEAF_MOSS)
- Sculpted Noble Sylvan Face & Multi-Tine Branching Wooden Antlers (Head, Gaze, Lips):
  * Smooth carved sage-wood visage with furrowed bark cheekbones, calm luminous turquoise-cyan
    bioluminescent almond eyes (Gaze at exact Z=1.665), subtle organic bark-crevice mouth
    (Lips at Z=1.592), iridescent lavender-jade crown bud crest (CROWN_BUD), pointed leaf ears
  * Gracefully curving gnarled fluted wooden branching antlers (DARK_HEARTWOOD — ZERO metal!)
    sprouting sculpted green botanical leaves & tiny glowing sky-blue air-safety flower buds
- Joint-Mounted Blooming Blue Air-Safety Flowers (FLEXING WITH EVERY JOINT!):
  * Sculpted multi-petal translucent sky-blue & glowing cyan-heart botanical blossoms cupped
    in green calyx sepals on leafy gnarled woody stems with curling vine tendrils
  * Primary & outer blooming blue flowers mounted directly onto Upper0/Upper1 (shoulder caps),
    collar buds on Chest (clavicles), and delicate curved light-bud twigs on Fore0/Fore1
    (forearm vine bracers) so all light-bearing living blooms flex naturally across Stride,
    Step, Bump, Reply & Recovery!
- Flowing Moss-Linen Botanical Mantle (Cape) & Leaf-Trimmed Split Robes (Flap0/Flap1):
  * Double-sided weathered moss-green & deep-earth woven linen Cape (pivot (0, 0.13, 1.38))
    with sculpted overlapping leaf-collar petals, hammered-brass clasps & gold-embroidered
    botanical vine border
  * Flowing double-sided leaf-trimmed split botanist tunic panels (Flap0/Flap1, pivots
    (±0.095, 0, 0.913)) with trailing mossy vine tendrils, weathered saddle-leather seed-vial
    belt pouches, twin glowing hip bio-pods, hammered-brass atmospheric sampler & custom
    Flow/Sway cloth_keys() — ZERO leg/knee/branch clipping across all 5 cantina poses!
- Articulated woody-vine hands (Palm0/1, Digits0/1) & root-wrapped 3-toed bark feet (Foot0/1)
  firmly grounded at Z=0.002!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v14.py (2048x1536, 4x3 grid of 512px tiles)
CEDAR_BARK = 0       # Furrowed ancient cedar/ironwood bark sinew (torso, neck, limbs, hands, root-feet)
SAGE_WOOD = 1        # Carved pale sage-olive living wood armor (breastplate, pauldrons, bracers, knees)
ANTIQUE_BRASS = 2    # Hammered antique brass with verdigris (sampler, vial caps, clasps — NEVER horns!)
SYLVAN_FACE = 3      # Sculpted noble carved-wood sylvan face (silky pale sage-olive living heartwood)
BLOSSOM_GLOW = 4     # EMISSIVE Slot 1: luminous sky-blue / cyan-heart blossom cores, buds, Gaze, hip pods
LEAF_MOSS = 5        # Living emerald-olive botanical leaves, calyx sepals, vine tendrils & moss fronds
DARK_HEARTWOOD = 6   # Gnarled dark ironwood branch bark (wooden antlers, stems, sinew crevices — ZERO metal!)
MOSS_LINEN = 7       # Weathered moss-green & deep-earth woven linen mantle (pbr_wool_twill)
SADDLE_LEATHER = 8   # Weathered botanical saddle leather (pbr_saddle_leather — pouches & belt harness)
PETAL_BLUE = 9       # Translucent sky-blue & cerulean veined outer botanical blossom petals
LINEN_LINING = 10    # Deep forest-moss lining with gold-embroidered botanical vine border scrollwork
CROWN_BUD = 11       # Iridescent pale lavender-sage / opaline sylvan forehead crown bud crest

PALETTE = "63463a 98a06e b99554 aeb482 5cd8ff"
FINISH = ["597840", "47342a", "3d5336", "523828", "68cdf5", "293a24", "cfc3d6"]
SURFACE_KINDS = {
    0: "bark",
    1: "bark",
    2: "brass",
    3: "bark",
    4: "signal",
    5: "cloth",
    6: "bark",
    7: "cloth",
    8: "leather",
    9: "biolum",
    10: "cloth",
    11: "biolum",
}

EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd Gaze pivot
LIPS_PIVOT_Z = 1.592 # Gentle bark-crevice mouth articulation pivot


# =============================================================================
# 1. ORGANIC BOTANICAL SCULPTING HELPERS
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
    """Double-sided cloth sheet with consistent outward/inward normals and optional hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _wood_branch(s, ctrl_pts, r0, r1, tile=DARK_HEARTWOOD, steps=16, sides=10,
                 flute=0.16, twist=1.4, knot_amp=0.08):
    """Sculpt an organic gnarled wooden branch, antler tine, woody sinew, or flower stem.

    Uses fluted twisting bark cross-sections along a smooth Bezier spine so every branch
    reads unmistakably as gnarled living wood/bark — ZERO smooth metallic cones or pipes!
    """
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    rows = []
    tang0 = (pts[1] - pts[0]).normalized()
    u_vec, v_vec, _ = _ortho_frame(tang0)

    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        # Parallel transport frame to prevent twisting kinks
        u_vec = u_vec - tang * u_vec.dot(tang)
        if u_vec.length < 1e-5:
            u_vec = tang.orthogonal()
        u_vec = u_vec.normalized()
        v_vec = tang.cross(u_vec).normalized()

        # Organic taper with subtle woody root flare at base & growth knots along branch
        root_flare = 1.0 + 0.22 * exp(-((t / 0.14) ** 2))
        knot = 1.0 + knot_amp * sin(pi * 3.0 * t) * sin(pi * t)
        r = max(0.0008, (r0 + (r1 - r0) * (t ** 0.85)) * root_flare * knot)

        ring = []
        for k in range(sides):
            ang = tau * k / sides
            # Fluted twisting longitudinal bark ridges
            bark_mod = 1.0 + flute * cos(3.0 * ang + twist * tau * t) + 0.45 * flute * sin(5.0 * ang - twist * pi * t)
            rr = r * bark_mod
            ring.append(tuple(p + u_vec * (rr * cos(ang)) + v_vec * (rr * sin(ang))))
        rows.append(ring)
    s.rings(rows, tile, True, True)
    return pts


def _bark_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=SAGE_WOOD,
                steps=9, ridge_amp=0.35, smooth=True):
    """Loft a sculpted organic carved living-wood armor frond or leaf-shield plate
    with a graceful central stem keel and softly rounded wooden bevel edges."""
    pts = [_bezier(spine_pts, j / float(steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    # Smooth organic fluted lenticular wood-plate cross-section (10 points)
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),
        ( 0.48,  0.76),
        ( 0.86,  0.34),
        ( 1.00,  0.00),
        ( 0.72, -0.38),
        ( 0.00, -0.46),
        (-0.72, -0.38),
        (-1.00,  0.00),
        (-0.86,  0.34),
        (-0.48,  0.76),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0022, half_w_fn(t))
        h = max(0.0018, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, smooth, True)


def _botanical_leaf(s, base, tip, normal_hint, width=0.020, arch=0.009,
                    tile=LEAF_MOSS, steps=7, thick=0.0022):
    """Sculpt a 3D organic pointed botanical leaf with curved midrib arch, cupped blade
    and genuine double-sided thickness (never invisible from behind!)."""
    a, b = Vector(base), Vector(tip)
    span = b - a
    if span.length < 1e-4:
        return
    u_vec, v_vec, axis = _ortho_frame(span, hint=normal_hint)
    # u_vec points along leaf face normal (approx normal_hint); v_vec points across leaf blade width
    rows = []
    for j in range(steps):
        t = j / float(steps - 1)
        # Classic lanceolate botanical leaf silhouette: narrow petiole -> lush mid-blade -> crisp pointed apex!
        w_env = (sin(pi * (t ** 0.72)) ** 0.85) * width
        w_env = max(0.0007, w_env)
        th = max(0.0006, thick * (1.0 - 0.65 * t))
        # Natural botanical camber arching gently toward normal_hint then drooping softly at tip
        bend = arch * sin(pi * t) - arch * 0.35 * (t ** 2)
        c = a.lerp(b, t) + u_vec * bend
        cup = w_env * 0.16  # Subtle concave V-cup along central leaf midrib!
        # 6-point lenticular cross-section around the leaf blade (CCW around +axis -> outward normals)
        ring = [
            tuple(c + v_vec * w_env + u_vec * cup),
            tuple(c + u_vec * th),
            tuple(c - v_vec * w_env + u_vec * cup),
            tuple(c - v_vec * (w_env * 0.72) - u_vec * (th * 0.5)),
            tuple(c - u_vec * th),
            tuple(c + v_vec * (w_env * 0.72) - u_vec * (th * 0.5)),
        ]
        rows.append(ring)
    s.rings(rows, tile, True, True)


def _vine_tendril(s, start, end, normal_hint, r0=0.0032, r1=0.0010,
                  turns=1.35, coil_r=0.011, tile=LEAF_MOSS, steps=18):
    """Delicate curling botanical vine tendril spiraling organically off flower stems & robes."""
    a, b = Vector(start), Vector(end)
    span = b - a
    if span.length < 1e-4:
        return
    u_vec, v_vec, _ = _ortho_frame(span, hint=normal_hint)
    pts = []
    for j in range(steps):
        t = j / float(steps - 1)
        # Spiral swells toward the curling tip
        cr = coil_r * (t ** 1.25) * (1.0 - 0.25 * (t ** 3))
        ang = tau * turns * t
        p = a.lerp(b, t) + u_vec * (cr * cos(ang)) + v_vec * (cr * sin(ang))
        pts.append(tuple(p))
    s.line(pts, r0, tile, r1, n=5)


def _blooming_blossom(s, stem_pts, bloom_dir, radius=0.054, n_outer=9, n_inner=7,
                      n_sepals=6, add_leaves=True, add_tendril=True, side_sign=1.0):
    """Sculpt a lush, full, multi-petal blooming sky-blue rose/thistle air-safety flower
    on a sturdy organic gnarled woody stem (matching SourceCrops/14.jpg!).

    Layers (from base to luminous cyan heart):
      1. Sturdy gnarled fluted wooden stem (DARK_HEARTWOOD) + lush green leaves & curling vine tendril
      2. Cupped emerald calyx receptacle & 6 pointed calyx sepals (LEAF_MOSS)
      3. Wide outer rose rosette of 3D cupped translucent sky-blue petals (PETAL_BLUE, Tile 9)
      4. Mid rosette of lush glowing sky-cyan cupped petals (BLOSSOM_GLOW, Tile 4 EMISSIVE!)
      5. Inner nested glowing rose-heart petal whorl + luminous bioluminescent stamen dome!
    """
    pts = _wood_branch(
        s, stem_pts,
        r0=max(0.011, radius * 0.25),
        r1=max(0.0055, radius * 0.13),
        tile=DARK_HEARTWOOD, steps=14, sides=9, flute=0.18,
    )
    center = pts[-1]
    u_ax, v_ax, b_dir = _ortho_frame(bloom_dir)
    cup_base = center - b_dir * (radius * 0.10)

    # 1. Plump green calyx receptacle & 6 cupped pointed calyx sepals (LEAF_MOSS)
    s.orb(tuple(cup_base), (radius * 0.34, radius * 0.34, radius * 0.28), LEAF_MOSS, 12, 7)
    for j in range(n_sepals):
        ang = tau * j / n_sepals + 0.22
        rad_dir = u_ax * cos(ang) + v_ax * sin(ang)
        sep_base = cup_base + rad_dir * (radius * 0.18)
        sep_tip = cup_base + rad_dir * (radius * 0.92) + b_dir * (radius * 0.36)
        _botanical_leaf(
            s, sep_base, sep_tip, normal_hint=-b_dir + rad_dir * 0.35,
            width=radius * 0.28, arch=radius * 0.16, tile=LEAF_MOSS, steps=6, thick=0.0024,
        )

    # 2. Wide outer rose-rosette of lush cupped translucent sky-blue petals (PETAL_BLUE — rich floral volume!)
    for j in range(n_outer):
        ang = tau * j / n_outer
        rad_dir = u_ax * cos(ang) + v_ax * sin(ang)
        lift = 0.72 + 0.18 * (j % 2)
        spread = 1.08 - 0.10 * (j % 2)
        p_base = cup_base + b_dir * (radius * 0.10) + rad_dir * (radius * 0.14)
        p_tip = cup_base + b_dir * (radius * lift) + rad_dir * (radius * spread)
        _botanical_leaf(
            s, p_base, p_tip, normal_hint=rad_dir * 0.65 - b_dir * 0.75,
            width=radius * 0.56, arch=radius * 0.30, tile=PETAL_BLUE, steps=7, thick=0.0030,
        )

    # 3. Mid rose-rosette of cupped glowing cyan-heart petals (BLOSSOM_GLOW — EMISSIVE Slot 1!)
    for j in range(n_inner):
        ang = tau * (j + 0.5) / n_inner
        rad_dir = u_ax * cos(ang) + v_ax * sin(ang)
        p_base = cup_base + b_dir * (radius * 0.18) + rad_dir * (radius * 0.10)
        p_tip = cup_base + b_dir * (radius * 1.02) + rad_dir * (radius * 0.68)
        _botanical_leaf(
            s, p_base, p_tip, normal_hint=rad_dir * 0.48 - b_dir * 0.88,
            width=radius * 0.44, arch=radius * 0.24, tile=BLOSSOM_GLOW, steps=6, thick=0.0026,
        )

    # 4. Inner tight rose-bud petal whorl & luminous glowing bioluminescent heart!
    for j in range(5):
        ang = tau * j / 5.0 + 0.3
        rad_dir = u_ax * cos(ang) + v_ax * sin(ang)
        p_base = cup_base + b_dir * (radius * 0.28) + rad_dir * (radius * 0.05)
        p_tip = cup_base + b_dir * (radius * 1.06) + rad_dir * (radius * 0.34)
        _botanical_leaf(
            s, p_base, p_tip, normal_hint=rad_dir * 0.30 - b_dir * 0.95,
            width=radius * 0.30, arch=radius * 0.14, tile=PETAL_BLUE, steps=5, thick=0.0022,
        )
    heart_pos = cup_base + b_dir * (radius * 0.56)
    s.orb(tuple(heart_pos), (radius * 0.46, radius * 0.46, radius * 0.42), BLOSSOM_GLOW, 12, 8)
    for j in range(6):
        ang = tau * j / 6.0 + 0.4
        rad_dir = u_ax * cos(ang) + v_ax * sin(ang)
        st_tip = heart_pos + b_dir * (radius * 0.44) + rad_dir * (radius * 0.24)
        s.line([tuple(heart_pos), tuple(st_tip)], radius * 0.045, PETAL_BLUE, radius * 0.025, n=5)
        s.orb(tuple(st_tip), (radius * 0.10,) * 3, BLOSSOM_GLOW, 7, 5)

    # 5. Lush stem leaves & curling vine tendril anchoring the bloom organically!
    if add_leaves and len(pts) >= 10:
        for idx_p, s_ang, l_len in ((4, 0.7, radius * 0.92), (8, -0.9, radius * 0.78)):
            lp = pts[idx_p]
            ldir = (u_ax * cos(s_ang) + v_ax * sin(s_ang) * 0.6 + Vector((side_sign * 0.5, -0.25, 0.35))).normalized()
            _botanical_leaf(
                s, lp, lp + ldir * l_len, normal_hint=(0.0, -0.6, 0.8),
                width=l_len * 0.38, arch=l_len * 0.18, tile=LEAF_MOSS, steps=6,
            )
    if add_tendril and len(pts) >= 9:
        tp0 = pts[6]
        tp1 = tp0 + Vector((side_sign * radius * 1.15, 0.015, -radius * 0.25))
        _vine_tendril(s, tp0, tp1, normal_hint=(0.0, -1.0, 0.3), r0=0.0034, r1=0.0010, turns=1.45, coil_r=radius * 0.28)


def _glowing_bud(s, stem_pts, bud_radius=0.012, tile_stem=DARK_HEARTWOOD, add_leaf=True):
    """Delicate curved wooden twig bearing a tiny glowing sky-blue air-safety light-bud
    (for antler twig tips & forearm vine-bracer shoots — EXACT SourceCrops/14.jpg!)."""
    pts = _wood_branch(s, stem_pts, r0=bud_radius * 0.36, r1=bud_radius * 0.18, tile=tile_stem, steps=10, sides=7)
    tip = pts[-1]
    tang = (pts[-1] - pts[-2]).normalized()
    u_ax, v_ax, _ = _ortho_frame(tang)

    # Tiny green calyx cup cradling the glowing blue bud
    s.orb(tuple(tip - tang * (bud_radius * 0.25)), (bud_radius * 0.62,) * 3, LEAF_MOSS, 8, 5)
    # 4 delicate sky-blue outer bud petals embracing the glowing cyan-heart tip
    for j in range(4):
        ang = tau * j / 4.0
        rdir = u_ax * cos(ang) + v_ax * sin(ang)
        _botanical_leaf(
            s, tip - tang * (bud_radius * 0.15) + rdir * (bud_radius * 0.25),
            tip + tang * (bud_radius * 1.05) + rdir * (bud_radius * 0.52),
            normal_hint=rdir, width=bud_radius * 0.42, arch=bud_radius * 0.15,
            tile=PETAL_BLUE, steps=5, thick=0.0014,
        )
    # Luminous glowing cyan air-safety bud core (EMISSIVE Slot 1!)
    s.orb(tuple(tip + tang * (bud_radius * 0.52)), (bud_radius * 0.88, bud_radius * 0.88, bud_radius * 0.96),
          BLOSSOM_GLOW, 9, 6)

    if add_leaf and len(pts) >= 6:
        lp = pts[5]
        _botanical_leaf(
            s, lp, lp + (u_ax * 0.7 + tang * 0.7).normalized() * (bud_radius * 1.85),
            normal_hint=v_ax, width=bud_radius * 0.62, arch=bud_radius * 0.25,
            tile=LEAF_MOSS, steps=5, thick=0.0015,
        )


# =============================================================================
# 2. MAIN BUILD ENTRYPOINT
# =============================================================================

def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


# =============================================================================
# 3. LIVING FURROWED BARK TORSO, COLLAR BLOSSOMS & BOTANIST FIELD GEAR
# =============================================================================

def build_torso(s):
    """Athletic sylvan furrowed cedar-bark torso interwoven with twisting living wood sinews,
    pale sage-olive carved breastplate & rib fronds, overlapping leaf-collar petals,
    clavicle blooming blue collar buds, glowing hip bio-pods, saddle-leather seed-vial pouches
    & hammered-brass atmospheric sampler."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Lean-Heroic Furrowed Cedar-Bark Torso Core (EXACT silhouette of 14.jpg!)
    core_profile = [
        (0.778, 0.114, 0.092),
        (0.848, 0.132, 0.106),
        (0.920, 0.128, 0.102),
        (0.995, 0.124, 0.100),
        (1.080, 0.134, 0.108),
        (1.175, 0.156, 0.120),
        (1.270, 0.180, 0.130),
        (1.352, 0.190, 0.124),
        (1.406, 0.164, 0.108),
        (1.454, 0.104, 0.090),
    ]
    rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 28, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle organic anatomical bark-muscle relief along pectorals & obliques
            front = max(0.0, -sa)
            back = max(0.0, sa)
            pect = 0.012 * front * exp(-(((z - 1.305) / 0.075) ** 2)) * (0.4 + 0.6 * sin(2.0 * a) ** 2)
            spine_groove = -0.008 * back * exp(-((ca / 0.18) ** 2))
            row.append((rx * ca, ry * sa - pect - spine_groove, z))
        rows.append(row)
    s.rings(rows, CEDAR_BARK, True, True)

    # 2. Interwoven Diagonal Living-Wood Abdominal & Oblique Sinew Strands (EXACT 14.jpg!)
    for side in (-1, 1):
        for j, (z_lo, z_hi) in enumerate(((0.955, 1.075), (1.025, 1.150), (1.095, 1.215))):
            _wood_branch(
                s,
                [
                    (side * 0.012, -0.106, z_lo),
                    (side * 0.068, -0.116, (z_lo + z_hi) * 0.50),
                    (side * (0.125 + 0.014 * j), -0.072, z_hi),
                ],
                r0=0.0135, r1=0.0105, tile=CEDAR_BARK if j % 2 == 0 else DARK_HEARTWOOD,
                steps=10, sides=8, flute=0.18,
            )
        # Dorsal twisted cedar-bark latissimus & paraspinal wood tendons
        _wood_branch(
            s,
            [
                (side * 0.036, 0.098, 0.945),
                (side * 0.072, 0.118, 1.165),
                (side * 0.095, 0.110, 1.365),
            ],
            r0=0.018, r1=0.014, tile=DARK_HEARTWOOD, steps=12, sides=8, flute=0.18,
        )

    # 3. CARVED PALE SAGE-OLIVE LIVING-WOOD BREASTPLATE & RIB FRONDS (EXACT SourceCrops/14.jpg!)
    # Central vertical living-wood sternum stem hugging torso tightly from solar plexus up into collar fork!
    _bark_plate(
        s,
        [
            (0.0, -0.106, 1.108),
            (0.0, -0.128, 1.258),
            (0.0, -0.118, 1.398),
        ],
        half_w_fn=lambda t: 0.016 + 0.014 * sin(pi * t),
        thick_fn=lambda t: 0.012 + 0.004 * sin(pi * t),
        out_dir=(0.0, -1.0, 0.0),
        tile=SAGE_WOOD, steps=10, ridge_amp=0.38,
    )
    for side in (-1, 1):
        # Upper sculpted sage-wood pectoral leaf-plate hugging the chest seamlessly into deltoid!
        _bark_plate(
            s,
            [
                (side * 0.012, -0.126, 1.298),
                (side * 0.092, -0.132, 1.318),
                (side * 0.184, -0.088, 1.368),
            ],
            half_w_fn=lambda t: 0.060 * (0.76 + 0.32 * sin(pi * t)),
            thick_fn=lambda t: 0.018 * (0.82 + 0.24 * sin(pi * t)),
            out_dir=(side * 0.28, -0.94, 0.16),
            tile=SAGE_WOOD, steps=10, ridge_amp=0.36,
        )
        # Lower pectoral sculpted wood frond wrapping snugly under chest toward side ribs
        _bark_plate(
            s,
            [
                (side * 0.010, -0.120, 1.224),
                (side * 0.090, -0.124, 1.240),
                (side * 0.170, -0.072, 1.280),
            ],
            half_w_fn=lambda t: 0.036 * (0.74 + 0.32 * sin(pi * t)),
            thick_fn=lambda t: 0.013 * (0.82 + 0.22 * sin(pi * t)),
            out_dir=(side * 0.34, -0.92, -0.10),
            tile=SAGE_WOOD, steps=9, ridge_amp=0.32,
        )
        # 2 curving sage-wood rib-fronds hugging the lower ribcage tightly (ZERO Profile gap!)
        for j, (zr0, zr1, wr) in enumerate(((1.186, 1.138, 0.019), (1.136, 1.084, 0.015))):
            _bark_plate(
                s,
                [
                    (side * 0.016, -0.112, zr0),
                    (side * 0.098, -0.106, zr0 - 0.020),
                    (side * 0.148, -0.036, zr1),
                ],
                half_w_fn=lambda t, w=wr: w * (0.68 + 0.40 * sin(pi * t)),
                thick_fn=lambda t: 0.0085,
                out_dir=(side * 0.48, -0.86, -0.12),
                tile=SAGE_WOOD, steps=8, ridge_amp=0.28,
            )

        # Sweeping clavicle woody branch collar arching cleanly up from sternum around base of neck to shoulders!
        _wood_branch(
            s,
            [
                (side * 0.014, -0.122, 1.372),
                (side * 0.098, -0.108, 1.420),
                (side * 0.170, -0.042, 1.434),
                (side * 0.164,  0.072, 1.416),
            ],
            r0=0.017, r1=0.013, tile=SAGE_WOOD, steps=14, sides=9, flute=0.14,
        )

        # Overlapping sculpted botanical leaf-collar petals framing the neck & Cape mantle attachment!
        for li, (ang_c, r_col, l_len, t_l) in enumerate((
            (-1.10, 0.112, 0.078, LEAF_MOSS),
            (-0.45, 0.126, 0.088, SAGE_WOOD),
            ( 0.25, 0.132, 0.092, LEAF_MOSS),
            ( 0.95, 0.118, 0.086, SAGE_WOOD),
        )):
            cx = side * r_col * cos(ang_c * 0.55)
            cy = r_col * sin(ang_c)
            p_root = Vector((cx, cy, 1.438))
            out_v = Vector((side * 0.52, sin(ang_c) * 0.72, -0.36)).normalized()
            _botanical_leaf(
                s, p_root, p_root + out_v * l_len,
                normal_hint=(side * 0.3, sin(ang_c) * 0.6, 0.75),
                width=0.034, arch=0.014, tile=t_l, steps=7, thick=0.0028,
            )

        # Antique hammered-brass botanical leaf mantle clasp anchoring the Cape at the front collarbones!
        clasp_p = (side * 0.124, -0.102, 1.408)
        s.orb(clasp_p, (0.017, 0.010, 0.022), ANTIQUE_BRASS, 12, 8)
        s.orb((clasp_p[0], clasp_p[1] - 0.008, clasp_p[2]), (0.009, 0.006, 0.013), PETAL_BLUE, 10, 6)

    # 4. UPPER CLAVICLE / COLLAR BLOOMING BLUE AIR-SAFETY FLOWERS (Chest-mounted inner blooms
    # angled gracefully forward so their lush rose petals & glowing cyan hearts greet the viewer!)
    _blooming_blossom(
        s,
        [
            (0.118, -0.016, 1.418),
            (0.148,  0.008, 1.472),
            (0.176,  0.014, 1.528),
        ],
        bloom_dir=(0.22, -0.56, 0.80),
        radius=0.039, n_outer=8, n_inner=6, n_sepals=5,
        add_leaves=True, add_tendril=False, side_sign=1.0,
    )
    _blooming_blossom(
        s,
        [
            (-0.118, -0.016, 1.418),
            (-0.144,  0.010, 1.464),
            (-0.168,  0.016, 1.512),
        ],
        bloom_dir=(-0.22, -0.56, 0.80),
        radius=0.035, n_outer=7, n_inner=5, n_sepals=5,
        add_leaves=True, add_tendril=False, side_sign=-1.0,
    )

    # 5. INTERTWINED VINE & SADDLE-LEATHER WAIST GIRDLE, PROMINENT GLOWING HIP BIO-PODS & HARDWARE!
    s.form([
        (0.912, 0.146, 0.118),
        (0.946, 0.150, 0.122),
        (0.978, 0.144, 0.116),
    ], SADDLE_LEATHER, 28, True)
    for z_v, ph in ((0.928, 0.0), (0.962, 1.4)):
        ring_pts = [
            (
                0.156 * cos(a),
                0.128 * sin(a),
                z_v + 0.014 * sin(3.0 * a + ph) - 0.020 * max(0.0, -sin(a)),
            )
            for a in np.linspace(0.0, tau, 36)
        ]
        s.line(ring_pts, 0.011, LEAF_MOSS, n=7)
    s.orb((0.0, -0.126, 0.940), (0.026, 0.012, 0.024), ANTIQUE_BRASS, 12, 8)
    s.orb((0.0, -0.135, 0.940), (0.011, 0.007, 0.011), BLOSSOM_GLOW, 10, 6)

    # SIGNATURE TWIN GLOWING TURQUOISE-CYAN HIP BIO-PODS prominently visible on outer-front hips (EXACT 14.jpg!)
    for side in (-1, 1):
        pod_r = 0.044 if side > 0 else 0.036  # Faithful subtle asymmetry matching SourceCrops/14.jpg!
        pod_c = Vector((side * 0.170, -0.072, 0.918))
        # Luminous glowing cyan-blue spore/air-sensor bio-pod core!
        s.orb(tuple(pod_c), (pod_r * 0.92, pod_r * 0.86, pod_r * 0.98), BLOSSOM_GLOW, 14, 9)
        # Cupped translucent sky-blue floral petals cradling the outer/upper rim of the bio-pod
        for j in range(6):
            ang = tau * j / 6.0
            rdir = Vector((side * 0.35 + 0.42 * cos(ang), -0.35 + 0.30 * sin(ang), 0.45 * sin(ang))).normalized()
            _botanical_leaf(
                s, pod_c - Vector((side * 0.012, -0.008, 0.022)),
                pod_c + rdir * (pod_r * 1.15), normal_hint=rdir,
                width=pod_r * 0.40, arch=pod_r * 0.20, tile=PETAL_BLUE, steps=5, thick=0.0020,
            )
        # Twisting emerald-moss vine cradle hugging underneath/behind the bio-pod so its front glow shines freely!
        for arc_s in (-1.0, 1.0):
            _wood_branch(
                s,
                [
                    (side * 0.128, -0.098, 0.958),
                    (side * (0.174 + 0.010 * arc_s), -0.055 + 0.018 * arc_s, 0.892 + 0.022 * arc_s),
                    (side * 0.148,  0.022, 0.905),
                ],
                r0=0.0090, r1=0.0055, tile=LEAF_MOSS, steps=10, sides=7,
            )

    # WEATHERED SADDLE-LEATHER SEED-VIAL BELT POUCH (right rear-hip, -X) &
    # ANTIQUE HAMMERED-BRASS ATMOSPHERIC SAMPLER CANISTER (left rear-hip, +X)!
    # Right-side weathered saddle-leather botanist seed-vial pouch visible cleanly in Profile!
    pouch_c = (-0.156, 0.036, 0.916)
    s.block(pouch_c, (0.026, 0.044, 0.056), SADDLE_LEATHER, cut=0.30)
    s.block((pouch_c[0] - 0.024, pouch_c[1], pouch_c[2] + 0.022), (0.008, 0.046, 0.024), SADDLE_LEATHER, cut=0.35)
    s.orb((pouch_c[0] - 0.032, pouch_c[1], pouch_c[2] + 0.012), (0.005, 0.008, 0.009), ANTIQUE_BRASS, 8, 5)
    for vi in (-1, 0, 1):
        vx = pouch_c[0] - 0.028
        vy = pouch_c[1] + vi * 0.018
        s.bar((vx, vy, pouch_c[2] - 0.028), (vx, vy, pouch_c[2] + 0.018), 0.0066, PETAL_BLUE, n=10)
        s.bar((vx, vy, pouch_c[2] + 0.016), (vx, vy, pouch_c[2] + 0.026), 0.0076, ANTIQUE_BRASS, n=10)
        s.orb((vx, vy, pouch_c[2] - 0.006), (0.0046, 0.0046, 0.010), BLOSSOM_GLOW, 8, 5)

    # Left-side antique hammered-brass atmospheric bio-sampler canister with luminous cyan air-purity dial!
    samp_c = (0.156, 0.038, 0.916)
    s.bar((samp_c[0], samp_c[1], samp_c[2] - 0.048), (samp_c[0], samp_c[1], samp_c[2] + 0.048), 0.023, ANTIQUE_BRASS, n=16)
    for zh in (samp_c[2] - 0.042, samp_c[2] + 0.042):
        s.hoop((samp_c[0], samp_c[1], zh), 0.025, 0.0045, SADDLE_LEATHER, False, 16)
    s.bar((samp_c[0], samp_c[1], samp_c[2] - 0.022), (samp_c[0], samp_c[1], samp_c[2] + 0.022), 0.020, PETAL_BLUE, n=14)
    s.orb((samp_c[0] + 0.020, samp_c[1] - 0.004, samp_c[2]), (0.006, 0.010, 0.012), BLOSSOM_GLOW, 10, 6)
    s.block((samp_c[0] - 0.008, samp_c[1], samp_c[2] + 0.056), (0.014, 0.018, 0.020), SADDLE_LEATHER, cut=0.25)


# =============================================================================
# 4. FLOWING MOSS-LINEN BOTANICAL MANTLE (CAPE) & LEAF-TRIMMED SPLIT ROBES (FLAP0/1)
# =============================================================================

def build_cape(s):
    """Flowing double-sided weathered moss-green & deep-earth woven linen botanical mantle
    (Cape, pivot (0, 0.13, 1.38)) with organic leaf-scalloped hem & gold-embroidered vine border.

    Hugs cleanly behind the overlapping leaf-collar petals (y >= 0.125 at shoulders, sweeping to
    y = 0.27 at mid-calf hem z = 0.34..0.44) so Sylas's iconic front botanical silhouette stays
    100% open & faithful to SourceCrops/14.jpg while adding lush flowing linen drapery!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 36, 36
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at collar, 1 at flowing leaf-cut hem
        half_w = 0.152 + 0.215 * (drop ** 0.86)
        shoulder_roll = 0.048 * (1.0 - exp(-((drop / 0.16) ** 1.4)))
        s_wave = 0.016 * sin(pi * drop * 1.4) + 0.092 * (drop ** 1.35)
        y_center = 0.110 + shoulder_roll + s_wave
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            pleat_env = (drop ** 1.05) * (0.60 + 0.40 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(4.0 * pi * su + 0.25 * drop)
                + 0.008 * cos(8.0 * pi * su - 0.40 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(4.0 * pi * su) * pleat_env

            # Organic multi-lobed botanical leaf-cut hem (central leaf point + two graceful side lobes!)
            hem_leaf = (
                -0.072 * exp(-((su / 0.26) ** 2))
                - 0.036 * exp(-(((abs(su) - 0.68) / 0.22) ** 2))
                + 0.048 * sin(pi * abs(su)) ** 1.3
            )
            z_hem = 0.365 + hem_leaf + 0.007 * cos(6.0 * pi * su)
            z_top = 1.416 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            wrap_y = -0.062 * (su * su) * (0.28 + 0.72 * (v ** 1.4))
            x = half_w * su + pleat_x
            y = y_center + wrap_y + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0066, z + 0.002 * drop))
        # Reverse row order so outer mantle normals point strictly +Y (outward/back)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=MOSS_LINEN,
        inner_tile=LINEN_LINING,
        edge_tile=ANTIQUE_BRASS,
        edge_radius=0.0032,
    )

    # Gold-embroidered botanical vine border strip layered cleanly along the lower mantle hem!
    band_rows = []
    for k_row in range(0, 5):
        band_rows.append([(p[0], p[1] + 0.0028, p[2]) for p in outer_rows[k_row]])
    s.rings(band_rows, LINEN_LINING, True, False)

    # Antique-brass & moss-vine hem & vertical edge piping
    s.line(outer_rows[0], 0.0038, ANTIQUE_BRASS, n=6)
    s.line([(p[0], p[1] + 0.0030, p[2]) for p in outer_rows[4]], 0.0024, ANTIQUE_BRASS, n=6)
    s.line([r[0] for r in outer_rows], 0.0034, LEAF_MOSS, n=6)
    s.line([r[-1] for r in outer_rows], 0.0034, LEAF_MOSS, n=6)

    # Sculpted overlapping mossy leaf-mantle petals draping over the top of the Cape shoulder line
    for su_l in np.linspace(-0.72, 0.72, 7):
        px = 0.165 * su_l
        py = 0.145 - 0.036 * (su_l ** 2)
        _botanical_leaf(
            s, (px, py, 1.406), (px * 1.18, py + 0.058, 1.298 + 0.022 * abs(su_l)),
            normal_hint=(su_l * 0.3, 0.92, 0.25),
            width=0.036, arch=0.015, tile=LEAF_MOSS if int(round(su_l * 4)) % 2 == 0 else SAGE_WOOD,
            steps=7, thick=0.0028,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Flowing leaf-trimmed split botanist coat / leafy loin-tunic panels (Flap0/Flap1, pivots (±0.095, 0, 0.913)).

    Parented directly to each thigh joint in cantina_walker.gd so every leaf panel & trailing vine
    tendril flows organically WITH each striding leg! Generous +30mm radial clearance around the
    furrowed cedar-bark thighs + custom outward-flaring cloth_keys() guarantee ZERO thigh/knee
    clipping across Stride, Step, Bump, Reply & Recovery — while faithfully capturing the iconic
    layered mossy leaf skirt & trailing tendrils of SourceCrops/14.jpg!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # 1. Flowing Double-Sided Split Moss-Linen Botanist Robe Panel wrapping outer-front -> side -> rear thigh
        # (CCW angular sweep around +Z guarantees outward radial normals!)
        ang_start = -1.16 if side > 0 else (pi - 1.38)
        ang_end = 1.38 if side > 0 else (pi + 1.16)

        n_v, n_u = 24, 20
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

                # Generous radial clearance around thigh (thigh rx/ry <= 0.088; robe starts 0.118 -> flares 0.172!)
                rx = 0.118 + 0.054 * (drop ** 0.88) + pleat_r
                ry = 0.116 + 0.050 * (drop ** 0.88) + pleat_r
                cx = x_hip + side * (0.012 + 0.022 * drop)
                cy = 0.010 * drop

                # Leaf-cut split botanical tunic hem: slightly shorter at front slit (z=0.55, revealing
                # muscular cedar-bark thigh & diamond sage kneecap!) and sweeping longer along outer-side/rear (z=0.39)!
                leaf_point = -0.042 * exp(-(((u_front - 0.55) / 0.18) ** 2))
                z_hem = 0.555 - 0.140 * (u_front ** 0.88) + leaf_point + 0.015 * sin(3.0 * pi * u)
                z_top = 0.916 - 0.012 * u_front
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0058) * ca, cy + (ry - 0.0058) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=MOSS_LINEN,
            inner_tile=LINEN_LINING,
            edge_tile=ANTIQUE_BRASS,
            edge_radius=0.0026,
        )
        # Gold-embroidered botanical vine hem border strip along lower split robe panel
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (p[0] + (p[0] - x_hip) * 0.018, p[1] + p[1] * 0.018, p[2])
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, LINEN_LINING, True, False)
        s.line([r[0] for r in outer_rows], 0.0028, LEAF_MOSS, n=6)
        s.line([r[-1] for r in outer_rows], 0.0028, LEAF_MOSS, n=6)

        # 2. Layered Sculpted Living-Leaf Fronds & Trailing Vine Tendrils hugging the upper-front & side hip
        # (EXACT layered mossy leaf loincloth & trailing outer vine tendrils of SourceCrops/14.jpg!)
        # Front-medial layered leaf frond (stays cleanly on its own thigh side & well forward of thigh!)
        _botanical_leaf(
            s,
            (x_hip - side * 0.056, -0.132, 0.908),
            (x_hip - side * 0.064, -0.156, 0.568),
            normal_hint=(-side * 0.15, -0.98, 0.08),
            width=0.044, arch=0.018, tile=LEAF_MOSS, steps=9, thick=0.0032,
        )
        # Outer-front sculpted overlapping sage-moss hip leaf frond
        _botanical_leaf(
            s,
            (x_hip + side * 0.036, -0.118, 0.905),
            (x_hip + side * 0.112, -0.114, 0.618),
            normal_hint=(side * 0.55, -0.82, 0.10),
            width=0.048, arch=0.020, tile=SAGE_WOOD, steps=8, thick=0.0030,
        )
        # Trailing organic vine tendrils cascading from outer hip skirt (EXACT silhouette detail of 14.jpg!)
        _vine_tendril(
            s,
            (x_hip + side * 0.125, -0.040, 0.855),
            (x_hip + side * 0.215,  0.018, 0.448),
            normal_hint=(side * 0.85, -0.45, 0.15),
            r0=0.0062, r1=0.0016, turns=0.85, coil_r=0.020, tile=LEAF_MOSS, steps=18,
        )
        _vine_tendril(
            s,
            (x_hip + side * 0.118,  0.042, 0.835),
            (x_hip + side * 0.195,  0.098, 0.482),
            normal_hint=(side * 0.78, 0.58, 0.10),
            r0=0.0052, r1=0.0014, turns=0.75, coil_r=0.018, tile=DARK_HEARTWOOD, steps=16,
        )

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. FURROWED BARK LEGS, DIAMOND LEAF KNEECAPS, VINE GREAVES & ROOT-WRAPPED FEET
# =============================================================================

def build_legs(s):
    """Living furrowed cedar-bark legs, sculpted diamond sage-wood kneecaps, spiraling emerald-moss
    vine greaves & grounded 3-toed organic root-wrapped sylvan feet (Z=0.002)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.474, 0.056, 0.060),
            (0.575, 0.068, 0.072),
            (0.710, 0.079, 0.083),
            (0.842, 0.084, 0.086),
            (0.918, 0.070, 0.072),
        ], CEDAR_BARK, 18, smooth=True, x=x)

        # Interwoven spiral woody sinew fibers wrapping down the cedar-bark thigh (EXACT 14.jpg!)
        for s_off, tile_v in ((-0.45, DARK_HEARTWOOD), (0.35, CEDAR_BARK)):
            pts_v = [
                (
                    x + (0.074 - 0.014 * t) * cos(s_off + side * 1.45 * t),
                    (0.078 - 0.014 * t) * sin(s_off + side * 1.45 * t) - 0.004,
                    0.875 - 0.365 * t,
                )
                for t in np.linspace(0.0, 1.0, 12)
            ]
            s.line(pts_v, 0.010, tile_v, 0.007, n=7)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        s.orb((x, 0.0, 0.485), (0.054, 0.060, 0.058), CEDAR_BARK, 14, 9)
        s.form([
            (0.064, 0.040, 0.044, 0.002),
            (0.155, 0.046, 0.052, 0.010),
            (0.285, 0.058, 0.066, 0.014),
            (0.390, 0.062, 0.068, 0.006),
            (0.468, 0.054, 0.058, 0.000),
        ], CEDAR_BARK, 18, smooth=True, x=x)

        # Prominent Sculpted Diamond-Leaf Pale Sage-Wood Kneecap Shield (EXACT SourceCrops/14.jpg!)
        _bark_plate(
            s,
            [
                (x, -0.058, 0.418),
                (x, -0.074, 0.486),
                (x, -0.060, 0.556),
            ],
            half_w_fn=lambda t: 0.044 * (sin(pi * t) ** 0.72),
            thick_fn=lambda t: 0.022 * (0.45 + 0.65 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0),
            tile=SAGE_WOOD, steps=9, ridge_amp=0.52,
        )

        # Spiraling Moss-Green & Dark-Wood Living Vine Greaves wrapping the calf down to ankle (EXACT 14.jpg!)
        for j_v, (phase, r_v, tile_v) in enumerate(((0.0, 0.0095, LEAF_MOSS), (pi, 0.0085, SAGE_WOOD))):
            spiral = []
            for t in np.linspace(0.0, 1.0, 26):
                z_s = 0.088 + 0.345 * t
                ang = phase + side * tau * 1.45 * t
                rad_x = 0.046 + 0.019 * sin(pi * min(1.0, t * 1.05))
                rad_y = 0.050 + 0.022 * sin(pi * min(1.0, t * 1.05))
                spiral.append((x + rad_x * cos(ang), rad_y * sin(ang) + 0.008 * sin(pi * t), z_s))
            s.line(spiral, r_v, tile_v, r_v * 0.80, n=7)

        # Sculpted front shin bark-greave guard & delicate outer-calf leaf sprig
        _bark_plate(
            s,
            [
                (x, -0.046, 0.098),
                (x + side * 0.006, -0.064, 0.245),
                (x, -0.064, 0.398),
            ],
            half_w_fn=lambda t: 0.024 + 0.016 * sin(pi * t),
            thick_fn=lambda t: 0.012,
            out_dir=(side * 0.12, -0.99, 0.0),
            tile=SAGE_WOOD, steps=8, ridge_amp=0.40,
        )
        _botanical_leaf(
            s, (x + side * 0.055, 0.012, 0.265), (x + side * 0.092, 0.036, 0.355),
            normal_hint=(side * 0.8, 0.5, 0.2), width=0.020, arch=0.010, tile=LEAF_MOSS, steps=6,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # GROUNDED ORGANIC ROOT-WRAPPED 3-TOED SYLVAN BARK FEET (EXACT SourceCrops/14.jpg — planted at Z=0.002!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Ankle vine cuff collar wrapping top of root-boot cleanly
        s.hoop((x, 0.0, 0.092), 0.046, 0.010, LEAF_MOSS, False, 18)
        s.orb((x, -0.004, 0.076), (0.040, 0.046, 0.038), CEDAR_BARK, 12, 8)
        # Planted woody plantar arch & gnarled root-heel spur (z = 0.002..0.055)
        s.orb((x, -0.036, 0.018), (0.046, 0.074, 0.015), DARK_HEARTWOOD, 12, 7)
        _bark_plate(
            s,
            [(x, -0.008, 0.088), (x, -0.052, 0.056), (x, -0.094, 0.032)],
            half_w_fn=lambda t: 0.042 * (0.85 + 0.22 * sin(pi * t)),
            thick_fn=lambda t: 0.020 * (1.0 - 0.25 * t),
            out_dir=(0.0, -0.45, 0.89), tile=CEDAR_BARK, steps=7, ridge_amp=0.38,
        )
        # Grounded woody heel root gripping behind ankle
        _wood_branch(
            s, [(x, 0.010, 0.056), (x, 0.056, 0.026), (x, 0.076, 0.008)],
            r0=0.030, r1=0.014, tile=DARK_HEARTWOOD, steps=8, sides=8,
        )

        # THREE DISTINCT ARTICULATED WOODY ROOT-TOES fanning solidly at Z=0.002! (EXACT 14.jpg!)
        toe_specs = [
            # (yaw, bx, length, r0, tile)
            (-side * 0.24, -side * 0.024, 0.106, 0.0175, CEDAR_BARK),     # Inner medial root-toe
            ( side * 0.02,  0.000,        0.126, 0.0195, CEDAR_BARK),     # Central primary root-toe
            ( side * 0.28,  side * 0.026, 0.108, 0.0175, DARK_HEARTWOOD), # Outer lateral root-toe
        ]
        for yaw, bx, t_len, tr, t_tile in toe_specs:
            dx_d, dy_d = sin(yaw), -cos(yaw)
            p0 = (x + bx, -0.062, 0.036)
            p1 = (x + bx + dx_d * (t_len * 0.50), -0.062 + dy_d * (t_len * 0.50), 0.022)
            p2 = (x + bx + dx_d * (t_len * 0.90), -0.062 + dy_d * (t_len * 0.90), 0.011)
            p3 = (x + bx + dx_d * (t_len * 1.14), -0.062 + dy_d * (t_len * 1.14), 0.003)
            _wood_branch(s, [p0, p1, p2, p3], r0=tr, r1=tr * 0.34, tile=t_tile, steps=10, sides=8, flute=0.16)
            # Grounded plantar pad directly beneath root-toe
            s.orb((p2[0], p2[1], 0.008), (tr * 0.78, tr * 0.90, 0.006), DARK_HEARTWOOD, 8, 5)


# =============================================================================
# 6. ARTICULATED BARK ARMS, JOINT-MOUNTED BLOOMING BLUE FLOWERS & WOODY-VINE HANDS
# =============================================================================

def build_arms(s):
    """Furrowed cedar-bark arms with overlapping sage-wood leaf pauldrons, JOINT-MOUNTED
    blooming sky-blue air-safety flowers (Upper0/Upper1), vine-wrapped forearm bracers with
    glowing cyan light-bud twigs (Fore0/Fore1), and articulated woody-vine hands (Palm0/1, Digits0/1)!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        # SHOULDER BLOSSOMS MOUNTED HERE SO THEY FLEX ORGANICALLY WITH EVERY ARM JOINT!!
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        s.form([
            (1.048, 0.042, 0.044),
            (1.135, 0.050, 0.052),
            (1.245, 0.058, 0.060),
            (1.345, 0.064, 0.064),
            (1.392, 0.046, 0.048),
        ], CEDAR_BARK, 16, smooth=True, x=x)

        # Twisting dark-bark sinew muscle bands along upper arm
        for ph in (-0.6, 1.8):
            pts_a = [
                (x + 0.054 * cos(ph + side * 1.3 * t), 0.056 * sin(ph + side * 1.3 * t), 1.335 - 0.265 * t)
                for t in np.linspace(0.0, 1.0, 10)
            ]
            s.line(pts_a, 0.0085, DARK_HEARTWOOD, 0.0065, n=6)

        # Overlapping Carved Pale Sage-Wood Leaf-Frond Shoulder Pauldrons (EXACT SourceCrops/14.jpg!)
        for li, (z_top, z_bot, x_out, y_off, w_l, t_p) in enumerate((
            (1.418, 1.275, 0.074,  0.000, 0.058, SAGE_WOOD),
            (1.388, 1.238, 0.078, -0.036, 0.044, LEAF_MOSS),
            (1.388, 1.242, 0.076,  0.038, 0.044, SAGE_WOOD),
        )):
            _bark_plate(
                s,
                [
                    (x + side * 0.008, y_off * 0.4, z_top),
                    (x + side * x_out, y_off, (z_top + z_bot) * 0.52),
                    (x + side * (x_out * 0.88), y_off * 1.1, z_bot),
                ],
                half_w_fn=lambda t, w=w_l: w * (0.55 + 0.55 * sin(pi * (t ** 0.85))),
                thick_fn=lambda t: 0.018 * (0.65 + 0.40 * sin(pi * t)),
                out_dir=(side * 0.82, y_off * 4.5, 0.45),
                tile=t_p, steps=8, ridge_amp=0.44,
            )

        # HERO JOINT-MOUNTED BLOOMING BLUE AIR-SAFETY FLOWERS ON UPPER0 / UPPER1!!
        # Lush multi-petal sky-blue rose/thistle blooms on sturdy curving woody stems (EXACT SourceCrops/14.jpg!)
        if side > 0:
            # Left shoulder (+X): Tall hero blooming rose-thistle flower + outer sweeping bloom!
            _blooming_blossom(
                s,
                [
                    (x + 0.014,  0.004, 1.385),
                    (x + 0.056,  0.006, 1.472),
                    (x + 0.104,  0.004, 1.578),
                ],
                bloom_dir=(0.24, -0.54, 0.81),
                radius=0.060, n_outer=10, n_inner=7, n_sepals=6,
                add_leaves=True, add_tendril=True, side_sign=1.0,
            )
            _blooming_blossom(
                s,
                [
                    (x + 0.044,  0.012, 1.352),
                    (x + 0.108,  0.010, 1.404),
                    (x + 0.172,  0.004, 1.472),
                ],
                bloom_dir=(0.46, -0.54, 0.70),
                radius=0.048, n_outer=9, n_inner=6, n_sepals=5,
                add_leaves=True, add_tendril=True, side_sign=1.0,
            )
        else:
            # Right shoulder (-X): Lush primary blooming blue flower + lower-outer companion bloom!
            _blooming_blossom(
                s,
                [
                    (x - 0.014,  0.004, 1.385),
                    (x - 0.054,  0.006, 1.462),
                    (x - 0.098,  0.004, 1.548),
                ],
                bloom_dir=(-0.24, -0.54, 0.81),
                radius=0.054, n_outer=9, n_inner=7, n_sepals=6,
                add_leaves=True, add_tendril=True, side_sign=-1.0,
            )
            _blooming_blossom(
                s,
                [
                    (x - 0.044,  0.012, 1.352),
                    (x - 0.104,  0.010, 1.392),
                    (x - 0.162,  0.004, 1.448),
                ],
                bloom_dir=(-0.46, -0.54, 0.70),
                radius=0.042, n_outer=8, n_inner=6, n_sepals=5,
                add_leaves=True, add_tendril=True, side_sign=-1.0,
            )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        # VINE-WRAPPED FOREARM BRACERS & GLOWING LIGHT-BUD TWIGS FLEXING WITH ELBOWS!!
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.046, 0.048, 0.048), CEDAR_BARK, 12, 8)
        s.form([
            (0.794, 0.034, 0.036),
            (0.875, 0.042, 0.044),
            (0.985, 0.050, 0.052),
            (1.052, 0.044, 0.046),
        ], CEDAR_BARK, 16, smooth=True, x=x)

        # Sculpted Pale Sage-Wood & Emerald-Moss Leaf-Wrapped Forearm Bracers (EXACT SourceCrops/14.jpg!)
        _bark_plate(
            s,
            [
                (x + side * 0.028, -0.014, 0.808),
                (x + side * 0.048, -0.014, 0.928),
                (x + side * 0.054,  0.002, 1.045),
            ],
            half_w_fn=lambda t: 0.030 + 0.022 * (t ** 0.75),
            thick_fn=lambda t: 0.015 + 0.005 * sin(pi * t),
            out_dir=(side * 0.90, -0.42, 0.05),
            tile=SAGE_WOOD, steps=9, ridge_amp=0.45,
        )
        # Spiral living green vine band wrapping tightly around wrist & mid-forearm!
        fore_vine = [
            (
                x + (0.040 + 0.014 * t) * cos(side * tau * 1.35 * t),
                (0.042 + 0.014 * t) * sin(side * tau * 1.35 * t),
                0.812 + 0.215 * t,
            )
            for t in np.linspace(0.0, 1.0, 22)
        ]
        s.line(fore_vine, 0.0075, LEAF_MOSS, 0.0058, n=7)

        # THREE DELICATE ARCHING WOODY TWIGS WITH GLOWING BLUE AIR-SAFETY LIGHT-BUDS ON EACH FOREARM!!
        # (EXACT signature forearm botanical light-buds of SourceCrops/14.jpg — flexing dynamically with Fore0/1!)
        for (zf, out_x, up_z, y_off, br) in (
            (0.968, 0.084, 0.088, -0.004, 0.0165),
            (0.908, 0.094, 0.064,  0.006, 0.0145),
            (0.848, 0.068, 0.044, -0.006, 0.0130),
        ):
            _glowing_bud(
                s,
                [
                    (x + side * 0.044, y_off, zf),
                    (x + side * (0.044 + out_x * 0.55), y_off + 0.006, zf + up_z * 0.45),
                    (x + side * (0.044 + out_x), y_off, zf + up_z),
                ],
                bud_radius=br, tile_stem=LEAF_MOSS, add_leaf=True,
            )

        # --- PALM & ARTICULATED WOODY-VINE HANDS (pivots (±0.232, 0, 0.798) & (±0.232, 0, 0.722)) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.hoop((x, 0.0, 0.796), 0.036, 0.007, LEAF_MOSS, False, 14)
        s.form([
            (0.718, 0.042, 0.020, -0.004),
            (0.744, 0.048, 0.024, -0.003),
            (0.774, 0.043, 0.024, -0.001),
            (0.796, 0.034, 0.022,  0.000),
        ], CEDAR_BARK, 14, smooth=True, x=x)

        # Carved pale sage-wood dorsal metacarpal leaf-plate & knuckle knots on back of hand
        _bark_plate(
            s,
            [(x + side * 0.003, 0.016, 0.792), (x + side * 0.005, 0.022, 0.758), (x + side * 0.003, 0.018, 0.726)],
            half_w_fn=lambda t: 0.034 * (0.75 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.009, out_dir=(side * 0.25, 0.96, 0.0), tile=SAGE_WOOD, steps=6,
        )
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.022
            s.orb((x + dx_k, 0.010, 0.724), (0.0095, 0.0095, 0.0105), DARK_HEARTWOOD, 8, 5)

        # Articulated woody-vine opposable thumb
        _wood_branch(
            s,
            [
                (x - side * 0.026, -0.006, 0.770),
                (x - side * 0.050, -0.020, 0.740),
                (x - side * 0.056, -0.040, 0.708),
                (x - side * 0.044, -0.054, 0.684),
            ],
            r0=0.0135, r1=0.0068, tile=CEDAR_BARK, steps=10, sides=8, flute=0.14,
        )

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Slender Articulated 3-Phalanx Woody-Vine Fingers curling cleanly in cantina_walker.gd!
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
            r0 = 0.0100 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.010, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.028, 0.724 - 0.075 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.046, 0.724 - 0.102 * l_sc)
            _wood_branch(s, [f0, f1, f2, f3], r0=r0, r1=r0 * 0.44, tile=CEDAR_BARK, steps=10, sides=7, flute=0.12)
            # Subtle dark-wood knuckle joints
            s.orb(f1, (r0 * 0.88, r0 * 0.88, r0 * 0.88), DARK_HEARTWOOD, 7, 5)
            s.orb(f2, (r0 * 0.74, r0 * 0.74, r0 * 0.74), DARK_HEARTWOOD, 7, 5)


# =============================================================================
# 7. NOBLE CARVED-WOOD SYLVAN HEAD, BRANCHING WOODEN ANTLERS, GAZE & LIPS
# =============================================================================

def build_head(s):
    """Noble carved-wood sylvan visage (Head, Gaze, Lips) faithfully matching SourceCrops/14.jpg:
    - ZERO metal horns, ZERO cartoon eyes/eyebrows, ZERO coarse polygon creases!
    - Muscular furrowed cedar-bark neck with braided sternocleidomastoid wood-tendons
    - Ultra-smooth 48x48 carved pale sage-olive noble visage with refined nose bridge, sculpted
      cheekbones, subtle serene carved-wood lips (Lips at Z=1.592), and calm luminous turquoise-cyan
      bioluminescent almond eyes (Gaze at exact Z=1.665)
    - Full-coverage woven cedar-bark & mossy cranial bark cap sheathing the back & sides of the
      cranium behind the carved face (flawless Profile & Back silhouette!)
    - Iridescent opaline lavender-jade crown bud crest (CROWN_BUD) embraced by parted sage-wood
      bark sheaths, pointed leaf ears, and gracefully curving multi-tine branching wooden antlers
      (DARK_HEARTWOOD) sprouting sculpted emerald leaves & tiny glowing sky-blue air-safety buds!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665

    # 1. Muscular Furrowed Cedar-Bark Neck with Braided Living-Wood Tendons (seamless Chest -> Head!)
    s.form([
        (1.410, 0.086, 0.084,  0.008),
        (1.468, 0.068, 0.068,  0.002),
        (1.528, 0.060, 0.062, -0.006),
        (1.586, 0.056, 0.058, -0.012),
    ], CEDAR_BARK, 26, smooth=True)
    # Central pale sage-wood throat-stem tendon bridging collarbone up beneath chin
    _wood_branch(
        s, [(0.0, -0.072, 1.418), (0.0, -0.062, 1.486), (0.0, -0.056, 1.548)],
        r0=0.015, r1=0.010, tile=SAGE_WOOD, steps=9, sides=8, flute=0.12,
    )
    for side in (-1, 1):
        _wood_branch(
            s,
            [
                (side * 0.046, -0.062, 1.416),
                (side * 0.060, -0.024, 1.494),
                (side * 0.054,  0.018, 1.568),
            ],
            r0=0.019, r1=0.012, tile=DARK_HEARTWOOD, steps=10, sides=8, flute=0.16,
        )
        _wood_branch(
            s,
            [
                (side * 0.052, 0.048, 1.426),
                (side * 0.046, 0.052, 1.504),
                (side * 0.038, 0.046, 1.576),
            ],
            r0=0.017, r1=0.011, tile=CEDAR_BARK, steps=9, sides=8, flute=0.14,
        )

    # 2. ULTRA-SMOOTH 48x48 SCULPTED NOBLE CARVED-WOOD SYLVAN VISAGE (ZERO shading creases!)
    skull_profile = [
        (-0.114, 0.024, 0.038, -0.032),  # Noble tapered chin apex
        (-0.098, 0.044, 0.066, -0.029),  # Sculpted lower chin
        (-0.074, 0.060, 0.088, -0.024),  # Mouth / serene jaw line
        (-0.046, 0.075, 0.104, -0.018),  # High noble cheekbones
        (-0.018, 0.086, 0.114, -0.012),  # Sub-orbital plane
        ( 0.004, 0.091, 0.118, -0.009),  # Orbital line (z = 1.669)
        ( 0.036, 0.096, 0.122, -0.002),  # Sculpted brow ridge
        ( 0.074, 0.091, 0.116,  0.008),  # Upper cranium
        ( 0.108, 0.068, 0.088,  0.015),  # Crown bud seat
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
            # Sleek aristocratic sylvan jaw taper
            jaw_taper = 1.0 - 0.16 * front_w * max(0.0, (-dz - 0.015) / 0.102)
            # Smoothly sculpted classical nose bridge + subtle nasal tip + philtrum dip
            nose_bridge = (
                0.0145 * exp(-((ca / 0.17) ** 2)) * front_w
                * exp(-(((dz + 0.016) / 0.042) ** 2))
            )
            nose_tip = (
                0.0085 * exp(-((ca / 0.18) ** 2)) * front_w
                * exp(-(((dz + 0.038) / 0.015) ** 2))
            )
            # Subtle noble brow arch flowing smoothly up toward temples
            brow_arch = (
                0.0095 * exp(-(((dz - (0.026 + 0.016 * abs(ca))) / 0.017) ** 2))
                * front_w * (0.40 + 0.60 * abs(ca))
            )
            # Sculpted high cheekbones & gentle sub-cheek hollow (EXACT 14.jpg!)
            cheek = (
                0.0090 * exp(-(((abs(ca) - 0.56) / 0.24) ** 2))
                * exp(-(((dz + 0.026) / 0.024) ** 2)) * front_w
            )
            cheek_hollow = (
                0.0055 * exp(-(((abs(ca) - 0.62) / 0.20) ** 2))
                * exp(-(((dz + 0.064) / 0.022) ** 2)) * front_w
            )
            # Smooth concave almond eye sockets cradling the glowing turquoise-cyan Gaze eyes!
            eye_recess = (
                0.0165 * exp(-(((abs(ca) - 0.42) / 0.18) ** 2))
                * exp(-(((dz - 0.001) / 0.018) ** 2)) * front_w
            )
            # Soft upper & lower lip fullness + subtle mentolabial chin cleft
            lips_bump = (
                0.0052 * exp(-((ca / 0.24) ** 2)) * exp(-(((dz + 0.070) / 0.012) ** 2)) * front_w
                - 0.0032 * exp(-((ca / 0.22) ** 2)) * exp(-(((dz + 0.088) / 0.009) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = (
                y_off + ry * sa
                - nose_bridge - nose_tip - brow_arch - cheek - lips_bump
                + eye_recess + cheek_hollow
            )
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, SYLVAN_FACE, True, True)

    # 3. FULL-COVERAGE WOVEN CEDAR-BARK CRANIAL CAP sheathing the back & sides of the skull!
    # Covers angles from right-temple (a = -0.18) around back (+Y, a = pi/2) to left-temple (a = pi + 0.18)
    # so Profile & Back show rich organic bark/moss hair-crown instead of bare face color!
    cap_rows = []
    for dz in np.linspace(-0.086, 0.132, 26):
        rx_b = float(np.interp(dz, h_keys, rx_keys))
        ry_b = float(np.interp(dz, h_keys, ry_keys))
        y_off = float(np.interp(dz, h_keys, y0_keys)) + 0.002
        # Sweeps cleanly further forward near top crown, receding smoothly behind ears/jaw!
        a_edge = -0.32 if dz > 0.04 else (-0.32 + 0.56 * max(0.0, (0.04 - dz) / 0.126))
        a_vals = np.linspace(a_edge, pi - a_edge, 28)
        row = []
        for idx_a, a in enumerate(a_vals):
            u_cap = idx_a / 27.0
            ca, sa = cos(a), sin(a)
            # Smoothly feathers thickness to 0 at hairline seam so bark cap melts organically into face!
            edge_taper = sin(pi * u_cap) ** 0.35
            z_env = sin(pi * max(0.0, min(1.0, (dz + 0.086) / 0.218)))
            thick_c = 0.0095 * edge_taper * (0.35 + 0.65 * z_env)
            bark_rib = 0.0038 * cos(12.0 * a + dz * 22.0) * edge_taper * z_env
            row.append(((rx_b + thick_c + bark_rib) * ca, y_off + (ry_b + thick_c + bark_rib) * sa, z + dz))
        cap_rows.append(row)
    s.rings(cap_rows, CEDAR_BARK, True, False)

    # 4. SIGNATURE IRIDESCENT LAVENDER-JADE CROWN BUD CREST & EMBRACING BARK SHEATHS (EXACT 14.jpg!)
    _bark_plate(
        s,
        [
            (0.0, -0.104, z + 0.052),
            (0.0, -0.056, z + 0.124),
            (0.0,  0.024, z + 0.172),
        ],
        half_w_fn=lambda t: 0.036 * (sin(pi * (0.14 + 0.86 * t)) ** 0.72),
        thick_fn=lambda t: 0.024 * (0.55 + 0.55 * sin(pi * t)),
        out_dir=(0.0, -0.45, 0.89),
        tile=CROWN_BUD, steps=10, ridge_amp=0.32,
    )
    # Parted carved sage-wood brow-crest bark sheaths hugging the crown bud tightly from between the eyes!
    for side in (-1, 1):
        _wood_branch(
            s,
            [
                (side * 0.014, -0.118, z + 0.028),
                (side * 0.036, -0.100, z + 0.072),
                (side * 0.044, -0.046, z + 0.124),
                (side * 0.026,  0.038, z + 0.162),
            ],
            r0=0.011, r1=0.008, tile=SAGE_WOOD, steps=12, sides=8, flute=0.14,
        )
        # Sculpted cedar-bark cheekbone-to-temple framing vines merging face seamlessly into cranial bark cap
        _wood_branch(
            s,
            [
                (side * 0.068, -0.052, z - 0.054),
                (side * 0.090, -0.020, z + 0.004),
                (side * 0.088,  0.044, z + 0.064),
                (side * 0.048,  0.114, z + 0.096),
            ],
            r0=0.013, r1=0.010, tile=DARK_HEARTWOOD, steps=12, sides=8, flute=0.16,
        )
        # Woven dark-bark occipital crown tresses draping cleanly down the back of the skull into the neck
        for bi, bx_s in enumerate((0.022, 0.056, 0.082)):
            _wood_branch(
                s,
                [
                    (side * bx_s * 0.85,  0.056, z + 0.126 - 0.022 * bi),
                    (side * bx_s,         0.124, z + 0.046 - 0.018 * bi),
                    (side * bx_s * 0.72,  0.098, z - 0.058 - 0.012 * bi),
                ],
                r0=0.017, r1=0.010, tile=DARK_HEARTWOOD if bi == 1 else CEDAR_BARK,
                steps=10, sides=8, flute=0.16,
            )

        # 5. POINTED BOTANICAL LEAF-SHAPED SYLVAN EARS sweeping gracefully back & upward (EXACT 14.jpg!)
        _botanical_leaf(
            s,
            (side * 0.084, -0.004, z - 0.006),
            (side * 0.158,  0.054, z + 0.072),
            normal_hint=(side * 0.25, -0.90, 0.35),
            width=0.024, arch=0.012, tile=SAGE_WOOD, steps=7, thick=0.0032,
        )
        _botanical_leaf(
            s,
            (side * 0.082,  0.008, z - 0.022),
            (side * 0.132,  0.058, z + 0.026),
            normal_hint=(side * 0.28, -0.88, 0.38),
            width=0.016, arch=0.008, tile=LEAF_MOSS, steps=6, thick=0.0024,
        )

        # 6. MULTI-TINE BRANCHING WOODEN ANTLERS WITH LEAVES & TINY GLOWING BLUE BUDS!!
        # Growing organically out of the carved brow-crest bark (ZERO smooth metal horns!)
        main_antler = [
            (side * 0.048, -0.068, z + 0.076),
            (side * 0.094, -0.042, z + 0.138),
            (side * 0.126,  0.004, z + 0.208),
            (side * 0.096,  0.026, z + 0.272),
        ]
        m_pts = _wood_branch(
            s, main_antler, r0=0.0165, r1=0.0044, tile=DARK_HEARTWOOD,
            steps=16, sides=9, flute=0.20, twist=1.6,
        )
        # Inner curved upper crown twig forked off main branch ending in glowing blue bud!
        _glowing_bud(
            s,
            [
                tuple(m_pts[7]),
                (side * 0.076, -0.024, z + 0.214),
                (side * 0.058, -0.014, z + 0.272),
            ],
            bud_radius=0.0115, tile_stem=DARK_HEARTWOOD, add_leaf=True,
        )
        # Outer forked secondary wooden tine sweeping gracefully outward with glowing blue tip bud!
        _glowing_bud(
            s,
            [
                tuple(m_pts[9]),
                (side * 0.148,  0.010, z + 0.206),
                (side * 0.166,  0.024, z + 0.242),
            ],
            bud_radius=0.0105, tile_stem=DARK_HEARTWOOD, add_leaf=True,
        )
        # Main wooden antler apex glowing blue air-safety flower bud!
        _glowing_bud(
            s,
            [tuple(m_pts[-3]), tuple(m_pts[-1]), (side * 0.088, 0.028, z + 0.292)],
            bud_radius=0.0120, tile_stem=DARK_HEARTWOOD, add_leaf=False,
        )
        # Lower swept temple twig branching backward along ear-crown line with emerald leaves!
        low_twig = _wood_branch(
            s,
            [
                (side * 0.076, -0.036, z + 0.054),
                (side * 0.124,  0.006, z + 0.102),
                (side * 0.144,  0.068, z + 0.154),
            ],
            r0=0.012, r1=0.0036, tile=DARK_HEARTWOOD, steps=12, sides=8, flute=0.18,
        )
        for l_pt, l_vec, lw in (
            (m_pts[5], Vector((side * 0.034, -0.014, 0.022)), 0.014),
            (m_pts[11], Vector((side * 0.030, 0.016, 0.024)), 0.013),
            (low_twig[6], Vector((side * 0.028, 0.018, 0.026)), 0.014),
        ):
            _botanical_leaf(
                s, l_pt, l_pt + l_vec, normal_hint=(0.0, -0.7, 0.7),
                width=lw, arch=0.006, tile=LEAF_MOSS, steps=5, thick=0.0018,
            )

        # Delicate dark-bark upper orbital lid rim framing the serene glowing eyes cleanly
        rim_pts = [
            (side * (0.041 - 0.023 * cos(u_e)), -0.114 + 0.008 * (cos(u_e) ** 2), z + 0.002 + 0.010 * sin(u_e))
            for u_e in np.linspace(0.0, pi, 11)
        ]
        s.line(rim_pts, 0.0026, DARK_HEARTWOOD, 0.0020, n=5)

    # 7. CALM LUMINOUS TURQUOISE-CYAN BIOLUMINESCENT EYES (Gaze, exact pivot Z=1.665!)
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
        s.rings(e_rows, BLOSSOM_GLOW, True, True)

    # 8. SERENE CARVED-WOOD BARK-CREVICE MOUTH seated seamlessly ON the sculpted chin surface! (Lips, Z=1.592)
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    # Subtle sculpted upper lip bow blended softly into SYLVAN_FACE
    s.line([
        (-0.019, -0.109, LIPS_PIVOT_Z + 0.0020),
        (-0.006, -0.1155, LIPS_PIVOT_Z + 0.0036),
        ( 0.000, -0.1165, LIPS_PIVOT_Z + 0.0028),
        ( 0.006, -0.1155, LIPS_PIVOT_Z + 0.0036),
        ( 0.019, -0.109, LIPS_PIVOT_Z + 0.0020),
    ], 0.0028, SYLVAN_FACE, 0.0014, n=7)
    # Fine serene dark-bark mouth crevice resting flush on the carved wood lip line
    s.line([
        (-0.018, -0.1085, LIPS_PIVOT_Z + 0.0004),
        ( 0.000, -0.1162, LIPS_PIVOT_Z - 0.0004),
        ( 0.018, -0.1085, LIPS_PIVOT_Z + 0.0004),
    ], 0.0015, DARK_HEARTWOOD, 0.0010, n=6)
    # Soft sculpted carved-wood lower lip contour
    s.line([
        (-0.015, -0.1095, LIPS_PIVOT_Z - 0.0044),
        ( 0.000, -0.1160, LIPS_PIVOT_Z - 0.0054),
        ( 0.015, -0.1095, LIPS_PIVOT_Z - 0.0044),
    ], 0.0030, SYLVAN_FACE, 0.0016, n=7)

    s.group("Head", (0.0, 0.0, 1.483))


# =============================================================================
# 8. CUSTOM FLOWING MOSS-LINEN SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group):
    """Custom organic linen 'Flow' & 'Sway' morph targets for Cape (moss-linen botanical mantle)
    and Flap0/Flap1 (leaf-trimmed split botanist tunic panels & trailing vine tendrils).

    C1-pinned at top seams; Cape billows naturally aft (+Y) with gentle botanical hem ripple;
    Flap0/Flap1 flare cleanly OUTWARD (±X) and slightly back (+Y) away from thighs & knees
    for ZERO clipping across Stride, Step, Bump, Reply & Recovery!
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
        wave_a = np.sin(x * 13.0 + t * 4.8) * 0.017 * pin
        wave_b = np.cos(x * 21.0 - t * 3.5) * 0.007 * pin
        dy = 0.145 * pin + 0.028 * (t ** 2) * np.cos(x * 7.5) + wave_a + wave_b
        dz = 0.042 * pin * t + 0.010 * np.cos(x * 10.0 + t * 4.2) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.005 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.115 * pin * (0.74 + 0.26 * np.cos(t * 4.0))
        sy = 0.025 * pin * np.sin(x * 10.0 + t * 4.0) + 0.015 * pin * t
        sz = 0.016 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1: flare cleanly OUTWARD radially away from striding thighs & knees!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 14.0 + t * 4.4) * 0.007 * pin
        dx = side * 0.050 * pin + ripple * 0.35
        dy = 0.038 * pin + ripple * 0.50
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.015 * pin + 0.010 * pin * np.sin(y * 12.0 + t * 4.0)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
