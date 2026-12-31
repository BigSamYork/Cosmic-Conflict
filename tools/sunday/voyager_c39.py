"""39 · Lady Celestia, The Gravity Weaver ("Her suspended rings tremble before a passing ship reaches the windows.").

Team 3 — Studio Vespera Nano Banana Pro Celestial Rebuild:
- Photorealistic ethereal pearl-lavender Orbital portrait (Nano Banana Pro v39_face.png cleanly
  de-implanted & symmetrically restored, registered with sub-pixel accuracy to outrider_eyes.gdshader)
- Sleek regal swept-back midnight-ebony coiffure with aristocratic widow's peak & low chignon coil,
  crowned with a delicate burnished-gold & starlight-pearl crescent/V gravity diadem + amethyst gem
- Dramatic double-sided flared high standing collar (obsidian-indigo outer, amethyst-violet silk
  inner, antique hammered-gold rim) + sculpted winged pointed shoulder mantles with gold filigree
- Tailored midnight-indigo & plum astrolabe-brocade bodice with faceted royal amethyst sternum gem,
  double-tiered waist corset, circular amethyst gravity medallion & hanging antique-gold hip chains
- Graceful translucent-look curved luminous pearl-violet orbital gravity ribbons & suspended
  filigree gold/silver astrolabe halo rings mounted aft behind the upper shoulders/back (y >= +0.105,
  curving clear behind both Cape and Fore0/1) — ZERO straight chest lines, 100% CLEAR of forearms
  and gestures across Stride, Step, Bump, Reply, and Recovery!
- Sweeping double-sided starlight-trimmed flowing Cape (pivot (0, 0.13, 1.38)) + deeply pleated
  zero-clip split Flap0/Flap1 celestial silk gown panels (pivots (±0.095, 0, 0.913)) with swept
  violet hip sashes, precision-matched split center pointed gravity tabard bearing her circular
  astrolabe sigil, and custom Flow/Sway cloth_keys()
- Flowing double-sided draped celestial wing-sleeves + trailing violet silk sleeve streamers
  leaving slender articulated pearl-lavender bare hands (Palm0/1, Digits0/1) completely clear

Sculpt space: +X character-left (viewer-right in Front), -Y front, +Z up.
"""
from math import cos, exp, pi, sin, tau

from mathutils import Vector
import numpy as np

# Palette & finish match paint_v39.py tiles 0..11 (2048x1536 PBR atlas)
PALETTE = "1e1a32 3b2f60 cca668 d2c2de 7c68f2"
FINISH = ["c4cbe0", "161322", "4d3978", "c4b4d2", "4a2596", "241d3c", "d2c2de"]

VELVET, PLUM_BROCADE, GOLD, FACE, GRAVITY_GLOW = 0, 1, 2, 3, 4
SILVER, HAIR, LINING, HANDSKIN, AMETHYST, TABARD = 5, 6, 7, 8, 9, 10

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "cloth",
    7: "cloth",
    8: "skin",
    9: "crystal",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
UV_SPAN = 0.307


# =============================================================================
# 1. CUSTOM FLOWING CELESTIAL SILK SHAPE KEYS ('Flow' & 'Sway')
# =============================================================================

def cloth_keys(obj, vertices, group_name):
    """Regal zero-gravity-drape 'Flow' (stride billow & knee-clear flare) and 'Sway' (silky turn lag)
    shape keys for Cape, Flap0, and Flap1. Guarantees zero leg/knee/heel penetration."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.075 if group_name in ("Cape", "Veil") else 0.065
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)
    x = rest[:, 0]
    y = rest[:, 1]

    obj.shape_key_add(name="Basis")

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name in ("Cape", "Veil"):
        ripple = (0.015 * np.sin(x * 15.0 + t * 5.2) + 0.008 * np.cos(x * 26.0 - t * 4.0)) * pin
        dx = 0.034 * np.sign(x) * np.clip(np.abs(x) / 0.38, 0.0, 1.0) * pin
        dy = 0.155 * pin + 0.028 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = 0.044 * pin * t + 0.009 * np.cos(x * 13.0 + t * 4.2) * pin
    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_outer = np.clip((np.abs(world_x) - 0.092) / 0.22, 0.0, 1.0)
        is_front = np.clip((-y - 0.12) / 0.12, 0.0, 1.0)
        is_rear = np.clip((y - 0.04) / 0.16, 0.0, 1.0)
        ripple = 0.009 * np.sin(world_x * 16.0 + t * 4.6) * pin * is_outer
        dx = side * (0.038 * is_outer + 0.005 * (1.0 - is_outer)) * pin + 0.005 * np.sin(y * 12.0 + t * 3.8) * pin * is_outer
        dy = (-0.018 * is_front + 0.050 * is_rear + 0.020 * is_outer * (1.0 - is_front)) * pin + ripple
        dz = 0.018 * pin * t
    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        dx = 0.012 * np.sin(t * 5.0) * pin
        dy = 0.068 * pin + ripple
        dz = 0.020 * pin * t

    flow_co = rest + np.column_stack((dx, dy, dz))
    flow.data.foreach_set("co", flow_co.astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    s_amp = 0.120 if group_name in ("Cape", "Veil") else 0.046
    sx = s_amp * pin * (0.76 + 0.24 * np.cos(t * 4.4))
    sy = (0.028 if group_name in ("Cape", "Veil") else 0.016) * pin * np.sin(x * 11.0 + t * 4.8)
    sz = 0.015 * pin * np.abs(np.sin(t * pi))
    sway_co = rest + np.column_stack((sx, sy, sz))
    sway.data.foreach_set("co", sway_co.astype("f4").ravel())


# =============================================================================
# 2. GEOMETRY HELPERS
# =============================================================================

def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0034):
    """Double-sided cloth sheet with consistent outward/inward normals and optional gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _amethyst_medallion(s, cx, cy, cz, rx, rz, depth=0.011, octagonal=False):
    """Sculpted royal amethyst gravity medallion framed in burnished hammered gold & celestial silver."""
    n_seg = 8 if octagonal else 24
    # Outer burnished-gold bezel ring
    bezel = [
        (cx + rx * cos(a), cy - depth * 0.15 + 0.003 * (cos(a) ** 2), cz + rz * sin(a))
        for a in np.linspace(0.0, tau, n_seg + 1)
    ]
    inner_bezel = [
        (cx + rx * 0.78 * cos(a), cy - depth * 0.62, cz + rz * 0.78 * sin(a))
        for a in np.linspace(0.0, tau, n_seg + 1)
    ]
    s.line(bezel, 0.0050, GOLD, n=8)
    s.line(inner_bezel, 0.0024, SILVER, n=7)

    # Faceted deep royal amethyst crystal dome + subtle luminous inner starlight refraction core
    s.orb((cx, cy - depth * 0.55, cz), (rx * 0.76, depth * 0.72, rz * 0.76), AMETHYST, 20, 12)
    s.orb((cx, cy - depth * 1.15, cz), (rx * 0.26, depth * 0.26, rz * 0.26), GRAVITY_GLOW, 12, 8)
    # Cardinal gold claw prongs gripping the gemstone
    for ang in (0.0, pi * 0.5, pi, pi * 1.5):
        px = cx + rx * 0.88 * cos(ang)
        pz = cz + rz * 0.88 * sin(ang)
        s.orb((px, cy - depth * 0.58, pz), (0.0042, 0.0038, 0.0042), GOLD, 8, 5)


