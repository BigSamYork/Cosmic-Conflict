"""15 · Astraea, The Starlight Vessel.

"Astraea carries a travelling observatory in the folds of a luminous mantle."

100% original celestial/spectral scratch rebuild (zero shared geometry with #11 Lyra):
- Deep nebula-indigo / periwinkle luminous starlight energy anatomy with glowing
  constellation veins, embedded starfields, seamless trapezius/shoulder/condyle
  transitions, and barefoot sculpted spectral feet & articulated slender hands.
- Serene, elongated aristocratic celestial face with glowing starlight almond Gaze,
  expressive Lips, swept wispy starlight temple/crown plumes, delicate gold celestial
  brow-diadem, and floating rear star-observatory astrolabe halo arc.
- Sculpted mirror-burnished antique champagne-gold celestial filigree breastplate with
  open sternum diamond revealing a radiant 4-pointed emissive starlight core, high gold
  collar flanges launching twin curving starlight energy horns, tiered curved leaf
  pauldrons, V-shaped filigree pelvic cincture, and pointed gold thigh tassets.
- Sweeping translucent starlight energy ribbons trailing from both forearms and calves.
- Grand multi-layered double-sided flowing observatory Cape (pivot (0, 0.13, 1.38))
  with deep celestial pleats, gold astronomical-chart embroidery, starry inner lining,
  translucent gossamer under-veil, split Flap0/Flap1 celestial thigh drapes (pivots
  (±0.095, 0, 0.913)), and floating rear Sash starlight ribbons — all with custom
  Flow/Sway shape keys engineered for ZERO knee/thigh clipping across all animations.

Sculpt space: front is -Y, back is +Y, up is +Z.
"""
from math import cos, exp, pi, sin, sqrt, tau
from mathutils import Vector
import numpy as np

# Tile indices matching paint_v15.py (2048x1536 PBR atlas)
MANTLE_OUTER = 0     # Deep starry midnight-indigo silk with gold astronomical-chart embroidery
GOLD_FILIGREE = 1    # Mirror-burnished antique champagne gold with chased celestial scrollwork
GOLD_TRIM = 2        # Burnished celestial gold braided cord & filigree border
STAR_SKIN = 3        # Luminous nebula-indigo / periwinkle translucent starlight energy skin
STARLIGHT = 4        # Emissive icy-white / pale-periwinkle starlight core (material slot 1!)
GOSSAMER_DRAPE = 5   # Translucent spectral icy-periwinkle starlight gossamer cloth
GOLD_DEEP = 6        # Antiqued dark celestial bronze-gold recesses & filigree under-plates
ENERGY_TRAIL = 7     # Luminous translucent striated starlight energy ribbons & wisps
SKIN_AURA = 8        # Bright pale-periwinkle starlight subsurface highlight tissue
EYE_HALO = 9         # Crystalline ice-periwinkle cornea halo framing Gaze
MANTLE_INNER = 10    # Travelling observatory star-chart inner lining (nebula + gold meridians + stars)
LIP_AURA = 11        # Soft luminous lavender-periwinkle spectral lips

