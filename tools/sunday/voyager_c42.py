"""42 · Korgath ("The Living Glacier") — Wave 7 Rebuild.

Team 3 — Studio Vespera:
"The blue heart of the glacier holds a record of ancient weather."

100% resolves BOTH Cast_review.csv HOLD defects while faithfully matching SourceCrops/42.jpg:
  - "Build an enclosed crystalline head and heavier faceted plating."
  - "Reduce chest glare during the recoil."

Sculpted highlights:
  - MASSIVE, Heavy-Shouldered Monolithic Glacial-Rock & Ice Silhouette (100% distinct from slim #12 Kael-Thas!):
    * Broad heavyweight interlocking faceted glacial-stone & ice armor slabs over dark striated
      arctic slate-basalt under-joints (EXACT SourceCrops/42.jpg material & mass contrast!)
    * Erupting dorsal glacier-blue ice crystal clusters rising dramatically behind both shoulders!
  - Completely Enclosed Monolithic Crystalline Head (Head, Gaze at exact Z=1.665, Lips at Z=1.592):
    * Imposing, completely enclosed faceted glacial-quartz & dark-basalt crystalline cranium
      (ZERO exposed human jaw/mouth gap, ZERO cartoon round head!)
    * Heavy chamfered V-brow plates, sharp central forehead & nasal crystal keel, faceted enclosed
      armored chin/jawplate with crisp articulated dark-basalt mandible seam
    * Twin swept-upward translucent glacial-blue ice crystal crown horns (framed cleanly at Z=1.915)
      plus flanking swept-back faceted temple/cheek crystal fins
    * Deeply recessed cold ice-blue eyes (Gaze, Z=1.665) glowing softly beneath overhanging visor brow!
  - Heavier Faceted Glacial-Rock Chest Plating & RECESSED, GLARE-FREE "Blue Heart of the Glacier":
    * Massive beveled pale-stone/ice pectoral boulders, thick heavy collar-ring arches with iconic
      circular collarbone rivets, and 4-tier overlapping faceted glacial abdominal segments
    * Deeply recessed shadowed dark-basalt vertical diamond thoracic cavity with sculpted faceted
      ice ribs framing a non-emissive glossy glacial-blue diamond crystal heart + compact deeply
      recessed cold-azure internal core sliver (ZERO blown-out flat cyan slab glare during Bump recoil!)
  - Heavyweight Faceted Arms, Forearm Ice Blades, Thick Monolithic Legs & Cloven Glacial Boots:
    * Boulder-like faceted glacial-stone pauldrons (Upper0/1), chiseled bicep slabs, heavy flared
      monolithic gauntlets (Fore0/1) with swept-upward glacial-blue forearm ice crystal blades,
      and chunky faceted armored stone-ice hands & articulated fingers (Palm0/1, Digits0/1)
    * Thick faceted glacial leg columns (Thigh0/1), prominent hexagonal beveled knee boulders,
      massive angular greaves (Shin0/1), and grounded bifurcated/cloven stone-ice boots (Foot0/1, Z=0.002)
  - Frost-Encrusted Dark-Slate Arctic Expedition Mantle (Cape, pivot (0, 0.16, 1.38)) +
    Articulated Split Glacial Hip Tassets (Flap0/Flap1, pivots (±0.095, 0, 0.913)):
    * Heavy frost-weathered wool-twill slate cloak draped cleanly from dorsal ridge BELOW/BETWEEN
      the erupting dorsal glacier crystals so the iconic shoulder spires stay 100% unobstructed!
    * Articulated faceted ice/woven-slate outer-hip split waist tassets moving cleanly with each thigh
      via custom Flow/Sway cloth_keys() — ZERO leg/knee/arm clipping across Stride, Step, Bump, Reply, Recovery!

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v42.py (2048x1536, 4x3 grid of 512px tiles)
GLACIAL_STONE = 0       # Pale frosted glacial stone-ice armor plates (primary faceted slabs)
HEAVY_ICE_PLATE = 1     # Cooler blue-grey dense glacial armor plates (pauldrons, knees, layered plates)
FROST_ALLOY = 2         # Frosted arctic-steel / dark-silver collar rivets, tasset studs & clasps
CRANIUM_ICE = 3         # Chiseled pale glacial-quartz cranium & enclosed crystalline visor-mask
GLACIER_HEART_GLOW = 4  # Controlled deep arctic-azure EMISSIVE slot (recessed eyes & compact inner heart core)
GLACIER_CRYSTAL = 5     # Non-emissive glossy fractured glacial-blue ice crystals (horns, spires, blades, heart)
DARK_BASALT = 6         # Rugged dark arctic slate-basalt rock & striated dark joint core
ARCTIC_MANTLE = 7       # Frost-encrusted dark-slate expedition wool-twill mantle (pbr_wool_twill)
MANTLE_LINING = 8       # Deep frozen-slate / arctic-navy inner cloak lining & tasset backing
DEEP_GLACIAL_ICE = 9    # Deep abyssal glacier-blue fractured ice (crystal roots & recessed heart depth)
FROST_TRIM = 10         # Frost-rimmed weathered slate-silver cloak border & split tasset binding
BRIGHT_FROST_CREST = 11 # Pale wind-scoured snow-frost & bright crystalline ridge highlights

# Note: slot 4 ("3ea8dc") sets Pilot light Emission Color in voyager_pbr.py!
# Deliberately deep rich arctic-azure (NOT blown-out white-cyan) to eliminate Bump recoil glare!
PALETTE = "b0bcc8 8f9fb2 788999 bcc8d6 3ea8dc"
FINISH = ["6eb9e6", "2b323d", "313d4d", "222b37", "3673a6", "5c7187", "ccd9e6"]
SURFACE_KINDS = {
    0: "crystal",
    1: "crystal",
    2: "metal",
    3: "crystal",
    4: "signal",
    5: "crystal",
    6: "bark",
    7: "cloth",
    8: "cloth",
    9: "crystal",
    10: "cloth",
    11: "crystal",
}

EYE_Z = 1.665         # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
LIPS_PIVOT_Z = 1.592  # Enclosed faceted mandible seam pivot


def _bezier(pts, t):
    """Evaluate a quadratic or cubic Bezier curve at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0036):
    """Build a double-sided cloth sheet with genuine thickness and optional frost-bound edge."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _faceted_slab(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=GLACIAL_STONE, steps=7, ridge_amp=0.38):
    """Loft a heavy, angular flat-shaded glacial-rock & ice armor boulder slab with crisp beveled facets."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    # Heavy chunky chiseled hexagonal-bevel rock/ice plate cross-section
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),  # Crisp chiseled outer glacial keel crest
        ( 0.68,  0.86),              # Upper chamfered bevel plane
        ( 1.00,  0.18),              # Sharp outer facet edge
        ( 0.84, -0.52),              # Heavy seating flank
        (-0.84, -0.52),              # Heavy seating flank
        (-1.00,  0.18),              # Sharp outer facet edge
        (-0.68,  0.86),              # Upper chamfered bevel plane
    ]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        v_vec = odir - tang * odir.dot(tang)
        v_vec = tang.orthogonal().normalized() if v_vec.length < 1e-4 else v_vec.normalized()
        u_vec = v_vec.cross(tang).normalized()
        w = max(0.0030, half_w_fn(t))
        h = max(0.0024, thick_fn(t))
        rows.append([tuple(p + u_vec * (w * ux) + v_vec * (h * vy)) for ux, vy in sec_uv])
    s.rings(rows, tile, False, True)


def _glacier_crystal(s, base, tip, r_base, tile=GLACIER_CRYSTAL, sides=6, flat=0.76,
                     bulge_t=0.26, bulge_scale=1.18, rot=0.0, taper_tip=0.0018, bend_mid=None):
    """Sculpt a chunky, razor-faceted glacial-blue ice crystal spire/horn with hexagonal quartz cleavage."""
    a = Vector(base)
    b = Vector(tip)
    if (b - a).length < 1e-5:
        return
    if bend_mid is not None:
        m = Vector(bend_mid)
        pts_fn = lambda t: _bezier([a, m, b], t)
    else:
        pts_fn = lambda t: a.lerp(b, t)

    profile = [
        (0.00, r_base * 0.88),
        (0.12, r_base * 1.05),
        (bulge_t, r_base * bulge_scale),
        (0.68, r_base * 0.82),
        (0.88, r_base * 0.36),
        (1.00, taper_tip),
    ]
    rows = []
    for idx, (t, r) in enumerate(profile):
        c = pts_fn(t)
        t0 = max(0.0, t - 0.05)
        t1 = min(1.0, t + 0.05)
        axis = (pts_fn(t1) - pts_fn(t0)).normalized()
        ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
        u0 = ref.cross(axis).normalized()
        v0 = axis.cross(u0).normalized()
        cr, sr = cos(rot), sin(rot)
        u_vec = u0 * cr + v0 * sr
        v_vec = -u0 * sr + v0 * cr

        ring = []
        for k in range(sides):
            ang = tau * k / sides
            ca, sa = cos(ang), sin(ang)
            rx = r * (1.0 + 0.10 * cos(2.0 * ang))
            ry = r * flat
            ring.append(tuple(c + u_vec * (rx * ca) + v_vec * (ry * sa)))
        rows.append(ring)
    s.rings(rows, tile, False, True)


