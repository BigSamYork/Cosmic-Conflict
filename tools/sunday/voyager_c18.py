"""#18 Xylar — "The Chitinous Void-Stalker" (Team 1 — Atelier Solaris Overhaul, Astra Seat #1).

Lead PBR Surface, Creature Sculptor & GIMP 3.2 Artist: Marcus Korr
"Four hands keep a rescue net open against a gale."

Key Engineering & Aesthetic Upgrades over ChatGPT's Refit4:
- Cinema-grade iridescent violet-obsidian & aquamarine-emerald chitin exoskeleton strictly
  faithful to SourceCrops/18.jpg's razor-sharp predator silhouette:
  * Wide cobra-hood / trilobite flared cranial carapace crest (`Head`, pivot (0, 0, 1.483))
    with scalloped violet lateral flanges, swept aquamarine crown flutes, raised sagittal
    keel, recessed hexagonal-faceted dark optical sockets, narrow slanted glowing icy-cyan
    predator eyes (NO cartoon pupils!), tapered armored snout & striated labium
  * Articulated predatory cheek mandibles (`Mandible0`/`Mandible1`, pivots (±0.054, -0.096, 1.600))
    with chitinous cheek-root plates curving down into razor-sharp serrated ivory-lavender
    fangs that flare cleanly apart on `rotation.z` during speech!
  * Dark oxidized-bronze fibrous muscular neck with 5 articulated throat rings framed by
    an upturned iridescent teal-violet chitin gorget collar
  * Broad winged bilateral pectoral carapace plates with sculpted organic carapace flutes,
    5-tier overlapping celadon-sage V-chevron abdominal carapace, dark-bronze striated flanks,
    and overlapping beetle-wing dorsal scapular & spinal ridge armor on the back
- Four Menacing Articulated Clawed Void-Stalker Arms:
  * Primary arms (`Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`) with spiked iridescent
    pauldrons (strictly <= 1.442 m for clean Seat #1 framing!), muscular celadon-sage
    biceps, flared bladed 3-spined dorsal forearm gauntlets tapering cleanly to Seat #1
    wrists, and 4-fingered articulated dark-chitin hands tipped with curved ivory talons
  * Auxiliary lower insectoid pincer arms (`Aux0`/`Aux1`, pivots (±0.171, 0.015, 1.215))
    emerging from dark-bronze lower thoracic sockets, sweeping cleanly clear of primary
    sleeves & elbows in Front/Profile/Back AND spreading gracefully during Astra Seat #1
    transponder key validation (`XYLAR_READER_GAP_MM < 4.0 mm`)!
- Weathered Deep-Plum Woven Expedition Collar-Shawl, Split Tattered Void-Cloth Hip Panels
  (`Flap0`/`Flap1`, pivots (±0.095, 0, 0.913) with custom `cloth_keys()` Flow/Sway), and
  Fitted Saddle-Leather & Hammered-Brass Transponder-Fence Belt, Oblique Sling & Pouches —
  positioned to showcase 100% of Xylar's iconic chitin torso & flared thigh armor!
- Aggressive Flared Spiked Thigh Cuisses, Rounded Luminous Teal Kneecaps, Bladed Shin
  Greaves with Dual Rear Calf Spurs, and Planted 3-Toed Taloned Insectoid Feet (`Foot0/1`)
- Paired with 2048x1536 Nano Banana Pro + GIMP 3.2 PBR atlases (`v18_albedo/normal/orm.png`)

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Palette & Finish matching paint_v18.py tiles 0..11
PALETTE = "4a3e6e 3f7d86 7c968b 5d4137 96f8ff"
FINISH = ["353248", "3b2d4a", "5c3e2c", "cfc7d2", "183645"]
TILE_OVERRIDES = {10: "2a404c", 11: "bc9353"}
SURFACE_KINDS = {
    0: "chitin",
    1: "chitin",
    2: "chitin",
    3: "skin",
    4: "signal",
    5: "chitin",
    6: "cloth",
    7: "leather",
    8: "skin",
    9: "glass",
    10: "cloth",
    11: "brass",
}

# Material tile constants
CHITIN_VIOLET = 0    # Deep iridescent violet-indigo exoskeleton plates
CHITIN_TEAL = 1      # Hero luminous seafoam-aquamarine / emerald chitin crests
CHITIN_SAGE = 2      # Muted celadon-sage stacked V-chevron & bicep plates
SINEW_BRONZE = 3     # Warm dark-umber / oxidized-bronze fibrous under-cuticle
EYE_GLOW = 4         # Emissive icy turquoise-cyan alien eyes (Material 1)
CHITIN_DARK = 5      # Deep void-obsidian / gunmetal-slate talon & joint chitin
CLOTH_PLUM = 6       # Weathered deep-plum woven expedition wool twill
LEATHER = 7          # Oil-weathered espresso saddle leather fence harness
IVORY_FANG = 8       # Striated pale lavender-bone fangs, talons & spine tips
EYE_FACET = 9        # Glossy obsidian-teal hexagonal ommatidia optical bezel
CLOTH_LINING = 10    # Nocturnal indigo-teal woven inner cloth lining
BRASS = 11           # Aged hammered salvage brass clasps & buckles


def _bezier(pts, t):
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=CLOTH_LINING, edge_tile=None, edge_radius=0.0028):
    """Build a double-sided cloth sheet with real thickness and optional hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _chitin_blade(s, pts, w_start, w_end, d_start, d_end, tile, n=12, ridge_sharp=0.28):
    """Swept organic sculpted chitin armor plate / blade with crisp dorsal keel ridge."""
    p_vecs = [Vector(p) for p in pts]
    m = len(p_vecs)
    rows = []
    # Compute smooth Frenet-like frame
    tang0 = (p_vecs[1] - p_vecs[0]).normalized()
    ref = Vector((0.0, -1.0, 0.0))
    if abs(tang0.dot(ref)) > 0.90:
        ref = Vector((1.0, 0.0, 0.0))
    u_vec = (ref - tang0 * ref.dot(tang0)).normalized()
    for idx, p in enumerate(p_vecs):
        t = idx / float(max(m - 1, 1))
        tang = (p_vecs[min(idx + 1, m - 1)] - p_vecs[max(idx - 1, 0)]).normalized()
        u_vec = (u_vec - tang * u_vec.dot(tang)).normalized()
        v_vec = tang.cross(u_vec).normalized()
        # Smooth organic leaf taper at endpoints
        env = sin(pi * (0.08 + 0.84 * t)) ** 0.55 if m > 3 else 1.0
        w = (w_start + (w_end - w_start) * t) * (0.35 + 0.65 * env)
        d = (d_start + (d_end - d_start) * t) * (0.35 + 0.65 * env)
        row = []
        for k in range(n):
            a = tau * k / n
            ca, sa = cos(a), sin(a)
            # Crisp central chitin dorsal keel along +u_vec (ca > 0)
            keel = ridge_sharp * (max(0.0, ca) ** 2.6)
            pt = p + u_vec * (d * (ca + keel)) + v_vec * (w * sa)
            row.append(tuple(pt))
        rows.append(row)
    s.rings(rows, tile, True, True)


def _dorsal_fin(s, base_a, base_b, tip_pt, thickness, tile, tip_tile=None):
    """Razor-sharp triangular/swept insectoid dorsal spine fin (for pauldrons, forearms, thighs, calves)."""
    a = Vector(base_a)
    b = Vector(base_b)
    tip = Vector(tip_pt)
    mid = a.lerp(b, 0.5)
    span = (b - a)
    reach = (tip - mid)
    side_n = span.cross(reach)
    if side_n.length < 1e-6:
        side_n = Vector((0.0, 0.0, 1.0))
    else:
        side_n = side_n.normalized()

    # Build 6-ring tapered curved fin from root (a..b) to razor tip
    rows = []
    for k, frac in enumerate((0.0, 0.18, 0.45, 0.72, 0.90, 1.0)):
        c_a = a.lerp(tip, frac)
        c_b = b.lerp(tip, frac)
        c_mid = c_a.lerp(c_b, 0.5)
        th = thickness * ((1.0 - frac) ** 0.85) + 0.0006
        sec = [
            tuple(c_a),
            tuple(c_a.lerp(c_mid, 0.5) + side_n * (th * 0.85)),
            tuple(c_mid + side_n * th),
            tuple(c_b.lerp(c_mid, 0.5) + side_n * (th * 0.85)),
            tuple(c_b),
            tuple(c_b.lerp(c_mid, 0.5) - side_n * (th * 0.85)),
            tuple(c_mid - side_n * th),
            tuple(c_a.lerp(c_mid, 0.5) - side_n * (th * 0.85)),
        ]
        rows.append(sec)
    s.rings(rows, tile, False, True)
    if tip_tile is not None:
        # Subtle ivory-keratin razor point cap
        s.bar(mid.lerp(tip, 0.68), tip + reach.normalized() * 0.005, max(thickness * 0.55, 0.003), tip_tile, 0.0006, n=6, hard=True)


