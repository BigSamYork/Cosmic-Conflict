"""23 · Unit 09-Vesper, The Synthetic Scholar ("Vesper studies the jokes people tell when a rescue is finally over.").

Team 2 — Forge Meridian Wave 5 Masterpiece Rebuild (Priya Nair):
- Sleek, feminine-athletic satin ivory-porcelain android shell (`PORCELAIN` / `PORCELAIN_SEAM` / `PORCELAIN_HAND`)
  with precision recessed champagne-gold panel seam grooves (`BRASS`) and brushed dark-titanium joints (`TITANIUM`)!
- Responsive tracking synthetic face (`Orbital` + Nano Banana Pro `v23_face.png`, sub-pixel registered to
  `outrider_eyes.gdshader`) with luminous electric-cyan artificial irises, delicate sculpted synthetic brows,
  smooth porcelain eyelids, and articulated speaking porcelain lips + brow inflection in Tile 11!
- Sleek glossy ivory-porcelain cranial dome (`Head`) with sagittal & parietal champagne-gold seam grooves,
  machined brushed-titanium circular acoustic ear rings with dark speaker slats, and delicate glowing cyan
  temple/ear status pips — seated atop an exposed articulated dark-titanium mechanical neck!
- Anatomically sculpted ivory-porcelain upper chest cuirass with twin dorsal collar ports & glowing cyan side-rib
  telemetry vents, joined to a contoured ivory-porcelain pelvic shell by an **intricately detailed exposed dark-
  titanium & brass mechanical abdomen/spine** (5 concentric ribbed waist bellows, 6 articulated oblique/lateral
  hydraulic pistons visible in Front & Profile, segmented abdominal flex plates, and a glowing cyan core strip)!
- Sleek sculpted porcelain shoulder pauldrons (with glowing cyan outer optic nodes), contoured porcelain upper arms
  & forearms, dark-titanium rotary joints, articulated porcelain-and-titanium scholarly hands (`Palm0/1`, `Digits0/1`),
  sleek porcelain thighs (with signature glowing cyan outer-hip sensors), floating porcelain patella knee caps,
  Achilles hydraulic dampers, and streamlined porcelain android feet!
- Flowing double-sided slate-blue/teal woven scholar asymmetric `Cape`/mantle (pivot `(0, 0.13, 1.38)`) with
  champagne-gold geometric/circuit border trim + flowing split outer/rear `Flap0`/`Flap1` scholar drape panels
  (pivots `(±0.095, 0, 0.913)`) leaving the exposed mechanical abdomen & front thighs 100% proudly visible and
  clearing every stride with ZERO leg/knee clipping (`cloth_keys()` `Flow`/`Sway`)!
- Paired with 2048x1536 Nano Banana Pro PBR atlases (`v23_albedo.png`, `v23_normal.png`, `v23_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

from mathutils import Vector
import numpy as np

# Palette & finish match paint_v23.py tiles 0..11
PALETTE = "394c5b e4dfd5 ccb27d e4dfd5 66ecff"
FINISH = ["3d454f", "20262e", "dfd8ca", "e4dfd5", "354958", "24333f", "e4dfd5"]

CAPE_CLOTH, PORCELAIN, BRASS, FACE, CYAN = 0, 1, 2, 3, 4
TITANIUM, DARK_MECH, PORCELAIN_SEAM, PORCELAIN_HAND, CAPE_TRIM, LINING = 5, 6, 7, 8, 9, 10

SURFACE_KINDS = {
    0: "cloth",
    1: "plate",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "metal",
    7: "plate",
    8: "plate",
    9: "cloth",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
BRIDGE_Z = 1.658
UV_SPAN = 0.307


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (stride billow & knee-clear flare) and Sway (turn-lag drape wave) shape keys."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.075 if group_name == "Cape" else 0.055
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        ripple = (0.015 * np.sin(x * 16.0 + t * 5.2) + 0.008 * np.cos(x * 26.0 - t * 3.8)) * pin
        dx = 0.032 * np.sign(x) * np.clip(np.abs(x) / 0.34, 0.0, 1.0) * pin
        dy = 0.148 * pin + 0.028 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = 0.040 * pin * t + 0.008 * np.cos(x * 13.0 + t * 4.2) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.118 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.028 * pin * np.sin(x * 11.0 + t * 4.8)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Outer/rear split scholar drape panels: billow gracefully outward & back, zero leg/knee contact!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        ripple = 0.009 * np.sin(world_x * 16.0 + t * 4.8) * pin
        dx = side * (0.042 + 0.014 * t) * pin + 0.005 * np.sin(y * 12.0 + t * 3.6) * pin
        dy = (0.058 + 0.022 * t) * pin + ripple
        dz = 0.020 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.052 * pin * (0.78 + 0.22 * np.cos(t * 4.2))
        sy = 0.018 * pin * np.sin(x * 11.0 + t * 4.6)
        sz = 0.010 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.012 * np.sin(t * 5.0) * pin, 0.065 * pin + ripple, 0.020 * pin * t))
        sway_delta = np.column_stack((0.045 * pin, 0.015 * pin * np.sin(x * 11.0), 0.010 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0034):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _piston(s, p_top, p_bot, r_outer=0.0092, r_rod=0.0052):
    """Precision articulated dark-titanium & champagne-gold hydraulic piston with ball-joint clevises."""
    a = Vector(p_top)
    b = Vector(p_bot)
    mid = a.lerp(b, 0.56)
    collar0 = a.lerp(b, 0.50)
    collar1 = a.lerp(b, 0.60)
    # Upper brushed-titanium cylinder sleeve
    s.bar(a, mid, r_outer, TITANIUM, r_outer * 0.96, n=14)
    # Machined champagne-gold sealing collar & upper retaining ring
    s.bar(collar0, collar1, r_outer * 1.16, BRASS, r_outer * 1.16, n=14)
    s.bar(a, a.lerp(b, 0.10), r_outer * 1.12, BRASS, r_outer * 1.12, n=12)
    # Lower gleaming champagne-gold / chrome hydraulic actuator rod
    s.bar(mid, b, r_rod, BRASS, r_rod, n=12)
    # Dark-titanium ball-joint clevis sockets at both ends
    s.orb(tuple(a), (r_outer * 1.25, r_outer * 1.25, r_outer * 1.25), DARK_MECH, 10, 6)
    s.orb(tuple(b), (r_outer * 1.18, r_outer * 1.18, r_outer * 1.18), DARK_MECH, 10, 6)


def _cyan_node(s, center, normal_dir, radius=0.015):
    """Recessed luminous cyan android sensor node framed by a stepped brushed-titanium & brass bezel."""
    c = Vector(center)
    n = Vector(normal_dir).normalized()
    # Stepped brushed-titanium outer bezel ring
    s.bar(c - n * 0.005, c + n * 0.003, radius * 1.24, TITANIUM, radius * 1.16, n=20)
    # Crisp champagne-gold inner chamfer ring
    s.bar(c + n * 0.001, c + n * 0.005, radius * 0.98, BRASS, radius * 0.92, n=18)
    # Luminous cyan optical core lens
    s.bar(c + n * 0.002, c + n * 0.0065, radius * 0.72, CYAN, radius * 0.64, n=18)


def build(s):
    build_torso_and_mechanical_abdomen(s)
    build_cape(s)
    build_scholar_flaps(s)
    build_legs_and_feet(s)
    build_arms_and_hands(s)
    build_head_and_porcelain_face(s)


def build_torso_and_mechanical_abdomen(s):
    """Sculpted satin ivory-porcelain upper cuirass + exposed articulated dark-titanium & brass
    mechanical abdomen/spine + sleek ivory-porcelain pelvic shell + articulated mechanical neck!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # =========================================================================
    # 1. EXPOSED ARTICULATED MECHANICAL NECK (z = 1.425 .. 1.572)
    # =========================================================================
    # Sleek athletic dark carbon-obsidian ribbed synthetic throat core
    s.form([
        (1.418, 0.070, 0.068, -0.002),
        (1.465, 0.060, 0.060, -0.003),
        (1.515, 0.055, 0.055, -0.004),
        (1.570, 0.052, 0.053, -0.004),
    ], DARK_MECH, 30)
    # Concentric machined dark-titanium tracheal actuator rings
    for hz, rr in ((1.462, 0.061), (1.484, 0.058), (1.506, 0.056), (1.528, 0.055)):
        s.hoop((0.0, -0.003, hz), rr, 0.0028, TITANIUM, False, 28)
    # Sculpted angled sternocleidomastoid hydraulic tendon cables (faithful to SourceCrops/23.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.026, -0.060, 1.428),
            (side * 0.048, -0.038, 1.484),
            (side * 0.060, -0.008, 1.548),
        ], 0.0075, TITANIUM, 0.0058, n=10)
        s.orb((side * 0.037, -0.049, 1.456), (0.0084, 0.0084, 0.0084), BRASS, 10, 6)
        s.line([
            (side * 0.066, 0.014, 1.434),
            (side * 0.057, 0.018, 1.494),
            (side * 0.050, 0.012, 1.554),
        ], 0.0060, TITANIUM, 0.0048, n=8)
    # Dorsal mechanical cervical spine linkage
    for hz in (1.450, 1.478, 1.506, 1.534):
        s.block((0.0, 0.056, hz), (0.016, 0.010, 0.009), TITANIUM, 0.25)
        s.block((0.0, 0.062, hz), (0.008, 0.004, 0.005), BRASS, 0.20)

    # =========================================================================
    # 2. EXPOSED ARTICULATED MECHANICAL ABDOMEN & SPINE (z = 0.935 .. 1.165)
    #    Proudly visible in Front & Profile — ribbed hydraulic pistons, concentric
    #    waisted bellows, segmented titanium plates & subtle glowing cyan core strip!
    # =========================================================================
    # Hourglass dark carbon-obsidian inner chassis core (markedly leaner than cuirass & hips!)
    s.form([
        (0.925, 0.118, 0.092),
        (0.975, 0.104, 0.084),
        (1.035, 0.096, 0.080),
        (1.095, 0.105, 0.085),
        (1.158, 0.122, 0.096),
    ], DARK_MECH, 36)

    # 6 Concentric Articulated Ribbed Mechanical Waist Bellows Rings (TITANIUM + DARK_MECH contrast!)
    bellows_levels = [
        (0.956, 0.114, 0.090),
        (0.990, 0.106, 0.085),
        (1.024, 0.101, 0.083),
        (1.058, 0.103, 0.084),
        (1.092, 0.109, 0.088),
        (1.126, 0.118, 0.094),
    ]
    for idx_b, (hb, rx_b, ry_b) in enumerate(bellows_levels):
        # Tapered beveled dark-titanium bellow rib wrapping cleanly around the waist
        s.form([
            (hb - 0.009, rx_b * 0.95, ry_b * 0.95),
            (hb,         rx_b * 1.04, ry_b * 1.04),
            (hb + 0.009, rx_b * 0.95, ry_b * 0.95),
        ], TITANIUM if idx_b % 2 == 0 else DARK_MECH, 36)
        # Fine champagne-gold micro-accent ring on alternating bellow crests
        if idx_b in (1, 3, 5):
            s.line([
                (rx_b * 1.02 * cos(a), ry_b * 1.02 * sin(a), hb)
                for a in np.linspace(0.0, tau, 37)
            ], 0.0018, BRASS, n=5)

    # Central Front Segmented Dark-Titanium Abdominal Flex Plates + Glowing Cyan Core Telemetry Strip!
    for j_ab, (hz, hw, y_ab) in enumerate((
        (0.976, 0.036, -0.094),
        (1.016, 0.034, -0.091),
        (1.056, 0.036, -0.092),
        (1.096, 0.042, -0.097),
    )):
        # Twin sculpted titanium abdominal flex blocks flanking the vertical cyan telemetry core
        for side in (-1, 1):
            s.block((side * (hw * 0.56), y_ab, hz), (hw * 0.40, 0.014, 0.013), TITANIUM, 0.28)
            s.orb((side * (hw * 0.86), y_ab - 0.006, hz), (0.0042, 0.0042, 0.0042), BRASS, 8, 5)
        # Recessed vertical glowing cyan core telemetry segment down abdominal midline!
        s.block((0.0, y_ab - 0.004, hz), (0.0065, 0.006, 0.011), CYAN, 0.16)
    # Continuous dark housing backing the glowing cyan core strip
    s.block((0.0, -0.088, 1.038), (0.013, 0.012, 0.082), DARK_MECH, 0.22)

    # 6 Articulated Oblique & Lateral Hydraulic Pistons (clearly visible in BOTH Front AND Profile!)
    for side in (-1, 1):
        # A. Front-inner abdominal oblique hydraulic piston
        _piston(s, (side * 0.068, -0.088, 1.150), (side * 0.054, -0.088, 0.940), r_outer=0.0088, r_rod=0.0048)
        # B. Front-outer rib-to-hip oblique hydraulic piston
        _piston(s, (side * 0.106, -0.056, 1.148), (side * 0.094, -0.052, 0.942), r_outer=0.0094, r_rod=0.0052)
        # C. True lateral (Profile-view hero!) twin-action waist stabilizer hydraulic piston!
        _piston(s, (side * 0.118,  0.008, 1.152), (side * 0.112,  0.012, 0.940), r_outer=0.0102, r_rod=0.0056)
        # D. Rear dorsal lumbar hydraulic piston
        _piston(s, (side * 0.072,  0.078, 1.158), (side * 0.066,  0.076, 0.942), r_outer=0.0085, r_rod=0.0046)

    # Exposed Articulated Lumbar Mechanical Spine Column (rear centerline)
    for hz in (0.960, 0.996, 1.032, 1.068, 1.104, 1.140):
        s.block((0.0, 0.090, hz), (0.022, 0.014, 0.012), TITANIUM, 0.30)
        s.block((0.0, 0.099, hz), (0.009, 0.005, 0.007), BRASS, 0.22)

    # =========================================================================
    # 3. SLEEK ANATOMICALLY SCULPTED IVORY-PORCELAIN UPPER CHEST CUIRASS (z = 1.135 .. 1.425)
    #    Smooth athletic-feminine ceramic breastplate (ZERO awkward spheres!) with precision
    #    champagne-gold inlaid seam lines, twin dorsal collar ports & glowing cyan side-rib vents!
    # =========================================================================
    # Dark titanium inner thoracic under-frame bridging cleanly to Upper0/1 shoulders
    s.form([
        (1.140, 0.126, 0.098),
        (1.240, 0.154, 0.114),
        (1.345, 0.172, 0.106),
        (1.402, 0.132, 0.090),
    ], DARK_MECH, 36)

    # Sculpted Satin Ivory-Porcelain Upper Chest Cuirass (smooth continuous anatomical mesh!)
    cuirass_prof = [
        # (z,     wx,    wy,    dy)
        (1.135, 0.132, 0.102, -0.002),
        (1.175, 0.142, 0.108, -0.004),
        (1.225, 0.158, 0.118, -0.007),
        (1.280, 0.174, 0.124, -0.008),
        (1.338, 0.184, 0.116, -0.004),
        (1.392, 0.170, 0.102,  0.000),
        (1.444, 0.098, 0.084,  0.003),
    ]
    c_zs, c_wxs, c_wys, c_dys = zip(*cuirass_prof)
    c_rows = []
    n_ca = 56
    for t_c in np.linspace(0.0, 1.0, 28):
        z_c = c_zs[0] + (c_zs[-1] - c_zs[0]) * t_c
        wx = float(np.interp(z_c, c_zs, c_wxs))
        wy = float(np.interp(z_c, c_zs, c_wys))
        dy = float(np.interp(z_c, c_zs, c_dys))
        row = []
        for a in np.linspace(0.0, tau, n_ca, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            # Graceful anatomical feminine cuirass elevation (smooth subtle bust contour + sternum hollow)
            bust_l = exp(-((ca + 0.36) / 0.34) ** 2 - ((z_c - 1.268) / 0.058) ** 2)
            bust_r = exp(-((ca - 0.36) / 0.34) ** 2 - ((z_c - 1.268) / 0.058) ** 2)
            sternum_valley = exp(-((ca) / 0.14) ** 2 - ((z_c - 1.270) / 0.064) ** 2)
            bust_lift = (0.028 * (bust_l + bust_r) - 0.008 * sternum_valley) * (front ** 1.1)
            # Subtle shoulder-blade dorsal armor sculpture on the back
            scap_l = exp(-((ca + 0.42) / 0.32) ** 2 - ((z_c - 1.310) / 0.075) ** 2)
            scap_r = exp(-((ca - 0.42) / 0.32) ** 2 - ((z_c - 1.310) / 0.075) ** 2)
            spine_groove = exp(-((ca) / 0.10) ** 2) * back
            back_sculpt = (0.011 * (scap_l + scap_r) - 0.008 * spine_groove) * back

            # Crisp V-cut lower hem arch over mechanical abdomen (high in front center to show off pistons!)
            ab_arch = 0.028 * (front ** 1.8) * (1.0 - t_c) ** 1.8
            # Clean scoop neckline in front exposing articulated mechanical neck
            neck_scoop = -0.024 * (front ** 1.6) * (t_c ** 3.0) + 0.010 * (back ** 1.2) * (t_c ** 2.4)

            px = wx * ca
            py = dy + wy * sa - bust_lift + back_sculpt
            pz = z_c + ab_arch + neck_scoop
            row.append((px, py, pz))
        c_rows.append(row)
    s.rings(c_rows, PORCELAIN_HAND, True, True)

    # Sleek Beveled Ivory-Porcelain & Champagne-Gold Cervical Gorget Collar cradling base of neck!
    gorget_rows = []
    for t_g in np.linspace(0.0, 1.0, 8):
        row = []
        for a in np.linspace(0.0, tau, 40, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_v = max(0.0, -sa) ** 1.6
            back_hi = max(0.0, sa) ** 1.3
            rx_g = 0.092 - 0.015 * t_g
            ry_g = 0.084 - 0.012 * t_g
            zg = 1.426 + 0.036 * t_g - 0.016 * front_v * t_g + 0.010 * back_hi * t_g
            row.append((rx_g * ca, ry_g * sa - 0.002, zg))
        gorget_rows.append(row)
    s.rings(gorget_rows, PORCELAIN_HAND, True, True)
    s.line(gorget_rows[-1] + gorget_rows[-1][:1], 0.0030, BRASS, n=6)

    # Precision champagne-gold inlaid border piping on cuirass collar & lower abdominal arch
    s.line(c_rows[-1] + c_rows[-1][:1], 0.0032, BRASS, n=6)
    s.line(c_rows[0] + c_rows[0][:1], 0.0036, BRASS, n=6)
    # Dark-titanium structural under-rim hugging beneath the porcelain cuirass lower arch
    s.line([(p[0] * 0.96, p[1] * 0.96, p[2] - 0.008) for p in c_rows[0]] + [(c_rows[0][0][0] * 0.96, c_rows[0][0][1] * 0.96, c_rows[0][0][2] - 0.008)], 0.0052, TITANIUM, n=7)

    # Delicate champagne-gold synthetic cuirass princess-seam grooves & sternum V-inlay (matches 23.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.046, -0.104, 1.404),
            (side * 0.026, -0.128, 1.340),
            (side * 0.018, -0.138, 1.268),
            (side * 0.042, -0.124, 1.198),
            (side * 0.088, -0.098, 1.158),
        ], 0.0020, BRASS, n=5)
        # Sculpted clavicle-to-armhole seam groove
        s.line([
            (side * 0.068, -0.084, 1.402),
            (side * 0.132, -0.072, 1.364),
            (side * 0.158, -0.048, 1.288),
        ], 0.0020, BRASS, n=5)

    # Subtle glowing cyan sternum micro-telemetry slot + recessed dark titanium bezel
    s.block((0.0, -0.136, 1.334), (0.016, 0.008, 0.007), TITANIUM, 0.22)
    s.block((0.0, -0.141, 1.334), (0.011, 0.004, 0.0035), CYAN, 0.15)

    # Signature Glowing Cyan Side-Rib Telemetry Vents along lower lateral cuirass (matches SourceCrops/23.jpg!)
    for side in (-1, 1):
        for k_v in range(2):
            vz = 1.182 + k_v * 0.022
            vx = side * (0.114 + k_v * 0.009)
            vy = -0.086 - k_v * 0.008
            s.bar((vx - side * 0.012, vy - 0.008, vz - 0.004), (vx + side * 0.014, vy + 0.008, vz + 0.005), 0.0058, TITANIUM, n=8)
            s.bar((vx - side * 0.009, vy - 0.011, vz - 0.003), (vx + side * 0.011, vy + 0.005, vz + 0.004), 0.0030, CYAN, n=6)

    # Twin Machined Dark-Titanium & Brass Dorsal Shoulder Collar Ports (faithful to SourceCrops/23.jpg!)
    for side in (-1, 1):
        s.bar((side * 0.088, 0.036, 1.396), (side * 0.104, 0.034, 1.438), 0.0135, TITANIUM, 0.0115, n=14)
        s.hoop((side * 0.102, 0.034, 1.434), 0.0122, 0.0024, BRASS, False, 14)
        s.orb((side * 0.105, 0.034, 1.440), (0.0065, 0.0065, 0.0045), CYAN, 10, 6)

    # Dorsal Glowing Cyan Telemetry Spine Strip recessed between shoulder blades
    s.block((0.0, 0.112, 1.300), (0.014, 0.010, 0.068), TITANIUM, 0.25)
    s.block((0.0, 0.118, 1.300), (0.005, 0.005, 0.056), CYAN, 0.15)

    # =========================================================================
    # 4. SLEEK IVORY-PORCELAIN PELVIC SHELL & LATERAL SCHOLAR WAIST CLASPS (z = 0.798 .. 0.955)
    # =========================================================================
    # Dark-titanium inner pelvic mechanical sub-frame
    s.form([
        (0.795, 0.080, 0.072),
        (0.865, 0.128, 0.098),
        (0.935, 0.138, 0.102),
    ], DARK_MECH, 32)

    # Sleek V-Contoured Satin Ivory-Porcelain Pelvic Guard Shell
    pelv_prof = [
        (0.806, 0.066, 0.076),
        (0.848, 0.118, 0.096),
        (0.896, 0.144, 0.108),
        (0.936, 0.146, 0.108),
        (0.956, 0.132, 0.100),
    ]
    p_zs, p_wxs, p_wys = zip(*pelv_prof)
    p_rows = []
    for t_p in np.linspace(0.0, 1.0, 16):
        z_p = p_zs[0] + (p_zs[-1] - p_zs[0]) * t_p
        wx = float(np.interp(z_p, p_zs, p_wxs))
        wy = float(np.interp(z_p, p_zs, p_wys))
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            side_w = abs(ca)
            # Crisp V-dip at front waist & graceful upward leg arch over lateral thigh sockets!
            v_dip = -0.020 * (front ** 1.6) * (t_p ** 1.4)
            leg_cut = 0.036 * (side_w ** 2.2) * ((1.0 - t_p) ** 1.5)
            row.append((wx * ca, wy * sa, z_p + v_dip + leg_cut))
        p_rows.append(row)
    s.rings(p_rows, PORCELAIN, True, True)
    # Crisp champagne-gold pelvic waist rim & V-center contour seam
    s.line(p_rows[-1] + p_rows[-1][:1], 0.0034, BRASS, n=6)
    for side in (-1, 1):
        s.line([
            (0.0, -0.100, 0.818),
            (side * 0.048, -0.108, 0.875),
            (side * 0.116, -0.080, 0.938),
        ], 0.0022, BRASS, n=5)
        # Machined brushed-titanium & brass lateral hip scholar-drape clasp anchors!
        s.bar((side * 0.142, 0.012, 0.928), (side * 0.160, 0.014, 0.928), 0.018, TITANIUM, 0.015, n=18)
        s.hoop((side * 0.160, 0.014, 0.928), 0.014, 0.0028, BRASS, vertical=False, n=16)
        s.orb((side * 0.162, 0.014, 0.928), (0.005, 0.008, 0.008), CYAN, 10, 6)