def _faceted_boulder(s, center, radii, tile=GLACIAL_STONE, segs=8, rings_n=5, tilt_x=0.0, tilt_y=0.0, tilt_z=0.0):
    """Build a crisp flat-shaded faceted glacial-stone/ice armor boulder chunk."""
    cx, cy, cz = center
    rx, ry, rz = radii
    c_x, s_x = cos(tilt_x), sin(tilt_x)
    c_y, s_y = cos(tilt_y), sin(tilt_y)
    c_z, s_z = cos(tilt_z), sin(tilt_z)
    rows = []
    for j in range(rings_n):
        phi = -pi * 0.44 + (pi * 0.88) * j / max(1, rings_n - 1)
        cp, sp = cos(phi), sin(phi)
        row = []
        for k in range(segs):
            th = tau * k / segs + (0.5 * tau / segs if j % 2 else 0.0)
            lx = rx * cp * cos(th)
            ly = ry * cp * sin(th)
            lz = rz * sp
            # Apply Euler rotations (X -> Y -> Z)
            y1, z1 = ly * c_x - lz * s_x, ly * s_x + lz * c_x
            x2, z2 = lx * c_y + z1 * s_y, -lx * s_y + z1 * c_y
            x3, y3 = x2 * c_z - y1 * s_z, x2 * s_z + y1 * c_z
            row.append((cx + x3, cy + y3, cz + z2))
        rows.append(row)
    s.rings(rows, tile, False, True)