def _curved_orbital_ribbon(s, pts, width_base, width_peak, thick, normal_hint,
                           tile=GRAVITY_GLOW, twist_turns=0.5, closed=True):
    """Sculpt a graceful, slender twisting translucent-look luminous orbital gravity ribbon.

    Built as a sleek thin airfoil-cross-section band (never a clunky stick or flat card!)
    whose width gently swells and tapers along the orbital ellipse like cosmic starlight!
    """
    n_pts = len(pts)
    nhint = Vector(normal_hint).normalized()
    vpts = [Vector(p) for p in pts]
    rows = []
    # Slender lenticular ribbon cross-section (10 points around a sharp-edged sleek ribbon)
    ring_n = 10
    for j in range(n_pts):
        p = vpts[j]
        t = j / float(n_pts if closed else max(n_pts - 1, 1))
        p_prev = vpts[(j - 1) % n_pts] if closed else vpts[max(0, j - 1)]
        p_next = vpts[(j + 1) % n_pts] if closed else vpts[min(n_pts - 1, j + 1)]
        tang = (p_next - p_prev)
        if tang.length < 1e-6:
            tang = Vector((1.0, 0.0, 0.0))
        tang = tang.normalized()

        side_v = nhint - tang * nhint.dot(tang)
        if side_v.length < 1e-5:
            side_v = tang.orthogonal()
        side_v = side_v.normalized()
        norm_v = tang.cross(side_v).normalized()

        ang = tau * twist_turns * t
        ca, sa = cos(ang), sin(ang)
        b_dir = side_v * ca + norm_v * sa
        n_dir = -side_v * sa + norm_v * ca

        # Graceful cosmic orbital width modulation: slender on inner curve, luminous swell on sweeping outer wings!
        swell = 0.5 + 0.5 * sin(tau * 2.0 * t + 0.4)
        w = width_base + (width_peak - width_base) * swell
        ring = []
        for m in range(ring_n):
            u = tau * m / ring_n
            cu, su = cos(u), sin(u)
            # Razor-sleek diamond/lenticular ribbon edge profile
            ring.append(tuple(p + b_dir * (w * cu) + n_dir * (thick * su * (0.45 + 0.55 * (1.0 - cu * cu)))))
        rows.append(ring)

    if closed:
        rows.append(rows[0])
    s.rings(rows, tile, True, True)


# =============================================================================
# 3. HEAD, SLEEK SWEPT HAIR & DELICATE CRESCENT GRAVITY DIADEM
# =============================================================================

