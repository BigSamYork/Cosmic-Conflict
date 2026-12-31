"""12 · Kael-Thas ("The Living Prism") — Wave 4 Rebuild.

Team 3 — Studio Vespera:
"Every fracture in the crystal plates records a winter survived."

- Integrated living crystalline humanoid anatomy faithfully matching SourceCrops/12.jpg:
  overlapping flat-faceted glacial-ice, pale sapphire & amethyst crystal plates bound over
  a deep midnight-obsidian crystalline mineral core with glowing cyan-violet internal fractures
- Integrated Crystal Helm / Head (ZERO bolted-on metal helmet, ZERO cartoon features!):
  sleek multi-faceted glacial-quartz skull with sweeping prismatic crystal crown spires
  growing organically from brow, crown & temples, crisp diamond brow-nasal ridge, luminous
  recessed ice-cyan prism eyes (Gaze at exact Z=1.665), and seamlessly integrated faceted
  mineral jaw articulation (Lips at Z=1.592)
- Iconic Radiant 4-Point Star-Prism Chest Core (emissive slot) embedded in sculpted
  overlapping pectoral & V-chevron abdominal crystal plates, dramatic sweeping crystal
  shoulder spires, crystal forearm gauntlets with outward crystal blade-spurs, and subtle
  orbiting faceted crystal micro-shards
- Articulated Crystal Hands & Feet (100% solving HOLD defects — ZERO boots or dark gloves!):
  * Palm0/1 + Digits0/1: faceted glacial-ice/amethyst crystal metacarpals, diamond crystal
    knuckles, articulated faceted crystal opposable thumb, and 4 articulated 3-phalanx
    multi-faceted crystal fingers curling cleanly in cantina_walker.gd!
  * Foot0/1: sculpted faceted crystalline instep, heel spur & 3 distinct articulated
    faceted crystal toe-digits merging organically from the crystal greaves & grounded at Z=0.002!
- Flowing Prismatic Shroud / Star-Woven Mantle (Cape + Flap0/Flap1):
  * Double-sided deep-indigo/violet astral mantle (Cape, pivot (0, 0.13, 1.38)) edged with
    luminous lavender-silver geometric prism embroidery & faceted crystal shoulder clasps
  * Split outer-hip/rear-side astral waist drapes (Flap0/Flap1, pivots (±0.095, 0, 0.913))
    leaving the iconic front faceted crystal thighs & knees unobstructed, with custom
    Flow/Sway cloth_keys() guaranteeing ZERO thigh/knee clipping across all 5 cantina poses!
- Paired with 2048x1536 GIMP 3.2-polished Crystal & Astral Cloth PBR textures (v12_*.png)

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v12.py (2048x1536, 4x3 grid of 512px tiles)
CRYSTAL_ICE = 0            # Hero glacial-ice & pale sapphire living crystal armor plates
CRYSTAL_AMETHYST = 1       # Hero amethyst-periwinkle & lavender-sapphire living crystal plates
PRISM_SILVER = 2           # Luminous lavender-silver / frost-platinum trim & clasp alloy
CRYSTAL_PALE_FACE = 3      # Smoothly faceted pale glacial-quartz crystal mask-head & brow
PRISM_CORE_GLOW = 4        # Emissive star-prism ice-cyan living core (chest star, Gaze eyes, veins)
CRYSTAL_SPIRES = 5         # Translucent-look prismatic glacial-cyan to amethyst spires
MINERAL_CORE = 6           # Deep midnight-indigo crystalline mineral core with glowing fractures
ASTRAL_MANTLE = 7          # Deep-indigo / cosmic-violet woven astral mantle (pbr_wool_twill)
MANTLE_LINING = 8          # Twilight-violet inner mantle lining with woven silver-prism diamonds
CRYSTAL_DEEP_SAPPHIRE = 9  # Deep royal sapphire-indigo faceted secondary crystal plates
CRYSTAL_DIGITS = 10        # Articulated glacial-sapphire & amethyst faceted crystal fingers/toes
PRISM_EMBROIDERY = 11      # Deep-indigo border band with luminous lavender-silver geometric prisms

PALETTE = "a6c8e8 868ed8 d4ccf8 bad4ee 9ef6ff"
FINISH = ["a6dcf8", "1d243c", "252250", "3c2f70", "485ea8", "92b2e4", "dcd4ff"]
SURFACE_KINDS = {
    0: "crystal",
    1: "crystal",
    2: "metal",
    3: "crystal",
    4: "signal",
    5: "crystal",
    6: "crystal",
    7: "cloth",
    8: "cloth",
    9: "crystal",
    10: "crystal",
    11: "cloth",
}

EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.592 # Upper jaw seam pivot so Lips scale.y subtly parts faceted crystalline jaw


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with genuine thickness and optional embroidered hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _crystal_shard(s, base, tip, r_base, tile=CRYSTAL_SPIRES, sides=6, flat=0.74,
                   bulge_t=0.28, bulge_scale=1.22, rot=0.0, taper_tip=0.0012):
    """Sculpt a razor-sharp flat-faceted prismatic crystal spire with crystalline pyramid apex.

    Uses right-handed local frame (u_vec x v_vec == +axis) and smooth=False so every planar
    crystal facet catches crisp specular glints in Godot!
    """
    a = Vector(base)
    b = Vector(tip)
    vec = b - a
    if vec.length < 1e-5:
        return
    axis = vec.normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u0 = ref.cross(axis).normalized()
    v0 = axis.cross(u0).normalized()
    cr, sr = cos(rot), sin(rot)
    u_vec = u0 * cr + v0 * sr
    v_vec = -u0 * sr + v0 * cr

    # Profile: slight root inset -> crisp prismatic crystal shoulder bulge -> clean bevel -> sharp point
    profile = [
        (0.00, r_base * 0.84),
        (0.10, r_base * 1.04),
        (bulge_t, r_base * bulge_scale),
        (0.76, r_base * 0.72),
        (0.92, r_base * 0.28),
        (1.00, taper_tip),
    ]
    rows = []
    for t, r in profile:
        c = a.lerp(b, t)
        ring = []
        for k in range(sides):
            ang = tau * k / sides
            ca, sa = cos(ang), sin(ang)
            # Subtle asymmetrical crystal prism compression for authentic quartz/amethyst cleavage
            rx = r * (1.0 + 0.08 * cos(2.0 * ang))
            ry = r * flat
            ring.append(tuple(c + u_vec * (rx * ca) + v_vec * (ry * sa)))
        rows.append(ring)
    s.rings(rows, tile, False, True)


def _diamond_shard(s, center, axis, half_len, radius, tile=CRYSTAL_SPIRES, sides=5):
    """Build a floating bi-pyramidal diamond crystal micro-shard (signature accent of 12.jpg!)."""
    c = Vector(center)
    ax = Vector(axis).normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(ax.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u_vec = ref.cross(ax).normalized()
    v_vec = ax.cross(u_vec).normalized()

    p_bot = c - ax * half_len
    p_top = c + ax * half_len
    profile = [
        (0.00, 0.0008),
        (0.28, radius * 0.76),
        (0.54, radius),
        (0.76, radius * 0.68),
        (1.00, 0.0008),
    ]
    rows = []
    for t, r in profile:
        p = p_bot.lerp(p_top, t)
        rows.append([
            tuple(p + u_vec * (r * cos(tau * k / sides)) + v_vec * (r * 0.78 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, False, True)


def _crystal_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=CRYSTAL_ICE,
                   steps=9, ridge_amp=0.45):
    """Loft an angular flat-shaded crystalline armor plate with a razor-crisp dorsal crystal keel."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    rows = []
    # Hexagonal beveled prism cross-section: flat back, chamfered side bevels, sharp central crystal ridge!
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),  # Sharp dorsal crystal crest ridge
        ( 0.78,  0.62),              # Right outer bevel
        ( 1.00,  0.00),              # Right crisp facet edge
        ( 0.74, -0.45),              # Right inner seating bevel
        (-0.74, -0.45),              # Left inner seating bevel
        (-1.00,  0.00),              # Left crisp facet edge
        (-0.78,  0.62),              # Left outer bevel
    ]
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()  # right-handed: u_vec x v_vec == +tang
        w = max(0.0025, half_w_fn(t))
        h = max(0.0018, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, False, True)


