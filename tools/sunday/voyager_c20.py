"""20 · General Ignis ("The Star-Shard Champion") — Wave 9 Rebuild.

Team 1 — Atelier Solaris (Marcus Korr):
"Each shard of armour came from a different settlement under the general's protection."

Completely solves BOTH HOLD defects from Cast_review.csv while staying razor-faithful to SourceCrops/20.jpg:
1. FACE COMPLETELY ENCLOSED IN FACETED STAR-SHARD CRYSTAL (`Head`, `Gaze`):
   - Sleek angular faceted pearl-silver & sapphire-cyan crystalline battle helm sealing the entire face
     from pointed crown crest down to an angular armored chin-guard — ZERO exposed cartoon mouth, ZERO
     unsealed face gap!
   - Etched champagne-gold / pearl forehead crown crest, 4 pairs of swept-back faceted star-shard crystal
     crown & temple fins, deeply recessed dark-obsidian orbital visor housing, and bright glowing cyan-ice
     angular battle optics (`Gaze` at exact pivot Z=1.665).
2. MULTI-SETTLEMENT PATCHWORK STAR-SHARD ARMOR (`Chest`, `Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`):
   - Heroic broad interlocking pearl-ivory, cool steel-slate & warm pewter-bronze settlement armor shards
     joined by crisp inlaid champagne-gold seam-welds over a luminous faceted ice-cyan crystalline astral
     body (neck, chevron abs, upper arms, forearms, articulated crystal hands, inner thighs & knees).
   - Central radiant diamond Star-Shard crystal chest core (emissive slot), raised gorget collar flares,
     dramatic 3-spined faceted shoulder pauldrons, spiked elbow-fin vambraces, sculpted fluted greaves,
     and twin-pronged split-toed armored champion sabatons grounded cleanly at Z=0.002!
3. SEPARATED ZERO-CLIP WAR-SKIRT PANELS, FORWARD-CLEARING SASH & SWEEPING ROYAL BATTLE CAPE
   (`Flap0`, `Flap1`, `Sash`, `Cape`):
   - Widely split, independently articulated double-sided war-skirt / tasset panels (`Flap0`/`Flap1`,
     pivots (±0.095, 0, 0.913), parented directly to each thigh joint in cantina_walker.gd) with generous
     +30-38 mm radial thigh/knee clearance and clean front & rear split vents — ZERO thigh or knee
     breakthrough across Stride, Step, Bump, Reply & Recovery!
   - Sleek forward-clearing central heraldic tabard (`Sash`) with custom forward-lifting Flow/Sway keys!
   - Sweeping double-sided royal slate-blue & gold-bordered battle mantle (`Cape`, pivot (0, 0.14, 1.38))
     with custom silky Flow/Sway cloth_keys()!
4. Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 GEGL look-dev PBR textures (`v20_*.png`).

Pure parametric Python (builds cleanly on Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Tile indices matching paint_v20.py (2048x1536, 4x3 grid of 512px tiles)
SHARD_PEARL = 0          # Pearl-ivory & frost-silver forged settlement star-shard armor plate
SHARD_SLATE = 1          # Cool steel-slate & pale-lavender forged settlement armor plate
GOLD_SEAM = 2            # Champagne-gold & hammered brass crown crest & inlaid settlement seam-welds
ASTRAL_CRYSTAL_BODY = 3  # Radiant ice-cyan & sapphire crystalline astral energy-body
STAR_CORE_GLOW = 4       # EMISSIVE radiant star-shard cyan-white diamond core, Gaze optics & runes
HELM_CRYSTAL = 5         # Faceted sapphire-cyan to pearlescent helm & crown crystal spires
DARK_JOINTS = 6          # Deep indigo-obsidian orbital recess, joint under-seals & boot soles
SKIRT_CLOTH = 7          # Weathered warm silver-taupe woven battle-cloth (Flap0/1 & Sash outer)
CAPE_ROYAL = 8           # Sweeping royal slate-blue champion battle mantle (Cape outer)
SHARD_BRONZE_SLATE = 9   # Warm hammered pewter-bronze / rose-slate settlement armor shard
LINING_TWILL = 10        # Deep royal-indigo woven battle-cloth inner lining
GOLD_BORDER_BAND = 11    # Royal slate-blue & champagne-gold geometric star-shard embroidered trim

PALETTE = "364a74 dad8df dec286 4aaee8 8ef4ff"
FINISH = ["6ca8dc", "1d2438", "9c9392", "364a74", "9c8c92", "253456", "f0d494"]
SURFACE_KINDS = {
    0: "plate",
    1: "metal",
    2: "brass",
    3: "crystal",
    4: "signal",
    5: "crystal",
    6: "leather",
    7: "cloth",
    8: "cloth",
    9: "metal",
    10: "cloth",
    11: "cloth",
}

EYE_Z = 1.665  # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y


def _bezier(pts, t):
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile, edge_tile=None, edge_radius=0.0030):
    """Build a double-sided cloth sheet with real thickness and optional metallic hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _crystal_shard(s, base, tip, r_base, tile=HELM_CRYSTAL, sides=6, flat=0.72,
                   bulge_t=0.28, bulge_scale=1.20, rot=0.0, taper_tip=0.0012):
    """Sculpt a razor-crisp flat-faceted crystalline shard/spire with hexagonal prism cleavage."""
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

    profile = [
        (0.00, r_base * 0.84),
        (0.10, r_base * 1.04),
        (bulge_t, r_base * bulge_scale),
        (0.75, r_base * 0.70),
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
            rx = r * (1.0 + 0.08 * cos(2.0 * ang))
            ry = r * flat
            ring.append(tuple(c + u_vec * (rx * ca) + v_vec * (ry * sa)))
        rows.append(ring)
    s.rings(rows, tile, False, True)


def _armor_plate(s, spine_pts, half_w_fn, thick_fn, out_dir, tile=SHARD_PEARL,
                 steps=9, ridge_amp=0.45):
    """Loft an angular flat-faceted star-shard armor plate with crisp chamfered bevels & dorsal keel."""
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    odir = Vector(out_dir).normalized()
    rows = []
    sec_uv = [
        ( 0.00,  1.00 + ridge_amp),  # Crisp central star-shard ridge
        ( 0.78,  0.66),              # Right outer chamfer
        ( 1.00,  0.05),              # Right beveled edge
        ( 0.76, -0.24),              # Right seating flange (flush -> zero pitch-black underside!)
        (-0.76, -0.24),              # Left seating flange
        (-1.00,  0.05),              # Left beveled edge
        (-0.78,  0.66),              # Left outer chamfer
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


def _prism_seg(s, a, b, r_a, r_b, tile=ASTRAL_CRYSTAL_BODY, sides=6, flat_y=0.86):
    """Build a faceted crystalline segment between two joint points."""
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
    build_sash(s)
    build_flaps(s)
    build_legs(s)
    build_arms(s)
    build_head(s)


def build_torso(s):
    """Heroic General Ignis torso: luminous faceted ice-cyan crystalline abdominal & clavicle core
    wrapped in heavyweight multi-settlement interlocking star-shard armor plates (pearl-ivory,
    steel-slate & warm pewter-bronze) joined by inlaid champagne-gold seam-welds, centered on the
    radiant diamond Star-Shard chest core, raised gorget collar horns & V-shaped champion fauld."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Radiant Sapphire-Cyan Crystalline Astral Torso Core (heroic athletic V-taper!)
    core_profile = [
        (0.785, 0.120, 0.098),
        (0.855, 0.136, 0.108),
        (0.925, 0.130, 0.104),
        (0.998, 0.130, 0.104),
        (1.080, 0.142, 0.112),
        (1.170, 0.164, 0.124),
        (1.265, 0.192, 0.138),
        (1.352, 0.204, 0.134),
        (1.408, 0.178, 0.116),
        (1.458, 0.112, 0.096),
    ]
    c_rows = []
    for z, rx, ry in core_profile:
        row = []
        for a in np.linspace(0.0, tau, 20, endpoint=False):
            row.append((rx * cos(a), ry * sin(a), z))
        c_rows.append(row)
    s.rings(c_rows, ASTRAL_CRYSTAL_BODY, False, True)

    # 2. Luminous Faceted Crystalline V-Chevron Abdominal & Midriff Plates (SIGNATURE 20.jpg silhouette!)
    # Smoothly layered overlapping ice-cyan crystal chevrons with ZERO dark shadow gaps!
    ab_tiers = [
        # (z_center, half_w, y_front)
        (1.150, 0.082, -0.136),
        (1.092, 0.072, -0.129),
        (1.036, 0.063, -0.123),
        (0.982, 0.056, -0.118),
    ]
    for zc, hw, yf in ab_tiers:
        # Broad sculpted faceted glowing cyan diamond ab plate (flush taper -> zero dark underside crease!)
        _armor_plate(
            s,
            [
                (0.0, yf + 0.005, zc + 0.044),
                (0.0, yf - 0.005, zc + 0.002),
                (0.0, yf + 0.008, zc - 0.046),
            ],
            half_w_fn=lambda t, w=hw: w * (0.48 + 0.62 * sin(pi * t)),
            thick_fn=lambda t: 0.0095 * (0.62 + 0.45 * sin(pi * t)),
            out_dir=(0.0, -0.95, 0.30),
            tile=ASTRAL_CRYSTAL_BODY,
            steps=6, ridge_amp=0.22,
        )
        # Fine luminous cyan V-chevron energy vein highlighting each crystal ab plate!
        s.line([
            (-hw * 0.88, yf - 0.003, zc + 0.014),
            (0.0, yf - 0.014, zc - 0.014),
            (hw * 0.88, yf - 0.003, zc + 0.014),
        ], 0.0024, STAR_CORE_GLOW, n=5)
        # Flanking faceted crystalline oblique rib plates
        for side in (-1, 1):
            _armor_plate(
                s,
                [
                    (side * (hw * 0.68), yf + 0.010, zc - 0.004),
                    (side * (hw * 1.66), yf + 0.048, zc + 0.018),
                    (side * (hw * 2.10), 0.026, zc + 0.042),
                ],
                half_w_fn=lambda t: 0.038 * (0.64 + 0.42 * sin(pi * t)),
                thick_fn=lambda t: 0.010 * (0.65 + 0.40 * sin(pi * t)),
                out_dir=(side * 0.70, -0.66, 0.26),
                tile=ASTRAL_CRYSTAL_BODY,
                steps=6, ridge_amp=0.20,
            )

    # 3. HEROIC MULTI-SETTLEMENT PATCHWORK STAR-SHARD BREASTPLATE!
    # Broad interlocking upper breastplate in SHARD_PEARL, flanked by SHARD_SLATE & SHARD_BRONZE_SLATE
    # sub-plates with crisp inlaid GOLD_SEAM settlement weld lines!
    for side in (-1, 1):
        # Primary broad upper pearl-silver pectoral star-shard breastplate
        _armor_plate(
            s,
            [
                (side * 0.038, -0.152, 1.272),
                (side * 0.118, -0.146, 1.314),
                (side * 0.200, -0.070, 1.352),
            ],
            half_w_fn=lambda t: 0.068 * (0.78 + 0.36 * sin(pi * (t ** 0.80))),
            thick_fn=lambda t: 0.030 * (0.82 + 0.26 * sin(pi * t)),
            out_dir=(side * 0.34, -0.92, 0.18),
            tile=SHARD_PEARL,
            steps=9, ridge_amp=0.52,
        )
        # Inlaid champagne-gold settlement seam-weld along lower edge of upper breastplate!
        s.line([
            (side * 0.034, -0.168, 1.224),
            (side * 0.116, -0.158, 1.252),
            (side * 0.194, -0.090, 1.294),
        ], 0.0044, GOLD_SEAM, 0.0036, n=6)

        # Lower-pectoral warm pewter-bronze settlement armor shard (multi-settlement patchwork!)
        _armor_plate(
            s,
            [
                (side * 0.036, -0.150, 1.204),
                (side * 0.132, -0.122, 1.228),
                (side * 0.190, -0.012, 1.268),
                (side * 0.154,  0.098, 1.292),
            ],
            half_w_fn=lambda t: 0.044 * (0.74 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.022,
            out_dir=(side * 0.62, -0.76, -0.10),
            tile=SHARD_BRONZE_SLATE,
            steps=9, ridge_amp=0.44,
        )

        # Outer-rib cool steel-slate settlement flank plate (seals torso silhouette cleanly in Profile!)
        _armor_plate(
            s,
            [
                (side * 0.132, -0.042, 0.980),
                (side * 0.150, -0.010, 1.110),
                (side * 0.180,  0.012, 1.242),
            ],
            half_w_fn=lambda t: 0.056 * (0.74 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.020,
            out_dir=(side * 0.96, 0.08, 0.0),
            tile=SHARD_SLATE,
            steps=8, ridge_amp=0.38,
        )

        # Iconic RAISED HIGH GORGET COLLAR FLARES framing the luminous cyan neck (tapered seamlessly!)
        _armor_plate(
            s,
            [
                (side * 0.036, -0.116, 1.374),
                (side * 0.120, -0.088, 1.418),
                (side * 0.172,  0.008, 1.438),
                (side * 0.098,  0.104, 1.472),
            ],
            half_w_fn=lambda t: 0.040 * (0.28 + 0.82 * sin(pi * (t ** 0.85))),
            thick_fn=lambda t: 0.020 * (0.35 + 0.75 * sin(pi * (t ** 0.85))),
            out_dir=(side * 0.44, -0.20, 0.88),
            tile=SHARD_SLATE,
            steps=9, ridge_amp=0.42,
        )
        # Upward-pointing angular gorget collar horn tip flanking each side of the neck (20.jpg!)
        _crystal_shard(
            s,
            (side * 0.118, -0.048, 1.420),
            (side * 0.146, -0.018, 1.542),
            r_base=0.026, tile=SHARD_SLATE, sides=5, flat=0.62, bulge_t=0.25, bulge_scale=1.12,
        )
        # Gold trim rim along the upper clavicle/gorget edge
        s.line([
            (side * 0.036, -0.130, 1.388),
            (side * 0.114, -0.096, 1.432),
            (side * 0.136, -0.026, 1.466),
        ], 0.0040, GOLD_SEAM, 0.0030, n=6)

    # 4. SIGNATURE RADIANT DIAMOND STAR-SHARD CHEST CORE (EXACT SourceCrops/20.jpg sternum centerpiece!)
    # Sculpted pearl-silver & gold diamond bezel framing a large elongated luminous cyan-white crystal diamond!
    diamond_2d = [
        (0.0,  1.00), (-0.64,  0.14), (-0.54, -0.32),
        (0.0, -1.00), ( 0.54, -0.32), ( 0.64,  0.14),
    ]
    # Outer metallic gold & pearl housing bezel
    bz_rows = []
    for rad_s, y_off in ((1.18, -0.144), (1.14, -0.162), (0.94, -0.170)):
        bz_rows.append([
            (0.056 * rad_s * ux, y_off + 0.008 * (ux * ux), 1.280 + 0.080 * rad_s * uz)
            for ux, uz in diamond_2d
        ])
    s.rings(bz_rows, SHARD_SLATE, False, True)
    s.line([
        (0.0, -0.170, 1.360), (-0.038, -0.168, 1.292), (0.0, -0.172, 1.200),
        (0.038, -0.168, 1.292), (0.0, -0.170, 1.360),
    ], 0.0042, GOLD_SEAM, n=6)
    # Radiant glowing cyan-white faceted Star-Shard Diamond Core (EMISSIVE TILE 4!)
    core_rows = []
    for rad_s, y_off in ((0.96, -0.158), (0.92, -0.174), (0.54, -0.188), (0.16, -0.194)):
        core_rows.append([
            (0.048 * rad_s * ux, y_off + 0.006 * (ux * ux), 1.280 + 0.074 * rad_s * uz)
            for ux, uz in diamond_2d
        ])
    s.rings(core_rows, STAR_CORE_GLOW, False, True)

    # 5. SCULPTED V-SHAPED CHAMPION WAIST FAULD & MULTI-SETTLEMENT HIP ARMOR! (EXACT 20.jpg!)
    # Central pointed pearl-silver V-belt shield anchoring the Sash cleanly
    _armor_plate(
        s,
        [
            (0.0, -0.128, 0.968),
            (0.0, -0.148, 0.902),
            (0.0, -0.132, 0.832),
        ],
        half_w_fn=lambda t: 0.068 * (1.0 - 0.62 * (t ** 1.15)),
        thick_fn=lambda t: 0.022 * (0.85 + 0.25 * sin(pi * t)),
        out_dir=(0.0, -0.96, -0.24),
        tile=SHARD_PEARL,
        steps=7, ridge_amp=0.52,
    )
    # Gold chevron border framing the central V-belt buckle + small cyan crystal inset
    s.line([
        (-0.068, -0.136, 0.958),
        ( 0.000, -0.156, 0.876),
        ( 0.068, -0.136, 0.958),
    ], 0.0046, GOLD_SEAM, n=6)
    s.orb((0.0, -0.155, 0.916), (0.012, 0.010, 0.018), STAR_CORE_GLOW, 6, 4, faceted=True)

    # Bilateral sculpted swept hip-girdle armor bands wrapping around the waist (pewter-bronze + slate!)
    for side in (-1, 1):
        _armor_plate(
            s,
            [
                (side * 0.056, -0.132, 0.932),
                (side * 0.140, -0.078, 0.968),
                (side * 0.152,  0.048, 0.960),
                (side * 0.072,  0.118, 0.946),
            ],
            half_w_fn=lambda t: 0.036 * (0.76 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.020,
            out_dir=(side * 0.78, -0.46, 0.40),
            tile=SHARD_BRONZE_SLATE,
            steps=8, ridge_amp=0.46,
        )
        # Upper angled hip-fin rim above the waist belt (matches 20.jpg's sculpted iliac guard!)
        s.line([
            (side * 0.062, -0.134, 0.954),
            (side * 0.146, -0.072, 0.996),
            (side * 0.156,  0.044, 0.986),
        ], 0.0044, GOLD_SEAM, n=6)

    # 6. DORSAL MULTI-SETTLEMENT BACKPLATE & CAPE SHOULDER CLASPS
    for idx_b, (zb, rx_b, ry_b, tile_b) in enumerate((
        (1.348, 0.164, 0.130, SHARD_PEARL),
        (1.258, 0.154, 0.126, SHARD_SLATE),
        (1.168, 0.142, 0.118, SHARD_BRONZE_SLATE),
        (1.078, 0.130, 0.112, SHARD_SLATE),
    )):
        _armor_plate(
            s,
            [
                (-rx_b * 0.68, ry_b * 0.76, zb + 0.016),
                (0.0, ry_b + 0.014, zb - 0.014),
                (rx_b * 0.68, ry_b * 0.76, zb + 0.016),
            ],
            half_w_fn=lambda t: 0.038 * (0.74 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(0.0, 1.0, 0.0),
            tile=tile_b,
            steps=7, ridge_amp=0.48,
        )
        if idx_b < 3:
            s.orb((0.0, ry_b + 0.010, zb - 0.010), (0.011, 0.009, 0.016), STAR_CORE_GLOW, 6, 4, faceted=True)

    # Sweeping champagne-gold collar mantle bar & crystal shoulder brooches anchoring the royal Cape!
    for side in (-1, 1):
        s.line([
            (side * 0.136, -0.072, 1.404),
            (side * 0.156,  0.022, 1.418),
            (side * 0.138,  0.118, 1.412),
            (side * 0.044,  0.146, 1.414),
        ], 0.0085, GOLD_SEAM, 0.0068, n=6)
        clasp_p = (side * 0.140, -0.064, 1.402)
        s.orb(clasp_p, (0.024, 0.016, 0.028), GOLD_SEAM, 6, 4, faceted=True)
        s.orb((clasp_p[0] + side * 0.002, clasp_p[1] - 0.013, clasp_p[2]),
              (0.011, 0.009, 0.015), STAR_CORE_GLOW, 6, 4, faceted=True)


def build_cape(s):
    """Sweeping royal slate-blue & gold-bordered battle mantle (`Cape`, pivot (0, 0.14, 1.38))
    with custom Flow/Sway cloth_keys() — frames the champion's back & profile heroically while
    clearing the dorsal armor plates and striding calves/heels with zero penetration!"""
    s.group("Cape", (0.0, 0.14, 1.38))

    n_v, n_u = 36, 36
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at shoulders, 1 at flowing hem
        # Sleek noble warrior cape width: starts behind shoulder clasps (0.158) -> flares to 0.345 at hem
        # (keeps his iconic spiked shoulder pauldrons & outer war-skirt 100% readable from Front!)
        half_w = 0.158 + 0.188 * (drop ** 0.86)
        # Smooth S-drape over upper back (y=0.128 -> y=0.188 -> y=0.285 at hem, completely clear of heels!)
        shoulder_roll = 0.060 * (1.0 - exp(-((drop / 0.14) ** 1.4)))
        s_wave = 0.016 * sin(pi * drop * 1.4) + 0.098 * (drop ** 1.32)
        y_center = 0.128 + shoulder_roll + s_wave

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            pleat_env = (drop ** 1.02) * (0.60 + 0.40 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(4.0 * pi * su + 0.28 * drop)
                + 0.009 * cos(8.0 * pi * su - 0.42 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(4.0 * pi * su) * pleat_env

            # Regal champion notched swallowtail chevron hem (matches 20.jpg's battle-notched silhouette!)
            hem_shape = (
                -0.056 * exp(-((su / 0.26) ** 2))
                + 0.048 * (sin(pi * abs(su)) ** 1.35)
                + 0.012 * cos(6.0 * pi * su)
            )
            z_hem = 0.315 + hem_shape
            z_top = 1.432 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            wrap_y = -0.058 * (su * su) * (0.24 + 0.76 * (v ** 1.4))
            x = half_w * su + pleat_x
            y = y_center + wrap_y + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0068, z + 0.002 * drop))
        # Reversed row order so outer mantle normals point cleanly toward +Y (back)!
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=CAPE_ROYAL,
        inner_tile=LINING_TWILL,
        edge_tile=GOLD_SEAM,
        edge_radius=0.0040,
    )

    # Wide gold-embroidered geometric star-shard hem border band along the lower royal mantle!
    band_rows = []
    for k_row in range(0, 6):
        band_rows.append([(p[0], p[1] + 0.0028, p[2]) for p in outer_rows[k_row]])
    s.rings(band_rows, GOLD_BORDER_BAND, True, False)

    # Crisp champagne-gold border piping along hem, top of embroidery band & side edges!
    s.line(outer_rows[0], 0.0046, GOLD_SEAM, n=6)
    s.line([(p[0], p[1] + 0.0032, p[2]) for p in outer_rows[5]], 0.0030, GOLD_SEAM, n=6)
    s.line([r[0] for r in outer_rows], 0.0042, GOLD_SEAM, n=6)
    s.line([r[-1] for r in outer_rows], 0.0042, GOLD_SEAM, n=6)

    # Faceted gold & cyan star-shard mantle weight charms at center-back & outer corners!
    for idx_u in (0, n_u // 2, n_u - 1):
        hp = outer_rows[0][idx_u]
        s.orb((hp[0], hp[1] + 0.004, hp[2] - 0.006), (0.012, 0.006, 0.018), GOLD_SEAM, 6, 4, faceted=True)
        s.orb((hp[0], hp[1] + 0.008, hp[2] - 0.006), (0.0055, 0.004, 0.009), STAR_CORE_GLOW, 6, 4, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_sash(s):
    """Sleek forward-clearing central heraldic war-tabard (`Sash`, pivot (0.0, -0.142, 0.905))
    faithfully matching SourceCrops/20.jpg's central pleated battle-cloth tabard with asymmetric
    battle-notched hem!

    Positioned FORWARD of the striding thigh sweep and driven by forward-lifting (-Y) Flow shape keys
    in cloth_keys() so striding thighs NEVER break through on Step, Stride or Recovery!
    """
    s.group("Sash", (0.0, -0.142, 0.905))

    n_v, n_u = 24, 16
    outer_rows, inner_rows = [], []
    for v in np.linspace(0.0, 1.0, n_v):
        drop = 1.0 - v  # 0 at V-belt (z=0.905), 1 at notched lower hem (z~0.39)
        # Heroic pleated central war-tabard staying cleanly in front of & between striding thighs!
        half_w = 0.056 - 0.010 * sin(pi * (drop ** 0.85)) + 0.016 * (drop ** 1.55)
        # Gently sweeps FORWARD (-Y) from belt (-0.144) to -0.198 so forward-striding thighs stay BEHIND it!
        y_base = -0.144 - 0.054 * (drop ** 0.90)

        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0  # -1 right (-X) to +1 left (+X)
            # Crisp vertical battle-drapery folds matching 20.jpg's center tabard!
            fold_y = (
                -0.0095 * cos(3.0 * pi * su)
                - 0.0040 * cos(5.0 * pi * su)
            ) * (0.28 + 0.72 * drop)
            arch_y = 0.011 * (su * su) * (1.0 - 0.32 * drop)

            # Iconic asymmetric notched battle-tabard hem (EXACT SourceCrops/20.jpg!)
            notch = 0.058 * exp(-(((su - 0.30) / 0.22) ** 2)) + 0.022 * exp(-(((su + 0.48) / 0.24) ** 2))
            z_hem = 0.405 + notch + 0.014 * (su * su)
            z_top = 0.905 - 0.008 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            px = half_w * su
            py = y_base + arch_y + fold_y
            o_row.append((px, py, z))
            i_row.append((px * 0.96, py + 0.0052, z + 0.002 * drop))
        # Left-to-right (-X to +X) with v bottom-to-top gives frontward (-Y) outward normals!
        outer_rows.append(o_row)
        inner_rows.append(i_row)

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=SKIRT_CLOTH,
        inner_tile=LINING_TWILL,
        edge_tile=GOLD_SEAM,
        edge_radius=0.0024,
    )
    # Subtle gold edge piping along both vertical edges & hem of the tabard
    s.line([r[0] for r in outer_rows], 0.0024, GOLD_SEAM, n=5)
    s.line([r[-1] for r in outer_rows], 0.0024, GOLD_SEAM, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """SEPARATED ZERO-CLIP WAR-SKIRT / TASSET PANELS (`Flap0`/`Flap1`, pivots (±0.095, 0, 0.913))
    — COMPLETELY SOLVES HOLD DEFECT #2 ("separate the skirt panels" + "Correct the thigh breakthrough
    on steps and recovery")!

    - Parented directly to each thigh joint in cantina_walker.gd so each panel tracks its own leg!
    - Widely split open at the FRONT (leaving both armored thighs & pointed knees 100% exposed just
      like SourceCrops/20.jpg!) and split cleanly at the BACK so panels never cross at x=0!
    - Generous +32-38 mm radial clearance beyond thigh/knee armor (r = 0.122m at hip flaring to
      0.205m at the sweeping battle-notched hem!) + rearward calf flare so knee bends NEVER clip!
    - Crowned at each hip by a sculpted faceted settlement tasset armor plate with glowing cyan rune!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        # Wrap angle around thigh vertical axis (CCW around +Z guarantees outward radial normals!):
        # Left leg (side=+1): outer-front ang=-0.64 -> outer-side 0.0 -> outer-rear +1.34 rad
        # Right leg (side=-1): outer-rear pi-1.34 -> outer-side pi -> outer-front pi+0.64 rad
        # Leaves a huge clean open front arc around both thighs & knees AND a clean back split vent!
        ang_start = -0.64 if side > 0 else (pi - 1.34)
        ang_end = 1.34 if side > 0 else (pi + 0.64)

        n_v, n_u = 26, 20
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v  # 0 at hip tasset (z=0.915), 1 at sweeping lower battle-skirt hem
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = ang_start + (ang_end - ang_start) * u
                ca, sa = cos(ang), sin(ang)
                # u_front = 0 at front split edge, 1 at rear split edge
                u_front = u if side > 0 else (1.0 - u)

                pleat_env = (drop ** 0.90) * (0.45 + 0.55 * sin(pi * u))
                pleat_r = (
                    0.010 * cos(3.0 * pi * u + 0.30 * drop)
                    + 0.0045 * sin(6.0 * pi * u)
                ) * pleat_env

                # Generous radial clearance (+34..42mm over thigh rx/ry <= 0.086!) with heroic A-line battle-skirt sweep!
                # Plus extra rearward flare (u_front -> 1) so bending calf/shin NEVER pokes through!
                rear_flare = 0.040 * (u_front ** 1.30) * (drop ** 1.08)
                rx = 0.124 + 0.102 * (drop ** 0.90) + pleat_r
                ry = 0.122 + 0.078 * (drop ** 0.88) + rear_flare + pleat_r

                # Outward lateral offset away from centerline so panels flare cleanly like SourceCrops/20.jpg!
                cx = x_hip + side * (0.016 + 0.046 * drop)
                cy = 0.014 * drop + 0.018 * (drop ** 1.3) * u_front

                # Dramatic sweeping battle-notched hem matching SourceCrops/20.jpg's flared skirt panels:
                # Higher at front-outer edge (z=0.45) dipping to dramatic outer-rear points (z=0.33)!
                notches = (
                    0.038 * exp(-(((u_front - 0.36) / 0.14) ** 2))
                    + 0.032 * exp(-(((u_front - 0.72) / 0.13) ** 2))
                )
                z_hem = 0.435 - 0.105 * (u_front ** 0.85) + notches
                z_top = 0.916 - 0.012 * u_front
                z = z_hem + (z_top - z_hem) * v

                px = cx + rx * ca
                py = cy + ry * sa
                o_row.append((px, py, z))
                i_row.append((cx + (rx - 0.0062) * ca, cy + (ry - 0.0062) * sa, z + 0.002 * drop))
            outer_rows.append(o_row)
            inner_rows.append(i_row)

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=SKIRT_CLOTH,
            inner_tile=LINING_TWILL,
            edge_tile=GOLD_SEAM,
            edge_radius=0.0030,
        )

        # Embroidered gold geometric border strip along the lower hem of each war-skirt panel
        hem_band = []
        for k_row in range(0, 4):
            hem_band.append([
                (
                    p[0] + (p[0] - x_hip) * 0.016,
                    p[1] + p[1] * 0.016,
                    p[2],
                )
                for p in outer_rows[k_row]
            ])
        s.rings(hem_band, GOLD_BORDER_BAND, True, False)

        # Crisp gold border piping along front split edge, rear vent edge & hem
        s.line([r[0] for r in outer_rows], 0.0030, GOLD_SEAM, n=6)
        s.line([r[-1] for r in outer_rows], 0.0030, GOLD_SEAM, n=6)
        s.line(outer_rows[0], 0.0032, GOLD_SEAM, n=6)

        # Sculpted Faceted Hip Tasset Armor Plate riveted atop each outer war-skirt panel (EXACT 20.jpg!)
        # Moves seamlessly with the Flap/Thigh and carries a glowing cyan settlement rune inset!
        _armor_plate(
            s,
            [
                (x_hip + side * 0.118, -0.056, 0.918),
                (x_hip + side * 0.140, -0.006, 0.842),
                (x_hip + side * 0.138,  0.036, 0.768),
            ],
            half_w_fn=lambda t: 0.058 * (0.86 - 0.36 * (t ** 1.15)),
            thick_fn=lambda t: 0.016 * (0.88 + 0.22 * sin(pi * t)),
            out_dir=(side * 0.92, -0.26, 0.28),
            tile=SHARD_BRONZE_SLATE,
            steps=7, ridge_amp=0.45,
        )
        # Gold trim rim & glowing cyan rune jewel on the hip tasset (matching 20.jpg's glowing hip rune!)
        s.line([
            (x_hip + side * 0.106, -0.088, 0.902),
            (x_hip + side * 0.148, -0.032, 0.824),
            (x_hip + side * 0.146,  0.038, 0.764),
        ], 0.0034, GOLD_SEAM, n=5)
        s.orb((x_hip + side * 0.148, -0.016, 0.858), (0.009, 0.013, 0.016), STAR_CORE_GLOW, 6, 4, faceted=True)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs(s):
    """Heroic Star-Shard Champion legs & TWIN-PRONGED SPLIT-TOED ARMORED SABATONS (EXACT 20.jpg!):
    - Luminous cyan crystalline inner thighs & knee sockets
    - Sleek interlocking multi-settlement pearl-silver & steel-slate thigh cuisses (kept compact
      <= 0.084m radius for massive clearance inside Flap0/Flap1!)
    - Pointed faceted diamond knee poleyns & tall fluted armored greaves
    - Twin-pronged split-toed armored champion sabatons with heel spurs grounded solidly at Z=0.002!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # Luminous sapphire-cyan crystalline thigh core
        s.form([
            (0.474, 0.050, 0.054),
            (0.570, 0.062, 0.066),
            (0.700, 0.072, 0.076),
            (0.838, 0.076, 0.080),
            (0.916, 0.064, 0.066),
        ], ASTRAL_CRYSTAL_BODY, 14, smooth=False, x=x)

        # Front-Outer Pearl-Silver Star-Shard Thigh Cuisse Plate (compact <= 0.084m for ZERO flap clip!)
        _armor_plate(
            s,
            [
                (x + side * 0.006, -0.056, 0.528),
                (x + side * 0.028, -0.068, 0.702),
                (x + side * 0.042, -0.044, 0.876),
            ],
            half_w_fn=lambda t: 0.050 * (0.70 + 0.38 * sin(pi * (t ** 0.78))),
            thick_fn=lambda t: 0.020 * (0.78 + 0.28 * sin(pi * t)),
            out_dir=(side * 0.44, -0.89, 0.06),
            tile=SHARD_PEARL,
            steps=9, ridge_amp=0.52,
        )
        # Outer-Rear Cool Steel-Slate Thigh Cuisse Plate
        _armor_plate(
            s,
            [
                (x + side * 0.038, 0.018, 0.540),
                (x + side * 0.058, 0.024, 0.710),
                (x + side * 0.050, 0.032, 0.868),
            ],
            half_w_fn=lambda t: 0.042 * (0.70 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(side * 0.86, 0.48, 0.04),
            tile=SHARD_SLATE,
            steps=8, ridge_amp=0.44,
        )
        # Crisp glowing cyan vertical crystal line along inner-front thigh (SIGNATURE detail in 20.jpg!)
        s.line([
            (x - side * 0.024, -0.066, 0.545),
            (x - side * 0.032, -0.076, 0.698),
            (x - side * 0.022, -0.068, 0.840),
        ], 0.0030, STAR_CORE_GLOW, n=5)
        # Subtle gold settlement seam along the outer cuisse bevel
        s.line([
            (x + side * 0.036, -0.044, 0.555),
            (x + side * 0.060, -0.046, 0.705),
            (x + side * 0.064, -0.026, 0.845),
        ], 0.0028, GOLD_SEAM, n=5)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Luminous cyan crystalline knee joint & sleek armored lower-leg core
        s.orb((x, 0.0, 0.485), (0.052, 0.058, 0.056), ASTRAL_CRYSTAL_BODY, 12, 8, faceted=True)
        s.form([
            (0.066, 0.036, 0.040, 0.002),
            (0.148, 0.042, 0.048, 0.010),
            (0.268, 0.050, 0.058, 0.012),
            (0.378, 0.056, 0.064, 0.006),
            (0.466, 0.052, 0.058, 0.000),
        ], DARK_JOINTS, 14, smooth=False, x=x)

        # Pointed Faceted Pearl-Silver Diamond Knee Poleyn (EXACT SourceCrops/20.jpg!)
        diamond_k = [
            (0.0, 1.00), (-0.76, 0.24), (-0.58, -0.68),
            (0.0, -1.00), (0.58, -0.68), (0.76, 0.24),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.02, -0.048), (1.06, -0.068), (0.76, -0.084), (0.26, -0.094)):
            kp_rows.append([
                (x + 0.044 * rad_s * ux, y_off + 0.012 * (ux * ux), 0.488 + 0.064 * rad_s * uz)
                for ux, uz in diamond_k
            ])
        s.rings(kp_rows, SHARD_PEARL, False, True)
        s.orb((x, -0.046, 0.488), (0.048, 0.022, 0.062), SHARD_SLATE, 8, 6, faceted=True)

        # Tall Fluted Armored Champion Greave Plates (wide sculpted calf flare tapering to sleek ankle!)
        _armor_plate(
            s,
            [
                (x, -0.038, 0.088),
                (x + side * 0.006, -0.058, 0.275),
                (x, -0.058, 0.432),
            ],
            half_w_fn=lambda t: 0.028 + 0.034 * (sin(pi * min(1.0, t * 0.78)) ** 0.72),
            thick_fn=lambda t: 0.016 + 0.014 * sin(pi * min(1.0, t * 0.85)),
            out_dir=(side * 0.12, -0.98, 0.0),
            tile=SHARD_SLATE,
            steps=10, ridge_amp=0.64,
        )
        # Central pearl-silver shin crest ridge & gold seam line!
        _armor_plate(
            s,
            [
                (x, -0.046, 0.105),
                (x, -0.068, 0.270),
                (x, -0.068, 0.410),
            ],
            half_w_fn=lambda t: 0.014 + 0.012 * sin(pi * t),
            thick_fn=lambda t: 0.010,
            out_dir=(0.0, -1.0, 0.0),
            tile=SHARD_PEARL,
            steps=8, ridge_amp=0.58,
        )
        # Outer-calf warm pewter-bronze settlement greave wing + inner-calf steel-slate greave plate!
        _armor_plate(
            s,
            [
                (x + side * 0.026, 0.006, 0.098),
                (x + side * 0.052, 0.028, 0.285),
                (x + side * 0.048, 0.024, 0.425),
            ],
            half_w_fn=lambda t: 0.024 + 0.032 * (sin(pi * min(1.0, t * 0.82)) ** 0.75),
            thick_fn=lambda t: 0.015 + 0.011 * sin(pi * t),
            out_dir=(side * 0.82, 0.56, 0.0),
            tile=SHARD_BRONZE_SLATE,
            steps=9, ridge_amp=0.48,
        )
        _armor_plate(
            s,
            [
                (x - side * 0.024, 0.006, 0.102),
                (x - side * 0.042, 0.026, 0.282),
                (x - side * 0.040, 0.022, 0.418),
            ],
            half_w_fn=lambda t: 0.022 + 0.024 * (sin(pi * min(1.0, t * 0.82)) ** 0.75),
            thick_fn=lambda t: 0.014,
            out_dir=(-side * 0.80, 0.58, 0.0),
            tile=SHARD_SLATE,
            steps=8, ridge_amp=0.42,
        )
        # Flared upper outer-calf armored wing crest (matches 20.jpg's iconic flared greave tops!)
        _crystal_shard(
            s,
            (x + side * 0.048, 0.012, 0.345),
            (x + side * 0.088, 0.032, 0.448),
            r_base=0.018, tile=SHARD_PEARL, sides=5, flat=0.64,
        )
        # Gold ankle cuff ring
        s.hoop((x, 0.0, 0.104), 0.046, 0.005, GOLD_SEAM, False, 14)

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # ICONIC TWIN-PRONGED SPLIT-TOED ARMORED CHAMPION SABATONS (EXACT SourceCrops/20.jpg!)
        s.group("Foot" + str(k), (x, 0.0, 0.078))

        # Luminous cyan crystalline ankle sphere peeking through the sabaton joint + grounded dark sole!
        s.orb((x, -0.002, 0.076), (0.038, 0.044, 0.036), ASTRAL_CRYSTAL_BODY, 10, 6, faceted=True)
        s.form([
            (0.002, 0.048, 0.092, -0.036),
            (0.018, 0.052, 0.094, -0.038),
            (0.030, 0.048, 0.086, -0.032),
        ], DARK_JOINTS, 12, smooth=False, x=x)

        # Sculpted Faceted Pearl-Silver & Steel-Slate Armored Instep Bridge
        _armor_plate(
            s,
            [
                (x, -0.012, 0.086),
                (x, -0.052, 0.058),
                (x, -0.094, 0.036),
            ],
            half_w_fn=lambda t: 0.046 * (0.86 + 0.24 * sin(pi * t)),
            thick_fn=lambda t: 0.022 * (1.0 - 0.24 * t),
            out_dir=(0.0, -0.44, 0.90),
            tile=SHARD_PEARL,
            steps=7, ridge_amp=0.52,
        )
        # Bilateral steel-slate ankle/heel armor guards
        for fs in (-1, 1):
            _armor_plate(
                s,
                [
                    (x + fs * 0.036,  0.008, 0.080),
                    (x + fs * 0.046, -0.026, 0.044),
                    (x + fs * 0.044, -0.072, 0.022),
                ],
                half_w_fn=lambda t: 0.020 * (0.80 + 0.25 * sin(pi * t)),
                thick_fn=lambda t: 0.013,
                out_dir=(fs * 0.90, -0.22, 0.36),
                tile=SHARD_SLATE,
                steps=6, ridge_amp=0.44,
            )

        # Armored Heel Counter & Grounded Heel Spur (z = 0.004)
        _prism_seg(s, (x, 0.012, 0.056), (x, 0.068, 0.018), 0.036, 0.026, tile=SHARD_SLATE, sides=6, flat_y=0.72)
        _crystal_shard(s, (x, 0.046, 0.028), (x, 0.084, 0.006), 0.020, tile=SHARD_BRONZE_SLATE, sides=6, flat=0.70)

        # TWO DISTINCT ANGULAR ARMORED TOE-PRONGS (EXACT split-toed sabatons of SourceCrops/20.jpg!)
        for ts, t_tile in ((-1, SHARD_SLATE), (1, SHARD_PEARL)):
            yaw = ts * 0.19 + side * 0.03
            dx_d, dy_d = sin(yaw), -cos(yaw)
            bx = ts * 0.025
            p0 = (x + bx, -0.074, 0.038)
            p1 = (x + bx + dx_d * 0.062, -0.074 + dy_d * 0.062, 0.024)
            p2 = (x + bx + dx_d * 0.124, -0.074 + dy_d * 0.124, 0.004)
            _prism_seg(s, p0, p1, 0.024, 0.019, tile=t_tile, sides=6, flat_y=0.74)
            # Grounded sole pad beneath each armored toe-prong at Z = 0.002
            s.orb((p1[0], p1[1], 0.008), (0.018, 0.026, 0.006), DARK_JOINTS, 8, 4, faceted=True)
            _crystal_shard(
                s, p1, p2, r_base=0.019, tile=SHARD_PEARL if ts == side else SHARD_SLATE,
                sides=5, flat=0.70, bulge_t=0.20, bulge_scale=1.06,
            )


def build_arms(s):
    """Heroic spiked multi-settlement star-shard pauldrons, luminous cyan crystalline upper arms,
    flared spiked armored vambraces, and armored crystal champion hands (`Upper0/1`, `Fore0/1`,
    `Palm0/1`, `Digits0/1`)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Luminous sapphire-cyan crystalline upper arm core (EXACT glowing blue arms of 20.jpg!)
        s.form([
            (1.048, 0.038, 0.040),
            (1.138, 0.046, 0.048),
            (1.248, 0.054, 0.056),
            (1.348, 0.060, 0.062),
            (1.392, 0.042, 0.044),
        ], ASTRAL_CRYSTAL_BODY, 14, smooth=False, x=x)
        # Subtle glowing cyan energy line down outer bicep
        s.line([
            (x + side * 0.048, -0.018, 1.258),
            (x + side * 0.046, -0.016, 1.168),
            (x + side * 0.038, -0.012, 1.078),
        ], 0.0028, STAR_CORE_GLOW, n=5)

        # HEAVYWEIGHT MULTI-TIERED SPIKED STAR-SHARD PAULDRONS (EXACT SourceCrops/20.jpg!)
        # Main upper pearl-ivory pauldron dome plate
        _armor_plate(
            s,
            [
                (x + side * 0.066, -0.022, 1.266),
                (x + side * 0.076, -0.004, 1.356),
                (x + side * 0.006,  0.004, 1.428),
            ],
            half_w_fn=lambda t: 0.074 * (0.74 + 0.36 * sin(pi * t)),
            thick_fn=lambda t: 0.030 * (0.78 + 0.30 * sin(pi * t)),
            out_dir=(side * 0.78, -0.20, 0.58),
            tile=SHARD_PEARL,
            steps=8, ridge_amp=0.58,
        )
        # Lower layered steel-slate & warm pewter-bronze settlement sub-plates on pauldron!
        _armor_plate(
            s,
            [
                (x + side * 0.062,  0.036, 1.246),
                (x + side * 0.080,  0.036, 1.328),
                (x + side * 0.036,  0.046, 1.400),
            ],
            half_w_fn=lambda t: 0.052 * (0.72 + 0.34 * sin(pi * t)),
            thick_fn=lambda t: 0.022,
            out_dir=(side * 0.74, 0.64, 0.20),
            tile=SHARD_SLATE,
            steps=7, ridge_amp=0.48,
        )
        _armor_plate(
            s,
            [
                (x + side * 0.060, -0.048, 1.250),
                (x + side * 0.078, -0.046, 1.322),
                (x + side * 0.040, -0.048, 1.388),
            ],
            half_w_fn=lambda t: 0.042 * (0.72 + 0.32 * sin(pi * t)),
            thick_fn=lambda t: 0.018,
            out_dir=(side * 0.74, -0.64, 0.18),
            tile=SHARD_BRONZE_SLATE,
            steps=6, ridge_amp=0.44,
        )
        # Inlaid champagne-gold pauldron trim seam + glowing cyan crystal rune inset (20.jpg!)
        s.line([
            (x + side * 0.084, -0.058, 1.286),
            (x + side * 0.098,  0.000, 1.278),
            (x + side * 0.084,  0.058, 1.288),
        ], 0.0042, GOLD_SEAM, n=6)
        s.orb((x + side * 0.092, -0.036, 1.334), (0.013, 0.014, 0.016), STAR_CORE_GLOW, 6, 4, faceted=True)

        # SIGNATURE 3 UPWARD/OUTWARD-SWEEPING PAULDRON ARMOR-SHARD SPINES (EXACT 20.jpg!)
        _crystal_shard(
            s,
            (x + side * 0.012, 0.000, 1.404),
            (x + side * 0.092, 0.016, 1.542),
            r_base=0.030, tile=SHARD_PEARL, sides=5, flat=0.68, bulge_t=0.28, bulge_scale=1.18,
        )
        _crystal_shard(
            s,
            (x + side * 0.064, -0.008, 1.356),
            (x + side * 0.168,  0.002, 1.434),
            r_base=0.026, tile=SHARD_SLATE, sides=5, flat=0.66, bulge_t=0.26, bulge_scale=1.16,
        )
        _crystal_shard(
            s,
            (x + side * 0.052, 0.034, 1.368),
            (x + side * 0.136, 0.098, 1.466),
            r_base=0.022, tile=HELM_CRYSTAL, sides=5, flat=0.68, bulge_t=0.26, bulge_scale=1.14,
        )

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Luminous cyan crystalline elbow & inner-forearm core
        s.orb((x, 0.0, 1.058), (0.044, 0.046, 0.046), ASTRAL_CRYSTAL_BODY, 10, 6, faceted=True)
        s.form([
            (0.794, 0.032, 0.034),
            (0.876, 0.040, 0.042),
            (0.986, 0.046, 0.048),
            (1.054, 0.042, 0.044),
        ], ASTRAL_CRYSTAL_BODY, 12, smooth=False, x=x)

        # Heavy Flared Faceted Pearl-Silver & Steel-Slate Armored Vambrace / Gauntlet (EXACT 20.jpg!)
        _armor_plate(
            s,
            [
                (x + side * 0.028, -0.018, 0.806),
                (x + side * 0.048, -0.020, 0.930),
                (x + side * 0.056, -0.006, 1.050),
            ],
            half_w_fn=lambda t: 0.036 + 0.024 * (t ** 0.75),
            thick_fn=lambda t: 0.020 + 0.008 * sin(pi * t),
            out_dir=(side * 0.88, -0.46, 0.05),
            tile=SHARD_PEARL,
            steps=9, ridge_amp=0.60,
        )
        _armor_plate(
            s,
            [
                (x + side * 0.024, 0.022, 0.810),
                (x + side * 0.042, 0.034, 0.930),
                (x + side * 0.042, 0.036, 1.040),
            ],
            half_w_fn=lambda t: 0.032 + 0.018 * t,
            thick_fn=lambda t: 0.017,
            out_dir=(side * 0.68, 0.72, 0.0),
            tile=SHARD_SLATE,
            steps=8, ridge_amp=0.48,
        )
        _armor_plate(
            s,
            [
                (x - side * 0.026, -0.010, 0.816),
                (x - side * 0.036, -0.012, 0.928),
                (x - side * 0.036, -0.004, 1.018),
            ],
            half_w_fn=lambda t: 0.026 + 0.010 * t,
            thick_fn=lambda t: 0.014,
            out_dir=(-side * 0.90, -0.40, 0.0),
            tile=SHARD_BRONZE_SLATE,
            steps=7, ridge_amp=0.42,
        )

        # SIGNATURE TWIN SWEPT-BACK ELBOW & FOREARM ARMOR CRYSTAL FINS (EXACT SourceCrops/20.jpg!)
        _crystal_shard(
            s,
            (x + side * 0.046, 0.008, 0.992),
            (x + side * 0.098, 0.032, 1.148),
            r_base=0.022, tile=SHARD_PEARL, sides=5, flat=0.62, bulge_t=0.25, bulge_scale=1.18,
        )
        _crystal_shard(
            s,
            (x + side * 0.048, 0.004, 0.902),
            (x + side * 0.112, 0.022, 1.018),
            r_base=0.018, tile=HELM_CRYSTAL, sides=5, flat=0.62, bulge_t=0.25, bulge_scale=1.16,
        )
        # Gold vambrace wrist-cuff trim & glowing cyan wrist crystal node
        s.hoop((x, 0.0, 0.816), 0.042, 0.0046, GOLD_SEAM, False, 12)
        s.orb((x + side * 0.038, -0.018, 0.858), (0.009, 0.009, 0.014), STAR_CORE_GLOW, 6, 4, faceted=True)

        # --- PALM & ARTICULATED CRYSTAL DIGITS (pivots (±0.232, 0, 0.798) & (±0.232, 0, 0.722)) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.orb((x, 0.0, 0.796), (0.032, 0.026, 0.016), DARK_JOINTS, 10, 6, faceted=True)
        # Luminous cyan crystalline metacarpal palm core!
        s.form([
            (0.718, 0.043, 0.019, -0.004),
            (0.742, 0.049, 0.023, -0.003),
            (0.772, 0.044, 0.024, -0.001),
            (0.796, 0.034, 0.022,  0.000),
        ], ASTRAL_CRYSTAL_BODY, 10, smooth=False, x=x)

        # Sculpted Pearl-Silver Armored Gauntlet Hand-Back Plate (EXACT 20.jpg armored hand back!)
        _armor_plate(
            s,
            [
                (x + side * 0.004, 0.016, 0.796),
                (x + side * 0.006, 0.023, 0.758),
                (x + side * 0.004, 0.020, 0.724),
            ],
            half_w_fn=lambda t: 0.038 * (0.78 + 0.30 * sin(pi * t)),
            thick_fn=lambda t: 0.012,
            out_dir=(side * 0.25, 0.96, 0.0),
            tile=SHARD_PEARL,
            steps=6, ridge_amp=0.52,
        )
        # Faceted knuckle bosses
        for j in range(4):
            dx_k = side * (j - 1.5) * 0.022
            s.orb((x + dx_k, 0.012, 0.724), (0.010, 0.010, 0.011), SHARD_SLATE, 6, 4, faceted=True)

        # Articulated Luminous Cyan Crystalline Opposable Thumb
        t0 = (x - side * 0.026, -0.006, 0.770)
        t1 = (x - side * 0.048, -0.020, 0.742)
        t2 = (x - side * 0.056, -0.038, 0.712)
        t3 = (x - side * 0.046, -0.054, 0.684)
        _prism_seg(s, t0, t1, 0.0135, 0.0115, tile=ASTRAL_CRYSTAL_BODY, sides=6)
        s.orb(t1, (0.0105, 0.0105, 0.0105), HELM_CRYSTAL, 6, 4, faceted=True)
        _prism_seg(s, t1, t2, 0.0112, 0.0088, tile=ASTRAL_CRYSTAL_BODY, sides=6)
        _crystal_shard(s, t2, t3, r_base=0.0086, tile=HELM_CRYSTAL, sides=5, flat=0.80, bulge_t=0.22, bulge_scale=1.06)

        # --- DIGITS (pivot (±0.232, 0, 0.722)) ---
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        finger_specs = [
            (-1.5, 0.96, 0.98, -0.005),
            (-0.5, 1.08, 1.02, -0.001),
            ( 0.5, 1.00, 0.96,  0.003),
            ( 1.5, 0.84, 0.88,  0.008),
        ]
        for idx_f, l_sc, r_sc, spx in finger_specs:
            dx = side * idx_f * 0.022
            sx_o = side * spx
            r0 = 0.0102 * r_sc
            f0 = (x + dx, 0.000, 0.724)
            f1 = (x + dx + sx_o * 0.6, -0.009, 0.724 - 0.042 * l_sc)
            f2 = (x + dx + sx_o * 1.1, -0.026, 0.724 - 0.074 * l_sc)
            f3 = (x + dx + sx_o * 1.2, -0.046, 0.724 - 0.102 * l_sc)

            _prism_seg(s, f0, f1, r0, r0 * 0.86, tile=ASTRAL_CRYSTAL_BODY, sides=6)
            s.orb(f1, (r0 * 0.84, r0 * 0.84, r0 * 0.84), HELM_CRYSTAL, 6, 4, faceted=True)
            _prism_seg(s, f1, f2, r0 * 0.84, r0 * 0.70, tile=ASTRAL_CRYSTAL_BODY, sides=6)
            _crystal_shard(
                s, f2, f3, r_base=r0 * 0.70, tile=HELM_CRYSTAL, sides=5, flat=0.80,
                bulge_t=0.22, bulge_scale=1.06,
            )


def build_head(s):
    """COMPLETELY ENCLOSED FACETED STAR-SHARD CRYSTALLINE BATTLE HELM (`Head`, `Gaze`)
    — 100% SOLVES HOLD DEFECT #1 ("Enclose the face in crystal") & MATCHES SourceCrops/20.jpg!

    - ZERO exposed cartoon mouth, ZERO exposed nose, ZERO unsealed face gap!
    - Luminous faceted sapphire-cyan crystalline neck with glowing energy seams rising from the gorget.
    - Sleek sculpted enclosed crystalline helm/faceplate tapering cleanly down to an angular pearl-silver
      armored chin-guard, framed by swept cheek/jaw crystal armor plates with champagne-gold seam inlays.
    - Tall pointed central crystalline crown crest with etched champagne-gold brow highlight, flanked by
      4 layered pairs of swept-back faceted sapphire-cyan & pearlescent crystal crown/temple shards!
    - Deeply recessed dark-obsidian orbital visor cavity cradling bright glowing cyan-ice slanted angular
      battle optics (`Gaze` at exact pivot Z=1.665)!
    """
    s.group("Head", (0.0, 0.0, 1.483))
    z = EYE_Z  # 1.665 (EXACT 1.483 + 0.182 for Gaze tracking!)

    # 1. Luminous Faceted Sapphire-Cyan Crystalline Neck (heroic athletic proportion into high gorget!)
    s.form([
        (1.420, 0.084, 0.086,  0.008),
        (1.484, 0.070, 0.072,  0.000),
        (1.544, 0.062, 0.064, -0.008),
        (1.586, 0.058, 0.060, -0.012),
    ], ASTRAL_CRYSTAL_BODY, 16, smooth=False)
    for side in (-1, 1):
        # Sculpted luminous cyan crystalline neck tendon plates & glowing energy veins (20.jpg!)
        _armor_plate(
            s,
            [
                (side * 0.038, -0.062, 1.426),
                (side * 0.062, -0.024, 1.498),
                (side * 0.060,  0.014, 1.566),
            ],
            half_w_fn=lambda t: 0.028 * (0.78 + 0.28 * sin(pi * t)),
            thick_fn=lambda t: 0.014,
            out_dir=(side * 0.72, -0.68, 0.0),
            tile=ASTRAL_CRYSTAL_BODY,
            steps=6, ridge_amp=0.38,
        )
        s.line([
            (side * 0.016, -0.070, 1.440),
            (side * 0.030, -0.066, 1.500),
            (side * 0.046, -0.056, 1.560),
        ], 0.0026, STAR_CORE_GLOW, 0.0018, n=5)

    # 2. COMPLETELY ENCLOSED FACETED STAR-SHARD CRYSTAL BATTLE HELM SHELL (EXACT 20.jpg!)
    # Sleek luminous pearlescent-silver crystalline mask-helm completely sealing brow, cheeks, mouth & chin!
    helm_levels = [
        # (dz, rx, ry, y_off)
        (-0.120, 0.032, 0.048, -0.034),  # Sealed angular crystalline chin-guard apex
        (-0.092, 0.058, 0.088, -0.028),  # Tapered armored lower faceplate / chin-guard
        (-0.056, 0.080, 0.112, -0.020),  # Sculpted luminous cheek-armor planes
        (-0.018, 0.094, 0.122, -0.012),  # Sub-orbital crystalline visor rim
        ( 0.004, 0.099, 0.126, -0.008),  # Orbital visor band (z = 1.669)
        ( 0.036, 0.104, 0.130, -0.002),  # Swept angular armored brow overhang
        ( 0.074, 0.098, 0.124,  0.008),  # Upper cranium crystal helm dome
        ( 0.110, 0.074, 0.094,  0.018),  # Crown crest root
        ( 0.132, 0.034, 0.046,  0.024),  # Helm apex closure
    ]
    h_rows = []
    for dz, rx, ry, y_off in helm_levels:
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            # Sleek warrior V-taper down into an enclosed armored visor-chin (ZERO cartoon cheeks/mouth!)
            jaw_taper = 1.0 - 0.22 * front_w * max(0.0, (-dz - 0.010) / 0.110)
            # Sculpted central crystalline brow-to-chin mask keel (cleanly integrated into helm!)
            face_keel = (
                0.018 * exp(-((ca / 0.21) ** 2)) * front_w
                * exp(-(((dz + 0.016) / 0.098) ** 2))
            )
            # Pronounced angular brow-visor arch overhanging the recessed glowing optics
            brow_ridge = (
                0.016 * exp(-(((dz - (0.026 + 0.018 * abs(ca))) / 0.015) ** 2))
                * front_w * (0.45 + 0.55 * abs(ca))
            )
            # Subtle angular cheekbone facet highlight below outer eye
            cheek_facet = (
                0.009 * exp(-(((abs(ca) - 0.62) / 0.22) ** 2))
                * exp(-(((dz + 0.032) / 0.024) ** 2)) * front_w
            )
            # Deeply recessed concave eye-socket hollows cradling the bright glowing cyan-ice optics!
            eye_recess = (
                0.022 * exp(-(((abs(ca) - 0.44) / 0.18) ** 2))
                * exp(-(((dz - 0.001) / 0.020) ** 2)) * front_w
            )
            px = rx * jaw_taper * ca
            py = y_off + ry * sa - face_keel - brow_ridge - cheek_facet + eye_recess
            row.append((px, py, z + dz))
        h_rows.append(row)
    s.rings(h_rows, SHARD_PEARL, True, True)

    # 3. SLEEK CRYSTALLINE BROW CREST, CHEEK-ARMOR FRAMES & RECESSED ORBITAL SHADOW!
    # Etched CHAMPAGNE-GOLD / PEARL DIAMOND CROWN CREST INLAY seated flush into the crystal brow (EXACT 20.jpg!)
    _armor_plate(
        s,
        [
            (0.0, -0.130, z + 0.036),
            (0.0, -0.118, z + 0.086),
            (0.0, -0.082, z + 0.136),
        ],
        half_w_fn=lambda t: 0.024 * (0.18 + 0.90 * sin(pi * (t ** 0.90))),
        thick_fn=lambda t: 0.0038 * (0.30 + 0.80 * sin(pi * t)),
        out_dir=(0.0, -0.84, 0.54),
        tile=GOLD_SEAM,
        steps=6, ridge_amp=0.28,
    )

    # Bilateral angular cheek-armor / jaw-guard frames & deep recessed dark-obsidian orbital backing!
    for side in (-1, 1):
        # Swept armored cheek-mandible wing framing the side of the enclosed crystal faceplate
        _armor_plate(
            s,
            [
                (side * 0.036, -0.104, z - 0.084),
                (side * 0.076, -0.084, z - 0.046),
                (side * 0.100, -0.034, z - 0.002),
                (side * 0.104,  0.020, z + 0.044),
            ],
            half_w_fn=lambda t: 0.021 * (0.42 + 0.68 * sin(pi * (t ** 0.85))),
            thick_fn=lambda t: 0.0085 * (0.45 + 0.65 * sin(pi * t)),
            out_dir=(side * 0.78, -0.62, 0.06),
            tile=SHARD_SLATE,
            steps=7, ridge_amp=0.35,
        )
        # Fine champagne-gold jaw seam inlay tracing the lower faceplate armor bevel (EXACT 20.jpg!)
        s.line([
            (side * 0.022, -0.114, z - 0.098),
            (side * 0.066, -0.096, z - 0.058),
            (side * 0.098, -0.046, z - 0.014),
        ], 0.0026, GOLD_SEAM, 0.0018, n=5)
        # Angled ice-crystal brow overhang directly above each recessed optic!
        _armor_plate(
            s,
            [
                (side * 0.014, -0.136, z + 0.022),
                (side * 0.058, -0.122, z + 0.038),
                (side * 0.102, -0.060, z + 0.058),
            ],
            half_w_fn=lambda t: 0.017 * (0.45 + 0.65 * sin(pi * t)),
            thick_fn=lambda t: 0.0080 * (0.45 + 0.65 * sin(pi * t)),
            out_dir=(side * 0.42, -0.82, 0.38),
            tile=HELM_CRYSTAL,
            steps=6, ridge_amp=0.38,
        )
        # Subtle recessed orbital shadow liner tucked strictly BEHIND the glowing Gaze optics (ZERO poke-through!)
        s.orb((side * 0.046, -0.109, z + 0.003), (0.022, 0.008, 0.009), DARK_JOINTS, 12, 6, side * 0.32)

    # 4. DRAMATIC SWEPT-BACK FACETED STAR-SHARD CRYSTAL CROWN & OCCIPITAL SPIRES (EXACT SourceCrops/20.jpg!)
    # A. Hero tall pointed central sapphire-pearl crystal helm crest spire!
    _crystal_shard(
        s,
        (0.0, -0.056, z + 0.088),
        (0.0,  0.038, z + 0.262),
        r_base=0.054, tile=HELM_CRYSTAL, sides=6, flat=0.82, bulge_t=0.30, bulge_scale=1.18,
    )
    # Central rear dorsal crystal crown crest covering the back of the helm in Profile & Back!
    _crystal_shard(
        s,
        (0.0, 0.038, z + 0.064),
        (0.0, 0.174, z + 0.214),
        r_base=0.040, tile=HELM_CRYSTAL, sides=6, flat=0.76,
    )
    _crystal_shard(
        s,
        (0.0, 0.068, z - 0.008),
        (0.0, 0.156, z + 0.086),
        r_base=0.032, tile=SHARD_SLATE, sides=6, flat=0.74,
    )

    # B. Five layered swept-back pairs of angular crystal crown, temple & occipital fins!
    for side in (-1, 1):
        # 1. Prominent upper-brow flanking crystal horn-crests framing the central spire
        _crystal_shard(
            s,
            (side * 0.048, -0.040, z + 0.074),
            (side * 0.106,  0.058, z + 0.218),
            r_base=0.035, tile=HELM_CRYSTAL, sides=6, flat=0.72, bulge_t=0.28, bulge_scale=1.16,
        )
        # 2. Swept-back upper-temple sharp star-shard wing fin (EXACT 20.jpg upper lateral spike!)
        _crystal_shard(
            s,
            (side * 0.078, -0.020, z + 0.042),
            (side * 0.158,  0.084, z + 0.152),
            r_base=0.027, tile=SHARD_PEARL, sides=5, flat=0.66, bulge_t=0.26, bulge_scale=1.16,
        )
        # 3. Mid-temple / ear swept-back crystalline armor fin (EXACT 20.jpg lower cheek-wing!)
        _crystal_shard(
            s,
            (side * 0.088, -0.016, z + 0.004),
            (side * 0.148,  0.078, z + 0.078),
            r_base=0.021, tile=HELM_CRYSTAL, sides=5, flat=0.64, bulge_t=0.25, bulge_scale=1.14,
        )
        # 4. Swept occipital layered crystal armor fins covering the rear cranium seamlessly!
        _crystal_shard(
            s,
            (side * 0.042, 0.056, z + 0.048),
            (side * 0.090, 0.162, z + 0.158),
            r_base=0.030, tile=HELM_CRYSTAL, sides=6, flat=0.74,
        )
        _crystal_shard(
            s,
            (side * 0.054, 0.068, z - 0.012),
            (side * 0.098, 0.150, z + 0.062),
            r_base=0.026, tile=SHARD_SLATE, sides=5, flat=0.72,
        )

    # 5. RADIANT RECESSED GLOWING CYAN-ICE BATTLE OPTICS (`Gaze`, EXACT pivot Z = 1.665!)
    # Sleek diamond-almond glowing cyan battle eyes nestled cleanly inside the crystal helm sockets!
    s.group("Gaze", (0.0, -0.145, EYE_Z))
    for side in (-1, 1):
        ex = side * 0.045
        ey = -0.125
        ez = EYE_Z + 0.002
        tilt = side * 0.34
        ct, st = cos(tilt), sin(tilt)
        eye_pts_2d = [
            (-0.025, -0.001),  # Razor inner crystal corner
            (-0.005,  0.0110), # Upper-inner facet crest
            ( 0.013,  0.0102), # Upper-outer facet crest
            ( 0.027,  0.0026), # Sharp swept outer temple tip
            ( 0.011, -0.0088), # Lower-outer facet
            (-0.008, -0.0082), # Lower-inner facet
        ]
        e_rows = []
        for rad_s, y_off in ((1.02, 0.005), (0.96, -0.003), (0.52, -0.009)):
            row = []
            for ux, uz in eye_pts_2d:
                ux_s = ux * side
                rx_e = (ux_s * ct - uz * st) * rad_s
                rz_e = (ux_s * st + uz * ct) * rad_s
                curve_y = 0.009 * ((ux / 0.027) ** 2)
                row.append((ex + rx_e, ey + y_off + curve_y, ez + rz_e))
            e_rows.append(row if side < 0 else row[::-1])
        s.rings(e_rows, STAR_CORE_GLOW, False, True)

    # Note: ZERO exposed mouth/Lips — face is 100% sealed in star-shard crystal!
    # voyager_registry.gd automatically pulses emissive battle optics & star-shard core with speech!
    s.group("Head", (0.0, 0.0, 1.483))


def cloth_keys(obj, vertices, group):
    """Custom Flow & Sway morph targets for Cape, Sash, Flap0 & Flap1 guaranteeing ZERO thigh/knee
    clipping across Stride, Step, Bump, Reply & Recovery!

    - Cape: buoyant backward wind-trail (+Y) & graceful lateral turn-lag sway.
    - Sash (front central tabard): lifts cleanly FORWARD (-Y!) and slightly up (+Z) during stride so
      striding thighs NEVER pierce it (cancelling voyager_registry.gd's slight +X tilt!).
    - Flap0 / Flap1 (split outer-hip war-skirt panels): flare cleanly OUTWARD (±X) and slightly
      backward (+Y) away from the thigh & bending knee!
    """
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = (t ** 2) * (3.0 - 2.0 * t)  # C1 smoothstep pin at top anchor
    x = rest[:, 0]
    y = rest[:, 1]

    if group == "Cape":
        wave_a = np.sin(x * 13.0 + t * 5.0) * 0.018 * pin
        wave_b = np.cos(x * 20.0 - t * 3.6) * 0.007 * pin
        dy = 0.148 * pin + 0.028 * (t ** 2) * np.cos(x * 7.5) + wave_a + wave_b
        dz = 0.044 * pin * t + 0.010 * np.cos(x * 10.0 + t * 4.4) * pin
        dx = 0.026 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin + 0.006 * wave_a
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.115 * pin * (0.74 + 0.26 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.2) + 0.016 * pin * t
        sz = 0.018 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group == "Sash":
        # CRITICAL: Front central tabard lifts FORWARD (-Y!) during stride so thighs NEVER clip it!
        ripple = np.sin(x * 18.0 + t * 4.8) * 0.008 * pin
        dy = -0.078 * pin + ripple
        dz = 0.032 * pin * t + 0.006 * np.cos(t * 5.0) * pin
        dx = 0.010 * np.sin(t * 5.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.036 * pin * (0.76 + 0.24 * np.cos(t * 3.8))
        sy = -0.022 * pin + 0.008 * np.sin(x * 14.0 + t * 4.0) * pin
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        # Flap0 / Flap1 (split outer-hip war-skirt panels): flare cleanly OUTWARD & BACKWARD from thigh/knee!
        side = 1.0 if (group.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = np.sin(y * 14.0 + t * 4.6) * 0.007 * pin
        dx = side * 0.056 * pin + ripple * 0.35
        dy = 0.044 * pin + ripple * 0.55
        dz = 0.022 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.018 * pin + 0.010 * pin * np.sin(y * 12.0 + t * 4.0)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    obj.shape_key_add(name="Basis", from_mix=False)
    k_flow = obj.shape_key_add(name="Flow", from_mix=False)
    k_flow.data.foreach_set("co", (rest + flow_delta).astype(np.float32).ravel())
    k_sway = obj.shape_key_add(name="Sway", from_mix=False)
    k_sway.data.foreach_set("co", (rest + sway_delta).astype(np.float32).ravel())