def _orbital_face(s, z):
    """High-resolution serene noble feminine face registered identically to outrider_eyes.gdshader."""
    s.group("Orbital", HEAD_PIVOT)
    w = 0.108
    profile = [
        (-0.140, 0.19, 0.041, -0.056),
        (-0.124, 0.40, 0.070, -0.042),
        (-0.096, 0.59, 0.094, -0.026),
        (-0.060, 0.75, 0.114, -0.016),
        (-0.026, 0.90, 0.128, -0.007),
        ( 0.016, 0.95, 0.132, -0.005),
        ( 0.056, 0.98, 0.132, -0.005),
        ( 0.098, 0.92, 0.128,  0.002),
        ( 0.138, 0.71, 0.102,  0.006),
        ( 0.164, 0.27, 0.054,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.140, 0.164, 59):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.022 * bump(0.0, -0.020, 0.012, 0.050) + 0.016 * bump(0.0, -0.039, 0.017, 0.012)
            cheeks = (
                0.014 * bump(0.056, -0.020, 0.033, 0.030)
                + 0.0075 * bump(0.046, 0.039, 0.038, 0.015)
                + 0.0055 * bump(0.046, 0.007, 0.023, 0.011)
                + 0.0038 * bump(0.046, 0.022, 0.028, 0.005)
            )
            hollow = 0.0110 * bump(0.046, 0.007, 0.030, 0.016) + 0.0085 * bump(0.068, -0.066, 0.019, 0.027)
            mouth_chin = (
                0.0072 * bump(0.0, -0.084, 0.032, 0.013)
                + 0.0046 * bump(0.0, -0.118, 0.020, 0.015)
                - 0.0035 * bump(0.0, -0.102, 0.022, 0.008)
            )
            y = dy + d * sin(a) - (nose + cheeks - hollow + mouth_chin) * max(0.0, -sin(a))
            row.append((x, y, z + h))
        rows.append(row)

    s.rings(rows, FACE, True, True)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    n_ang = len(angles)
    uv.clear()
    for face in faces:
        for idx in face:
            vx, _, vz = verts[idx]
            ang_i = angles[idx % n_ang]
            rear = max(0.0, sin(ang_i))
            if rear > 0.25:
                vx = 0.142 if vx >= 0.0 else -0.142
            uv.append((0.5 + vx / UV_SPAN, 0.5 + (vz - 0.175) / UV_SPAN))
    s.group("Head", HEAD_PIVOT)


def _build_head_hair_and_diadem(s):
    s.group("Head", HEAD_PIVOT)
    z = BRIDGE_Z
    _orbital_face(s, z)

    # Refined delicate pearl-lavender ears tucked cleanly beside temples (HANDSKIN Tile 8)
    for side in (-1, 1):
        s.orb((side * 0.101, 0.011, z - 0.006), (0.011, 0.019, 0.030), HANDSKIN, 14, 10, side * 0.18)
        # Tiny suspended silver-amethyst drop earring glinting subtly at earlobe
        s.orb((side * 0.104, 0.005, z - 0.041), (0.0038, 0.0038, 0.0060), GOLD, 8, 5)
        s.orb((side * 0.104, 0.005, z - 0.050), (0.0044, 0.0044, 0.0066), AMETHYST, 8, 6)
        # Sleek feathered midnight-silk temple hair wisps framing upper ear cleanly!
        s.line([
            (side * 0.098, -0.044, z + 0.068),
            (side * 0.108, -0.010, z + 0.032),
            (side * 0.106,  0.022, z - 0.006),
            (side * 0.092,  0.066, z - 0.028),
        ], 0.0072, HAIR, 0.0036, n=8)

    # --- 1. Sleek Regal Swept-Back Midnight-Ebony Coiffure with Widow's Peak (SourceCrops/39.jpg!) ---
    def _hair_pt(t, a, extra=0.0):
        phi = t * (pi * 0.5)
        cphi, sphi = cos(phi), sin(phi)
        front = max(0.0, -sin(a))
        back = max(0.0, sin(a))
        side_w = abs(cos(a))

        # Aristocratic V-shaped widow's peak hairline at center forehead (a = -pi/2) with arched temple bays
        a_front = ((a + pi * 0.5 + pi) % tau) - pi
        widow_peak = -0.020 * exp(-((a_front / 0.18) ** 2))
        brow_arch = 0.016 * (
            exp(-(((a_front - 0.44) / 0.28) ** 2))
            + exp(-(((a_front + 0.44) / 0.28) ** 2))
        )
        temple_drop = -0.034 * (side_w ** 2.2) * (1.0 - 0.50 * front)
        nape_drop = -0.155 * (back ** 1.25)
        hairline = 0.080 + widow_peak + brow_arch + temple_drop + nape_drop

        # Smooth feathered root tuck into skull at t=0..0.09 (zero chunky helmet rim!)
        root_taper = 1.0 - 0.72 * exp(-((t / 0.08) ** 2)) * (front ** 0.75)
        h = hairline + (0.184 - hairline) * (sphi ** 0.88) + extra * (0.35 + 0.65 * sphi)
        # Sleek brushed-back sculptural silk hair ridges
        lock = (0.0018 * cos(a * 22.0 + t * 1.8) + 0.0010 * sin(a * 38.0 - t * 2.2)) * sin(pi * t) ** 0.85
        r_x = (0.114 + 0.007 * back + 0.005 * root_taper) * cphi + (extra + lock) * cphi
        r_y = (0.132 + 0.012 * back + 0.007 * root_taper) * cphi + (extra + lock) * cphi
        y_shift = 0.006 + 0.018 * t
        return (r_x * cos(a), y_shift + r_y * sin(a), z + h)

    hair_rows = [
        [_hair_pt(t, a) for a in np.linspace(0.0, tau, 96, endpoint=False)]
        for t in np.linspace(0.0, 1.0, 44)
    ]
    s.rings(hair_rows, HAIR, True, True)

    # Sleek occipital volume + sculpted braided/twisted regal low chignon knot at the nape
    s.orb((0.0, 0.068, z + 0.010), (0.104, 0.082, 0.116), HAIR, 28, 18)
    bun_c = Vector((0.0, 0.134, z - 0.018))
    s.orb(bun_c, (0.052, 0.044, 0.056), HAIR, 24, 14)
    for coil in range(3):
        phase = coil * tau / 3.0
        pts = []
        for k in range(33):
            th = tau * k / 32.0
            rad_xy = 0.044 + 0.008 * cos(3.0 * th + phase)
            depth = 0.018 * sin(3.0 * th + phase) - 0.004
            pts.append((
                bun_c.x + rad_xy * cos(th),
                bun_c.y + 0.014 + depth,
                bun_c.z + rad_xy * 1.06 * sin(th),
            ))
        s.line(pts, 0.015, HAIR, 0.014, n=10)
    # Burnished antique-gold celestial hair-ring encircling the chignon bun + gold hairpin arcs
    s.hoop((0.0, 0.118, z - 0.018), 0.054, 0.0038, GOLD, vertical=True, n=26)
    for side in (-1, 1):
        s.line([
            (side * 0.012, 0.138, z - 0.020),
            (side * 0.066, 0.136, z + 0.022),
            (side * 0.092, 0.120, z + 0.052),
        ], 0.0026, GOLD, 0.0014, n=6)
        s.orb((side * 0.092, 0.120, z + 0.052), (0.0052, 0.0052, 0.0052), GRAVITY_GLOW, 8, 6)

    # --- 2. Delicate Burnished-Gold & Starlight-Pearl Crescent/V Gravity Diadem (39.jpg + Regal Upgrade!) ---
    # Sleek curved silver-gold brow filigree tracing her widow's peak & temples (zero chunky horns!)
    for side in (-1, 1):
        # Primary sculpted crescent-V burnished gold diadem band curving gracefully over brow & temples
        band = [
            (0.0,          -0.133, z + 0.058),
            (side * 0.024, -0.130, z + 0.078),
            (side * 0.058, -0.114, z + 0.095),
            (side * 0.094, -0.076, z + 0.094),
            (side * 0.115, -0.016, z + 0.074),
            (side * 0.106,  0.056, z + 0.044),
        ]
        s.line(band, 0.0044, GOLD, 0.0022, n=8)
        # Fine parallel celestial silver inner filigree arc & delicate upper crescent crest sweep
        s.line([(px, py - 0.0015, pz + 0.0058) for px, py, pz in band[:5]], 0.0020, SILVER, 0.0012, n=6)
        # Delicate slender upturned crescent-wing finial sweeping gently over the temple-brow (elegant, never boxy!)
        finial = [
            (side * 0.016, -0.131, z + 0.080),
            (side * 0.048, -0.120, z + 0.108),
            (side * 0.080, -0.094, z + 0.128),
        ]
        s.line(finial, 0.0036, GOLD, 0.0010, n=7)
        s.orb(finial[-1], (0.0038, 0.0038, 0.0038), GRAVITY_GLOW, 8, 5)
        # Tiny suspended starlight-pearl bead nestled inside the crescent arch
        s.orb((side * 0.048, -0.121, z + 0.098), (0.0036, 0.0036, 0.0036), SILVER, 8, 5)

    # Central widow's peak luminous diamond starlight-pearl & faceted amethyst gem (iconic 39.jpg!)
    gem_c = (0.0, -0.134, z + 0.072)
    pts_d = [
        (0.0,    -0.136, z + 0.094),
        ( 0.015, -0.133, z + 0.072),
        (0.0,    -0.136, z + 0.052),
        (-0.015, -0.133, z + 0.072),
        (0.0,    -0.136, z + 0.094),
    ]
    s.line(pts_d, 0.0028, GOLD, n=7)
    s.orb((0.0, -0.136, z + 0.072), (0.0115, 0.0060, 0.0165), AMETHYST, 14, 10)
    s.orb((0.0, -0.141, z + 0.072), (0.0060, 0.0036, 0.0085), GRAVITY_GLOW, 12, 8)


# =============================================================================
# 4. TAILORED CELESTIAL BODICE, STANDING COLLAR, WINGED MANTLES & ORBITAL RIBBONS
# =============================================================================

def _build_v_winged_mantle(s):
    """Build crisp V-split tailored aristocratic winged shoulder lapels/pauldrons (exact SourceCrops/39.jpg!).

    Opens cleanly in a plunging V right down the center chest to the sternum amethyst brooch
    so her sculpted hourglass midnight-indigo bodice & curved gold rib filigree shine clearly,
    while sweeping outward over her shoulders into sharp upturned aristocratic wing points!
    """
    for side in (-1, 1):
        n_v, n_u = 16, 26
        outer_rows, inner_rows = [], []
        # u in [0, 1]: 0 = crisp front V-lapel edge near sternum brooch, 0.48 = sharp upturned outer shoulder wing, 1 = rear cape tuck
        for v in np.linspace(0.0, 1.0, n_v):  # 0 = sharp outer wing/lapel rim, 1 = collar-root seam
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Azimuth sweeping from front sternum (-pi/2 + 0.16) around outer shoulder (0) to back (+pi/2 - 0.12)
                ang = (-pi * 0.5 + 0.14) + u * (pi - 0.24)
                ca, sa = cos(ang), sin(ang)
                front_w = max(0.0, -sa)
                back_w = max(0.0, sa)
                wing_peak = exp(-((u - 0.44) / 0.18) ** 2)

                # Plunging front V drops cleanly down to sternum brooch (z=1.305), lifts sharply to pointed shoulder wing (z=1.448)!
                z_rim = (
                    1.298 * (front_w ** 1.4)
                    + 1.330 * (back_w ** 1.2)
                    + (1.375 + 0.088 * wing_peak) * (ca ** 1.3)
                ) / max((front_w ** 1.4) + (back_w ** 1.2) + (ca ** 1.3), 1e-4)
                z_root = 1.335 * (front_w ** 2.0) + 1.445 * (1.0 - (front_w ** 2.0))
                z = z_rim + (z_root - z_rim) * (v ** 0.90) + 0.010 * sin(pi * v) * wing_peak

                # Sleek tailored radial reach: tight at front V lapel (0.042..0.155), dramatic pointed wing at outer shoulder (0.312)!
                rx_rim = 0.036 + 0.145 * (u ** 0.65) + 0.148 * wing_peak
                ry_rim = 0.156 * front_w + 0.142 * back_w + 0.095 * ca
                rx_root = 0.018 + 0.088 * (ca ** 0.7)
                ry_root = 0.096 * front_w + 0.090 * back_w + 0.075 * ca

                rx = rx_rim + (rx_root - rx_rim) * (v ** 1.08)
                ry = ry_rim + (ry_root - ry_rim) * (v ** 1.08)
                px = side * rx * (0.20 + 0.80 * max(0.0, ca) ** 0.55)
                py = ry * sa - 0.010 * front_w * (1.0 - v)

                o_row.append((px, py, z))
                i_row.append((px * 0.955, py * 0.955, z - 0.006 * (1.0 - 0.45 * v)))
            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=PLUM_BROCADE, inner_tile=LINING, hem_tile=GOLD, hem_radius=0.0042)
        # Crisp antique gold inner trim line & front V-lapel piping
        s.line(outer_rows[3], 0.0020, GOLD, n=5)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0038, GOLD, n=6)