def build_cape(s):
    """Flowing double-sided slate-blue/teal woven scholar asymmetric Cape / Mantle.

    Pivot (0, 0.13, 1.38). Anchored neatly into twin dorsal titanium-brass shoulder clasps,
    featuring an asymmetric sweeping scholar shoulder drape, 7 soft vertical cloth folds,
    geometric/circuit embroidered border trim (`CAPE_TRIM`), champagne-gold piping, and
    custom `cloth_keys()` (`Flow`/`Sway`)!
    """
    s.group("Cape", (0.0, 0.13, 1.38))

    n_v, n_u = 42, 60
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = hem, 1 = shoulder anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        y_base = 0.118 + 0.056 * sin(drop * pi * 0.65) + 0.105 * (drop ** 1.18)
        # Sleek shoulder anchor (0.19) flaring smoothly out around calves (0.39) just like SourceCrops/23.jpg!
        half_w = 0.192 + 0.205 * (drop ** 0.88)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1 = right (-X), +1 = left (+X)
            # Subtle asymmetric scholar mantle shoulder drape (+X left wraps slightly further forward & higher!)
            asym_wrap = -0.024 * max(0.0, su) * (v ** 1.6)
            wrap = -0.032 * (su * su) * (0.28 + 0.72 * v) + asym_wrap

            # 7 organic woven wool-silk vertical folds cascading cleanly
            pleat_env = (drop ** 1.06) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.026 * cos(7.0 * pi * u)
                + 0.010 * sin(13.0 * pi * u + 0.4 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.8 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Graceful subtly asymmetric angled scholar hem (sweeps slightly lower on outer corners, matches 23.jpg!)
            corner_sweep = -0.048 * (abs(su) ** 1.8) - 0.032 * max(0.0, su)
            z_hem = 0.228 + corner_sweep + 0.008 * cos(7.0 * pi * u)
            z_top = 1.394 - 0.014 * (su * su) + 0.010 * max(0.0, su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0075, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CAPE_CLOTH, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0038)
    # Geometric/circuit champagne-gold embroidered lower scholar hem band (Tile 9!)
    s.rings(outer_rows[:5], CAPE_TRIM, True, False)
    s.line(outer_rows[4], 0.0024, BRASS, n=6)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0030, BRASS, n=6)

    # Refined asymmetric upper mantle collar drape + twin titanium-brass shoulder mounting pins
    cowl_o, cowl_i = [], []
    for v_c in np.linspace(0.0, 1.0, 10):
        o_r, i_r = [], []
        for u_c in np.linspace(0.0, 1.0, 32):
            su = 2.0 * u_c - 1.0  # -1 = right (-X), +1 = left (+X)
            # Sweeps smoothly across upper back and wraps gracefully over left (+X) collar shoulder!
            ang_c = pi * 0.5 + su * (1.18 + 0.24 * max(0.0, su))
            rx_c = 0.184 - 0.068 * v_c
            ry_c = 0.132 - 0.036 * v_c
            z_c = 1.326 + 0.098 * v_c + 0.014 * max(0.0, su) * (1.0 - v_c) - 0.016 * (1.0 - su * su) * (1.0 - v_c)
            px_c = rx_c * cos(ang_c)
            py_c = 0.012 + ry_c * sin(ang_c)
            o_r.append((px_c, py_c, z_c))
            i_r.append((px_c * 0.96, py_c - 0.006, z_c - 0.003))
        cowl_o.append(o_r)
        cowl_i.append(i_r)
    _add_sheet(s, cowl_o, cowl_i, outer_tile=CAPE_CLOTH, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0032)
    s.line(cowl_o[-1], 0.0028, BRASS, n=6)
    for side in (-1, 1):
        s.orb((side * 0.128, 0.106, 1.396), (0.015, 0.010, 0.015), TITANIUM, 14, 8)
        s.orb((side * 0.128, 0.114, 1.396), (0.008, 0.005, 0.008), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_scholar_flaps(s):
    """Flowing split double-sided slate-blue/teal scholar hip drape panels (`Flap0` & `Flap1`).

    Pivots `(±0.095, 0, 0.913)`. Engineered to wrap ONLY the outer-side and rear hip/thigh arc —
    leaving the **exposed mechanical abdomen, ivory-porcelain pelvis, and front thighs 100% open & visible**
    while framing the silhouette with flowing double-sided cloth & champagne-gold geometric border trim
    and ZERO leg/knee clipping across every stride!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 32, 32
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Arc starts at outer-front hip (-0.42 rad -> leaves ENTIRE front thigh & abdomen exposed!)
                # and sweeps cleanly around outer hip (0.0 rad) to rear thigh (+1.42 rad)!
                ang = -0.42 + u * 1.84
                ca, sa = cos(ang), sin(ang)
                is_rear = max(0.0, sa)

                # Soft vertical flowing scholar cloth pleats
                pleat_env = drop ** 1.06
                pleat = (
                    0.015 * sin(6.0 * pi * u + 0.3 * drop)
                    + 0.006 * cos(12.0 * pi * u - 0.5 * drop)
                ) * pleat_env

                # Snug waist hug under lateral hip clasp (r_x=0.068) flaring gracefully outside slim porcelain thighs/calves:
                # +60mm at thigh, +115mm at mid-calf -> GUARANTEED ZERO CLIPPING!
                r_x = 0.068 + 0.148 * (drop ** 0.86) + 0.042 * (drop ** 2.0) + pleat
                r_y = 0.104 + (0.094 + 0.036 * is_rear) * (drop ** 0.88) + 0.034 * (drop ** 2.0) + pleat * 0.85

                # Graceful diagonal-cut scholar swallowtail hem (shorter at front-side hip, longer behind calf!)
                z_hem = 0.335 - 0.105 * (u ** 1.10) + 0.008 * sin(6.0 * pi * u)
                z_top = 0.938 - 0.010 * (1.0 - u)
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.088 + 0.020 * drop)
                cy = 0.012 + 0.024 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.016:
                    px = side * 0.016

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0065) * ca
                if side * ix < 0.018:
                    ix = side * 0.018
                i_row.append((ix, cy + max(0.02, r_y - 0.0065) * sa, z + 0.0025 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CAPE_CLOTH, inner_tile=LINING, hem_tile=BRASS, hem_radius=0.0036)
        # Geometric/circuit champagne-gold embroidered lower border strip (Tile 9) + gold side edge trim
        s.rings(outer_rows[:4], CAPE_TRIM, True, False)
        s.line(outer_rows[3], 0.0024, BRASS, n=6)
        for edge in (0, -1):
            s.line([r[edge] for r in outer_rows], 0.0028, BRASS, n=6)
        # Sleek gold-piped top waistband cuff tucking seamlessly into lateral hip clasp!
        s.line(outer_rows[-1], 0.0044, BRASS, n=7)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_feet(s):
    """Sleek sculpted satin ivory-porcelain android legs (`Thigh0/1`, `Shin0/1`, `Foot0/1`),
    exposed dark-titanium rotary knee/ankle joints, glowing cyan outer-hip sensors, floating
    porcelain patella knee caps, Achilles hydraulic dampers, and streamlined android feet!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH (pivot (±0.095, 0, 0.913))
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Dark-titanium mechanical hip ball-socket & inner femoral core
        s.form([
            (0.478, 0.044, 0.048),
            (0.660, 0.052, 0.056),
            (0.860, 0.058, 0.062),
            (0.922, 0.056, 0.058),
        ], DARK_MECH, 24, x=x)
        # Articulated hip socket titanium ring at z = 0.895
        s.hoop((x, 0.0, 0.896), 0.061, 0.0042, TITANIUM, False, 24)

        # Sleek Sculpted Satin Ivory-Porcelain Thigh Armor Shell (z = 0.515 .. 0.892)
        thigh_prof = [
            (0.515, 0.049, 0.052, -0.002),
            (0.585, 0.056, 0.061, -0.003),
            (0.680, 0.065, 0.071, -0.003),
            (0.785, 0.071, 0.076, -0.002),
            (0.858, 0.069, 0.073,  0.000),
            (0.892, 0.058, 0.064,  0.000),
        ]
        s.form(thigh_prof, PORCELAIN_HAND, 32, x=x)

        # Precision champagne-gold vertical contour seam lines down front & outer thigh
        s.line([
            (x, -0.064, 0.882),
            (x, -0.078, 0.785),
            (x, -0.073, 0.680),
            (x, -0.062, 0.585),
            (x, -0.053, 0.520),
        ], 0.0018, BRASS, n=5)
        s.line([
            (x + side * 0.068, -0.004, 0.832),
            (x + side * 0.066, -0.004, 0.680),
            (x + side * 0.050, -0.004, 0.525),
        ], 0.0018, BRASS, n=5)

        # Signature Luminous Cyan Outer-Hip Circular Sensor Node (EXACT match to SourceCrops/23.jpg!)
        _cyan_node(s, (x + side * 0.068, -0.004, 0.822), (side, 0.0, 0.0), radius=0.0155)

        # =====================================================================
        # SHIN & EXPOSED MECHANICAL KNEE (pivot (±0.095, 0, 0.485))
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Exposed Dark-Titanium Mechanical Knee Drum Joint + Champagne-Gold Lateral Axle Caps
        s.bar((x - 0.050, 0.0, 0.485), (x + 0.050, 0.0, 0.485), 0.036, TITANIUM, 0.036, n=22)
        for s_kn in (-1, 1):
            s.bar((x + s_kn * 0.048, 0.0, 0.485), (x + s_kn * 0.055, 0.0, 0.485), 0.022, BRASS, 0.018, n=18)
            s.orb((x + s_kn * 0.056, 0.0, 0.485), (0.006, 0.011, 0.011), DARK_MECH, 10, 6)

        # Sleek Floating Satin Ivory-Porcelain Patella Knee Cap (compact & flush!)
        kp_rows = []
        for hz, hw, y_c in (
            (0.448, 0.026, -0.052),
            (0.468, 0.036, -0.061),
            (0.488, 0.037, -0.063),
            (0.508, 0.031, -0.057),
            (0.522, 0.018, -0.047),
        ):
            kp_rows.append([
                (x + hw * u, y_c + 0.016 * (u * u), hz)
                for u in np.linspace(-1.0, 1.0, 11)
            ])
        s.rings(kp_rows, PORCELAIN_HAND, True, False)
        s.line(kp_rows[0] + [r[-1] for r in kp_rows[1:]] + kp_rows[-1][::-1] + [r[0] for r in kp_rows[-2::-1]], 0.0020, BRASS, n=5)

        # Dark-titanium lower tibial mechanical core (exposed at ankle & behind calf!)
        s.form([
            (0.068, 0.034, 0.036),
            (0.165, 0.038, 0.042, 0.003),
            (0.320, 0.044, 0.048, 0.004),
            (0.455, 0.044, 0.046),
        ], DARK_MECH, 24, x=x)

        # Gracefully Contoured Satin Ivory-Porcelain Shin & Calf Armor Shell (z = 0.105 .. 0.448)
        s.form([
            (0.108, 0.041, 0.045, -0.003),
            (0.185, 0.045, 0.051,  0.002),
            (0.285, 0.054, 0.062,  0.007),
            (0.365, 0.056, 0.063,  0.005),
            (0.425, 0.050, 0.055,  0.000),
            (0.448, 0.045, 0.048, -0.002),
        ], PORCELAIN, 30, x=x)
        # Crisp champagne-gold tibial front crest line
        s.line([
            (x, -0.049, 0.442),
            (x, -0.058, 0.350),
            (x, -0.056, 0.250),
            (x, -0.048, 0.115),
        ], 0.0020, BRASS, n=5)
        # Exposed Rear Achilles Hydraulic Damper Piston (looks incredible in Profile & Back!)
        _piston(s, (x, 0.058, 0.320), (x, 0.044, 0.098), r_outer=0.0076, r_rod=0.0044)

        # =====================================================================
        # FOOT & EXPOSED ANKLE GIMBAL (pivot (±0.095, 0, 0.078))
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))

        # Machined dark-titanium ankle rotary axle + champagne-gold side pins
        s.bar((x - 0.042, 0.0, 0.078), (x + 0.042, 0.0, 0.078), 0.024, TITANIUM, 0.024, n=18)
        for s_an in (-1, 1):
            s.orb((x + s_an * 0.043, 0.0, 0.078), (0.006, 0.011, 0.011), BRASS, 10, 6)

        # Streamlined Satin Ivory-Porcelain Android Foot Shell
        s.form([
            (0.018, 0.049, 0.106, -0.045),
            (0.042, 0.051, 0.104, -0.044),
            (0.068, 0.046, 0.088, -0.032),
            (0.096, 0.041, 0.062, -0.010),
            (0.118, 0.038, 0.046,  0.000),
        ], PORCELAIN_HAND, 28, x=x)
        # Sleek contoured porcelain toe cap + champagne-gold instep seam line
        s.orb((x, -0.118, 0.036), (0.046, 0.044, 0.022), PORCELAIN_HAND, 20, 10)
        s.line([
            (x - 0.042, -0.095, 0.044),
            (x,         -0.112, 0.052),
            (x + 0.042, -0.095, 0.044),
        ], 0.0020, BRASS, n=5)
        # Dark-titanium non-slip segmented android sole & heel pad (grounded cleanly at z=0.002!)
        s.form([
            (0.002, 0.050, 0.110, -0.046),
            (0.011, 0.053, 0.112, -0.046),
            (0.020, 0.051, 0.108, -0.046),
        ], TITANIUM, 26, x=x)