def _strap_ribbon(s, path, half_w, half_t, tile, stitch_tile=None):
    """Build a crisp flat beveled saddle-leather strap along a 3D path."""
    pts = [Vector(p) for p in path]
    rows = []
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x, p.y, 0.0))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        sec = []
        for u, v in (
            (-1.0, -0.55), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.55),
            (1.0, 0.55), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.55),
        ):
            sec.append(tuple(p + across * (u * half_w) + outward * (v * half_t)))
        rows.append(sec)
    s.rings(rows, tile, True, True)
    if stitch_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0011, stitch_tile, n=5)


def build(s):
    build_torso(s)
    build_flaps(s)
    build_legs(s)
    build_primary_arms(s)
    build_auxiliary_arms(s)
    build_head_and_mandibles(s)


# ==============================================================================
# 1. CHEST: FIBROUS BRONZE THORAX, WINGED PECTORALS, 5-TIER V-CHEVRON ABDOMEN,
#    UPTURNED CHITIN GORGET, EXPEDITION COLLAR-SHAWL & TRANSPONDER-FENCE HARNESS
# ==============================================================================
def build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1a. Warm Dark-Bronze Fibrous Under-Thorax & Muscular Neck Core
    s.form([
        (0.790, 0.088, 0.076),
        (0.865, 0.138, 0.098),
        (0.945, 0.120, 0.092),
        (1.020, 0.118, 0.094),
        (1.110, 0.134, 0.104),
        (1.205, 0.158, 0.116),
        (1.295, 0.180, 0.124),
        (1.368, 0.174, 0.114),
        (1.425, 0.092, 0.086),
        (1.468, 0.068, 0.070, -0.008),
        (1.525, 0.062, 0.066, -0.012),
    ], SINEW_BRONZE, 36)

    # Anatomical fibrous neck sternocleidomastoid tendons + crisp segmented dark throat bands
    for side in (-1, 1):
        s.line([
            (side * 0.015, -0.084, 1.396),
            (side * 0.036, -0.066, 1.448),
            (side * 0.050, -0.038, 1.502),
        ], 0.014, SINEW_BRONZE, 0.010, n=10)
        s.line([
            (side * 0.048, -0.048, 1.404),
            (side * 0.062, -0.014, 1.452),
            (side * 0.056, 0.020, 1.504),
        ], 0.013, SINEW_BRONZE, 0.009, n=10)
    for k in range(4):
        h_n = 1.430 + k * 0.021
        r_n = 0.068 - 0.002 * k
        s.line([
            (r_n * sin(a), -0.010 - r_n * 0.96 * cos(a), h_n - 0.007 * cos(a))
            for a in np.linspace(-1.40, 1.40, 22)
        ], 0.0040, CHITIN_DARK, n=7)

    # 1b. Bold Upturned Iridescent Violet-Teal Chitin Gorget Collar (cradling neck tightly like 18.jpg!)
    for side in (-1, 1):
        collar_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            ang = -1.25 + t * 2.65
            r_in = 0.076 + 0.030 * sin(pi * t)
            r_out = 0.120 + 0.046 * sin(pi * t)
            horn = 0.068 * exp(-((t - 0.38) / 0.24) ** 2)
            z_base = 1.396 + 0.028 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 10):
                th_ang = pi * u
                r_p = r_in + (r_out - r_in) * (0.5 - 0.5 * cos(th_ang))
                z_p = z_base + horn * (sin(th_ang) ** 0.72) + 0.014 * u
                row.append((side * r_p * cos(ang * 0.85 + 0.22), r_p * sin(ang * 0.85 + 0.22) + 0.006, z_p))
            collar_rows.append(row if side > 0 else row[::-1])
        s.rings(collar_rows, CHITIN_VIOLET, True, False)
        crest_edge = [r[5 if side > 0 else 4] for r in collar_rows]
        s.line(crest_edge, 0.0075, CHITIN_TEAL, 0.0052, n=8)
        _dorsal_fin(
            s,
            (side * 0.112, -0.028, 1.430),
            (side * 0.128, 0.036, 1.432),
            (side * 0.144, -0.004, 1.498),
            0.011, CHITIN_TEAL, CHITIN_VIOLET,
        )

    # 1c. HEROIC SCULPTED WINGED PECTORAL CARAPACE (Violet base + luminous inlaid emerald-teal crest flutes!)
    for side in (-1, 1):
        pec_rows = []
        for v in np.linspace(0.0, 1.0, 20):
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                x_p = side * (0.008 + 0.174 * (u ** 0.90) + 0.018 * sin(pi * v) * u)
                flute = 0.010 * sin(2.8 * pi * v - 1.3 * u) * sin(pi * u) * sin(pi * v)
                swell = 0.046 * sin(pi * (0.10 + 0.80 * u)) * sin(pi * (0.10 + 0.80 * v))
                y_p = -0.116 - swell - flute + 0.096 * (u ** 2.02) + 0.020 * ((v - 0.5) ** 2)
                z_p = 1.226 + 0.160 * v + 0.034 * (u ** 1.18) - 0.022 * (1.0 - v) * exp(-((u / 0.36) ** 2))
                row.append((x_p, y_p, z_p))
            pec_rows.append(row if side > 0 else row[::-1])
        s.rings(pec_rows, CHITIN_VIOLET, True, False)

        # Inlaid Luminous Emerald-Teal Pectoral Crest Wing Plates (crisp sculptural bevel, ZERO Z-fighting!)
        crest_rows = []
        for v in np.linspace(0.20, 0.82, 14):
            vt = (v - 0.20) / 0.62
            row = []
            for u in np.linspace(0.14, 0.82, 16):
                ut = (u - 0.14) / 0.68
                x_p = side * (0.008 + 0.174 * (u ** 0.90) + 0.018 * sin(pi * v) * u)
                flute = 0.010 * sin(2.8 * pi * v - 1.3 * u) * sin(pi * u) * sin(pi * v)
                swell = 0.046 * sin(pi * (0.10 + 0.80 * u)) * sin(pi * (0.10 + 0.80 * v))
                feather = sin(pi * ut) * sin(pi * vt)
                y_p = -0.116 - swell - flute + 0.096 * (u ** 2.02) + 0.020 * ((v - 0.5) ** 2) - 0.0055 - 0.0075 * (feather ** 0.65)
                z_p = 1.226 + 0.160 * v + 0.034 * (u ** 1.18) - 0.022 * (1.0 - v) * exp(-((u / 0.36) ** 2))
                row.append((x_p, y_p, z_p))
            crest_rows.append(row if side > 0 else row[::-1])
        s.rings(crest_rows, CHITIN_TEAL, True, False)
        # Clean beveled violet rim framing top & bottom of the inlaid emerald pectoral plate
        s.line(crest_rows[0], 0.0046, CHITIN_VIOLET, n=6)
        s.line(crest_rows[-1], 0.0046, CHITIN_VIOLET, n=6)

        s.line([
            (side * 0.024, -0.148, 1.228),
            (side * 0.118, -0.136, 1.216),
            (side * 0.174, -0.056, 1.244),
            (side * 0.164, 0.034, 1.278),
        ], 0.015, CHITIN_VIOLET, 0.010, n=10)
        s.line([
            (side * 0.022, -0.134, 1.384),
            (side * 0.098, -0.118, 1.404),
            (side * 0.168, -0.044, 1.416),
        ], 0.011, CHITIN_VIOLET, 0.008, n=9)

    s.orb((0.0, -0.146, 1.262), (0.028, 0.022, 0.044), CHITIN_SAGE, 18, 12)
    s.bar((0.0, -0.150, 1.292), (0.0, -0.132, 1.388), 0.009, CHITIN_DARK, 0.006, n=10)

    # 1d. 5-TIER OVERLAPPING CELADON-SAGE V-CHEVRON ABDOMINAL CARAPACE (Signature 18.jpg detail!)
    for tier in range(5):
        # tier 0 = lowest (waist z~0.985), tier 4 = highest (under sternum z~1.205)
        z_center = 0.988 + tier * 0.052
        hw = 0.068 + tier * 0.011
        y_front = -0.112 - tier * 0.0075
        chev_rows = []
        for v in np.linspace(0.0, 1.0, 8):
            row = []
            for u in np.linspace(-1.0, 1.0, 19):
                au = abs(u)
                x_c = u * hw * (0.94 + 0.08 * v)
                # Bold downward-pointing V-chevron contour!
                v_dip = -0.032 * (1.0 - au ** 1.15)
                bulge = 0.016 * (1.0 - 0.65 * (au ** 2)) * sin(pi * (0.15 + 0.72 * v))
                y_c = y_front - bulge + 0.046 * (au ** 1.85)
                z_c = z_center + v_dip + 0.044 * v
                row.append((x_c, y_c, z_c))
            chev_rows.append(row)
        s.rings(chev_rows, CHITIN_SAGE, True, False)
        # Subtle dark chitin shadow seam under each overlapping chevron lip
        s.line(chev_rows[0], 0.0038, CHITIN_DARK, n=6)
        # Central vertical midline keel stitch
        s.bar((0.0, y_front - 0.017, z_center - 0.028), (0.0, y_front - 0.015, z_center + 0.014), 0.0036, CHITIN_VIOLET, n=6)

        # Flanking lateral curved violet-teal costal rib plates framing the abdomen
        for side in (-1, 1):
            rx_rib = hw + 0.022
            s.line([
                (side * (hw - 0.006), y_front + 0.036, z_center + 0.018),
                (side * (rx_rib + 0.024), -0.048, z_center + 0.034),
                (side * (rx_rib + 0.018), 0.044, z_center + 0.052),
            ], 0.012, CHITIN_TEAL if tier % 2 == 1 else CHITIN_VIOLET, 0.008, n=8)

    # 1e. SCULPTED PELVIC / GROIN CARAPACE SHIELD (Violet-edged with emerald central sheen!)
    pelv_rows = []
    for v in np.linspace(0.0, 1.0, 14):
        z_p = 0.795 + 0.168 * v
        hw_p = 0.040 + 0.088 * (v ** 0.78)
        row = []
        for u in np.linspace(-1.0, 1.0, 18):
            au = abs(u)
            x_p = u * hw_p
            y_p = -0.108 - 0.017 * (1.0 - au * au) * sin(pi * (0.2 + 0.65 * v)) + 0.068 * (au ** 1.8)
            z_edge = z_p + 0.024 * (au ** 1.4) * v
            row.append((x_p, y_p, z_edge))
        pelv_rows.append(row)
    s.rings(pelv_rows, CHITIN_VIOLET, True, False)
    s.orb((0.0, -0.118, 0.878), (0.048, 0.016, 0.058), CHITIN_TEAL, 16, 10)
    for side in (-1, 1):
        s.line([
            (side * 0.068, -0.104, 0.946),
            (side * 0.138, -0.056, 0.964),
            (side * 0.146, 0.042, 0.952),
            (side * 0.064, 0.098, 0.934),
        ], 0.014, CHITIN_VIOLET, 0.010, n=10)

    # 1f. SCULPTED BEETLE-WING DORSAL CARAPACE & LOWER LUMBAR SPINAL RIDGE
    for side in (-1, 1):
        back_rows = []
        for v in np.linspace(0.0, 1.0, 18):
            row = []
            for u in np.linspace(0.0, 1.0, 16):
                x_b = side * (0.010 + (0.146 - 0.030 * (1.0 - v)) * u)
                swell = 0.026 * sin(pi * (0.12 + 0.78 * u)) * sin(pi * (0.12 + 0.76 * v))
                y_b = 0.100 + swell - 0.060 * (u ** 2.1)
                z_b = 1.015 + 0.365 * v + 0.020 * u * v
                row.append((x_b, y_b, z_b))
            back_rows.append(row[::-1] if side > 0 else row)
        s.rings(back_rows, CHITIN_VIOLET, True, False)
        s.line([
            (side * 0.114, 0.110, 1.380),
            (side * 0.100, 0.132, 1.260),
            (side * 0.058, 0.124, 1.115),
            (side * 0.028, 0.106, 0.995),
        ], 0.012, CHITIN_TEAL, 0.008, n=10)

    # Lower lumbar dorsal spine segments cleanly visible BELOW the expedition shawl hem (ZERO poke-through!)
    for k in range(3):
        z_sp = 0.985 + k * 0.054
        y_sp = 0.102 + 0.014 * sin(pi * k / 3.0)
        s.orb((0.0, y_sp, z_sp), (0.022, 0.018, 0.025), CHITIN_TEAL if k % 2 == 0 else CHITIN_VIOLET, 12, 8)
        _dorsal_fin(
            s,
            (0.0, y_sp + 0.004, z_sp + 0.014),
            (0.0, y_sp + 0.004, z_sp - 0.014),
            (0.0, y_sp + 0.032, z_sp + 0.006),
            0.0065, CHITIN_DARK,
        )

    # 1g. TAILORED WEATHERED DEEP-PLUM WOVEN EXPEDITION COLLAR-SHAWL (Cleanly clears dorsal carapace!)
    shawl_out, shawl_in = [], []
    for v in np.linspace(0.0, 1.0, 20):
        drop = 1.0 - v
        o_row, i_row = [], []
        for u in np.linspace(-1.0, 1.0, 35):
            ang = pi * 0.5 - u * (1.26 - 0.20 * drop)
            ca, sa = cos(ang), sin(ang)
            fold = (
                0.011 * sin(6.0 * pi * u + 0.7 * drop)
                + 0.005 * cos(11.0 * pi * u - 1.1 * drop)
            ) * (drop ** 1.10)
            tatter = -0.026 * (1.0 - abs(u)) ** 1.4 + 0.014 * sin(7.0 * pi * u)
            r_x = 0.172 + 0.034 * (1.0 - 0.35 * drop) + fold
            r_y = 0.148 + 0.044 * drop + 0.016 * exp(-(u / 0.55) ** 2) + fold
            z_hem = 1.148 + 0.165 * (abs(u) ** 1.40) + tatter
            z_top = 1.412 - 0.014 * (u * u)
            z_s = z_hem + (z_top - z_hem) * v
            o_row.append((r_x * ca, 0.024 + r_y * sa, z_s))
            i_row.append(((r_x - 0.0065) * ca, 0.024 + (r_y - 0.0065) * sa, z_s + 0.003 * drop))
        shawl_out.append(o_row[::-1])
        shawl_in.append(i_row[::-1])
    _add_sheet(s, shawl_out, shawl_in, outer_tile=CLOTH_PLUM, inner_tile=CLOTH_LINING, edge_tile=LEATHER, edge_radius=0.0030)
    s.line([
        (0.142 * cos(pi * 0.5 - u * 1.32), 0.018 + 0.132 * sin(pi * 0.5 - u * 1.32), 1.414 - 0.018 * (u * u))
        for u in np.linspace(-1.0, 1.0, 29)
    ], 0.012, CLOTH_PLUM, n=9)
    for side in (-1, 1):
        s.bar((side * 0.118, -0.104, 1.390), (side * 0.132, -0.122, 1.392), 0.013, BRASS, 0.011, n=16)
        s.orb((side * 0.134, -0.125, 1.392), (0.0055, 0.004, 0.0055), CHITIN_TEAL, 10, 6)

    # 1h. SADDLE-LEATHER & HAMMERED-BRASS TRANSPONDER-FENCE HARNESS + UTILITY POUCHES
    belt_pts = []
    for k in range(41):
        a = tau * k / 40.0
        ca, sa = cos(a), sin(a)
        rx_b = 0.134 + 0.008 * (abs(ca) ** 1.5)
        ry_b = 0.108 + 0.008 * max(0.0, -sa)
        z_dip = -0.018 * max(0.0, -sa) ** 1.6
        belt_pts.append((rx_b * ca, ry_b * sa, 0.958 + z_dip))
    _strap_ribbon(s, belt_pts, half_w=0.017, half_t=0.0055, tile=LEATHER)
    s.block((0.0, -0.120, 0.942), (0.028, 0.009, 0.020), BRASS, 0.28)
    s.block((0.0, -0.128, 0.942), (0.016, 0.004, 0.011), CHITIN_DARK, 0.22)
    s.orb((0.0, -0.131, 0.942), (0.0055, 0.0035, 0.0055), CHITIN_TEAL, 10, 6)

    sling_pts = [
        (-0.118, -0.122, 1.388),
        (-0.088, -0.156, 1.298),
        (-0.012, -0.148, 1.186),
        (0.068, -0.134, 1.076),
        (0.128, -0.072, 0.970),
        (0.134, 0.036, 0.960),
        (0.092, 0.158, 1.095),
        (0.004, 0.198, 1.248),
        (-0.086, 0.184, 1.374),
        (-0.118, -0.122, 1.388),
    ]
    _strap_ribbon(s, sling_pts, half_w=0.0115, half_t=0.0038, tile=LEATHER)
    # Hammered-brass D-ring & cylindrical transponder-code canister clipped at left lower rib (+X)
    s.hoop((0.098, -0.116, 1.036), 0.014, 0.0035, BRASS, True, 18)
    s.bar((0.112, -0.104, 1.034), (0.134, -0.088, 0.972), 0.013, BRASS, 0.012, n=16)
    s.bar((0.116, -0.101, 1.022), (0.129, -0.091, 0.986), 0.0142, CHITIN_DARK, 0.0135, n=16)

    # Twin weathered saddle-leather transponder/salvage pouches positioned cleanly at REAR-OUTER hips!
    for side in (-1, 1):
        px, py, pz = side * 0.128, 0.068, 0.932
        s.block((px, py, pz), (0.032, 0.026, 0.044), LEATHER, 0.30)
        s.block((px + side * 0.004, py + 0.014, pz + 0.018), (0.034, 0.014, 0.020), LEATHER, 0.28)
        s.orb((px + side * 0.004, py + 0.028, pz + 0.004), (0.006, 0.005, 0.006), BRASS, 10, 6)