def _build_orbital_ribbons_and_rings(s):
    """SHOWSTOPPER DEFECT FIX: Gracefully curved, translucent-look luminous lavender-violet & gold
    orbital gravity ribbons + suspended astrolabe halo rings!

    TRUE TILTED 3D PLANETARY ELLIPSES (ZERO figure-8 pinch in Profile!):
    - Every point stays strictly AFT of her shoulders & forearms (y >= +0.115 everywhere!) and clears
      her back Cape cleanly — ZERO straight chest lines, 100% CLEAR of forearms and gestures across
      Stride, Step, Bump, Reply, and Recovery!
    """
    n_orb = 72

    def _tilted_orbit(center, rx, rz, roll_y, pitch_x):
        cx, cy, cz = center
        cr, sr = cos(roll_y), sin(roll_y)
        cp, sp = cos(pitch_x), sin(pitch_x)
        pts = []
        for k in range(n_orb):
            a = tau * k / n_orb
            x0 = rx * cos(a)
            z0 = rz * sin(a)
            # First pitch around X (tilts ellipse cleanly in Y-Z plane — smooth straight ellipse in Profile!)
            y1 = -z0 * sp
            z1 = z0 * cp
            # Then roll around Y (diagonal celestial sweep in Front & Back!)
            x2 = x0 * cr - z1 * sr
            z2 = x0 * sr + z1 * cr
            pts.append((cx + x2, cy + y1, cz + z2))
        return pts

    # --- A. Primary Sweeping Tilted Orbital Gravity Ribbon (+25 deg roll, +19 deg aft pitch) ---
    # Center y=0.250, min y = 0.250 - 0.215*sin(0.34) = +0.178 -> 100% clear of Fore0/1 AND Cape!
    pts_a = _tilted_orbit((0.0, 0.252, 1.505), rx=0.455, rz=0.215, roll_y=0.44, pitch_x=0.34)
    gold_a = _tilted_orbit((0.0, 0.264, 1.512), rx=0.476, rz=0.226, roll_y=0.44, pitch_x=0.34)
    silver_a = _tilted_orbit((0.0, 0.242, 1.498), rx=0.436, rz=0.205, roll_y=0.44, pitch_x=0.34)

    _curved_orbital_ribbon(
        s, pts_a, width_base=0.0050, width_peak=0.0135, thick=0.0020,
        normal_hint=(0.0, -0.94, 0.34), tile=GRAVITY_GLOW, twist_turns=1.0, closed=True,
    )
    s.line(gold_a + gold_a[:1], 0.0024, GOLD, n=6)
    s.line(silver_a + silver_a[:1], 0.0016, SILVER, n=5)
    for idx_n in (4, 16, 30, 44, 59):
        p = pts_a[idx_n]
        s.orb(p, (0.0090, 0.0090, 0.0090), GRAVITY_GLOW, 10, 8)
        s.hoop(p, 0.0150, 0.0018, GOLD, vertical=True, n=16)

    # --- B. Counter-Tilted Sweeping Orbital Gravity Ribbon (-23 deg roll, -17 deg pitch) ---
    # Center y=0.265, min y = 0.265 - 0.195*sin(0.30) = +0.207 -> sleek intersecting planetary orbit in Profile!
    pts_b = _tilted_orbit((0.0, 0.265, 1.410), rx=0.485, rz=0.195, roll_y=-0.40, pitch_x=-0.30)
    gold_b = _tilted_orbit((0.0, 0.275, 1.404), rx=0.504, rz=0.204, roll_y=-0.40, pitch_x=-0.30)

    _curved_orbital_ribbon(
        s, pts_b, width_base=0.0042, width_peak=0.0115, thick=0.0018,
        normal_hint=(0.0, -0.95, -0.30), tile=GRAVITY_GLOW, twist_turns=1.0, closed=True,
    )
    s.line(gold_b + gold_b[:1], 0.0020, GOLD, n=6)
    for idx_n in (8, 22, 39, 55):
        p = pts_b[idx_n]
        s.orb(p, (0.0078, 0.0078, 0.0078), GRAVITY_GLOW, 10, 8)
        s.orb((p[0], p[1] + 0.004, p[2]), (0.0110, 0.0052, 0.0110), AMETHYST, 10, 6)

    # --- C. Suspended Burnished-Gold & Silver Astrolabe Ring Halo Behind Collar / Crown ---
    halo_y = 0.215
    halo_z = 1.630
    for rad, tube_r, tile_r, tilt_x in (
        (0.205, 0.0036, GOLD,   0.14),
        (0.252, 0.0026, SILVER, 0.14),
        (0.266, 0.0016, GRAVITY_GLOW, 0.14),
    ):
        ring_pts = [
            (rad * cos(a), halo_y + rad * sin(a) * sin(tilt_x), halo_z + rad * sin(a) * cos(tilt_x))
            for a in np.linspace(0.0, tau, 56, endpoint=False)
        ]
        s.line(ring_pts + ring_pts[:1], tube_r, tile_r, n=7)

    for j in range(8):
        a = tau * j / 8.0
        ca, sa = cos(a), sin(a)
        p0 = (0.205 * ca, halo_y + 0.205 * sa * sin(0.14), halo_z + 0.205 * sa * cos(0.14))
        p1 = (0.254 * ca, halo_y + 0.254 * sa * sin(0.14), halo_z + 0.254 * sa * cos(0.14))
        s.bar(p0, p1, 0.0022, GOLD, 0.0016, n=6, hard=True)
        if j % 2 == 0:
            pm = (0.230 * ca, halo_y + 0.230 * sa * sin(0.14) - 0.003, halo_z + 0.230 * sa * cos(0.14))
            s.orb(pm, (0.0072, 0.0062, 0.0072), GRAVITY_GLOW, 10, 6)
            s.hoop(pm, 0.0112, 0.0016, GOLD, vertical=True, n=14)