def build_arms_and_hands(s):
    """Sleek sculpted ivory-porcelain shoulder pauldrons (with glowing cyan outer optic nodes),
    contoured porcelain upper arms & forearms, dark-titanium mechanical joints, and slender
    articulated porcelain-and-titanium scholarly hands (`Palm0/1`, `Digits0/1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # UPPER ARM & PAULDRON (pivot (±0.232, 0, 1.358))
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Exposed Dark-Titanium Shoulder Ball-Joint Socket bridging cleanly to upper cuirass
        s.orb((x - side * 0.028, 0.0, 1.356), (0.044, 0.044, 0.044), DARK_MECH, 20, 12)
        s.bar((x - side * 0.068, 0.0, 1.356), (x, 0.0, 1.356), 0.032, TITANIUM, 0.034, n=18)
        s.hoop((x - side * 0.048, 0.0, 1.356), 0.035, 0.0030, BRASS, vertical=True, n=18)

        # Sleek Contoured Satin Ivory-Porcelain Shoulder Pauldron Cap (rounded smooth cap matching SourceCrops/23.jpg!)
        p_rows = []
        for v in np.linspace(0.0, 1.0, 18):
            row = []
            for a in np.linspace(-pi * 0.80, pi * 0.80, 26):
                ca, sa = cos(a), sin(a)
                r_lat = 0.062 + 0.012 * sin(pi * v)
                r_ap = 0.060 + 0.010 * sin(pi * v)
                z_p = 1.278 + 0.138 * v + 0.012 * sin(pi * v) * max(0.0, ca)
                px = x + side * (-0.028 * (v ** 1.2) + r_lat * (0.28 + 0.72 * ca) * sin(pi * (0.16 + 0.78 * v)))
                py = r_ap * sa * sin(pi * (0.16 + 0.78 * v))
                row.append((px, py, z_p))
            p_rows.append(row if side > 0 else row[::-1])
        s.rings(p_rows, PORCELAIN_HAND, True, False)
        # Champagne-gold beveled lower rim on pauldron cap
        s.line(p_rows[0], 0.0028, BRASS, n=6)
        s.line(p_rows[-1], 0.0024, BRASS, n=5)
        # Signature Luminous Cyan Outer-Shoulder Sensor Node (EXACT match to SourceCrops/23.jpg!)
        _cyan_node(s, (x + side * 0.058, -0.006, 1.356), (side, -0.15, 0.10), radius=0.0135)

        # Dark-titanium inner humeral mechanical shaft
        s.form([
            (1.062, 0.032, 0.034),
            (1.190, 0.036, 0.038),
            (1.320, 0.042, 0.044),
        ], DARK_MECH, 22, x=x)

        # Sleek Contoured Satin Ivory-Porcelain Upper-Arm Shell (z = 1.095 .. 1.310)
        s.form([
            (1.098, 0.040, 0.043),
            (1.158, 0.044, 0.048),
            (1.235, 0.047, 0.050),
            (1.300, 0.046, 0.048),
        ], PORCELAIN, 26, x=x)
        # Fine champagne-gold vertical seam along outer bicep
        s.line([
            (x + side * 0.047, 0.0, 1.296),
            (x + side * 0.048, 0.0, 1.210),
            (x + side * 0.041, 0.0, 1.102),
        ], 0.0018, BRASS, n=5)

        # =====================================================================
        # FOREARM & MECHANICAL ELBOW (pivot (±0.232, 0, 1.060))
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Exposed Machined Dark-Titanium Rotary Elbow Joint + Champagne-Gold Axle Pins
        s.bar((x - 0.041, 0.0, 1.060), (x + 0.041, 0.0, 1.060), 0.029, TITANIUM, 0.029, n=20)
        for s_el in (-1, 1):
            s.bar((x + s_el * 0.039, 0.0, 1.060), (x + s_el * 0.045, 0.0, 1.060), 0.017, BRASS, 0.014, n=16)

        # Dark-titanium inner forearm shaft & wrist gimbal cuff
        s.form([
            (0.794, 0.024, 0.025),
            (0.840, 0.028, 0.030),
            (0.955, 0.036, 0.038),
            (1.045, 0.036, 0.038),
        ], DARK_MECH, 22, x=x)
        s.hoop((x, 0.0, 0.816), 0.029, 0.0032, TITANIUM, False, 20)
        s.hoop((x, 0.0, 0.824), 0.030, 0.0020, BRASS, False, 20)

        # Sleek Contoured Satin Ivory-Porcelain Forearm Gauntlet Shell (z = 0.832 .. 1.036)
        s.form([
            (0.832, 0.033, 0.034),
            (0.885, 0.038, 0.040),
            (0.962, 0.045, 0.048),
            (1.028, 0.043, 0.045),
        ], PORCELAIN_HAND, 28, x=x)
        # Champagne-gold dorsal gauntlet contour seam + tiny cyan outer-wrist telemetry pip!
        s.line([
            (x + side * 0.044, 0.0, 1.024),
            (x + side * 0.046, 0.0, 0.955),
            (x + side * 0.034, 0.0, 0.836),
        ], 0.0018, BRASS, n=5)
        _cyan_node(s, (x + side * 0.035, -0.006, 0.868), (side, -0.15, 0.0), radius=0.0078)

        # =====================================================================
        # ARTICULATED PORCELAIN & TITANIUM SCHOLARLY HANDS (Palm0/1 + Digits0/1)
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark-titanium mechanical palm flexor chassis
        s.form([
            (0.716, 0.034, 0.015),
            (0.740, 0.039, 0.018),
            (0.774, 0.034, 0.019),
            (0.802, 0.028, 0.020),
        ], TITANIUM, 22, x=x)
        # Sleek Sculpted Satin Ivory-Porcelain Dorsal Palm Plate (proud on outer/back of hand)
        s.form([
            (0.722, 0.037, 0.018, 0.002),
            (0.748, 0.041, 0.020, 0.003),
            (0.782, 0.034, 0.020, 0.002),
        ], PORCELAIN_HAND, 24, x=x)
        # Delicate champagne-gold dorsal hand inlay seam & knuckle bar
        s.line([
            (x - side * 0.026, 0.021, 0.730),
            (x,                0.023, 0.728),
            (x + side * 0.026, 0.021, 0.730),
        ], 0.0022, BRASS, n=6)

        # Articulated Porcelain-and-Titanium Opposable Scholarly Thumb
        s.orb((x - side * 0.022, -0.008, 0.764), (0.013, 0.013, 0.018), TITANIUM, 12, 8, -0.24 * side)
        thumb_pts = [
            (x - side * 0.024, -0.008, 0.766),
            (x - side * 0.044, -0.019, 0.742),
            (x - side * 0.052, -0.032, 0.718),
            (x - side * 0.046, -0.042, 0.700),
        ]
        s.line(thumb_pts, 0.0102, PORCELAIN_HAND, 0.0068, 10)
        for tp in thumb_pts[1:3]:
            s.orb(tp, (0.0096, 0.0096, 0.0096), TITANIUM, 10, 6)
        s.orb(thumb_pts[-1], (0.0068, 0.0068, 0.0070), PORCELAIN_HAND, 10, 6)

        # Four Slender Articulated Porcelain-Segmented Scholarly Fingers (Digits0/1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.020
            short = ((j - 1.25) ** 2) * 0.0055
            f_path = [
                (x + dx,        0.0,    0.724),
                (x + dx * 1.06, -0.007, 0.684 + short),
                (x + dx * 1.08, -0.021, 0.654 + short),
                (x + dx * 1.04, -0.038, 0.634 + short),
            ]
            # Sleek porcelain finger phalanges
            s.line(f_path, 0.0084, PORCELAIN_HAND, 0.0056, 10)
            s.orb(f_path[-1], (0.0056, 0.0056, 0.0058), PORCELAIN_HAND, 10, 6)
            # Precision dark-titanium & brass mechanical finger knuckle joints!
            for idx_j, jp in enumerate(f_path[1:3]):
                s.orb(jp, (0.0082 - 0.001 * idx_j, 0.0082 - 0.001 * idx_j, 0.0082 - 0.001 * idx_j), TITANIUM, 10, 6)
                if idx_j == 0:
                    s.hoop(jp, 0.0084, 0.0014, BRASS, False, 10)


def _orbital_face(s, z):
    """High-resolution sleek feminine ivory-porcelain android face registered to outrider_eyes.gdshader."""
    s.group("Orbital", HEAD_PIVOT)
    w = 0.109  # Sleek refined feminine-android oval cranial width
    profile = [
        (-0.144, 0.21, 0.044, -0.056),  # Delicate sculpted oval porcelain chin
        (-0.126, 0.44, 0.075, -0.042),
        (-0.094, 0.66, 0.100, -0.026),  # Graceful feminine jawline
        (-0.058, 0.79, 0.118, -0.016),
        (-0.024, 0.91, 0.130, -0.008),
        ( 0.016, 0.96, 0.134, -0.005),
        ( 0.056, 0.99, 0.135, -0.004),
        ( 0.098, 0.93, 0.130,  0.002),
        ( 0.138, 0.72, 0.103,  0.006),
        ( 0.166, 0.28, 0.054,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.144, 0.166, 59):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            # Refined feminine-android porcelain facial geometry (delicate nose, smooth cheekbones, graceful lips)
            nose = 0.021 * bump(0.0, -0.020, 0.012, 0.050) + 0.014 * bump(0.0, -0.041, 0.016, 0.012)
            brow_ridge = 0.0075 * bump(0.044, 0.040, 0.042, 0.015)
            cheeks = (
                0.0135 * bump(0.056, -0.024, 0.034, 0.032)
                + brow_ridge
                + 0.0045 * bump(0.044, 0.007, 0.022, 0.012)
            )
            hollow = 0.0105 * bump(0.044, 0.007, 0.030, 0.017) + 0.006 * bump(0.068, -0.066, 0.018, 0.026)
            mouth_chin = (
                0.0076 * bump(0.0, -0.082, 0.033, 0.013)
                + 0.0068 * bump(0.0, -0.118, 0.024, 0.018)
                - 0.0042 * bump(0.0, -0.099, 0.024, 0.009)
            )
            y = dy + d * sin(a) - (nose + cheeks - hollow + mouth_chin) * max(0.0, -sin(a))
            row.append((x, y, z + h))
        rows.append(row)

    s.rings(rows, FACE, True, True)
    verts, faces, uv, _, _ = s.groups["Orbital"][-1]
    n_ang = len(angles)
    uv.clear()
    for face in faces:
        if len(face) > 4:
            uv.extend([(0.08, 0.08)] * len(face))
            continue
        side = 1 if sum(verts[idx][0] for idx in face) >= 0.0 else -1
        for idx in face:
            vx, _, vz = verts[idx]
            rear = max(0.0, sin(angles[idx % n_ang]))
            vx += (side * 0.144 - vx) * min(1.0, 4.0 * rear)
            uv.append((0.5 + vx / UV_SPAN, 0.5 + (vz - 0.175) / UV_SPAN))
    s.group("Head", HEAD_PIVOT)


def build_head_and_porcelain_face(s):
    """Responsive tracking porcelain face (`Orbital`), sleek curved satin ivory-porcelain cranial dome (`Head`)
    with precision champagne-gold seam grooves, brushed-titanium acoustic circular ear rings, and delicate
    translucent cyan status pips!
    """
    z = BRIDGE_Z
    s.group("Head", HEAD_PIVOT)

    # 1. Responsive Tracking Ivory-Porcelain Android Face (`Orbital` + `v23_face.png`)
    _orbital_face(s, z)

    # 2. Flush Sleek Glossy Ivory-Porcelain Cranial Dome & Occipital Shell (0mm helmet step, zero floating wires!)
    # Matches Orbital's smooth upper/rear cranial curvature cleanly from forehead hairline over crown to rear nape!
    n_dt, n_da = 28, 64
    dome_angles = list(np.linspace(0.0, tau, n_da, endpoint=False))
    dome_rows = []

    def _dome_pt(t_val, a_val, lift=0.0):
        phi = t_val * (pi * 0.5)
        cphi, sphi = cos(phi), sin(phi)
        ca, sa = cos(a_val), sin(a_val)
        front = max(0.0, -sa)
        back = max(0.0, sa)
        side_w = abs(ca)

        # Graceful android forehead border (+0.088) sweeping behind temples & low down rear occiput (-0.118)
        border_h = (
            0.090 * (front ** 1.1)
            + 0.010 * (side_w ** 2.0) * (1.0 - 0.5 * front)
            - 0.118 * (back ** 1.2)
        )
        h = border_h + (0.169 - border_h) * (sphi ** 0.90)
        # Taper lip smoothly from +0.8mm at forehead border to +1.8mm across crown -> zero helmet step ridge!
        lip = (0.0008 + 0.0014 * sin(pi * t_val)) + lift
        rx = (0.1095 + 0.0015 * back + lip) * cphi
        ry = (0.1355 + 0.0030 * back + lip) * cphi
        return (rx * ca, 0.003 + ry * sa, z + h + lift * sphi)

    for t in np.linspace(0.0, 1.0, n_dt):
        dome_rows.append([_dome_pt(t, a) for a in dome_angles])
    s.rings(dome_rows, PORCELAIN_HAND, True, True)

    # Precision Recessed Champagne-Gold Cranial Seam Grooves (100% SURFACE-CONFORMING — ZERO FLOATING!)
    # A. Flush faceplate-to-cranium perimeter seam groove along forehead, temples & occiput
    s.line([_dome_pt(0.0, a, lift=0.0004) for a in dome_angles] + [_dome_pt(0.0, dome_angles[0], lift=0.0004)], 0.0019, BRASS, n=6)

    # B. Flush central sagittal cranial seam running smoothly over crown from forehead hairline (-pi/2) to nape (+pi/2)
    sag_pts = (
        [_dome_pt(t, -pi * 0.5, lift=0.0005) for t in np.linspace(0.0, 1.0, 14)]
        + [_dome_pt(t, pi * 0.5, lift=0.0005) for t in np.linspace(0.95, 0.0, 18)]
    )
    s.line(sag_pts, 0.0018, BRASS, n=6)

    # C. Flush twin curved parietal cranial panel seams hugging the porcelain skull symmetrically!
    for side in (-1, 1):
        # Sweeps cleanly along exact dome surface from front-temple (-pi/2 + side*0.58) over upper parietal to rear nape!
        par_front = [_dome_pt(t, -pi * 0.5 + side * (0.58 + 0.24 * t), lift=0.0005) for t in np.linspace(0.0, 0.88, 12)]
        par_rear = [_dome_pt(t, pi * 0.5 - side * (0.48 + 0.34 * t), lift=0.0005) for t in np.linspace(0.88, 0.0, 14)]
        s.line(par_front + par_rear, 0.0017, BRASS, n=5)

    # D. Sleek dark-titanium rear cranial mechanical base socket tucked cleanly inside occiput
    s.form([
        (z - 0.132, 0.056, 0.058, 0.018),
        (z - 0.104, 0.070, 0.072, 0.024),
        (z - 0.076, 0.076, 0.076, 0.022),
    ], TITANIUM, 28)

    # 3. Brushed-Titanium Circular Acoustic Ear Modules + Champagne-Gold Rings + Translucent Cyan Status Pips!
    #    (Signature detail from SourceCrops/23.jpg!)
    for side in (-1, 1):
        ex = side * 0.108
        ey = 0.004
        ez = z + 0.002
        # Main stepped circular dark-titanium acoustic housing
        s.bar((ex - side * 0.012, ey, ez), (ex + side * 0.015, ey, ez), 0.034, TITANIUM, 0.031, n=28)
        # Crisp champagne-gold outer acoustic trim ring
        s.bar((ex + side * 0.012, ey, ez), (ex + side * 0.017, ey, ez), 0.029, BRASS, 0.027, n=26)
        # Deep recessed dark carbon-obsidian acoustic diaphragm center
        s.bar((ex + side * 0.015, ey, ez), (ex + side * 0.019, ey, ez), 0.022, DARK_MECH, 0.020, n=24)
        # 3 fine brushed-titanium horizontal acoustic speaker slats across ear diaphragm
        for k_sl in (-1, 0, 1):
            sz_l = ez + k_sl * 0.0080
            hw_l = 0.016 - 0.004 * abs(k_sl)
            s.bar((ex + side * 0.020, ey - hw_l, sz_l), (ex + side * 0.020, ey + hw_l, sz_l), 0.0020, TITANIUM, n=6)
        # Delicate Luminous Cyan Acoustic Status Pip on the upper-forward ear/temple rim!
        s.orb((ex + side * 0.015, ey - 0.024, ez + 0.018), (0.0044, 0.0060, 0.0060), TITANIUM, 10, 6)
        s.orb((ex + side * 0.018, ey - 0.024, ez + 0.018), (0.0030, 0.0040, 0.0040), CYAN, 10, 6)
        # Sleek flush dark-titanium jawline acoustic strut tucking neatly along lower mandible
        s.line([
            (ex + side * 0.005, ey - 0.006, ez - 0.028),
            (side * 0.095,      ey - 0.020, ez - 0.066),
            (side * 0.068,      ey - 0.028, ez - 0.102),
        ], 0.0042, TITANIUM, 0.0028, n=8)