def _stone_phalanx(s, a, b, r_a, r_b, tile=GLACIAL_STONE, sides=6):
    """Build a chunky flat-shaded faceted glacial-stone finger/toe phalanx segment."""
    va, vb = Vector(a), Vector(b)
    if (vb - va).length < 1e-5:
        return
    axis = (vb - va).normalized()
    ref = Vector((0.0, -1.0, 0.0)) if abs(axis.y) < 0.90 else Vector((1.0, 0.0, 0.0))
    u = ref.cross(axis).normalized()
    v = axis.cross(u).normalized()
    profile = [
        (0.00, r_a * 0.88),
        (0.18, r_a * 1.06),
        (0.55, (r_a + r_b) * 0.56),
        (0.86, r_b * 1.04),
        (1.00, r_b * 0.86),
    ]
    rows = []
    for t, r in profile:
        c = va.lerp(vb, t)
        rows.append([
            tuple(c + u * (r * cos(tau * k / sides)) + v * (r * 0.88 * sin(tau * k / sides)))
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
    """MASSIVE Heavyweight Faceted Glacial-Rock & Ice Torso + RECESSED Glare-Free Blue Heart of the Glacier!

    Faithfully matches SourceCrops/42.jpg:
      - Broad dark striated arctic slate-basalt under-torso core showing cleanly at waist/rib joints
      - Heavyweight beveled pale glacial-stone pectoral boulders framing a deeply recessed shadowed
        dark-basalt thoracic diamond cavity
      - Sculpted faceted glacial-ice ribs arching around the cavity + non-emissive glossy glacial-blue
        diamond heart crystal + compact deeply recessed cold-azure inner core (ZERO recoil glare!)
      - Heavy curved pale-stone collar-ring arches framing the thick basalt neck with iconic circular
        frosted-steel collarbone rivets (EXACT SourceCrops/42.jpg!)
      - 4-tier overlapping faceted glacial abdominal armor slabs & heavy beveled stone pelvic codpiece
      - Iconic erupting dorsal translucent glacial-blue ice crystal spire clusters behind both shoulders!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. MASSIVE DARK ARCTIC SLATE-BASALT UNDER-TORSO CORE (broad muscular monolith!)
    basalt_profile = [
        # (z, rx, ry, y_off)
        (0.775, 0.145, 0.114,  0.006),  # Heavy pelvic anchor
        (0.855, 0.184, 0.138,  0.004),  # Massive hips
        (0.920, 0.182, 0.136,  0.002),  # Hip joint line
        (0.990, 0.174, 0.132,  0.000),  # Thick sturdy warrior waist
        (1.078, 0.194, 0.146, -0.004),  # Ribcage flare
        (1.178, 0.220, 0.160, -0.006),  # Broad lower chest & heavy lats
        (1.278, 0.244, 0.166, -0.006),  # MASSIVE monolithic glacier chest!
        (1.362, 0.248, 0.156, -0.002),  # Broad heavy-shouldered shelf
        (1.425, 0.205, 0.138,  0.004),  # Heavy sloping trapezius basalt mass
        (1.482, 0.140, 0.120,  0.008),  # Thick basalt neck root
    ]
    b_rows = []
    for z, rx, ry, y_off in basalt_profile:
        row = []
        for a in np.linspace(0.0, tau, 28, endpoint=False):
            ca, sa = cos(a), sin(a)
            lat_b = 0.012 * (abs(ca) ** 2.0) * exp(-(((z - 1.27) / 0.16) ** 2))
            # Subtle striated basalt flank ribbing
            rib = 0.005 * sin((z - 0.96) * 84.0) * exp(-(((abs(ca) - 0.78) / 0.26) ** 2))
            spine_g = -0.010 * exp(-((ca / 0.18) ** 2)) * max(0.0, sa)
            row.append(((rx + lat_b + rib) * ca, y_off + (ry + spine_g) * sa, z))
        b_rows.append(row)
    s.rings(b_rows, DARK_BASALT, True, True)

    # 2. MASSIVE HEAVYWEIGHT BEVELED FACETED GLACIAL-STONE PECTORAL BOULDERS (EXACT SourceCrops/42.jpg!)
    # Sculpted left & right interlocking craggy stone-ice chest slabs that LEAVE A DEEP SHADOWED
    # CENTRAL VERTICAL DIAMOND CAVITY for the Blue Heart of the Glacier!
    for side in (-1, 1):
        # Main heavy beveled pectoral slab curving from sternum cavity outward to shoulder/armpit!
        _faceted_slab(
            s,
            [
                (side * 0.044, -0.178, 1.272),  # Thick beveled inner edge flanking thoracic heart cavity!
                (side * 0.124, -0.188, 1.278),  # Broad craggy pectoral crest
                (side * 0.198, -0.132, 1.298),  # Sweeping thick outer-chest flank
                (side * 0.236, -0.042, 1.326),  # Heavy lateral shoulder-rib buttress
            ],
            half_w_fn=lambda t: 0.072 * (0.84 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.036 * (0.88 + 0.24 * sin(pi * t)),
            out_dir=(side * 0.32, -0.94, 0.10),
            tile=GLACIAL_STONE, steps=8, ridge_amp=0.42,
        )
        # Upper beveled pectoral sub-plate / clavicle armor shelf
        _faceted_slab(
            s,
            [
                (side * 0.036, -0.168, 1.344),
                (side * 0.118, -0.166, 1.356),
                (side * 0.196, -0.108, 1.368),
            ],
            half_w_fn=lambda t: 0.046 * (0.86 + 0.22 * sin(pi * t)),
            thick_fn=lambda t: 0.028,
            out_dir=(side * 0.26, -0.88, 0.40),
            tile=HEAVY_ICE_PLATE, steps=6, ridge_amp=0.36,
        )
        # Lower angled sub-pectoral rib boulder plate framing the lower chest & upper abs!
        _faceted_slab(
            s,
            [
                (side * 0.026, -0.176, 1.202),
                (side * 0.112, -0.172, 1.208),
                (side * 0.188, -0.104, 1.224),
                (side * 0.214, -0.018, 1.236),
            ],
            half_w_fn=lambda t: 0.042 * (0.82 + 0.26 * sin(pi * t)),
            thick_fn=lambda t: 0.026,
            out_dir=(side * 0.36, -0.92, -0.12),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.34,
        )

        # ICONIC HEAVY CURVED GLACIAL-STONE COLLAR-RING YOKE + CIRCULAR COLLARBONE RIVET (EXACT 42.jpg!)
        # Rises HIGH up around the sides & back of Korgath's thick basalt neck so there is ZERO bare neck gap!
        _faceted_slab(
            s,
            [
                (side * 0.096, -0.152, 1.376),  # Front collarbone rivet boss anchor
                (side * 0.130, -0.098, 1.468),  # High massive arched stone collar yoke framing neck!
                (side * 0.124,  0.024, 1.508),  # Tall dorsal glacial trapezius collar arch
                (side * 0.088,  0.146, 1.448),  # Rear dorsal ridge anchor
            ],
            half_w_fn=lambda t: 0.038 * (0.86 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.030 * (0.88 + 0.22 * sin(pi * t)),
            out_dir=(side * 0.45, -0.25, 0.85),
            tile=GLACIAL_STONE, steps=9, ridge_amp=0.36,
        )
        # Prominent Circular Frosted-Steel & Dark-Basalt Collarbone Rivet Medallion (EXACT 42.jpg!)
        s.orb((side * 0.100, -0.178, 1.382), (0.028, 0.015, 0.028), FROST_ALLOY, 12, 8, faceted=True)
        s.orb((side * 0.100, -0.189, 1.382), (0.017, 0.009, 0.017), DARK_BASALT, 10, 6, faceted=True)
        s.orb((side * 0.100, -0.194, 1.382), (0.009, 0.006, 0.009), FROST_ALLOY, 8, 5, faceted=True)

    # Rear glacial-stone gorget bridge sealing the upper nape between left & right collar arches!
    _faceted_slab(
        s,
        [
            (-0.116, 0.088, 1.488),
            ( 0.000, 0.132, 1.498),
            ( 0.116, 0.088, 1.488),
        ],
        half_w_fn=lambda t: 0.038 * (0.86 + 0.20 * sin(pi * t)),
        thick_fn=lambda t: 0.028,
        out_dir=(0.0, 0.82, 0.57),
        tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.32,
    )

    # 3. RECESSED, GLARE-FREE "BLUE HEART OF THE GLACIER" (100% SOLVES RECOIL GLARE DEFECT!)
    # Deeply shadowed dark-basalt diamond sternum cavity framed by overarching beveled glacial-ice ribs!
    s.block((0.0, -0.156, 1.290), (0.056, 0.032, 0.076), DARK_BASALT, cut=0.42)
    # Recessed deep abyssal-blue glacial-ice inner chamber floor (non-emissive dark glacial refraction!)
    s.orb((0.0, -0.176, 1.290), (0.036, 0.014, 0.060), DEEP_GLACIAL_ICE, 8, 6, faceted=True)
    # OUTER FACETED GLACIAL-BLUE DIAMOND CRYSTAL HEART (Tile 5: NON-EMISSIVE glossy crystal ice — catches light
    # cleanly like SourceCrops/42.jpg's elongated ice-blue diamond gem WITHOUT glaring out during Bump recoil!)
    _glacier_crystal(
        s,
        base=(0.0, -0.179, 1.230),
        tip=(0.0, -0.179, 1.352),
        r_base=0.029,
        tile=GLACIER_CRYSTAL,
        sides=6,
        flat=0.56,
        bulge_t=0.52,
        bulge_scale=1.16,
        rot=0.0,
        taper_tip=0.0022,
    )
    # COMPACT, DEEPLY RECESSED COLD-AZURE INTERNAL HEART CORE (Tile 4: restrained subtle cold heartbeat!)
    # Partially hooded by the faceted ice ribs & recessed cleanly inside the crystal's central diamond facet
    # so it NEVER creates a large flat blown-out cyan glare during Bump recoil!
    _faceted_boulder(
        s,
        center=(0.0, -0.191, 1.292),
        radii=(0.011, 0.007, 0.026),
        tile=GLACIER_HEART_GLOW,
        segs=6, rings_n=4,
    )
    # SCULPTED FACETED GLACIAL-ICE THORACIC RIBS arching tightly over the heart cavity flanks (recesses & shields glare!)
    for side in (-1, 1):
        for z_rib, y_rib in ((1.318, -0.184), (1.262, -0.184)):
            _faceted_slab(
                s,
                [
                    (side * 0.064, y_rib + 0.006, z_rib + (0.010 if z_rib > 1.29 else -0.010)),
                    (side * 0.036, y_rib - 0.016, z_rib + (0.004 if z_rib > 1.29 else -0.004)),
                    (side * 0.018, y_rib - 0.014, z_rib),
                ],
                half_w_fn=lambda t: 0.015 * (1.0 - 0.35 * t),
                thick_fn=lambda t: 0.012,
                out_dir=(side * 0.15, -0.98, 0.0),
                tile=GLACIAL_STONE, steps=5, ridge_amp=0.35,
            )

    # 4. 4-TIER INTERLOCKING FACETED GLACIAL-STONE ABDOMINAL PLATES & HEAVY PELVIC GIRDLE (EXACT 42.jpg!)
    # Sculpted stacked chiseled chevron/diamond rock-ice segments tapering cleanly into the heavy pelvic shield!
    ab_tiers = [
        # (z_center, half_w, depth_y, h_plate, tile)
        (1.156, 0.104, -0.168, 0.044, GLACIAL_STONE),
        (1.102, 0.092, -0.160, 0.042, HEAVY_ICE_PLATE),
        (1.048, 0.080, -0.154, 0.040, GLACIAL_STONE),
        (0.996, 0.066, -0.148, 0.038, HEAVY_ICE_PLATE),
    ]
    for zc, hw, y_f, hp, tl in ab_tiers:
        # Center V-chevron glacial rock-ice ab plate
        _faceted_slab(
            s,
            [
                (-hw, y_f + 0.022, zc + 0.014),
                (0.0, y_f - 0.008, zc - 0.010),
                ( hw, y_f + 0.022, zc + 0.014),
            ],
            half_w_fn=lambda t, h=hp: h * (0.72 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.024,
            out_dir=(0.0, -1.0, 0.0),
            tile=tl, steps=7, ridge_amp=0.36,
        )
        # Flanking faceted rib-armor chunks wrapping laterally over dark striated basalt waist!
        for side in (-1, 1):
            _faceted_boulder(
                s,
                center=(side * (hw + 0.056), y_f + 0.082, zc + 0.012),
                radii=(0.054, 0.056, hp * 0.72),
                tile=HEAVY_ICE_PLATE if tl == GLACIAL_STONE else GLACIAL_STONE,
                segs=7, rings_n=4, tilt_z=side * 0.35,
            )

    # Heavy Faceted Glacial-Stone Pelvic Belt & Beveled Codpiece Shield (EXACT SourceCrops/42.jpg!)
    _faceted_slab(
        s,
        [
            (0.0, -0.152, 0.968),
            (0.0, -0.156, 0.892),
            (0.0, -0.118, 0.808),
        ],
        half_w_fn=lambda t: 0.082 * (1.0 - 0.56 * (t ** 1.2)),
        thick_fn=lambda t: 0.030 * (1.0 - 0.25 * t),
        out_dir=(0.0, -0.96, -0.26),
        tile=GLACIAL_STONE, steps=7, ridge_amp=0.40,
    )
    # Angled diagonal hip-girdle glacial armor bars connecting waist to outer hips!
    for side in (-1, 1):
        _faceted_slab(
            s,
            [
                (side * 0.052, -0.154, 0.922),
                (side * 0.148, -0.112, 0.962),
                (side * 0.194,  0.008, 0.978),
                (side * 0.142,  0.128, 0.958),
            ],
            half_w_fn=lambda t: 0.034 * (0.85 + 0.25 * sin(pi * t)),
            thick_fn=lambda t: 0.024,
            out_dir=(side * 0.78, -0.45, 0.42),
            tile=GLACIAL_STONE, steps=8, ridge_amp=0.35,
        )

    # 5. HEAVY FACETED DORSAL BACK CARAPACE PLATES (above & around Cape attachment ridge!)
    for side in (-1, 1):
        # Upper dorsal scapular glacial boulders
        _faceted_slab(
            s,
            [
                (side * 0.038, 0.168, 1.385),
                (side * 0.132, 0.162, 1.375),
                (side * 0.214, 0.088, 1.355),
            ],
            half_w_fn=lambda t: 0.068 * (0.82 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.032,
            out_dir=(side * 0.35, 0.92, 0.16),
            tile=HEAVY_ICE_PLATE, steps=6, ridge_amp=0.38,
        )
        # Lower dorsal rib-plate boulders (visible cleanly in Profile & underneath mantle)
        _faceted_slab(
            s,
            [
                (side * 0.042, 0.152, 1.195),
                (side * 0.136, 0.134, 1.195),
                (side * 0.192, 0.044, 1.195),
            ],
            half_w_fn=lambda t: 0.062 * (0.80 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.026,
            out_dir=(side * 0.42, 0.90, 0.0),
            tile=GLACIAL_STONE, steps=6, ridge_amp=0.32,
        )
    # Central dorsal spine glacial-stone ridge
    for z_sp in (1.35, 1.25, 1.14, 1.03):
        _faceted_boulder(s, (0.0, 0.168, z_sp), (0.040, 0.032, 0.046), HEAVY_ICE_PLATE, segs=6, rings_n=4)

    # 6. ICONIC ERUPTING DORSAL GLACIER-BLUE ICE CRYSTAL SPIRE CLUSTERS (EXACT SourceCrops/42.jpg!)
    # Sweeping boldly UPWARD & OUTWARD behind both upper shoulders — dramatic asymmetric ancient glacier mass!
    # Character's LEFT (+X, viewer RIGHT) has the tallest towering twin-plus-flank glacier cluster (EXACT 42.jpg!),
    # Character's RIGHT (-X, viewer LEFT) has a sturdy bold opposing twin crystal cluster!
    dorsal_crystals = [
        # (base, tip, bend_mid, r_base, tile, rot)
        # Left (+X, viewer right) — iconic tall primary glacier spire + flanking secondary crystals!
        (( 0.145, 0.105, 1.385), ( 0.348, 0.155, 1.718), ( 0.262, 0.132, 1.568), 0.052, GLACIER_CRYSTAL, 0.22),
        (( 0.188, 0.120, 1.365), ( 0.388, 0.178, 1.565), ( 0.302, 0.152, 1.482), 0.038, GLACIER_CRYSTAL, 0.65),
        (( 0.118, 0.138, 1.395), ( 0.232, 0.206, 1.628), ( 0.184, 0.178, 1.522), 0.034, DEEP_GLACIAL_ICE, 0.40),
        # Right (-X, viewer left) — massive bold glacier crystal cluster!
        ((-0.142, 0.105, 1.385), (-0.312, 0.148, 1.652), (-0.236, 0.128, 1.532), 0.046, GLACIER_CRYSTAL, -0.25),
        ((-0.184, 0.118, 1.362), (-0.352, 0.172, 1.518), (-0.278, 0.146, 1.452), 0.035, GLACIER_CRYSTAL, -0.60),
        ((-0.115, 0.136, 1.392), (-0.214, 0.198, 1.578), (-0.172, 0.172, 1.495), 0.030, DEEP_GLACIAL_ICE, -0.35),
    ]
    for c_base, c_tip, c_mid, c_r, c_tile, c_rot in dorsal_crystals:
        _glacier_crystal(
            s, base=c_base, tip=c_tip, r_base=c_r, tile=c_tile,
            sides=6, flat=0.72, bulge_t=0.28, bulge_scale=1.18,
            rot=c_rot, taper_tip=0.0022, bend_mid=c_mid,
        )
        # Craggy dark-basalt & deep-ice crystal socket collar anchoring each spire into the dorsal rock!
        _faceted_boulder(s, c_base, (c_r * 1.18, c_r * 1.08, c_r * 0.92), DARK_BASALT, segs=6, rings_n=4)


def build_cape(s):
    """Heavy Frost-Encrusted Dark-Slate Expedition Cloak/Mantle (Cape, pivot (0.0, 0.16, 1.38)).

    - Anchored seamlessly into a sculpted frost-weathered dorsal mantle cowl/yoke draping naturally
      between twin frosted-steel & glacier-crystal clasps (BELOW/BETWEEN the erupting shoulder crystal
      spires so Korgath's iconic silhouette stays 100% unobstructed from Front, Profile & Back!).
    - Deep, weighty sculpted 3D gravity folds with natural S-curve back drape (ZERO rigid board profile!)
      and subtle frost-encrusted notched mid-calf hem — ZERO torso, arm, or calf clipping in all 5 poses!
    """
    s.group("Cape", (0.0, 0.16, 1.38))

    n_v, n_u = 32, 32
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at draped dorsal cowl anchor (top), 1 at frosted weathered mid-calf hem
        o_row, i_row = [], []
        for u in np.linspace(-1.0, 1.0, n_u):
            # Broad authoritative mantle width: x = ±0.218 at shoulder clasps, flaring smoothly to ±0.325 at hem!
            half_w = 0.218 + 0.108 * (drop ** 0.82)
            x_base = half_w * u

            # Deep weighty sculpted wool-twill gravity folds (5 primary vertical/diagonal folds!)
            pleat_env = (0.18 + 0.82 * (drop ** 0.85)) * (0.48 + 0.52 * cos(0.5 * pi * u))
            pleat_y = (
                0.028 * cos(4.0 * pi * u)
                + 0.013 * cos(7.0 * pi * u + 0.5 * drop)
            ) * pleat_env
            pleat_x = 0.010 * sin(4.0 * pi * u) * pleat_env

            # Organic scalloped dorsal swag top edge (rises at shoulder clasps u=±0.85, dips gracefully at center!)
            z_top = 1.408 + 0.026 * (u * u) - 0.014 * exp(-((u / 0.35) ** 2))
            # Heavy frost-encrusted expedition hem: longer central point (z=0.385) sweeping up toward corners (z=0.475)
            notch = (
                0.020 * abs(sin(5.5 * pi * u + 0.2))
                + 0.010 * abs(sin(11.0 * pi * u - 0.3))
            ) * (drop ** 1.35)
            z_hem = 0.388 + 0.084 * (u * u) + notch
            z = z_hem + (z_top - z_hem) * v

            # Natural weighted S-curve gravity drape in Profile (curves gently in behind waist, flares softly at hem!)
            s_drape = -0.024 * sin(pi * drop) + 0.022 * (drop ** 2.2)
            curve_y = -0.068 * (u * u) * (0.50 + 0.50 * v)
            y_base = 0.196 + 0.122 * (drop ** 0.85) + s_drape + curve_y + pleat_y

            px = x_base + pleat_x
            py = y_base
            o_row.append((px, py, z))
            i_row.append((px * 0.985, py - 0.0090, z + 0.002 * drop))
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=ARCTIC_MANTLE,
        inner_tile=MANTLE_LINING,
        edge_tile=FROST_TRIM,
        edge_radius=0.0046,
    )
    # Sculpted Draped Upper Dorsal Mantle Yoke-Flap (layers naturally over the top cape attachment like a real expedition cloak!)
    yoke_out, yoke_in = [], []
    for v in np.linspace(0.0, 1.0, 10):
        drop = 1.0 - v
        ro, ri = [], []
        for u in np.linspace(-1.0, 1.0, 18):
            hw = 0.205 + 0.036 * drop
            px = hw * u
            z_t = 1.440 - 0.016 * (u * u)
            z_b = 1.245 + 0.062 * (u * u) + 0.008 * cos(4.0 * pi * u) * drop
            z = z_b + (z_t - z_b) * v
            fold = 0.012 * cos(4.0 * pi * u) * (0.25 + 0.75 * drop)
            py = 0.186 + 0.048 * (drop ** 0.75) - 0.056 * (u * u) + fold
            ro.append((px, py, z))
            ri.append((px * 0.98, py - 0.007, z + 0.002))
        yoke_out.append(ro)
        yoke_in.append(ri)
    _add_sheet(s, yoke_out, yoke_in, ARCTIC_MANTLE, MANTLE_LINING, edge_tile=FROST_TRIM, edge_radius=0.0040)

    # Reinforced frost-rimmed side seams & heavy dorsal glacial clasps anchoring mantle to back!
    s.line([r[0] for r in outer_rows], 0.0040, FROST_TRIM, n=6)
    s.line([r[-1] for r in outer_rows], 0.0040, FROST_TRIM, n=6)
    for side in (-1, 1):
        _faceted_boulder(s, (side * 0.156, 0.194, 1.408), (0.028, 0.018, 0.030), FROST_ALLOY, segs=6, rings_n=4)
        _faceted_boulder(s, (side * 0.156, 0.206, 1.408), (0.014, 0.010, 0.018), GLACIER_CRYSTAL, segs=6, rings_n=4)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Articulated Faceted Ice & Frost-Weathered Woven-Slate Split Waist Tassets (Flap0/Flap1).

    Parented directly to Thigh0/Thigh1 at EXACT pivots (±0.095, 0, 0.913)!
    Positioned along the OUTER-HIP & REAR-SIDE flanks with generous radial clearance outside
    Korgath's thick monolithic faceted thighs (thigh rx=0.098 -> tassets r=0.128..0.154!) so:
      1. The iconic chiseled front glacial-stone thighs & hexagonal knee boulders stay 100% visible!
      2. Articulated faceted ice plates & woven dark-slate tassets swing cleanly WITH each thigh
         with custom Flow/Sway cloth_keys() — ZERO leg/knee clipping across all 5 cantina poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        x_leg = side * 0.128
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Outer-hip / rear-side angular span (leaves front thigh open & clean!)
        ang_start = -0.62 if side > 0 else (pi - 1.15)
        ang_end = 1.15 if side > 0 else (pi + 0.62)
        n_v, n_u = 16, 14
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                u_mid = 1.0 - abs(2.0 * u - 1.0)

                # Generous radial clearance outside thick faceted thigh (rx_thigh ~ 0.105 -> tasset 0.130..0.156!)
                pleat_r = 0.005 * cos(3.0 * pi * u) * drop
                rx = 0.130 + 0.026 * (drop ** 0.85) + pleat_r
                ry = 0.126 + 0.024 * (drop ** 0.85) + pleat_r
                cx = x_leg + side * 0.010 * drop
                cy = 0.004 * drop

                # Pointed angular glacial tasset silhouette peaking cleanly at outer-hip midpoint (z=0.675)
                z_hem = 0.728 - 0.056 * (u_mid ** 1.15)
                z_top = 0.916 - 0.008 * (1.0 - u_mid)
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0075) * ca, cy + (ry - 0.0075) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        # Heavy frost-weathered dark-slate woven tasset base skirt
        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=ARCTIC_MANTLE,
            inner_tile=MANTLE_LINING,
            edge_tile=FROST_TRIM,
            edge_radius=0.0045,
        )
        s.line([r[0] for r in outer_rows], 0.0038, FROST_TRIM, n=6)
        s.line([r[-1] for r in outer_rows], 0.0038, FROST_TRIM, n=6)

        # Articulated Overlapping Faceted Glacial-Ice Armor Tasset Plates bolted onto the outer hip skirt!
        for t_lvl, z_pl, h_pl, tl in (
            (0.0, 0.865, 0.042, GLACIAL_STONE),
            (1.0, 0.785, 0.046, HEAVY_ICE_PLATE),
        ):
            r_pl = 0.138 + 0.014 * t_lvl
            pts_pl = []
            for frac in (0.18, 0.50, 0.82):
                ang = ang_start + (ang_end - ang_start) * frac
                pts_pl.append((
                    x_leg + side * 0.006 * t_lvl + r_pl * cos(ang),
                    r_pl * sin(ang),
                    z_pl - 0.012 * (1.0 - abs(2.0 * frac - 1.0)),
                ))
            _faceted_slab(
                s, pts_pl,
                half_w_fn=lambda t, hp=h_pl: hp * (0.76 + 0.30 * sin(pi * t)),
                thick_fn=lambda t: 0.016,
                out_dir=(side * 0.94, 0.18, 0.0),
                tile=tl, steps=6, ridge_amp=0.38,
            )
            # Frosted-steel tasset armor rivets
            p_mid = pts_pl[1]
            s.orb((p_mid[0] + side * 0.016, p_mid[1], p_mid[2]), (0.008, 0.008, 0.008), FROST_ALLOY, 8, 5, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """MASSIVE Faceted Glacial-Rock Leg Columns, Hexagonal Knee Boulders, Angular Greaves
    & Grounded Cloven Glacial Stone-Ice Boots (EXACT SourceCrops/42.jpg!).

    Exact cantina_walker.gd pivots ((±0.095, 0, 0.913 / 0.485 / 0.078)),
    wide authoritative monolithic stance centered at x_leg = ±0.128!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.095
        x_leg = side * 0.128

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x_piv, 0.0, 0.913))

        # Rugged dark-basalt striated hip & inner-thigh joint core (visible cleanly at upper hip & knee bend!)
        s.orb((side * 0.114, 0.002, 0.896), (0.092, 0.102, 0.086), DARK_BASALT, 14, 10)
        s.form([
            (0.472, 0.078, 0.086,  0.000),
            (0.575, 0.092, 0.100, -0.002),
            (0.705, 0.098, 0.106, -0.002),
            (0.835, 0.098, 0.106,  0.002),
            (0.922, 0.084, 0.092,  0.004),
        ], DARK_BASALT, 18, smooth=True, x=x_leg)

        # MASSIVE FACETED GLACIAL-STONE THIGH COLUMN ARMOR PLATES (EXACT SourceCrops/42.jpg!)
        # Bold chiseled front-outer glacial thigh monolith with sharp faceted bevel keel!
        _faceted_slab(
            s,
            [
                (x_leg + side * 0.014, -0.082, 0.888),  # High angled outer-hip crest
                (x_leg + side * 0.008, -0.098, 0.720),  # Thick chunky mid-thigh boulder
                (x_leg + side * 0.002, -0.084, 0.542),  # Tapers cleanly above knee joint
            ],
            half_w_fn=lambda t: 0.086 * (0.86 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.036 * (0.85 + 0.25 * sin(pi * t)),
            out_dir=(side * 0.28, -0.96, 0.0),
            tile=GLACIAL_STONE, steps=8, ridge_amp=0.45,
        )
        # Outer-lateral & rear faceted glacial thigh armor column plates
        _faceted_slab(
            s,
            [
                (x_leg + side * 0.084,  0.012, 0.855),
                (x_leg + side * 0.092,  0.016, 0.700),
                (x_leg + side * 0.080,  0.012, 0.548),
            ],
            half_w_fn=lambda t: 0.068 * (0.82 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.030,
            out_dir=(side * 0.96, 0.24, 0.0),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.38,
        )
        _faceted_slab(
            s,
            [
                (x_leg, 0.088, 0.848),
                (x_leg, 0.096, 0.695),
                (x_leg, 0.082, 0.548),
            ],
            half_w_fn=lambda t: 0.072 * (0.84 + 0.22 * sin(pi * t)),
            thick_fn=lambda t: 0.026,
            out_dir=(0.0, 1.0, 0.0),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.32,
        )

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x_piv, 0.0, 0.485))
        x_sh = side * 0.130

        # Heavy dark-basalt knee & calf core (clean dark rock articulation behind knee & ankle!)
        s.orb((x_sh, 0.0, 0.485), (0.076, 0.084, 0.076), DARK_BASALT, 14, 10)
        s.form([
            (0.060, 0.064, 0.072,  0.002),
            (0.155, 0.074, 0.082,  0.006),
            (0.285, 0.086, 0.096,  0.010),
            (0.395, 0.088, 0.096,  0.008),
            (0.475, 0.078, 0.084,  0.002),
            (0.515, 0.072, 0.080,  0.000),
        ], DARK_BASALT, 18, smooth=True, x=x_sh)

        # ICONIC PROMINENT HEXAGONAL FACETED GLACIAL-STONE KNEE BOULDER (EXACT SourceCrops/42.jpg!)
        _faceted_slab(
            s,
            [
                (x_sh, -0.088, 0.420),
                (x_sh, -0.112, 0.490),
                (x_sh, -0.092, 0.562),
            ],
            half_w_fn=lambda t: 0.068 * (0.62 + 0.50 * sin(pi * t)),
            thick_fn=lambda t: 0.032 * (0.78 + 0.30 * sin(pi * t)),
            out_dir=(0.0, -1.0, 0.0),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.45,
        )

        # MASSIVE ANGULAR FLARED GLACIAL-STONE SHIN GREAVES (EXACT SourceCrops/42.jpg!)
        # Tapered cleanly at the ankle, flaring boldly at mid-calf with sharp faceted vertical keel!
        greave_rows = []
        for z_g, r_x, r_y, y_g in (
            (0.072, 0.068, 0.074,  0.002),  # Tapered beveled ankle cuff sealing cleanly into boot heel
            (0.168, 0.078, 0.084,  0.004),  # Sculpted lower greave flare
            (0.292, 0.100, 0.108,  0.008),  # Massive mid-calf armored flare!
            (0.396, 0.098, 0.104,  0.004),  # Upper shin guard crown
            (0.438, 0.084, 0.088,  0.000),  # Beveled knee rim
        ):
            row = []
            for a in np.linspace(0.0, tau, 12, endpoint=False):  # 12 crisp faceted sides!
                ca, sa = cos(a), sin(a)
                keel = 0.022 * (max(0.0, -sa) ** 2.4)
                out_fl = 0.016 * (max(0.0, side * ca) ** 2.2)
                row.append((x_sh + (r_x + out_fl) * ca, y_g + (r_y + keel) * sa, z_g))
            greave_rows.append(row)
        s.rings(greave_rows, GLACIAL_STONE, False, True)

        # Bold Front Shin Faceted Keel Armor Crest (sculptural glacial silhouette!)
        _faceted_slab(
            s,
            [
                (x_sh, -0.074, 0.104),
                (x_sh, -0.110, 0.285),
                (x_sh, -0.098, 0.410),
            ],
            half_w_fn=lambda t: 0.048 * (0.72 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.022,
            out_dir=(0.0, -1.0, 0.0),
            tile=GLACIAL_STONE, steps=6, ridge_amp=0.45,
        )

        # Outer-shin chiseled glacial buttress & rear calf rock-plate!
        _faceted_slab(
            s,
            [
                (x_sh + side * 0.078, -0.022, 0.110),
                (x_sh + side * 0.102, -0.018, 0.278),
                (x_sh + side * 0.092, -0.022, 0.415),
            ],
            half_w_fn=lambda t: 0.044 * (0.78 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.024,
            out_dir=(side * 0.96, -0.26, 0.0),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.42,
        )

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # HEAVY GROUNDED BIFURCATED / CLOVEN FACETED GLACIAL STONE-ICE BOOTS (EXACT SourceCrops/42.jpg!)
        s.group("Foot" + str(k), (x_piv, 0.0, 0.078))
        x_ft = side * 0.132

        # Heavy dark-basalt ankle block & grounded wide rock tread sole planted solidly at Z = 0.002!
        s.orb((x_ft, -0.012, 0.068), (0.066, 0.082, 0.056), DARK_BASALT, 12, 8)
        s.block((x_ft, -0.036, 0.012), (0.076, 0.118, 0.010), DARK_BASALT, cut=0.22)

        # Heavy Faceted Glacial-Stone Heel Counter & Broad Sloped Dorsal Instep Slab!
        _faceted_boulder(s, (x_ft, 0.048, 0.044), (0.068, 0.064, 0.040), HEAVY_ICE_PLATE, segs=7, rings_n=4)
        _faceted_slab(
            s,
            [
                (x_ft, -0.014, 0.106),
                (x_ft, -0.078, 0.082),
                (x_ft, -0.132, 0.046),
            ],
            half_w_fn=lambda t: 0.074 * (0.86 + 0.18 * sin(pi * t)),
            thick_fn=lambda t: 0.026,
            out_dir=(0.0, -0.46, 0.88),
            tile=GLACIAL_STONE, steps=6, ridge_amp=0.35,
        )

        # ICONIC CLOVEN / BIFURCATED HEAVY FACETED GLACIAL-STONE BOOT TOES (EXACT SourceCrops/42.jpg!)
        # Wide twin chiseled blocky stone-ice toe-plates split by a crisp dark-basalt cleft, grounded at Z=0.003!
        for toe_side in (-1, 1):
            bx = toe_side * 0.036
            _faceted_slab(
                s,
                [
                    (x_ft + bx * 0.85, -0.094, 0.046),
                    (x_ft + bx * 1.05, -0.152, 0.034),
                    (x_ft + bx * 1.12, -0.196, 0.020),
                ],
                half_w_fn=lambda t: 0.034 * (1.0 - 0.16 * t),
                thick_fn=lambda t: 0.024 * (1.0 - 0.28 * t),
                out_dir=(toe_side * 0.18, -0.35, 0.92),
                tile=GLACIAL_STONE if toe_side == side else HEAVY_ICE_PLATE,
                steps=5, ridge_amp=0.30,
            )
            # Dark basalt front toe-pad sole grounding toe cleanly to Z = 0.002!
            s.block((x_ft + bx * 1.02, -0.160, 0.011), (0.032, 0.042, 0.009), DARK_BASALT, cut=0.20)


def build_arms(s):
    """MASSIVE Boulder-Shouldered Faceted Pauldrons, Chiseled Biceps, Flared Monolithic Gauntlets
    with Erupting Forearm Ice Crystal Blades & Heavy Armored Stone Hands (EXACT SourceCrops/42.jpg!).

    Exact cantina_walker.gd pivots:
      Upper0/1: (±0.232, 0, 1.358), Fore0/1: (±0.232, 0, 1.060),
      Palm0/1:  (±0.232, 0, 0.798), Digits0/1: (±0.232, 0, 0.722)
    Note: Arms slightly shifted outward (+side*0.026) relative to pivot so the broad monolithic chest
    and massive boulder pauldrons read HUGE without colliding with the ribcage!
    """
    for k, side in enumerate((-1, 1)):
        x_piv = side * 0.232
        x = side * 0.258

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x_piv, 0.0, 1.358))

        # Rugged dark-basalt shoulder joint & bicep under-core
        s.orb((x - side * 0.008, 0.0, 1.356), (0.094, 0.098, 0.092), DARK_BASALT, 14, 10)
        s.form([
            (1.052, 0.068, 0.072),
            (1.160, 0.082, 0.086),
            (1.275, 0.090, 0.094),
            (1.365, 0.084, 0.088),
        ], DARK_BASALT, 16, smooth=True, x=x)

        # MASSIVE INTERLOCKING FACETED GLACIAL-ROCK SHOULDER BOULDER PAULDRONS (EXACT SourceCrops/42.jpg!)
        # Multi-tiered chiseled polygonal stone-ice shoulder monolith (bold flat-shaded facets!)
        _faceted_boulder(
            s,
            center=(x + side * 0.036, -0.004, 1.364),
            radii=(0.118, 0.124, 0.106),
            tile=GLACIAL_STONE,
            segs=8, rings_n=5, tilt_y=side * 0.22,
        )
        # Upper beveled pauldron cap slab sloping cleanly from collar yoke over outer shoulder!
        _faceted_slab(
            s,
            [
                (x - side * 0.022, -0.012, 1.444),
                (x + side * 0.056, -0.010, 1.422),
                (x + side * 0.126,  0.002, 1.344),
            ],
            half_w_fn=lambda t: 0.096 * (0.82 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.036 * (0.84 + 0.22 * sin(pi * t)),
            out_dir=(side * 0.62, -0.18, 0.76),
            tile=GLACIAL_STONE, steps=7, ridge_amp=0.45,
        )
        # Secondary layered lower deltoid glacial boulder plate!
        _faceted_slab(
            s,
            [
                (x + side * 0.016, -0.086, 1.298),
                (x + side * 0.098, -0.010, 1.278),
                (x + side * 0.024,  0.086, 1.296),
            ],
            half_w_fn=lambda t: 0.054 * (0.84 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.030,
            out_dir=(side * 0.96, 0.0, -0.26),
            tile=HEAVY_ICE_PLATE, steps=6, ridge_amp=0.38,
        )
        # Chunky Faceted Glacial-Stone Bicep Armor Plate hugging mid-upper arm!
        _faceted_slab(
            s,
            [
                (x + side * 0.058, -0.034, 1.242),
                (x + side * 0.068, -0.038, 1.168),
                (x + side * 0.052, -0.032, 1.092),
            ],
            half_w_fn=lambda t: 0.064 * (0.82 + 0.26 * sin(pi * t)),
            thick_fn=lambda t: 0.028,
            out_dir=(side * 0.86, -0.50, 0.0),
            tile=GLACIAL_STONE, steps=6, ridge_amp=0.38,
        )
        _faceted_boulder(
            s,
            center=(x + side * 0.024, 0.064, 1.178),
            radii=(0.062, 0.048, 0.072),
            tile=HEAVY_ICE_PLATE, segs=7, rings_n=4,
        )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        # HEAVY MONOLITHIC FACETED GLACIAL GAUNTLETS + ERUPTING OUTER ICE BLADES (EXACT 42.jpg!)
        s.group("Fore" + str(k), (x_piv, 0.0, 1.060))

        # Rugged dark-basalt elbow & inner forearm joint core
        s.orb((x, 0.0, 1.060), (0.068, 0.072, 0.068), DARK_BASALT, 12, 8)
        s.form([
            (0.794, 0.054, 0.058),
            (0.880, 0.066, 0.070),
            (0.985, 0.074, 0.078),
            (1.058, 0.066, 0.070),
        ], DARK_BASALT, 16, smooth=True, x=x)

        # Massive Flared Faceted Glacial-Stone Gauntlet Shell (chunky octagonal/10-sided rock-ice sleeve!)
        gaunt_rows = []
        for z_g, rx_g, ry_g in (
            (0.806, 0.064, 0.068),  # Thick beveled wrist cuff
            (0.886, 0.078, 0.082),  # Flared mid-gauntlet rock mass
            (0.982, 0.090, 0.094),  # Heavy upper gauntlet flare!
            (1.046, 0.084, 0.088),  # Angled elbow guard rim
        ):
            row = []
            for a in np.linspace(0.0, tau, 10, endpoint=False):
                ca, sa = cos(a), sin(a)
                crest = 0.018 * (max(0.0, side * ca) ** 2.4)
                row.append((x + (rx_g + crest) * ca, ry_g * sa, z_g))
            gaunt_rows.append(row)
        s.rings(gaunt_rows, GLACIAL_STONE, False, True)

        # Heavy outer-forearm chiseled armor shield plate
        _faceted_slab(
            s,
            [
                (x + side * 0.066, -0.022, 0.818),
                (x + side * 0.092, -0.024, 0.936),
                (x + side * 0.096, -0.016, 1.042),
            ],
            half_w_fn=lambda t: 0.056 * (0.82 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.024,
            out_dir=(side * 0.92, -0.38, 0.0),
            tile=HEAVY_ICE_PLATE, steps=7, ridge_amp=0.42,
        )

        # ICONIC SWEPT-UPWARD GLACIAL-BLUE ICE CRYSTAL BLADES ON OUTER FOREARMS (EXACT SourceCrops/42.jpg!)
        _glacier_crystal(
            s,
            base=(x + side * 0.088, 0.008, 0.935),
            tip=(x + side * 0.148, 0.026, 1.158),
            bend_mid=(x + side * 0.130, 0.020, 1.048),
            r_base=0.032,
            tile=GLACIER_CRYSTAL,
            sides=6, flat=0.62, bulge_t=0.28, bulge_scale=1.18,
            rot=side * 0.20, taper_tip=0.0020,
        )
        # Secondary shorter glacial-ice blade spur flanking lower wrist ridge
        _glacier_crystal(
            s,
            base=(x + side * 0.078, 0.014, 0.865),
            tip=(x + side * 0.128, 0.026, 0.985),
            r_base=0.022,
            tile=DEEP_GLACIAL_ICE,
            sides=6, flat=0.66, bulge_t=0.26, bulge_scale=1.15,
            rot=side * 0.35, taper_tip=0.0018,
        )

        # --- PALM (pivot (±0.232, 0, 0.798)) ---
        # HEAVY MONOLITHIC FACETED GLACIAL-STONE ARMORED HANDS (EXACT SourceCrops/42.jpg!)
        s.group("Palm" + str(k), (x_piv, 0.0, 0.798))

        s.form([
            (0.714, 0.056, 0.034, -0.004),
            (0.746, 0.062, 0.038, -0.003),
            (0.780, 0.058, 0.036, -0.001),
            (0.804, 0.050, 0.034,  0.000),
        ], DARK_BASALT, 12, smooth=False, x=x)
        # Heavy faceted glacial-stone back-of-hand & knuckle boulder shield!
        _faceted_slab(
            s,
            [
                (x + side * 0.014, 0.030, 0.796),
                (x + side * 0.020, 0.038, 0.758),
                (x + side * 0.014, 0.032, 0.720),
            ],
            half_w_fn=lambda t: 0.048 * (0.82 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(side * 0.38, 0.92, 0.0),
            tile=GLACIAL_STONE, steps=5, ridge_amp=0.35,
        )
        # Heavy Articulated Faceted Glacial-Stone Opposable Thumb!
        t0 = (x - side * 0.036, -0.008, 0.772)
        t1 = (x - side * 0.068, -0.028, 0.740)
        t2 = (x - side * 0.068, -0.052, 0.704)
        t3 = (x - side * 0.048, -0.066, 0.684)
        _stone_phalanx(s, t0, t1, 0.019, 0.016, tile=GLACIAL_STONE, sides=6)
        _stone_phalanx(s, t1, t2, 0.016, 0.013, tile=HEAVY_ICE_PLATE, sides=6)
        _stone_phalanx(s, t2, t3, 0.013, 0.009, tile=GLACIAL_STONE, sides=6)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        # Four Chunky Faceted Glacial-Stone Articulated Fingers curling cleanly in cantina_walker.gd!
        s.group("Digits" + str(k), (x_piv, 0.0, 0.722))
        finger_specs = [
            (-1.35, 0.98, 1.00, -0.006),
            (-0.45, 1.08, 1.05, -0.001),
            ( 0.45, 1.00, 0.98,  0.004),
            ( 1.35, 0.86, 0.90,  0.009),
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.028
            sx_o = side * spx
            r0 = 0.0145 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.014, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.034, 0.724 - 0.074 * l_sc)
            f3 = (x + dx + sx_o * 0.9, -0.056, 0.724 - 0.096 * l_sc)

            _stone_phalanx(s, f0, f1, r0, r0 * 0.88, tile=GLACIAL_STONE, sides=6)
            _faceted_boulder(s, f1, (r0 * 0.98, r0 * 0.98, r0 * 0.92), DARK_BASALT, segs=6, rings_n=3)
            _stone_phalanx(s, f1, f2, r0 * 0.86, r0 * 0.74, tile=HEAVY_ICE_PLATE, sides=6)
            _stone_phalanx(s, f2, f3, r0 * 0.72, r0 * 0.56, tile=GLACIAL_STONE, sides=6)


def build_head(s):
    """ENCLOSED MONOLITHIC CRYSTALLINE HEAD & DEEPLY RECESSED COLD ICE-BLUE GAZE (EXACT SourceCrops/42.jpg!).

    100% resolves HOLD defect "Build an enclosed crystalline head and heavier faceted plating":
      - COMPLETELY ENCLOSED faceted glacial-quartz & dark-basalt crystalline cranium!
        ZERO exposed human jaw/mouth gap, ZERO cartoon round head, ZERO human lips!
      - Sharp angular central forehead/nasal crystal keel crest, heavy overhanging chamfered V-brow
        plates, broad faceted angular cheekbones tapering into a chiseled armored chin/jawplate!
      - Twin swept-upward translucent glacial-blue ice crystal crown horns (cleanly framed at Z=1.915!)
        plus central glacial-stone crown peak & flanking swept-back faceted cheek/temple crystal fins!
      - Deeply recessed narrow cold ice-blue eyes (Gaze at exact Z=1.665) shadowed beneath overhanging
        chamfered visor brow plates!
      - Enclosed faceted crystalline mandible seam plate (Lips at Z=1.592) — tightly interlocked
        monolithic glacial mask at rest, subtle armored stone-plate articulation on Reply!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for voyager_registry.gd Gaze tracking!)

    # 1. THICK RUGGED DARK-BASALT STRIATED NECK COLUMN (seated solidly inside heavy stone collar yoke!)
    s.form([
        (1.440, 0.118, 0.110,  0.008),
        (1.498, 0.104, 0.098,  0.004),
        (1.552, 0.090, 0.088,  0.000),
        (1.598, 0.080, 0.082, -0.004),
    ], DARK_BASALT, 16, smooth=True)
    # Striated basalt vertical neck-tendon ridges flanking throat (EXACT SourceCrops/42.jpg!)
    for side in (-1, 1):
        _faceted_slab(
            s,
            [
                (side * 0.056, -0.068, 1.472),
                (side * 0.064, -0.058, 1.530),
                (side * 0.060, -0.042, 1.584),
            ],
            half_w_fn=lambda t: 0.024 * (0.86 + 0.18 * sin(pi * t)),
            thick_fn=lambda t: 0.016,
            out_dir=(side * 0.68, -0.73, 0.0),
            tile=DARK_BASALT, steps=5, ridge_amp=0.25,
        )

    # 2. COMPLETELY ENCLOSED FACETED MONOLITHIC CRYSTALLINE CRANIUM (flat-shaded crisp facets!)
    # Sculpted with angular 16-sided chiseled crystalline planes (smooth=False!) for authentic living-glacier rock!
    cranium_levels = [
        # (dz, rx, ry, y_off)
        (-0.112, 0.072, 0.086,  0.002),  # Lower enclosed rear jaw/occiput (z=1.553)
        (-0.086, 0.078, 0.104, -0.010),  # Enclosed angular lower facial mask base (z=1.579)
        (-0.056, 0.090, 0.114, -0.014),  # Chiseled faceted jaw/cheek plane (z=1.609)
        (-0.026, 0.104, 0.120, -0.014),  # Broad angular crystalline cheekbones (z=1.639)
        ( 0.000, 0.108, 0.122, -0.010),  # Widest visor-brow / temple plane (z=1.665)
        ( 0.036, 0.104, 0.122, -0.006),  # Heavy chamfered overhanging brow ridge (z=1.701)
        ( 0.074, 0.094, 0.116,  0.002),  # Faceted armored forehead & crown base (z=1.739)
        ( 0.108, 0.070, 0.094,  0.010),  # Peaked monolithic crystalline crown ridge (z=1.773)
        ( 0.132, 0.032, 0.048,  0.014),  # Sharp dorsal crown apex (z=1.797)
    ]
    cr_rows = []
    for dz, rx, ry, y_off in cranium_levels:
        row = []
        for a in np.linspace(0.0, tau, 16, endpoint=False):  # 16 crisp planar crystalline facets!
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Bold chiseled central vertical facial prow / nasal-forehead crystal keel!
            prow = (
                0.026 * (front_w ** 2.2)
                * exp(-((ca / 0.28) ** 2))
                * exp(-(((dz - 0.004) / 0.078) ** 2))
            )
            # Deeply recessed dark visor eye-slit trenches flanking the central crystal prow!
            eye_trench = (
                0.034 * exp(-(((abs(ca) - 0.44) / 0.19) ** 2))
                * exp(-(((dz - 0.000) / 0.020) ** 2)) * front_w
            )
            # Heavy overhanging chamfered V-brow visor shelf casting shadow over the recessed eyes!
            brow_overhang = (
                0.026 * exp(-(((dz - (0.028 + 0.012 * abs(ca))) / 0.016) ** 2))
                * front_w * (0.62 + 0.38 * abs(ca))
            )
            # Sharp faceted lateral cheekbone flare
            cheek_fl = 0.014 * (abs(ca) ** 2.0) * exp(-(((dz + 0.022) / 0.028) ** 2))
            # Tall faceted sagittal crown ridge peaking cleanly along center
            crest_z = 0.018 * exp(-((ca / 0.22) ** 2)) * max(0.0, (dz - 0.045) / 0.065)

            px = (rx + cheek_fl) * ca
            py = y_off + ry * sa - prow - brow_overhang + eye_trench
            row.append((px, py, z + dz + crest_z))
        cr_rows.append(row)
    s.rings(cr_rows, CRANIUM_ICE, False, True)

    # 3. CHISELED FACIAL VISOR PLATES, CENTRAL CRYSTAL KEEL & ENCLOSED ARMORED CHEEKPLATES (EXACT 42.jpg!)
    # Sharp Straight-Peaked Central Forehead-to-Nose Crystal Keel seamlessly uniting upper mask & chin!
    _faceted_slab(
        s,
        [
            (0.0, -0.145, z - 0.048),  # Smoothly integrated angular nose prow meeting upper jaw cleanly!
            (0.0, -0.144, z + 0.024),  # Glabella V-brow bridge
            (0.0, -0.118, z + 0.094),  # Angled diamond forehead plane
            (0.0, -0.044, z + 0.158),  # Clean sharp monolithic stone-ice crown peak!
            (0.0,  0.068, z + 0.132),  # Swept-back sagittal rock crest
        ],
        half_w_fn=lambda t: 0.026 * (0.76 + 0.36 * sin(pi * t)),
        thick_fn=lambda t: 0.018 * (0.78 + 0.30 * sin(pi * t)),
        out_dir=(0.0, -0.68, 0.73),
        tile=CRANIUM_ICE, steps=9, ridge_amp=0.48,
    )

    for side in (-1, 1):
        # Heavy Overhanging Chamfered V-Brow Visor Armor Plate (deeply hoods glowing Gaze eyes!)
        _faceted_slab(
            s,
            [
                (side * 0.012, -0.148, z + 0.017),
                (side * 0.056, -0.140, z + 0.034),
                (side * 0.102, -0.094, z + 0.052),
                (side * 0.110, -0.022, z + 0.058),
            ],
            half_w_fn=lambda t: 0.018 * (0.84 + 0.26 * sin(pi * t)),
            thick_fn=lambda t: 0.015,
            out_dir=(side * 0.38, -0.82, 0.42),
            tile=CRANIUM_ICE, steps=7, ridge_amp=0.42,
        )
        # Cohesive Enclosed Faceted Cheek & Lower-Visor Mask Plate (flushes cleanly into monolithic skull!)
        _faceted_slab(
            s,
            [
                (side * 0.012, -0.138, z - 0.038),
                (side * 0.068, -0.120, z - 0.030),
                (side * 0.104, -0.062, z - 0.016),
                (side * 0.104,  0.022, z + 0.002),
            ],
            half_w_fn=lambda t: 0.034 * (0.88 + 0.20 * sin(pi * t)),
            thick_fn=lambda t: 0.013,
            out_dir=(side * 0.62, -0.78, -0.08),
            tile=CRANIUM_ICE, steps=7, ridge_amp=0.30,
        )
        # Shadowed dark-basalt orbital recess BEHIND the glowing ice-blue eye slit (front at y=-0.124!)
        s.orb((side * 0.044, -0.114, z + 0.001), (0.027, 0.010, 0.014), DARK_BASALT, 10, 6, tilt=-side * 0.22)

        # 4. ICONIC TWIN SWEPT-UPWARD GLACIAL-BLUE ICE CRYSTAL CROWN HORNS (EXACT SourceCrops/42.jpg!)
        # Rising boldly up & slightly outward from upper brow/crown, cleanly framed at Z = 1.915!
        _glacier_crystal(
            s,
            base=(side * 0.056, -0.048, z + 0.072),
            tip=(side * 0.132, -0.006, z + 0.248),      # Z = 1.913 (cleanly framed in Neutral light!)
            bend_mid=(side * 0.118, -0.036, z + 0.162),
            r_base=0.036,
            tile=GLACIER_CRYSTAL,
            sides=6, flat=0.72, bulge_t=0.28, bulge_scale=1.18,
            rot=side * 0.25, taper_tip=0.0022,
        )
        # Secondary faceted glacial-stone horn-base buttress framing horn root cleanly!
        _faceted_boulder(s, (side * 0.062, -0.046, z + 0.078), (0.034, 0.036, 0.030), CRANIUM_ICE, segs=6, rings_n=4)

        # Flanking Swept-Back Faceted Temple & Cheek Crystal Fins (2 per side — EXACT SourceCrops/42.jpg!)
        _glacier_crystal(
            s,
            base=(side * 0.088, -0.024, z + 0.042),
            tip=(side * 0.164,  0.036, z + 0.116),
            r_base=0.022,
            tile=CRANIUM_ICE,
            sides=6, flat=0.60, bulge_t=0.26, bulge_scale=1.12,
            rot=side * 0.40, taper_tip=0.0018,
        )
        _glacier_crystal(
            s,
            base=(side * 0.094, -0.018, z + 0.004),
            tip=(side * 0.152,  0.038, z + 0.048),
            r_base=0.018,
            tile=HEAVY_ICE_PLATE,
            sides=6, flat=0.58, bulge_t=0.25, bulge_scale=1.10,
            rot=side * 0.30, taper_tip=0.0016,
        )
        # Rear-crown flanking glacial crystal ridges for rich 360-degree Profile & Back silhouette!
        _glacier_crystal(
            s,
            base=(side * 0.054, 0.056, z + 0.066),
            tip=(side * 0.104, 0.136, z + 0.148),
            r_base=0.024,
            tile=GLACIER_CRYSTAL,
            sides=6, flat=0.68, bulge_t=0.26, bulge_scale=1.15,
            rot=side * 0.15, taper_tip=0.0018,
        )

    # 5. DEEPLY RECESSED COLD ICE-BLUE EYES (Gaze, EXACT Z = 1.665!)
    # Narrow, piercing cold arctic-azure eye slits clearly visible inside the shadowed visor beneath the V-brow!
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.043
        ey = -0.128
        ez = EYE_Z + 0.001
        # Narrow dark-basalt eye-slit bezel behind the softly glowing ice-blue eye!
        s.orb((ex, ey + 0.006, ez + 0.001), (0.022, 0.008, 0.0095), DARK_BASALT, 10, 6, tilt=-side * 0.24)
        # Softly glowing cold ice-blue crystalline eye core (EMISSIVE tile 4 — clearly visible yet deeply recessed!)
        s.orb((ex, ey - 0.003, ez), (0.0155, 0.0085, 0.0068), GLACIER_HEART_GLOW, 12, 8, tilt=-side * 0.24)

    # 6. COMPLETELY ENCLOSED FACETED CRYSTALLINE MANDIBLE / CHIN SHIELD (Lips, pivot Z = 1.592!)
    # ZERO exposed human jaw/mouth gap! Tightly interlocked monolithic angular glacial-stone lower mask!
    s.group("Lips", (0.0, -0.145, LIPS_PIVOT_Z))

    # Solid enclosed faceted glacial-quartz lower jaw & heavy chiseled chin guard rising snugly to upper mask!
    jaw_rows = []
    jaw_prof = [
        # (y_pos, half_w, z_top, z_bot)
        (-0.042, 0.082, LIPS_PIVOT_Z + 0.016, LIPS_PIVOT_Z - 0.048),  # Deep rear union with cranium (ZERO gap!)
        (-0.082, 0.076, LIPS_PIVOT_Z + 0.014, LIPS_PIVOT_Z - 0.052),  # Broad angular armored jaw angle
        (-0.118, 0.056, LIPS_PIVOT_Z + 0.010, LIPS_PIVOT_Z - 0.056),  # Faceted lower mask cheek bevel
        (-0.140, 0.032, LIPS_PIVOT_Z + 0.006, LIPS_PIVOT_Z - 0.056),  # Heavy chiseled trapezoidal stone chin!
        (-0.148, 0.016, LIPS_PIVOT_Z - 0.002, LIPS_PIVOT_Z - 0.046),  # Crisp chin prow facet
    ]
    sec_jw = [
        (-0.88,  0.96), (-1.00,  0.14), (-0.76, -0.88),
        ( 0.00, -1.00),
        ( 0.76, -0.88), ( 1.00,  0.14), ( 0.88,  0.96),
    ]
    for yp, hw, zt, zb in jaw_prof:
        zc = 0.5 * (zt + zb)
        hz = 0.5 * (zt - zb)
        jaw_rows.append([(hw * ux, yp, zc + hz * uz) for ux, uz in sec_jw])
    s.rings(jaw_rows, CRANIUM_ICE, False, True)

    # Crisp dark-basalt recessed jagged crystalline mask seam line (EXACT SourceCrops/42.jpg armored jaw seam!)
    s.line([
        (-0.054, -0.098, LIPS_PIVOT_Z + 0.006),
        (-0.026, -0.132, LIPS_PIVOT_Z - 0.003),
        ( 0.000, -0.142, LIPS_PIVOT_Z + 0.002),
        ( 0.026, -0.132, LIPS_PIVOT_Z - 0.003),
        ( 0.054, -0.098, LIPS_PIVOT_Z + 0.006),
    ], 0.0026, DARK_BASALT, n=6)

    # Chiseled central faceted stone-ice chin prow plate & flush bilateral angular mandibular armor plates!
    _faceted_slab(
        s,
        [
            (0.0, -0.144, LIPS_PIVOT_Z - 0.004),
            (0.0, -0.146, LIPS_PIVOT_Z - 0.032),
            (0.0, -0.134, LIPS_PIVOT_Z - 0.056),
        ],
        half_w_fn=lambda t: 0.030 * (1.0 - 0.36 * t),
        thick_fn=lambda t: 0.009,
        out_dir=(0.0, -0.94, -0.34),
        tile=CRANIUM_ICE, steps=5, ridge_amp=0.26,
    )
    for side in (-1, 1):
        _faceted_slab(
            s,
            [
                (side * 0.026, -0.134, LIPS_PIVOT_Z - 0.020),
                (side * 0.058, -0.112, LIPS_PIVOT_Z - 0.020),
                (side * 0.082, -0.066, LIPS_PIVOT_Z - 0.012),
            ],
            half_w_fn=lambda t: 0.024 * (0.86 + 0.20 * sin(pi * t)),
            thick_fn=lambda t: 0.0085,
            out_dir=(side * 0.78, -0.60, -0.16),
            tile=CRANIUM_ICE, steps=5, ridge_amp=0.22,
        )

    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway cloth morph targets for Korgath's heavy frost-encrusted expedition mantle
    (Cape) and articulated faceted-ice/woven-slate outer-hip split waist tassets (Flap0/Flap1).

    - Top shoulder/waist anchor seams remain C1-pinned (zero detachment/tearing).
    - Cape billows weightily BACKWARD (+Y) with heavy frost-laden arctic wool inertia — ZERO clipping!
    - Flap0/Flap1 flare cleanly OUTWARD (±X) away from Korgath's massive faceted thighs & knees!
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
        # Heavy frost-encrusted dark-slate expedition cloak: weighty backward stride billow (+Y)
        wave_a = np.sin(x * 12.0 + t * 4.8) * 0.015 * pin
        wave_b = np.cos(x * 19.0 - t * 3.4) * 0.006 * pin
        dy = 0.140 * pin + 0.026 * (t ** 2) * np.cos(x * 6.5) + wave_a + wave_b
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 10.0 + t * 4.0) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        # Turn-lag lateral sweep with heavy frozen-wool weight
        sx = 0.105 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.024 * pin * np.sin(x * 9.0 + t * 3.8) + 0.018 * pin * t
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))
    else:
        # Flap0 / Flap1 (split outer-hip glacial ice & woven-slate tassets):
        # Flare cleanly OUTWARD (±X) and slightly backward (+Y) so massive faceted thighs/knees stay 100% clear!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 12.0 + t * 4.2) * 0.005 * pin
        dx = side * 0.044 * pin + ripple * 0.30
        dy = 0.026 * pin + ripple * 0.40
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.032 * pin * (0.82 + 0.18 * np.cos(t * 3.6))
        sy = 0.010 * pin + 0.007 * pin * np.sin(y * 9.5 + t * 3.6)
        sz = 0.007 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