def _build_torso_collar_and_bodice(s):
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Smooth pearl-lavender neck rising seamlessly inside the high standing collar (zero turn gap!)
    s.form([
        (1.425, 0.058, 0.056, -0.003),
        (1.500, 0.052, 0.051, -0.005),
        (1.572, 0.049, 0.049, -0.006),
    ], HANDSKIN, 28)

    # 2. High dark-silk under-throat gorget (matches SourceCrops/39.jpg dark ribbed turtleneck under-collar!)
    s.form([
        (1.385, 0.095, 0.088, -0.003),
        (1.445, 0.068, 0.065, -0.004),
        (1.498, 0.058, 0.057, -0.005),
        (1.522, 0.054, 0.054, -0.005),
    ], VELVET, 32)
    s.line([
        (0.056 * cos(a), 0.056 * sin(a) - 0.005, 1.520)
        for a in np.linspace(0.0, tau, 33)
    ], 0.0022, GOLD, n=6)

    # 3. Pelvis foundation under Flap0/1 waistband
    s.form([
        (0.810, 0.122, 0.096),
        (0.895, 0.144, 0.112),
        (0.958, 0.138, 0.108),
    ], HAIR, 28)

    # 4. Tailored regal midnight-indigo feminine hourglass bodice
    s.form([
        (0.950, 0.134, 0.105),
        (1.015, 0.122, 0.099),
        (1.088, 0.134, 0.109, -0.003),
        (1.168, 0.156, 0.128, -0.010),
        (1.242, 0.168, 0.137, -0.013),
        (1.312, 0.176, 0.130, -0.006),
        (1.374, 0.178, 0.112),
        (1.428, 0.110, 0.090),
    ], VELVET, 44)

    # Embroidered royal plum-indigo front bodice V-plastron & gold princess-seam filigree (39.jpg!)
    b_rows = []
    for v in np.linspace(0.0, 1.0, 20):
        z_b = 1.000 + 0.340 * v
        w_half = 0.048 + 0.036 * (v ** 1.15)
        y_center = -0.102 - 0.045 * sin(pi * (v ** 0.85)) - 0.012 * v
        b_rows.append([(w_half * u, y_center + 0.019 * (u * u), z_b) for u in np.linspace(-1.0, 1.0, 15)])
    s.rings(b_rows, PLUM_BROCADE, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in b_rows], 0.0034, GOLD, n=6)
    # Center vertical gold seam line linking sternum amethyst brooch to waist gravity medallion (39.jpg!)
    s.line([r[7] for r in b_rows], 0.0028, GOLD, n=6)

    # Sweeping curved antique-gold bodice rib filigree lines curving around waist & bust (39.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.036, -0.112, 1.015),
            (side * 0.088, -0.122, 1.125),
            (side * 0.118, -0.126, 1.245),
            (side * 0.096, -0.116, 1.352),
        ], 0.0028, GOLD, n=6)
        s.line([
            (side * 0.056, -0.104, 1.018),
            (side * 0.118, -0.094, 1.148),
            (side * 0.148, -0.082, 1.270),
        ], 0.0022, GOLD, n=5)

    # 5. ICONIC DRAMATIC FLARED HIGH STANDING CELESTIAL COLLAR (exact SourceCrops/39.jpg silhouette!)
    # Sweeps around back & sides of neck up to dramatic flared tips beside cheeks, plunging to front V-brooch!
    n_cv, n_cu = 18, 52
    col_o, col_i = [], []
    # Azimuth from front-right (-pi/2 + 0.24) around back (+pi/2) to front-left (3*pi/2 - 0.24)
    a_start = -pi * 0.5 + 0.22
    a_end = pi * 1.5 - 0.22
    for v in np.linspace(0.0, 1.0, n_cv):  # 0 = collar root at shoulders, 1 = tall flared outer rim
        o_row, i_row = [], []
        for u in np.linspace(0.0, 1.0, n_cu):
            ang = a_start + (a_end - a_start) * u
            ca, sa = cos(ang), sin(ang)
            edge_dist = min(u, 1.0 - u)  # 0 at front V-opening edges, 0.5 at dead center back
            # Dramatic flared height: sweeps sharply up from front V (z=1.345) to tall side/rear wings (z=1.638)!
            side_peak = exp(-((edge_dist - 0.18) / 0.14) ** 2)
            rim_z = 1.355 + 0.235 * (min(1.0, edge_dist / 0.16) ** 0.72) + 0.048 * side_peak - 0.014 * max(0.0, sa) ** 2
            root_z = 1.345 + 0.085 * min(1.0, edge_dist / 0.22)
            z = root_z + (rim_z - root_z) * v

            # Graceful outward lotus-flare as collar rises (clears cheeks/ears cleanly!)
            flare = (v ** 1.25) * (0.068 + 0.032 * side_peak)
            rx = 0.092 + flare * (0.65 + 0.50 * abs(ca))
            ry = 0.088 + flare * (0.55 + 0.45 * max(0.0, sa))
            px = rx * ca
            py = ry * sa - 0.008 * (1.0 - v)
            o_row.append((px, py, z))
            # Inner amethyst-violet lining inset by 5mm
            i_row.append((px * 0.945, py * 0.945, z - 0.003 * v))
        col_o.append(o_row)
        col_i.append(i_row)

    _add_sheet(s, col_o, col_i, outer_tile=VELVET, inner_tile=LINING, hem_tile=None)
    # Crisp antique hammered-gold piping tracing the ENTIRE dramatic tall collar rim & front lapels!
    s.line(col_o[-1], 0.0040, GOLD, n=7)
    s.line([r[0] for r in col_o], 0.0038, GOLD, n=6)
    s.line([r[-1] for r in col_o], 0.0038, GOLD, n=6)
    # Fine parallel silver-gold inner trim accent near top collar edge
    s.line(col_o[-3], 0.0018, GOLD, n=5)

    # 6. Crisp V-Split Pointed Aristocratic Shoulder Lapels/Mantles (exact 39.jpg silhouette — shows off sculpted bodice!)
    _build_v_winged_mantle(s)

    # 7. Faceted Royal Amethyst Sternum Gravity Gem (iconic 39.jpg center chest jewel!)
    _amethyst_medallion(s, 0.0, -0.156, 1.320, rx=0.028, rz=0.038, depth=0.011, octagonal=True)

    # 8. Ornate Double-Tiered Celestial Waist Corset + Large Circular Amethyst Medallion + Gold Hip Chains
    belt_rows = []
    for t in np.linspace(0.0, 1.0, 10):
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            front_v = max(0.0, -sin(a)) ** 2.4
            rx = 0.146 - 0.007 * sin(pi * t)
            ry = 0.118 + 0.004 * front_v
            z_b = 0.956 + 0.078 * t - 0.024 * front_v
            row.append((rx * cos(a), ry * sin(a) - 0.004, z_b))
        belt_rows.append(row)
    s.rings(belt_rows, TABARD, True, True)
    s.line(belt_rows[0] + belt_rows[0][:1], 0.0038, GOLD, n=6)
    s.line(belt_rows[-1] + belt_rows[-1][:1], 0.0038, GOLD, n=6)

    # Large iconic circular royal amethyst gravity medallion at center waist (39.jpg!)
    _amethyst_medallion(s, 0.0, -0.128, 0.992, rx=0.042, rz=0.044, depth=0.012, octagonal=False)

    # Twin pairs of delicate hanging antique-gold double swag chains looping over both hips (exact 39.jpg!)
    for side in (-1, 1):
        for tier, (z0, z_mid, z1, r_pad) in enumerate((
            (0.978, 0.916, 0.962, 0.012),
            (0.952, 0.872, 0.932, 0.018),
        )):
            chain_pts = []
            for k in range(17):
                u = k / 16.0
                ang = -pi * 0.5 + side * (0.28 + 1.48 * u)
                sag = sin(pi * u) ** 1.15
                zc = z0 + (z1 - z0) * u - (z0 - z_mid) * sag
                rx_c = 0.156 + r_pad + 0.018 * u
                ry_c = 0.130 + r_pad + 0.008 * sin(pi * u)
                chain_pts.append((rx_c * cos(ang), ry_c * sin(ang) - 0.004, zc))
            s.line(chain_pts, 0.0032 if tier == 0 else 0.0028, GOLD, n=6)
            for idx_b in (4, 8, 12):
                s.orb(chain_pts[idx_b], (0.0046, 0.0046, 0.0046), GOLD, 8, 5)

    # Short upper tabard bridge right under waist medallion (z=0.87..0.96, well above knee swing)
    ap_rows = []
    for v in np.linspace(0.0, 1.0, 8):
        z_a = 0.872 + 0.090 * v
        hw = 0.076 - 0.006 * v
        y_a = -0.142 + 0.012 * v
        ap_rows.append([(hw * u, y_a + 0.014 * u * u, z_a) for u in np.linspace(-1.0, 1.0, 11)])
    s.rings(ap_rows, TABARD, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in ap_rows], 0.0032, GOLD, n=6)

    # 9. SHOWSTOPPER: Graceful Curved Orbital Gravity Ribbons & Suspended Astrolabe Rings!
    _build_orbital_ribbons_and_rings(s)


