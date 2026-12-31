"""11 · Lyra Solis, The Phosphor-Bred Wanderer.

Complete organic scratch rebuild for the Astral Organics house:
- Slender, graceful phosphor-bred humanoid-organic anatomy (zero metal armor, zero rigid spikes)
- Serene sculpted alien face with responsive curved eyelids, luminous opal/phosphor Gaze,
  expressive Lips, and a swept bioluminescent solar-storing coral/sea-angel finned head crest
- Sculpted organic shoulder polyp buds, sweeping ribbed translucent forearm & calf fins,
  and articulated slender organic hands & contoured feet
- Flowing double-sided luminous-trimmed gossamer Veil (pivot (0, 0.13, 1.38)) and
  deeply pleated split Flap0/Flap1 hip/thigh drapes (pivots (±0.095, 0, 0.913)) with
  custom Flow/Sway cloth shape keys engineered for zero knee/leg clipping.

Sculpt space: front is -Y, back is +Y, up is +Z.
"""
from math import cos, exp, pi, sin, sqrt, tau
from mathutils import Vector
import numpy as np

# Tile indices matching paint_v11.py (2048x1536 PBR atlas)
DRAPE = 0          # Iridescent silver-lavender gossamer cloth (Flap0/1, front cascade)
FIN_MEMBRANE = 1   # Pearlescent striated translucent-look organic fin membrane
TRIM_SILK = 2      # Lavender-cyan woven corded trim & sash edge
SKIN = 3           # Iridescent teal-azure phosphor-bred skin (veins, pores, speckles)
PHOSPHOR = 4       # Emissive bioluminescent cyan-white core (eyes, crest tips, sternum filaments)
VEIL_SILK = 5      # Ethereal iridescent aqua-lavender gossamer back veil weave
SKIN_SHADOW = 6    # Deep cool periwinkle-indigo subsurface tissue (recesses, lash crease)
WAIST_BAND = 7     # Contoured folded sea-silver hip sash fabric
SKIN_GLOW = 8      # Pale aquamarine subsurface highlight tissue (sternum, brow/cheek, fin roots)
EYE_OPAL = 9       # Translucent opal-aqua cornea / iris
DRAPE_LINING = 10  # Cool deep sea-lavender inner silk lining for Veil & Flap0/1
LIP_TISSUE = 11    # Soft pearlescent periwinkle-azure organic lips & eyelids

