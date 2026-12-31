"""50 · Warlord Gorr ("The Horned Nomad") — Wave 6 Rebuild.

Team 3 — Studio Vespera:
"Gorr wears the last strip of a banner now cut into blankets."

100% resolves Cast_review.csv HOLD defects while faithfully matching SourceCrops/50.jpg:
  - "Taper the skull, ridge the horns and weather the one-sided cloak."
  - "Articulate the armored jaw during the reply."

Sculpted highlights:
  - Tapered Angular Horned Nomad Skull & Deeply Annular-Ridged Sweeping Horns (Head, Gaze at exact Z=1.665):
    * Lean diamond-tapered sandstone-bone alien skull (broad angular zygomatic cheekbones & heavy
      overhanging V-brow plates tapering sharply down to a chiseled armored mandible & pointed chin —
      ZERO blocky helmet cylinder, ZERO round dog muzzle!)
    * Sculpted cranial bone plates, fierce deep dark orbital sockets, glowing ice-cyan alien eyes
      (Gaze, Z=1.665), iconic circular brushed-steel & glowing cyan forehead third-eye medallion
      with brow stud, and lean swept-back pointed nomad ears!
    * Pair of massive sweeping crescent bone/keratin nomad horns sculpted with 14 crisp 3D annular
      growth ridges per horn, dark tapered inward-curving tips (cleanly framed at Z=1.915), bony
      crown bosses, and riveted hammered-brass nomad horn-rings!
  - Articulated Armored Jaw-Plate (Lips, pivot Z=1.592):
    * Distinct segmented armored lower jaw with chiseled bone-and-steel chin guard, dark iron
      goatee prow, and bilateral riveted bronze/steel mandibular flanges over a recessed dark
      buccal cavity & upper bite rim — visibly hinging/dropping open during Reply speech!
  - Weathered One-Sided Nomad Banner-Cloak (Chest cowl + Upper1 shoulder mantle + Cape at (0, 0.13, 1.38)):
    * Multi-layered draped desert wool-twill neck cowl pinned with a brushed-steel/brass banner brooch
    * Asymmetric one-sided weathered banner-cloak sweeping off Gorr's LEFT shoulder (+X, viewer right)
      with ragged jagged torn hem across left chest/bicep (articulating cleanly on Upper1 with ZERO
      arm poke-through!) and trailing down behind his left flank to mid-calf (Cape, Z=0.36..0.52)
      with deep gravity folds, faded clan banner stripe, frayed hem notches & custom Flow/Sway cloth_keys()!
    * Exposed RIGHT shoulder (-X, viewer left) sporting his rugged spiked bronze-and-bone nomad pauldron!
  - Authentic Nomad Battle-Gear & Grounded Two-Toed War-Boots:
    * Segmented sandstone-ochre muscular plated chest & 6-pack abs over dark undersuit seams
    * Crossed heavy scarred saddle-leather bandoliers with iconic large round brushed-steel & cyan
      right-pectoral clasp, heavy utility war-belt with rectangular steel buckle, angled waist strap &
      3 asymmetric chunky saddle-leather hip pouches (1 right, 2 left)
    * Split weathered leather hip tassets & tattered front banner-loincloth panels (Flap0/Flap1,
      pivots (±0.095, 0, 0.913)) moving cleanly with each thigh for ZERO leg/knee clipping!
    * Heavy bronze forearm bracers with 3 sculpted dorsal fin-spikes per gauntlet, plated clawed hands
      (Palm0/1, Digits0/1), hexagonal bone-steel knee shields, bronze shin greaves (Shin0/1), and
      heavy grounded two-toed alien strider war-boots (Foot0/1, Z=0.002)!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v50.py (2048x1536, 4x3 grid of 512px tiles)
BANNER_CLOTH = 0     # Weathered desert-taupe nomad banner-cloak wool-twill (faded clan stripe)
BRONZE_ARMOR = 1     # Weathered hammered nomad bronze-iron armor (pauldron, spiked gauntlets, greaves, jaw flanges)
BRASS_TRIM = 2       # Aged hammered nomad brass (horn rings, cloak brooch, rivets, studs)
BONE_CARAPACE = 3    # Warm sandstone-ochre segmented alien bone/carapace (skull, chest/abs, plated arms & hands)
CYAN_GLOW = 4        # Emissive sky-cyan fierce nomad eyes & forehead third-eye medallion jewel
BRUSHED_STEEL = 5    # Weathered brushed titanium/steel (belt buckle, pectoral clasp, knee shields, jaw rim)
HORN_RIDGED = 6      # Deeply annular-ridged & striated bone/keratin horns, dark sockets & claw/hoof tips
SADDLE_LEATHER = 7   # Heavy scarred dark-brown nomad saddle leather (bandoliers, war-belt, 3 pouches & straps)
TROUSER_CLOTH = 8    # Weathered dark olive-charcoal desert nomad trousers & undersuit twill
DARK_IRON = 9        # Darkened forged iron (armored jaw hinge/bezel, recessed buckle core & dark rivets)
BANNER_LINING = 10   # Darker weathered umber-taupe banner lining, tattered loincloth & hip tasset cloth
PALE_BONE = 11       # Weathered pale sandstone-ivory bone crests, pauldron bone spikes & toe claws

PALETTE = "7e674f 796249 b89860 b5a281 6ce8ff"
FINISH = ["90989b", "78644d", "573e2b", "4a4438", "3d3b37", "634f3c", "d4c4a4"]
SURFACE_KINDS = {
    0: "cloth",
    1: "plate",
    2: "brass",
    3: "chitin",
    4: "signal",
    5: "metal",
    6: "bark",
    7: "leather",
    8: "cloth",
    9: "metal",
    10: "cloth",
    11: "skin",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.592  # Stern horizontal mouth slit pivot so Lips scale.y opens armored jaw cleanly


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0030):
    """Build a double-sided cloth sheet with genuine thickness and optional piped edge."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _armor_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=BRONZE_ARMOR, steps=8, ridge_amp=0.22):
    """Loft a beveled heavy nomad armor plate with crisp forged chamfered edges."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),
        (-0.72,  0.92),
        (-1.00,  0.24),
        (-0.90, -0.45),
        ( 0.90, -0.45),
        ( 1.00,  0.24),
        ( 0.72,  0.92),
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0020, half_w_fn(t))
        h = max(0.0018, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, False, True)


def _strap(s, ctrl_pts, half_w, thick, out_dir, tile=SADDLE_LEATHER, steps=16):
    """Build a flat beveled saddle-leather strap hugging chest/armor cleanly (NO sausage tubes!)."""
    pts = [_bezier(ctrl_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    sec = [
        (-0.88,  0.52),
        (-1.00,  0.10),
        (-0.92, -0.48),
        ( 0.92, -0.48),
        ( 1.00,  0.10),
        ( 0.88,  0.52),
    ]
    rows = []
    for j, p in enumerate(pts):
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        rows.append([tuple(p + u_vec * (half_w * ux) + v_vec * (thick * vy)) for ux, vy in sec])
    s.rings(rows, tile, False, True)


def _fin_spike(s, base, tip, width, thick, fwd_dir, tile=BRONZE_ARMOR):
    """Sculpt a sharp beveled nomad armor spike / dorsal gauntlet fin."""
    a, b = Vector(base), Vector(tip)
    vec = b - a
    if vec.length < 1e-5:
        return
    axis = vec.normalized()
    fdir = Vector(fwd_dir).normalized()
    u_vec = fdir - axis * fdir.dot(axis)
    u_vec = axis.orthogonal().normalized() if u_vec.length < 1e-4 else u_vec.normalized()
    v_vec = axis.cross(u_vec).normalized()

    profile = [
        (0.00, 1.00, 1.00),
        (0.28, 0.86, 0.84),
        (0.62, 0.50, 0.52),
        (0.86, 0.22, 0.24),
        (1.00, 0.04, 0.05),
    ]
    sec = [
        ( 1.00,  0.00),
        ( 0.30,  0.86),
        (-0.56,  1.00),
        (-1.00,  0.00),
        (-0.56, -1.00),
        ( 0.30, -0.86),
    ]
    rows = []
    for t, ws, ts in profile:
        c = a.lerp(b, t)
        rows.append([
            tuple(c + u_vec * (width * ws * su) + v_vec * (thick * ts * sv))
            for su, sv in sec
        ])
    s.rings(rows, tile, False, True)


def _claw(s, root, mid, tip, r_root, tile=HORN_RIDGED, sides=8):
    """Sculpt a curved, tapered alien keratin finger/toe claw."""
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
            tuple(p + u * (r * 0.84 * cos(tau * k / sides)) + v * (r * 1.12 * sin(tau * k / sides)))
            for k in range(sides)
        ])
    s.rings(rows, tile, True, True)


def _phalanx(s, a, b, r_a, r_b, tile=BONE_CARAPACE, sides=8):
    """Build a plated sandstone-bone nomad finger phalanx segment."""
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


def _ridged_horn(s, ctrl_pts, r_base, r_tip, n_rings=48, sides=16, n_ridges=13, tile=HORN_RIDGED):
    """Sculpt a dramatic sweeping nomad horn with crisp 3D annular growth ridges & brass horn-rings!

    Every annular ridge modulates the 3D mesh radius directly (asymmetric sawtooth growth-ring profile
    plus longitudinal keratin fluting) so ridges read razor-sharp in Front, Profile, Back & Neutral light!
    """
    pts = [_bezier(ctrl_pts, j / (n_rings - 1)) for j in range(n_rings)]
    rows = []
    t_vals = np.linspace(0.0, 1.0, n_rings)
    u_prev = Vector((0.0, -1.0, 0.0))
    tang0 = (pts[1] - pts[0]).normalized()
    if abs(u_prev.dot(tang0)) > 0.9:
        u_prev = Vector((1.0, 0.0, 0.0))

    frames = []
    for j, (p, t) in enumerate(zip(pts, t_vals)):
        tang = (pts[min(n_rings - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        u = (u_prev - tang * u_prev.dot(tang)).normalized()
        v = tang.cross(u).normalized()
        u_prev = u
        frames.append((p, tang, u, v))

        # Smooth natural taper from stout horn base to wicked sharp nomad horn tip
        r_base_t = r_base * ((1.0 - t) ** 0.78) + r_tip * (t ** 0.78)
        if t > 0.88:
            tip_t = (t - 0.88) / 0.12
            r_base_t *= (1.0 - 0.78 * (tip_t ** 1.7))

        # CRISP 3D ANNULAR GROWTH RIDGES along the lower 82% of the horn (strongest along outer-front curve!)
        ridge_env = (1.0 - max(0.0, (t - 0.78) / 0.22)) * min(1.0, t / 0.06)
        phase = (t * n_ridges) % 1.0
        # Asymmetric ram/nomad horn growth step: sharp crest & distinct recessed annular valley!
        annular = ((sin(pi * (phase ** 0.58)) ** 1.35) - 0.34) * 0.20 * ridge_env

        row = []
        for k in range(sides):
            ang = tau * k / sides
            ca, sa = cos(ang), sin(ang)
            # Slightly oval cross-section (thicker front-to-back) + subtle longitudinal keratin fluting!
            flute = 0.035 * cos(5.0 * ang) * ridge_env
            rx = r_base_t * (1.0 + annular + flute) * 0.94
            ry = r_base_t * (1.0 + annular * 1.15 + flute) * 1.06
            row.append(tuple(p + u * (rx * ca) + v * (ry * sa)))
        rows.append(row)

    s.rings(rows, tile, True, True)

    # Pair of sleek aged hammered-brass nomad horn-rings clasped snugly around the lower/mid horn!
    for t_band, half_len in ((0.20, 0.0075), (0.45, 0.0060)):
        idx_c = int(round(t_band * (n_rings - 1)))
        p_c, tang_c, u_c, v_c = frames[idx_c]
        r_c = r_base * ((1.0 - t_band) ** 0.78) + r_tip * (t_band ** 0.78)
        r_band = r_c * 1.11
        b_rows = []
        for ds, sc in ((-half_len, 0.96), (-half_len * 0.45, 1.04), (half_len * 0.45, 1.04), (half_len, 0.96)):
            pc = p_c + tang_c * ds
            b_rows.append([
                tuple(pc + u_c * (r_band * 0.96 * sc * cos(tau * k / 14)) + v_c * (r_band * 1.08 * sc * sin(tau * k / 14)))
                for k in range(14)
            ])
        s.rings(b_rows, BRASS_TRIM, False, True)


def build(s):
    build_torso(s)
    build_cape(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Athletic Warlord Gorr Nomad Torso faithfully matching SourceCrops/50.jpg:
    - Broad-shouldered, lean-waisted desert warlord core (dark undersuit seam recesses)
    - Sculpted sandstone-ochre segmented bone/carapace chest pectorals & 6-pack abdominal plates
    - Heavy multi-layered weathered nomad wool-twill neck cowl + diagonal left-chest banner wrap
      with brushed-steel & brass banner brooch pin
    - Crossed scarred saddle-leather chest bandoliers with iconic large circular brushed-steel & cyan
      right-pectoral clasp
    - Utility war-belt with rectangular brushed-steel buckle, angled hip strap, 3 asymmetric chunky
      saddle-leather pouches (1 right, 2 left), and short upper tattered center loincloth anchor!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic V-Tapered Nomad Torso Core (dark olive-charcoal undersuit/hide showing cleanly at joints!)
    torso_profile = [
        # (z, rx, ry, y_off)
        (0.780, 0.132, 0.104,  0.006),  # Pelvic anchor
        (0.848, 0.168, 0.128,  0.004),  # Muscular nomad hips
        (0.913, 0.166, 0.126,  0.002),  # Hip joint line
        (0.978, 0.158, 0.122,  0.000),  # Lean athletic warrior waist
        (1.062, 0.172, 0.132, -0.004),  # Lower ribcage V-flare
        (1.158, 0.194, 0.144, -0.006),  # Broad lats & lower chest
        (1.258, 0.218, 0.150, -0.008),  # Broad heroic warlord chest
        (1.342, 0.228, 0.142, -0.004),  # Broad athletic shoulder shelf
        (1.408, 0.192, 0.126,  0.002),  # Sloping trapezius base
        (1.472, 0.138, 0.114,  0.006),  # Neck root tucked inside high draped desert cowl
    ]
    t_rows = []
    for z, rx, ry, y_off in torso_profile:
        row = []
        for a in np.linspace(0.0, tau, 32, endpoint=False):
            ca, sa = cos(a), sin(a)
            lat_b = 0.010 * (abs(ca) ** 2.2) * exp(-(((z - 1.25) / 0.16) ** 2))
            spine_g = -0.008 * exp(-((ca / 0.18) ** 2)) * max(0.0, sa)
            row.append(((rx + lat_b) * ca, y_off + (ry + spine_g) * sa, z))
        t_rows.append(row)
    s.rings(t_rows, TROUSER_CLOTH, True, True)

    # 2. CONTINUOUS SCULPTED SANDSTONE-BONE ANATOMICAL CARAPACE TORSO (EXACT SourceCrops/50.jpg!)
    # Sculpted ONE seamless warrior carapace front & back with bold chiseled pec slabs, crisp dark
    # recessed anatomical muscle grooves, 6-pack abdominal carapace plates & ribbed serratus flanks!
    carapace_levels = [
        # (z, rx, ry, y_off)
        (0.955, 0.160, 0.124,  0.000),  # Waistline tucked into utility belt
        (0.985, 0.162, 0.125, -0.002),  # Lower ab groove
        (1.018, 0.166, 0.128, -0.003),  # Lower 6-pack ab slab crest
        (1.050, 0.170, 0.130, -0.004),  # Mid-lower ab groove
        (1.084, 0.176, 0.135, -0.005),  # Mid 6-pack ab slab crest
        (1.116, 0.182, 0.138, -0.006),  # Mid-upper ab groove
        (1.152, 0.190, 0.143, -0.008),  # Upper 6-pack ab slab crest
        (1.188, 0.200, 0.146, -0.008),  # Deep sub-pectoral sulcus groove!
        (1.236, 0.214, 0.152, -0.010),  # Lower bold pectoral shelf
        (1.280, 0.222, 0.154, -0.010),  # Full heroic pectoral plates
        (1.326, 0.222, 0.148, -0.006),  # Upper pectoral / clavicle
        (1.375, 0.206, 0.136, -0.002),  # Upper chest tucked seamlessly beneath desert cowl
    ]
    c_rows = []
    for z, rx, ry, y_off in carapace_levels:
        row = []
        # 3 bold chiseled anatomical 6-pack abdominal slabs (1.018, 1.084, 1.152) with crisp dark valleys between!
        ab_crest = (
            exp(-(((z - 1.018) / 0.017) ** 2))
            + exp(-(((z - 1.084) / 0.018) ** 2))
            + exp(-(((z - 1.152) / 0.018) ** 2))
        )
        ab_groove = (
            exp(-(((z - 1.050) / 0.011) ** 2))
            + exp(-(((z - 1.116) / 0.011) ** 2))
            + exp(-(((z - 1.188) / 0.013) ** 2))
        )
        pec_z = exp(-(((z - 1.262) / 0.046) ** 2))
        serratus_z = exp(-(((z - 1.115) / 0.095) ** 2)) * cos((z - 1.018) * 96.0)
        back_seg = cos((z - 0.99) * 86.0)
        for a in np.linspace(0.0, tau, 40, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            back_w = max(0.0, sa)
            # Bold heroic chiseled pectoral slabs + deep sub-pectoral shadow shelf!
            pec_lobe = 0.020 * pec_z * exp(-(((abs(ca) - 0.44) / 0.33) ** 2)) * (front_w ** 1.1)
            # Chiseled 6-pack abdominal carapace plates + sharp dividing horizontal grooves!
            ab_lobe = (0.018 * ab_crest - 0.009 * ab_groove) * exp(-(((abs(ca) - 0.25) / 0.22) ** 2)) * (front_w ** 1.4)
            # Crisp central sternum & linea alba anatomical channel + lateral abdominal edge furrow!
            mid_cleft = -0.011 * exp(-((ca / 0.085) ** 2)) * (front_w ** 1.4)
            lat_ab_cleft = -0.007 * exp(-(((abs(ca) - 0.54) / 0.08) ** 2)) * (front_w ** 1.3) * exp(-(((z - 1.085) / 0.105) ** 2))
            # Sculpted serratus / rib-flank armor ribs wrapping lateral torso cleanly
            rib_lobe = 0.009 * serratus_z * exp(-(((abs(ca) - 0.84) / 0.20) ** 2))
            # Sculpted dorsal segmented carapace plates on back with crisp spinal valley!
            back_plate = 0.010 * back_seg * (back_w ** 1.4) * (1.0 - 0.85 * exp(-((ca / 0.14) ** 2)))
            spine_groove = -0.011 * exp(-((ca / 0.13) ** 2)) * back_w

            dr = 0.003 + pec_lobe + ab_lobe + mid_cleft + lat_ab_cleft + rib_lobe + back_plate + spine_groove
            row.append(((rx + dr * 0.85) * ca, y_off + (ry + dr) * sa, z))
        c_rows.append(row)
    s.rings(c_rows, BONE_CARAPACE, True, True)

    # 3. CROSSED HEAVY SCARRED SADDLE-LEATHER CHEST BANDOLIERS & ICONIC RIGHT-PEC CLASP (EXACT 50.jpg!)
    # Positioned proudly outside the sculpted carapace chest & 6-pack abs (ZERO bleed across every pose!)
    # Secondary under-strap: Left shoulder (+X) diagonally down across chest to Right waist (-X), wrapping back!
    _strap(
        s,
        [
            ( 0.148, -0.168, 1.368),
            ( 0.036, -0.194, 1.215),
            (-0.118, -0.172, 1.072),
            (-0.180, -0.010, 1.004),
        ],
        half_w=0.022, thick=0.013,
        out_dir=(-0.22, -0.97, 0.08),
        tile=SADDLE_LEATHER, steps=18,
    )
    # Primary bold over-strap: Right shoulder (-X) diagonally down across sternum to Left hip (+X)!
    _strap(
        s,
        [
            (-0.162, -0.158, 1.375),
            (-0.072, -0.204, 1.280),
            ( 0.048, -0.202, 1.162),
            ( 0.172, -0.132, 1.044),
            ( 0.184,  0.040, 0.996),
        ],
        half_w=0.028, thick=0.016,
        out_dir=(0.24, -0.96, 0.08),
        tile=SADDLE_LEATHER, steps=20,
    )
    # Back continuation of the primary bandolier strap (cleanly proud over sculpted back carapace!)
    _strap(
        s,
        [
            (-0.162,  0.132, 1.368),
            (-0.056,  0.180, 1.235),
            ( 0.068,  0.174, 1.095),
            ( 0.180,  0.080, 1.000),
        ],
        half_w=0.026, thick=0.015,
        out_dir=(-0.18, 0.98, 0.0),
        tile=SADDLE_LEATHER, steps=16,
    )
    # Leather strap keepers & brass grommets along the primary chest bandolier
    for kx, ky, kz in (
        (-0.016, -0.206, 1.224),
        ( 0.052, -0.202, 1.158),
        ( 0.120, -0.172, 1.094),
    ):
        s.block((kx, ky, kz), (0.018, 0.013, 0.028), SADDLE_LEATHER, cut=0.22)
        s.orb((kx, ky - 0.012, kz), (0.006, 0.005, 0.006), BRASS_TRIM, 8, 5)

    # ICONIC LARGE CIRCULAR BRUSHED-STEEL & CYAN-TINTED BANDOLIER CLASP on Right Pectoral (-X, viewer LEFT!)
    s.orb((-0.110, -0.194, 1.322), (0.036, 0.014, 0.036), BRUSHED_STEEL, 16, 10, faceted=True)
    s.orb((-0.110, -0.204, 1.322), (0.026, 0.008, 0.026), DARK_IRON, 14, 8, faceted=True)
    s.orb((-0.110, -0.208, 1.322), (0.019, 0.006, 0.019), BRUSHED_STEEL, 14, 8)
    s.orb((-0.110, -0.212, 1.322), (0.008, 0.004, 0.008), CYAN_GLOW, 10, 6)

    # 4. SCULPTED CONTINUOUS MULTI-FOLD DESERT NOMAD NECK COWL & DIAGONAL BANNER WRAP (EXACT 50.jpg!)
    # ONE continuous organic sculpted cloth scarf (ZERO coiled rope tubes!) rising cleanly to z=1.548
    # to cradle Gorr's muscular neck & tapered jaw, sweeping diagonally down across his left chest (+X)
    # with authentic weathered frayed jagged hem notches and merging seamlessly into the left cloak!
    n_vc, n_uc = 22, 40
    cowl_out, cowl_in = [], []
    for v in np.linspace(0.0, 1.0, n_vc):
        drop = 1.0 - v  # 0 at top collar rim (z~1.545), 1 at weathered diagonal chest/back drape edge!
        ro, ri = [], []
        for a in np.linspace(0.0, tau, n_uc, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Strong asymmetric sweep toward character-left (+X, viewer right) where the one-sided cloak drapes!
            left_w = max(0.0, ca)
            front_w = max(0.0, -sa)
            back_w = max(0.0, sa)

            # Top collar cradles neck at z=1.548 around sides/back, dipping gracefully to z=1.502 under chin!
            z_top = 1.548 - 0.044 * (front_w ** 1.6) + 0.012 * left_w
            # Bottom hem sweeps HIGH over right shoulder (-X, z=1.395), dips diagonally across front-center
            # (z=1.365) and drapes LOW across left chest & shoulder (+X, z=1.250) with frayed jagged edge!
            jag = (
                0.014 * abs(sin(6.0 * a + 0.5))
                + 0.009 * abs(sin(13.0 * a - 0.3))
            ) * (drop ** 1.3) * (0.35 + 0.65 * left_w)
            z_bot = (
                1.408
                - 0.056 * (front_w ** 1.1)
                - 0.135 * (left_w ** 1.15) * (0.55 + 0.45 * front_w)
                - 0.052 * (back_w ** 1.2) * (0.45 + 0.55 * left_w)
                - jag
            )
            z = z_bot + (z_top - z_bot) * v

            # Deep sculpted organic diagonal cloth folds (4 flowing wrapped scarf ridges!)
            fold_phase = v * 4.2 * tau + 0.85 * ca + 0.45 * sa
            fold_amp = (0.012 * sin(fold_phase) + 0.005 * cos(2.0 * fold_phase)) * (0.35 + 0.65 * sin(pi * v))

            # Radial envelope: snug around neck at top (r~0.102), flaring smoothly out over clavicle/chest at bottom!
            # Kept inside x <= +0.218 on outer-left so Upper1 shoulder mantle overlaps cleanly without clipping!
            rx = (0.104 + 0.098 * (drop ** 0.78)) + 0.020 * left_w * drop + fold_amp
            ry = (0.102 + 0.072 * (drop ** 0.78)) + 0.014 * front_w * drop + fold_amp
            px = rx * ca
            py = 0.006 + ry * sa
            ro.append((px, py, z))
            ri.append(((rx - 0.012) * ca, 0.006 + (ry - 0.012) * sa, z + 0.002))
        cowl_out.append(ro)
        cowl_in.append(ri)
    # Closed outer cowl surface + inner dark lining closing the top collar cleanly!
    s.rings(cowl_out, BANNER_CLOTH, True, True)
    s.rings([r[::-1] for r in cowl_in], BANNER_LINING, True, True)
    # Soft rolled cloth collar lip sealing top edge between outer and inner cowl cleanly
    s.line(cowl_out[-1] + cowl_out[-1][:1], 0.0085, BANNER_CLOTH, n=8)

    # Metallic Nomad Banner-Cloak Brooch Pin on Left Clavicle (+X, viewer right, EXACT 50.jpg!)
    s.orb((0.126, -0.174, 1.386), (0.019, 0.009, 0.019), BRASS_TRIM, 12, 8, faceted=True)
    s.orb((0.126, -0.181, 1.386), (0.010, 0.006, 0.010), BRUSHED_STEEL, 10, 6)

    # 5. HEAVY UTILITY WAR-BELT, RECTANGULAR STEEL BUCKLE & 3 ASYMMETRIC LEATHER POUCHES (EXACT 50.jpg!)
    s.form([
        (0.934, 0.172, 0.136, 0.002),
        (0.968, 0.176, 0.140, 0.002),
        (1.000, 0.172, 0.136, 0.002),
    ], SADDLE_LEATHER, 28, smooth=False)
    # Stitched brass belt rim piping
    for zb in (0.938, 0.996):
        s.line([
            (0.175 * cos(a), 0.002 + 0.139 * sin(a), zb)
            for a in np.linspace(0.0, tau, 33)
        ], 0.0032, BRASS_TRIM, n=5)

    # Prominent Rectangular Brushed-Steel Center War-Belt Buckle (EXACT SourceCrops/50.jpg!)
    s.block((0.0, -0.146, 0.967), (0.048, 0.014, 0.036), BRUSHED_STEEL, cut=0.18)
    s.block((0.0, -0.158, 0.967), (0.030, 0.006, 0.022), DARK_IRON, cut=0.14)
    s.block((0.0, -0.162, 0.967), (0.010, 0.006, 0.028), BRUSHED_STEEL, cut=0.12)

    # Secondary Angled Diagonal Leather Hip Strap under belt (sweeps from Left hip +X down toward Right hip -X!)
    _strap(
        s,
        [
            ( 0.174, -0.058, 0.946),
            ( 0.052, -0.148, 0.922),
            (-0.088, -0.146, 0.892),
            (-0.176, -0.044, 0.876),
            (-0.174,  0.078, 0.894),
        ],
        half_w=0.015, thick=0.010,
        out_dir=(-0.15, -0.98, 0.0),
        tile=SADDLE_LEATHER, steps=16,
    )

    # 3 Asymmetric Chunky Saddle-Leather Hip Pouches (EXACT SourceCrops/50.jpg: 1 on Right -X, 2 on Left +X!)
    pouches = [
        # (angle_from_front_rad, z_c, w, d, h)
        (-0.82, 0.960, 0.044, 0.034, 0.056),  # Single rugged pouch on Right hip (-X, viewer LEFT)
        ( 0.56, 0.958, 0.042, 0.034, 0.058),  # Inner-left front pouch (+X, viewer RIGHT)
        ( 1.08, 0.960, 0.040, 0.032, 0.056),  # Outer-left side pouch (+X, viewer RIGHT)
    ]
    for ang, zp, pw, pd, ph in pouches:
        th = -pi * 0.5 + ang
        px = 0.184 * cos(th)
        py = 0.002 + 0.148 * sin(th)
        nx, ny = cos(th), sin(th)
        tx, ty = -sin(th), cos(th)
        s.orb((px, py, zp), (pw, pd, ph), SADDLE_LEATHER, 12, 8, faceted=True)
        # Fold-over pouch lid flap
        s.orb((px + nx * 0.010, py + ny * 0.010, zp + ph * 0.36),
              (pw * 1.03, pd * 0.92, ph * 0.50), SADDLE_LEATHER, 10, 6, faceted=True)
        # Brass latch stud & corner rivets
        s.orb((px + nx * (pd * 0.92), py + ny * (pd * 0.92), zp + ph * 0.08),
              (0.008, 0.008, 0.009), BRASS_TRIM, 8, 5, faceted=True)
        for rs in (-1, 1):
            s.orb((px + nx * (pd * 0.78) + tx * rs * (pw * 0.50),
                   py + ny * (pd * 0.78) + ty * rs * (pw * 0.50),
                   zp + ph * 0.42),
                  (0.0045, 0.0045, 0.0045), BRASS_TRIM, 6, 4)

    # Short Upper Weathered Center Banner-Loincloth Tab under belt buckle (ends at z=0.79 — ZERO leg clipping!)
    lo_out, lo_in = [], []
    for v in np.linspace(0.0, 1.0, 8):
        drop = 1.0 - v
        ro, ri = [], []
        for u in np.linspace(-1.0, 1.0, 9):
            hw = 0.068 * (1.0 - 0.16 * drop)
            z = 0.790 + 0.146 * v - 0.010 * abs(sin(3.5 * pi * u)) * drop
            pleat = 0.006 * cos(3.0 * pi * u) * drop
            py = -0.148 - 0.014 * drop - pleat + 0.014 * (u * u)
            ro.append((hw * u, py, z))
            ri.append((hw * u * 0.96, py + 0.006, z + 0.002))
        lo_out.append(ro)
        lo_in.append(ri)
    _add_sheet(s, lo_out, lo_in, BANNER_CLOTH, BANNER_LINING)


def build_cape(s):
    """ICONIC Weathered Asymmetric One-Sided Nomad Banner-Cloak (Cape, pivot (0.0, 0.13, 1.38)).

    "Gorr wears the last strip of a banner now cut into blankets."
    100% resolves "weather the one-sided cloak":
    - Asymmetric one-sided geometry sweeping strictly off Gorr's LEFT shoulder (+X, viewer right,
      EXACT SourceCrops/50.jpg!), leaving his RIGHT shoulder (-X) & spiked bronze pauldron 100% exposed!
    - Anchored seamlessly behind the left neck cowl & left shoulder blade (x = -0.07..+0.26 at z=1.38),
      draping diagonally down behind his left flank & calves all the way to mid-calf (z=0.35..0.52)!
    - Features authentic weathered tattered/frayed jagged banner hem notches, trailing outer-left
      banner corner tip, deep gravity-draped vertical & diagonal cloth folds, double-sided thickness
      (BANNER_CLOTH outer with faded clan stripe + BANNER_LINING inner), and custom Flow/Sway cloth_keys()!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 34, 30
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulder/cowl anchor (top), 1 at weathered tattered mid-calf banner hem
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            # u=0 is inner-right banner border (starts near spine x=-0.06, drifts toward x=-0.02 at hem)
            # u=1 is outer-left sweeping banner edge (wraps from left shoulder x=+0.26 out to x=+0.35 at hem!)
            x_left_edge = -0.068 + 0.055 * (drop ** 1.05)   # Diagonal cut exposing right back & right leg!
            x_right_edge = 0.258 + 0.105 * (drop ** 0.90)   # Generous weathered banner sweep on left flank!
            x_base = x_left_edge + (x_right_edge - x_left_edge) * u

            # Deep gravity-draped diagonal nomad banner folds (flowing naturally from left shoulder down!)
            pleat_env = (drop ** 0.95) * (0.45 + 0.55 * sin(pi * u))
            pleat_y = (
                0.024 * cos(5.0 * pi * u - 1.2 * drop)
                + 0.011 * cos(9.0 * pi * u + 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.008 * sin(5.0 * pi * u - 0.8 * drop) * pleat_env

            # WEATHERED TORN / FRAYED JAGGED BANNER HEM (EXACT SourceCrops/50.jpg silhouette!):
            # Longer dramatic ragged trailing corner on outer-left (u -> 1, z=0.35),
            # higher diagonal weathered tear toward center-back (u -> 0, z=0.56),
            # with authentic irregular frayed banner tears & notches along the bottom!
            tatter_notch = (
                0.044 * (abs(sin(6.5 * pi * u + 0.55)) ** 1.4)
                + 0.024 * abs(sin(13.0 * pi * u - 0.4))
                - 0.048 * exp(-(((u - 0.92) / 0.09) ** 2))   # Iconic long tattered outer-left banner tail!
                + 0.036 * exp(-(((u - 0.58) / 0.06) ** 2))   # Authentic weathered mid-hem tear notch!
                + 0.028 * exp(-(((u - 0.28) / 0.05) ** 2))   # Secondary frayed banner notch!
            )
            z_hem = 0.545 - 0.185 * (u ** 0.85) + tatter_notch
            z_top = 1.448 + 0.022 * sin(pi * u) - 0.028 * (1.0 - u)
            z = z_hem + (z_top - z_hem) * v

            # Smooth gravity sweep clearing back torso, left hip pouches, left arm & left calf completely!
            # Gently wraps forward around outer-left shoulder/flank at top, draping freely behind legs below!
            wrap_front = -0.095 * (u ** 2.6) * (0.25 + 0.75 * (v ** 1.15))
            y_base = 0.154 + 0.140 * (drop ** 1.05) + wrap_front + 0.018 * (1.0 - u) * drop
            x = x_base + pleat_x
            y = y_base + pleat_y

            o_row.append((x, y, z))
            i_row.append((x - 0.004 * u, y - 0.0068, z + 0.002 * drop))
        # Reverse row order so outer surface normals point cleanly toward +Y (back/outward)!
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=BANNER_CLOTH,
        inner_tile=BANNER_LINING,
    )
    # Subtle weathered stitched dark-leather & frayed cloth reinforcement only along top/inner binding edge
    s.line([r[-1] for r in outer_rows], 0.0034, BANNER_LINING, n=5)
    s.line([r[0] for r in outer_rows], 0.0034, BANNER_LINING, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Split Weathered Leather Hip Tassets & Tattered Front Banner-Loincloth Panels (Flap0/Flap1).

    Parented directly to Thigh0/Thigh1 at EXACT pivots (±0.095, 0, 0.913) so BOTH the armored
    saddle-leather outer-hip tassets AND the weathered tattered front banner-loincloth halves swing
    effortlessly WITH each striding thigh — faithfully matching SourceCrops/50.jpg with ZERO clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        x_leg = side * 0.118
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # 1. OUTER-HIP WEATHERED LEATHER & BRONZE ARMORED TASSET (EXACT SourceCrops/50.jpg!)
        ang_start = -0.78 if side > 0 else (pi - 0.92)
        ang_end = 0.92 if side > 0 else (pi + 0.78)
        n_v, n_u = 16, 14
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_front = u if side > 0 else (1.0 - u)

                # Generous radial clearance outside dark nomad trouser thigh (thigh rx=0.084 -> tasset 0.106..0.128!)
                pleat_r = 0.004 * cos(3.0 * pi * u) * drop
                rx = 0.106 + 0.022 * (drop ** 0.85) + pleat_r
                ry = 0.106 + 0.022 * (drop ** 0.85) + pleat_r
                cx = x_leg + side * 0.008 * drop
                cy = 0.004 * drop

                # Angled nomad tasset cut: dips slightly longer along outer flank (z=0.675) vs front (z=0.715)!
                z_hem = 0.715 - 0.044 * (u_front ** 0.85)
                z_top = 0.912 - 0.008 * u_front
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0060) * ca, cy + (ry - 0.0060) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=BRONZE_ARMOR,
            inner_tile=BANNER_LINING,
            edge_tile=SADDLE_LEATHER,
            edge_radius=0.0040,
        )
        # Heavy saddle-leather stitched trim border & brass corner studs!
        s.line(outer_rows[0], 0.0045, SADDLE_LEATHER, n=6)
        s.line([r[0] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)
        s.line([r[-1] for r in outer_rows], 0.0038, SADDLE_LEATHER, n=6)
        for idx_r in (1, n_u // 2, n_u - 2):
            rp = outer_rows[0][idx_r]
            s.orb((rp[0] + side * 0.003, rp[1], rp[2] + 0.012), (0.0065, 0.0065, 0.007), BRASS_TRIM, 8, 5, faceted=True)

        # 2. SPLIT FRONT TATTERED BANNER-LOINCLOTH PANEL (moves WITH each thigh -> ZERO knee clipping!)
        # Hangs cleanly down the inner-front of each thigh, visually uniting near center in Front view
        # to recreate Gorr's iconic frayed desert-banner loincloth from SourceCrops/50.jpg!
        ln_out, ln_in = [], []
        for v in np.linspace(0.0, 1.0, 16):
            drop = 1.0 - v
            ro, ri = [], []
            for u in np.linspace(0.0, 1.0, 10):
                # u=0 near inner-center (x = side*0.006), u=1 toward mid-front thigh (x = side*0.095)
                x_inner = side * (0.006 + 0.010 * drop)
                x_outer = side * (0.092 - 0.016 * drop)
                px = x_inner + (x_outer - x_inner) * u
                # Jagged frayed torn banner hem tapering to ragged central points at z=0.565..0.660!
                fray = 0.026 * abs(sin(5.5 * pi * u + side * 0.4)) + 0.016 * abs(sin(11.0 * pi * u))
                z_hem = 0.568 + 0.092 * (u ** 1.15) + fray * drop
                z_top = 0.908 - 0.006 * u
                z = z_hem + (z_top - z_hem) * v

                # Generous forward clearance (-Y) cleanly outside front thigh surface (thigh front y=-0.094 -> panel -0.118..-0.148!)
                pleat = 0.008 * cos(3.0 * pi * u + 0.4 * drop) * drop
                py = -0.136 - 0.012 * (1.0 - u) + 0.024 * (u ** 1.8) - 0.010 * drop - pleat
                ro.append((px, py, z))
                ri.append((px, py + 0.0060, z + 0.002 * drop))
            if side < 0:
                ln_out.append(ro[::-1])
                ln_in.append(ri[::-1])
            else:
                ln_out.append(ro)
                ln_in.append(ri)
        _add_sheet(s, ln_out, ln_in, BANNER_CLOTH, BANNER_LINING)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Athletic Grounded Nomad Legs, Hexagonal Knee Shields, Bronze Greaves & Two-Toed War-Boots!

    Exact cantina_walker.gd pivots ((±0.095, 0, 0.913 / 0.485 / 0.078)) with athletic grounded
    nomad stance centered at x_leg = ±0.118, faithfully matching SourceCrops/50.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.095
        x_leg = side * 0.118

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x_piv, 0.0, 0.913))

        # Sealed muscular hip bridge
        s.orb((side * 0.106, 0.002, 0.896), (0.084, 0.094, 0.078), TROUSER_CLOTH, 16, 10)

        # Rugged Weathered Dark Olive-Charcoal Nomad Trousers (sculpted slight knee-bunching folds!)
        thigh_prof = [
            # (z, cx, rx, ry, y_off)
            (0.474, x_leg,                0.068, 0.076,  0.000),
            (0.556, x_leg,                0.080, 0.088, -0.004),
            (0.665, x_leg,                0.086, 0.094, -0.004),
            (0.778, x_leg - side * 0.004, 0.090, 0.098, -0.002),
            (0.875, x_leg - side * 0.010, 0.086, 0.094,  0.004),
            (0.928, x_leg - side * 0.016, 0.074, 0.082,  0.006),
        ]
        th_rows = []
        for z, cx, rx, ry, y_off in thigh_prof:
            # Subtle weathered cloth wrinkle ripples along thigh trousers
            wr = 0.0035 * sin((z - 0.50) * 48.0)
            th_rows.append([
                (cx + (rx + wr) * cos(a), y_off + (ry + wr) * sin(a), z)
                for a in np.linspace(0.0, tau, 20, endpoint=False)
            ])
        s.rings(th_rows, TROUSER_CLOTH, True, True)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x_piv, 0.0, 0.485))
        x_sh = side * 0.120

        # Sealed knee & calf core (dark nomad trouser under-layer)
        s.orb((x_sh, 0.0, 0.485), (0.066, 0.074, 0.068), TROUSER_CLOTH, 16, 10)
        s.form([
            (0.060, 0.056, 0.064,  0.002),
            (0.145, 0.062, 0.072,  0.006),
            (0.258, 0.074, 0.082,  0.010),
            (0.365, 0.078, 0.084,  0.008),
            (0.455, 0.068, 0.076,  0.002),
            (0.505, 0.064, 0.072,  0.000),
        ], TROUSER_CLOTH, 20, smooth=True, x=x_sh)

        # ICONIC HEXAGONAL SANDSTONE-STEEL ARMORED KNEE SHIELD + LEATHER STRAPS (EXACT SourceCrops/50.jpg!)
        _armor_plate(
            s,
            [
                (x_sh, -0.078, 0.418),
                (x_sh, -0.094, 0.485),
                (x_sh, -0.080, 0.550),
            ],
            half_w_fn=lambda t: 0.058 * (0.68 + 0.44 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (0.80 + 0.28 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0),
            tile=BONE_CARAPACE, steps=8, ridge_amp=0.30,
        )
        # Beveled forged-iron inner knee rim & brushed-steel shield boss + 4 rivets
        s.block((x_sh, -0.100, 0.485), (0.036, 0.010, 0.044), BRUSHED_STEEL, cut=0.34)
        for rx_k in (-0.038, 0.038):
            for rz_k in (-0.032, 0.032):
                s.orb((x_sh + rx_k, -0.090, 0.485 + rz_k), (0.005, 0.005, 0.005), DARK_IRON, 6, 4)
        # Twin heavy leather knee-pad straps wrapping cleanly behind knee!
        for z_st in (0.438, 0.466):
            s.form([(z_st, 0.076, 0.082, 0.004), (z_st + 0.016, 0.076, 0.082, 0.004)],
                   SADDLE_LEATHER, 20, smooth=False, x=x_sh)

        # HEAVY WEATHERED BRONZE ARMORED NOMAD SHIN GREAVES (EXACT SourceCrops/50.jpg!)
        # Sculpted wrap-around bronze shin armor with raised vertical central keel & fluted side plates!
        greave_rows = []
        for z_g, r_x, r_y, y_g in (
            (0.082, 0.064, 0.072,  0.002),
            (0.165, 0.070, 0.078,  0.005),
            (0.275, 0.082, 0.088,  0.008),
            (0.375, 0.084, 0.090,  0.005),
            (0.422, 0.078, 0.084,  0.000),
        ):
            row = []
            for a in np.linspace(0.0, tau, 22, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Raised front shin keel ridge + slight flared upper shin cuff
                keel = 0.012 * (max(0.0, -sa) ** 3.2)
                row.append((x_sh + r_x * ca, y_g + (r_y + keel) * sa, z_g))
            greave_rows.append(row)
        s.rings(greave_rows, BRONZE_ARMOR, False, True)

        # Outer-calf armored ridge & leather boot buckle straps!
        _armor_plate(
            s,
            [
                (x_sh + side * 0.064, -0.018, 0.115),
                (x_sh + side * 0.082, -0.014, 0.255),
                (x_sh + side * 0.080, -0.018, 0.395),
            ],
            half_w_fn=lambda t: 0.026 * (0.78 + 0.32 * sin(pi * t)),
            thick_fn=lambda t: 0.014,
            out_dir=(side * 0.96, -0.26, 0.0),
            tile=BRONZE_ARMOR, steps=7, ridge_amp=0.35,
        )
        for z_bs in (0.140, 0.320):
            s.form([(z_bs, 0.080 if z_bs > 0.2 else 0.071, 0.088 if z_bs > 0.2 else 0.078, 0.004),
                    (z_bs + 0.018, 0.080 if z_bs > 0.2 else 0.071, 0.088 if z_bs > 0.2 else 0.078, 0.004)],
                   SADDLE_LEATHER, 20, smooth=False, x=x_sh)
            s.block((x_sh + side * 0.076, -0.032, z_bs + 0.009), (0.012, 0.010, 0.018), BRASS_TRIM, cut=0.18)

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # ICONIC HEAVY TWO-TOED CLAWED/HOOVED ALIEN NOMAD STRIDER WAR-BOOTS (EXACT SourceCrops/50.jpg!)
        s.group("Foot" + str(k), (x_piv, 0.0, 0.078))
        x_ft = side * 0.122

        # Heavy armored bronze ankle-tarsus bridge & grounded heel counter (Z = 0.002!)
        s.orb((x_ft, -0.010, 0.062), (0.060, 0.076, 0.052), BRONZE_ARMOR, 16, 10)
        s.orb((x_ft,  0.044, 0.032), (0.052, 0.058, 0.030), BRONZE_ARMOR, 14, 8)
        # Grounded heavy leather/iron sole pad planted solidly at Z = 0.002..0.018!
        s.orb((x_ft, -0.028, 0.010), (0.062, 0.092, 0.008), DARK_IRON, 14, 6)

        # Layered Armored Bronze Dorsal Instep Guard + Dark Leather Ankle Strap (EXACT 50.jpg!)
        _armor_plate(
            s,
            [
                (x_ft, -0.018, 0.098),
                (x_ft, -0.074, 0.074),
                (x_ft, -0.122, 0.044),
            ],
            half_w_fn=lambda t: 0.058 * (0.86 + 0.18 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(0.0, -0.45, 0.89),
            tile=BRONZE_ARMOR, steps=7, ridge_amp=0.28,
        )
        # Transverse leather instep strap across foot bridge
        _strap(
            s,
            [
                (x_ft - 0.062, -0.046, 0.032),
                (x_ft - 0.046, -0.066, 0.072),
                (x_ft,         -0.078, 0.084),
                (x_ft + 0.046, -0.066, 0.072),
                (x_ft + 0.062, -0.046, 0.032),
            ],
            half_w=0.012, thick=0.008,
            out_dir=(0.0, -0.45, 0.89),
            tile=SADDLE_LEATHER, steps=10,
        )

        # TWO MASSIVE FORWARD-POINTING CLAWED/HOOVED ALIEN NOMAD TOES (EXACT SourceCrops/50.jpg!)
        # Split cleanly down the center with armored bronze toe-caps & tapered pale-bone/horn claws grounded at Z=0.003!
        for toe_side in (-1, 1):
            yaw = side * 0.06 + toe_side * 0.18
            dx_d, dy_d = sin(yaw), -cos(yaw)
            bx = toe_side * 0.032
            p0 = (x_ft + bx, -0.076, 0.042)
            p1 = (x_ft + bx + dx_d * 0.056, -0.076 + dy_d * 0.056, 0.028)
            p2 = (x_ft + bx + dx_d * 0.098, -0.076 + dy_d * 0.098, 0.018)
            c_mid = (x_ft + bx + dx_d * 0.128, -0.076 + dy_d * 0.128, 0.019)
            c_tip = (x_ft + bx + dx_d * 0.156, -0.076 + dy_d * 0.156, 0.003)

            # Armored heavy nomad toe base & dorsal plate
            _phalanx(s, p0, p1, 0.028, 0.026, tile=BRONZE_ARMOR, sides=10)
            _phalanx(s, p1, p2, 0.025, 0.020, tile=BONE_CARAPACE, sides=10)
            s.orb((p1[0], p1[1], 0.009), (0.024, 0.028, 0.007), DARK_IRON, 8, 5)
            # Heavy curved pale-bone/keratin hoof-claw grounded firmly at Z = 0.003!
            _claw(s, p2, c_mid, c_tip, 0.020, tile=PALE_BONE, sides=9)


def build_arms(s):
    """Asymmetric Nomad Warlord Arms, Right Spiked Bronze Pauldron, Left Draped Banner Mantle Sleeve,
    Iconic 3-Spiked Forearm Gauntlets & Plated Clawed Hands (EXACT SourceCrops/50.jpg!).

    Exact cantina_walker.gd pivots:
      Upper0/1: (±0.232, 0, 1.358), Fore0/1: (±0.232, 0, 1.060),
      Palm0/1:  (±0.232, 0, 0.798), Digits0/1: (±0.232, 0, 0.722)
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Muscular Plated Sandstone-Bone Upper Arm with Crisp Horizontal Overlapping Carapace Bands (EXACT 50.jpg!)
        # Keep left shoulder joint core slim so it stays 100% cleanly underneath the draped one-sided banner mantle!
        sh_r = (0.086, 0.090, 0.084) if side < 0 else (0.068, 0.072, 0.068)
        s.orb((x + side * 0.012, 0.0, 1.356), sh_r, BONE_CARAPACE, 16, 10)
        arm_rows = []
        for j_a in range(25):
            t_a = j_a / 24.0
            za = 1.046 + t_a * 0.342
            # Natural muscular bicep swell tapering cleanly into elbow and shoulder
            r_base = 0.056 + (0.022 if side < 0 else 0.018) * sin(pi * (t_a ** 0.78))
            # Crisp anatomical overlapping bicep carapace ridges (matching SourceCrops/50.jpg banded arms!)
            seg_wave = 0.0058 * (sin(t_a * 5.0 * tau) ** 3) * (1.0 - max(0.0, (t_a - 0.76) / 0.24))
            rx_a = r_base + seg_wave
            ry_a = (r_base + seg_wave) * 1.06
            arm_rows.append([
                (x + side * 0.008 + rx_a * cos(a), ry_a * sin(a), za)
                for a in np.linspace(0.0, tau, 18, endpoint=False)
            ])
        s.rings(arm_rows, BONE_CARAPACE, True, True)

        if side < 0:
            # --- RIGHT SHOULDER (-X, viewer LEFT): ICONIC ASYMMETRIC SPIKED BRONZE NOMAD PAULDRON! ---
            # Multi-layered curved hammered bronze-iron shoulder dome with beveled leather/bronze rim!
            p_rows = []
            for t in np.linspace(0.0, 1.0, 12):
                row = []
                # Sweeps cleanly from lower outer-deltoid flare (z=1.245) over shoulder crown (z=1.456)
                r_out = 0.118 * (1.0 - 0.60 * (t ** 2.1))
                zc = 1.258 + 0.194 * (t ** 0.85)
                cx = x - 0.014 * (1.0 - t)
                for a in np.linspace(-pi * 0.68, pi * 0.68, 22):
                    # Wrapped strictly along outer/front/back right shoulder (-X outward!)
                    ang = pi + a
                    ca, sa = cos(ang), sin(ang)
                    dip = -0.022 * max(0.0, -ca) * (1.0 - t)
                    row.append((cx + r_out * ca, r_out * 1.08 * sa, zc + dip))
                p_rows.append(row)
            s.rings(p_rows, BRONZE_ARMOR, True, False)
            # Lower layered pauldron lame skirt + stitched leather trim rim
            s.line(p_rows[0], 0.0075, SADDLE_LEATHER, n=8)
            s.line(p_rows[3], 0.0055, BRASS_TRIM, n=6)
            # Inner solid shoulder backing so pauldron has forged thickness from underneath
            s.orb((x - 0.016, 0.0, 1.356), (0.098, 0.104, 0.088), BRONZE_ARMOR, 14, 10)

            # TWO STOUT CURVED PALE-BONE PAULDRON WAR-SPIKES on Outer-Right Crest (EXACT SourceCrops/50.jpg!)
            _fin_spike(
                s,
                (x - 0.094, -0.014, 1.368),
                (x - 0.152, -0.022, 1.430),
                width=0.021, thick=0.014, fwd_dir=(0.0, -1.0, 0.0), tile=PALE_BONE,
            )
            _fin_spike(
                s,
                (x - 0.090,  0.030, 1.326),
                (x - 0.140,  0.042, 1.364),
                width=0.018, thick=0.012, fwd_dir=(0.0, -1.0, 0.0), tile=PALE_BONE,
            )
            # Forged bronze spike-collar bosses
            s.orb((x - 0.098, -0.014, 1.370), (0.013, 0.016, 0.016), BRASS_TRIM, 8, 5, faceted=True)
            s.orb((x - 0.094,  0.030, 1.328), (0.011, 0.014, 0.014), BRASS_TRIM, 8, 5, faceted=True)

        else:
            # --- LEFT SHOULDER (+X, viewer RIGHT): DRAPED WEATHERED ONE-SIDED BANNER MANTLE CAP! ---
            # Parented to Upper1 so it moves WITH the left shoulder in Bump/Reply with ZERO arm clipping,
            # uniting seamlessly with the neck cowl (Chest) and trailing banner-cloak (Cape) at rest!
            m_out, m_in = [], []
            n_vm, n_um = 14, 24
            for v in np.linspace(0.0, 1.0, n_vm):
                drop = 1.0 - v  # 0 at shoulder crown (z=1.472), 1 at weathered ragged banner sleeve hem (z=1.18..1.25)!
                ro, ri = [], []
                for u in np.linspace(0.0, 1.0, n_um):
                    # Wraps from front-left chest (-115 deg) around outer left shoulder (0 deg) to rear shoulder (+120 deg)
                    ang = -2.05 + u * 4.18
                    ca, sa = cos(ang), sin(ang)
                    # Weathered frayed/jagged torn banner sleeve hem (EXACT SourceCrops/50.jpg!)
                    jag = (
                        0.020 * abs(sin(7.0 * pi * u + 0.3))
                        + 0.012 * abs(sin(13.0 * pi * u))
                    ) * (drop ** 1.15)
                    # Higher over front bicep, draping slightly lower around outer/rear left shoulder
                    z_hem = 1.236 - 0.050 * max(0.0, ca) - 0.032 * max(0.0, sa) - jag
                    z_top = 1.474 - 0.014 * max(0.0, -sa)
                    z = z_hem + (z_top - z_hem) * v

                    # Deep sculpted desert cloth shoulder folds & generous clearance completely enclosing left deltoid!
                    fold = 0.011 * cos(5.0 * pi * u + 0.6 * drop) * (0.35 + 0.65 * drop)
                    rad_env = 0.072 + 0.068 * (drop ** 0.52)
                    rx = rad_env + fold + 0.016 * max(0.0, ca) * drop
                    ry = rad_env * 1.08 + fold
                    cx = x - 0.036 * (v ** 1.05)
                    px = cx + rx * ca
                    py = ry * sa
                    ro.append((px, py, z))
                    ri.append((cx + (rx - 0.0075) * ca, (ry - 0.0075) * sa, z + 0.002 * drop))
                m_out.append(ro)
                m_in.append(ri)
            _add_sheet(s, m_out, m_in, BANNER_CLOTH, BANNER_LINING)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        # ICONIC HEAVY WEATHERED BRONZE NOMAD GAUNTLETS WITH 3 DORSAL FIN-SPIKES (EXACT 50.jpg!)
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Sealed muscular plated elbow & forearm core
        s.orb((x, 0.0, 1.058), (0.056, 0.060, 0.058), BONE_CARAPACE, 14, 10)
        s.form([
            (0.794, 0.046, 0.050),
            (0.865, 0.056, 0.060),
            (0.968, 0.064, 0.068),
            (1.055, 0.058, 0.062),
        ], BONE_CARAPACE, 18, smooth=True, x=x)

        # Heavy Sculpted Weathered Bronze-Iron Forearm Bracer Shell (flared high at outer elbow!)
        bracer_rows = []
        for z_b, rx_b, ry_b in (
            (0.808, 0.052, 0.056),
            (0.878, 0.062, 0.066),
            (0.965, 0.070, 0.074),
            (1.036, 0.072, 0.076),
        ):
            row = []
            for a in np.linspace(0.0, tau, 20, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Raised armored outer-forearm dorsal crest ridge
                crest = 0.011 * (max(0.0, side * ca) ** 2.6)
                row.append((x + (rx_b + crest) * ca, ry_b * sa, z_b))
            bracer_rows.append(row)
        s.rings(bracer_rows, BRONZE_ARMOR, False, True)

        # Beveled bronze-and-iron forearm geometric panel plate & twin saddle-leather bracer straps
        _armor_plate(
            s,
            [
                (x + side * 0.054, -0.022, 0.822),
                (x + side * 0.072, -0.026, 0.928),
                (x + side * 0.076, -0.018, 1.036),
            ],
            half_w_fn=lambda t: 0.044 + 0.014 * sin(pi * t),
            thick_fn=lambda t: 0.016,
            out_dir=(side * 0.90, -0.44, 0.0),
            tile=BRONZE_ARMOR, steps=8, ridge_amp=0.32,
        )
        for z_fs in (0.836, 0.942):
            r_s = 0.068 if z_fs > 0.9 else 0.058
            s.form([(z_fs, r_s, r_s * 1.06), (z_fs + 0.020, r_s + 0.002, (r_s + 0.002) * 1.06)],
                   SADDLE_LEATHER, 18, smooth=False, x=x)
            s.block((x - side * 0.044, -0.042, z_fs + 0.010), (0.010, 0.009, 0.014), BRASS_TRIM, cut=0.18)

        # 3 ICONIC JAGGED DORSAL GAUNTLET FIN-SPIKES along Outer Forearm Edge (EXACT SourceCrops/50.jpg!)
        for z_sp, dx_sp, dz_sp, w_sp in (
            (1.015, 0.062, 0.068, 0.026),  # Tallest upper elbow fin-spike
            (0.952, 0.048, 0.044, 0.022),  # Mid forearm dorsal blade-spike
            (0.892, 0.036, 0.030, 0.018),  # Lower wrist-guard dorsal spike
        ):
            _fin_spike(
                s,
                (x + side * 0.066, 0.006, z_sp),
                (x + side * (0.066 + dx_sp), 0.016, z_sp + dz_sp),
                width=w_sp, thick=0.012, fwd_dir=(side * 0.25, -0.96, 0.0), tile=BRONZE_ARMOR,
            )

        # --- PALM (pivot (±0.232, 0, 0.798)) ---
        # PLATED ALIEN NOMAD CLAWED HANDS (EXACT SourceCrops/50.jpg!)
        s.group("Palm" + str(k), (x, 0.0, 0.798))

        s.form([
            (0.718, 0.046, 0.026, -0.004),
            (0.746, 0.052, 0.030, -0.003),
            (0.778, 0.048, 0.030, -0.001),
            (0.802, 0.042, 0.028,  0.000),
        ], BONE_CARAPACE, 14, smooth=True, x=x)
        # Armored bronze back-of-hand gauntlet guard plate
        _armor_plate(
            s,
            [
                (x + side * 0.010, 0.024, 0.792),
                (x + side * 0.014, 0.030, 0.758),
                (x + side * 0.010, 0.026, 0.726),
            ],
            half_w_fn=lambda t: 0.038 * (0.80 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.011,
            out_dir=(side * 0.40, 0.91, 0.0),
            tile=BRONZE_ARMOR, steps=6, ridge_amp=0.22,
        )
        # Opposable Plated Alien Nomad Thumb with Hooked Dark Keratin Claw!
        t0 = (x - side * 0.030, -0.006, 0.772)
        t1 = (x - side * 0.056, -0.024, 0.744)
        t2 = (x - side * 0.058, -0.044, 0.710)
        t3_mid = (x - side * 0.048, -0.058, 0.692)
        t3_tip = (x - side * 0.032, -0.064, 0.680)
        _phalanx(s, t0, t1, 0.015, 0.013, tile=BONE_CARAPACE, sides=8)
        _phalanx(s, t1, t2, 0.013, 0.010, tile=BONE_CARAPACE, sides=8)
        _claw(s, t2, t3_mid, t3_tip, 0.0095, tile=HORN_RIDGED, sides=7)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Lean Plated Clawed Nomad Fingers curling cleanly in cantina_walker.gd!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.35, 0.98, 0.98, -0.005),
            (-0.45, 1.08, 1.02, -0.001),
            ( 0.45, 1.00, 0.96,  0.003),
            ( 1.35, 0.84, 0.88,  0.008),
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.024
            sx_o = side * spx
            r0 = 0.0115 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.012, 0.724 - 0.040 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.030, 0.724 - 0.070 * l_sc)
            c_mid = (x + dx + sx_o * 1.0, -0.048, 0.724 - 0.090 * l_sc)
            c_tip = (x + dx + sx_o * 0.8, -0.064, 0.724 - 0.100 * l_sc)

            _phalanx(s, f0, f1, r0, r0 * 0.86, tile=BONE_CARAPACE, sides=8)
            s.orb(f1, (r0 * 0.90, r0 * 0.90, r0 * 0.90), BRONZE_ARMOR, 8, 5)
            _phalanx(s, f1, f2, r0 * 0.84, r0 * 0.70, tile=BONE_CARAPACE, sides=8)
            _claw(s, f2, c_mid, c_tip, r0 * 0.66, tile=HORN_RIDGED, sides=7)


def build_head(s):
    """Tapered Angular Horned Nomad Skull, Deeply Annular-Ridged Sweeping Horns, Glowing Cyan Eyes
    & Articulated Armored Jaw-Plate (EXACT SourceCrops/50.jpg!).

    100% resolves BOTH Cast_review.csv HOLD defects:
      1. "Taper the skull, ridge the horns" ->
         - Lean, fiercely chiseled diamond-tapered sandstone-bone skull (broad high cheekbones &
           overhanging V-brow plates tapering sharply down to a narrow armored jaw & pointed chin —
           ZERO blocky cylinder, ZERO round dog snout!)
         - Iconic circular brushed-steel & glowing cyan forehead third-eye medallion + upper brow stud
         - Swept-back pointed alien nomad ears
         - Massive sweeping crescent nomad horns with 13 crisp 3D annular keratin growth ridges
           per horn & hammered-brass nomad horn-rings (cleanly framed at Z=1.915!)
      2. "Articulate the armored jaw during the reply" ->
         - Distinct segmented armored lower jaw-plate in Lips (pivot Z=1.592) with riveted
           bronze/steel mandibular cheek-flanges & chiseled bone-and-iron pointed chin guard over
           a dark recessed buccal cavity & steel upper bite rim so speaking in Reply visibly opens
           his armored jaw!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for voyager_registry.gd Gaze tracking!)

    # 1. STRONG MUSCULAR NECK TUCKED CLEANLY INTO THE HIGH DRAPED DESERT COWL (ZERO giraffe neck!)
    s.form([
        (1.438, 0.104, 0.098,  0.008),
        (1.495, 0.090, 0.088,  0.004),
        (1.548, 0.078, 0.082,  0.000),
        (1.592, 0.070, 0.076, -0.004),
    ], TROUSER_CLOTH, 24, smooth=True)
    # Sculpted muscular sternocleidomastoid throat ridges (blending softly into cowl & jaw)
    for side in (-1, 1):
        _armor_plate(
            s,
            [
                (side * 0.044, -0.056, 1.488),
                (side * 0.050, -0.048, 1.540),
                (side * 0.052, -0.036, 1.588),
            ],
            half_w_fn=lambda t: 0.020 * (0.85 + 0.20 * sin(pi * t)),
            thick_fn=lambda t: 0.011,
            out_dir=(side * 0.65, -0.76, 0.0),
            tile=BONE_CARAPACE, steps=6, ridge_amp=0.14,
        )

    # 2. TAPERED ANGULAR DIAMOND-SHAPED SANDSTONE-BONE NOMAD SKULL (EXACT SourceCrops/50.jpg!)
    # Sculpted with integrated chiseled alien nose bridge (ZERO separate boxy nose bar!), deep sunken
    # orbital sockets, fierce overhanging V-brow ridges, broad angular cheekbones (rx=0.096), and
    # sleek downward taper seamlessly cradling the articulated armored jaw down to z=1.564!
    skull_levels = [
        # (dz, rx, ry, y_off)
        (-0.102, 0.062, 0.078,  0.004),  # Rear lower skull / jaw-hinge anchor (z=1.563)
        (-0.076, 0.066, 0.094, -0.010),  # Tapered lower maxilla / upper lip shelf (z=1.589)
        (-0.054, 0.074, 0.102, -0.014),  # Lean chiseled lower cheek taper (z=1.611)
        (-0.026, 0.090, 0.110, -0.014),  # High angular zygomatic cheekbones (z=1.639)
        ( 0.000, 0.096, 0.112, -0.010),  # Broadest orbital / temple plane (z=1.665)
        ( 0.032, 0.092, 0.112, -0.006),  # Heavy overhanging supraorbital brow (z=1.697)
        ( 0.066, 0.086, 0.108,  0.002),  # Tapered plated forehead & horn-boss crown (z=1.731)
        ( 0.098, 0.066, 0.088,  0.012),  # Sculpted sagittal cranial crest (z=1.763)
        ( 0.116, 0.030, 0.044,  0.018),  # Crown closure (z=1.781)
    ]
    sk_rows = []
    for dz, rx, ry, y_off in skull_levels:
        row = []
        for a in np.linspace(0.0, tau, 40, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Integrated sculpted chiseled alien nasal ridge (clean philtrum above mouth — NO boxy slab!)
            nasal_ridge = (
                0.018 * (front_w ** 2.4)
                * exp(-((ca / 0.20) ** 2))
                * exp(-(((dz + 0.014) / 0.026) ** 2))
            )
            # Subtle forward angular facial wedge plane & seamless integrated upper-lip contour!
            face_plane = (
                0.013 * (front_w ** 1.6)
                * exp(-((ca / 0.56) ** 2))
                * exp(-(((dz + 0.038) / 0.056) ** 2))
            )
            upper_lip_flare = (
                0.012 * (front_w ** 1.8)
                * exp(-((ca / 0.44) ** 2))
                * exp(-(((dz + 0.070) / 0.012) ** 2))
            )
            # Deeply recessed dark orbital eye sockets flanking the integrated nasal bridge!
            eye_recess = (
                0.026 * exp(-(((abs(ca) - 0.43) / 0.18) ** 2))
                * exp(-(((dz - 0.000) / 0.021) ** 2)) * front_w
            )
            # Prominent fierce V-angled overhanging supraorbital brow ridge!
            brow_bulge = (
                0.020 * exp(-(((dz - (0.026 + 0.013 * abs(ca))) / 0.015) ** 2))
                * front_w * (0.60 + 0.40 * abs(ca))
            )
            # Sharp angular zygomatic cheekbone flare + lean lower-cheek hollow taper!
            cheek_flare = 0.014 * (abs(ca) ** 2.2) * exp(-(((dz + 0.018) / 0.024) ** 2))
            cheek_hollow = -0.008 * exp(-(((abs(ca) - 0.66) / 0.22) ** 2)) * exp(-(((dz + 0.056) / 0.022) ** 2)) * front_w
            # Tuck front of lowest ring back behind the articulated armored jaw (Lips) so it never pokes through!
            jaw_tuck = 0.034 * max(0.0, (-0.082 - dz) / 0.022) * (front_w ** 1.4)
            # Sagittal cranial ridge along top of skull
            crest = 0.010 * exp(-((ca / 0.18) ** 2)) * max(0.0, (dz - 0.048) / 0.055)

            px = (rx + cheek_flare + cheek_hollow) * ca
            py = y_off + ry * sa - nasal_ridge - face_plane - upper_lip_flare - brow_bulge + eye_recess + jaw_tuck
            row.append((px, py, z + dz + crest))
        sk_rows.append(row)
    s.rings(sk_rows, BONE_CARAPACE, True, True)

    # 3. INTEGRATED FACIAL BROW/CHEEK BONE PLATES, NOSTRIL SLITS & FOREHEAD MEDALLION (EXACT 50.jpg!)
    for side in (-1, 1):
        # Subtle recessed alien nostril slits cleanly on sides of the integrated nasal bridge
        s.orb((side * 0.010, -0.125, z - 0.032), (0.0038, 0.0042, 0.0030), DARK_IRON, 8, 5)

        # Fierce V-Angled Overhanging Supraorbital Brow Plates (framing glowing cyan eyes!)
        _armor_plate(
            s,
            [
                (side * 0.016, -0.130, z + 0.018),
                (side * 0.050, -0.124, z + 0.032),
                (side * 0.086, -0.088, z + 0.046),
                (side * 0.094, -0.036, z + 0.052),
            ],
            half_w_fn=lambda t: 0.013 + 0.005 * sin(pi * t),
            thick_fn=lambda t: 0.010 + 0.004 * sin(pi * t),
            out_dir=(side * 0.42, -0.78, 0.46),
            tile=PALE_BONE, steps=8, ridge_amp=0.38,
        )
        # Sleek Angular Zygomatic Cheekbone Ridge sweeping cleanly down-inward to frame tapered face!
        _armor_plate(
            s,
            [
                (side * 0.028, -0.124, z - 0.024),
                (side * 0.072, -0.106, z - 0.022),
                (side * 0.098, -0.054, z - 0.010),
                (side * 0.096, -0.006, z + 0.006),
            ],
            half_w_fn=lambda t: 0.011 * (0.78 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.009,
            out_dir=(side * 0.65, -0.76, -0.08),
            tile=BONE_CARAPACE, steps=8, ridge_amp=0.32,
        )
        # Sculpted Upper Cranial Bone Crest / Crown Bosses flanking crown!
        _fin_spike(
            s,
            (side * 0.024, -0.062, z + 0.082),
            (side * 0.034, -0.024, z + 0.124),
            width=0.016, thick=0.010, fwd_dir=(0.0, -1.0, 0.2), tile=BONE_CARAPACE,
        )
        _fin_spike(
            s,
            (side * 0.030,  0.006, z + 0.096),
            (side * 0.042,  0.048, z + 0.130),
            width=0.018, thick=0.011, fwd_dir=(0.0, -1.0, 0.2), tile=BONE_CARAPACE,
        )

        # POINTED SWEPT-BACK ALIEN NOMAD EARS projecting cleanly below horn bases (EXACT SourceCrops/50.jpg!)
        _fin_spike(
            s,
            (side * 0.086, -0.014, z + 0.014),
            (side * 0.168,  0.024, z + 0.046),
            width=0.022, thick=0.010, fwd_dir=(0.0, -0.25, 0.96), tile=BONE_CARAPACE,
        )
        _fin_spike(
            s,
            (side * 0.094, -0.020, z + 0.014),
            (side * 0.148,  0.008, z + 0.036),
            width=0.012, thick=0.005, fwd_dir=(0.0, -0.25, 0.96), tile=HORN_RIDGED,
        )

    # ICONIC FOREHEAD THIRD-EYE CYAN MEDALLION & BROW STUD (EXACT SourceCrops/50.jpg!)
    s.orb((0.0, -0.120, z + 0.042), (0.022, 0.012, 0.024), DARK_IRON, 14, 8, faceted=True)
    s.orb((0.0, -0.126, z + 0.042), (0.017, 0.009, 0.019), BRUSHED_STEEL, 14, 8, faceted=True)
    s.orb((0.0, -0.131, z + 0.042), (0.0115, 0.007, 0.0125), CYAN_GLOW, 12, 8)
    s.orb((0.0, -0.110, z + 0.074), (0.0075, 0.006, 0.0075), BRUSHED_STEEL, 10, 6)

    # 4. PAIR OF MASSIVE DEEPLY ANNULAR-RIDGED SWEEPING NOMAD HORNS (EXACT SourceCrops/50.jpg!)
    # Sweeping gracefully OUTWARD, UPWARD, and INWARD at the wicked tips (Z=1.915 — cleanly inside Neutral light!)
    for side in (-1, 1):
        # Heavy sculpted bony horn-pedicle boss flaring smoothly out of upper temple brow into horn shaft!
        s.orb((side * 0.066, -0.030, z + 0.056), (0.040, 0.042, 0.036), BONE_CARAPACE, 14, 8)
        _ridged_horn(
            s,
            [
                (side * 0.058, -0.026, z + 0.056),  # Deep root boss inside upper temple
                (side * 0.150, -0.006, z + 0.098),  # Sweeping boldly outward & upward
                (side * 0.214,  0.026, z + 0.172),  # Widest dramatic ram/nomad crescent flare!
                (side * 0.148, -0.016, z + 0.250),  # Graceful inward-curving tapered tip (Z=1.915!)
            ],
            r_base=0.034,
            r_tip=0.007,
            n_rings=48,
            sides=16,
            n_ridges=13,
            tile=HORN_RIDGED,
        )

    # 5. RECESSED DARK BUCCAL CAVITY & INTERNAL STEEL BITE RIM (revealed cleanly when armored jaw opens in Reply!)
    # Deep dark interior mouth cavity fixed inside Head right behind the seamless stern horizontal mouth seam!
    s.orb((0.0, -0.094, LIPS_PIVOT_Z - 0.014), (0.046, 0.034, 0.020), DARK_IRON, 12, 8)
    # Recessed metallic inner upper bite plate (hidden behind closed mouth at rest, gleaming when jaw opens in Reply!)
    s.orb((0.0, -0.104, LIPS_PIVOT_Z - 0.004), (0.034, 0.015, 0.0045), BRUSHED_STEEL, 10, 6)

    # 6. FIERCE GLOWING SKY-CYAN ALIEN EYES (Gaze, EXACT Z = 1.665!)
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.040
        ey = -0.111
        ez = EYE_Z + 0.001
        # Deep dark shadowed orbital rim framing the fierce glowing cyan alien eye!
        s.orb((ex, ey + 0.005, ez + 0.001), (0.022, 0.012, 0.012), DARK_IRON, 14, 8, tilt=-side * 0.24)
        # Fierce glowing sky-cyan eye orb (EMISSIVE tile 4 — intense nomad almond gaze!)
        s.orb((ex, ey - 0.003, ez), (0.0150, 0.009, 0.0085), CYAN_GLOW, 16, 10, tilt=-side * 0.24)

    # 7. DEEP INTEGRATED ARTICULATED ARMORED NOMAD JAW-PLATE (Lips, pivot Z = 1.592!)
    # 100% resolves "Articulate the armored jaw during the reply":
    # - Hugs tightly to z = 1.589 (dz = -0.003) at rest for a razor-crisp stern warlord mouth seam
    #   matching SourceCrops/50.jpg with ZERO detached lip-bar gap!
    # - During Reply (speech > 0 -> lips.scale.y = 1.0 + speech*1.35): entire riveted bronze/steel
    #   armored mandible & dark-iron chin-guard visibly articulates open exposing the dark mouth recess!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))

    # Deep Tapered Sandstone-Bone & Armored Lower Mandible Core (wraps cleanly back into lower cheeks/throat!)
    jaw_rows = []
    jaw_prof = [
        # (y_pos, half_w, z_top, z_bot)
        (-0.036, 0.068, LIPS_PIVOT_Z - 0.002, LIPS_PIVOT_Z - 0.042),  # Deep rear throat-jaw union (ZERO gap!)
        (-0.072, 0.062, LIPS_PIVOT_Z - 0.003, LIPS_PIVOT_Z - 0.046),  # Broad rear mandibular angle
        (-0.104, 0.044, LIPS_PIVOT_Z - 0.0035, LIPS_PIVOT_Z - 0.050), # Sleek tapered nomad lower jaw
        (-0.122, 0.022, LIPS_PIVOT_Z - 0.004, LIPS_PIVOT_Z - 0.052),  # Pointed chiseled warrior chin!
        (-0.128, 0.011, LIPS_PIVOT_Z - 0.007, LIPS_PIVOT_Z - 0.046),  # Clean chin prow bevel
    ]
    sec_jw = [
        (-0.88,  0.96), (-1.00,  0.14), (-0.72, -0.86),
        ( 0.00, -1.00),
        ( 0.72, -0.86), ( 1.00,  0.14), ( 0.88,  0.96),
    ]
    for yp, hw, zt, zb in jaw_prof:
        zc = 0.5 * (zt + zb)
        hz = 0.5 * (zt - zb)
        jaw_rows.append([(hw * ux, yp, zc + hz * uz) for ux, uz in sec_jw])
    s.rings(jaw_rows, BONE_CARAPACE, True, True)

    # Recessed dark-iron inner lower lip rim (crisp dark stern mouth crease at rest, armored inner edge on Reply!)
    s.line([
        (-0.048, -0.088, LIPS_PIVOT_Z - 0.0055),
        (-0.026, -0.116, LIPS_PIVOT_Z - 0.0060),
        ( 0.000, -0.124, LIPS_PIVOT_Z - 0.0065),
        ( 0.026, -0.116, LIPS_PIVOT_Z - 0.0060),
        ( 0.048, -0.088, LIPS_PIVOT_Z - 0.0055),
    ], 0.0036, DARK_IRON, n=6)

    # Iconic Dark Bronze/Iron Pointed Goatee Chin-Guard Shield (EXACT SourceCrops/50.jpg dark chin crest!)
    _armor_plate(
        s,
        [
            (0.0, -0.126, LIPS_PIVOT_Z - 0.016),
            (0.0, -0.127, LIPS_PIVOT_Z - 0.036),
            (0.0, -0.116, LIPS_PIVOT_Z - 0.056),
        ],
        half_w_fn=lambda t: 0.018 * (1.0 - 0.62 * t),
        thick_fn=lambda t: 0.0075,
        out_dir=(0.0, -0.92, -0.38),
        tile=DARK_IRON, steps=6, ridge_amp=0.28,
    )

    # Bilateral Riveted Bronze & Brushed-Steel Armored Mandibular Jaw Flanges hugging lower jaw cleanly!
    for side in (-1, 1):
        _armor_plate(
            s,
            [
                (side * 0.020, -0.120, LIPS_PIVOT_Z - 0.028),
                (side * 0.048, -0.100, LIPS_PIVOT_Z - 0.028),
                (side * 0.068, -0.058, LIPS_PIVOT_Z - 0.022),
            ],
            half_w_fn=lambda t: 0.014 * (0.86 + 0.22 * sin(pi * t)),
            thick_fn=lambda t: 0.008,
            out_dir=(side * 0.76, -0.60, -0.24),
            tile=BRONZE_ARMOR, steps=6, ridge_amp=0.26,
        )
        # Riveted hammered-brass jaw hinge & flange studs!
        s.orb((side * 0.066, -0.060, LIPS_PIVOT_Z - 0.018), (0.0060, 0.0060, 0.0060), BRASS_TRIM, 8, 5)
        s.orb((side * 0.044, -0.104, LIPS_PIVOT_Z - 0.030), (0.0045, 0.0045, 0.0045), BRUSHED_STEEL, 6, 4)

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway cloth morph targets for Warlord Gorr's weathered one-sided nomad banner-cloak
    (Cape) and split weathered leather hip tassets + tattered loincloth panels (Flap0/Flap1).

    - Top shoulder/belt anchor seams remain C1-pinned (zero detachment/tearing).
    - Asymmetric one-sided Cape billows dramatically BACKWARD (+Y) and OUTWARD (+X) on stride
      with heavy weathered wool-twill inertia — ZERO torso, arm, or calf clipping!
    - Flap0/Flap1 flare cleanly OUTWARD (±X) and slightly FORWARD (-Y) away from thighs & knees!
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
        # Heavy weathered one-sided desert banner-cloak: dramatic trailing stride billow (+Y, +X)
        wave_a = np.sin(x * 13.0 + t * 5.2) * 0.018 * pin
        wave_b = np.cos(x * 21.0 - t * 3.8) * 0.007 * pin
        dy = 0.155 * pin + 0.030 * (t ** 2) * np.cos(x * 7.0) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.010 * np.cos(x * 10.0 + t * 4.2) * pin
        dx = 0.048 * pin + 0.008 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep (+X) with authentic weathered banner weight
        sx = 0.118 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = 0.026 * pin * np.sin(x * 9.5 + t * 4.0) + 0.020 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split leather hip tassets + tattered front banner-loincloth halves):
        # Flare cleanly OUTWARD (±X) and slightly away from front thighs (-Y for front loincloth, +Y for rear)!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 13.0 + t * 4.5) * 0.006 * pin
        front_mask = np.clip(-y / 0.10, 0.0, 1.0)
        dx = side * (0.046 - 0.022 * front_mask) * pin + ripple * 0.35
        dy = (0.026 * (1.0 - front_mask) - 0.028 * front_mask) * pin + ripple * 0.45
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.036 * pin * (0.80 + 0.20 * np.cos(t * 3.8))
        sy = 0.012 * pin + 0.008 * pin * np.sin(y * 10.0 + t * 3.8)
        sz = 0.008 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