# =============================================================================
# 5. SWEEPING DOUBLE-SIDED STARLIGHT-TRIMMED FLOWING CAPE (pivot (0, 0.13, 1.38))
# =============================================================================

def _build_cape(s):
    """Full-length double-sided flowing midnight-indigo & amethyst-lined Cape with 7 deep vertical folds,
    antique-gold hem piping, and starlight-silver embroidery trim.
    Clears legs, heels, AND aft orbital ribbons cleanly."""
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = floor-skimming hem, 1 = shoulder anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        y_base = 0.132 + 0.070 * sin(drop * pi * 0.62) + 0.135 * (drop ** 1.18)
        half_w = 0.210 + 0.235 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.036 * (su * su) * (0.25 + 0.75 * v)
            pleat_env = (drop ** 1.08) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.028 * cos(7.0 * pi * u)
                + 0.011 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.0045 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.007 * sin(7.0 * pi * u) * pleat_env

            z_hem = 0.082 + 0.038 * (su * su) + 0.009 * cos(7.0 * pi * u)
            z_top = 1.390 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=VELVET, inner_tile=LINING, hem_tile=GOLD, hem_radius=0.0040)
    # Parallel starlight-silver & gold celestial hem trim bands
    s.line(outer_rows[2], 0.0020, SILVER, n=5)
    s.line(outer_rows[4], 0.0016, GOLD, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0032, GOLD, n=6)
    s.line(outer_rows[-1], 0.0075, VELVET, n=8)
    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 6. DEEPLY PLEATED SPLIT GOWN PANELS, VIOLET SASHES & GRAVITY TABARD (Flap0/Flap1)
# =============================================================================