PALETTE = "242858 d8b778 e8c98a 7480c8 d8e8ff"
FINISH = ["7c90cf", "8f6e3f", "9bb8f2", "a8bef2", "9ec0ff", "1c224e", "8a92d6"]
SURFACE_KINDS = {
    0: "cloth", 1: "brass", 2: "brass", 3: "biolum", 4: "signal",
    5: "cloth", 6: "brass", 7: "biolum", 8: "biolum", 9: "glass",
    10: "cloth", 11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
EYE_Z = 1.665        # Exact 1.483 + 0.182 to match voyager_registry.gd gaze.position.y
MOUTH_Z = 1.599      # Serene elongated aristocratic facial proportion


def _bezier(pts, t):
    """Evaluate a Bezier curve of arbitrary degree at t in [0, 1]."""
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _panel(s, rows, tile, flip=False):
    """Emit an open smooth sheet with consistent outward winding."""
    s.rings([row[::-1] for row in rows] if flip else rows, tile, True, False)


def _energy_ribbon(s, spine_pts, width_base, width_peak, thick_base, normal_hint,
                   tile=ENERGY_TRAIL, glow_core=True, twist=0.35, wave_amp=0.008,
                   steps=24, ring_n=10):
    """Sculpt a sleek, ethereal, smoothly tapered translucent starlight energy ribbon / wisp.
    Completely distinct from Lyra's fleshy scalloped aquatic fins: slender, blade-thin,
    twisting like drifting aurora smoke with an emissive starlight filament spine."""
    nhint = Vector(normal_hint).normalized()
    pts = [_bezier(spine_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    core_pts = []

    for j, p in enumerate(pts):
        t = j / (steps - 1)
        p0 = pts[max(0, j - 1)]
        p1 = pts[min(steps - 1, j + 1)]
        tang = (p1 - p0).normalized()

        side_v = nhint - tang * nhint.dot(tang)
        if side_v.length < 1e-5:
            side_v = tang.orthogonal()
        side_v = side_v.normalized()
        norm_v = tang.cross(side_v).normalized()

        # Gentle ethereal twist along the ribbon length
        ang = twist * t + 0.18 * sin(pi * 2.0 * t)
        ca_t, sa_t = cos(ang), sin(ang)
        b_dir = side_v * ca_t + norm_v * sa_t
        n_dir = -side_v * sa_t + norm_v * ca_t

        # Graceful ribbon width: expands softly from root, peaks mid-trail, tapers to wispy needle
        env = sin(pi * (t ** 0.72)) ** 0.75
        w = (width_base * (1.0 - t) ** 1.2 + width_peak * env) * (1.0 - 0.85 * (t ** 2.4))
        w = max(w, 0.0008)
        th = max(thick_base * ((1.0 - t) ** 0.85) * (0.45 + 0.55 * env), 0.0006)

        # Ethereal lateral S-ripple along trail
        p_wave = p + n_dir * (wave_amp * sin(pi * 2.2 * t) * (t ** 0.9))

        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            # Lenticular blade-thin aurora cross-section (crisp luminous edges!)
            u_off = w * ca
            v_off = th * (sa * (0.35 + 0.65 * (1.0 - ca * ca)))
            cup = 0.22 * w * (ca * ca) * sin(pi * t)
            ring.append(p_wave + b_dir * u_off + n_dir * (v_off + cup))
        rows.append(ring)
        core_pts.append(p_wave)

    tip_pt = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.006
    rows.append([tip_pt for _ in range(ring_n)])
    s.rings(rows, tile, True, True)

    if glow_core:
        # Radiant emissive starlight core running down the center of the energy trail
        r0 = max(thick_base * 0.58, 0.0014)
        s.line(core_pts, r0, STARLIGHT, 0.0005, n=6)


def _star_diamond(s, center, rx, ry, rz, tile=STARLIGHT):
    """Sculpt a crisp 4-pointed celestial starlight diamond (matches Astraea's sternum & halo stars)."""
    cx, cy, cz = center
    # Central luminous core
    s.orb(center, (rx * 0.42, ry, rz * 0.42), tile, 12, 8)
    # 4 crisp tapered star rays (+Z, -Z, +X, -X)
    for dx, dz, r_base in (
        (0.0,  rz, rx * 0.28),
        (0.0, -rz, rx * 0.28),
        ( rx, 0.0, rz * 0.22),
        (-rx, 0.0, rz * 0.22),
    ):
        s.bar(
            (cx, cy, cz),
            (cx + dx, cy - ry * 0.25, cz + dz),
            r_base, tile, 0.0008, n=6, hard=False,
        )


def _gold_plate_sheet(s, outer_rows, inner_rows, tile_out=GOLD_FILIGREE, tile_in=GOLD_DEEP,
                      trim_tile=GOLD_TRIM, trim_r=0.0028, flip_out=False):
    """Emit a double-sided sculpted gold armor/filigree plate with chased rim trim."""
    _panel(s, outer_rows, tile_out, flip=flip_out)
    _panel(s, inner_rows, tile_in, flip=not flip_out)
    if trim_tile is not None and trim_r > 0:
        s.line(outer_rows[0], trim_r, trim_tile, n=6)
        s.line(outer_rows[-1], trim_r, trim_tile, n=6)
        s.line([r[0] for r in outer_rows], trim_r * 0.9, trim_tile, n=6)
        s.line([r[-1] for r in outer_rows], trim_r * 0.9, trim_tile, n=6)


# =============================================================================
# 1. SERENE CELESTIAL HEAD, RADIANT STARLIGHT EYES, WISPS & OBSERVATORY HALO
# =============================================================================

# Distinct aristocratic elongated oval-diamond cranium (matching SourceCrops/15.jpg)
# (dh_from_eye_mm, half_w_mm, front_depth_mm, side_y_mm, back_depth_mm)
_SKULL = (
    (-118, 10, 72, 22, 32),
    (-112, 26, 86, 17, 14),
    (-98,  41, 95, 12, -16),
    (-80,  53, 101, 7, -46),
    (-60,  64, 105, 4, -70),
    (-38,  75, 109, 2, -87),
    (-16,  84, 112, 1, -98),
    (6,    88, 112, 1, -104),
    (32,   90, 111, 2, -106),
    (60,   88, 108, 3, -104),
    (86,   81, 101, 5, -98),
    (108,  69, 89,  7, -87),
    (124,  50, 68,  9, -68),
    (134,  28, 40,  10, -44),
    (140,  9,  14,  10, -18),
)


def _skull_section(h_mm):
    for a, b in zip(_SKULL, _SKULL[1:]):
        if h_mm <= b[0]:
            t = (h_mm - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _SKULL[-1][1:]


def _face_depth(x_mm, h_mm):
    """Smooth parametric celestial craniofacial relief in mm (positive = forward toward -Y)."""
    w, front, side, _ = _skull_section(h_mm)
    ax = abs(x_mm)
    span = sqrt(max(0.0, 1.0 - min(1.0, (ax / max(w, 1e-3)) ** 2.5)))

    def pair(cx, ch, rx, rh):
        return exp(-((ax - cx) / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    def mid(ch, rx, rh):
        return exp(-(ax / rx) ** 2 - ((h_mm - ch) / rh) ** 2)

    # Noble, serenely arched celestial brow & crisp almond orbital socket
    brow_h = 20.5 + 0.14 * min(ax, 42.0) - 0.12 * max(0.0, ax - 42.0)
    orbit = (
        9.0 * pair(32.5, brow_h, 26.0, 7.8)
        + 4.2 * pair(7.5, 17.5, 9.5, 11.5)
        - 11.0 * pair(34.5, 0.0, 19.5, 9.8)
        + 5.2 * pair(58.0, 5.0, 14.0, 19.0)
    )
    # Smooth regal forehead & subtle central star-crest ridge (NO aquatic wave ribs!)
    forehead = (
        2.2 * mid(52.0, 14.0, 36.0)
        + 1.6 * pair(34.0, 62.0, 20.0, 26.0)
    )
    # Refined sculpted classical-celestial nose bridge & noble tip
    nose = (
        12.5 * mid(-13.0, 9.5, 29.0)
        + 11.0 * mid(-33.5, 11.2, 8.4)
        + 6.2 * pair(10.8, -36.5, 5.8, 4.8)
        - 1.8 * pair(7.0, -40.5, 3.0, 1.9)
    )
    # High sculpted celestial cheekbones & tapered aristocratic jaw
    cheeks = (
        13.2 * pair(44.0, -17.0, 22.0, 16.0)
        - 5.2 * pair(50.0, -56.0, 15.0, 21.0)
    )
    # Tranquil sculpted mouth mound & refined oval chin (soft mentolabial curve, zero dark notch)
    mouth_zone = (
        7.8 * mid(-65.0, 26.0, 17.5)
        + 2.2 * pair(4.2, -49.0, 2.8, 6.2)
        - 2.4 * mid(-66.0, 20.0, 4.2)
        - 1.4 * mid(-83.0, 18.0, 6.2)
        + 9.2 * mid(-100.0, 18.0, 14.0)
    )
    return side + span * (front - side + orbit + forehead + nose + cheeks + mouth_zone)


def _face_pt(x_mm, h_mm, lift_mm=0.0):
    return (x_mm * 0.001, -(_face_depth(x_mm, h_mm) + lift_mm) * 0.001, EYE_Z + h_mm * 0.001)


def _almond_eye_mesh(s, side, ex_mm, y_base, z_base, w_mm, h_mm, lift_mm, tile):
    """Build a crisp, serene almond celestial eye surface."""
    ex = side * ex_mm * 0.001
    rows = []
    for frac in (1.0, 0.78, 0.52, 0.26, 0.02):
        row = []
        for k in range(28):
            a = tau * k / 28
            ca, sa = cos(a), sin(a)
            u = w_mm * frac * ca
            almond = max(0.0, 1.0 - 0.90 * (ca * ca)) ** 0.55
            tilt = 2.0 * (u / max(w_mm, 1e-3))
            v = h_mm * frac * sa * (0.42 + 0.58 * almond) + tilt
            dome = (1.0 - frac * frac) * 5.0 - 3.6 * ((u / max(w_mm, 1e-3)) ** 2)
            row.append((ex + side * u * 0.001, y_base - (lift_mm + dome) * 0.001, z_base + v * 0.001))
        rows.append(row)
    s.rings(rows, tile, True, True)


def _build_head(s):
    s.group("Head", HEAD_PIVOT)

    # Seamless graceful celestial neck sleeve matching torso trapezius sweep
    s.form([
        (1.466, 0.064, 0.061,  0.008),
        (1.504, 0.059, 0.057,  0.005),
        (1.540, 0.056, 0.056, -0.003),
        (1.568, 0.058, 0.062, -0.011),
        (1.600, 0.060, 0.064, -0.008),
    ], STAR_SKIN, 32)

    # High-res sculpted celestial craniofacial mesh
    heights = (
        [-118, -114, -110, -104, -98]
        + list(range(-92, 96, 3))
        + [100, 106, 112, 118, 124, 130, 135, 140]
    )
    rows = []
    for h_mm in heights:
        w, _, side, back = _skull_section(h_mm)
        row = []
        for j in range(-38, 39):
            t = j / 38.0
            x_mm = w * t * (1.04 - 0.04 * t * t)
            row.append(_face_pt(x_mm, h_mm))
        for j in range(1, 24):
            a = pi * j / 24.0
            x_mm = w * cos(a)
            depth_mm = side + (back - side) * sin(a)
            if h_mm > 22:
                depth_mm -= 4.5 * sin(a) * exp(-((h_mm - 74.0) / 50.0) ** 2)
            row.append((x_mm * 0.001, -depth_mm * 0.001, EYE_Z + h_mm * 0.001))
        rows.append(row)
    s.rings(rows, STAR_SKIN, True, True)

    # Sculpted responsive celestial eyelids & swept-back spectral ear-ridges (matching 15.jpg!)
    for side in (-1, 1):
        ex = side * 34.5
        for upper in (True, False):
            lid_rows = [[] for _ in range(4)]
            for k in range(21):
                t = k / 10.0 - 1.0
                tilt = 2.0 * t + 0.7 * max(0.0, t) ** 2
                arch = (7.8 if upper else -6.2) * max(0.0, 1.0 - 0.98 * t * t) ** 0.72
                x_mm = ex + side * 18.8 * t
                h_edge = tilt + arch
                for ri, (dh, lift) in enumerate(
                    ((0.0, 2.2), (1.8, 3.6), (4.4, 2.4), (7.8, 0.1)) if upper
                    else ((0.0, 1.9), (-1.5, 3.0), (-3.8, 1.7), (-6.4, 0.0))
                ):
                    lid_rows[ri].append(_face_pt(x_mm, h_edge + dh, lift))
            _panel(s, lid_rows, SKIN_AURA if upper else STAR_SKIN, flip=(side < 0) ^ upper)

        # Delicate swept-back spectral temple/ear ridge blending into the wispy temple plume
        ear_pts = [
            (side * 0.083, -0.002, EYE_Z - 0.022),
            (side * 0.092,  0.012, EYE_Z - 0.004),
            (side * 0.098,  0.032, EYE_Z + 0.020),
            (side * 0.095,  0.048, EYE_Z + 0.042),
        ]
        s.line(ear_pts, 0.0095, STAR_SKIN, 0.0025, n=8)

        # Ultra-delicate flush celestial starlight energy veins tracing brow, temples & neck (15.jpg!)
        brow_vein = [_face_pt(side * (8.0 + 48.0 * t), 26.0 + 24.0 * (t ** 1.15) + 6.0 * sin(pi * t), 0.55)
                     for t in np.linspace(0.0, 1.0, 14)]
        s.line(brow_vein, 0.0009, SKIN_AURA, 0.0005, n=5)
        cheek_vein = [_face_pt(side * (54.0 - 20.0 * t), -14.0 - 38.0 * t + 5.0 * sin(pi * t), 0.45)
                      for t in np.linspace(0.0, 1.0, 12)]
        s.line(cheek_vein, 0.0008, SKIN_AURA, 0.0004, n=5)
        # Subtle neck starlight energy line
        s.line([
            (side * 0.024, -0.055, 1.540),
            (side * 0.034, -0.047, 1.505),
            (side * 0.040, -0.041, 1.468),
        ], 0.0011, SKIN_AURA, 0.0007, n=5)

    # Subtle recessed inner mouth pocket behind Lips
    s.orb(_face_pt(0.0, -66.0, -1.8), (0.020, 0.005, 0.0042), STAR_SKIN, 14, 6)

    # -------------------------------------------------------------------------
    # ETHEREAL SWEPT STARLIGHT TEMPLE & CROWN WISPS (EXACT 15.jpg silhouette!)
    # Ultra-slender, sinuous, backward-drifting aurora smoke trails — zero rigid feathers!
    # -------------------------------------------------------------------------
    for side in (-1, 1):
        # 1. Signature sweeping temple aurora trail curling gracefully outward & backward
        _energy_ribbon(
            s,
            [(side * 0.082,  0.008, EYE_Z + 0.012),
             (side * 0.114,  0.048, EYE_Z + 0.042),
             (side * 0.136,  0.105, EYE_Z + 0.084),
             (side * 0.118,  0.168, EYE_Z + 0.136)],
            width_base=0.0045, width_peak=0.011, thick_base=0.0026,
            normal_hint=(side * 0.25, 0.85, -0.45),
            tile=ENERGY_TRAIL, glow_core=True, twist=0.75, wave_amp=0.008, steps=22,
        )
        # 2. Delicate gossamer upper-temple smoke wisp sweeping smoothly behind skull
        _energy_ribbon(
            s,
            [(side * 0.056,  0.024, EYE_Z + 0.092),
             (side * 0.078,  0.076, EYE_Z + 0.128),
             (side * 0.090,  0.138, EYE_Z + 0.160),
             (side * 0.068,  0.192, EYE_Z + 0.192)],
            width_base=0.0030, width_peak=0.0080, thick_base=0.0020,
            normal_hint=(side * 0.35, 0.80, -0.48),
            tile=ENERGY_TRAIL, glow_core=True, twist=0.80, wave_amp=0.007, steps=18,
        )
        # 3. Subtle lower occipital starlight mist trail
        _energy_ribbon(
            s,
            [(side * 0.070,  0.044, EYE_Z - 0.012),
             (side * 0.094,  0.092, EYE_Z + 0.008),
             (side * 0.100,  0.145, EYE_Z + 0.032)],
            width_base=0.0030, width_peak=0.0075, thick_base=0.0018,
            normal_hint=(0.0, 0.65, -0.75),
            tile=ENERGY_TRAIL, glow_core=False, twist=0.50, wave_amp=0.005, steps=14,
        )

    # Central gossamer starlight plume sweeping smoothly backward off upper crown (not vertical spike!)
    _energy_ribbon(
        s,
        [(0.0,  0.026, EYE_Z + 0.124),
         (0.0,  0.088, EYE_Z + 0.156),
         (0.0,  0.152, EYE_Z + 0.184),
         (0.0,  0.208, EYE_Z + 0.206)],
        width_base=0.0030, width_peak=0.0082, thick_base=0.0020,
        normal_hint=(1.0, 0.0, 0.0),
        tile=ENERGY_TRAIL, glow_core=True, twist=0.35, wave_amp=0.006, steps=18,
    )

    # -------------------------------------------------------------------------
    # REGAL GOLD CELESTIAL DIADEM & FLOATING STAR-OBSERVATORY HALO ARC
    # Refined, delicate gold astronomical filigree framing Astraea's sleek skull!
    # -------------------------------------------------------------------------
    # Delicate gold brow-temple filigree diadem hugging the forehead cleanly
    diadem_pts = []
    for j in range(-18, 19):
        t = j / 18.0
        x_mm = 84.0 * t
        h_mm = 50.0 + 10.0 * (1.0 - t * t) - 18.0 * (t * t)
        diadem_pts.append(_face_pt(x_mm, h_mm, 2.2))
    s.line(diadem_pts, 0.0032, GOLD_TRIM, 0.0024, n=8)
    # Delicate central forehead starlight-gold diadem crest
    _star_diamond(s, _face_pt(0.0, 62.0, 4.2), 0.0085, 0.0035, 0.013, STARLIGHT)
    s.orb(_face_pt(0.0, 62.0, 2.4), (0.011, 0.0038, 0.015), GOLD_FILIGREE, 12, 8)

    # Floating rear Star-Observatory Astrolabe Halo Arc behind the upper crown
    # (Clean concentric burnished-gold celestial meridian arcs with gleaming starlight nodes)
    halo_y = 0.132
    halo_z = EYE_Z + 0.056
    # Outer slender burnished-gold celestial observatory arc (-128 deg to +128 deg around top)
    outer_arc = [
        (0.158 * sin(a), halo_y + 0.012 * cos(a), halo_z + 0.158 * cos(a))
        for a in np.linspace(-2.12, 2.12, 45)
    ]
    inner_arc = [
        (0.132 * sin(a), halo_y + 0.006 * cos(a), halo_z + 0.132 * cos(a))
        for a in np.linspace(-1.95, 1.95, 39)
    ]
    s.line(outer_arc, 0.0034, GOLD_TRIM, 0.0018, n=8)
    s.line(inner_arc, 0.0022, GOLD_FILIGREE, 0.0014, n=7)

    # 5 fine celestial meridian spokes & radiant emissive starlight observatory nodes
    for a_deg, ray_len, star_s in (
        (  0.0, 0.044, 1.25),
        (-42.0, 0.032, 0.95),
        ( 42.0, 0.032, 0.95),
        (-86.0, 0.026, 0.85),
        ( 86.0, 0.026, 0.85),
    ):
        a = a_deg * pi / 180.0
        sa, ca = sin(a), cos(a)
        p_in = (0.130 * sa, halo_y + 0.006 * ca, halo_z + 0.130 * ca)
        p_mid = (0.158 * sa, halo_y + 0.012 * ca, halo_z + 0.158 * ca)
        p_tip = ((0.158 + ray_len) * sa, halo_y + 0.016 * ca, halo_z + (0.158 + ray_len) * ca)
        s.bar(p_in, p_tip, 0.0028, GOLD_TRIM, 0.0008, n=6, hard=False)
        s.orb(p_mid, (0.0065 * star_s, 0.0045 * star_s, 0.0065 * star_s), STARLIGHT, 10, 6)
    # Crown apex 4-point star above the observatory halo
    _star_diamond(s, (0.0, halo_y + 0.012, halo_z + 0.158), 0.011, 0.0045, 0.016, STARLIGHT)

    # Delicate gold rear-temple anchor struts visually supporting the observatory arc
    for side in (-1, 1):
        s.line([
            (side * 0.080,  0.026, EYE_Z + 0.026),
            (side * 0.108,  0.078, EYE_Z + 0.032),
            (side * 0.134,  halo_y, halo_z - 0.024),
        ], 0.0024, GOLD_TRIM, 0.0018, n=6)

    # -------------------------------------------------------------------------
    # GAZE (Pivot MUST be at Z = 1.665 = 1.483 + 0.182 for voyager_registry.gd!)
    # Radiant pure starlight almond eyes (exact SourceCrops/15.jpg look!)
    # -------------------------------------------------------------------------
    s.group("Gaze", (0.0, -0.106, EYE_Z))
    for side in (-1, 1):
        # Crystalline ice-periwinkle outer almond halo
        _almond_eye_mesh(s, side, 34.5, -0.101, EYE_Z, 17.0, 7.2, 0.0, EYE_HALO)
        # Radiant emissive white-blue starlight eye core (tile 4!)
        _almond_eye_mesh(s, side, 34.5, -0.103, EYE_Z + 0.0005, 13.0, 5.6, 2.2, STARLIGHT)

    # -------------------------------------------------------------------------
    # LIPS (Pivot centered on mouth at MOUTH_Z = 1.599 for smooth speech scaling)
    # Serene sculpted celestial lips — zero dark cartoon seam!
    # -------------------------------------------------------------------------
    s.group("Lips", (0.0, -0.108, MOUTH_Z))
    up_rows = [[] for _ in range(5)]
    lo_rows = [[] for _ in range(5)]
    for k in range(25):
        t = k / 12.0 - 1.0
        x_mm = 25.0 * t
        env = max(0.0, 1.0 - 0.96 * t * t) ** 0.65
        cupid = 1.8 * exp(-((abs(t) - 0.24) / 0.18) ** 2) - 0.8 * exp(-(t / 0.13) ** 2)
        serene = 1.6 * t * t
        seam_h = -66.0 + serene
        for ri, (dh, lift) in enumerate((
            (0.1, 1.7), (1.7, 4.2), (3.6 + cupid, 4.4), (5.5 + cupid, 2.7), (7.2 + cupid, 0.2)
        )):
            up_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
        for ri, (dh, lift) in enumerate((
            (-0.1, 1.5), (-2.1, 4.5), (-4.5, 4.7), (-6.8, 2.6), (-8.6, 0.1)
        )):
            lo_rows[ri].append(_face_pt(x_mm, seam_h + dh * env, lift * env + 0.3))
    _panel(s, up_rows, LIP_AURA, flip=False)
    _panel(s, lo_rows, LIP_AURA, flip=True)
    s.line(up_rows[0][3:-3], 0.0006, STAR_SKIN, 0.0003, n=5)

    s.group("Head", HEAD_PIVOT)


# =============================================================================
# 2. SLEEK CELESTIAL TORSO, GOLD FILIGREE BREASTPLATE, ENERGY HORNS & CINCTURE
# =============================================================================

# Athletic-ethereal celestial torso profile with smooth trapezius sweep into neck
_TORSO_PROF = (
    (0.798, 0.088, 0.083,  0.006),
    (0.855, 0.138, 0.104,  0.004),
    (0.913, 0.160, 0.114,  0.002),  # hip crest
    (0.975, 0.148, 0.108,  0.000),
    (1.048, 0.125, 0.098,  0.002),  # athletic slender waist
    (1.120, 0.134, 0.106,  0.000),  # lower ribcage
    (1.195, 0.158, 0.120, -0.004),  # mid ribcage
    (1.275, 0.186, 0.126, -0.006),  # athletic sculpted upper chest
    (1.348, 0.216, 0.114, -0.002),  # seamless shoulder transition
    (1.388, 0.194, 0.100,  0.002),  # smooth clavicle/deltoid shelf
    (1.428, 0.132, 0.086,  0.006),  # seamless trapezius slope
    (1.464, 0.084, 0.072,  0.007),  # lower neck flare
    (1.504, 0.062, 0.060,  0.007),  # mid neck
    (1.548, 0.056, 0.055,  0.005),  # upper neck overlapping Head seamlessly
)


def _torso_sec(z):
    for a, b in zip(_TORSO_PROF, _TORSO_PROF[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return tuple(u + t * (v - u) for u, v in zip(a[1:], b[1:]))
    return _TORSO_PROF[-1][1:]


def _torso_surf(z, ang, ease=0.0):
    """Evaluate torso surface point at height z and azimuth ang (-pi/2 is front -Y, +pi/2 is back +Y)."""
    w, d, y0 = _torso_sec(min(max(z, 0.798), 1.548))
    ca, sa = cos(ang), sin(ang)
    x = (w + ease) * ca
    y = y0 + (d + ease) * sa
    front = max(0.0, -sa)
    back = max(0.0, sa)
    ax = abs(x)

    scm_x = 0.013 + 0.036 * max(0.0, min(1.0, (z - 1.392) / 0.135))
    clav_z = 1.378 + 0.014 * min(1.0, ax / 0.14)
    chest_c = (
        0.020 * exp(-((ax - 0.070) / 0.054) ** 2 - ((z - 1.268) / 0.054) ** 2)
        + 0.010 * exp(-((ax - 0.088) / 0.066) ** 2 - ((z - clav_z) / 0.013) ** 2)
        - 0.007 * exp(-(ax / 0.022) ** 2 - ((z - 1.386) / 0.018) ** 2)
        - 0.009 * exp(-(ax / 0.024) ** 2 - ((z - 1.260) / 0.066) ** 2)
        + 0.007 * exp(-((ax - 0.034) / 0.028) ** 2 - ((z - 1.115) / 0.072) ** 2)
        - 0.005 * exp(-(ax / 0.015) ** 2 - ((z - 1.075) / 0.095) ** 2)
        + 0.005 * exp(-((ax - 0.098) / 0.032) ** 2 - ((z - 1.168) / 0.045) ** 2)
        + 0.005 * exp(-((ax - scm_x) / 0.011) ** 2 - ((z - 1.458) / 0.058) ** 2)
    ) * front
    back_c = (
        0.010 * exp(-((ax - 0.074) / 0.048) ** 2 - ((z - 1.305) / 0.062) ** 2)
        - 0.010 * exp(-(ax / 0.022) ** 2 - ((z - 1.180) / 0.190) ** 2)
        + 0.010 * exp(-((ax - 0.064) / 0.052) ** 2 - ((z - 0.905) / 0.065) ** 2)
    ) * back
    return (x, y - chest_c + back_c, z)


def _build_torso(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Continuous high-res sculpted luminous starlight torso
    zs = np.linspace(0.798, 1.548, 56)
    n_ang = 56
    rows = [[_torso_surf(z, tau * j / n_ang, 0.0) for j in range(n_ang)] for z in zs]
    s.rings(rows, STAR_SKIN, True, True)

    # Subtle glowing celestial energy filaments flowing across the bare midriff/flanks (15.jpg!)
    for side in (-1, 1):
        flank_vein = [
            _torso_surf(1.160 - 0.180 * t, -pi * 0.5 + side * (0.28 + 0.55 * sin(pi * t)), 0.0018)
            for t in np.linspace(0.0, 1.0, 16)
        ]
        s.line(flank_vein, 0.0022, SKIN_AURA, 0.0014, n=5)

    # -------------------------------------------------------------------------
    # 2. SCULPTED BURNISHED-GOLD CELESTIAL BREASTPLATE & OPEN STERNUM STAR CORE
    # Directly recreates the sculpted gold harness in SourceCrops/15.jpg!
    # -------------------------------------------------------------------------
    # Radiant 4-pointed starlight sternum core nestled inside the open breastplate diamond!
    stern_c = _torso_surf(1.268, -pi * 0.5, 0.006)
    s.orb((0.0, stern_c[1] + 0.004, 1.268), (0.032, 0.011, 0.056), SKIN_AURA, 18, 12)
    _star_diamond(s, (0.0, stern_c[1] - 0.006, 1.268), 0.026, 0.007, 0.048, STARLIGHT)

    # Symmetrical sculpted burnished-gold chest harness wings framing the open star window
    for side in (-1, 1):
        wing_out, wing_in = [], []
        # u in [0, 1]: 0 = inner sternum diamond border -> 1 = outer rib/back wrap
        # v in [0, 1]: 0 = curved scalloped lower rib hem -> 1 = upper collarbone/shoulder sweep
        for vi, v in enumerate(np.linspace(0.0, 1.0, 14)):
            row_o, row_i = [], []
            for ui, u in enumerate(np.linspace(0.0, 1.0, 22)):
                # Inner border curves cleanly around the open sternum diamond window!
                open_ang = 0.08 + 0.24 * sin(pi * v) ** 1.2
                # Sweep from front sternum edge around lateral ribcage to upper back clasp
                ang = -pi * 0.5 + side * (open_ang + (1.92 - open_ang) * (u ** 0.92))

                # Graceful curved breastplate silhouette (dips to a point below sternum & sweeps up to collar!)
                z_bot = (
                    1.178
                    + 0.044 * sin(pi * u * 0.85)
                    - 0.036 * exp(-((u - 0.28) / 0.20) ** 2)   # sculpted lower pectoral curve
                    + 0.048 * (u ** 1.6)                        # rises slightly toward rear clasp
                )
                z_top = (
                    1.326
                    + 0.068 * exp(-((u - 0.24) / 0.24) ** 2)   # rises gracefully up collarbone toward neck!
                    + 0.034 * exp(-((u - 0.62) / 0.25) ** 2)   # sweeps toward shoulder/pauldron saddle
                    - 0.024 * (u ** 2.0)
                )
                z = z_bot + (z_top - z_bot) * v

                # Raised sculpted baroque-celestial relief ribs along the gold plate
                rib = (
                    0.0045 * sin(v * pi * 3.0 + u * 2.5) * sin(v * pi)
                    + 0.0055 * exp(-((u - 0.06) / 0.08) ** 2)  # crisp raised sternum framing bevel
                )
                ease = 0.011 + 0.007 * sin(pi * v) + rib
                row_o.append(_torso_surf(z, ang, ease))
                row_i.append(_torso_surf(z, ang, max(0.003, ease - 0.006)))
            wing_out.append(row_o)
            wing_in.append(row_i)
        _gold_plate_sheet(s, wing_out, wing_in, GOLD_FILIGREE, GOLD_DEEP, GOLD_TRIM, 0.0034, flip_out=(side < 0))

        # Sculpted pointed lower rib filigree spur sweeping downward-inward under each pectoral (15.jpg!)
        spur_pts = [
            _torso_surf(1.198, -pi * 0.5 + side * 0.72, 0.013),
            _torso_surf(1.168, -pi * 0.5 + side * 0.50, 0.015),
            _torso_surf(1.148, -pi * 0.5 + side * 0.30, 0.013),
            _torso_surf(1.142, -pi * 0.5 + side * 0.16, 0.009),
        ]
        s.line(spur_pts, 0.010, GOLD_FILIGREE, 0.0024, n=8)
        s.line([_torso_surf(1.198 - 0.056 * t, -pi * 0.5 + side * (0.72 - 0.56 * t), 0.018)
                for t in np.linspace(0.0, 1.0, 12)], 0.0024, GOLD_TRIM, 0.0012, n=6)

        # Central lower sternum gold V-bridge joining the left & right wings beneath the star core
        bridge_pts = [
            _torso_surf(1.186, -pi * 0.5, 0.017),
            _torso_surf(1.202, -pi * 0.5 + side * 0.15, 0.016),
            _torso_surf(1.224, -pi * 0.5 + side * 0.28, 0.015),
        ]
        s.line(bridge_pts, 0.0085, GOLD_FILIGREE, 0.0055, n=8)
        s.line([_torso_surf(1.186 + 0.038 * t, -pi * 0.5 + side * 0.28 * t, 0.022)
                for t in np.linspace(0.0, 1.0, 8)], 0.0026, GOLD_TRIM, 0.0020, n=6)

        # ---------------------------------------------------------------------
        # 3. HIGH SCULPTED GOLD COLLAR FLANGES & TWIN STARLIGHT ENERGY HORNS!
        # Iconic curving collar peaks + ethereal glowing horns from 15.jpg!
        # ---------------------------------------------------------------------
        col_out, col_in = [], []
        for vi, v in enumerate(np.linspace(0.0, 1.0, 10)):
            row_o, row_i = [], []
            for ui, u in enumerate(np.linspace(0.0, 1.0, 16)):
                # Wraps from front-side collarbone around neck side to upper back mantle clasp
                ang = -pi * 0.5 + side * (0.46 + 2.32 * u)
                peak = 0.064 * exp(-((u - 0.32) / 0.24) ** 2) + 0.032 * exp(-((u - 0.85) / 0.22) ** 2)
                z_lo = 1.374 + 0.016 * u
                z_hi = z_lo + 0.028 + peak
                z = z_lo + (z_hi - z_lo) * v
                flare = 0.014 + 0.024 * (v ** 1.35) * (0.5 + 0.5 * exp(-((u - 0.34) / 0.32) ** 2))
                row_o.append(_torso_surf(z, ang, flare))
                row_i.append(_torso_surf(z, ang, max(0.006, flare - 0.006)))
            col_out.append(row_o)
            col_in.append(row_i)
        _gold_plate_sheet(s, col_out, col_in, GOLD_FILIGREE, GOLD_DEEP, GOLD_TRIM, 0.0032, flip_out=(side < 0))

        # Sculpted horizontal-sweeping gold filigree pectoral bands radiating from sternum star (15.jpg!)
        for bi, (z_s, z_e, ease_b) in enumerate((
            (1.300, 1.356, 0.020),
            (1.268, 1.318, 0.021),
            (1.234, 1.274, 0.019),
        )):
            band_pts = [
                _torso_surf(z_s + (z_e - z_s) * (t ** 0.85) + 0.010 * sin(pi * t),
                            -pi * 0.5 + side * (0.24 + 1.05 * t), ease_b)
                for t in np.linspace(0.0, 1.0, 12)
            ]
            s.line(band_pts, 0.0036, GOLD_TRIM, 0.0020, n=6)

        # Twin Iconic Sweeping Translucent Starlight Energy Horns rising like a glowing lyre (15.jpg!)
        # Luminous crescent root + broad icy-white aurora body + radiant emissive starlight edge!
        s.orb((side * 0.125, -0.052, 1.388), (0.014, 0.012, 0.016), SKIN_AURA, 12, 8)
        horn_spine = [
            (side * 0.118, -0.054, 1.386),
            (side * 0.198, -0.032, 1.432),
            (side * 0.264, -0.004, 1.504),
            (side * 0.278,  0.024, 1.594),
        ]
        _energy_ribbon(
            s, horn_spine,
            width_base=0.016, width_peak=0.024, thick_base=0.0095,
            normal_hint=(0.0, 0.94, -0.32),
            tile=ENERGY_TRAIL, glow_core=True, twist=0.30, wave_amp=0.004, steps=24,
        )
        # Radiant emissive crescent spine riding along the upper edge of each shoulder horn
        horn_glow = [_bezier([
            (side * 0.132, -0.056, 1.396),
            (side * 0.206, -0.034, 1.442),
            (side * 0.265, -0.006, 1.514),
            (side * 0.276,  0.022, 1.599),
        ], t) for t in np.linspace(0.0, 1.0, 18)]
        s.line(horn_glow, 0.0064, STARLIGHT, 0.0012, n=7)
        # Secondary delicate wispy energy tendril curling gracefully behind the main horn
        _energy_ribbon(
            s,
            [(side * 0.180, -0.024, 1.422),
             (side * 0.244,  0.008, 1.454),
             (side * 0.296,  0.044, 1.494),
             (side * 0.320,  0.082, 1.540)],
            width_base=0.005, width_peak=0.011, thick_base=0.0030,
            normal_hint=(0.0, 0.80, -0.60),
            tile=ENERGY_TRAIL, glow_core=True, twist=0.50, wave_amp=0.005, steps=16,
        )

    # Rear burnished-gold observatory mantle clasp bridging the shoulder blades
    s.orb((0.0, 0.118, 1.392), (0.046, 0.014, 0.024), GOLD_FILIGREE, 14, 8)
    _star_diamond(s, (0.0, 0.132, 1.392), 0.014, 0.005, 0.018, STARLIGHT)

    # -------------------------------------------------------------------------
    # 4. SCULPTED BURNISHED-GOLD CELESTIAL PELVIC CINCTURE / WAIST BELT (15.jpg!)
    # Deep sculpted V-shaped gold girdle framing the hips with engraved filigree!
    # -------------------------------------------------------------------------
    belt_out, belt_in = [], []
    n_b = 48
    for vi, v in enumerate(np.linspace(0.0, 1.0, 11)):
        row_o, row_i = [], []
        for j in range(n_b):
            a = tau * j / n_b
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            # Iconic deep V-point at front center (z ~ 0.818..0.922), sweeping higher over hips (z ~ 0.905..0.992)!
            v_dip_lo = -0.088 * (front ** 2.4) - 0.030 * (back ** 2.0)
            v_dip_hi = -0.068 * (front ** 2.2) - 0.018 * (back ** 2.0)
            z_lo = 0.906 + v_dip_lo
            z_hi = 0.992 + v_dip_hi
            z = z_lo + (z_hi - z_lo) * v

            # Raised sculptural filigree bevel along center of belt + hip crests
            bevel = 0.0055 * sin(pi * v) + 0.003 * cos(v * pi * 3.0) * sin(pi * v)
            ease = 0.013 + 0.004 * (1.0 - v) + bevel
            row_o.append(_torso_surf(z, a, ease))
            row_i.append(_torso_surf(z, a, max(0.004, ease - 0.007)))
        belt_out.append(row_o)
        belt_in.append(row_i)
    s.rings(belt_out, GOLD_FILIGREE, True, True)
    s.rings(belt_in, GOLD_DEEP, True, True)
    s.line(belt_out[-1] + belt_out[-1][:1], 0.0040, GOLD_TRIM, n=7)
    s.line(belt_out[0] + belt_out[0][:1], 0.0036, GOLD_TRIM, n=7)
    # Central front & rear celestial star clasps on the gold cincture
    _star_diamond(s, (0.0, -0.130, 0.906), 0.012, 0.005, 0.020, STARLIGHT)
    s.orb((0.0, 0.128, 0.946), (0.026, 0.012, 0.020), GOLD_TRIM, 12, 8)
    _star_diamond(s, (0.0, 0.139, 0.946), 0.010, 0.004, 0.014, STARLIGHT)


# =============================================================================
# 3. GRAND TRAVELLING-OBSERVATORY STARLIGHT MANTLE (Cape, pivot (0, 0.13, 1.38))
# =============================================================================

def _build_cape(s):
    """Multi-layered double-sided flowing observatory mantle:
    - Outer starry midnight-indigo silk embroidered with gold astronomical charts
    - Inner luminous travelling-observatory star-chart lining (visible in billows!)
    - Secondary sheer gossamer under-veil extending into wispy starlight swallowtail points
    - Generous rearward clearance (y >= +0.15..+0.32) -> ZERO calf/heel clipping!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    def cape_pt(u, v, thickness=0.0):
        # u in [-1, 1] left-to-right, v in [0, 1] hem-to-shoulder
        q = 1.0 - v
        au = abs(u)
        # Graceful tapered shoulder-yoke gather fanning majestically into observatory hem!
        yoke_taper = 0.042 * (v ** 3.0) * (au ** 1.4)
        half_w = 0.210 + 0.195 * (q ** 1.12) - 0.016 * sin(pi * q) - yoke_taper
        x = half_w * u
        # Deep sculpted celestial pleats (7 primary flutes widening toward hem)
        pleat = (
            0.026 * cos(u * pi * 3.5)
            + 0.012 * cos(u * pi * 7.0 + 0.5 * q)
            + 0.005 * sin(u * pi * 11.0 - 0.9 * q)
        ) * (0.10 + 0.90 * (q ** 0.82))
        # Natural gravity drape floating cleanly behind back, waist clasp & calves!
        wrap_curve = -0.056 * (au ** 2.0) * (0.85 * v + 0.15)
        s_curve = 0.014 * sin(pi * q) + 0.172 * (q ** 1.52)
        y = 0.146 + s_curve + wrap_curve + pleat + thickness
        # Regal celestial 3-point observatory swallowtail hem (graceful star-petal lobes!)
        lobes = -0.092 * exp(-((au - 0.58) / 0.24) ** 2) - 0.062 * exp(-(au / 0.19) ** 2)
        scallop = 0.014 * cos(u * pi * 6.0)
        hem_z = 0.425 + lobes + 0.105 * (au ** 2.3) + scallop
        # Smooth curved shoulder-yoke arc (zero boxy rectangular corners!)
        top_z = 1.412 - 0.064 * (au ** 1.8)
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(-1.0, 1.0, 41)
    vs = np.linspace(0.0, 1.0, 28)
    outer = [[cape_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[cape_pt(u, v, -0.005) for u in us] for v in vs]

    # Outer face points +Y (back), inner observatory star-chart lining points -Y
    _panel(s, outer, MANTLE_OUTER, flip=True)
    _panel(s, inner, MANTLE_INNER, flip=False)

    # Secondary translucent icy-periwinkle gossamer under-veil peeking past the swallowtail tips!
    def gossamer_pt(u, v, thickness=0.0):
        q = 1.0 - v
        au = abs(u)
        half_w = 0.162 + 0.185 * (q ** 1.18)
        x = half_w * u
        pleat = (0.020 * cos(u * pi * 4.5 + 0.4 * q) + 0.008 * sin(u * pi * 9.0)) * (0.12 + 0.88 * q)
        y = 0.140 + 0.156 * (q ** 1.52) - 0.040 * (au ** 2.0) * (0.75 * v + 0.25) + pleat + thickness
        # Ragged ethereal gossamer pointed tails matching 15.jpg's drifting starlight drape!
        tatter = (
            -0.080 * exp(-((au - 0.72) / 0.18) ** 2)
            - 0.068 * exp(-((au - 0.30) / 0.16) ** 2)
            + 0.022 * cos(u * pi * 8.0)
        )
        hem_z = 0.355 + tatter + 0.070 * (au ** 2.2)
        top_z = 1.385 - 0.025 * (au ** 1.6)
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us_g = np.linspace(-1.0, 1.0, 35)
    vs_g = np.linspace(0.0, 1.0, 22)
    g_out = [[gossamer_pt(u, v, 0.0) for u in us_g] for v in vs_g]
    g_in = [[gossamer_pt(u, v, -0.0038) for u in us_g] for v in vs_g]
    _panel(s, g_out, GOSSAMER_DRAPE, flip=True)
    _panel(s, g_in, MANTLE_INNER, flip=False)
    s.line(g_out[0][2:-2], 0.0018, STARLIGHT, n=5)

    # Burnished gold astronomical trim along outer mantle hem, edges & shoulder anchor + glowing starlight filament!
    s.line(outer[0], 0.0042, GOLD_TRIM, n=7)
    s.line(outer[1][1:-1], 0.0019, STARLIGHT, n=5)
    s.line(outer[-1], 0.0052, GOLD_TRIM, n=7)
    for col in (0, -1):
        s.line([row[col] for row in outer], 0.0038, GOLD_TRIM, n=6)
        s.line([cape_pt(us[col] * 0.94, v, 0.003) for v in vs], 0.0016, STARLIGHT, n=5)

    # Gold constellation brooch nodes across upper mantle shoulder line
    for u_n in (-0.68, 0.68):
        pn = cape_pt(u_n, 0.97, 0.005)
        s.orb(pn, (0.013, 0.008, 0.013), GOLD_FILIGREE, 10, 6)
        s.orb((pn[0], pn[1] + 0.006, pn[2]), (0.0058, 0.004, 0.0058), STARLIGHT, 8, 5)

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 4. FLOATING TRAILING STARLIGHT RIBBONS (Sash, pivot (0, 0.12, 0.94))
# =============================================================================

def _build_sash(s):
    """Twin flowing translucent starlight observatory ribbons trailing from rear waist clasp."""
    s.group("Sash", (0.0, 0.12, 0.94))
    for side in (-1, 1):
        ribbon_pts = [
            (side * 0.028, 0.140, 0.944),
            (side * 0.112, 0.210, 0.780),
            (side * 0.172, 0.270, 0.610),
            (side * 0.205, 0.305, 0.440),
        ]
        _energy_ribbon(
            s, ribbon_pts,
            width_base=0.012, width_peak=0.026, thick_base=0.0042,
            normal_hint=(side * 0.35, 0.92, 0.08),
            tile=GOSSAMER_DRAPE, glow_core=True, twist=0.55, wave_amp=0.012, steps=22,
        )
    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 5. SCULPTED GOLD THIGH TASSETS & SPLIT GOSSAMER GOWN PANELS (Flap0/Flap1)
# Pivots: (±0.095, 0.0, 0.913) — mounted directly on legs -> ZERO thigh/knee clipping!
# =============================================================================

def _build_flap(s, k, side):
    """Matches SourceCrops/15.jpg exactly:
    1. Upper sculpted pointed burnished-gold filigree outer thigh tasset hugging outer hip/thigh
       with generous clearance so it rides seamlessly with the thigh!
    2. Lower flowing translucent starry gossamer split drape sweeping outward & rearward
       with ragged ethereal pointed tails and full front/rear knee clearance -> ZERO clipping!
    """
    s.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))

    # 1. Sculpted Burnished-Gold Pointed Front-Outer Thigh Tasset (EXACT 15.jpg signature silhouette!)
    # Top rim tucks seamlessly flush into the gold pelvic cincture (zero protruding hip tabs!),
    # then curves smoothly down the anterior-lateral upper thigh to a crisp sculpted leaf point!
    tas_out, tas_in = [], []
    # u in [-1, 1]: -1 = anterior-inner beveled edge, 0 = proud sculpted gold crest, +1 = rear-outer edge
    # v in [0, 1]: 0 = crisp pointed lower tip (z ~ 0.605), 1 = flush upper hip rim tucked under belt (z ~ 0.946)
    for vi, v in enumerate(np.linspace(0.0, 1.0, 16)):
        row_o, row_i = [], []
        # Taper smoothly at top (v -> 1) so the upper hip edge seats cleanly under the cincture!
        ang_span = 0.06 + 0.88 * (v ** 0.68) * (1.0 - 0.18 * max(0.0, v - 0.68) / 0.32)
        hip_tuck = 0.028 * (max(0.0, v - 0.58) / 0.42) ** 1.6
        for ui, u in enumerate(np.linspace(-1.0, 1.0, 19)):
            a = -0.46 + u * ang_span
            ca, sa = cos(a), sin(a)
            ridge = 0.009 * exp(-((u / 0.34) ** 2)) * sin(pi * v)
            flange = 0.003 * (abs(u) ** 2.2) * sin(pi * v)
            # Flush at belt (x ~ 0.174 at v=1), clearing thigh cleanly through mid-thigh (Thigh max rx ~ 0.085)
            r_x = 0.095 + 0.012 * sin(pi * v) - hip_tuck + ridge + flange
            r_y = 0.104 + 0.010 * sin(pi * v) - hip_tuck * 0.5 + ridge * 0.7
            z_tip = 0.605 + 0.110 * (u * u)
            z_top = 0.948 - 0.036 * (u * u) + 0.012 * max(0.0, -u)
            z = z_tip + (z_top - z_tip) * v

            x = side * (0.095 + r_x * ca)
            y = r_y * sa - 0.003 * (1.0 - v)
            row_o.append((x, y, z))
            row_i.append((side * (0.095 + (r_x - 0.0065) * ca), (r_y - 0.0065) * sa - 0.003 * (1.0 - v), z))
        tas_out.append(row_o)
        tas_in.append(row_i)
    _gold_plate_sheet(s, tas_out, tas_in, GOLD_FILIGREE, GOLD_DEEP, GOLD_TRIM, 0.0038, flip_out=(side < 0))
    # Proud chased gold central spine & embossed celestial star emblem on the front-outer thigh tasset
    s.line([row[9] for row in tas_out], 0.0038, GOLD_TRIM, 0.0020, n=7)
    s.line([row[4] for row in tas_out[3:]], 0.0022, GOLD_TRIM, 0.0014, n=5)
    s.line([row[14] for row in tas_out[3:]], 0.0022, GOLD_TRIM, 0.0014, n=5)
    mid_tas = tas_out[9][9]
    _star_diamond(s, (mid_tas[0] + side * 0.005, mid_tas[1] - 0.004, mid_tas[2]), 0.006, 0.006, 0.016, STARLIGHT)

    # 2. Flowing Translucent Starlight Gossamer Split Gown Panel (billowing cleanly behind the gold tasset!)
    def drape_pt(u, v, loft=0.0):
        # u in [0, 1]: starts cleanly behind gold tasset edge (-0.22 rad) and sweeps around outer-rear (+1.22 rad)!
        # Leaves front thigh & gold tasset 100% proudly visible + full clearance for knee/calf!
        q = 1.0 - v
        a0 = -0.22 + 0.16 * q
        a1 = 1.22 - 0.10 * q
        a = a0 + u * (a1 - a0)
        ca, sa = cos(a), sin(a)

        # Deep graceful celestial silk pleats (6 organic flutes)
        pleat = (
            0.016 * sin(u * pi * 6.0 + side * 0.35 + 0.5 * q)
            + 0.007 * cos(u * pi * 11.0 - 0.9 * q)
        ) * (0.14 + 0.86 * (q ** 0.78))

        # Generous radial clearance around thigh, knee & calf -> ZERO penetration across all strides!
        out_flare = 0.180 + 0.125 * (q ** 1.45) + 0.022 * exp(-((u - 0.44) / 0.34) ** 2) * (q ** 1.15)
        depth_flare = 0.136 + 0.085 * (q ** 1.30)

        # Ragged ethereal translucent starlight pointed tails (matching SourceCrops/15.jpg lower drape!)
        lateral_drop = -0.172 * exp(-((u - 0.38) / 0.26) ** 2)
        rear_lift = 0.135 * (max(0.0, u - 0.68) / 0.32) ** 1.5
        front_lift = 0.095 * (max(0.0, 0.18 - u) / 0.18) ** 1.5
        tatter = 0.038 * sin(u * pi * 6.5 + 0.4) + 0.018 * cos(u * pi * 12.0)
        hem_z = 0.500 + lateral_drop + rear_lift + front_lift + tatter
        top_z = 0.946 - 0.022 * max(0.0, -sa) ** 1.6

        x = side * (out_flare + pleat + loft) * ca + side * 0.020 * (q ** 1.42) * max(0.0, ca)
        y = (depth_flare + pleat + loft) * sa + 0.042 * q * q
        z = hem_z + (top_z - hem_z) * v
        return (x, y, z)

    us = np.linspace(0.0, 1.0, 35)
    vs = np.linspace(0.0, 1.0, 22)
    outer = [[drape_pt(u, v, 0.0) for u in us] for v in vs]
    inner = [[drape_pt(u, v, -0.0042) for u in us] for v in vs]

    _panel(s, outer, GOSSAMER_DRAPE, flip=(side < 0))
    _panel(s, inner, MANTLE_INNER, flip=(side > 0))

    # Luminous icy-starlight gossamer edge filaments & delicate gold leading border
    s.line(outer[0][2:-2], 0.0020, STARLIGHT, n=5)
    s.line([row[0] for row in outer], 0.0028, GOLD_TRIM, n=6)
    s.line([row[-1] for row in outer], 0.0024, GOLD_TRIM, n=6)


# =============================================================================
# 6. CUSTOM FLOWING CLOTH SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group_name):
    """Smooth celestial 'Flow' (stride billow & aurora ripple) and 'Sway' (turn lag) shape keys.
    Strictly pins top anchors AND keeps gold tasset rigid on Flap0/1 while gossamer billows freely!"""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)
    t = np.clip((z_top - z) / span, 0.0, 1.0)

    if group_name.startswith("Flap"):
        # Keep upper gold thigh tasset firmly seated; billow lower gossamer drape outward & rearward!
        pin = np.clip((t - 0.30) / 0.70, 0.0, 1.0)
    else:
        pin = np.clip((t - 0.06) / 0.94, 0.0, 1.0)
    pin = pin * pin * (3.0 - 2.0 * pin)

    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    flow_key = obj.shape_key_add(name="Flow", from_mix=False)
    flow_key.slider_min = -1.0
    flow_key.slider_max = 1.5
    if group_name == "Cape":
        ripple = (0.018 * np.sin(x * 16.0 + t * 5.8) + 0.008 * np.cos(x * 29.0 - t * 4.2)) * pin
        dy = (0.175 * pin + 0.042 * t * t * np.sin(x * 9.5)) + ripple
        dz = 0.052 * pin * t + 0.012 * np.cos(x * 14.0 + t * 4.2) * pin
        dx = 0.032 * np.sign(x) * (np.abs(x) / max(float(np.max(np.abs(x))), 0.05)) * pin
    elif group_name == "Sash":
        ripple = 0.020 * np.sin(t * 7.5 + x * 12.0) * pin
        dy = 0.140 * pin + ripple
        dz = 0.045 * pin * t
        dx = 0.026 * np.sign(x) * pin + 0.014 * np.cos(t * 6.0) * pin
    else:  # Flap0 / Flap1
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        ripple = 0.014 * np.sin(y * 15.0 + t * 5.0) * pin
        dx = side * 0.052 * pin + 0.010 * np.sin(y * 14.0 + t * 4.5) * pin
        dy = 0.060 * pin + ripple
        dz = 0.024 * pin * t
    flow_co = rest + np.column_stack((dx, dy, dz))
    flow_key.data.foreach_set("co", flow_co.astype(np.float32).ravel())

    sway_key = obj.shape_key_add(name="Sway", from_mix=False)
    sway_key.slider_min = -1.5
    sway_key.slider_max = 1.5
    amp = 0.135 if group_name == "Cape" else (0.115 if group_name == "Sash" else 0.056)
    sx = amp * pin * (0.72 + 0.28 * np.cos(t * 4.8))
    sy = 0.032 * pin * np.sin(x * 12.0 + t * 5.2)
    sz = 0.018 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway_key.data.foreach_set("co", sway_co.astype(np.float32).ravel())


# =============================================================================
# 7. SLEEK ARMS, TIERED GOLD PAULDRONS, ICONIC FOREARM STARLIGHT TRAILS & HANDS
# =============================================================================

def _build_arm(s, k, side):
    x = side * 0.232
    s.group(f"Upper{k}", (x, 0.0, 1.358))

    # Seamless rounded celestial deltoid shoulder cap & athletic-slender upper arm
    s.orb((side * 0.214, 0.001, 1.352), (0.070, 0.066, 0.066), STAR_SKIN, 26, 14)

    u_prof = (
        (1.032, 0.028, 0.030,  0.002),
        (1.046, 0.041, 0.043,  0.002),
        (1.076, 0.046, 0.048,  0.002),
        (1.148, 0.051, 0.055, -0.002),
        (1.228, 0.056, 0.060, -0.002),
        (1.298, 0.062, 0.063,  0.000),
        (1.348, 0.064, 0.062,  0.001),
        (1.388, 0.046, 0.048,  0.002),
    )
    u_rows = []
    for z, rx, ry, y0 in u_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            muscle = 1.0 + 0.06 * max(0.0, -sa) * exp(-((z - 1.21) / 0.08) ** 2)
            row.append((x + rx * ca * muscle, y0 + ry * sa * muscle, z))
        u_rows.append(row)
    s.rings(u_rows, STAR_SKIN, True, True)

    # Luminous glowing starlight vein running down outer upper arm
    s.line([
        (x + side * 0.054, -0.018, 1.280),
        (x + side * 0.049, -0.024, 1.180),
        (x + side * 0.043, -0.018, 1.080),
    ], 0.0022, SKIN_AURA, 0.0014, n=5)

    # -------------------------------------------------------------------------
    # FITTED LAYERED SCULPTED BURNISHED-GOLD CELESTIAL PAULDRON (EXACT 15.jpg!)
    # Hugging the rounded deltoid cap smoothly with graceful overlapping leaf petals —
    # ZERO protruding horizontal flat blades, ZERO air gap!
    # -------------------------------------------------------------------------
    for tier, (z_crown, z_hem, r_cap, leaf_tip, tip_up, a_span) in enumerate((
        (1.412, 1.326, 0.075, 0.056,  0.012, 1.52),  # Upper primary domed leaf pauldron
        (1.364, 1.278, 0.071, 0.032, -0.010, 1.34),  # Lower nested overlapping filigree petal
    )):
        p_out, p_in = [], []
        # v=0 is outer lower leaf tip, v=1 is inner shoulder crown tucking under breastplate collar!
        for vi, v in enumerate(np.linspace(0.0, 1.0, 12)):
            row_o, row_i = [], []
            q = 1.0 - v
            # Broad over deltoid dome, tapering to crisp sculpted leaf point at v=0
            span_v = a_span * (0.12 + 0.88 * (v ** 0.52))
            for ui, u in enumerate(np.linspace(-1.0, 1.0, 19)):
                a = u * span_v
                ca, sa = cos(a), sin(a)
                # Spherical deltoid dome hugging the upper arm smoothly + crisp swept outer tip!
                dome_r = r_cap * sin(pi * (0.18 + 0.72 * q))
                tip_flick = leaf_tip * (q ** 1.65) * (max(0.0, ca) ** 1.4)
                ridge = 0.0065 * exp(-((u / 0.34) ** 2)) * sin(pi * v)
                rx = dome_r + tip_flick + ridge
                ry = r_cap * (0.48 + 0.56 * sin(pi * (0.16 + 0.74 * q))) + ridge * 0.5
                # Smoothly arches DOWN over the deltoid shoulder cap, with subtle upward leaf flick at very tip!
                z_arc = z_hem + (z_crown - z_hem) * (v ** 0.68)
                z_flick = tip_up * (q ** 2.2) * (max(0.0, ca) ** 1.8) - 0.016 * (u * u) * q
                z_pt = z_arc + z_flick
                cx_sh = side * (0.194 + 0.028 * q)
                row_o.append((cx_sh + side * rx * ca, ry * sa, z_pt))
                row_i.append((cx_sh + side * max(0.01, rx - 0.0055) * ca, max(0.01, ry - 0.0055) * sa, z_pt - 0.0045))
            p_out.append(row_o)
            p_in.append(row_i)
        _gold_plate_sheet(s, p_out, p_in, GOLD_FILIGREE, GOLD_DEEP, GOLD_TRIM, 0.0028, flip_out=(side > 0))
        s.line([row[9] for row in p_out], 0.0028, GOLD_TRIM, 0.0014, n=6)

    # Delicate wispy starlight aura curling gracefully off the outer pauldron leaf tip (15.jpg!)
    _energy_ribbon(
        s,
        [(x + side * 0.088, 0.004, 1.338),
         (x + side * 0.132, 0.020, 1.362),
         (x + side * 0.164, 0.044, 1.396)],
        width_base=0.004, width_peak=0.010, thick_base=0.0024,
        normal_hint=(0.0, 0.85, -0.52),
        tile=ENERGY_TRAIL, glow_core=True, twist=0.45, wave_amp=0.005, steps=14,
    )

    # -------------------------------------------------------------------------
    # FOREARM + ICONIC RADIANT SPECTRAL ENERGY TRAILS (EXACT SourceCrops/15.jpg!)
    # -------------------------------------------------------------------------
    s.group(f"Fore{k}", (x, 0.0, 1.06))
    s.orb((x, 0.002, 1.06), (0.047, 0.049, 0.050), STAR_SKIN, 22, 12)
    s.form([
        (0.790, 0.030, 0.027,  0.000),
        (0.835, 0.035, 0.032, -0.001),
        (0.902, 0.043, 0.042, -0.002),
        (0.978, 0.048, 0.049,  0.000),
        (1.038, 0.047, 0.048,  0.002),
        (1.066, 0.045, 0.047,  0.002),
        (1.084, 0.034, 0.036,  0.002),
    ], STAR_SKIN, 28, x=x)

    # Bright luminous starlight energy flare hugging the outer forearm edge (15.jpg signature glow!)
    s.line([
        (x + side * 0.045, -0.006, 1.035),
        (x + side * 0.050, -0.012, 0.930),
        (x + side * 0.038, -0.008, 0.818),
    ], 0.0065, STARLIGHT, 0.0024, n=7)

    # Delicate slim burnished-gold celestial wrist filigree ring
    s.hoop((x, 0.0, 0.822), 0.035, 0.0032, GOLD_TRIM, False, 24)

    # 3 Intertwined Iconic Forearm Starlight Energy Trails (broad, luminous, unmistakable in Front & Cantina!)
    # 1. Primary sweeping aurora trail cascading dramatically outward & downward past the hand!
    _energy_ribbon(
        s,
        [(x + side * 0.042,  0.004, 1.045),
         (x + side * 0.098,  0.014, 0.915),
         (x + side * 0.148,  0.028, 0.745),
         (x + side * 0.114,  0.046, 0.545)],
        width_base=0.014, width_peak=0.034, thick_base=0.0062,
        normal_hint=(-side * 0.15, 0.97, 0.10),
        tile=ENERGY_TRAIL, glow_core=True, twist=0.72, wave_amp=0.012, steps=26,
    )
    # 2. Upward-curling spectral aurora flame rising gracefully off outer-rear forearm (clears chest in Reply!)
    _energy_ribbon(
        s,
        [(x + side * 0.042,  0.008, 0.905),
         (x + side * 0.086,  0.022, 0.975),
         (x + side * 0.112,  0.042, 1.045),
         (x + side * 0.096,  0.062, 1.098)],
        width_base=0.008, width_peak=0.017, thick_base=0.0042,
        normal_hint=(-side * 0.22, 0.95, -0.16),
        tile=ENERGY_TRAIL, glow_core=True, twist=0.55, wave_amp=0.007, steps=20,
    )
    # 3. Secondary delicate drifting wrist-wisp curling gracefully behind the primary trail
    _energy_ribbon(
        s,
        [(x + side * 0.036,  0.014, 0.875),
         (x + side * 0.082,  0.040, 0.775),
         (x + side * 0.112,  0.062, 0.655),
         (x + side * 0.078,  0.078, 0.525)],
        width_base=0.008, width_peak=0.019, thick_base=0.0038,
        normal_hint=(side * 0.28, 0.91, 0.18),
        tile=GOSSAMER_DRAPE, glow_core=True, twist=0.82, wave_amp=0.010, steps=20,
    )

    # -------------------------------------------------------------------------
    # SLENDER LUMINOUS SPECTRAL HANDS (Palm0/1 + Digits0/1)
    # -------------------------------------------------------------------------
    s.group(f"Palm{k}", (x, 0.0, 0.798))
    s.orb((x, 0.0, 0.798), (0.030, 0.026, 0.029), STAR_SKIN, 18, 10)
    s.form([
        (0.714, 0.035, 0.015, -0.003),
        (0.728, 0.042, 0.019, -0.003),
        (0.752, 0.039, 0.022, -0.002),
        (0.778, 0.033, 0.023,  0.000),
        (0.802, 0.029, 0.024,  0.000),
    ], STAR_SKIN, 24, x=x)
    # Slender sculpted thumb with luminous starlight fingertip
    s.orb((x - side * 0.020, -0.014, 0.760), (0.015, 0.013, 0.024), STAR_SKIN, 14, 8, side * 0.25)
    thumb_pts = [
        (x - side * 0.021, -0.008, 0.772),
        (x - side * 0.043, -0.020, 0.752),
        (x - side * 0.055, -0.038, 0.728),
        (x - side * 0.050, -0.050, 0.712),
    ]
    s.line(thumb_pts, 0.0110, STAR_SKIN, 0.0064, n=10)
    s.orb(thumb_pts[-1], (0.0064, 0.0052, 0.0072), SKIN_AURA, 10, 6)

    # Articulated slender celestial fingers on Digits0/1
    s.group(f"Digits{k}", (x, 0.0, 0.722))
    finger_specs = (
        (-1.45, 0.078, 0.018, 0.0084),  # index
        (-0.48, 0.088, 0.022, 0.0088),  # middle
        ( 0.48, 0.082, 0.026, 0.0082),  # ring
        ( 1.40, 0.066, 0.026, 0.0070),  # little
    )
    for slot, length, curl, rad in finger_specs:
        dx = side * slot * 0.0200
        f_pts = [
            (x + dx,        -0.002,          0.729),
            (x + dx * 1.06, -0.006,          0.724 - 0.42 * length),
            (x + dx * 1.09, -0.45 * curl,    0.724 - 0.76 * length),
            (x + dx * 1.04, -curl,           0.724 - 0.96 * length),
        ]
        s.line(f_pts, rad, STAR_SKIN, rad * 0.58, n=10)
        s.orb(f_pts[-1], (rad * 0.62, rad * 0.52, rad * 0.72), SKIN_AURA, 10, 6)


# =============================================================================
# 8. TRANSLUCENT-LOOK STARLIGHT LEGS, CALF TRAILS & BAREFOOT SPECTRAL FEET
# =============================================================================

def _build_leg(s, k, side):
    x = side * 0.095
    s.group(f"Thigh{k}", (x, 0.0, 0.913))
    s.orb((x, 0.002, 0.915), (0.076, 0.080, 0.078), STAR_SKIN, 22, 12)

    # Continuous sculpted athletic-slender spectral thigh with smooth knee condyle overlap
    t_prof = (
        (0.440, 0.032, 0.034,  0.002),
        (0.456, 0.049, 0.052,  0.001),
        (0.478, 0.058, 0.062, -0.001),
        (0.512, 0.061, 0.066, -0.003),
        (0.578, 0.068, 0.075, -0.004),
        (0.668, 0.076, 0.085, -0.002),
        (0.768, 0.083, 0.093,  0.002),
        (0.858, 0.086, 0.095,  0.004),
        (0.920, 0.080, 0.086,  0.003),
    )
    t_rows = []
    for z, rx, ry, y0 in t_prof:
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            quad = 1.0 + 0.055 * max(0.0, -sa) * exp(-((z - 0.68) / 0.14) ** 2)
            row.append((x + rx * ca * quad, y0 + ry * sa * quad, z))
        t_rows.append(row)
    s.rings(t_rows, STAR_SKIN, True, True)

    # Swirling luminous starlight energy vein curving down the front-outer thigh (15.jpg!)
    s.line([
        (x + side * 0.038, -0.076, 0.805),
        (x + side * 0.014, -0.078, 0.680),
        (x - side * 0.004, -0.068, 0.555),
        (x,                -0.062, 0.492),
    ], 0.0024, SKIN_AURA, 0.0015, n=5)

    # -------------------------------------------------------------------------
    # SHIN, CONTINUOUS KNEE GLOW & GRACEFUL CALF STARLIGHT ENERGY TRAILS
    # -------------------------------------------------------------------------
    s.group(f"Shin{k}", (x, 0.0, 0.485))
    s.orb((x, -0.001, 0.486), (0.059, 0.063, 0.064), STAR_SKIN, 24, 14)

    sh_prof = (
        (0.060, 0.038, 0.044,  0.004),
        (0.115, 0.041, 0.047,  0.005),
        (0.195, 0.049, 0.058,  0.011),
        (0.292, 0.061, 0.073,  0.016),  # sculpted gastrocnemius calf belly
        (0.368, 0.062, 0.072,  0.012),
        (0.436, 0.057, 0.061,  0.004),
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
            patella = 0.007 * exp(-((z - 0.488) / 0.028) ** 2) * (front ** 2.0)
            row.append((x + rx * ca, y0 + ry * sa - patella, z))
        sh_rows.append(row)
    s.rings(sh_rows, STAR_SKIN, True, True)

    # Subtle glowing starlight knee & tibial highlight (matches SourceCrops/15.jpg!)
    s.orb((x, -0.061, 0.488), (0.018, 0.009, 0.022), SKIN_AURA, 12, 8)
    s.line([
        (x,                -0.063, 0.465),
        (x + side * 0.012, -0.058, 0.315),
        (x + side * 0.018, -0.044, 0.145),
    ], 0.0022, SKIN_AURA, 0.0012, n=5)

    # Graceful translucent starlight trails curving softly along outer-rear calf & ankle!
    _energy_ribbon(
        s,
        [(x + side * 0.052,  0.018, 0.425),
         (x + side * 0.082,  0.056, 0.320),
         (x + side * 0.094,  0.086, 0.210),
         (x + side * 0.068,  0.104, 0.115)],
        width_base=0.007, width_peak=0.017, thick_base=0.0036,
        normal_hint=(-side * 0.32, 0.88, -0.25),
        tile=ENERGY_TRAIL, glow_core=True, twist=0.65, wave_amp=0.007, steps=18,
    )
    _energy_ribbon(
        s,
        [(x + side * 0.044,  0.032, 0.285),
         (x + side * 0.066,  0.068, 0.205),
         (x + side * 0.072,  0.096, 0.120)],
        width_base=0.0045, width_peak=0.011, thick_base=0.0025,
        normal_hint=(-side * 0.25, 0.85, -0.45),
        tile=GOSSAMER_DRAPE, glow_core=False, twist=0.50, wave_amp=0.005, steps=14,
    )

    # -------------------------------------------------------------------------
    # GRACEFUL BAREFOOT SPECTRAL FEET (matching SourceCrops/15.jpg!)
    # Sleek tapered celestial arch & 5 sculpted luminous toes — ZERO heavy boots!
    # -------------------------------------------------------------------------
    s.group(f"Foot{k}", (x, 0.0, 0.078))
    s.orb((x, 0.002, 0.088), (0.040, 0.044, 0.044), STAR_SKIN, 20, 12)
    for m_side in (-1, 1):
        s.orb((x + m_side * 0.035, 0.004, 0.074), (0.010, 0.012, 0.013), SKIN_AURA, 10, 6)
    # Delicate gold celestial anklet filament
    s.hoop((x, 0.004, 0.106), 0.043, 0.0026, GOLD_TRIM, False, 24)

    def foot_ring(z, w, d, y_off):
        row = []
        for j in range(28):
            a = tau * j / 28
            ca, sa = cos(a), sin(a)
            taper = 1.0 - 0.14 * max(0.0, sa) + 0.12 * max(0.0, -sa)
            arch_lift = 0.008 * exp(-((sa - 0.1) / 0.45) ** 2) * max(0.0, -side * ca)
            row.append((x + w * ca * taper, y_off + d * sa, z + arch_lift))
        return row

    sole = [
        foot_ring(0.006, 0.043, 0.097, -0.048),
        foot_ring(0.016, 0.049, 0.103, -0.050),
        foot_ring(0.028, 0.050, 0.103, -0.048),
    ]
    upper = [
        sole[-1],
        foot_ring(0.044, 0.048, 0.095, -0.042),
        foot_ring(0.064, 0.043, 0.073, -0.024),
        foot_ring(0.088, 0.039, 0.051, -0.004),
        foot_ring(0.112, 0.037, 0.043,  0.003),
    ]
    s.rings(sole, SKIN_AURA, True, True)
    s.rings(upper, STAR_SKIN, True, True)

    # 5 graceful sculpted spectral toes with luminous starlight tips
    toe_specs = (
        (-0.027, -0.171, 0.0142, 0.0102),
        (-0.011, -0.174, 0.0108, 0.0082),
        ( 0.005, -0.167, 0.0098, 0.0075),
        ( 0.019, -0.157, 0.0090, 0.0069),
        ( 0.031, -0.144, 0.0080, 0.0062),
    )
    for tx_off, ty_tip, r0, r1 in toe_specs:
        tx = x + side * tx_off
        t_pts = [
            (tx, -0.112, 0.024),
            (tx + side * 0.002, (ty_tip - 0.112) * 0.5, 0.020),
            (tx + side * 0.003, ty_tip, 0.016),
        ]
        s.line(t_pts, r0, STAR_SKIN, r1, n=9)
        s.orb(t_pts[-1], (r1 * 1.05, r1 * 1.15, r1 * 0.90), SKIN_AURA, 10, 6)


# =============================================================================
# MAIN ENTRYPOINT
# =============================================================================

def build(s):
    _build_torso(s)
    _build_cape(s)
    _build_sash(s)
    _build_head(s)
    for k, side in enumerate((-1, 1)):
        _build_flap(s, k, side)
        _build_leg(s, k, side)
        _build_arm(s, k, side)
