"""28 · Vance-6, The Cyber-Courier ("The courier carries medicine in a shockproof case under the breastplate.").

Team 2 — Forge Meridian Wave 6 Overhaul (Devon Briggs):
- FIXES HOLD DEFECT #1 ("Fit a half visor and tailored tactical suit"):
  * Replaces boxy low-poly full-enclosed helmet & spherical chest domes with a sleek, aerodynamic
    brushed-titanium & slate half-helmet (`Head`, pivot (0, 0, 1.483)) fitted with a curved glossy
    midnight-glass cybernetic half-visor framed in brushed titanium & warm gold/copper trim with
    luminous sky-cyan HUD accents, flush circular YZ-plane ear-comm pods, and swept-back dark
    tactical hair emerging sleekly at the nape.
  * Sculpted fitted deep-navy & slate-teal tailored tactical courier suit (`Chest`, `Upper0/1`,
    `Fore0/1`, `Palm0/1`, `Digits0/1`, `Thigh0/1`, `Shin0/1`, `Foot0/1`) with an integrated
    hinged/latched shockproof medical-courier case armored cleanly under/into the sculpted
    breastplate (hammered-brass latches, shock-absorbing leather frame bumpers, medical cross
    emblem, glowing sky-cyan cryogenic-med status bar), low-profile dorsal thruster/courier pack
    with iconic right-shoulder whip comm antenna, forearm sky-cyan telemetry readout vambrace,
    tactical belt & strapped right-thigh courier med-pouch, articulated gloves, and high-speed
    courier boots with cyan heel accents.
- FIXES HOLD DEFECT #2 ("Expose and articulate the speaking jaw beneath the visor"):
  * Proven seam-free `Orbital` face mesh registered to `outrider_eyes.gdshader` (`arborist=true`
    live vertex jaw drop + Tile 3 -> Tile 11 speaking mouth morphing!) composited from Nano Banana
    Pro `v28_face.png`, leaving her realistic nose tip, cheeks, titanium jaw micro-seams, lips,
    chin, and articulating speaking jaw 100% exposed and unobstructed beneath the curved half-visor!
- FLOWING ASYMMETRIC COURIER WIND-CAPE & SPLIT TACTICAL COAT PANELS (ZERO CLIPPING):
  * Double-sided flowing deep-navy/slate speed-courier half-cape (`Cape`, pivot (0, 0.14, 1.38))
    with warm gold hem piping + double-sided split tactical hip/coat panels (`Flap0`/`Flap1`,
    pivots (±0.095, 0, 0.913)) parted cleanly clear of front thighs, knees, and right-thigh pouch
    with custom `cloth_keys()` (`Flow`/`Sway`) — ZERO clipping across all 5 cantina poses!
- Paired with 2048x1536 Nano Banana Pro (`v28_face.png` + all 4 PBR swatches) + GIMP 3.2 look-dev
  atlases (`v28_albedo.png`, `v28_normal.png`, `v28_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v28.py tiles 0..11
PALETTE = "243344 6c7b8c cfa263 c49678 4ce6ff"
FINISH = ["a8b6c6", "1b2029", "332d2d", "b48567", "09192a", "162230", "c49678"]

# Tile indices matching paint_v28.py (4x3 atlas, 2048x1536)
SUIT = 0          # Deep navy-slate tailored tactical courier suit & flowing wind-cape/panels
ARMOR = 1         # Brushed dark-slate titanium courier armor plates, breastplate case & half-helmet
GOLD_TRIM = 2     # Warm hammered gold/copper-brass visor trim, medical-case latches & piping
FACE = 3          # Vance-6 neutral photorealistic portrait from Nano Banana Pro v28_face.png
CYAN_HUD = 4      # Emissive sky-cyan HUD visor strip, cryogenic-med status bar, wrist & heel accent
TITANIUM = 5      # Bright machined satin titanium helmet crest, hinges, belt buckle & whip antenna
UNDERSUIT = 6     # Matte obsidian-navy ribbed ballistic undersuit, boot soles & swept-back dark hair
LEATHER = 7       # Deep charcoal-espresso tactical saddle leather harness straps, bumpers, belt & pouches
SKIN_NECK = 8     # Calibrated warm skin for subtle throat transition matched to v28_face.png
VISOR_GLASS = 9   # Glossy curved midnight-glass cybernetic half-visor & med-case viewport window
LINING = 10       # Deep midnight-teal matte inner cape & coat panel lining
FACE_SPEAK = 11   # Vance-6 blinked + articulated speaking mouth/jaw (outrider_eyes.gdshader Tile 11)

SURFACE_KINDS = {
    0: "cloth",
    1: "metal",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "skin",
    9: "glass",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
CAPE_PIVOT = (0.0, 0.14, 1.38)
BRIDGE_Z = 1.658
UV_SPAN = 0.307


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (high-speed stride billow & zero-clip clearance) and Sway (turn-lag drape wave)."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.072 if group_name == "Cape" else 0.048
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        # Sleek aerodynamic courier wind-cape billows crisply rearward (+Y) well clear of pack & legs
        ripple = (0.014 * np.sin(x * 16.0 + t * 5.2) + 0.007 * np.cos(x * 26.0 - t * 4.0)) * pin
        dx = 0.026 * np.sign(x) * np.clip(np.abs(x) / 0.28, 0.0, 1.0) * pin
        dy = 0.148 * pin + 0.024 * (t ** 2) * np.cos(x * 11.0) + ripple
        dz = 0.042 * pin * t + 0.008 * np.cos(x * 13.0 + t * 4.2) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.116 * pin * (0.75 + 0.25 * np.cos(t * 4.4))
        sy = 0.028 * pin * np.sin(x * 10.5 + t * 4.6)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split tactical courier hip/coat panels flare smoothly outward & rearward clear of thighs & pouch
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        ripple = 0.007 * np.sin(x * 16.0 + t * 4.4) * pin
        dx = side * 0.044 * pin + 0.004 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (0.024 + 0.036 * is_rear) * pin + ripple
        dz = 0.016 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.040 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.014 * pin * np.sin(x * 11.0 + t * 4.2)
        sz = 0.008 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.010 * np.sin(x * 14.0 + t * 4.5) * pin
        flow_delta = np.column_stack((0.010 * np.sin(t * 4.8) * pin, 0.060 * pin + ripple, 0.016 * pin * t))
        sway_delta = np.column_stack((0.042 * pin, 0.012 * pin * np.sin(x * 11.0), 0.008 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _yz_hoop(s, p, radius, thickness, tile, n=22):
    """Circular ring lying strictly in the YZ plane (flush around lateral ear, elbow, knee & ankle hubs!)."""
    x, y, z = p
    pts = [(x, y + radius * cos(tau * j / n), z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _tactical_strap(s, path, half_w, half_t, tile, trim_tile=None):
    """Flat tailored tactical harness strap hugging the torso cleanly (no round hoses!)."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.50), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.50),
        (1.0, 0.50), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.50),
    )
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x * 0.45, p.y, p.z - 1.24))
        if outward.length < 1e-4:
            outward = Vector((0.0, 0.0, 1.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        rows.append([tuple(p + across * (u * half_w) + outward * (v * half_t)) for u, v in profile])
    s.rings(rows, tile, False, True)
    if trim_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0018, trim_tile, n=5)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0030):
    """Double-sided cloth sheet with real volume, clean outward/inward normals, and optional gold piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _bevel_plate_cyl(s, cx, cy, z0, z1, r0, r1, a0, a1, thickness, tile,
                     nu=18, nv=8, y_scale=1.0, ridge_amp=0.0, side=1, smooth=True):
    """Sculpted beveled curved titanium armor plate around vertical axis (cx, cy)."""
    rows = []
    for v in np.linspace(0.0, 1.0, nv):
        z = z0 + (z1 - z0) * v
        r_base = r0 + (r1 - r0) * v
        edge_v = sin(pi * v) ** 0.35
        row = []
        for u in np.linspace(0.0, 1.0, nu):
            ang = a0 + (a1 - a0) * u
            edge_u = sin(pi * u) ** 0.28
            bevel = thickness * edge_v * edge_u
            ridge = ridge_amp * (sin(pi * u) ** 2.2) * (0.4 + 0.6 * sin(pi * v))
            r = r_base + bevel + ridge
            row.append((cx + r * cos(ang), cy + r * y_scale * sin(ang), z))
        rows.append(row if side > 0 else row[::-1])
    s.rings(rows, tile, smooth, False)
    return rows


def build(s):
    build_torso_medcase_and_pack(s)
    build_courier_cape(s)
    build_tactical_flaps(s)
    build_legs_and_boots(s)
    build_arms_and_gloves(s)
    build_head_and_half_visor(s)


def build_torso_medcase_and_pack(s):
    """Sleek tailored deep-navy/slate tactical courier suit torso (`Chest`) with:
    - Athletic tailored courier silhouette & high stand tactical zip collar
    - Integrated hinged/latched shockproof medical-courier case armored cleanly under/into the
      sculpted breastplate (hammered-brass latches, leather bumper frame, medical cross emblem,
      recessed glowing sky-cyan cryogenic-med status bar!)
    - Twin flat tactical pack harness straps + horizontal sternum retention strap (SourceCrops/28.jpg!)
    - Tactical utility belt with machined titanium buckle & 4 contoured leather hip pouches
    - Low-profile dorsal thruster/courier pack with tall right-shoulder whip comm antenna
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Tailored Deep-Navy Tactical Courier Suit Core (sleek feminine-athletic taper!)
    s.form([
        (0.790, 0.124, 0.096),
        (0.865, 0.148, 0.112),
        (0.945, 0.144, 0.110),
        (1.025, 0.130, 0.104),
        (1.115, 0.144, 0.116, -0.004),
        (1.215, 0.168, 0.130, -0.009),
        (1.305, 0.180, 0.128, -0.006),
        (1.375, 0.172, 0.108),
        (1.430, 0.100, 0.088),
    ], SUIT, 44)

    # High tailored zip-stand tactical collar (snug ergonomic height matching SourceCrops/28.jpg!)
    collar_rows = []
    for t in np.linspace(0.0, 1.0, 14):
        z_c = 1.406 + 0.106 * t
        rx = 0.094 - 0.024 * (t ** 0.85)
        ry = 0.088 - 0.020 * (t ** 0.85)
        row = []
        for a in np.linspace(0.0, tau, 36, endpoint=False):
            front = max(0.0, -sin(a))
            back = max(0.0, sin(a))
            # Slightly dipped at front throat so speaking jaw clears freely, higher sleek support at nape!
            z_mod = z_c - 0.020 * (front ** 2.0) * t + 0.012 * (back ** 1.4) * t
            row.append((rx * cos(a), ry * sin(a) - 0.004, z_mod))
        collar_rows.append(row)
    s.rings(collar_rows, ARMOR, True, True)
    s.line(collar_rows[-1] + collar_rows[-1][:1], 0.0028, GOLD_TRIM, n=6)
    # Matte obsidian-navy inner ballistic collar liner
    s.form([
        (1.445, 0.068, 0.066, -0.004),
        (1.495, 0.063, 0.063, -0.005),
        (1.516, 0.060, 0.060, -0.005),
    ], UNDERSUIT, 28)

    # Natural calibrated warm neck core rising smoothly inside collar into Orbital jaw base
    s.form([
        (1.480, 0.058, 0.058, -0.005),
        (1.528, 0.056, 0.057, -0.008),
        (1.568, 0.055, 0.056, -0.010),
    ], SKIN_NECK, 28)

    # Vertical sleek tactical suit center seam & slate-cyan side flank accents (faithful to 28.jpg!)
    for side in (-1, 1):
        flank_pts = [
            (side * 0.092, -0.102, 1.010),
            (side * 0.106, -0.114, 1.115),
            (side * 0.130, -0.116, 1.215),
            (side * 0.142, -0.094, 1.320),
        ]
        s.line(flank_pts, 0.0055, UNDERSUIT, n=6)
        s.bar(
            (side * 0.112, -0.125, 1.178),
            (side * 0.130, -0.117, 1.202),
            0.0038, CYAN_HUD, n=6, hard=True,
        )

    # 2. Sculpted Contoured Tactical Breastplate Frame (sleek tailored upper chest armor!)
    bp_rows = []
    for v in np.linspace(0.0, 1.0, 14):
        z = 1.256 + 0.130 * v
        # Tailored athletic taper toward clavicle/armpits (sleek & never boxy!)
        hw = 0.148 - 0.022 * (v ** 1.35) + 0.010 * sin(pi * v)
        row = []
        for u in np.linspace(-1.0, 1.0, 23):
            au = abs(u)
            px = hw * u
            curve_y = -0.144 + 0.068 * (au ** 1.72) + 0.018 * (v ** 1.75)
            bevel = 0.010 * (sin(pi * (0.5 + 0.5 * u)) ** 0.35) * (sin(pi * v) ** 0.45)
            contour = 0.011 * exp(-(((au - 0.42) / 0.36) ** 2) - (((v - 0.40) / 0.42) ** 2))
            # Crisp armored breastplate brow lip overhanging the top hinge of the medical case!
            overhang = 0.007 * (1.0 - au * au) * exp(-((v / 0.18) ** 2))
            py = curve_y - bevel - contour - overhang
            pz = z - 0.015 * (1.0 - au * au) * (1.0 - v)
            row.append((px, py, pz))
        bp_rows.append(row)
    s.rings(bp_rows, ARMOR, True, False)
    s.line(bp_rows[0], 0.0038, TITANIUM, n=6)
    s.line(bp_rows[-1], 0.0030, GOLD_TRIM, n=6)

    # 3. SIGNATURE FEATURE: INTEGRATED HINGED/LATCHED SHOCKPROOF MEDICAL-COURIER CASE UNDER THE BREASTPLATE!
    # ("The courier carries medicine in a shockproof case under the breastplate.")
    # Armored shock-absorbing contoured clamshell case nestled cleanly into the lower breastplate/sternum bay
    # (z = 1.088..1.252, width ±0.088, curving anatomically over the solar plexus & lower ribs!)
    case_z0, case_z1 = 1.092, 1.248
    # A. Outer shock-absorbing dark saddle-leather & ballistic bumper perimeter gasket
    bumper_rows = []
    for v in np.linspace(0.0, 1.0, 10):
        z = case_z0 - 0.008 + (case_z1 - case_z0 + 0.016) * v
        hw = 0.084 + 0.014 * (v ** 0.85)
        row = []
        for u in np.linspace(-1.0, 1.0, 19):
            px = hw * u
            py = -0.144 - 0.012 * v + 0.030 * (u * u) - 0.006 * (sin(pi * v) ** 0.4)
            row.append((px, py, z))
        bumper_rows.append(row)
    s.rings(bumper_rows, LEATHER, False, False)
    # Shock-absorbing molded corner bumper pads at all 4 corners of the medical case
    for sx in (-1, 1):
        for sz, bw, by in ((case_z0 - 0.004, 0.082, -0.132), (case_z1 + 0.004, 0.094, -0.142)):
            s.block((sx * bw, by, sz), (0.015, 0.015, 0.014), UNDERSUIT, 0.28)
            s.block((sx * bw, by - 0.010, sz), (0.008, 0.006, 0.008), GOLD_TRIM, 0.24)

    # B. Contoured Brushed-Titanium Shockproof Medical Case Clamshell Lid (proud +10mm over bumper)
    lid_rows = []
    for v in np.linspace(0.0, 1.0, 12):
        z = case_z0 + (case_z1 - case_z0) * v
        hw = 0.076 + 0.012 * (v ** 0.85)
        row = []
        for u in np.linspace(-1.0, 1.0, 19):
            px = hw * u
            edge_u = sin(pi * (0.5 + 0.5 * u)) ** 0.25
            edge_v = sin(pi * v) ** 0.28
            py = -0.152 - 0.011 * v + 0.026 * (u * u) - 0.012 * edge_u * edge_v
            row.append((px, py, z))
        lid_rows.append(row)
    s.rings(lid_rows, ARMOR, False, False)
    s.line(lid_rows[0], 0.0032, TITANIUM, n=6)
    s.line(lid_rows[-1], 0.0032, TITANIUM, n=6)
    for edge in (0, -1):
        s.line([r[edge] for r in lid_rows], 0.0030, TITANIUM, n=6)

    # C. Crisp Recessed Cryogenic-Med Status Viewport Window & Glowing Sky-Cyan Status Bar (upper case!)
    s.block((0.0, -0.168, 1.214), (0.056, 0.008, 0.016), TITANIUM, 0.22)
    s.block((0.0, -0.174, 1.214), (0.046, 0.005, 0.011), VISOR_GLASS, 0.16)
    # Segmented glowing sky-cyan cryogenic temperature/integrity status bars!
    s.block((-0.014, -0.178, 1.214), (0.026, 0.003, 0.0055), CYAN_HUD, 0.14)
    s.block((0.024, -0.178, 1.214), (0.006, 0.003, 0.0055), CYAN_HUD, 0.14)
    s.block((0.036, -0.178, 1.214), (0.005, 0.003, 0.0055), GOLD_TRIM, 0.14)

    # D. Crisp Subtle Tactical Medical Cross Emblem embossed on center clamshell lid!
    s.block((0.0, -0.169, 1.158), (0.022, 0.006, 0.022), UNDERSUIT, 0.22)
    s.block((0.0, -0.174, 1.158), (0.016, 0.004, 0.0055), TITANIUM, 0.18)
    s.block((0.0, -0.174, 1.158), (0.0055, 0.004, 0.016), TITANIUM, 0.18)
    s.orb((0.0, -0.177, 1.158), (0.0036, 0.0022, 0.0036), CYAN_HUD, 8, 5)

    # E. Four Heavy Hammered-Brass Hinged Quick-Release Latches securing the shockproof case!
    for side in (-1, 1):
        # Upper twin hinge knuckles anchoring case cleanly under the breastplate rim
        s.bar(
            (side * 0.044, -0.164, 1.250),
            (side * 0.068, -0.158, 1.250),
            0.0072, GOLD_TRIM, n=12,
        )
        s.hoop((side * 0.056, -0.161, 1.250), 0.0085, 0.0022, TITANIUM, False, 12)
        # Lower twin hammered-brass cam-action compression latches locking the case bottom
        s.block((side * 0.048, -0.156, 1.096), (0.012, 0.011, 0.018), GOLD_TRIM, 0.24)
        s.block((side * 0.048, -0.166, 1.098), (0.007, 0.005, 0.010), TITANIUM, 0.20)
        # Lateral compression toggle-latches gripping left & right sides of the clamshell
        s.block((side * 0.088, -0.138, 1.168), (0.010, 0.014, 0.022), GOLD_TRIM, 0.24)
        s.bar(
            (side * 0.094, -0.138, 1.158),
            (side * 0.094, -0.138, 1.178),
            0.0032, TITANIUM, n=8,
        )

    # 4. Twin Flat Tactical Pack Harness Straps + Horizontal Sternum Retention Strap (EXACT 28.jpg!)
    for side in (-1, 1):
        harness = [
            (side * 0.098, -0.132, 1.235),
            (side * 0.118, -0.118, 1.335),
            (side * 0.128, -0.052, 1.402),
            (side * 0.122,  0.052, 1.404),
            (side * 0.106,  0.132, 1.340),
        ]
        _tactical_strap(s, harness, 0.019, 0.0068, LEATHER, trim_tile=ARMOR)
        # Hammered-brass D-ring / adjustment clasp on each shoulder strap
        s.block((side * 0.116, -0.126, 1.325), (0.016, 0.009, 0.011), GOLD_TRIM, 0.22)
    # Iconic horizontal sternum retention strap bridging the shoulder harness above the medical case!
    sternum_strap = [
        (-0.118, -0.132, 1.322),
        (-0.056, -0.156, 1.322),
        ( 0.000, -0.162, 1.322),
        ( 0.056, -0.156, 1.322),
        ( 0.118, -0.132, 1.322),
    ]
    _tactical_strap(s, sternum_strap, 0.012, 0.0055, LEATHER, trim_tile=TITANIUM)
    s.block((0.0, -0.168, 1.322), (0.018, 0.008, 0.014), TITANIUM, 0.22)
    s.block((0.0, -0.174, 1.322), (0.008, 0.004, 0.009), GOLD_TRIM, 0.20)

    # 5. Tailored Tactical Utility Belt, Machined Titanium Buckle & 4 Contoured Pouches (EXACT 28.jpg!)
    s.form([
        (0.942, 0.152, 0.120),
        (0.958, 0.156, 0.124),
        (0.996, 0.156, 0.124),
        (1.012, 0.150, 0.118),
    ], LEATHER, 40)
    for h_rim in (0.948, 1.006):
        s.hoop((0.0, 0.0, h_rim), 0.142, 0.0022, ARMOR, False, 32)
    # Crisp machined satin-titanium rectangular tactical belt buckle (EXACT match to 28.jpg!)
    s.block((0.0, -0.129, 0.977), (0.034, 0.012, 0.028), TITANIUM, 0.24)
    s.block((0.0, -0.139, 0.977), (0.020, 0.005, 0.018), ARMOR, 0.20)
    s.block((0.0, -0.143, 0.977), (0.004, 0.004, 0.020), GOLD_TRIM, 0.18)

    # 4 Sleek Contoured Tactical Hip Pouches (2 per side, matching SourceCrops/28.jpg!)
    for side in (-1, 1):
        for px_o, py_o, yaw_p, pw in ((0.106, -0.108, 0.42, 0.028), (0.152, -0.056, 1.08, 0.030)):
            ca, sa = cos(side * yaw_p), sin(side * yaw_p)
            cx_p, cy_p, cz_p = side * px_o, py_o, 0.968
            s.block((cx_p, cy_p, cz_p), (pw, 0.022, 0.040), LEATHER, 0.26)
            s.block((cx_p + side * 0.003 * sa, cy_p - 0.009 * ca, cz_p + 0.014), (pw * 1.04, 0.018, 0.018), ARMOR, 0.24)
            s.orb((cx_p + side * 0.009 * sa, cy_p - 0.023 * ca, cz_p + 0.005), (0.0045, 0.0038, 0.0045), GOLD_TRIM, 8, 5)

    # 6. Low-Profile Dorsal Courier / Micro-Thruster Pack & Right-Shoulder Whip Comm Antenna (EXACT 28.jpg!)
    # Sleek tapered brushed-titanium dorsal pack tucked neatly between shoulder blades
    s.block((0.0, 0.156, 1.268), (0.104, 0.046, 0.132), ARMOR, 0.34)
    s.block((0.0, 0.194, 1.270), (0.078, 0.015, 0.102), TITANIUM, 0.30)
    # Recessed spine vents + glowing sky-cyan courier telemetry charge strip
    for z_v in (1.210, 1.236, 1.262, 1.288, 1.314):
        s.block((0.0, 0.209, z_v), (0.048, 0.004, 0.006), UNDERSUIT, 0.16)
    s.block((0.0, 0.211, 1.268), (0.008, 0.004, 0.062), CYAN_HUD, 0.16)
    # Top aerodynamic dorsal courier pod cylinder & twin low-profile micro-thruster stabilizer vents
    s.bar((-0.072, 0.158, 1.404), (0.072, 0.158, 1.404), 0.028, TITANIUM, 0.028, n=18)
    for side in (-1, 1):
        s.orb((side * 0.072, 0.158, 1.404), (0.024, 0.028, 0.028), ARMOR, 14, 8)
        s.hoop((side * 0.052, 0.158, 1.404), 0.030, 0.0036, GOLD_TRIM, True, 18)
        # Compact bottom-corner micro-thruster stabilizer nozzles (angled down-back)
        s.bar(
            (side * 0.076, 0.164, 1.158),
            (side * 0.084, 0.186, 1.116),
            0.020, UNDERSUIT, 0.024, n=16,
        )
        s.hoop((side * 0.084, 0.186, 1.116), 0.024, 0.0032, GOLD_TRIM, False, 16)
        s.orb((side * 0.084, 0.186, 1.118), (0.015, 0.015, 0.008), CYAN_HUD, 10, 6)

    # Iconic Tall Right-Shoulder Whip Comm Antenna (x = -0.098 = character's right / viewer's left, EXACT 28.jpg!)
    s.bar((-0.096, 0.148, 1.388), (-0.100, 0.148, 1.448), 0.013, ARMOR, 0.009, n=14)
    s.hoop((-0.098, 0.148, 1.434), 0.011, 0.0024, GOLD_TRIM, False, 14)
    s.line([
        (-0.100, 0.148, 1.448),
        (-0.114, 0.152, 1.540),
        (-0.130, 0.158, 1.635),
    ], 0.0052, TITANIUM, 0.0024, n=8)
    s.orb((-0.130, 0.158, 1.637), (0.0052, 0.0052, 0.0052), CYAN_HUD, 10, 6)