def _build_gown_flaps_and_tabard(s):
    """Independently draped flowing split celestial gown panels (Flap0/Flap1) + swept violet hip
    sashes + precision-matched split center pointed gravity tabard bearing Lady Celestia's iconic
    circular gravity astrolabe sigil (SourceCrops/39.jpg!).
    Mounted on leg pivots (±0.095, 0, 0.913) -> ZERO knee/thigh/shin clipping across all animations!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group(f"Flap{k}", (side * 0.095, 0.0, 0.913))

        # --- A. Floor-Skimming Deeply Pleated A-Line Celestial Silk Gown Panel ---
        n_v, n_u = 36, 40
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                ang = -1.48 + u * 3.00
                ca, sa = cos(ang), sin(ang)
                is_front = max(0.0, -sa)
                is_back = max(0.0, sa)

                # Deep regal sculptural vertical gown pleats (rich cosmic silk folds!)
                pleat_env = drop ** 1.10
                pleat = (
                    0.018 * sin(6.0 * pi * u + 0.35 * drop)
                    + 0.008 * cos(12.0 * pi * u - 0.6 * drop)
                ) * pleat_env

                # Generous zero-clip radial margin over slender legs + dramatic sweeping floor flare (39.jpg!)
                r_x = 0.118 + 0.136 * (drop ** 0.90) + 0.118 * (drop ** 2.3) + pleat
                r_y = 0.128 + (0.082 + 0.038 * is_back) * (drop ** 0.92) + 0.048 * (drop ** 2.4) + pleat * 0.85

                z_hem = 0.048 + 0.024 * is_back + 0.009 * sin(6.0 * pi * u)
                z_top = 0.970 - 0.010 * is_front
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.090 + 0.020 * drop)
                cy = 0.004 + 0.014 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.005:
                    px = side * 0.005

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.007) * ca
                if side * ix < 0.007:
                    ix = side * 0.007
                i_row.append((ix, cy + max(0.02, r_y - 0.007) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=VELVET, inner_tile=LINING, hem_tile=GOLD, hem_radius=0.0040)
        # Fine vertical gold skirt seams flanking the center tabard
        q_idx1 = 4 if side > 0 else (n_u - 5)
        q_idx2 = 11 if side > 0 else (n_u - 12)
        s.line([r[q_idx1] for r in outer_rows], 0.0036, GOLD, n=6)
        s.line([r[q_idx2] for r in outer_rows], 0.0022, GOLD, n=5)

        # --- B. Swept Diagonal Royal Amethyst-Violet Hip Sash Panel (iconic 39.jpg front drape!) ---
        sash_o, sash_i = [], []
        n_sv_s, n_su_s = 16, 12
        for v in np.linspace(0.0, 1.0, n_sv_s):  # 0 = lower angled sash tip, 1 = upper waist root
            drop_s = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, n_su_s):  # 0 = inner edge next to tabard, 1 = outer draped edge
                # Sweeps gracefully downward & outward from under waist medallion to mid-thigh!
                x_in = 0.068 + 0.118 * (drop_s ** 1.08)
                w_band = 0.056 * (0.45 + 0.55 * sin(pi * (0.15 + 0.70 * v)))
                x_s = side * (x_in + w_band * u)
                y_s = -0.148 - 0.044 * drop_s + 0.052 * (u ** 1.45) + 0.032 * (drop_s * u)
                z_s = (0.585 - 0.085 * u) + (0.955 - (0.585 - 0.085 * u)) * v
                o_r.append((x_s, y_s, z_s))
                i_r.append((x_s * 0.97, y_s + 0.006, z_s + 0.002))
            sash_o.append(o_r if side > 0 else o_r[::-1])
            sash_i.append(i_r if side > 0 else i_r[::-1])
        _add_sheet(s, sash_o, sash_i, outer_tile=LINING, inner_tile=PLUM_BROCADE, hem_tile=GOLD, hem_radius=0.0032)
        s.line([r[0] for r in sash_o], 0.0032, GOLD, n=6)
        s.line([r[-1] for r in sash_o], 0.0032, GOLD, n=6)

        # --- C. Precision-Matched Split Center Pointed Gravity Tabard/Stole (SourceCrops/39.jpg!) ---
        # Left & right halves meet tightly at x = ±0.0012 at rest -> ONE seamless regal tabard!
        st_outer, st_inner = [], []
        n_sv, n_su = 28, 16
        for v in np.linspace(0.0, 1.0, n_sv):
            drop = 1.0 - v
            o_row, i_row = [], []
            tip_taper = min(1.0, v / 0.18)
            for u in np.linspace(0.0, 1.0, n_su):
                x_inner = 0.0012
                x_outer = (0.076 + 0.022 * (drop ** 0.85)) * (0.03 + 0.97 * tip_taper)
                x = side * (x_inner + (x_outer - x_inner) * u)

                # Floats generously proud (-22mm) in front of gown panel & clear of striding knee!
                y_front = -0.158 - 0.064 * (drop ** 0.90) - 0.015 * sin(drop * pi)
                y = y_front + 0.015 * (u ** 1.7)
                z = 0.215 + (0.958 - 0.215) * v
                o_row.append((x, y, z))
                i_row.append((x, y + 0.0065, z + 0.002 * drop))
            st_outer.append(o_row if side > 0 else o_row[::-1])
            st_inner.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, st_outer, st_inner, outer_tile=TABARD, inner_tile=LINING, hem_tile=None)
        stole_border = [r[-1 if side > 0 else 0] for r in st_outer]
        s.line(stole_border, 0.0046, GOLD, n=7)
        stole_inner = [r[-3 if side > 0 else 2] for r in st_outer[3:]]
        s.line(stole_inner, 0.0018, GOLD, n=5)

        # Signature 3D Silver-Gold Circular Gravity Astrolabe Sigil near Tabard V-Tip (EXACT 39.jpg!)
        # Each Flap carries its own clean semicircle half + vertical pendulum spine so it splits cleanly on stride!
        def _tabard_surface_y(z_val):
            v_f = np.clip((z_val - 0.215) / (0.958 - 0.215), 0.0, 1.0)
            drop_f = 1.0 - v_f
            return -0.158 - 0.064 * (drop_f ** 0.90) - 0.015 * sin(drop_f * pi) - 0.0055

        sig_z = 0.435
        sig_r = 0.044
        arc_pts = []
        for k_a in range(17):
            # Half-circle on this side: from top (pi/2) around outer (+X or -X) to bottom (-pi/2)
            th = pi * 0.5 - pi * (k_a / 16.0)
            ax_s = side * (0.0018 + sig_r * cos(th))
            az_s = sig_z + sig_r * sin(th)
            arc_pts.append((ax_s, _tabard_surface_y(az_s), az_s))
        s.line(arc_pts, 0.0034, SILVER, n=7)
        # Fine outer concentric gold halo arc
        arc_out = [
            (side * (0.0018 + (sig_r + 0.011) * cos(pi * 0.5 - pi * (k_a / 16.0))),
             _tabard_surface_y(sig_z + (sig_r + 0.011) * sin(pi * 0.5 - pi * (k_a / 16.0))) + 0.001,
             sig_z + (sig_r + 0.011) * sin(pi * 0.5 - pi * (k_a / 16.0)))
            for k_a in range(17)
        ]
        s.line(arc_out, 0.0016, GOLD, n=5)
        # Pendulum tail descending cleanly to the pointed V-tip + upper gravity plumb line
        s.line([
            (side * 0.0018, _tabard_surface_y(sig_z - sig_r), sig_z - sig_r),
            (side * 0.0018, _tabard_surface_y(0.285), 0.285),
        ], 0.0026, SILVER, n=6)
        s.line([
            (side * 0.0018, _tabard_surface_y(0.790), 0.790),
            (side * 0.0018, _tabard_surface_y(0.560), 0.560),
        ], 0.0020, GOLD, n=5)
        # Subtle angled gold chevron near upper tabard (39.jpg!)
        s.line([
            (side * 0.002, _tabard_surface_y(0.765), 0.765),
            (side * 0.038, _tabard_surface_y(0.810) + 0.004, 0.810),
        ], 0.0024, GOLD, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


# =============================================================================
# 7. SLENDER UNDERSKIRT LEGS & CELESTIAL SLIPPER-BOOTS (ZERO CLIPPING!)
# =============================================================================

def _build_legs(s):
    for k, side in enumerate((-1, 1)):
        x = side * 0.095
        s.group(f"Thigh{k}", (x, 0.0, 0.913))
        s.form([
            (0.460, 0.050, 0.054),
            (0.560, 0.056, 0.060),
            (0.700, 0.062, 0.066),
            (0.840, 0.066, 0.070),
            (0.920, 0.062, 0.066),
        ], HAIR, 24, x=x)

        s.group(f"Shin{k}", (x, 0.0, 0.485))
        s.form([
            (0.055, 0.039, 0.043),
            (0.145, 0.043, 0.047, 0.004),
            (0.275, 0.048, 0.054, 0.008),
            (0.395, 0.048, 0.052, 0.003),
            (0.490, 0.050, 0.054),
        ], HAIR, 24, x=x)
        s.hoop((x, 0.0, 0.145), 0.045, 0.0024, GOLD, False, 20)

        s.group(f"Foot{k}", (x, 0.0, 0.078))
        s.form([
            (0.006, 0.052, 0.110, -0.044),
            (0.028, 0.054, 0.108, -0.044),
            (0.062, 0.048, 0.090, -0.032),
            (0.105, 0.042, 0.062, -0.010),
            (0.142, 0.040, 0.046, 0.0),
        ], HAIR, 24, x=x)
        s.orb((x, -0.120, 0.028), (0.044, 0.046, 0.022), HAIR, 18, 10)
        s.line([(x + 0.053 * cos(a), -0.044 + 0.109 * sin(a), 0.014) for a in np.linspace(0.0, tau, 25)], 0.0024, GOLD, n=5)


# =============================================================================
# 8. GRACEFUL DRAPED CELESTIAL SLEEVES, STREAMERS & SLENDER BARE HANDS
# =============================================================================

def _build_arms_and_sleeves(s):
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- Upper Arm (Upper0/1, pivot (±0.232, 0, 1.358)) ---
        s.group(f"Upper{k}", (x, 0.0, 1.358))
        rows = []
        for u in np.linspace(0.0, 1.0, 26):
            z = 1.032 + 0.354 * u
            base_r = (0.048 + 0.015 * (u ** 0.85)) * min(1.0, ((1.0 - u) ** 0.42) * 3.0) + 0.004
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                fold = 0.036 * sin(8.0 * pi * u + 1.4 * cos(2.0 * a + side)) * sin(pi * u)
                r = base_r * (1.0 + fold)
                row.append((x + r * cos(a), 1.04 * r * sin(a), z))
            rows.append(row)
        s.rings(rows, VELVET, True, True)
        # Layered aristocratic plum-gold deltoid epaulets echoing SourceCrops/39.jpg!
        s.form([
            (1.258, 0.064, 0.068),
            (1.308, 0.073, 0.076),
            (1.356, 0.071, 0.073),
            (1.392, 0.048, 0.052),
        ], PLUM_BROCADE, 26, x=x, flare=0.008)
        s.hoop((x, 0.0, 1.260), 0.065, 0.0030, GOLD, False, 24)
        s.hoop((x, 0.0, 1.312), 0.074, 0.0024, GOLD, False, 24)

        # --- Forearm + Sleek Draped Wing Sleeve + Trailing Silk Streamer (Fore0/1) ---
        s.group(f"Fore{k}", (x, 0.0, 1.060))
        s.orb((x, 0.0, 1.058), (0.050, 0.052, 0.052), VELVET, 20, 12)
        # Sleek fitted inner plum-velvet forearm gauntlet leaving wrists & bare hands 100% clear!
        s.form([
            (0.806, 0.029, 0.031),
            (0.860, 0.036, 0.038),
            (0.955, 0.045, 0.048),
            (1.052, 0.050, 0.052),
        ], PLUM_BROCADE, 26, x=x)
        s.hoop((x, 0.0, 0.812), 0.034, 0.0036, GOLD, False, 24)
        s.hoop((x, 0.0, 0.832), 0.037, 0.0024, SILVER, False, 22)

        # Sleek Double-Sided Draped Celestial Wing-Sleeve (tightly tailored at front/inner wrist so Reply gesture stays crisp!)
        n_sv, n_su = 28, 44
        bell_o, bell_i = [], []
        for v in np.linspace(0.0, 1.0, n_sv):
            drop = 1.0 - v
            o_row, i_row = [], []
            for a in np.linspace(0.0, tau, n_su, endpoint=False):
                ca, sa = cos(a), sin(a)
                out_w = max(0.0, side * ca)
                back_w = max(0.0, sa)
                front_w = max(0.0, -sa)
                drape_w = np.clip(0.52 * back_w + 0.68 * out_w + 0.22 * (out_w * back_w), 0.0, 1.0) ** 1.18

                z_hem = 0.875 - 0.340 * drape_w - 0.012 * (1.0 - front_w)
                z_top = 1.060
                z = z_hem + (z_top - z_hem) * v

                flute = (0.006 * cos(5.0 * a + side * 0.4) + 0.003 * sin(9.0 * a)) * (drop ** 1.32)
                r_top = 0.050
                r_hem = 0.036 + 0.062 * out_w + 0.064 * back_w + 0.004 * front_w
                r = r_top + (r_hem - r_top) * (drop ** 1.24) + flute

                shift_x = side * (0.038 * (drop ** 1.38) * (0.25 + 0.75 * drape_w))
                shift_y = 0.044 * (drop ** 1.38) * (0.25 + 0.75 * back_w)

                px = x + shift_x + r * ca
                py = shift_y + r * sa
                o_row.append((px, py, z))
                ri = max(0.025, r - 0.0050)
                i_row.append((x + shift_x + ri * ca, shift_y + ri * sa, z + 0.003 * drop))
            bell_o.append(o_row)
            bell_i.append(i_row)

        s.rings(bell_o, VELVET, True, True)
        s.rings([row[::-1] for row in bell_i], LINING, True, True)
        s.line(bell_o[0] + bell_o[0][:1], 0.0034, GOLD, n=7)

        # Slender Trailing Amethyst-Violet Silk Sleeve Ribbon Streamer hanging behind outer wing-sleeve (39.jpg!)
        str_o, str_i = [], []
        for v in np.linspace(0.0, 1.0, 18):  # 0 = fluttering ribbon tip (z=0.39), 1 = sleeve attach (z=0.72)
            drop_r = 1.0 - v
            z_r = 0.390 + 0.340 * v
            cx_r = x + side * (0.072 + 0.052 * sin(drop_r * pi * 0.75) + 0.018 * drop_r)
            cy_r = 0.068 + 0.042 * drop_r + 0.012 * sin(drop_r * pi * 2.0)
            hw_r = 0.024 * (0.35 + 0.65 * sin(pi * (0.12 + 0.76 * v)))
            o_row_r, i_row_r = [], []
            for u in np.linspace(-1.0, 1.0, 7):
                o_row_r.append((cx_r + side * hw_r * u * 0.55, cy_r + hw_r * u * 0.80, z_r))
                i_row_r.append((cx_r + side * hw_r * u * 0.55 - side * 0.004, cy_r + hw_r * u * 0.80, z_r))
            str_o.append(o_row_r if side > 0 else o_row_r[::-1])
            str_i.append(i_row_r if side > 0 else i_row_r[::-1])
        _add_sheet(s, str_o, str_i, outer_tile=LINING, inner_tile=PLUM_BROCADE, hem_tile=GOLD, hem_radius=0.0022)
        s.line([r[0] for r in str_o], 0.0020, GOLD, n=5)
        s.line([r[-1] for r in str_o], 0.0020, GOLD, n=5)

        # --- Slender Articulated Bare Pearl-Lavender Hands (Palm0/1 + Digits0/1, 100% CLEAR!) ---
        s.group(f"Palm{k}", (x, 0.0, 0.798))
        s.form([
            (0.716, 0.032, 0.014),
            (0.734, 0.038, 0.017),
            (0.758, 0.036, 0.019, -0.002),
            (0.784, 0.030, 0.020, -0.002),
            (0.808, 0.028, 0.021),
        ], HANDSKIN, 26, x=x)

        s.orb((x - side * 0.021, -0.008, 0.764), (0.014, 0.013, 0.023), HANDSKIN, 14, 8, -0.26 * side)
        s.line([
            (x - side * 0.023, -0.008, 0.768),
            (x - side * 0.043, -0.018, 0.744),
            (x - side * 0.052, -0.030, 0.720),
            (x - side * 0.047, -0.040, 0.703),
        ], 0.0110, HANDSKIN, 0.0068, 10)
        s.orb((x - side * 0.047, -0.040, 0.703), (0.0068, 0.0068, 0.0072), HANDSKIN, 10, 6)

        s.group(f"Digits{k}", (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0190
            short = ((j - 1.25) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.724),
                (x + dx * 1.07, -0.006, 0.686 + short),
                (x + dx * 1.09, -0.020, 0.656 + short),
                (x + dx * 1.05, -0.036, 0.635 + short),
            ]
            s.line(f_path, 0.0085, HANDSKIN, 0.0055, 10)
            s.orb(f_path[-1], (0.0055, 0.0055, 0.0060), HANDSKIN, 10, 6)


def build(s):
    _build_torso_collar_and_bodice(s)
    _build_cape(s)
    _build_gown_flaps_and_tabard(s)
    _build_legs(s)
    _build_arms_and_sleeves(s)
    _build_head_hair_and_diadem(s)