# ==============================================================================
# 2. FLOWING SPLIT TATTERED VOID-CLOTH HIP PANELS (`Flap0`/`Flap1`)
#    Pivots (±0.095, 0, 0.913) — open in front to showcase 100% of 18.jpg's thigh armor!
# ==============================================================================
def build_flaps(s):
    for k, side in enumerate((-1, 1)):
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, 24):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 22):
                # Wraps cleanly from outer-side hip (+0.16 rad, right behind flared thigh armor)
                # around outer-back hip to crisp rear center split (+1.68 rad) — ZERO leg clipping!
                front_sweep = 0.22 * (drop ** 0.90) * ((1.0 - u) ** 1.35)
                ang = 0.16 + front_sweep + u * (1.52 - front_sweep)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                # Deep woven wool-twill gravity pleats
                pleat = (
                    0.014 * sin(6.0 * pi * u + 0.5 * drop)
                    + 0.006 * cos(11.0 * pi * u - 0.8 * drop)
                ) * (drop ** 1.20)

                # Clears thigh & calf cleanly while draping gracefully downward
                flare = 0.052 * (drop ** 0.95) * (1.0 - 0.22 * drop)
                r_x = 0.112 + flare + pleat
                r_y = 0.126 + (0.044 + 0.018 * is_back) * (drop ** 0.92) + pleat

                # Asymmetric tattered void-stalker hem sloping cleanly down to mid-calf behind legs
                tatter = (
                    0.022 * sin(8.0 * pi * u + side * 0.6)
                    - 0.016 * abs(sin(5.0 * pi * u))
                ) * (1.0 - 0.35 * (1.0 - u))
                z_hem = 0.520 - 0.145 * (u ** 1.10) + tatter
                z_top = 0.952
                z_f = z_hem + (z_top - z_hem) * v

                cx = side * (0.052 + 0.016 * drop)
                cy = 0.016 + 0.014 * drop
                o_row.append((cx + side * r_x * ca, cy + r_y * sa, z_f))
                i_row.append((cx + side * (r_x - 0.0062) * ca, cy + (r_y - 0.0062) * sa, z_f + 0.003 * drop))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CLOTH_PLUM, inner_tile=CLOTH_LINING, edge_tile=LEATHER, edge_radius=0.0030)
        # Stitched saddle-leather outer-front edge binding + hammered-brass rivet stud
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0036, LEATHER, n=6)
        gx, gy, gz = front_edge[-3]
        s.orb((gx + side * 0.004, gy, gz), (0.0055, 0.0055, 0.0055), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def cloth_keys(obj, vertices, group_name):
    """Custom 'Flow' (stride billow) and 'Sway' (turn lag) shape keys for Xylar's split Flap0/Flap1 panels."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")
    side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0

    # Key 0: 'Flow' — sweeps trailing void-cloth backward and gently outward clear of legs on stride
    flow_key = obj.shape_key_add(name="Flow", from_mix=False)
    flow_key.slider_min = -1.0
    flow_key.slider_max = 1.5
    ripple = np.sin(y * 15.0 + t * 5.0) * 0.011 * pin
    dx = side * 0.038 * pin + 0.008 * np.sin(x * 12.0 + t * 4.5) * pin
    dy = 0.064 * pin + ripple
    dz = 0.022 * pin * t
    flow_co = rest + np.column_stack((dx, dy, dz))
    flow_key.data.foreach_set("co", flow_co.astype("f4").ravel())

    # Key 1: 'Sway' — smooth lateral turn-lag whip
    sway_key = obj.shape_key_add(name="Sway", from_mix=False)
    sway_key.slider_min = -1.2
    sway_key.slider_max = 1.2
    sx = 0.056 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
    sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.5)
    sz = 0.014 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway_key.data.foreach_set("co", sway_co.astype("f4").ravel())


# ==============================================================================
# 3. LEGS & FEET: HIGH-CRESTED FLARED SPIKED THIGH CUISSES, TEAL KNEECAPS,
#    BLADED SHIN GREAVES WITH REAR CALF SPURS, & 3-TOED TALONED FEET (18.jpg!)
# ==============================================================================
def build_legs(s):
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH: Dark-Bronze Muscular Core + Iconic High-Crested Flared Spiked Thigh Cuisses ---
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.460, 0.052, 0.060),
            (0.555, 0.064, 0.072),
            (0.680, 0.078, 0.086),
            (0.810, 0.084, 0.090),
            (0.905, 0.074, 0.080),
            (0.935, 0.054, 0.058),
        ], SINEW_BRONZE, 26, x=x)

        # Hero Flared Violet Thigh Cuisse Base + Inlaid Luminous Emerald Center Shield (18.jpg!)
        cuisse_rows = []
        for v in np.linspace(0.0, 1.0, 22):
            z_base = 0.502 + 0.400 * v
            row = []
            for u in np.linspace(-1.0, 1.0, 22):
                ang = -1.78 + (u + 1.0) * 1.50
                ca = cos(ang) if side > 0 else -cos(ang)
                sa = sin(ang)
                outer_bias = exp(-((u - 0.30) / 0.50) ** 2)
                hip_spire = 0.072 * (v ** 1.72) * outer_bias
                flare_r = 0.012 + 0.032 * (v ** 1.15) * outer_bias + 0.010 * sin(pi * v) * exp(-(u / 0.45) ** 2)
                r_x = 0.066 + 0.028 * (v ** 0.80) + flare_r
                r_y = 0.074 + 0.028 * (v ** 0.80) + 0.018 * sin(pi * v) * max(0.0, -sa)
                row.append((x + r_x * ca, r_y * sa, z_base + hip_spire))
            cuisse_rows.append(row if side > 0 else row[::-1])
        s.rings(cuisse_rows, CHITIN_VIOLET, True, False)

        t_crest = []
        for v in np.linspace(0.14, 0.86, 16):
            vt = (v - 0.14) / 0.72
            z_base = 0.502 + 0.400 * v
            row = []
            for u in np.linspace(-0.40, 0.56, 14):
                ut = (u + 0.40) / 0.96
                ang = -1.78 + (u + 1.0) * 1.50
                ca = cos(ang) if side > 0 else -cos(ang)
                sa = sin(ang)
                outer_bias = exp(-((u - 0.30) / 0.50) ** 2)
                hip_spire = 0.072 * (v ** 1.72) * outer_bias
                flare_r = 0.012 + 0.032 * (v ** 1.15) * outer_bias + 0.010 * sin(pi * v) * exp(-(u / 0.45) ** 2)
                feather = sin(pi * ut) * sin(pi * vt)
                lift = 0.0050 + 0.0065 * (feather ** 0.65)
                r_x = 0.066 + 0.028 * (v ** 0.80) + flare_r + lift
                r_y = 0.074 + 0.028 * (v ** 0.80) + 0.018 * sin(pi * v) * max(0.0, -sa) + lift
                row.append((x + r_x * ca, r_y * sa, z_base + hip_spire))
            t_crest.append(row if side > 0 else row[::-1])
        s.rings(t_crest, CHITIN_TEAL, True, False)
        s.line([r[0 if side > 0 else -1] for r in t_crest], 0.0042, CHITIN_VIOLET, n=6)
        s.line([r[-1 if side > 0 else 0] for r in t_crest], 0.0042, CHITIN_VIOLET, n=6)

        # 3 bold serrated outer-thigh violet armor fins (18.jpg!)
        for j, (z_f, flare_x) in enumerate(((0.665, 0.106), (0.768, 0.118), (0.870, 0.128))):
            _dorsal_fin(
                s,
                (x + side * (flare_x - 0.014), -0.028, z_f - 0.034),
                (x + side * (flare_x - 0.010), -0.010, z_f + 0.030),
                (x + side * (flare_x + 0.028), -0.022, z_f + 0.046),
                0.0095, CHITIN_VIOLET, CHITIN_TEAL if j == 2 else None,
            )

        # --- SHIN: Rounded Teal Kneecap + Bladed Violet-Teal Greave + Dual Rear Calf Spurs (18.jpg!) ---
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Dark-bronze anatomical lower leg core
        s.form([
            (0.056, 0.040, 0.048),
            (0.145, 0.046, 0.054, 0.008),
            (0.275, 0.056, 0.068, 0.016),
            (0.395, 0.062, 0.072, 0.008),
            (0.492, 0.054, 0.062),
        ], SINEW_BRONZE, 24, x=x)

        # Distinct Rounded Luminous Aquamarine-Teal Kneecap Dome + Violet Collar (18.jpg!)
        s.orb((x, -0.066, 0.476), (0.050, 0.032, 0.052), CHITIN_VIOLET, 18, 12)
        s.orb((x, -0.078, 0.478), (0.038, 0.024, 0.040), CHITIN_TEAL, 18, 12)

        # Bladed Front-Outer Chitin Shin Greave tapering sharply to ankle
        greave_rows = []
        for v in np.linspace(0.0, 1.0, 18):
            z_g = 0.088 + 0.345 * v
            row = []
            for u in np.linspace(-1.0, 1.0, 18):
                ang = -pi * 0.5 + u * 1.48
                ca, sa = cos(ang), sin(ang)
                # Razor central shin ridge crest along front (-Y)
                keel = 0.018 * exp(-(u / 0.32) ** 2) * sin(pi * (0.08 + 0.84 * v))
                outer_flare = 0.012 * max(0.0, side * ca) * (v ** 0.7)
                rx_g = 0.048 + 0.020 * sin(pi * (0.15 + 0.75 * v)) + outer_flare
                ry_g = 0.058 + 0.018 * sin(pi * (0.15 + 0.75 * v)) + keel
                z_edge = z_g + 0.018 * (v ** 2.0) * (1.0 - abs(u))
                row.append((x + rx_g * ca, ry_g * sa, z_edge))
            greave_rows.append(row)
        s.rings(greave_rows, CHITIN_VIOLET, True, False)
        # Luminous teal central shin blade highlight rib
        s.line([
            (x, -0.062, 0.105),
            (x + side * 0.008, -0.088, 0.255),
            (x + side * 0.006, -0.086, 0.395),
            (x, -0.072, 0.438),
        ], 0.013, CHITIN_TEAL, 0.008, n=10)
        # Outer upper calf wing-plate
        _dorsal_fin(
            s,
            (x + side * 0.052, 0.008, 0.275),
            (x + side * 0.056, 0.036, 0.388),
            (x + side * 0.084, 0.028, 0.422),
            0.009, CHITIN_TEAL, CHITIN_VIOLET,
        )
        # ICONIC DUAL REAR CALF SPURS (clearly visible in 18.jpg Profile & Front!)
        _dorsal_fin(
            s,
            (x, 0.068, 0.242),
            (x, 0.074, 0.312),
            (x + side * 0.006, 0.128, 0.228),
            0.009, CHITIN_VIOLET, CHITIN_DARK,
        )
        _dorsal_fin(
            s,
            (x, 0.052, 0.124),
            (x, 0.058, 0.178),
            (x + side * 0.004, 0.098, 0.132),
            0.007, CHITIN_VIOLET, CHITIN_DARK,
        )

        # --- FOOT: Bold Planted 3-Toed Taloned Void-Stalker Feet (18.jpg!) ---
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        s.form([
            (0.012, 0.058, 0.092, -0.032),
            (0.046, 0.064, 0.102, -0.040),
            (0.080, 0.054, 0.080, -0.018),
            (0.110, 0.048, 0.058, 0.0),
        ], CHITIN_VIOLET, 24, x=x)
        s.orb((x, -0.050, 0.066), (0.044, 0.060, 0.032), CHITIN_TEAL, 16, 10)
        s.form([
            (0.002, 0.062, 0.104, -0.040),
            (0.018, 0.064, 0.104, -0.040),
        ], CHITIN_DARK, 22, x=x)
        for toe_dx, toe_y, toe_r in ((-0.046, -0.182, 0.023), (0.0, -0.204, 0.025), (0.050, -0.178, 0.022)):
            tx = toe_dx * (1.0 if side > 0 else -1.0)
            knuckle = (x + tx * 0.72, toe_y * 0.64, 0.038)
            claw_tip = (x + tx * 1.18, toe_y, 0.005)
            s.line([(x + tx * 0.34, -0.068, 0.050), knuckle], toe_r, CHITIN_VIOLET, toe_r * 0.78, n=10)
            s.orb(knuckle, (toe_r * 0.86, toe_r * 0.92, toe_r * 0.82), CHITIN_DARK, 12, 8)
            s.bar(knuckle, claw_tip, toe_r * 0.74, IVORY_FANG, 0.0028, n=8, hard=True)
        s.bar((x, 0.044, 0.036), (x, 0.102, 0.008), 0.020, CHITIN_DARK, 0.004, n=8, hard=True)


# ==============================================================================
# 4. PRIMARY ARMS: LAYERED FACETED PAULDRONS, CONTINUOUS SAGE BICEP CARAPACE,
#    BLADED VIOLET-TEAL 3-SPINED FOREARMS, & 4-FINGERED CLAWED HANDS
# ==============================================================================
def build_primary_arms(s):
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (`Upper0/1`, pivot (±0.232, 0, 1.358), top <= 1.440 m!) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        s.form([
            (1.052, 0.044, 0.048),
            (1.135, 0.052, 0.056),
            (1.235, 0.062, 0.066),
            (1.345, 0.072, 0.074),
            (1.398, 0.050, 0.052),
        ], SINEW_BRONZE, 24, x=x)

        # Continuous Contoured Celadon-Sage Bicep & Tricep Armor Shell (NO floating oval patches!)
        bicep_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z_b = 1.084 + 0.194 * t
            swell = sin(pi * (0.12 + 0.78 * t))
            row = []
            for u in np.linspace(-1.0, 1.0, 20):
                ang = (-0.28 + (u + 1.0) * 1.10) * pi if side > 0 else (1.28 - (u + 1.0) * 1.10) * pi
                ca, sa = cos(ang), sin(ang)
                muscle = 0.011 * swell * (0.7 + 0.3 * abs(sa))
                r_x = 0.048 + 0.012 * t + muscle
                r_y = 0.052 + 0.012 * t + muscle
                row.append((x + r_x * ca, r_y * sa, z_b))
            bicep_rows.append(row if side > 0 else row[::-1])
        s.rings(bicep_rows, CHITIN_SAGE, True, False)
        s.line(bicep_rows[0], 0.0048, CHITIN_VIOLET, n=6)

        # Sleek Angular Faceted Insectoid Pauldron (Violet outer shell + Emerald crest + Dorsal Horn!)
        p_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            row = []
            for a in np.linspace(0.0, tau, 36, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                bevel = 1.0 + 0.08 * cos(4.0 * a)
                r = (0.090 - 0.008 * t + 0.020 * (outward ** 1.4) * (1.0 - 0.40 * t)) * bevel * (
                    1.0 - 0.88 * max(0.0, (t - 0.45) / 0.55) ** 1.75
                )
                z_p = 1.276 + 0.160 * t - 0.046 * (outward ** 1.2) * (1.0 - t)
                row.append((x + r * ca, 1.04 * r * sa, z_p))
            p_rows.append(row)
        s.rings(p_rows, CHITIN_VIOLET, True, True)
        pc_rows = []
        for t in np.linspace(0.18, 0.76, 12):
            tt = (t - 0.18) / 0.58
            row = []
            for u in np.linspace(-1.0, 1.0, 16):
                a = (u * 1.05) if side > 0 else (pi - u * 1.05)
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca)
                bevel = 1.0 + 0.08 * cos(4.0 * a)
                feather = sin(pi * (u * 0.5 + 0.5)) * sin(pi * tt)
                r = ((0.090 - 0.008 * t + 0.020 * (outward ** 1.4) * (1.0 - 0.40 * t)) * bevel * (
                    1.0 - 0.88 * max(0.0, (t - 0.45) / 0.55) ** 1.75
                )) + 0.0048 + 0.0060 * (feather ** 0.65)
                z_p = 1.276 + 0.160 * t - 0.046 * (outward ** 1.2) * (1.0 - t) + 0.003 + 0.004 * feather
                row.append((x + r * ca, 1.04 * r * sa, z_p))
            pc_rows.append(row if side > 0 else row[::-1])
        s.rings(pc_rows, CHITIN_TEAL, True, False)
        s.line(pc_rows[0], 0.0044, CHITIN_VIOLET, n=6)
        s.line(pc_rows[-1], 0.0042, CHITIN_VIOLET, n=6)
        _dorsal_fin(
            s,
            (x + side * 0.062, -0.018, 1.364),
            (x + side * 0.094, 0.018, 1.346),
            (x + side * 0.128, 0.002, 1.432),
            0.011, CHITIN_VIOLET, IVORY_FANG,
        )

        # --- FOREARM (`Fore0/1`, pivot (±0.232, 0, 1.060), ends cleanly at wrist z = 0.798!) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.048, 0.050, 0.048), SINEW_BRONZE, 18, 12)
        s.form([
            (0.796, 0.035, 0.038),
            (0.858, 0.044, 0.048),
            (0.955, 0.052, 0.056),
            (1.048, 0.050, 0.054),
        ], SINEW_BRONZE, 24, x=x)

        # Sleek Tapered Razor-Bladed Violet Forearm Vambrace with Inlaid Emerald Shield Crest!
        f_rows = []
        for t in np.linspace(0.0, 1.0, 20):
            z_f = 0.804 + 0.238 * t
            row = []
            for a in np.linspace(0.0, tau, 30, endpoint=False):
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca) ** 1.95
                blade_flare = (0.014 + 0.028 * (t ** 0.80)) * outward
                rx_f = 0.038 + 0.019 * t + blade_flare
                ry_f = 0.041 + 0.017 * t + 0.007 * max(0.0, -sa) * sin(pi * t)
                z_flair = z_f + 0.028 * (t ** 2.2) * outward
                row.append((x + rx_f * ca, ry_f * sa, z_flair))
            f_rows.append(row)
        s.rings(f_rows, CHITIN_VIOLET, True, True)
        fc_rows = []
        for t in np.linspace(0.16, 0.86, 14):
            tt = (t - 0.16) / 0.70
            z_f = 0.804 + 0.238 * t
            row = []
            for u in np.linspace(-1.0, 1.0, 14):
                a = (u * 0.88) if side > 0 else (pi - u * 0.88)
                ca, sa = cos(a), sin(a)
                outward = max(0.0, side * ca) ** 1.95
                feather = sin(pi * (u * 0.5 + 0.5)) * sin(pi * tt)
                lift = 0.0046 + 0.0055 * (feather ** 0.65)
                blade_flare = (0.014 + 0.028 * (t ** 0.80)) * outward
                rx_f = 0.038 + 0.019 * t + blade_flare + lift
                ry_f = 0.041 + 0.017 * t + 0.007 * max(0.0, -sa) * sin(pi * t) + lift
                z_flair = z_f + 0.028 * (t ** 2.2) * outward
                row.append((x + rx_f * ca, ry_f * sa, z_flair))
            fc_rows.append(row if side > 0 else row[::-1])
        s.rings(fc_rows, CHITIN_TEAL, True, False)
        s.line(fc_rows[0], 0.0040, CHITIN_VIOLET, n=6)
        s.line(fc_rows[-1], 0.0040, CHITIN_VIOLET, n=6)

        # 3 Bold Swept Sculpted Dorsal Forearm Blade Fins (matching 18.jpg!)
        for z_sp, rx_sp, reach_sp in ((0.886, 0.068, 0.028), (0.946, 0.078, 0.034), (1.008, 0.088, 0.038)):
            _dorsal_fin(
                s,
                (x + side * (rx_sp - 0.010), -0.008, z_sp - 0.026),
                (x + side * (rx_sp - 0.006), 0.010, z_sp + 0.024),
                (x + side * (rx_sp + reach_sp), 0.006, z_sp + 0.034),
                0.0095, CHITIN_VIOLET, CHITIN_TEAL,
            )

        # --- PALM (`Palm0/1`, pivot (±0.232, 0, 0.798)) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        s.form([
            (0.714, 0.036, 0.019),
            (0.736, 0.045, 0.024),
            (0.768, 0.042, 0.028),
            (0.802, 0.032, 0.026),
        ], CHITIN_DARK, 24, x=x)
        # Armored iridescent dorsal hand carapace & metacarpal ridges
        s.orb((x + side * 0.004, 0.016, 0.758), (0.034, 0.014, 0.038), CHITIN_TEAL, 16, 10)
        # Articulated clawed opposable insectoid thumb
        t_knuck = (x - side * 0.056, -0.026, 0.738)
        t_tip = (x - side * 0.044, -0.056, 0.692)
        s.line([(x - side * 0.026, -0.008, 0.774), t_knuck], 0.013, CHITIN_DARK, 0.0095, n=10)
        s.orb(t_knuck, (0.010, 0.011, 0.011), CHITIN_VIOLET, 10, 7)
        s.bar(t_knuck, t_tip, 0.0095, IVORY_FANG, 0.0014, n=8, hard=True)

        # --- DIGITS (`Digits0/1`, pivot (±0.232, 0, 0.722)) ---
        # 4 sinister slender articulated clawed void-stalker fingers!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.021
            drop_j = 0.008 * abs(j - 1.3)
            p0 = (x + dx, 0.002, 0.726)
            p1 = (x + dx * 1.16, -0.012, 0.678 + drop_j)
            p2 = (x + dx * 1.12, -0.036, 0.638 + drop_j)
            p3 = (x + dx * 0.92, -0.068, 0.608 + drop_j)
            s.line([p0, p1, p2], 0.0105, CHITIN_DARK, 0.0072, n=9)
            s.orb(p1, (0.0095, 0.010, 0.010), CHITIN_VIOLET, 10, 6)
            s.orb(p2, (0.0080, 0.0085, 0.0085), CHITIN_TEAL, 10, 6)
            s.bar(p2, p3, 0.0072, IVORY_FANG, 0.0010, n=7, hard=True)


# ==============================================================================
# 5. AUXILIARY LOWER PINCER ARMS (`Aux0`/`Aux1`, pivots (±0.171, 0.015, 1.215))
#    Sleek segmented insectoid secondary arms emerging cleanly from lower ribs:
#    - Zero clipping with primary arms in Front/Profile/Back
#    - Spread gracefully open during Astra Seat #1 transponder key validation!
# ==============================================================================
def build_auxiliary_arms(s):
    for k, side in enumerate((-1, 1)):
        piv = (side * 0.171, 0.015, 1.215)
        s.group("Aux" + str(k), piv)

        # Dark-bronze armored thoracic shoulder socket
        s.orb((side * 0.156, 0.024, 1.216), (0.036, 0.040, 0.040), SINEW_BRONZE, 16, 10)
        s.orb((side * 0.170, 0.022, 1.224), (0.038, 0.036, 0.032), CHITIN_VIOLET, 16, 10)

        # Swept auxiliary upper arm (curves cleanly outward & subtly back past primary elbow!)
        sh_pt = (side * 0.162, 0.022, 1.214)
        mid_up = (side * 0.258, 0.052, 1.158)
        elb_pt = (side * 0.334, 0.044, 1.094)
        s.line([sh_pt, mid_up, elb_pt], 0.032, SINEW_BRONZE, 0.025, n=14)
        _chitin_blade(
            s,
            [
                (side * 0.176, 0.026, 1.218),
                (side * 0.264, 0.060, 1.164),
                (side * 0.336, 0.052, 1.100),
            ],
            w_start=0.024, w_end=0.020, d_start=0.018, d_end=0.015,
            tile=CHITIN_SAGE, n=12,
        )

        # Sculpted iridescent elbow joint & curved elbow blade
        s.orb(elb_pt, (0.030, 0.032, 0.032), CHITIN_DARK, 16, 10)
        _dorsal_fin(
            s,
            (side * 0.328, 0.050, 1.104),
            (side * 0.340, 0.048, 1.074),
            (side * 0.374, 0.074, 1.106),
            0.008, CHITIN_VIOLET, CHITIN_TEAL,
        )

        # Bladed auxiliary forearm curving downward & gracefully forward to poised mantis-stalker claw!
        mid_fa = (side * 0.356, -0.008, 1.018)
        wr_pt = (side * 0.350, -0.068, 0.946)
        s.line([elb_pt, mid_fa, wr_pt], 0.027, CHITIN_VIOLET, 0.019, n=14)
        _chitin_blade(
            s,
            [
                (side * 0.342, 0.050, 1.090),
                (side * 0.368, -0.006, 1.016),
                (side * 0.360, -0.066, 0.948),
            ],
            w_start=0.024, w_end=0.017, d_start=0.018, d_end=0.014,
            tile=CHITIN_TEAL, n=12,
        )
        for frac, reach in ((0.36, 0.024), (0.68, 0.020)):
            p_b = _bezier([elb_pt, mid_fa, wr_pt], frac)
            _dorsal_fin(
                s,
                (p_b.x + side * 0.014, p_b.y + 0.006, p_b.z + 0.016),
                (p_b.x + side * 0.014, p_b.y - 0.004, p_b.z - 0.014),
                (p_b.x + side * (0.020 + reach), p_b.y + 0.012, p_b.z + 0.018),
                0.007, CHITIN_VIOLET, CHITIN_TEAL,
            )

        # Sleek 3-Fingered Articulated Auxiliary Claw Hand poised cleanly forward!
        palm_c = (side * 0.346, -0.080, 0.918)
        s.orb(palm_c, (0.024, 0.020, 0.028), CHITIN_DARK, 14, 10)
        s.orb((side * 0.354, -0.072, 0.922), (0.018, 0.012, 0.022), CHITIN_TEAL, 12, 8)
        for dx_f, dy_f, dz_f in ((-0.016, -0.022, -0.040), (0.002, -0.030, -0.046), (0.018, -0.018, -0.038)):
            f0 = (palm_c[0] + side * dx_f * 0.5, palm_c[1] - 0.008, palm_c[2] - 0.016)
            f1 = (palm_c[0] + side * dx_f * 1.1, palm_c[1] + dy_f, palm_c[2] + dz_f)
            f2 = (palm_c[0] + side * dx_f * 0.65, palm_c[1] + dy_f - 0.024, palm_c[2] + dz_f - 0.022)
            s.line([f0, f1], 0.0080, CHITIN_DARK, 0.0056, n=8)
            s.orb(f1, (0.007, 0.0075, 0.0075), CHITIN_VIOLET, 8, 6)
            s.bar(f1, f2, 0.0058, IVORY_FANG, 0.0009, n=6, hard=True)
        th1 = (palm_c[0] - side * 0.026, palm_c[1] - 0.024, palm_c[2] - 0.010)
        th2 = (palm_c[0] - side * 0.016, palm_c[1] - 0.046, palm_c[2] - 0.032)
        s.line([(palm_c[0] - side * 0.012, palm_c[1] - 0.008, palm_c[2] + 0.004), th1], 0.0082, CHITIN_DARK, 0.0058, n=8)
        s.bar(th1, th2, 0.0060, IVORY_FANG, 0.0010, n=6, hard=True)


# ==============================================================================
# 6. HEAD & MANDIBLES: SCULPTED ANGULAR PREDATOR SKULL & SWEPT COBRA-HOOD CREST
#    (ZERO MUSHROOM-CAP STEP, ZERO Z-FIGHTING — PURE 18.JPG ALIEN PREDATOR!)
# ==============================================================================
def build_head_and_mandibles(s):
    s.group("Head", (0.0, 0.0, 1.483))
    z = 1.628

    # 6a. Sealed Dark-Bronze / Obsidian Upper Throat Core (zero neck gap on nods/turns!)
    s.form([
        (1.485, 0.056, 0.060, -0.008),
        (1.535, 0.064, 0.068, -0.014),
        (1.580, 0.072, 0.080, -0.016),
        (1.635, 0.080, 0.094, -0.002),
    ], CHITIN_DARK, 28)

    # 6b. UNIFIED SWEPT ANGULAR PREDATOR SKULL & COBRA-HOOD CARAPACE (Smooth V-taper, NO mushroom step!)
    skull_rows = []
    for t in np.linspace(0.0, 1.0, 44):
        if t < 0.56:
            # Smooth athletic V-sweep from tapered predator snout (t=0) through angular cheekbones
            # cleanly into the wide flared cobra-hood brow & temple crest (t=0.56)!
            u_lo = t / 0.56
            z_base = (z - 0.114) + 0.168 * u_lo
            # Smooth progressive diagonal flare (NO sudden step at t=0.50!)
            rx_base = 0.036 + 0.094 * (u_lo ** 1.08) + 0.008 * sin(pi * u_lo)
            ry_base = 0.056 + 0.082 * (u_lo ** 0.88)
            y_off = -0.054 * ((1.0 - u_lo) ** 1.2) + 0.012 * u_lo
        else:
            # Sleek, domed, subtly scalloped beetle-hood crown sweeping cleanly to occiput & apex
            u_hi = (t - 0.56) / 0.44
            dome = max(0.032, cos(u_hi * pi * 0.495))
            crest_shoulder = exp(-((u_hi - 0.12) / 0.24) ** 2)
            z_base = (z + 0.054) + 0.098 * sin(u_hi * pi * 0.50)
            rx_base = (0.126 + 0.010 * crest_shoulder) * (dome ** 0.92) + 0.003
            ry_base = (0.138 + 0.012 * crest_shoulder) * (dome ** 0.92) + 0.003
            y_off = 0.012 + 0.022 * u_hi

        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            abs_ca = abs(ca)

            # 1) Deep angular recessed orbital sockets carved into mid-upper face (t ~ 0.36..0.48)
            eye_v = exp(-((t - 0.415) / 0.068) ** 2)
            eye_u = exp(-((abs_ca - 0.44) / 0.20) ** 2)
            eye_recess = -0.022 * front * eye_v * eye_u

            # 2) Sharp aggressive predator V-brow ridge overhanging the eyes (t ~ 0.52)
            brow_v = exp(-((t - 0.525) / 0.065) ** 2)
            brow_ridge = 0.016 * (front ** 1.5) * brow_v * (0.45 + 0.55 * exp(-((abs_ca - 0.44) / 0.32) ** 2))
            brow_dip = -0.028 * (front ** 2.4) * brow_v * exp(-(ca / 0.34) ** 2)

            # 3) Sculpted insectoid cheekbones sweeping outward-back below the eyes (t ~ 0.28)
            cheek_v = exp(-((t - 0.28) / 0.095) ** 2)
            cheek_flare = 0.014 * cheek_v * exp(-((abs_ca - 0.68) / 0.26) ** 2) * (0.35 + 0.65 * front)

            # 4) Crisp nasal ridge & 3 radial crown carapace growth ribs (18.jpg!)
            nasal_keel = 0.011 * front * exp(-(ca / 0.20) ** 2) * sin(pi * (0.12 + 0.78 * t))
            crown_ribs = 0.0045 * cos(8.0 * a) * exp(-((t - 0.72) / 0.16) ** 2) * (1.0 - 0.5 * front)

            # 5) Subtle scalloped lateral cobra-hood notches & aerodynamic occiput sweep
            hood_env = exp(-((t - 0.58) / 0.14) ** 2)
            scallop = 0.0080 * cos(6.0 * a) * hood_env * (1.0 - 0.65 * front)
            occiput = 0.026 * (back ** 1.7) * exp(-((t - 0.58) / 0.26) ** 2)

            chin_tuck = -0.008 * (front ** 2.0) * exp(-((t - 0.10) / 0.08) ** 2)

            rx = rx_base + cheek_flare + scallop + crown_ribs + 0.004 * brow_ridge
            ry = ry_base + eye_recess + brow_ridge + nasal_keel + occiput + chin_tuck + scallop * 0.45 + crown_ribs * 0.6
            z_pt = z_base + brow_dip + 0.008 * exp(-(ca / 0.22) ** 2) * exp(-((t - 0.74) / 0.24) ** 2) - 0.008 * back * hood_env
            row.append((rx * ca, y_off + ry * sa, z_pt))
        skull_rows.append(row)
    s.rings(skull_rows, CHITIN_VIOLET, True, True)

    # 6c. CRISP SCULPTED EMERALD-TEAL CENTRAL CRANIAL CREST PLATE (Framed with beveled seam, ZERO Z-fighting!)
    # Sweeps sleekly like a faceted arrowhead from between the brows up across the cobra-hood crown (18.jpg!)
    crown_rows = []
    for t in np.linspace(0.46, 0.94, 18):
        tt = (t - 0.46) / 0.48
        if t < 0.56:
            u_lo = t / 0.56
            z_base = (z - 0.114) + 0.168 * u_lo
            rx_base = 0.036 + 0.094 * (u_lo ** 1.08) + 0.008 * sin(pi * u_lo)
            ry_base = 0.056 + 0.082 * (u_lo ** 0.88)
            y_off = -0.054 * ((1.0 - u_lo) ** 1.2) + 0.012 * u_lo
        else:
            u_hi = (t - 0.56) / 0.44
            dome = max(0.032, cos(u_hi * pi * 0.495))
            crest_shoulder = exp(-((u_hi - 0.12) / 0.24) ** 2)
            z_base = (z + 0.054) + 0.098 * sin(u_hi * pi * 0.50)
            rx_base = (0.126 + 0.010 * crest_shoulder) * (dome ** 0.92) + 0.003
            ry_base = (0.138 + 0.012 * crest_shoulder) * (dome ** 0.92) + 0.003
            y_off = 0.012 + 0.022 * u_hi
        brow_v = exp(-((t - 0.525) / 0.065) ** 2)
        hood_env = exp(-((t - 0.58) / 0.14) ** 2)
        half_ang = 0.72 * sin(pi * (0.10 + 0.82 * tt))
        row = []
        for u in np.linspace(-1.0, 1.0, 17):
            a = -pi * 0.5 + u * half_ang
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            abs_ca = abs(ca)
            brow_ridge = 0.016 * (front ** 1.5) * brow_v * (0.45 + 0.55 * exp(-((abs_ca - 0.44) / 0.32) ** 2))
            brow_dip = -0.028 * (front ** 2.4) * brow_v * exp(-(ca / 0.34) ** 2)
            nasal_keel = 0.011 * front * exp(-(ca / 0.20) ** 2) * sin(pi * (0.12 + 0.78 * t))
            scallop = 0.0080 * cos(6.0 * a) * hood_env * (1.0 - 0.65 * front)
            feather = sin(pi * (u * 0.5 + 0.5)) * sin(pi * tt)
            # Clean solid +5 mm sculptural armor crest plate (NO razor-thin Z-fighting edge!)
            lift = 0.0046 + 0.0048 * (feather ** 0.65)
            rx = rx_base + scallop + 0.004 * brow_ridge + lift
            ry = ry_base + brow_ridge + nasal_keel + scallop * 0.45 + lift
            z_pt = z_base + brow_dip + 0.008 * exp(-(ca / 0.22) ** 2) * exp(-((t - 0.74) / 0.24) ** 2) + lift * 0.88
            row.append((rx * ca, y_off + ry * sa, z_pt))
        crown_rows.append(row)
    s.rings(crown_rows, CHITIN_TEAL, True, False)
    # Crisp thin violet beveled rim sealing left & right borders of the arrowhead crown shield!
    s.line([r[0] for r in crown_rows], 0.0038, CHITIN_VIOLET, n=6)
    s.line([r[-1] for r in crown_rows], 0.0038, CHITIN_VIOLET, n=6)
    # Subtle flush emerald nasal bridge rib
    s.bar((0.0, -0.116, z - 0.056), (0.0, -0.130, z + 0.032), 0.0080, CHITIN_TEAL, 0.010, n=10)

    # 6d. RECESSED GLOSSY FACETED EYE SOCKETS & RAZOR-SLANTED GLOWING ICY-CYAN EYES (18.jpg!)
    for side in (-1, 1):
        s.orb((side * 0.044, -0.106, z + 0.004), (0.038, 0.018, 0.017), EYE_FACET, 22, 12, -side * 0.38)
        s.orb((side * 0.045, -0.117, z + 0.003), (0.028, 0.0085, 0.0082), EYE_GLOW, 22, 10, -side * 0.38)
        s.line([
            (side * 0.018, -0.120, z - 0.004),
            (side * 0.045, -0.121, z + 0.012),
            (side * 0.072, -0.104, z + 0.017),
        ], 0.0038, CHITIN_DARK, n=7)
        s.line([
            (side * 0.020, -0.119, z - 0.009),
            (side * 0.047, -0.118, z - 0.004),
            (side * 0.072, -0.102, z + 0.008),
        ], 0.0032, CHITIN_DARK, n=7)

    # Compact dark-obsidian segmented chin mouthplate / labium recessed cleanly between the twin fangs
    s.orb((0.0, -0.098, z - 0.088), (0.024, 0.014, 0.022), CHITIN_DARK, 18, 10)
    for j in range(3):
        s.line([
            (-0.017 + 0.003 * j, -0.108 + 0.002 * j, z - 0.076 - j * 0.010),
            (0.0, -0.112 + 0.002 * j, z - 0.079 - j * 0.010),
            (0.017 - 0.003 * j, -0.108 + 0.002 * j, z - 0.076 - j * 0.010),
        ], 0.0028, CHITIN_SAGE if j == 1 else CHITIN_VIOLET, n=6)

    # 6e. INTEGRATED PREDATORY MANDIBLE TUSKS (`Mandible0`/`Mandible1`)
    # Pivots at (±0.052, -0.092, z - 0.042 = 1.586) — flare cleanly apart on `rotation.z` during speech!
    for side in (-1, 1):
        piv_m = (side * 0.052, -0.092, z - 0.042)
        s.group("Mandible" + str(int(side > 0)), piv_m)

        m_root = (side * 0.054, -0.092, z - 0.042)
        m_cheek = (side * 0.056, -0.114, z - 0.066)
        m_mid = (side * 0.044, -0.120, z - 0.096)
        m_tip = (side * 0.026, -0.112, z - 0.136)
        # Broad sculpted armored violet cheek-mandible root blade integrating smoothly with jawline!
        _chitin_blade(
            s,
            [m_root, m_cheek, m_mid],
            w_start=0.020, w_end=0.012, d_start=0.016, d_end=0.010,
            tile=CHITIN_VIOLET, n=12, ridge_sharp=0.38,
        )
        # Razor-sharp downward pale ivory-lavender predatory fang tusk (18.jpg!)
        s.line([m_cheek, m_mid, m_tip], 0.0135, IVORY_FANG, 0.0014, n=10)
        for frac, tooth_len in ((0.42, 0.012), (0.70, 0.009)):
            tp = _bezier([m_cheek, m_mid, m_tip], frac)
            s.bar(
                tp,
                (tp.x - side * tooth_len, tp.y - 0.002, tp.z - 0.005),
                0.0040, IVORY_FANG, 0.0007, n=6, hard=True,
            )

    s.group("Head", (0.0, 0.0, 1.483))