def build_courier_cape(s):
    """Sleek double-sided flowing asymmetric deep-navy/slate speed-courier wind-cape/scarf (`Cape`,
    pivot (0, 0.14, 1.38)) with warm gold/copper trim piping — draped cleanly behind the dorsal
    courier pack with custom `cloth_keys()` (`Flow`/`Sway`) and ZERO clipping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 36, 48
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = asymmetric wind-swept tail hem, 1 = collar/shoulder yoke
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (character right), 1 = +X (character left)

    for v in vs:
        drop = 1.0 - v
        # Anchors cleanly onto upper shoulders/yoke (v->1 -> y=0.156) then arches smoothly behind the dorsal pack!
        top_tuck = -0.044 * (v ** 3.2)
        pack_clear = 0.056 * exp(-((drop - 0.20) / 0.20) ** 2)
        y_base = 0.194 + top_tuck + pack_clear + 0.044 * sin(drop * pi * 0.72) + 0.030 * (drop ** 1.35)

        # Asymmetric speed-courier silhouette: broader swept tail toward character's left (+X), sleek cut on right (-X)!
        x_left_edge = -0.158 - 0.028 * (drop ** 0.85)   # shorter/tapered right-side cut
        x_right_edge = 0.172 + 0.072 * (drop ** 0.90)   # longer sweeping wind-scarf left side!

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            # Soft shoulder wrap near top so cape links cleanly behind collar & straps
            wrap = -0.042 * (su * su) * (0.18 + 0.82 * (v ** 1.45))

            # Crisp wind-swept aerodynamic courier folds
            pleat_env = (drop ** 1.05) * (0.85 + 0.15 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(6.0 * pi * u + 0.25)
                + 0.009 * sin(11.0 * pi * u - 0.40 * drop)
                + 0.004 * cos(17.0 * pi * u + 0.65 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(6.0 * pi * u) * pleat_env

            # Signature asymmetric diagonal speed-courier hem:
            # High dynamic slash on character-right (z ≈ 0.68) sweeping smoothly down to mid-calf on left (z ≈ 0.38)!
            z_hem = 0.675 - 0.295 * (u ** 1.18) + 0.012 * sin(7.0 * pi * u)
            z_top = 1.394 - 0.012 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = x_left_edge + (x_right_edge - x_left_edge) * u + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0068, z + 0.0022 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=SUIT, inner_tile=LINING, hem_tile=GOLD_TRIM, hem_radius=0.0032)
    # Crisp second subtle gold-trimmed courier racing stripe near the diagonal hem!
    s.line(outer_rows[2], 0.0018, GOLD_TRIM, n=5)
    # Sleek titanium-trimmed outer edges & collar yoke anchor bar
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0026, ARMOR, n=5)
    s.line(outer_rows[-1], 0.0068, ARMOR, n=8)
    for side in (-1, 1):
        s.orb((side * 0.148, 0.180, 1.380), (0.011, 0.009, 0.011), GOLD_TRIM, 12, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_tactical_flaps(s):
    """Split double-sided flowing tactical courier hip/coat panels (`Flap0`/`Flap1`,
    pivots (±0.095, 0, 0.913)) with warm gold/copper edge piping & custom `cloth_keys()`.

    Parted generously around the front & outer thighs (`ang` from -0.45 rad outer flank to +1.62 rad rear)
    so the tailored tactical thigh suit, belt buckle, and strapped right-thigh courier med-pouch stay
    100% visible with ZERO thigh, knee, or pouch clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 24, 28
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Starts cleanly behind outer-front thigh (-0.42 rad) and sweeps smoothly to rear (+1.62 rad)
                # Leaves front tactical thighs & right-thigh courier pouch completely unobstructed!
                front_part = 0.24 * (drop ** 0.90) * ((1.0 - u) ** 1.30)
                ang = -0.42 + front_part + u * (2.04 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.009 * sin(5.0 * pi * u + 0.35 * drop)
                    + 0.004 * cos(10.0 * pi * u - 0.50 * drop)
                ) * (drop ** 1.10)

                # Generous radial clearance (+40mm beyond thighs & right-thigh med-pouch!)
                r_x = 0.122 + 0.036 * (drop ** 0.92) + 0.012 * (drop ** 2.0) + pleat
                r_y = 0.122 + (0.032 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                # Sleek angled mid-thigh courier coat tail (z = 0.565..0.635, well above knees!)
                front_lift = 0.058 * ((1.0 - u) ** 1.55)
                z_hem = 0.565 + front_lift + 0.014 * is_back + 0.005 * sin(6.0 * pi * u)
                z_top = 0.942
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.012 * drop)
                cy = 0.010 + 0.008 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.018:
                    px = side * 0.018

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0062) * ca
                if side * ix < 0.020:
                    ix = side * 0.020
                i_row.append((ix, cy + max(0.02, r_y - 0.0062) * sa, z + 0.0020 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=SUIT, inner_tile=LINING, hem_tile=GOLD_TRIM, hem_radius=0.0030)
        # Leading edge warm gold/copper trim piping + subtle brushed-titanium waist hanger clasp
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0032, GOLD_TRIM, n=6)
        s.line(outer_rows[2], 0.0016, TITANIUM, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Tailored deep-navy tactical leggings, strapped right-thigh courier med-pouch, articulated
    brushed-titanium hexagonal knee guards, sleek crested aerodynamic courier shin greaves, and
    high-speed courier boots with glowing sky-cyan heel accents — faithful to SourceCrops/28.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH (Thigh0 / Thigh1, pivot (±0.095, 0, 0.913))
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Fitted tailored deep-navy tactical courier leggings (athletic tapered silhouette!)
        s.form([
            (0.466, 0.060, 0.064),
            (0.560, 0.068, 0.072),
            (0.690, 0.075, 0.080),
            (0.820, 0.080, 0.086),
            (0.918, 0.082, 0.088),
        ], SUIT, 32, x=x)

        # Sleek contoured outer-front thigh armor seam strip & subtle cyan upper-hip node (EXACT 28.jpg!)
        thigh_plate = _bevel_plate_cyl(
            s, x, 0.0, 0.545, 0.855, 0.068, 0.081,
            (-2.15 if side > 0 else -0.99),
            (-0.45 if side > 0 else -2.69),
            0.005, ARMOR, nu=16, nv=10, y_scale=1.06, ridge_amp=0.004, side=side,
        )
        s.line(thigh_plate[0], 0.0026, UNDERSUIT, n=5)
        s.orb((x + side * 0.048, -0.066, 0.856), (0.0048, 0.0032, 0.0048), CYAN_HUD, 8, 5)

        # RIGHT THIGH (-X, k==0): Iconic Strapped Courier Holster / Med-Pouch (EXACT SourceCrops/28.jpg!)
        # Positioned on outer-front right thigh cleanly ahead of Flap0 so it never clips!
        if k == 0:
            hx, hy, hz = x - 0.078, -0.042, 0.722
            # Twin angled tactical leather leg straps wrapping around thigh
            for z_st in (0.686, 0.742):
                s.form([(z_st, 0.082, 0.086), (z_st + 0.016, 0.082, 0.086)], LEATHER, 26, x=x)
            # Sleek contoured drop-leg courier med-pouch / data holster
            s.block((hx, hy, hz), (0.020, 0.036, 0.076), LEATHER, 0.28)
            s.block((hx - 0.014, hy - 0.004, hz + 0.022), (0.009, 0.030, 0.034), ARMOR, 0.26)
            s.orb((hx - 0.021, hy - 0.004, hz + 0.008), (0.0048, 0.0048, 0.0048), GOLD_TRIM, 8, 5)
            s.block((hx - 0.021, hy - 0.004, hz + 0.028), (0.003, 0.014, 0.004), CYAN_HUD, 0.15)

        # =====================================================================
        # SHIN & AERODYNAMIC COURIER GREAVE (Shin0 / Shin1, pivot (±0.095, 0, 0.485))
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Articulated ballistic knee joint & sleek YZ-plane brushed-titanium pivot hubs
        s.orb((x, 0.0, 0.480), (0.060, 0.066, 0.060), UNDERSUIT, 24, 14)
        for hs in (-1, 1):
            s.bar((x + hs * 0.056, -0.004, 0.480), (x + hs * 0.068, -0.004, 0.480), 0.018, ARMOR, n=18)
            s.bar((x + hs * 0.067, -0.004, 0.480), (x + hs * 0.072, -0.004, 0.480), 0.011, TITANIUM, n=16)
            _yz_hoop(s, (x + hs * 0.069, -0.004, 0.480), 0.015, 0.0022, GOLD_TRIM, 18)

        s.form([
            (0.064, 0.046, 0.052),
            (0.145, 0.052, 0.058),
            (0.255, 0.062, 0.070, 0.009),
            (0.375, 0.064, 0.072, 0.005),
            (0.455, 0.058, 0.066),
        ], UNDERSUIT, 28, x=x)

        # Sculpted Beveled Hexagonal Brushed-Titanium Kneecap Guard (EXACT SourceCrops/28.jpg!)
        kp_outline = [
            (0.0, 1.00), (0.82, 0.56), (0.78, -0.46),
            (0.0, -1.00), (-0.78, -0.46), (-0.82, 0.56),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.060), (1.04, -0.080), (0.78, -0.095), (0.36, -0.100)):
            kp_rows.append([
                (x + 0.048 * rad_s * ux, y_off + 0.014 * (ux * ux), 0.480 + 0.054 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, ARMOR, False, True)
        s.line([kp_rows[1][j] for j in range(6)] + [kp_rows[1][0]], 0.0030, TITANIUM, n=6)

        # Sleek Aerodynamic Tapered Courier Shin Greave with Sharp Front Crest (EXACT 28.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.086 + 0.332 * t
            rx = 0.050 + 0.020 * sin(pi * (0.20 + 0.70 * t))
            ry = 0.058 + 0.022 * sin(pi * (0.18 + 0.72 * t))
            row = []
            for u in np.linspace(0.0, 1.0, 24):
                ang = -pi * 1.24 + u * (pi * 1.48)
                ridge = 0.010 * max(0.0, -sin(ang)) ** 3.0
                row.append((x + rx * cos(ang), (ry + ridge) * sin(ang) + 0.004 * sin(pi * t), z))
            greave_rows.append(row)
        s.rings(greave_rows, ARMOR, True, False)
        s.line(
            [(x, -(0.069 + 0.022 * sin(pi * (0.18 + 0.72 * t))), 0.094 + 0.316 * t) for t in np.linspace(0.0, 1.0, 10)],
            0.0036, TITANIUM, n=6,
        )
        s.line(greave_rows[-1], 0.0032, TITANIUM, n=6)
        _bevel_plate_cyl(s, x, 0.008, 0.140, 0.370, 0.056, 0.068, 0.65, 2.49, 0.006, SUIT, nu=14, nv=7, y_scale=1.08)

        # =====================================================================
        # FOOT / SLEEK HIGH-SPEED COURIER BOOT (Foot0 / Foot1, pivot (±0.095, 0, 0.078))
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Sleek streamlined low-profile high-speed courier rubber grip sole
        s.form([
            (0.002, 0.058, 0.128, -0.052),
            (0.014, 0.062, 0.132, -0.054),
            (0.024, 0.060, 0.128, -0.052),
        ], UNDERSUIT, 28, x=x)
        # Aerodynamic sculpted slate-titanium courier boot upper
        s.form([
            (0.022, 0.058, 0.124, -0.052),
            (0.048, 0.060, 0.118, -0.048),
            (0.074, 0.054, 0.096, -0.030),
            (0.104, 0.048, 0.070, -0.006),
        ], ARMOR, 28, x=x)
        # Streamlined armored toe cap & brushed-titanium instep aero-bridge
        s.orb((x, -0.128, 0.038), (0.054, 0.048, 0.026), UNDERSUIT, 22, 12)
        s.block((x, -0.086, 0.070), (0.038, 0.032, 0.015), TITANIUM, 0.30)
        # Iconic Glowing Sky-Cyan Courier Heel Thruster / Accent Strip (EXACT touch from SourceCrops/28.jpg!)
        s.block((x + side * 0.042, 0.048, 0.038), (0.012, 0.026, 0.012), VISOR_GLASS, 0.22)
        s.block((x + side * 0.047, 0.052, 0.038), (0.005, 0.020, 0.006), CYAN_HUD, 0.16)
        # Sleek YZ-plane ankle joint hub with warm gold fastener ring
        s.bar((x + side * 0.048, 0.002, 0.078), (x + side * 0.058, 0.002, 0.078), 0.015, TITANIUM, n=16)
        _yz_hoop(s, (x + side * 0.059, 0.002, 0.078), 0.012, 0.0022, GOLD_TRIM, 16)


def build_arms_and_gloves(s):
    """Aerodynamic low-profile shoulder pauldrons (`Upper0/1`), tapered titanium forearm vambraces
    with iconic glowing sky-cyan right-forearm courier telemetry display (`Fore0/1`), and sleek
    articulated tactical gloves (`Palm0/1` + `Digits0/1`) — faithful to SourceCrops/28.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # UPPER ARM & AERODYNAMIC SHOULDER PAULDRON (Upper0 / Upper1)
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Fitted tailored deep-navy upper sleeve + smooth sealed deltoid joint core
        s.orb((x, 0.0, 1.356), (0.066, 0.068, 0.066), UNDERSUIT, 22, 12)
        s.form([
            (1.046, 0.048, 0.052),
            (1.135, 0.054, 0.058),
            (1.255, 0.062, 0.066),
            (1.365, 0.066, 0.070),
        ], SUIT, 28, x=x)

        # Sleek Fitted Aerodynamic Brushed-Titanium Shoulder Pauldron Cap (zero boxy top gap!)
        p_rows = []
        for v in np.linspace(0.0, 1.0, 16):
            z = 1.268 + 0.150 * (v ** 0.86)
            # Smooth rounded dome curve hugging deltoid cleanly inward at shoulder crown
            r_out = 0.078 * sin(pi * (0.14 + 0.80 * v)) + 0.015 * (1.0 - v)
            row = []
            for u in np.linspace(0.0, 1.0, 24):
                ang = -1.48 + u * 2.96
                ca, sa = cos(ang), sin(ang)
                ridge = 0.005 * (sin(pi * u) ** 2.4) * sin(pi * v)
                px = x + side * (r_out + ridge) * ca - side * 0.042 * (v ** 1.55)
                py = (r_out * 1.03 + ridge * 0.5) * sa
                row.append((px, py, z))
            p_rows.append(row if side > 0 else row[::-1])
        s.rings(p_rows, ARMOR, True, False)
        s.line(p_rows[0], 0.0032, TITANIUM, n=6)
        s.line(p_rows[-1], 0.0026, GOLD_TRIM, n=6)
        # Sleek outer shoulder circular courier insignia hub
        s.bar((x + side * 0.072, -0.016, 1.346), (x + side * 0.084, -0.018, 1.346), 0.015, TITANIUM, n=18)
        _yz_hoop(s, (x + side * 0.085, -0.018, 1.346), 0.012, 0.0022, GOLD_TRIM, 18)

        # Curved outer-bicep titanium trim lame + slim cyan speed stripe on right bicep (EXACT 28.jpg!)
        bicep_lame = _bevel_plate_cyl(
            s, x, 0.0, 1.138, 1.262, 0.056, 0.066,
            (-1.05 if side > 0 else (pi + 1.05)),
            ( 1.05 if side > 0 else (pi - 1.05)),
            0.006, ARMOR, nu=16, nv=8, y_scale=1.04, ridge_amp=0.004, side=side,
        )
        s.line(bicep_lame[-1], 0.0024, TITANIUM, n=5)
        if k == 0:
            s.bar((x - 0.066, -0.014, 1.170), (x - 0.071, -0.016, 1.232), 0.0032, CYAN_HUD, n=6, hard=True)

        # =====================================================================
        # FOREARM VAMBRACES & CYAN TELEMETRY DISPLAY (Fore0 / Fore1)
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Articulated ballistic elbow joint + YZ-plane pivot cap
        s.orb((x, 0.0, 1.058), (0.050, 0.054, 0.052), UNDERSUIT, 22, 12)
        s.bar((x + side * 0.044, 0.004, 1.058), (x + side * 0.058, 0.004, 1.058), 0.018, ARMOR, n=18)
        _yz_hoop(s, (x + side * 0.059, 0.004, 1.058), 0.014, 0.0022, CYAN_HUD if k == 0 else GOLD_TRIM, 18)

        # Fitted dark ballistic forearm core
        s.form([
            (0.790, 0.036, 0.040),
            (0.845, 0.043, 0.047),
            (0.955, 0.053, 0.057),
            (1.032, 0.054, 0.058),
        ], UNDERSUIT, 26, x=x)

        # Sleek Tapered Brushed-Titanium Courier Forearm Vambrace (EXACT SourceCrops/28.jpg!)
        vam_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.808 + 0.218 * t
            r_v = 0.044 + 0.017 * (t ** 0.78) + 0.0035 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang_off = (u - 0.5) * 3.80
                ang = (0.0 if side > 0 else pi) + ang_off * side
                ridge = 0.006 * (sin(pi * u) ** 2.6) * sin(pi * t)
                row.append((x + (r_v + ridge) * cos(ang), 1.05 * (r_v + ridge) * sin(ang), z))
            vam_rows.append(row if side > 0 else row[::-1])
        s.rings(vam_rows, ARMOR, True, False)
        s.line(vam_rows[0], 0.0032, TITANIUM, n=6)
        s.line(vam_rows[-1], 0.0032, GOLD_TRIM, n=6)

        # Iconic Glowing Sky-Cyan Forearm Telemetry Strip (prominent on right forearm k==0, sleek accent on left k==1!)
        strip_len = 0.046 if k == 0 else 0.024
        s.block((x + side * 0.054, -0.018, 0.892), (0.009, 0.016, strip_len + 0.010), TITANIUM, 0.24)
        s.block((x + side * 0.060, -0.020, 0.892), (0.005, 0.010, strip_len), VISOR_GLASS, 0.18)
        s.block((x + side * 0.063, -0.021, 0.892), (0.003, 0.006, strip_len * 0.82), CYAN_HUD, 0.15)
        s.hoop((x, 0.0, 0.812), 0.044, 0.0036, GOLD_TRIM, False, 24)

        # =====================================================================
        # SLEEK ARTICULATED TACTICAL COURIER GLOVES (Palm0/1 + Digits0/1)
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Fitted tactical glove palm
        s.form([
            (0.714, 0.036, 0.018),
            (0.732, 0.044, 0.022),
            (0.758, 0.041, 0.024, -0.002),
            (0.784, 0.035, 0.025, -0.002),
            (0.806, 0.032, 0.024),
        ], UNDERSUIT, 26, x=x)
        # Sleek brushed-titanium dorsal hand guard & warm gold knuckle bar
        s.block((x + side * 0.005, 0.015, 0.756), (0.030, 0.009, 0.026), ARMOR, 0.28)
        s.block((x + side * 0.005, 0.019, 0.728), (0.032, 0.006, 0.008), GOLD_TRIM, 0.24)

        # Articulated tactical thumb
        s.orb((x - side * 0.023, -0.009, 0.760), (0.016, 0.015, 0.024), LEATHER, 14, 10, -0.26 * side)
        s.line([
            (x - side * 0.025, -0.008, 0.768),
            (x - side * 0.046, -0.020, 0.744),
            (x - side * 0.055, -0.033, 0.718),
            (x - side * 0.048, -0.044, 0.700),
        ], 0.0124, UNDERSUIT, 0.0082, 12)
        s.orb((x - side * 0.046, -0.020, 0.744), (0.010, 0.010, 0.010), ARMOR, 10, 6)
        s.orb((x - side * 0.048, -0.044, 0.700), (0.0078, 0.0078, 0.0078), TITANIUM, 10, 6)

        for j in range(4):
            dx = side * (j - 1.5) * 0.0205
            s.orb((x + dx, 0.012, 0.724), (0.009, 0.009, 0.010), ARMOR if j in (1, 2) else TITANIUM, 10, 6)

        # Four naturally curled articulated tactical glove fingers (Digits0 / Digits1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0205
            short = ((j - 1.2) ** 2) * 0.0050
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.007, 0.684 + short),
                (x + dx * 1.08, -0.025, 0.654 + short),
                (x + dx * 1.02, -0.044, 0.644 + short),
            ]
            s.line(f_path, 0.0102, UNDERSUIT, 0.0074, 12)
            for j_idx, joint in enumerate(f_path[1:3]):
                s.orb(joint, (0.0094, 0.0098, 0.0098), ARMOR if j_idx == 0 else TITANIUM, 10, 6)


def _orbital_face(s, z):
    """High-resolution realistic female cyber-courier face (`Orbital`) registered to outrider_eyes.gdshader.

    With `arborist=true` (automatic for #28 in voyager_registry.gd):
    - Lower jaw & chin vertices automatically articulate downward (-14mm * voice) when speaking!
    - Mouth smoothly blends Tile 3 (closed) -> Tile 11 (clearly articulated speaking mouth) during Reply!
    - Realistic nose tip, cheeks, titanium jaw micro-seams, lips, and chin sit 100% unobstructed
      beneath the sleek curved midnight-glass cybernetic half-visor!
    """
    s.group("Orbital", HEAD_PIVOT)
    w = 0.108  # Sculpted athletic-feminine facial contour matching v28_face.png!
    profile = [
        (-0.142, 0.21, 0.044, -0.055),
        (-0.125, 0.42, 0.072, -0.041),
        (-0.096, 0.62, 0.096, -0.025),
        (-0.060, 0.78, 0.116, -0.015),
        (-0.026, 0.91, 0.128, -0.007),
        ( 0.016, 0.96, 0.132, -0.005),
        ( 0.056, 0.98, 0.132, -0.005),
        ( 0.098, 0.92, 0.128,  0.002),
        ( 0.138, 0.71, 0.102,  0.006),
        ( 0.164, 0.27, 0.054,  0.006),
    ]
    heights, *curves = zip(*profile)
    angles = list(np.linspace(0.0, tau, 88, endpoint=False))
    rows = []
    for h in np.linspace(-0.142, 0.164, 59):
        size, d, dy = [np.interp(h, heights, curve) for curve in curves]
        row = []
        for a in angles:
            x = w * size * cos(a)

            def bump(cx, cy, rx, ry):
                return exp(-((abs(x) - cx) / rx) ** 2 - ((h - cy) / ry) ** 2)

            nose = 0.022 * bump(0.0, -0.020, 0.012, 0.050) + 0.016 * bump(0.0, -0.039, 0.017, 0.012)
            cheeks = (
                0.0135 * bump(0.056, -0.022, 0.033, 0.031)
                + 0.0075 * bump(0.046, 0.039, 0.038, 0.015)
                + 0.0055 * bump(0.046, 0.007, 0.023, 0.011)
                + 0.0038 * bump(0.046, 0.022, 0.028, 0.005)
            )
            hollow = 0.0105 * bump(0.046, 0.007, 0.030, 0.016) + 0.0072 * bump(0.068, -0.066, 0.019, 0.027)
            mouth_chin = (
                0.0078 * bump(0.0, -0.084, 0.033, 0.013)
                + 0.0052 * bump(0.0, -0.119, 0.021, 0.016)
                - 0.0036 * bump(0.0, -0.102, 0.022, 0.008)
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


def build_head_and_half_visor(s):
    """Sleek open-jaw cyber-courier half-helmet (`Head`, pivot (0, 0, 1.483)) + curved glossy
    midnight-glass half-visor framed in brushed titanium & warm gold/copper trim with glowing
    sky-cyan HUD accents + swept-back dark tactical hair + 100% EXPOSED realistic lower face,
    titanium jaw micro-seams, and live-articulated speaking jaw (`Orbital`)!
    """
    s.group("Head", HEAD_PIVOT)
    z = BRIDGE_Z  # 1.658 (exact eye/bridge level for Orbital & outrider_eyes.gdshader!)

    # 1. Seam-Free Photorealistic Orbital Human Face (v28_face.png + live articulating jaw!)
    _orbital_face(s, z)

    # 2. Sleek Swept-Back Dark Tactical Hair Framing Temples & Nape (peeks cleanly beneath half-helmet!)
    # Smooth layered dark tactical hair hugging the rear skull & nape cleanly down to the high collar!
    hair_rows = []
    for t in np.linspace(0.0, 1.0, 20):
        z_h = z - 0.146 + 0.270 * t
        rx = 0.088 * sin(pi * (0.28 + 0.60 * t)) + 0.024
        ry = 0.114 * sin(pi * (0.26 + 0.62 * t)) + 0.026
        row = []
        # Covers rear & sides behind ears (-0.05 rad .. pi+0.05 rad), zero overlap on front cheeks/jaw!
        for a in np.linspace(-0.04, pi + 0.04, 38):
            ca, sa = cos(a), sin(a)
            nape_sweep = 0.016 * exp(-((t - 0.22) / 0.20) ** 2) * max(0.0, sa)
            strand = 0.0032 * sin(14.0 * a + t * 5.0) * (1.0 - 0.6 * t)
            row.append(((rx + strand) * ca, 0.012 + (ry + nape_sweep + strand) * sa, z_h))
        hair_rows.append(row)
    s.rings(hair_rows, UNDERSUIT, True, False)
    # Sleek tucked swept-back dark tactical chignon / low courier knot behind helmet nape with gold clasp!
    s.orb((0.0, 0.138, z - 0.088), (0.050, 0.040, 0.048), UNDERSUIT, 22, 12)
    s.hoop((0.0, 0.128, z - 0.086), 0.044, 0.0036, GOLD_TRIM, True, 20)

    # 3. Aerodynamic Brushed-Titanium & Slate Open-Jaw Half-Helmet Shell (EXACT SourceCrops/28.jpg!)
    # Generously clears the entire Orbital skull cranium (+16..24mm margin at crown — ZERO poke-through!)
    dome_prof = [
        # (dz,     rx,    ry,    y_off, a_start)
        (-0.090, 0.110, 0.138,  0.010,  0.34),  # Rear nape rim behind ears
        (-0.050, 0.118, 0.142,  0.008,  0.14),  # Ear-pod level
        (-0.006, 0.122, 0.144,  0.004, -0.18),  # Temple visor anchor level
        ( 0.036, 0.124, 0.146,  0.002, -pi * 0.50),  # Full wrap above curved visor brow!
        ( 0.078, 0.122, 0.145,  0.002, -pi * 0.50),  # Upper forehead (generous skull clearance!)
        ( 0.118, 0.114, 0.136,  0.004, -pi * 0.50),  # Upper cranium (zero Orbital poke-through!)
        ( 0.152, 0.094, 0.112,  0.005, -pi * 0.50),  # Crown shoulder
        ( 0.174, 0.058, 0.070,  0.006, -pi * 0.50),  # Crown cap
        ( 0.188, 0.014, 0.018,  0.006, -pi * 0.50),  # Apex
    ]
    dzs = [p[0] for p in dome_prof]
    rxs = [p[1] for p in dome_prof]
    rys = [p[2] for p in dome_prof]
    yos = [p[3] for p in dome_prof]
    asts = [p[4] for p in dome_prof]

    # Build upper full-wrap dome cap (dz = 0.032..0.188) cleanly above the half-visor!
    cap_rows = []
    for dz in np.linspace(0.032, 0.188, 28):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            brow_dip = 0.010 * (front ** 2.2) * exp(-((dz - 0.036) / 0.028) ** 2)
            brow_fwd = 0.010 * (front ** 2.0) * exp(-((dz - 0.036) / 0.032) ** 2)
            row.append((rx * ca, yo + (ry + brow_fwd) * sa, z + dz - brow_dip))
        cap_rows.append(row)
    s.rings(cap_rows, ARMOR, True, True)

    # Lower rear & temple half-helmet cowl wrapping smoothly behind ears (dz = -0.090..+0.038)
    cowl_o, cowl_i = [], []
    for dz in np.linspace(-0.090, 0.038, 18):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        a0 = float(np.interp(dz, dzs, asts))
        a0 = max(a0, -0.22)
        o_row, i_row = [], []
        for a in np.linspace(a0, pi - a0, 38):
            ca, sa = cos(a), sin(a)
            px = rx * ca
            py = yo + ry * sa
            o_row.append((px, py, z + dz))
            i_row.append((px * 0.94, py * 0.94, z + dz))
        cowl_o.append(o_row)
        cowl_i.append(i_row)
    s.rings(cowl_o, ARMOR, True, False)
    s.rings([r[::-1] for r in cowl_i], UNDERSUIT, True, False)
    s.line(cowl_o[0], 0.0036, TITANIUM, n=6)

    # Iconic Satin Brushed-Titanium Central Helmet Crest Stripe hugging the fuller crown dome smoothly!
    crest_rows = []
    for t in np.linspace(0.0, 1.0, 32):
        # Smooth continuous elliptical arc tangent to dome brow -> apex -> rear nape (+4.5mm proud!)
        theta = -0.04 + t * (pi + 0.44)
        ct, st = cos(theta), sin(theta)
        y_surf = 0.004 - 0.149 * ct
        z_surf = z + 0.038 + 0.151 * st
        hw = 0.028 * (0.78 + 0.22 * sin(pi * t))
        # Outward unit normal in YZ plane along the sagittal arc
        ny, nz = -ct, st
        row = []
        for u in np.linspace(-1.0, 1.0, 9):
            bevel = 0.0055 * (1.0 - u * u) ** 0.5
            row.append((hw * u, y_surf + ny * bevel, z_surf + nz * bevel))
        crest_rows.append(row)
    s.rings(crest_rows, TITANIUM, True, False)
    for edge in (0, -1):
        s.line([r[edge] for r in crest_rows], 0.0022, GOLD_TRIM, n=5)

    # 4. SLEEK CURVED GLOSSY MIDNIGHT-GLASS CYBERNETIC HALF-VISOR + SKY-CYAN HUD ACCENTS!
    visor_rows = []
    visor_back = []
    n_vv, n_vu = 14, 38
    for v in np.linspace(0.0, 1.0, n_vv):
        row = []
        b_row = []
        for u in np.linspace(-1.0, 1.0, n_vu):
            au = abs(u)
            ang = u * 1.40
            ca, sa = sin(ang), -cos(ang)

            nose_arch = 0.013 * exp(-((u / 0.22) ** 2))
            cheek_sweep = 0.008 * (au ** 1.8)
            z_bot = z - 0.024 + nose_arch + cheek_sweep
            z_top = z + 0.038 - 0.006 * (au ** 1.6)
            pz = z_bot + (z_top - z_bot) * v

            rx_v = 0.123 + 0.004 * sin(pi * v)
            ry_v = 0.152 + 0.007 * sin(pi * v) - 0.004 * (v ** 1.6)
            px = rx_v * ca
            py = 0.002 + ry_v * sa
            row.append((px, py, pz))
            b_row.append((px * 0.965, 0.002 + (ry_v - 0.005) * sa, pz))
        visor_rows.append(row)
        visor_back.append(b_row)
    s.rings(visor_rows, VISOR_GLASS, True, False)
    s.rings([r[::-1] for r in visor_back], UNDERSUIT, True, False)

    # Crisp Brushed-Titanium & Warm Gold/Copper Frame Bezel around the curved half-visor!
    s.line(visor_rows[-1], 0.0050, TITANIUM, n=7)
    s.line([(px, py - 0.001, pz + 0.0054) for px, py, pz in visor_rows[-1][3:-3]], 0.0024, GOLD_TRIM, n=6)
    s.line(visor_rows[0], 0.0030, TITANIUM, n=6)
    s.line([(px, py - 0.001, pz - 0.0022) for px, py, pz in visor_rows[0][4:-4]], 0.0016, GOLD_TRIM, n=5)

    # Iconic Luminous Sky-Cyan Horizontal HUD Optic Light Bar floating crisply across the visor glass!
    hud_rows = []
    for v_h in (-1.0, 0.0, 1.0):
        row_h = []
        for u in np.linspace(-0.78, 0.78, 28):
            ang = u * 1.36
            ca, sa = sin(ang), -cos(ang)
            pz = z + 0.008 + 0.0042 * v_h + 0.003 * (abs(u) ** 1.8)
            rx_h = 0.1275
            ry_h = 0.1600 - 0.0015 * abs(v_h)
            row_h.append((rx_h * ca, 0.002 + ry_h * sa, pz))
        hud_rows.append(row_h)
    s.rings(hud_rows, CYAN_HUD, True, False)

    # Flush circular YZ-plane ear-comm pods & sleek open-jaw temple hinges (leaving jaw micro-seams 100% OPEN!)
    for side in (-1, 1):
        ex, ey, ez = side * 0.118, 0.008, z - 0.012
        s.bar((ex - side * 0.010, ey, ez), (ex + side * 0.016, ey, ez), 0.032, ARMOR, 0.030, n=22)
        s.bar((ex + side * 0.015, ey, ez), (ex + side * 0.023, ey, ez), 0.022, TITANIUM, 0.020, n=20)
        _yz_hoop(s, (ex + side * 0.018, ey, ez), 0.027, 0.0034, GOLD_TRIM, 22)
        s.orb((ex + side * 0.024, ey, ez), (0.005, 0.009, 0.009), CYAN_HUD, 10, 6)

        s.line([
            (ex + side * 0.012, ey - 0.016, ez + 0.014),
            (side * 0.125, -0.044, z + 0.007),
            (side * 0.122, -0.072, z + 0.009),
        ], 0.0068, TITANIUM, 0.0046, n=8)
        s.orb((side * 0.126, -0.044, z + 0.007), (0.0055, 0.0055, 0.0055), GOLD_TRIM, 10, 6)

        s.line([
            (ex + side * 0.006, ey - 0.004, ez - 0.020),
            (side * 0.108, -0.022, z - 0.056),
            (side * 0.096, -0.048, z - 0.078),
        ], 0.0065, ARMOR, 0.0042, n=8)
        s.orb((side * 0.096, -0.048, z - 0.078), (0.0050, 0.0050, 0.0050), GOLD_TRIM, 8, 5)