PALETTE = "bcc8e4 7be0eb a19ee6 5ecadc 9cfcff"
FINISH = ["8fc8e2", "4c639e", "8d9ec8", "90eef6", "9cecf6", "5c6b9c", "6b99c9"]
SURFACE_KINDS = {
    0: "cloth", 1: "biolum", 2: "cloth", 3: "biolum", 4: "signal",
    5: "cloth", 6: "biolum", 7: "cloth", 8: "biolum", 9: "glass",
    10: "cloth", 11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
MOUTH_Z = 1.601      # Balanced serene proportion: 64mm below eyes (chin at -114mm)


def _bezier(pts, t):
    """Evaluate a cubic or quadratic Bezier curve at parameter t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _panel(s, rows, tile, flip=False):
    """Emit an open smooth sheet with consistent outward winding."""
    s.rings([row[::-1] for row in rows] if flip else rows, tile, True, False)


def _organic_fin(s, spine_pts, base_r, tip_r, web_span, web_dir,
                 tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True,
                 scallops=3.0, steps=22, ring_n=14, bulb_tip=True):
    """Loft a graceful, smoothly curved 3D organic fin frond with fleshy central rib,
    undulating scalloped translucent membrane webbing, and optional bioluminescent tip bulb.
    Zero straight rigid spikes!"""
    wdir = Vector(web_dir).normalized()
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    rib_pts = []
    edge_pts = []

    for j, p in enumerate(pts):
        t = j / (steps - 1)
        p0 = pts[max(0, j - 1)]
        p1 = pts[min(steps - 1, j + 1)]
        tang = (p1 - p0).normalized()
        # Webbing plane vector orthogonal to spine tangent
        web = (wdir - tang * wdir.dot(tang))
        if web.length < 1e-5:
            web = tang.orthogonal()
        web = web.normalized()
        thick = tang.cross(web).normalized()

        # Fleshy tapered organic rib radius with gentle rounded tip bulb
        bulb = (0.38 * exp(-((t - 0.94) / 0.09) ** 2)) if bulb_tip else 0.0
        r_rib = (base_r * (1.0 - t) ** 0.72 + tip_r * t) * (1.0 + bulb)
        # Smooth undulating scalloped membrane profile peaking mid-frond and rounding softly at tip
        env = sin(pi * (t ** 0.78)) ** 0.65
        lobe = 1.0 + 0.16 * sin(tau * scallops * t - 0.6) * sin(pi * t)
        w_out = web_span * env * lobe

        # Cross-section: rounded teardrop (fleshy leading rib -> thin tapered webbed trailing edge)
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            if ca >= 0.0:
                # Trailing translucent fin web
                u_off = r_rib * 0.55 * ca + w_out * (ca ** 1.35)
                v_off = r_rib * (0.72 - 0.54 * (ca ** 0.75)) * sa
            else:
                # Rounded fleshy leading rib
                u_off = r_rib * 0.95 * ca
                v_off = r_rib * 0.85 * sa
            # Subtle organic lateral cup/curl in the membrane
            curl = 0.14 * w_out * max(0.0, ca) ** 2 * sin(pi * t)
            ring.append(p + web * u_off + thick * (v_off + curl))
        rows.append(ring)
        rib_pts.append(p - web * (r_rib * 0.62))
        edge_pts.append(p + web * (r_rib * 0.52 + w_out))

    # Close tip cleanly with tiny rounded cap
    tip_c = pts[-1] + (pts[-1] - pts[-2]).normalized() * (tip_r * 0.55)
    rows.append([tip_c for _ in range(ring_n)])
    s.rings(rows, tile, True, True)

    # Subtle glowing internal rib vein along the leading curve
    if rib_tile is not None:
        s.line(rib_pts[:steps - 1], max(base_r * 0.34, 0.0022), rib_tile, max(tip_r * 0.32, 0.0012), n=6)

    # Delicate bioluminescent phosphor tip nodule (solar-storing crest/fin tip!)
    if glow_tip:
        tip_rad = max(tip_r * 1.05, 0.0042)
        s.orb(pts[-1], (tip_rad, tip_rad, tip_rad * 1.15), PHOSPHOR, 10, 6)
        # Fine luminous phosphor edge trace along the upper third of the membrane
        s.line(edge_pts[int(steps * 0.45):], max(tip_r * 0.35, 0.0014), PHOSPHOR, 0.0008, n=5)


def _organic_bud(s, base, tip, r_base=0.009, r_tip=0.0055):
    """Small curved bioluminescent sea-polyp nodule / shoulder bud (matches 11.jpg deltoid buds)."""
    a = Vector(base)
    b = Vector(tip)
    mid = a.lerp(b, 0.52) + Vector((0.0, 0.007, 0.006))
    path = [_bezier((a, mid, b), j / 8) for j in range(9)]
    s.line(path, r_base, SKIN_GLOW, r_tip * 0.72, n=8)
    s.orb(b, (r_tip, r_tip, r_tip * 1.15), PHOSPHOR, 10, 6)


# =============================================================================
# 1. SERENE SCULPTED ALIEN FACE, RESPONSIVE EYELIDS/GAZE/LIPS & SWEPT CREST
# =============================================================================

# Head cross-section table: (dh_from_eye_mm, half_w_mm, front_depth_mm, side_y_mm, back_depth_mm)
# Balanced serene humanoid-alien oval-heart proportions matching 11.jpg (chin at -114mm, crown at +134mm)
_SKULL = (
    (-116, 12, 74, 24, 34),
    (-110, 29, 88, 18, 16),
    (-98,  45, 97, 12, -14),
    (-82,  58, 102, 7, -46),
    (-62,  70, 105, 4, -70),
    (-40,  80, 108, 2, -86),
    (-18,  89, 111, 1, -96),
    (4,    93, 111, 1, -102),
    (28,   94, 110, 2, -104),
    (56,   91, 107, 3, -102),
    (82,   84, 100, 5, -96),
    (104,  72, 88,  7, -86),
    (120,  53, 68,  9, -68),
    (130,  30, 40,  10, -44),
    (136,  10, 14,  10, -18),
)


def _skull_section(h_mm):
    for a, b in zip(_SKULL, _SKULL[1:]):
        if h_mm <= b[0]:
            t = (h_mm - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _SKULL[-1][1:]


def _face_depth(x_mm, h_mm):
    """Smooth parametric craniofacial relief in mm (positive = forward toward -Y)."""
    w, front, side, _ = _skull_section(h_mm)
    ax = abs(x_mm)
    span = sqrt(max(0.0, 1.0 - min(1.0, (ax / max(w, 1e-3)) ** 2.6)))

    def pair(cx, ch, rx, rh):
        return exp(-((ax - cx) / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    def mid(ch, rx, rh):
        return exp(-(ax / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    # Graceful serene alien brow arch rising gently toward temples
    brow_h = 21.0 + 0.17 * min(ax, 44.0) - 0.16 * max(0.0, ax - 44.0)
    orbit = (
        8.5 * pair(34.0, brow_h, 28.0, 8.5)
        + 4.0 * pair(8.0, 18.0, 10.0, 12.0)
        - 10.5 * pair(36.0, 0.0, 20.0, 10.5)   # smooth almond orbital socket
        + 4.5 * pair(60.0, 4.0, 15.0, 20.0)
    )
    # Smooth sculpted biological forehead wave-ribs flowing organically into the crown (11.jpg!)
    crest_ribs = (
        2.8 * mid(60.0, 9.5, 42.0)
        + 2.4 * pair(21.0, 64.0, 8.5, 38.0)
        + 2.1 * pair(42.0, 56.0, 8.5, 34.0)
        - 1.0 * pair(11.0, 60.0, 5.5, 32.0)
        - 1.0 * pair(32.0, 58.0, 5.5, 30.0)
    )
    # Delicate graceful nose bridge & softly rounded tip (never pinched!)
    nose = (
        11.5 * mid(-14.0, 10.5, 28.0)
        + 10.5 * mid(-32.0, 12.0, 8.8)
        + 6.5 * pair(11.5, -35.0, 6.2, 5.2)
        - 1.6 * pair(7.5, -39.5, 3.2, 2.0)
    )
    # High serene cheekbones & softly tapered feminine-alien jaw
    cheeks = (
        12.0 * pair(45.0, -18.0, 24.0, 17.0)
        - 4.2 * pair(54.0, -54.0, 16.0, 20.0)
    )
    # Balanced philtrum, serene mouth mound, graceful soft chin
    mouth_zone = (
        7.5 * mid(-62.0, 28.0, 18.0)
        + 2.2 * pair(4.5, -47.0, 3.0, 6.5)
        - 3.2 * mid(-64.0, 21.0, 4.5)    # gentle recessed pocket behind Lips
        - 2.4 * mid(-81.0, 19.0, 5.5)    # mentolabial curve
        + 8.5 * mid(-98.0, 19.0, 14.0)   # graceful serene chin
    )
    return side + span * (front - side + orbit + crest_ribs + nose + cheeks + mouth_zone)


def _face_pt(x_mm, h_mm, lift_mm=0.0):
    return (x_mm * 0.001, -(_face_depth(x_mm, h_mm) + lift_mm) * 0.001, EYE_Z + h_mm * 0.001)


def _almond_eye_mesh(s, side, ex_mm, y_base, z_base, w_mm, h_mm, lift_mm, tile):
    """Build a smoothly curved, tapered almond eye surface (matches 11.jpg serene alien eyes)."""
    ex = side * ex_mm * 0.001
    rows = []
    for ri, frac in enumerate((1.0, 0.78, 0.52, 0.26, 0.02)):
        row = []
        for k in range(28):
            a = tau * k / 28
            ca, sa = cos(a), sin(a)
            # Almond pinch at inner/outer corners + graceful upward outer-temple tilt
            u = w_mm * frac * ca
            almond = max(0.0, 1.0 - 0.88 * (ca * ca)) ** 0.55
            tilt = 2.6 * (u / max(w_mm, 1e-3))
            v = h_mm * frac * sa * (0.45 + 0.55 * almond) + tilt
            # Gentle spherical corneal dome curving back toward corners
            dome = (1.0 - frac * frac) * 5.2 - 3.6 * ((u / max(w_mm, 1e-3)) ** 2)
            row.append((ex + side * u * 0.001, y_base - (lift_mm + dome) * 0.001, z_base + v * 0.001))
        rows.append(row)
    s.rings(rows, tile, True, True)


def _build_head(s):
    s.group("Head", HEAD_PIVOT)

    # Seamless graceful organic neck sleeve matching torso trapezius flare
    s.form([
        (1.468, 0.065, 0.062,  0.008),
        (1.505, 0.060, 0.058,  0.005),
        (1.540, 0.058, 0.058, -0.003),
        (1.568, 0.060, 0.064, -0.011),
        (1.600, 0.062, 0.066, -0.008),
    ], SKIN, 32)

    # High-res sculpted organic craniofacial mesh
    heights = (
        [-116, -112, -108, -102, -96]
        + list(range(-90, 94, 3))
        + [98, 104, 110, 116, 122, 127, 132, 136]
    )
    rows = []
    for h_mm in heights:
        w, _, side, back = _skull_section(h_mm)
        row = []
        for j in range(-38, 39):
            t = j / 38.0
            x_mm = w * t * (1.05 - 0.05 * t * t)
            row.append(_face_pt(x_mm, h_mm))
        for j in range(1, 24):
            a = pi * j / 24.0
            x_mm = w * cos(a)
            depth_mm = side + (back - side) * sin(a)
            if h_mm > 18:
                depth_mm -= 5.0 * sin(a) * exp(-((h_mm - 70.0) / 52.0) ** 2)
            row.append((x_mm * 0.001, -depth_mm * 0.001, EYE_Z + h_mm * 0.001))
        rows.append(row)
    s.rings(rows, SKIN, True, True)

    # Smooth sculpted responsive almond eyelids in soft translucent SKIN / SKIN_GLOW (NO dark eyeliner!)
    for side in (-1, 1):
        ex = side * 36.0
        for upper in (True, False):
            lid_rows = [[] for _ in range(4)]
            for k in range(21):
                t = k / 10.0 - 1.0  # -1 inner canthus -> +1 outer canthus
                tilt = 2.6 * t + 0.9 * max(0.0, t) ** 2
                arch = (8.4 if upper else -6.8) * max(0.0, 1.0 - 0.98 * t * t) ** 0.72
                x_mm = ex + side * 19.5 * t
                h_edge = tilt + arch
                for ri, (dh, lift) in enumerate(
                    ((0.0, 2.2), (1.8, 3.6), (4.6, 2.4), (8.2, 0.1)) if upper
                    else ((0.0, 2.0), (-1.6, 3.1), (-4.0, 1.8), (-6.8, 0.0))
                ):
                    lid_rows[ri].append(_face_pt(x_mm, h_edge + dh, lift))
            _panel(s, lid_rows, SKIN_GLOW if upper else SKIN, flip=(side < 0) ^ upper)

        # Delicate organic ear-gill / cheek-side fin base
        s.orb((side * 0.089, 0.006, EYE_Z - 0.010), (0.014, 0.020, 0.028), SKIN, 12, 8)
        for gi in range(3):
            gz = EYE_Z - 0.068 - gi * 0.015
            s.line([
                (side * 0.054, -0.024, gz),
                (side * 0.059, -0.003, gz - 0.004),
                (side * 0.053,  0.017, gz - 0.007),
            ], 0.0014, SKIN_SHADOW, 0.0007, n=5)

    # Subtle recessed inner mouth pocket behind Lips
    s.orb(_face_pt(0.0, -64.0, -1.8), (0.022, 0.005, 0.0045), SKIN_SHADOW, 14, 6)

    # -------------------------------------------------------------------------
    # SWEPT BIOLUMINESCENT SOLAR-STORING FINNED HEAD CREST (11.jpg homage!)
    # Lush, fuller, curved coral/sea-angel fronds seamlessly rooted into the skull!
    # -------------------------------------------------------------------------
    # Central smooth dorsal cranial fin-ridge flowing over crown & occiput
    _organic_fin(
        s,
        [(0.0, -0.058, EYE_Z + 0.106), (0.0, -0.008, EYE_Z + 0.150),
         (0.0,  0.068, EYE_Z + 0.146), (0.0,  0.122, EYE_Z + 0.084)],
        base_r=0.013, tip_r=0.0048, web_span=0.032, web_dir=(0.0, 0.25, 1.0),
        tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=4.0, steps=22,
    )

    for side in (-1, 1):
        # 1. Crown Swept Coral-Horn Frond Pair (compact, lush, organically rooted into forehead!)
        _organic_fin(
            s,
            [(side * 0.034, -0.072, EYE_Z + 0.076),
             (side * 0.074, -0.032, EYE_Z + 0.152),
             (side * 0.106,  0.038, EYE_Z + 0.198),
             (side * 0.078,  0.092, EYE_Z + 0.226)],
            base_r=0.022, tip_r=0.0072, web_span=0.038, web_dir=(side * 0.28, 0.86, 0.32),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=3.0, steps=24,
        )
        # Delicate secondary coral fork branching off the upper crown frond (11.jpg!)
        _organic_fin(
            s,
            [(side * 0.078, -0.010, EYE_Z + 0.145),
             (side * 0.125,  0.018, EYE_Z + 0.172),
             (side * 0.136,  0.056, EYE_Z + 0.195)],
            base_r=0.011, tip_r=0.0048, web_span=0.022, web_dir=(side * 0.2, 0.82, -0.45),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.0, steps=16,
        )
        # 2. Upper Temple Swept Fin Pair (broad sculpted sea-anemone fronds)
        _organic_fin(
            s,
            [(side * 0.070, -0.048, EYE_Z + 0.054),
             (side * 0.134, -0.004, EYE_Z + 0.112),
             (side * 0.172,  0.056, EYE_Z + 0.148),
             (side * 0.152,  0.104, EYE_Z + 0.172)],
            base_r=0.018, tip_r=0.0062, web_span=0.034, web_dir=(side * 0.15, 0.84, -0.48),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=3.0, steps=22,
        )
        # 3. Mid-Ear Swept Sea-Angel Fin Pair (lush curving lateral fronds)
        _organic_fin(
            s,
            [(side * 0.088, -0.016, EYE_Z + 0.012),
             (side * 0.148,  0.022, EYE_Z + 0.046),
             (side * 0.184,  0.074, EYE_Z + 0.068),
             (side * 0.172,  0.112, EYE_Z + 0.082)],
            base_r=0.015, tip_r=0.0056, web_span=0.030, web_dir=(side * 0.1, 0.72, -0.68),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.5, steps=20,
        )
        # 4. Lower Cheek / Gill-Frond Pair
        _organic_fin(
            s,
            [(side * 0.084, 0.006, EYE_Z - 0.028),
             (side * 0.132, 0.036, EYE_Z - 0.018),
             (side * 0.156, 0.078, EYE_Z - 0.004),
             (side * 0.145, 0.102, EYE_Z + 0.008)],
            base_r=0.0115, tip_r=0.0046, web_span=0.022, web_dir=(0.0, 0.65, -0.75),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.0, steps=18,
        )
        # 5. Delicate Lower Neck-Gill Accent Frond
        _organic_fin(
            s,
            [(side * 0.068, 0.020, EYE_Z - 0.060),
             (side * 0.102, 0.052, EYE_Z - 0.058),
             (side * 0.118, 0.082, EYE_Z - 0.048)],
            base_r=0.0085, tip_r=0.0038, web_span=0.015, web_dir=(0.0, 0.5, -0.86),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=1.5, steps=14,
        )

    # -------------------------------------------------------------------------
    # GAZE (Pivot MUST be at Z = 1.665 = 1.483 + 0.182 for voyager_registry.gd!)
    # Serene tapered almond glowing eyes nestled cleanly inside sculpted eyelids
    # -------------------------------------------------------------------------
    s.group("Gaze", (0.0, -0.106, EYE_Z))
    for side in (-1, 1):
        # Soft translucent opal-aqua outer almond sclera/limbus
        _almond_eye_mesh(s, side, 36.0, -0.100, EYE_Z, 17.5, 7.6, 0.0, EYE_OPAL)
        # Radiant bioluminescent cyan-white inner almond glow (11.jpg serene glow!)
        _almond_eye_mesh(s, side, 36.0, -0.102, EYE_Z + 0.0005, 12.2, 5.6, 2.2, PHOSPHOR)

    # -------------------------------------------------------------------------
    # LIPS (Pivot centered on mouth at MOUTH_Z = 1.601 for smooth speech scaling)
    # Fuller, graceful, softly blended organic lips — zero harsh black seam!
    # -------------------------------------------------------------------------
    s.group("Lips", (0.0, -0.108, MOUTH_Z))
    up_rows = [[] for _ in range(5)]
    lo_rows = [[] for _ in range(5)]
    for k in range(25):
        t = k / 12.0 - 1.0  # -1..1
        x_mm = 26.5 * t
        env = max(0.0, 1.0 - 0.96 * t * t) ** 0.65
        cupid = 1.9 * exp(-((abs(t) - 0.24) / 0.18) ** 2) - 0.9 * exp(-(t / 0.13) ** 2)
        smile = 2.0 * t * t
        seam_h = -64.0 + smile
        for ri, (dh, lift) in enumerate((
            (0.1, 1.8), (1.8, 4.4), (3.8 + cupid, 4.6), (5.8 + cupid, 2.8), (7.6 + cupid, 0.2)
        )):
            up_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
        for ri, (dh, lift) in enumerate((
            (-0.1, 1.6), (-2.2, 4.8), (-4.8, 5.0), (-7.2, 2.8), (-9.2, 0.1)
        )):
            lo_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
    _panel(s, up_rows, LIP_TISSUE, flip=False)
    _panel(s, lo_rows, LIP_TISSUE, flip=True)
    # Very delicate soft tissue crease between lips (gentle, never harsh)
    s.line(up_rows[0][3:-3], 0.0007, SKIN_SHADOW, 0.0004, n=5)

    s.group("Head", HEAD_PIVOT)


# =============================================================================
# 2. SLENDER ORGANIC TORSO, STERNUM PHOSPHOR HEART & SCULPTED WAIST SASH
# =============================================================================

# Slender graceful organic torso profile: (z, half_w, depth_y, y_offset)
# Smooth anatomical flare from neck through trapezius/clavicles into shoulders!
_TORSO_PROF = (
    (0.800, 0.088, 0.084,  0.006),
    (0.855, 0.136, 0.104,  0.004),
    (0.913, 0.158, 0.114,  0.002),  # graceful hip crest
    (0.975, 0.146, 0.108,  0.000),
    (1.045, 0.123, 0.098,  0.002),  # slender sculpted waist
    (1.115, 0.130, 0.104,  0.001),  # lower ribcage
    (1.190, 0.152, 0.118, -0.004),  # mid ribcage
    (1.270, 0.178, 0.124, -0.007),  # sculpted upper chest
    (1.345, 0.214, 0.114, -0.003),  # seamless organic shoulder transition
    (1.385, 0.194, 0.100,  0.002),  # sculpted clavicle/deltoid shelf
    (1.425, 0.134, 0.086,  0.006),  # smooth trapezius sweep (no sharp neck shelf!)
    (1.460, 0.086, 0.072,  0.007),  # graceful lower-neck flare
    (1.500, 0.064, 0.061,  0.007),  # anatomical mid-neck
    (1.548, 0.058, 0.057,  0.005),  # upper neck overlapping Head seamlessly
)


def _torso_sec(z):
    for a, b in zip(_TORSO_PROF, _TORSO_PROF[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _TORSO_PROF[-1][1:]


def _build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # Continuous high-res sculpted organic torso with anatomical relief (zero armor!)
    zs = np.linspace(0.800, 1.548, 56)
    n_ang = 56
    rows = []
    for z in zs:
        w, d, y0 = _torso_sec(z)
        row = []
        for j in range(n_ang):
            a = tau * j / n_ang
            ca, sa = cos(a), sin(a)
            x = w * ca
            y = y0 + d * sa
            front = max(0.0, -sa)
            back = max(0.0, sa)
            ax = abs(x)

            # Refined clavicle ridges, suprasternal hollow, chest contours, costal arch & SCM cords
            scm_x = 0.013 + 0.036 * max(0.0, min(1.0, (z - 1.392) / 0.135))
            clav_z = 1.376 + 0.014 * min(1.0, ax / 0.14)
            chest_contour = (
                0.022 * exp(-((ax - 0.068) / 0.050) ** 2 - ((z - 1.264) / 0.052) ** 2)
                + 0.010 * exp(-((ax - 0.088) / 0.066) ** 2 - ((z - clav_z) / 0.013) ** 2)  # crisp collarbones
                - 0.007 * exp(-(ax / 0.022) ** 2 - ((z - 1.384) / 0.018) ** 2)             # suprasternal notch
                - 0.009 * exp(-(ax / 0.024) ** 2 - ((z - 1.258) / 0.065) ** 2)             # sternum valley
                + 0.006 * exp(-((ax - 0.032) / 0.028) ** 2 - ((z - 1.115) / 0.068) ** 2)   # subtle abs
                - 0.005 * exp(-(ax / 0.015) ** 2 - ((z - 1.075) / 0.095) ** 2)             # linea alba
                + 0.005 * exp(-((ax - 0.095) / 0.032) ** 2 - ((z - 1.165) / 0.045) ** 2)   # rib arch
                + 0.005 * exp(-((ax - scm_x) / 0.011) ** 2 - ((z - 1.456) / 0.058) ** 2)   # graceful neck cords
            ) * front

            # Sculpted scapulae & graceful spinal valley on the back
            back_contour = (
                0.010 * exp(-((ax - 0.072) / 0.048) ** 2 - ((z - 1.305) / 0.062) ** 2)
                - 0.010 * exp(-(ax / 0.022) ** 2 - ((z - 1.180) / 0.190) ** 2)
                + 0.010 * exp(-((ax - 0.062) / 0.052) ** 2 - ((z - 0.905) / 0.065) ** 2)
            ) * back

            y = y - chest_contour + back_contour
            row.append((x, y, z))
        rows.append(row)
    s.rings(rows, SKIN, True, True)

    # -------------------------------------------------------------------------
    # RICH ORGANIC UPPER-TORSO ANATOMY:
    # 1) Solar-storing sternum calyx + luminous heart
    # 2) 4 pairs of delicate layered organic phosphor-membrane ribs along ribcage
    # 3) Flowing luminous gossamer shoulder shawl-collar bridging neck, shoulders & Veil
    # 4) Light draped upper-bodice gossamer cross-sash & under-bust wrap tying into waist!
    # -------------------------------------------------------------------------
    # 1. Enriched solar-storing sternum calyx & luminous phosphor heart
    s.orb((0.0, -0.123, 1.258), (0.030, 0.010, 0.066), SKIN_GLOW, 18, 12)
    s.orb((0.0, -0.130, 1.264), (0.014, 0.006, 0.036), PHOSPHOR, 14, 10)
    for side in (-1, 1):
        # Delicate organic fin-calyx petals cupping the sternum core
        _organic_fin(
            s,
            [(side * 0.014, -0.126, 1.210),
             (side * 0.036, -0.134, 1.262),
             (side * 0.022, -0.126, 1.326)],
            base_r=0.0045, tip_r=0.0022, web_span=0.011, web_dir=(side * 0.9, -0.3, 0.1),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=False, scallops=2.0, steps=14, bulb_tip=False,
        )

        # 2. 4 pairs of delicate layered organic phosphor-membrane ribs hugging lateral ribcage
        for ri, (rz, reach_y, r_len) in enumerate((
            (1.225, -0.096, 0.055),
            (1.182, -0.098, 0.058),
            (1.140, -0.090, 0.052),
            (1.100, -0.082, 0.044),
        )):
            w_r, d_r, y0_r = _torso_sec(rz)
            # Rib sweeps from lateral-rear ribcage around the flank toward anterior solar plexus
            rib_pts = [
                (side * (w_r * 0.96),          y0_r + d_r * 0.42,           rz + 0.016),
                (side * (w_r * 1.03),          y0_r - d_r * 0.15,           rz + 0.004),
                (side * (w_r * 0.78),          y0_r + reach_y - 0.006,      rz - 0.012),
                (side * (w_r * 0.48 - 0.005 * ri), y0_r + reach_y - 0.010,  rz - 0.020),
            ]
            _organic_fin(
                s, rib_pts,
                base_r=0.0052, tip_r=0.0026, web_span=0.013, web_dir=(0.0, -0.2, 0.98),
                tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=(ri < 2),
                scallops=2.0, steps=14, ring_n=10, bulb_tip=False,
            )

    # 3. Flowing Organic Luminous Gossamer Shoulder Collar / Shawl-Mantle (bridges neck, shoulders & Veil!)
    # Open V-front framing the clavicles & sternum; wraps gracefully over upper shoulders & rear neck!
    shawl_outer, shawl_inner = [], []
    # u in [-1, 1]: -1 = front-left V-lapel, 0 = center back collar, +1 = front-right V-lapel
    # v in [0, 1]: 0 = outer billowing scalloped shoulder hem, 1 = raised organic neck collar rim
    for vi, v in enumerate(np.linspace(0.0, 1.0, 14)):
        q = 1.0 - v
        row_o, row_i = [], []
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 41)):
            au = abs(u)
            # Angle a: u=0 is back (+pi/2), u=±1 sweeps around shoulders to front V-lapels (-1.18 rad)
            ang = pi * 0.5 - u * 2.75
            ca, sa = cos(ang), sin(ang)
            front = max(0.0, -sa)
            side_w = abs(ca)

            # Collar rises softly behind the neck (z=1.458), slopes down into an open V at front (z=1.345)
            neck_z = 1.456 - 0.115 * (front ** 1.35) - 0.025 * (side_w ** 2.0)
            # Outer shawl edge drapes generously over the shoulder caps (z=1.335 over deltoids, 1.305 at back)
            scallop = 0.012 * cos(u * pi * 6.0)
            hem_z = 1.318 + 0.036 * (side_w ** 1.5) - 0.018 * (front ** 1.5) + scallop
            z = hem_z + (neck_z - hem_z) * v

            # Smooth radial flare from neck collar out over the shoulder sockets (hiding arm seams!)
            w_base = 0.088 + 0.168 * (q ** 0.78) * (0.72 + 0.36 * side_w)
            d_base = 0.076 + 0.095 * (q ** 0.85) * (0.75 + 0.25 * max(0.0, sa))
            fold = (0.008 * cos(u * pi * 7.0) + 0.004 * sin(u * pi * 13.0 + 1.5 * v)) * (0.2 + 0.8 * q)

            x = (w_base + fold) * ca
            y = 0.008 + (d_base + fold) * sa
            # Pull outer front lapels smoothly inward toward sternum V without colliding with chest
            if front > 0.2:
                y -= 0.014 * front * (0.4 + 0.6 * q)
            row_o.append((x, y, z))
            # Slightly inset inner lining toward body center
            row_i.append((x * 0.975, y * 0.975 + 0.002 * sa, z - 0.002))
        shawl_outer.append(row_o)
        shawl_inner.append(row_i)
    _panel(s, shawl_outer, VEIL_SILK, flip=False)
    _panel(s, shawl_inner, DRAPE_LINING, flip=True)
    # Woven iridescent lavender-cyan collar & scalloped hem trim + delicate luminous phosphor edge!
    s.line(shawl_outer[0], 0.0038, TRIM_SILK, n=6)
    s.line(shawl_outer[1][2:-2], 0.0017, PHOSPHOR, n=5)
    s.line(shawl_outer[-1], 0.0042, TRIM_SILK, n=6)
    for col in (0, -1):
        s.line([r[col] for r in shawl_outer], 0.0034, TRIM_SILK, n=6)

    # 4. Light Draped Upper-Bodice Gossamer Sash & Under-Bust Wrap (visually links shawl -> waist -> Veil!)
    # (a) Contoured pleated gossamer midriff/under-bust wrap band (z ~ 1.15..1.195)
    band_rows = []
    for vi, v in enumerate(np.linspace(0.0, 1.0, 7)):
        row = []
        for j in range(44):
            a = tau * j / 44
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Gentle graceful dip below the sternum core, rising slightly toward back
            dip = -0.028 * (front ** 1.8) + 0.014 * max(0.0, sa)
            z = 1.152 + 0.044 * v + dip
            w_b, d_b, y0_b = _torso_sec(z)
            pleat = 0.0032 * sin(v * pi * 3.0 + 2.0 * ca) * sin(v * pi)
            ease = 0.013 + pleat
            row.append(((w_b + ease) * ca, y0_b + (d_b + ease) * sa, z))
        band_rows.append(row)
    s.rings(band_rows, DRAPE, True, True)
    s.line(band_rows[0] + band_rows[0][:1], 0.0026, TRIM_SILK, n=6)
    s.line(band_rows[-1] + band_rows[-1][:1], 0.0026, TRIM_SILK, n=6)

    # (b) Asymmetric pleated diagonal gossamer stole sweeping from left shawl-shoulder down
    # across the ribcage (framing the sternum core cleanly!) into the right hip waist sash!
    stole_rows = []
    for ti, t in enumerate(np.linspace(0.0, 1.0, 28)):
        # Path wraps from left upper shoulder (-0.145, z=1.385) -> sweeping gracefully BELOW
        # the radiant sternum heart -> right hip (+0.115, z=0.96)
        ang = -pi * 0.5 - 0.90 * (1.0 - t) + 0.92 * t
        z_c = 1.385 - 0.422 * t - 0.042 * sin(pi * t)
        w_s, d_s, y0_s = _torso_sec(min(max(z_c, 0.85), 1.42))
        row = []
        # Ribbon width with 3 soft silk micro-pleats across its breadth
        half_bw = 0.028 * (0.85 + 0.35 * sin(pi * t))
        for si, sv in enumerate(np.linspace(-1.0, 1.0, 9)):
            a_pt = ang + sv * 0.14
            z_pt = z_c + sv * half_bw * 0.55
            w_p, d_p, y0_p = _torso_sec(min(max(z_pt, 0.85), 1.42))
            pleat = 0.0035 * cos(sv * pi * 2.5)
            ease = 0.017 + 0.005 * sin(pi * t) + pleat
            # Keep clear of sculpted chest contour
            front_p = max(0.0, -sin(a_pt))
            chest_clear = 0.018 * exp(-((abs(w_p * cos(a_pt)) - 0.068) / 0.056) ** 2 - ((z_pt - 1.264) / 0.058) ** 2) * front_p
            row.append(((w_p + ease) * cos(a_pt), y0_p + (d_p + ease) * sin(a_pt) - chest_clear, z_pt))
        stole_rows.append(row)
    _panel(s, stole_rows, DRAPE, flip=False)
    s.line([r[0] for r in stole_rows], 0.0024, TRIM_SILK, n=5)
    s.line([r[-1] for r in stole_rows], 0.0024, TRIM_SILK, n=5)
    # Delicate luminous pearl-node brooch fastening the stole at the left shoulder lapel
    s.orb((-0.118, -0.098, 1.356), (0.012, 0.008, 0.012), SKIN_GLOW, 10, 6)
    s.orb((-0.118, -0.105, 1.356), (0.0058, 0.004, 0.0058), PHOSPHOR, 8, 5)

    # Subtle dorsal spine bioluminescent nodes along upper back
    for k in range(5):
        sz = 1.365 - k * 0.048
        w, d, y0 = _torso_sec(sz)
        s.orb((0.0, y0 + d - 0.005, sz), (0.0055, 0.0048, 0.0085), PHOSPHOR if k < 2 else SKIN_GLOW, 8, 5)

    # -------------------------------------------------------------------------
    # SCULPTED FOLDED ORGANIC WAIST SASH & SHORT FRONT LOIN CASCADE (11.jpg!)
    # -------------------------------------------------------------------------
    # Double-wrapped gossamer waist sash dipping gracefully into a V at front center
    sash_rows = []
    for vi, v in enumerate(np.linspace(0.0, 1.0, 11)):
        row = []
        for j in range(44):
            a = tau * j / 44
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Graceful V-dip at front center, higher over hips
            dip = -0.056 * (front ** 2.2) + 0.018 * (abs(ca) ** 1.6)
            z = 0.895 + 0.095 * v + dip * (1.0 - 0.35 * v)
            w_t, d_t, y0 = _torso_sec(min(max(z, 0.81), 1.05))
            fold = 0.0045 * sin(v * pi * 5.0 + 3.0 * ca) * sin(v * pi)
            ease = 0.015 + 0.007 * (1.0 - v) + fold
            row.append(((w_t + ease) * ca, y0 + (d_t + ease) * sa, z))
        sash_rows.append(row)
    s.rings(sash_rows, WAIST_BAND, True, True)
    # Woven iridescent lavender-cyan piping along top and bottom borders of the waist sash
    s.line(sash_rows[-1] + sash_rows[-1][:1], 0.0042, TRIM_SILK, n=7)
    s.line(sash_rows[0] + sash_rows[0][:1], 0.0036, TRIM_SILK, n=7)
    # Delicate luminous center hip clasp / organic pearl-node where the front folds gather
    s.orb((0.0, -0.132, 0.916), (0.016, 0.009, 0.012), SKIN_GLOW, 12, 8)
    s.orb((0.0, -0.139, 0.916), (0.0075, 0.005, 0.0075), PHOSPHOR, 10, 6)

    # Graceful pleated central front gossamer cascade (hangs clearly in front of the gap
    # between thighs, tapering to a delicate sea-fin point at z ~ 0.61 — zero leg clipping!)
    front_outer = []
    front_inner = []
    for vi, v in enumerate(np.linspace(0.0, 1.0, 20)):
        # v=0 bottom tip, v=1 top waist gather
        q = 1.0 - v
        row_o, row_i = [], []
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 21)):
            # Taper softly to a slender gossamer ribbon point at bottom
            half_w = 0.082 * (0.28 + 0.72 * v ** 0.75)
            x = half_w * u
            pleat = (0.011 * cos(u * pi * 3.5) + 0.004 * sin(u * pi * 7.0 + q * 2.0)) * (0.25 + 0.75 * q)
            # Irregular gossamer pointed hem
            hem_z = 0.605 + 0.075 * (abs(u) ** 1.6) + 0.012 * cos(u * pi * 5.0)
            z = hem_z + (0.922 - hem_z) * v
            # Gently curves forward away from thighs so stride never intersects
            y_base = -0.134 - 0.042 * (q ** 1.25) + 0.024 * (u * u) * (0.4 + 0.6 * v)
            row_o.append((x, y_base - pleat, z))
            row_i.append((x, y_base - pleat + 0.004, z))
        front_outer.append(row_o)
        front_inner.append(row_i)
    _panel(s, front_outer, DRAPE, flip=False)
    _panel(s, front_inner, DRAPE_LINING, flip=True)
    s.line(front_outer[0], 0.0022, TRIM_SILK, n=5)
    for col in (0, -1):
        s.line([r[col] for r in front_outer], 0.0022, TRIM_SILK, n=5)


# =============================================================================
# 3. FLOWING LUMINOUS-TRIMMED GOSSAMER VEIL (Pivot (0, 0.13, 1.38))
# =============================================================================

def _build_veil(s):
    s.group("Veil", (0.0, 0.13, 1.38))

    def veil_pt(u, v, thickness=0.0):
        # u in [-1, 1] left-to-right, v in [0, 1] hem-to-shoulder
        q = 1.0 - v
        au = abs(u)
        # Graceful shoulder mantle expanding into sweeping twin-lobed sea-silk hem
        half_w = 0.184 + 0.148 * (q ** 1.18) - 0.022 * sin(pi * q)
        x = half_w * u
        # Deep organic fluted pleats widening smoothly from shoulder gather to hem
        flute = (
            0.024 * cos(u * pi * 4.0)
            + 0.011 * cos(u * pi * 8.0 + 0.6 * q)
            + 0.005 * sin(u * pi * 13.0 - 1.1 * q)
        ) * (0.12 + 0.88 * (q ** 0.85))
        # Natural gravity S-curve drape: floats cleanly behind scapulae (zero poke-through!),
        # gently follows small of back, then billows gracefully outward into cascading hem!
        wrap_curve = -0.052 * (au ** 2.0) * (0.85 * v + 0.15)
        s_curve = -0.010 * sin(pi * q) + 0.142 * (q ** 1.65)
        y = 0.142 + s_curve + wrap_curve + flute + thickness
        # Twin-swallowtail scalloped sea-angel trailing hem
        swallow = -0.095 * exp(-((au - 0.56) / 0.28) ** 2) + 0.052 * exp(-(au / 0.22) ** 2)
        scallop = 0.016 * cos(u * pi * 6.0)
        hem_z = 0.435 + swallow + 0.082 * (au ** 2.4) + scallop
        top_z = 1.404 - 0.028 * (au ** 1.7)
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(-1.0, 1.0, 39)
    vs = np.linspace(0.0, 1.0, 26)
    outer = [[veil_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[veil_pt(u, v, -0.0045) for u in us] for v in vs]

    # Outer face points +Y (back), inner face points -Y (toward torso)
    _panel(s, outer, VEIL_SILK, flip=True)
    _panel(s, inner, DRAPE_LINING, flip=False)

    # Woven lavender-cyan trim along hem & side borders + delicate luminous phosphor filament!
    s.line(outer[0], 0.0036, TRIM_SILK, n=6)
    s.line(outer[1], 0.0018, PHOSPHOR, n=5)
    for col in (0, -1):
        edge = [row[col] for row in outer]
        s.line(edge, 0.0034, TRIM_SILK, n=6)
        s.line([veil_pt(us[col] * 0.96, v, 0.0025) for v in vs], 0.0015, PHOSPHOR, n=5)
    # Shoulder anchor collar & luminous back clasp nodes
    s.line(outer[-1], 0.0055, TRIM_SILK, n=7)
    for side in (-1, 1):
        p_clasp = veil_pt(side * 0.72, 0.98, 0.004)
        s.orb(p_clasp, (0.011, 0.007, 0.011), SKIN_GLOW, 10, 6)
        s.orb((p_clasp[0], p_clasp[1] + 0.005, p_clasp[2]), (0.0055, 0.004, 0.0055), PHOSPHOR, 8, 5)

    # Reset group to Chest
    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 4. FLOWING SPLIT PLEATED HIP/THIGH DRAPES (Flap0/Flap1, pivots (±0.095,0,0.913))
# =============================================================================

def _build_flap(s, k, side):
    """Graceful split pleated hip/thigh drapes matching 11.jpg:
    - Anchored cleanly inside the hip sash at z = 0.965
    - Deep radial organic pleats sweeping outward past the thighs and knees
    - Tapered irregular sea-fin gossamer trailing hem (z ~ 0.36..0.58)
    - Open front-center and raised rear-knee clearance -> ZERO thigh/knee/calf clipping!
    """
    s.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))

    def flap_pt(u, v, loft=0.0):
        # u in [0, 1]: 0 = front-inner edge, 0.5 = outer-lateral hip/thigh, 1 = rear-outer edge
        # v in [0, 1]: 0 = trailing hem, 1 = top hip waistband
        q = 1.0 - v
        # Angle sweeps from front-inner (-1.12 rad) around outer side (0 rad) to rear-outer (+1.28 rad)
        # Leaving a clean gap at back center (+pi/2) so opposed thighs & bending knees stay 100% clear!
        a0 = -1.10 + 0.24 * q
        a1 = 1.24 - 0.14 * q
        a = a0 + u * (a1 - a0)
        ca, sa = cos(a), sin(a)

        # Deep organic radial silk pleats fanning from hip to hem (7 crisp sculpted folds!)
        pleat = (
            0.015 * sin(u * pi * 7.0 + side * 0.4 + 0.6 * q)
            + 0.007 * cos(u * pi * 13.0 - 1.1 * q)
        ) * (0.14 + 0.86 * (q ** 0.78))

        # Soft gravity-draped flare clear of thigh & knee without stiff triangular A-frame
        out_flare = 0.168 + 0.105 * (q ** 1.55) + 0.020 * exp(-((u - 0.44) / 0.34) ** 2) * (q ** 1.2)
        depth_flare = 0.126 + 0.072 * (q ** 1.35)

        # Irregular tapered sea-fin / gossamer trailing hem:
        # Longest graceful points along the outer lateral sweep (u ~ 0.35..0.68),
        # higher cut at front-inner and directly behind the knee (u > 0.75) for zero calf clipping!
        lateral_drop = -0.155 * exp(-((u - 0.46) / 0.27) ** 2)
        rear_lift = 0.130 * (max(0.0, u - 0.68) / 0.32) ** 1.5
        front_lift = 0.115 * (max(0.0, 0.25 - u) / 0.25) ** 1.5
        tatter = 0.032 * sin(u * pi * 7.0 + 0.5) + 0.016 * cos(u * pi * 13.0)
        hem_z = 0.520 + lateral_drop + rear_lift + front_lift + tatter
        top_z = 0.968 - 0.032 * max(0.0, -sa) ** 1.8

        x = side * (out_flare + pleat + loft) * ca
        x += side * 0.016 * (q ** 1.5) * max(0.0, ca)
        y = (depth_flare + pleat + loft) * sa + 0.032 * q * q
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(0.0, 1.0, 35)
    vs = np.linspace(0.0, 1.0, 22)
    outer = [[flap_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[flap_pt(u, v, -0.0042) for u in us] for v in vs]

    _panel(s, outer, DRAPE, flip=(side < 0))
    _panel(s, inner, DRAPE_LINING, flip=(side > 0))

    # Delicate woven lavender-cyan trim along the tapered hem and leading front edge
    s.line(outer[0], 0.0028, TRIM_SILK, n=6)
    s.line(outer[1][4:-4], 0.0014, PHOSPHOR, n=5)
    s.line([row[0] for row in outer], 0.0032, TRIM_SILK, n=6)
    s.line([row[-1] for row in outer], 0.0026, TRIM_SILK, n=6)


# =============================================================================
# 5. CUSTOM FLOWING CLOTH SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group_name):
    """Attach smooth organic 'Flow' (stride billow/ripple) and 'Sway' (turn lag) shape keys.
    Keeps top anchors strictly pinned while ensuring Flap0/1 flare gracefully clear of knees."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)
    # Tighter pin near top seam so shoulder/waist edges stay completely sealed
    pin = np.clip((t - 0.06) / 0.94, 0.0, 1.0)
    pin = pin * pin * (3.0 - 2.0 * pin)

    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    flow_key = obj.shape_key_add(name="Flow", from_mix=False)
    flow_key.slider_min = -1.0
    flow_key.slider_max = 1.5
    if group_name == "Veil":
        ripple = (0.018 * np.sin(x * 18.0 + t * 6.0) + 0.008 * np.cos(x * 31.0 - t * 4.0)) * pin
        dy = (0.165 * pin + 0.040 * t * t * np.sin(x * 10.0)) + ripple
        dz = 0.048 * pin * t + 0.012 * np.cos(x * 15.0 + t * 4.5) * pin
        dx = 0.028 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
    else:  # Flap0 / Flap1
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = 0.012 * np.sin(y * 16.0 + t * 5.2) * pin
        dx = side * 0.048 * pin + 0.010 * np.sin(y * 15.0 + t * 4.5) * pin
        dy = 0.055 * pin + ripple
        dz = 0.022 * pin * t
    flow_co = rest + np.column_stack((dx, dy, dz))
    flow_key.data.foreach_set("co", flow_co.astype(np.float32).ravel())

    sway_key = obj.shape_key_add(name="Sway", from_mix=False)
    sway_key.slider_min = -1.5
    sway_key.slider_max = 1.5
    amp = 0.130 if group_name == "Veil" else 0.054
    sx = amp * pin * (0.72 + 0.28 * np.cos(t * 4.8))
    sy = 0.030 * pin * np.sin(x * 12.0 + t * 5.5)
    sz = 0.018 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway_key.data.foreach_set("co", sway_co.astype(np.float32).ravel())


# =============================================================================
# 6. SLENDER ORGANIC ARMS, SHOULDER BUDS, SWEPT FOREARM FINS & ARTICULATED HANDS
# =============================================================================

def _build_arm(s, k, side):
    x = side * 0.232
    s.group(f"Upper{k}", (x, 0.0, 1.358))

    # Seamless rounded deltoid shoulder cap nested cleanly beneath the Chest shawl-collar!
    s.orb((side * 0.212, 0.001, 1.352), (0.072, 0.068, 0.068), SKIN, 26, 14)

    # Layered organic scalloped gossamer/fin shoulder-cap sleeve (rotates with Upper0/1
    # so the shoulder joint looks couture-seamless even when arms raise in Bump/Reply!)
    cap_rows = []
    for ti, t in enumerate(np.linspace(0.0, 1.0, 11)):
        # t=0 lower scalloped deltoid hem (z~1.28), t=1 smooth inner shoulder crown (z~1.402)
        row = []
        for j in range(32):
            a = tau * j / 32
            ca, sa = cos(a), sin(a)
            outward = max(0.0, side * ca)
            r = (0.074 - 0.006 * t) * (1.0 - 0.72 * max(0.0, (t - 0.45) / 0.55) ** 1.8)
            scallop = 0.009 * cos(a * 4.0) * (1.0 - t)
            drop = (0.044 * outward + 0.012) * (1.0 - t)
            z = 1.318 + 0.088 * t - drop + scallop
            row.append((side * 0.222 + r * ca, 1.04 * r * sa, z))
        cap_rows.append(row)
    s.rings(cap_rows, VEIL_SILK, True, True)
    s.line(cap_rows[0] + cap_rows[0][:1], 0.0032, TRIM_SILK, n=7)

    # Sculpted slender organic upper arm with smooth rounded elbow condyle overlap (zero flat cut!)
    u_rows = []
    u_prof = (
        (1.032, 0.028, 0.030,  0.002),
        (1.046, 0.041, 0.043,  0.002),
        (1.076, 0.046, 0.048,  0.002),
        (1.145, 0.050, 0.054, -0.002),
        (1.225, 0.055, 0.059, -0.002),
        (1.295, 0.061, 0.062,  0.000),
        (1.348, 0.063, 0.062,  0.001),
        (1.388, 0.046, 0.048,  0.002),
    )
    for z, rx, ry, y0 in u_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            muscle = 1.0 + 0.055 * max(0.0, -sa) * exp(-((z - 1.20) / 0.08) ** 2)
            row.append((x + rx * ca * muscle, y0 + ry * sa * muscle, z))
        u_rows.append(row)
    s.rings(u_rows, SKIN, True, True)

    # Sleek curved organic shoulder phosphor buds emerging delicately from the outer deltoid cap
    for bx, by, bz, tx, ty, tz in (
        (0.044,  0.002, 1.372, 0.066,  0.014, 1.398),
        (0.058, -0.006, 1.340, 0.082,  0.008, 1.364),
        (0.056,  0.012, 1.306, 0.078,  0.028, 1.326),
    ):
        _organic_bud(s, (x + side * bx, by, bz), (x + side * tx, ty, tz), 0.0062, 0.0040)

    # Small delicate curved organic gill-fin along outer-rear tricep
    _organic_fin(
        s,
        [(x + side * 0.042, 0.022, 1.265),
         (x + side * 0.068, 0.042, 1.215),
         (x + side * 0.080, 0.054, 1.162)],
        base_r=0.0062, tip_r=0.0030, web_span=0.017, web_dir=(-side * 0.4, -0.6, 0.65),
        tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.0, steps=14,
    )

    # -------------------------------------------------------------------------
    # FOREARM + SIGNATURE SWEPT ORGANIC FOREARM FINS (11.jpg!)
    # -------------------------------------------------------------------------
    s.group(f"Fore{k}", (x, 0.0, 1.06))
    s.orb((x, 0.002, 1.06), (0.047, 0.049, 0.050), SKIN, 22, 12)
    s.form([
        (0.790, 0.031, 0.028,  0.000),
        (0.835, 0.035, 0.033, -0.001),
        (0.900, 0.043, 0.042, -0.002),
        (0.975, 0.048, 0.049,  0.000),
        (1.038, 0.047, 0.048,  0.002),
        (1.066, 0.045, 0.047,  0.002),
        (1.084, 0.034, 0.036,  0.002),
    ], SKIN, 28, x=x)

    # 3 layered curved translucent ribbed forearm fins sweeping outward & upward (11.jpg!)
    for idx, (z0, z1, reach, span, br) in enumerate((
        (0.960, 1.065, 0.086, 0.026, 0.0078),
        (0.895, 0.992, 0.080, 0.024, 0.0070),
        (0.838, 0.916, 0.064, 0.018, 0.0058),
    )):
        _organic_fin(
            s,
            [(x + side * 0.038, 0.008 + 0.006 * idx, z0),
             (x + side * (0.042 + reach * 0.62), 0.022 + 0.007 * idx, z0 + (z1 - z0) * 0.56),
             (x + side * (0.036 + reach), 0.034 + 0.008 * idx, z1)],
            base_r=br, tip_r=0.0032, web_span=span, web_dir=(-side * 0.3, -0.35, -0.88),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.0, steps=16,
        )

    # Subtle luminous forearm vein accent
    s.line([
        (x + side * 0.036, -0.024, 1.015),
        (x + side * 0.034, -0.028, 0.915),
        (x + side * 0.022, -0.022, 0.818),
    ], 0.0020, SKIN_GLOW, 0.0012, n=5)

    # -------------------------------------------------------------------------
    # SLENDER ORGANIC HANDS (Palm0/1 + Digits0/1)
    # -------------------------------------------------------------------------
    s.group(f"Palm{k}", (x, 0.0, 0.798))
    s.orb((x, 0.0, 0.798), (0.031, 0.027, 0.030), SKIN, 18, 10)
    # Graceful slender palm tapering softly to knuckles
    s.form([
        (0.714, 0.036, 0.015, -0.003),
        (0.728, 0.043, 0.019, -0.003),
        (0.752, 0.040, 0.022, -0.002),
        (0.778, 0.034, 0.023,  0.000),
        (0.802, 0.030, 0.024,  0.000),
    ], SKIN, 24, x=x)
    # Soft inner thumb pad & slender articulated thumb
    s.orb((x - side * 0.021, -0.014, 0.760), (0.016, 0.013, 0.025), SKIN, 14, 8, side * 0.25)
    thumb_pts = [
        (x - side * 0.022, -0.008, 0.772),
        (x - side * 0.044, -0.020, 0.752),
        (x - side * 0.056, -0.038, 0.728),
        (x - side * 0.051, -0.050, 0.712),
    ]
    s.line(thumb_pts, 0.0115, SKIN, 0.0068, n=10)
    s.orb(thumb_pts[-1], (0.0068, 0.0055, 0.0075), SKIN_GLOW, 10, 6)
    # Subtle translucent webbing between thumb and palm
    s.orb((x - side * 0.034, -0.014, 0.744), (0.012, 0.005, 0.016), FIN_MEMBRANE, 10, 6, side * 0.35)

    # Articulated slender organic fingers on Digits0/1
    s.group(f"Digits{k}", (x, 0.0, 0.722))
    finger_specs = (
        (-1.45, 0.076, 0.019, 0.0088),  # index
        (-0.48, 0.086, 0.024, 0.0092),  # middle
        ( 0.48, 0.080, 0.028, 0.0086),  # ring
        ( 1.40, 0.064, 0.028, 0.0074),  # little
    )
    for slot, length, curl, rad in finger_specs:
        dx = side * slot * 0.0205
        f_pts = [
            (x + dx,        -0.002,          0.729),
            (x + dx * 1.07, -0.006,          0.724 - 0.42 * length),
            (x + dx * 1.10, -0.45 * curl,    0.724 - 0.76 * length),
            (x + dx * 1.05, -curl,           0.724 - 0.96 * length),
        ]
        s.line(f_pts, rad, SKIN, rad * 0.62, n=10)
        s.orb(f_pts[-1], (rad * 0.65, rad * 0.55, rad * 0.75), SKIN_GLOW, 10, 6)
    # Delicate subtle translucent webbing at finger bases
    for j in range(3):
        dx_m = side * ((j - 1.0) * 0.0205)
        s.orb((x + dx_m, -0.004, 0.713), (0.0095, 0.0035, 0.011), FIN_MEMBRANE, 8, 5)


# =============================================================================
# 7. SLENDER ORGANIC LEGS, SWEPT CALF FINS & GRACEFUL CONTOURED FEET
# =============================================================================

def _build_leg(s, k, side):
    x = side * 0.095
    s.group(f"Thigh{k}", (x, 0.0, 0.913))
    # Smooth hip joint ball hidden inside waist sash
    s.orb((x, 0.002, 0.915), (0.076, 0.080, 0.078), SKIN, 22, 12)

    # Sculpted slender athletic organic thigh with smooth hemispherical knee condyle
    # (smoothly tucks inside Shin's upper knee contour -> ZERO horizontal joint cut!)
    t_prof = (
        (0.440, 0.032, 0.034,  0.002),
        (0.456, 0.049, 0.052,  0.001),
        (0.478, 0.058, 0.062, -0.001),
        (0.512, 0.061, 0.066, -0.003),
        (0.575, 0.067, 0.074, -0.004),
        (0.665, 0.075, 0.084, -0.002),
        (0.765, 0.082, 0.092,  0.002),
        (0.855, 0.085, 0.094,  0.004),
        (0.920, 0.080, 0.086,  0.003),
    )
    t_rows = []
    for z, rx, ry, y0 in t_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            quad = 1.0 + 0.05 * max(0.0, -sa) * exp(-((z - 0.68) / 0.14) ** 2)
            row.append((x + rx * ca * quad, y0 + ry * sa * quad, z))
        t_rows.append(row)
    s.rings(t_rows, SKIN, True, True)

    # -------------------------------------------------------------------------
    # SHIN, CONTINUOUS SCULPTED KNEE CONTOUR & SWEPT ORGANIC CALF FINS
    # -------------------------------------------------------------------------
    s.group(f"Shin{k}", (x, 0.0, 0.485))
    # Smoothly blended knee sphere & continuous upper shin profile overlapping into lower Thigh
    s.orb((x, -0.001, 0.486), (0.059, 0.063, 0.064), SKIN, 24, 14)

    # Continuous sculpted shin -> knee -> lower-quad overlap (integrated patella relief, zero cut!)
    sh_prof = (
        (0.060, 0.038, 0.044,  0.004),
        (0.115, 0.041, 0.047,  0.005),
        (0.195, 0.049, 0.058,  0.011),
        (0.290, 0.060, 0.072,  0.016),  # sculpted gastrocnemius calf belly
        (0.365, 0.062, 0.072,  0.012),
        (0.435, 0.057, 0.061,  0.004),
        (0.478, 0.058, 0.062, -0.001),
        (0.506, 0.056, 0.060, -0.002),
        (0.526, 0.044, 0.047, -0.001),
        (0.538, 0.026, 0.028,  0.000),
    )
    sh_rows = []
    for z, rx, ry, y0 in sh_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            # Integrated smooth anatomical patella & anterior tibial tendon contour
            patella = 0.007 * exp(-((z - 0.488) / 0.028) ** 2) * (front ** 2.0)
            row.append((x + rx * ca, y0 + ry * sa - patella, z))
        sh_rows.append(row)
    s.rings(sh_rows, SKIN, True, True)

    # Delicate translucent organic knee-fin wrap hugging the outer knee curve seamlessly
    _organic_fin(
        s,
        [(x + side * 0.054, -0.010, 0.432),
         (x + side * 0.064,  0.004, 0.485),
         (x + side * 0.056,  0.014, 0.536)],
        base_r=0.0052, tip_r=0.0028, web_span=0.015, web_dir=(side * 0.55, 0.78, 0.25),
        tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=False, scallops=2.0, steps=14, bulb_tip=False,
    )

    # 2 sleek curved organic translucent fins sweeping along outer-rear calf
    for idx, (z0, z1, reach, span, br) in enumerate((
        (0.270, 0.390, 0.074, 0.025, 0.0076),
        (0.185, 0.285, 0.058, 0.020, 0.0062),
    )):
        _organic_fin(
            s,
            [(x + side * 0.044, 0.028 + 0.006 * idx, z0),
             (x + side * (0.052 + reach * 0.65), 0.056 + 0.008 * idx, z0 + (z1 - z0) * 0.56),
             (x + side * (0.044 + reach), 0.078 + 0.010 * idx, z1)],
            base_r=br, tip_r=0.0032, web_span=span, web_dir=(-side * 0.25, -0.45, -0.85),
            tile=FIN_MEMBRANE, rib_tile=SKIN_GLOW, glow_tip=True, scallops=2.0, steps=16,
        )

    # -------------------------------------------------------------------------
    # GRACEFUL CONTOURED ORGANIC FEET (11.jpg sleek aquatic-humanoid foot!)
    # -------------------------------------------------------------------------
    s.group(f"Foot{k}", (x, 0.0, 0.078))
    # Smooth ankle joint & subtle malleoli
    s.orb((x, 0.002, 0.088), (0.041, 0.045, 0.045), SKIN, 20, 12)
    for m_side in (-1, 1):
        s.orb((x + m_side * 0.036, 0.004, 0.074), (0.010, 0.012, 0.013), SKIN_GLOW, 10, 6)

    # Contoured sculpted foot arch & dorsum (sole resting cleanly at z = 0.008)
    def foot_ring(z, w, d, y_off):
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            # Slender heel, gentle arched waist, softly broadened forefoot
            taper = 1.0 - 0.14 * max(0.0, sa) + 0.12 * max(0.0, -sa)
            arch_lift = 0.008 * exp(-((sa - 0.1) / 0.45) ** 2) * max(0.0, -side * ca)
            row.append((x + w * ca * taper, y_off + d * sa, z + arch_lift))
        return row

    sole = [
        foot_ring(0.006, 0.044, 0.098, -0.048),
        foot_ring(0.016, 0.050, 0.104, -0.050),
        foot_ring(0.028, 0.051, 0.104, -0.048),
    ]
    upper = [
        sole[-1],
        foot_ring(0.044, 0.049, 0.096, -0.042),
        foot_ring(0.064, 0.044, 0.074, -0.024),
        foot_ring(0.088, 0.040, 0.052, -0.004),
        foot_ring(0.112, 0.038, 0.044,  0.003),
    ]
    s.rings(sole, SKIN_SHADOW, True, True)
    s.rings(upper, SKIN, True, True)

    # 5 graceful slender contoured organic toes with subtle translucent webbing (11.jpg!)
    toe_specs = (
        (-0.028, -0.172, 0.0145, 0.0105),  # big toe (medial)
        (-0.011, -0.175, 0.0110, 0.0085),
        ( 0.005, -0.168, 0.0100, 0.0078),
        ( 0.019, -0.158, 0.0092, 0.0072),
        ( 0.032, -0.145, 0.0082, 0.0065),  # little toe (lateral)
    )
    for tx_off, ty_tip, r0, r1 in toe_specs:
        tx = x + side * tx_off
        t_pts = [
            (tx, -0.112, 0.024),
            (tx + side * 0.002, (ty_tip - 0.112) * 0.5, 0.020),
            (tx + side * 0.003, ty_tip, 0.016),
        ]
        s.line(t_pts, r0, SKIN, r1, n=9)
        s.orb(t_pts[-1], (r1 * 1.05, r1 * 1.15, r1 * 0.90), SKIN_GLOW, 10, 6)
    # Subtle aquatic inter-toe webbing near base
    s.orb((x, -0.134, 0.019), (0.038, 0.018, 0.007), FIN_MEMBRANE, 14, 6)


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================

def build(s):
    _build_torso(s)
    _build_veil(s)
    _build_head(s)
    for k, side in enumerate((-1, 1)):
        _build_flap(s, k, side)
        _build_leg(s, k, side)
        _build_arm(s, k, side)