def _faceted_prism_segment(s, a, b, r_a, r_b, tile=CRYSTAL_DIGITS, sides=6, flat_y=0.86):
    """Build a single flat-shaded multi-faceted crystal phalanx or bone segment between two joints."""
    va, vb = Vector(a), Vector(b)
    vec = vb - va
    if vec.length < 1e-5:
        return
    axis = vec.normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u_vec = ref.cross(axis).normalized()
    v_vec = axis.cross(u_vec).normalized()
    profile = [
        (0.00, r_a * 0.84),
        (0.14, r_a * 1.05),
        (0.50, (r_a + r_b) * 0.52),
        (0.86, r_b * 1.02),
        (1.00, r_b * 0.80),
    ]
    rows = []
    for t, r in profile:
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + u_vec * (r * cos(tau * k / sides)) + v_vec * (r * flat_y * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, False, True)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Heroic V-tapered living crystal torso: dark obsidian mineral core, radiant 4-point
    star-prism chest heart, overlapping faceted glacial-ice & amethyst pectoral/abdominal plates,
    glowing internal cyan fracture seams, dorsal crystal spine plates & shoulder mantle clasps."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Dark Midnight-Indigo Crystalline Mineral Under-Core (athletic heroic V-taper!)
    core_profile = [
        (0.772, 0.120, 0.098),
        (0.842, 0.136, 0.110),
        (0.915, 0.132, 0.106),
        (0.990, 0.128, 0.104),
        (1.075, 0.138, 0.112),
        (1.168, 0.160, 0.124),
        (1.262, 0.184, 0.134),
        (1.348, 0.196, 0.130),
        (1.404, 0.172, 0.112),
        (1.456, 0.110, 0.096),
    ]
    c_rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 20, endpoint=False):
            ca, sa = cos(a), sin(a)
            row.append((rx * ca, ry * sa, z))
        c_rows.append(row)
    s.rings(c_rows, MINERAL_CORE, False, True)

    # 2. Radiant 4-Point Star-Prism Chest Core (SIGNATURE HERO FEATURE of SourceCrops/12.jpg!)
    # Recessed sapphire-ice crystal bezel + broad glowing diamond heart + 4 crisp luminous star rays!
    core_c = (0.0, -0.156, 1.278)
    s.orb((0.0, -0.146, 1.278), (0.056, 0.022, 0.068), CRYSTAL_ICE, 8, 5, faceted=True)
    # Central luminous faceted diamond star-heart (emissive tile 4!)
    s.orb(core_c, (0.036, 0.022, 0.048), PRISM_CORE_GLOW, 6, 4, faceted=True)
    # Crisp 4-point glowing star-prism rays radiating cleanly from chest heart!
    _crystal_shard(s, (0.0, -0.158, 1.278), (0.0, -0.148, 1.372), 0.018, PRISM_CORE_GLOW, sides=4, flat=0.52)
    _crystal_shard(s, (0.0, -0.158, 1.278), (0.0, -0.150, 1.186), 0.018, PRISM_CORE_GLOW, sides=4, flat=0.52)
    for side in (-1, 1):
        _crystal_shard(
            s, (0.0, -0.158, 1.278), (side * 0.072, -0.144, 1.282),
            0.015, PRISM_CORE_GLOW, sides=4, flat=0.50,
        )
        # Fine glowing cyan fracture veins branching up toward clavicles & down along sternum
        s.line([
            (side * 0.022, -0.156, 1.302),
            (side * 0.080, -0.152, 1.346),
            (side * 0.142, -0.122, 1.374),
        ], 0.0036, PRISM_CORE_GLOW, 0.0018, n=5)
        s.line([
            (side * 0.016, -0.148, 1.224),
            (side * 0.056, -0.140, 1.164),
            (side * 0.026, -0.134, 1.070),
        ], 0.0030, PRISM_CORE_GLOW, 0.0015, n=5)

    # 3. Sculpted Heroic Interlocking Glacial-Ice & Amethyst Pectoral & Trapezius Crystal Plates!
    for side in (-1, 1):
        # Broad upper glacial-ice pectoral crystal breastplate framing the radiant star-prism core!
        _crystal_plate(
            s,
            [
                (side * 0.036, -0.144, 1.264),
                (side * 0.112, -0.138, 1.308),
                (side * 0.190, -0.068, 1.348),
            ],
            half_w_fn=lambda t: 0.060 * (0.76 + 0.38 * sin(pi * (t ** 0.8))),
            thick_fn=lambda t: 0.028 * (0.80 + 0.28 * sin(pi * t)),
            out_dir=(side * 0.36, -0.92, 0.18),
            tile=CRYSTAL_ICE,
            steps=8, ridge_amp=0.52,
        )
        # Sculpted Crystalline Trapezius / Upper-Collar Cowl Ridge rising smoothly around base of neck!
        _crystal_plate(
            s,
            [
                (side * 0.032, -0.112, 1.388),
                (side * 0.112, -0.086, 1.416),
                (side * 0.168,  0.012, 1.428),
                (side * 0.082,  0.098, 1.464),
            ],
            half_w_fn=lambda t: 0.038 * (0.76 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (0.78 + 0.28 * sin(pi * t)),
            out_dir=(side * 0.42, -0.25, 0.87),
            tile=CRYSTAL_ICE,
            steps=9, ridge_amp=0.46,
        )
        # Lower-lateral sweeping faceted pectoral-rib plate closing chest-to-flank silhouette cleanly!
        _crystal_plate(
            s,
            [
                (side * 0.036, -0.142, 1.200),
                (side * 0.130, -0.116, 1.224),
                (side * 0.182, -0.008, 1.262),
                (side * 0.148,  0.096, 1.288),
            ],
            half_w_fn=lambda t: 0.044 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (0.78 + 0.26 * sin(pi * t)),
            out_dir=(side * 0.64, -0.74, -0.10),
            tile=CRYSTAL_AMETHYST,
            steps=9, ridge_amp=0.46,
        )
        # Sculpted lateral serratus / flank crystal carapace plate (eliminates hollow rib gaps in Profile!)
        _crystal_plate(
            s,
            [
                (side * 0.128, -0.044, 0.962),
                (side * 0.146, -0.014, 1.095),
                (side * 0.172,  0.008, 1.228),
            ],
            half_w_fn=lambda t: 0.056 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.020,
            out_dir=(side * 0.96, 0.08, 0.0),
            tile=CRYSTAL_DEEP_SAPPHIRE,
            steps=8, ridge_amp=0.38,
        )

    # 4. Layered 4-Tier Tightly Overlapping Faceted V-Chevron Abdominal & Oblique Crystal Plates!
    ab_tiers = [
        # (z_center, half_w, y_front, tile_mid, tile_side)
        (1.160, 0.078, -0.136, CRYSTAL_ICE, CRYSTAL_AMETHYST),
        (1.096, 0.068, -0.128, CRYSTAL_AMETHYST, CRYSTAL_ICE),
        (1.034, 0.060, -0.122, CRYSTAL_ICE, CRYSTAL_AMETHYST),
        (0.974, 0.054, -0.118, CRYSTAL_AMETHYST, CRYSTAL_DEEP_SAPPHIRE),
    ]
    for zc, hw, yf, t_mid, t_side in ab_tiers:
        # Central faceted diamond abdominal crystal plate (interlocking sculpted crystal musculature!)
        _crystal_plate(
            s,
            [
                (0.0, yf + 0.003, zc + 0.046),
                (0.0, yf - 0.009, zc),
                (0.0, yf + 0.003, zc - 0.046),
            ],
            half_w_fn=lambda t, w=hw: w * (0.58 + 0.52 * sin(pi * t)),
            thick_fn=lambda t: 0.020 * (0.72 + 0.36 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0),
            tile=t_mid,
            steps=6, ridge_amp=0.48,
        )
        # Flanking faceted oblique crystal rib-plates sweeping seamlessly back into lateral carapace!
        for side in (-1, 1):
            _crystal_plate(
                s,
                [
                    (side * (hw * 0.72), yf + 0.008, zc - 0.006),
                    (side * (hw * 1.68), yf + 0.048, zc + 0.016),
                    (side * (hw * 2.10), 0.022, zc + 0.044),
                ],
                half_w_fn=lambda t: 0.039 * (0.72 + 0.34 * sin(pi * t)),
                thick_fn=lambda t: 0.019 * (0.76 + 0.26 * sin(pi * t)),
                out_dir=(side * 0.72, -0.68, 0.08),
                tile=t_side,
                steps=7, ridge_amp=0.40,
            )

    # 5. Faceted Crystalline Pelvis / Hip Armor & Waist Belt-Crest (EXACT 12.jpg V-taper pelvis!)
    # Sculpted inverted-triangle glacial-ice pelvic centerpiece
    _crystal_plate(
        s,
        [
            (0.0, -0.114, 0.946),
            (0.0, -0.126, 0.876),
            (0.0, -0.098, 0.794),
        ],
        half_w_fn=lambda t: 0.068 * (1.0 - 0.66 * (t ** 1.15)),
        thick_fn=lambda t: 0.020 * (0.85 + 0.25 * sin(pi * t)),
        out_dir=(0.0, -0.96, -0.26),
        tile=CRYSTAL_ICE,
        steps=7, ridge_amp=0.52,
    )
    # Bilateral angular crystalline iliac waist-crest plates wrapping around the hips
    for side in (-1, 1):
        _crystal_plate(
            s,
            [
                (side * 0.046, -0.114, 0.916),
                (side * 0.126, -0.072, 0.936),
                (side * 0.136,  0.046, 0.932),
            ],
            half_w_fn=lambda t: 0.030 * (0.72 + 0.35 * sin(pi * t)),
            thick_fn=lambda t: 0.018 * (0.75 + 0.28 * sin(pi * t)),
            out_dir=(side * 0.76, -0.58, 0.28),
            tile=CRYSTAL_AMETHYST,
            steps=7, ridge_amp=0.48,
        )
        # Signature waist-side crystalline amethyst buckle/clasp anchoring Flap0/Flap1 drapes!
        s.orb((side * 0.138, -0.022, 0.922), (0.016, 0.020, 0.022), PRISM_SILVER, 8, 5, faceted=True)
        s.orb((side * 0.148, -0.024, 0.922), (0.008, 0.010, 0.012), PRISM_CORE_GLOW, 6, 4, faceted=True)

    # 6. Dorsal Faceted Crystal Spine & Upper-Back Carapace (visible above mantle collar!)
    for idx_b, (zb, rx_b, ry_b, tile_b) in enumerate((
        (1.345, 0.156, 0.124, CRYSTAL_ICE),
        (1.258, 0.148, 0.122, CRYSTAL_AMETHYST),
        (1.168, 0.138, 0.115, CRYSTAL_DEEP_SAPPHIRE),
        (1.078, 0.128, 0.108, CRYSTAL_AMETHYST),
    )):
        _crystal_plate(
            s,
            [
                (-rx_b * 0.65, ry_b * 0.78, zb + 0.014),
                (0.0, ry_b + 0.012, zb - 0.016),
                (rx_b * 0.65, ry_b * 0.78, zb + 0.014),
            ],
            half_w_fn=lambda t: 0.036 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.016 * (0.70 + 0.35 * sin(pi * t)),
            out_dir=(0.0, 1.0, 0.0),
            tile=tile_b,
            steps=7, ridge_amp=0.50,
        )
        # Subtle glowing dorsal crystal spine prism node (recessed cleanly clear of Cape!)
        if idx_b < 3:
            s.orb((0.0, ry_b + 0.006, zb - 0.010), (0.010, 0.008, 0.016), PRISM_CORE_GLOW, 6, 4, faceted=True)

    # 7. Faceted Crystal Shoulder Mantle Clasps & Silver-Prism Collar Trim (anchoring Cape cleanly!)
    for side in (-1, 1):
        # Sweeping silver-prism collar arc curving behind neck from clavicle clasps to Cape top
        s.line([
            (side * 0.132, -0.072, 1.404),
            (side * 0.152,  0.018, 1.416),
            (side * 0.134,  0.108, 1.408),
            (side * 0.042,  0.138, 1.412),
        ], 0.0085, PRISM_SILVER, 0.0065, n=6)
        # Faceted diamond crystal shoulder clasp brooch (amethyst + silver bezel + cyan core)
        clasp_p = (side * 0.138, -0.064, 1.402)
        s.orb(clasp_p, (0.024, 0.016, 0.028), PRISM_SILVER, 6, 4, faceted=True)
        s.orb((clasp_p[0] + side * 0.002, clasp_p[1] - 0.011, clasp_p[2]),
              (0.015, 0.012, 0.020), CRYSTAL_SPIRES, 6, 4, faceted=True)
        s.orb((clasp_p[0] + side * 0.003, clasp_p[1] - 0.018, clasp_p[2]),
              (0.007, 0.006, 0.010), PRISM_CORE_GLOW, 6, 4, faceted=True)


def build_cape(s):
    """Flowing double-sided deep-indigo/violet astral mantle (Cape, pivot (0, 0.13, 1.38))
    edged with luminous lavender-silver geometric prism embroidery and faceted prism corner tips.

    Clears dorsal crystal carapace & arms cleanly (y >= 0.152 at shoulders, flaring to y=0.265
    at mid-calf hem) so the pale luminous crystal silhouette pops dramatically against the deep
    cosmic-indigo backdrop from Front view while showcasing rich star-woven embroidery in Back & Profile!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 38, 38
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulder clasps, 1 at flowing astral hem
        # Width sweeps smoothly from behind shoulder clasps (0.158) out to graceful framing mantle (0.375)
        half_w = 0.158 + 0.218 * (drop ** 0.84)
        # Natural S-curve drapery in Profile: hugs smoothly over upper shoulders (y=0.118 at drop=0),
        # sweeps gracefully over dorsal crystal carapace (y=0.172 at drop=0.22), then flows softly down to hem!
        shoulder_roll = 0.056 * (1.0 - exp(-((drop / 0.14) ** 1.4)))
        s_wave = 0.018 * sin(pi * drop * 1.4) + 0.086 * (drop ** 1.35)
        y_center = 0.118 + shoulder_roll + s_wave
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            # Four silky cascading vertical drapery pleats
            pleat_env = (drop ** 1.05) * (0.62 + 0.38 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(4.0 * pi * su + 0.30 * drop)
                + 0.009 * cos(8.0 * pi * su - 0.45 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(4.0 * pi * su) * pleat_env

            # Signature prismatic swallowtail / faceted chevron astral hem:
            # Points gracefully down at center-back & outer corners with crisp geometric rhythm!
            hem_chevron = -0.068 * exp(-((su / 0.28) ** 2)) + 0.054 * sin(pi * abs(su)) ** 1.4
            z_hem = 0.325 + hem_chevron + 0.008 * cos(6.0 * pi * su)
            z_top = 1.418 - 0.018 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            # Hugs forward cleanly around the crystal shoulder clasps at the very top (v -> 1)
            wrap_y = -0.064 * (su * su) * (0.28 + 0.72 * (v ** 1.4))
            x = half_w * su + pleat_x
            y = y_center + wrap_y + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0066, z + 0.002 * drop))
        # Reverse row order so outward normals point toward +Y (back) on outer astral mantle!
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=ASTRAL_MANTLE,
        inner_tile=MANTLE_LINING,
        edge_tile=PRISM_SILVER,
        edge_radius=0.0036,
    )

    # Wide woven geometric prism-embroidery hem border strip layered cleanly along the lower mantle!
    band_rows = []
    for k_row in range(0, 6):
        band_rows.append([(p[0], p[1] + 0.0028, p[2]) for p in outer_rows[k_row]])
    s.rings(band_rows, PRISM_EMBROIDERY, True, False)

    # Luminous lavender-silver hem piping & vertical edge trim borders
    s.line(outer_rows[0], 0.0042, PRISM_SILVER, n=6)
    s.line([(p[0], p[1] + 0.0030, p[2]) for p in outer_rows[5]], 0.0028, PRISM_SILVER, n=6)
    s.line([r[0] for r in outer_rows], 0.0038, PRISM_SILVER, n=6)
    s.line([r[-1] for r in outer_rows], 0.0038, PRISM_SILVER, n=6)

    # Faceted silver-cyan prism diamond weight charms at the center-back point & two outer hem corners
    for idx_u in (0, n_u // 2, n_u - 1):
        hp = outer_rows[0][idx_u]
        s.orb((hp[0], hp[1] + 0.003, hp[2] - 0.006), (0.011, 0.006, 0.018), PRISM_SILVER, 6, 4, faceted=True)
        s.orb((hp[0], hp[1] + 0.007, hp[2] - 0.006), (0.0055, 0.004, 0.009), PRISM_CORE_GLOW, 6, 4, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Flowing split outer-hip & rear-side astral waist drapes (Flap0/Flap1, pivots (±0.095, 0, 0.913)).

    Parented directly to each thigh joint in cantina_walker.gd so each waist drape swings WITH
    its own striding thigh! Carefully positioned along the OUTER-FRONT -> OUTER-SIDE -> REAR-SIDE
    arc of each hip (leaving the iconic faceted crystal front pelvis, thighs & diamond knees
    100% visible in Front view!), with generous radial clearance (+28mm outside crystal thigh
    plates) and custom outward-flaring cloth_keys() for ZERO clipping across Stride, Step,
    Bump, Reply & Recovery!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Wrap angle around each thigh's vertical axis (CCW around +Z guarantees outward normals!):
        # For left leg (side=+1, +X): outer-front is ang=-0.88 rad, outer-side is 0.0, rear-outer is +1.28 rad
        # For right leg (side=-1, -X): rear-outer is pi-1.28, outer-side is pi, outer-front is pi+0.88
        ang_start = -0.82 if side > 0 else (pi - 1.24)
        ang_end = 1.24 if side > 0 else (pi + 0.82)

        n_v, n_u = 24, 18
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v  # 0 at hip waist clasp (z=0.915), 1 at tapered lower waist-drape hem
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                # Normalized 0 at front slit edge -> 1 at rear edge for graceful asymmetric swallowtail cut!
                u_front = u if side > 0 else (1.0 - u)

                # Generous radial clearance around thigh armor (thigh rx/ry <= 0.090; drape starts at 0.118 & flares to 0.165!)
                pleat_env = (drop ** 0.92) * (0.45 + 0.55 * sin(pi * u))
                pleat_r = (0.0085 * cos(3.0 * pi * u + 0.35 * drop) + 0.004 * sin(6.0 * pi * u)) * pleat_env

                rx = 0.116 + 0.052 * (drop ** 0.88) + pleat_r
                ry = 0.114 + 0.048 * (drop ** 0.88) + pleat_r
                # Slight outward lateral shift away from inner thigh so knees never touch cloth
                cx = x_hip + side * (0.012 + 0.022 * drop)
                cy = 0.010 * drop

                # Sweeping diagonal hem: higher at outer-front (z=0.56, showing off crystal thigh & knee!)
                # and dipping gracefully down along the outer-side/rear thigh (z=0.41)!
                z_hem = 0.565 - 0.155 * (u_front ** 0.92) + 0.018 * sin(2.0 * pi * u)
                z_top = 0.918 - 0.014 * u_front
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0058) * ca, cy + (ry - 0.0058) * sa, z + 0.002 * drop))
            # CCW angular order (ang_start -> ang_end) with v bottom-to-top guarantees RADIAL OUTWARD normals!
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=ASTRAL_MANTLE,
            inner_tile=MANTLE_LINING,
            edge_tile=PRISM_SILVER,
            edge_radius=0.0028,
        )
        # Embroidered geometric silver-prism border strip along the lower hem of each waist drape!
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (
                    p[0] + (p[0] - x_hip) * 0.018,
                    p[1] + p[1] * 0.018,
                    p[2],
                )
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, PRISM_EMBROIDERY, True, False)

        # Crisp silver-prism border trim along front slit edge, rear edge & lower hem
        s.line([r[0] for r in outer_rows], 0.0028, PRISM_SILVER, n=6)
        s.line([r[-1] for r in outer_rows], 0.0028, PRISM_SILVER, n=6)
        s.line(outer_rows[0], 0.0030, PRISM_SILVER, n=6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Living crystalline legs & ARTICULATED FACETED CRYSTAL FEET (ZERO human boots!):
    - Dark crystalline mineral under-core with glowing fracture veins
    - Sculpted overlapping faceted glacial-ice & amethyst thigh plates + outer hip crystal blade-spurs
    - Prominent faceted diamond kneecaps + sleek faceted crystal greaves with calf crystal spurs &
      glowing cyan ankle prism gems (EXACT 12.jpg!)
    - Foot0/1: sculpted faceted crystalline instep, heel spur & 3 distinct articulated faceted
      crystal toe-digits fanning solidly across the floor at Z=0.002!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # Dark midnight-indigo crystalline mineral thigh under-core (heroic inner-thigh shadow contrast!)
        s.form([
            (0.474, 0.050, 0.054),
            (0.568, 0.062, 0.066),
            (0.700, 0.074, 0.078),
            (0.840, 0.079, 0.081),
            (0.918, 0.066, 0.068),
        ], MINERAL_CORE, 14, smooth=False, x=x)

        # Bold Front-Outer Faceted Glacial-Ice Thigh Crystal Plate (EXACT sweeping armor of 12.jpg!)
        _crystal_plate(
            s,
            [
                (x + side * 0.008, -0.058, 0.525),
                (x + side * 0.036, -0.072, 0.705),
                (x + side * 0.052, -0.044, 0.885),
            ],
            half_w_fn=lambda t: 0.056 * (0.68 + 0.42 * sin(pi * (t ** 0.78))),
            thick_fn=lambda t: 0.026 * (0.76 + 0.30 * sin(pi * t)),
            out_dir=(side * 0.46, -0.88, 0.06),
            tile=CRYSTAL_ICE,
            steps=10, ridge_amp=0.56,
        )
        # Secondary Layered Amethyst Lateral-Rear Thigh Crystal Plate
        _crystal_plate(
            s,
            [
                (x + side * 0.042,  0.018, 0.538),
                (x + side * 0.068,  0.022, 0.715),
                (x + side * 0.058,  0.032, 0.875),
            ],
            half_w_fn=lambda t: 0.046 * (0.68 + 0.38 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (0.75 + 0.30 * sin(pi * t)),
            out_dir=(side * 0.86, 0.48, 0.05),
            tile=CRYSTAL_AMETHYST,
            steps=9, ridge_amp=0.50,
        )
        # Inner-front faceted sapphire crystal thigh plate
        _crystal_plate(
            s,
            [
                (x - side * 0.024, -0.048, 0.545),
                (x - side * 0.030, -0.060, 0.690),
                (x - side * 0.020, -0.056, 0.828),
            ],
            half_w_fn=lambda t: 0.030 * (0.65 + 0.38 * sin(pi * t)),
            thick_fn=lambda t: 0.015 * (0.75 + 0.25 * sin(pi * t)),
            out_dir=(-side * 0.35, -0.92, 0.0),
            tile=CRYSTAL_DEEP_SAPPHIRE,
            steps=7, ridge_amp=0.42,
        )
        # Signature Upward-Pointing Crystal Blade-Spur erupting from outer upper thigh (EXACT 12.jpg!)
        _crystal_shard(
            s,
            (x + side * 0.064, -0.024, 0.788),
            (x + side * 0.114, -0.016, 0.935),
            r_base=0.024, tile=CRYSTAL_SPIRES, sides=6, flat=0.68, bulge_t=0.30, bulge_scale=1.18,
        )

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Dark crystalline mineral knee socket & sleek tapered lower-leg core
        s.orb((x, 0.0, 0.485), (0.052, 0.058, 0.056), MINERAL_CORE, 12, 8, faceted=True)
        s.form([
            (0.066, 0.034, 0.038, 0.002),
            (0.145, 0.040, 0.045, 0.010),
            (0.265, 0.048, 0.056, 0.012),
            (0.375, 0.055, 0.062, 0.006),
            (0.465, 0.050, 0.056, 0.000),
        ], MINERAL_CORE, 14, smooth=False, x=x)

        # Prominent Faceted Diamond-Cut Glacial-Ice Kneecap Crystal (EXACT 12.jpg!)
        diamond_k = [
            (0.0, 1.00), (-0.78, 0.28), (-0.60, -0.68),
            (0.0, -1.00), (0.60, -0.68), (0.78, 0.28),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.048), (1.06, -0.068), (0.76, -0.084), (0.28, -0.094)):
            kp_rows.append([
                (x + 0.045 * rad_s * ux, y_off + 0.012 * (ux * ux), 0.486 + 0.064 * rad_s * uz)
                for ux, uz in diamond_k
            ])
        s.rings(kp_rows, CRYSTAL_ICE, False, True)
        # Amethyst knee-collar bezel behind the diamond kneecap
        s.orb((x, -0.046, 0.486), (0.048, 0.022, 0.062), CRYSTAL_AMETHYST, 8, 6, faceted=True)

        # Sleek Athletically Tapered Faceted Crystal Greave Plates (wide sculpted calf -> narrow tapered ankle!)
        _crystal_plate(
            s,
            [
                (x, -0.036, 0.090),
                (x + side * 0.008, -0.056, 0.275),
                (x, -0.056, 0.425),
            ],
            half_w_fn=lambda t: 0.025 + 0.034 * (sin(pi * min(1.0, t * 0.78)) ** 0.72),
            thick_fn=lambda t: 0.015 + 0.013 * sin(pi * min(1.0, t * 0.85)),
            out_dir=(side * 0.14, -0.98, 0.0),
            tile=CRYSTAL_ICE,
            steps=10, ridge_amp=0.64,
        )
        # Outer-calf faceted amethyst crystal plate (sculpted gastrocnemius calf flare tapering sharply to ankle!)
        _crystal_plate(
            s,
            [
                (x + side * 0.024,  0.006, 0.102),
                (x + side * 0.050,  0.028, 0.285),
                (x + side * 0.044,  0.024, 0.418),
            ],
            half_w_fn=lambda t: 0.022 + 0.032 * (sin(pi * min(1.0, t * 0.82)) ** 0.75),
            thick_fn=lambda t: 0.014 + 0.012 * sin(pi * t),
            out_dir=(side * 0.82, 0.56, 0.0),
            tile=CRYSTAL_AMETHYST,
            steps=9, ridge_amp=0.50,
        )
        # Inner-calf faceted sapphire crystal plate (sleek taper into ankle!)
        _crystal_plate(
            s,
            [
                (x - side * 0.022,  0.006, 0.106),
                (x - side * 0.040,  0.026, 0.282),
                (x - side * 0.036,  0.022, 0.410),
            ],
            half_w_fn=lambda t: 0.020 + 0.024 * (sin(pi * min(1.0, t * 0.82)) ** 0.75),
            thick_fn=lambda t: 0.013 + 0.007 * sin(pi * t),
            out_dir=(-side * 0.80, 0.58, 0.0),
            tile=CRYSTAL_DEEP_SAPPHIRE,
            steps=8, ridge_amp=0.42,
        )

        # Dramatic Outward-Sweeping Faceted Calf Crystal Spurs (EXACT 12.jpg lower leg silhouette!)
        _crystal_shard(
            s,
            (x + side * 0.046, 0.020, 0.215),
            (x + side * 0.098, 0.046, 0.305),
            r_base=0.018, tile=CRYSTAL_SPIRES, sides=6, flat=0.68,
        )
        _crystal_shard(
            s,
            (x + side * 0.042, 0.026, 0.315),
            (x + side * 0.088, 0.056, 0.398),
            r_base=0.015, tile=CRYSTAL_AMETHYST, sides=5, flat=0.70,
        )

        # Glowing Ice-Cyan Diamond Malleolus Ankle Crystal Gem (SIGNATURE detail in SourceCrops/12.jpg!)
        s.orb((x + side * 0.036, -0.016, 0.102), (0.012, 0.014, 0.018), PRISM_SILVER, 6, 4, faceted=True)
        s.orb((x + side * 0.043, -0.018, 0.102), (0.008, 0.010, 0.014), PRISM_CORE_GLOW, 6, 4, faceted=True)

        # Subtle floating prismatic crystal micro-shard hovering tightly near outer lower calf (12.jpg!)
        _diamond_shard(
            s,
            center=(x + side * 0.118, 0.012, 0.265),
            axis=(side * 0.22, 0.10, 0.96),
            half_len=0.026, radius=0.0095, tile=CRYSTAL_SPIRES, sides=5,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # ARTICULATED FACETED CRYSTALLINE 3-TOE FEET — ZERO HUMAN BOOTS!! (EXACT SourceCrops/12.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))

        # Dark crystalline mineral ankle-flex core & grounded plantar sole cushion (z = 0.002..0.016)
        s.orb((x, -0.004, 0.076), (0.036, 0.042, 0.036), MINERAL_CORE, 10, 6, faceted=True)
        s.orb((x, -0.032, 0.012), (0.044, 0.068, 0.010), MINERAL_CORE, 10, 6, faceted=True)

        # Faceted Glacial-Ice & Amethyst Tarsal Instep Bridge merging seamlessly from crystal greave!
        _crystal_plate(
            s,
            [
                (x, -0.010, 0.084),
                (x, -0.048, 0.056),
                (x, -0.084, 0.034),
            ],
            half_w_fn=lambda t: 0.042 * (0.84 + 0.26 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (1.0 - 0.28 * t),
            out_dir=(0.0, -0.45, 0.89),
            tile=CRYSTAL_ICE,
            steps=7, ridge_amp=0.55,
        )
        # Bilateral faceted sapphire ankle-flank crystal plates
        for fs in (-1, 1):
            _crystal_plate(
                s,
                [
                    (x + fs * 0.034,  0.004, 0.078),
                    (x + fs * 0.042, -0.028, 0.042),
                    (x + fs * 0.042, -0.068, 0.020),
                ],
                half_w_fn=lambda t: 0.018 * (0.78 + 0.28 * sin(pi * t)),
                thick_fn=lambda t: 0.012,
                out_dir=(fs * 0.90, -0.25, 0.36),
                tile=CRYSTAL_AMETHYST,
                steps=6, ridge_amp=0.45,
            )

        # Sculpted Faceted Crystalline Heel Geode Spur (grounded cleanly at z = 0.004!)
        _faceted_prism_segment(
            s, (x, 0.006, 0.052), (x, 0.062, 0.016),
            r_a=0.034, r_b=0.024, tile=CRYSTAL_AMETHYST, sides=6, flat_y=0.72,
        )
        _crystal_shard(
            s, (x, 0.044, 0.026), (x, 0.078, 0.006),
            r_base=0.020, tile=CRYSTAL_DEEP_SAPPHIRE, sides=6, flat=0.70,
        )

        # THREE DISTINCT ARTICULATED MULTI-FACETED CRYSTAL TOE DIGITS fanning solidly at Z=0.002!
        # (Medial inner toe stays clear of centerline x=0; central toe longest; lateral toe fans cleanly!)
        toe_specs = [
            # (yaw_from_front, base_x_off, length, r_base, tile_prox, tile_tip)
            (-side * 0.24, -side * 0.024, 0.104, 0.0175, CRYSTAL_DIGITS, CRYSTAL_SPIRES),  # Inner medial toe
            ( side * 0.02,  0.000,        0.122, 0.0190, CRYSTAL_ICE,    CRYSTAL_SPIRES),  # Central primary toe
            ( side * 0.28,  side * 0.026, 0.106, 0.0175, CRYSTAL_DIGITS, CRYSTAL_AMETHYST),# Outer lateral toe
        ]
        for yaw, bx, t_len, tr, t_prox, t_tip in toe_specs:
            dx_d, dy_d = sin(yaw), -cos(yaw)
            p0 = (x + bx, -0.062, 0.034)
            p1 = (x + bx + dx_d * (t_len * 0.46), -0.062 + dy_d * (t_len * 0.46), 0.023)
            p2 = (x + bx + dx_d * (t_len * 0.84), -0.062 + dy_d * (t_len * 0.84), 0.013)
            p3 = (x + bx + dx_d * (t_len * 1.12), -0.062 + dy_d * (t_len * 1.12), 0.003)

            # Proximal faceted crystal toe phalanx
            _faceted_prism_segment(s, p0, p1, tr, tr * 0.84, tile=t_prox, sides=6, flat_y=0.78)
            # Dark mineral inter-phalangeal toe joint groove + faceted crystal knuckle ridge
            s.orb(p1, (tr * 0.76, tr * 0.76, tr * 0.72), MINERAL_CORE, 8, 5, faceted=True)
            s.orb((p1[0], p1[1], p1[2] + tr * 0.36), (tr * 0.68, tr * 0.68, tr * 0.48), CRYSTAL_ICE, 6, 4, faceted=True)
            # Distal faceted crystal toe phalanx
            _faceted_prism_segment(s, p1, p2, tr * 0.82, tr * 0.64, tile=CRYSTAL_DIGITS, sides=6, flat_y=0.76)
            # Grounded plantar crystal pad under mid-toe (z = 0.002..0.014)
            s.orb((p2[0], p2[1], 0.008), (tr * 0.72, tr * 0.88, 0.006), MINERAL_CORE, 8, 4, faceted=True)
            # Sharp faceted crystal toe-claw apex planted right at z = 0.002!
            _crystal_shard(
                s, p2, p3, r_base=tr * 0.62, tile=t_tip, sides=6, flat=0.72, bulge_t=0.22, bulge_scale=1.08,
            )


def build_arms(s):
    """Living crystalline arms, dramatic erupting crystal shoulder spires, crystal blade-spur
    gauntlets & ARTICULATED MULTI-FACETED CRYSTAL HANDS (ZERO dark leather gloves!)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Dark midnight-indigo crystalline mineral under-arm core
        s.form([
            (1.048, 0.036, 0.038),
            (1.135, 0.042, 0.044),
            (1.245, 0.050, 0.052),
            (1.345, 0.056, 0.058),
            (1.390, 0.040, 0.042),
        ], MINERAL_CORE, 12, smooth=False, x=x)

        # Layered Faceted Glacial-Ice & Amethyst Deltoid Shoulder Pauldron Plates (EXACT 12.jpg!)
        _crystal_plate(
            s,
            [
                (x + side * 0.058, -0.020, 1.268),
                (x + side * 0.068, -0.006, 1.352),
                (x + side * 0.004,  0.004, 1.420),
            ],
            half_w_fn=lambda t: 0.066 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.028 * (0.76 + 0.32 * sin(pi * t)),
            out_dir=(side * 0.78, -0.22, 0.58),
            tile=CRYSTAL_ICE,
            steps=8, ridge_amp=0.58,
        )
        # Secondary faceted amethyst shoulder sub-plate flaring below deltoid
        _crystal_plate(
            s,
            [
                (x + side * 0.054,  0.032, 1.248),
                (x + side * 0.072,  0.034, 1.326),
                (x + side * 0.030,  0.042, 1.396),
            ],
            half_w_fn=lambda t: 0.048 * (0.70 + 0.35 * sin(pi * t)),
            thick_fn=lambda t: 0.022,
            out_dir=(side * 0.75, 0.62, 0.22),
            tile=CRYSTAL_AMETHYST,
            steps=7, ridge_amp=0.48,
        )

        # SIGNATURE DRAMATIC ERUPTING CRYSTAL SHOULDER SPIRES (EXACT SourceCrops/12.jpg!)
        # 1. Primary towering crystal spire erupting diagonally upward & outward from clavicle/shoulder!
        _crystal_shard(
            s,
            (x - side * 0.014, 0.008, 1.396),
            (x + side * 0.106, 0.038, 1.612),
            r_base=0.036, tile=CRYSTAL_SPIRES, sides=6, flat=0.72, bulge_t=0.26, bulge_scale=1.20,
        )
        # 2. Secondary forward-outer glacial-ice crystal spire flanking the main spire!
        _crystal_shard(
            s,
            (x + side * 0.038, -0.020, 1.368),
            (x + side * 0.148, -0.012, 1.505),
            r_base=0.025, tile=CRYSTAL_ICE, sides=6, flat=0.70, bulge_t=0.28, bulge_scale=1.18,
        )
        # 3. Rear-sweeping amethyst crystal spire for majestic Profile & Back silhouette!
        _crystal_shard(
            s,
            (x + side * 0.022, 0.040, 1.376),
            (x + side * 0.118, 0.116, 1.525),
            r_base=0.024, tile=CRYSTAL_AMETHYST, sides=5, flat=0.72, bulge_t=0.28, bulge_scale=1.16,
        )

        # Sculpted Faceted Crystal Bicep & Tricep Armor Plates (leaving inner-arm mineral core visible!)
        _crystal_plate(
            s,
            [
                (x + side * 0.028, -0.030, 1.095),
                (x + side * 0.042, -0.034, 1.185),
                (x + side * 0.042, -0.022, 1.272),
            ],
            half_w_fn=lambda t: 0.036 * (0.76 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(side * 0.62, -0.78, 0.0),
            tile=CRYSTAL_AMETHYST,
            steps=7, ridge_amp=0.50,
        )
        _crystal_plate(
            s,
            [
                (x + side * 0.030,  0.030, 1.102),
                (x + side * 0.044,  0.036, 1.190),
                (x + side * 0.042,  0.030, 1.275),
            ],
            half_w_fn=lambda t: 0.034 * (0.75 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(side * 0.64, 0.76, 0.0),
            tile=CRYSTAL_ICE,
            steps=7, ridge_amp=0.48,
        )

        # Tiny hovering diamond crystal micro-shard orbiting outside upper shoulder (12.jpg!)
        _diamond_shard(
            s,
            center=(x + side * 0.172, -0.008, 1.448),
            axis=(side * 0.60, 0.12, 0.79),
            half_len=0.024, radius=0.0090, tile=CRYSTAL_SPIRES, sides=5,
        )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Dark mineral elbow articulation core + faceted crystal elbow crystal guard
        s.orb((x, 0.0, 1.058), (0.042, 0.044, 0.044), MINERAL_CORE, 10, 6, faceted=True)
        _crystal_shard(
            s,
            (x + side * 0.016, 0.026, 1.045),
            (x + side * 0.056, 0.068, 1.105),
            r_base=0.020, tile=CRYSTAL_AMETHYST, sides=5, flat=0.72,
        )
        s.form([
            (0.794, 0.030, 0.032),
            (0.875, 0.038, 0.040),
            (0.985, 0.045, 0.047),
            (1.052, 0.040, 0.042),
        ], MINERAL_CORE, 12, smooth=False, x=x)

        # Sweeping Angular Faceted Glacial-Ice Forearm Crystal Gauntlet (EXACT 12.jpg!)
        _crystal_plate(
            s,
            [
                (x + side * 0.026, -0.018, 0.806),
                (x + side * 0.046, -0.020, 0.928),
                (x + side * 0.054, -0.006, 1.048),
            ],
            half_w_fn=lambda t: 0.034 + 0.022 * (t ** 0.75),
            thick_fn=lambda t: 0.019 + 0.007 * sin(pi * t),
            out_dir=(side * 0.88, -0.46, 0.05),
            tile=CRYSTAL_ICE,
            steps=9, ridge_amp=0.60,
        )
        # Rear-outer amethyst gauntlet plate wrapping toward wrist
        _crystal_plate(
            s,
            [
                (x + side * 0.024,  0.022, 0.810),
                (x + side * 0.040,  0.034, 0.930),
                (x + side * 0.040,  0.036, 1.035),
            ],
            half_w_fn=lambda t: 0.030 + 0.016 * t,
            thick_fn=lambda t: 0.016,
            out_dir=(side * 0.68, 0.72, 0.0),
            tile=CRYSTAL_AMETHYST,
            steps=8, ridge_amp=0.48,
        )
        # Inner-forearm faceted deep-sapphire crystal plate
        _crystal_plate(
            s,
            [
                (x - side * 0.024, -0.010, 0.816),
                (x - side * 0.034, -0.012, 0.926),
                (x - side * 0.036, -0.004, 1.018),
            ],
            half_w_fn=lambda t: 0.026 + 0.010 * t,
            thick_fn=lambda t: 0.014,
            out_dir=(-side * 0.90, -0.40, 0.0),
            tile=CRYSTAL_DEEP_SAPPHIRE,
            steps=7, ridge_amp=0.42,
        )

        # SIGNATURE 3 OUTWARD-JUTTING CRYSTAL BLADE-SPURS ALONG OUTER FOREARM GAUNTLET (EXACT 12.jpg!)
        for j, (zf, l_out, l_up, rb, t_sp) in enumerate((
            (0.862, 0.056, 0.048, 0.014, CRYSTAL_SPIRES),
            (0.936, 0.072, 0.072, 0.018, CRYSTAL_ICE),
            (1.006, 0.068, 0.088, 0.020, CRYSTAL_SPIRES),
        )):
            _crystal_shard(
                s,
                (x + side * 0.046, 0.004, zf),
                (x + side * (0.046 + l_out), 0.016, zf + l_up),
                r_base=rb, tile=t_sp, sides=5, flat=0.66, bulge_t=0.25, bulge_scale=1.18,
            )

        # Glowing cyan wrist prism node on outer forearm cuff
        s.orb((x + side * 0.034, -0.018, 0.832), (0.008, 0.008, 0.013), PRISM_CORE_GLOW, 6, 4, faceted=True)

        # Tiny hovering crystal micro-shard beside outer forearm (12.jpg!)
        _diamond_shard(
            s,
            center=(x + side * 0.132, 0.002, 0.955),
            axis=(side * 0.45, 0.08, 0.88),
            half_len=0.022, radius=0.0082, tile=CRYSTAL_SPIRES, sides=5,
        )

        # --- PALM & ARTICULATED CRYSTAL DIGITS (pivots (±0.232, 0, 0.798) & (±0.232, 0, 0.722)) ---
        # 100% FACETED LIVING CRYSTAL HANDS — ZERO DARK LEATHER GLOVES!!
        s.group("Palm" + str(k), (x, 0.0, 0.798))

        # Faceted crystalline wrist cuff & dark mineral wrist joint ring
        s.orb((x, 0.0, 0.796), (0.030, 0.024, 0.016), MINERAL_CORE, 10, 6, faceted=True)
        # Sculpted faceted glacial-ice/amethyst metacarpal crystal palm core!
        s.form([
            (0.718, 0.042, 0.018, -0.004),
            (0.742, 0.048, 0.022, -0.003),
            (0.772, 0.043, 0.023, -0.001),
            (0.796, 0.033, 0.022,  0.000),
        ], CRYSTAL_DIGITS, 10, smooth=False, x=x)

        # Crisp Dorsal Glacial-Ice Faceted Crystal Hand-Shield Plate on back of hand!
        _crystal_plate(
            s,
            [
                (x + side * 0.004, 0.014, 0.794),
                (x + side * 0.006, 0.021, 0.758),
                (x + side * 0.004, 0.018, 0.724),
            ],
            half_w_fn=lambda t: 0.036 * (0.76 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.011,
            out_dir=(side * 0.25, 0.96, 0.0),
            tile=CRYSTAL_ICE,
            steps=6, ridge_amp=0.55,
        )
        # Inner-palm faceted sapphire crystal grip plate
        s.orb((x, -0.012, 0.752), (0.034, 0.011, 0.030), CRYSTAL_AMETHYST, 8, 5, faceted=True)

        # Four Crisp Faceted Diamond Crystal Knuckle Bosses along the metacarpal ridge!
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.022
            s.orb((x + dx_k, 0.012, 0.724), (0.010, 0.010, 0.011), CRYSTAL_SPIRES, 6, 4, faceted=True)

        # ARTICULATED FACETED CRYSTALLINE OPPOSABLE THUMB (2 faceted crystal phalanges + crystal tip!)
        t0 = (x - side * 0.026, -0.006, 0.770)
        t1 = (x - side * 0.048, -0.020, 0.742)
        t2 = (x - side * 0.056, -0.038, 0.712)
        t3 = (x - side * 0.046, -0.054, 0.684)
        _faceted_prism_segment(s, t0, t1, 0.0135, 0.0115, tile=CRYSTAL_DIGITS, sides=6)
        s.orb(t1, (0.0105, 0.0105, 0.0105), MINERAL_CORE, 8, 5, faceted=True)
        s.orb((t1[0] - side * 0.003, t1[1] + 0.006, t1[2]), (0.009, 0.008, 0.009), CRYSTAL_ICE, 6, 4, faceted=True)
        _faceted_prism_segment(s, t1, t2, 0.0112, 0.0088, tile=CRYSTAL_ICE, sides=6)
        s.orb(t2, (0.0084, 0.0084, 0.0084), MINERAL_CORE, 6, 4, faceted=True)
        _crystal_shard(s, t2, t3, r_base=0.0086, tile=CRYSTAL_SPIRES, sides=5, flat=0.80, bulge_t=0.22, bulge_scale=1.08)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Slender Articulated 3-Phalanx Multi-Faceted Crystal Fingers (curled cleanly by cantina_walker.gd!)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            # (index_pos, len_scale, r_scale, splay_x)
            (-1.5, 0.96, 0.98, -0.005),  # Index finger
            (-0.5, 1.08, 1.02, -0.001),  # Middle finger (longest)
            ( 0.5, 1.00, 0.96,  0.003),  # Ring finger
            ( 1.5, 0.84, 0.88,  0.008),  # Pinky finger
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.022
            sx_o = side * spx
            r0 = 0.0102 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.009, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.026, 0.724 - 0.074 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.046, 0.724 - 0.102 * l_sc)

            # Proximal faceted crystal phalanx
            _faceted_prism_segment(s, f0, f1, r0, r0 * 0.86, tile=CRYSTAL_DIGITS, sides=6)
            # Dark mineral PIP joint + bright glacial crystal knuckle facet
            s.orb(f1, (r0 * 0.82, r0 * 0.82, r0 * 0.82), MINERAL_CORE, 6, 4, faceted=True)
            s.orb((f1[0], f1[1] + 0.005, f1[2]), (r0 * 0.76, r0 * 0.64, r0 * 0.76), CRYSTAL_ICE, 6, 4, faceted=True)
            # Middle faceted crystal phalanx
            _faceted_prism_segment(s, f1, f2, r0 * 0.84, r0 * 0.70, tile=CRYSTAL_ICE, sides=6)
            # Dark mineral DIP joint
            s.orb(f2, (r0 * 0.68, r0 * 0.68, r0 * 0.68), MINERAL_CORE, 6, 4, faceted=True)
            # Sharp tapered faceted crystal distal fingertip prism!
            _crystal_shard(
                s, f2, f3, r_base=r0 * 0.70, tile=CRYSTAL_SPIRES, sides=5, flat=0.80,
                bulge_t=0.22, bulge_scale=1.08,
            )


def build_head(s):
    """Integrated Living Crystal Helm / Head faithfully matching SourceCrops/12.jpg:
    - ZERO bolted-on metal helmet, ZERO cartoon eyebrows/nose/googly eyes!
    - Sleek multi-faceted glacial-quartz humanoid mask-skull with crisp central diamond brow-nasal keel
    - Dramatic sweeping prismatic crystal crown spires growing organically out of the brow, crown,
      temples & occiput (prominent tall central spire + layered flanking brow spires + swept crystal ear-fins!)
    - Deep dark-mineral orbital recesses cradling luminous angled ice-cyan prism eyes (Gaze at Z=1.665!)
    - Seamlessly integrated faceted crystalline lower jaw/chin articulation (Lips at Z=1.592!)
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for Gaze tracking!)

    # 1. Heroic Sculpted Crystalline Neck (dark mineral core wrapped tightly by glacial-ice & amethyst muscle plates!)
    s.form([
        (1.425, 0.076, 0.078,  0.008),
        (1.485, 0.064, 0.066,  0.000),
        (1.545, 0.058, 0.060, -0.008),
        (1.588, 0.056, 0.058, -0.012),
    ], MINERAL_CORE, 20, smooth=True)
    # Central faceted glacial-ice throat-shield plate bridging collarbone up to chin
    _crystal_plate(
        s,
        [
            (0.0, -0.064, 1.436),
            (0.0, -0.060, 1.500),
            (0.0, -0.058, 1.556),
        ],
        half_w_fn=lambda t: 0.024 * (1.0 - 0.18 * t),
        thick_fn=lambda t: 0.011,
        out_dir=(0.0, -1.0, 0.0),
        tile=CRYSTAL_DEEP_SAPPHIRE,
        steps=6, ridge_amp=0.45,
    )
    for side in (-1, 1):
        # Broad sweeping glacial-ice sternocleidomastoid crystal tendon plates framing the neck heroically!
        _crystal_plate(
            s,
            [
                (side * 0.036, -0.060, 1.428),
                (side * 0.058, -0.026, 1.498),
                (side * 0.058,  0.014, 1.568),
            ],
            half_w_fn=lambda t: 0.028 * (0.78 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.015,
            out_dir=(side * 0.72, -0.68, 0.0),
            tile=CRYSTAL_ICE,
            steps=7, ridge_amp=0.50,
        )
        # Rear-side amethyst nuchal crystal muscle column supporting the occiput
        _crystal_plate(
            s,
            [
                (side * 0.048, 0.048, 1.440),
                (side * 0.046, 0.050, 1.512),
                (side * 0.040, 0.046, 1.576),
            ],
            half_w_fn=lambda t: 0.026 * (0.80 + 0.25 * sin(pi * t)),
            thick_fn=lambda t: 0.014,
            out_dir=(side * 0.62, 0.78, 0.0),
            tile=CRYSTAL_AMETHYST,
            steps=6, ridge_amp=0.45,
        )
        # Fine glowing cyan fracture vein peeking cleanly between throat & sternocleidomastoid plates
        s.line([
            (side * 0.026, -0.064, 1.444),
            (side * 0.032, -0.058, 1.504),
            (side * 0.028, -0.058, 1.556),
        ], 0.0022, PRISM_CORE_GLOW, 0.0014, n=5)

    # 2. Integrated Sculpted Glacial-Quartz Crystal Mask-Skull (EXACT sleek nobility of SourceCrops/12.jpg!)
    # Uses 36-segment sculpted smooth-crystalline geometry so there are ZERO stray jagged black flat-shading
    # polygon glitches on the forehead/cheeks, while sharp sculpted brow, nose-ridge & cheek contours paired
    # with our Voronoi crystal normal map read as authentic carved translucent glacial quartz!
    skull_levels = [
        # (dz, rx, ry, y_off)
        (-0.114, 0.032, 0.046, -0.032),  # Sleek angular crystalline chin apex
        (-0.088, 0.056, 0.082, -0.027),  # Sculpted tapered jawline
        (-0.054, 0.076, 0.104, -0.020),  # Heroic cheekbones
        (-0.018, 0.090, 0.116, -0.012),  # Sub-orbital mask contour
        ( 0.002, 0.095, 0.120, -0.009),  # Orbital line (z = 1.667)
        ( 0.034, 0.100, 0.124, -0.002),  # Swept angular brow planes
        ( 0.072, 0.095, 0.118,  0.007),  # Upper cranium crystal dome
        ( 0.106, 0.072, 0.090,  0.015),  # Crown spire root
        ( 0.126, 0.032, 0.042,  0.020),  # Apex closure
    ]
    sk_rows = []
    for dz, rx, ry, y_off in skull_levels:
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Heroic sleek narrow jawline tapering gracefully to chin
            jaw_taper = 1.0 - 0.18 * front_w * max(0.0, (-dz - 0.012) / 0.105)
            # Crisp central crystal forehead-to-nose keel sculpted organically into the mask!
            central_keel = (
                0.015 * exp(-((ca / 0.19) ** 2)) * front_w
                * exp(-(((dz + 0.006) / 0.078) ** 2))
            )
            # Clean sculpted angled brow arch overhanging the recessed eye sockets
            brow_arch = (
                0.013 * exp(-(((dz - (0.024 + 0.015 * abs(ca))) / 0.016) ** 2))
                * front_w * (0.45 + 0.55 * abs(ca))
            )
            # Subtle angular cheekbone facet highlight below outer eye
            cheek_ridge = (
                0.009 * exp(-(((abs(ca) - 0.62) / 0.22) ** 2))
                * exp(-(((dz + 0.030) / 0.022) ** 2)) * front_w
            )
            # Smooth deeply-recessed concave eye-socket hollows cradling the glowing ice-cyan prism eyes!
            eye_recess = (
                0.020 * exp(-(((abs(ca) - 0.43) / 0.18) ** 2))
                * exp(-(((dz - 0.001) / 0.020) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = y_off + ry * sa - central_keel - brow_arch - cheek_ridge + eye_recess
            row.append((px, py, z + dz))
        sk_rows.append(row)
    s.rings(sk_rows, CRYSTAL_PALE_FACE, True, True)

    # 3. Sleek Integrated Forehead Crystal Keel & Cheekbone Bevel Plates (ZERO z-fighting or black patches!)
    # Flows smoothly from zero-taper between the eyes directly up into the towering hero central crown spire!
    _crystal_plate(
        s,
        [
            (0.0, -0.130, z + 0.006),
            (0.0, -0.123, z + 0.056),
            (0.0, -0.086, z + 0.112),
        ],
        half_w_fn=lambda t: 0.004 + 0.028 * (t ** 0.85),
        thick_fn=lambda t: 0.003 + 0.011 * (t ** 0.80),
        out_dir=(0.0, -0.88, 0.47),
        tile=CRYSTAL_ICE,
        steps=7, ridge_amp=0.52,
    )
    for side in (-1, 1):
        # Sweeping outer-temple/cheekbone amethyst-ice crystal bevel framing the mask sides cleanly
        _crystal_plate(
            s,
            [
                (side * 0.052, -0.098, z - 0.052),
                (side * 0.084, -0.072, z - 0.018),
                (side * 0.098, -0.022, z + 0.036),
            ],
            half_w_fn=lambda t: 0.022 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.011,
            out_dir=(side * 0.76, -0.64, 0.08),
            tile=CRYSTAL_ICE,
            steps=6, ridge_amp=0.48,
        )

    # 4. SWEEPING ORGANIC PRISMATIC CRYSTAL CROWN SPIRES (EXACT SourceCrops/12.jpg!)
    # Growing organically out of the brow, crown, temples & occiput — razor-sharp flat-faceted prisms!
    # A. Hero tall central faceted crown crystal crest spire!
    _crystal_shard(
        s,
        (0.0, -0.056, z + 0.076),
        (0.0,  0.032, z + 0.282),
        r_base=0.044, tile=CRYSTAL_SPIRES, sides=6, flat=0.80, bulge_t=0.30, bulge_scale=1.18,
    )
    # B. Paired flanking upper-brow / crown crystal spires sweeping upward & slightly back/outward!
    for side in (-1, 1):
        # Prominent upper-brow flanking crystal spire
        _crystal_shard(
            s,
            (side * 0.046, -0.046, z + 0.068),
            (side * 0.098,  0.044, z + 0.226),
            r_base=0.031, tile=CRYSTAL_ICE, sides=6, flat=0.74, bulge_t=0.28, bulge_scale=1.18,
        )
        # Mid-temple sweeping amethyst crystal crown spire
        _crystal_shard(
            s,
            (side * 0.074, -0.018, z + 0.048),
            (side * 0.132,  0.078, z + 0.168),
            r_base=0.025, tile=CRYSTAL_AMETHYST, sides=6, flat=0.72, bulge_t=0.28, bulge_scale=1.16,
        )
        # Swept pointed crystalline ear-fin spire growing cleanly from temple/ear line (EXACT 12.jpg!)
        _crystal_shard(
            s,
            (side * 0.088, -0.016, z + 0.002),
            (side * 0.146,  0.052, z + 0.096),
            r_base=0.020, tile=CRYSTAL_SPIRES, sides=5, flat=0.66, bulge_t=0.26, bulge_scale=1.16,
        )
        # Rear-occipital layered crystal crest spires for regal Profile & Back silhouette!
        _crystal_shard(
            s,
            (side * 0.034, 0.046, z + 0.056),
            (side * 0.062, 0.148, z + 0.192),
            r_base=0.026, tile=CRYSTAL_AMETHYST, sides=6, flat=0.74,
        )
        _crystal_shard(
            s,
            (side * 0.056, 0.064, z + 0.008),
            (side * 0.092, 0.148, z + 0.095),
            r_base=0.019, tile=CRYSTAL_DEEP_SAPPHIRE, sides=5, flat=0.72,
        )
    # Central rear-crown crystal spire backing the hero spire in Profile/Back!
    _crystal_shard(
        s,
        (0.0, 0.052, z + 0.046),
        (0.0, 0.164, z + 0.215),
        r_base=0.030, tile=CRYSTAL_ICE, sides=6, flat=0.78,
    )

    # 5. LUMINOUS RECESSED ICE-CYAN PRISM EYES (Gaze group, EXACT pivot Z = 1.665!)
    # Sleek tapered almond-diamond glowing ice-cyan crystal eyes — ZERO black rings or boxy shadows!
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.043
        ey = -0.119
        ez = EYE_Z + 0.001
        tilt = side * 0.26
        ct, st = cos(tilt), sin(tilt)
        # Razor-clean sleek almond-diamond prism outline (EXACT heroic glowing eyes of SourceCrops/12.jpg!)
        eye_pts_2d = [
            (-0.024, -0.001),  # Sharp inner tear-duct crystal point
            (-0.005,  0.0095), # Upper-inner facet crest
            ( 0.012,  0.0090), # Upper-outer facet crest
            ( 0.025,  0.002),  # Sharp outer temple prism point
            ( 0.010, -0.0075), # Lower-outer facet
            (-0.008, -0.0070), # Lower-inner facet
        ]
        e_rows = []
        for rad_s, y_off in ((1.02, 0.004), (0.96, -0.003), (0.50, -0.008)):
            row = []
            for ux, uz in eye_pts_2d:
                ux_s = ux * side
                rx_e = (ux_s * ct - uz * st) * rad_s
                rz_e = (ux_s * st + uz * ct) * rad_s
                curve_y = 0.009 * ((ux / 0.025) ** 2)
                row.append((ex + rx_e, ey + y_off + curve_y, ez + rz_e))
            e_rows.append(row if side < 0 else row[::-1])
        s.rings(e_rows, PRISM_CORE_GLOW, False, True)

    # 6. INTEGRATED FACETED MINERAL JAW / MOUTH ARTICULATION (Lips group, pivot Z = 1.592!)
    # Ultra-sleek seamless crystalline lower chin-plate sitting flush with the quartz jawline at rest
    # (ZERO dark horizontal bar!); subtly parts on speech (Reply) revealing a delicate ice-cyan glint!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))
    # Delicate internal ice-cyan resonance glimmer nested cleanly inside the chin seam for speech
    s.line([
        (-0.012, -0.106, LIPS_PIVOT_Z - 0.004),
        ( 0.000, -0.110, LIPS_PIVOT_Z - 0.004),
        ( 0.012, -0.106, LIPS_PIVOT_Z - 0.004),
    ], 0.0012, PRISM_CORE_GLOW, n=5)
    # Sleek tapered glacial-quartz lower chin facet sitting flush inside the noble mask jawline!
    _crystal_plate(
        s,
        [
            (-0.018, -0.098, LIPS_PIVOT_Z - 0.012),
            ( 0.000, -0.104, LIPS_PIVOT_Z - 0.022),
            ( 0.018, -0.098, LIPS_PIVOT_Z - 0.012),
        ],
        half_w_fn=lambda t: 0.009 * (0.68 + 0.36 * sin(pi * t)),
        thick_fn=lambda t: 0.0045,
        out_dir=(0.0, -0.88, -0.46),
        tile=CRYSTAL_PALE_FACE,
        steps=5, ridge_amp=0.25,
    )

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom silky Flow & Sway cloth morph targets for Cape (astral mantle) and Flap0/Flap1
    (split outer-hip/rear-side astral waist drapes).

    Top anchor edges stay C1-pinned (zero seam tear). Cape billows gracefully backward (+Y)
    and widens softly in stride; Flap0/Flap1 flare cleanly OUTWARD (±X) and slightly back (+Y)
    away from the thighs & knees so ZERO clipping occurs across Stride, Step, Bump, Reply & Recovery!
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
        # Flowing cosmic astral shroud: buoyant backward wind-billow (+Y) + gentle prismatic wave
        wave_a = np.sin(x * 13.0 + t * 5.0) * 0.018 * pin
        wave_b = np.cos(x * 20.0 - t * 3.6) * 0.007 * pin
        dy = 0.148 * pin + 0.030 * (t ** 2) * np.cos(x * 7.5) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.010 * np.cos(x * 10.0 + t * 4.4) * pin
        dx = 0.028 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep (+X) with soft hem ripple
        sx = 0.118 * pin * (0.74 + 0.26 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.2) + 0.016 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split outer-hip/rear-side astral waist drapes):
        # Flare cleanly OUTWARD radially away from the striding thigh & knee!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 14.0 + t * 4.6) * 0.007 * pin
        dx = side * 0.048 * pin + ripple * 0.35
        dy = 0.036 * pin + ripple * 0.55
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.040 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.014 * pin + 0.010 * pin * np.sin(y * 12.0 + t * 4.0)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
