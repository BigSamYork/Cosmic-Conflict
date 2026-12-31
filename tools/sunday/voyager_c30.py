"""30 · Sector Warden Ronin, The Cybernetic Enforcer ("Ronin traded a command post for the last patrol along the rim.").

Team 2 — Forge Meridian Wave 6 Overhaul (Devon Briggs):
- FIXES HOLD DEFECT #1 ("Build a continuous tactical faceplate and segmented armor"):
  * Replaces scattered floating helmet blobs with ONE continuous, sculpted dark brushed-titanium &
    obsidian cyber-ronin tactical helmet and contoured faceplate (`Head`, pivot (0, 0, 1.483)),
    complete with angled armored brow overhang, forehead bevel seams, copper-bronze temple inlays,
    louvered cheek intake vents, flush circular ear-comm pods, and 3-tier armored kabuto shikoro
    neck-guard plates.
  * Replaces boxy low-poly body with heroic V-tapered segmented dark-slate brushed-titanium
    exo-armor (`Chest`, `Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`, `Thigh0/1`, `Shin0/1`,
    `Foot0/1`): high tactical gorget with copper-bronze clavicle latches, split beveled pectoral
    cuirass with recessed cyan-ice sternum telemetry bar, 3 overlapping abdominal lamellar plates,
    tactical belt with machined buckle & 4 double-flap hip pouches, low-profile dorsal power-pack,
    layered 3-tier shoulder sode pauldrons, beveled forearm gauntlets with recessed cyan wrist
    telemetry strips, articulated armored cyber-gauntlets, right-thigh hip-slung rim-warden baton
    & datapad holster case, sculpted thigh cuisses, hexagonal armored kneecaps, crested shin
    greaves, and heavy armored tactical boots.
- FIXES HOLD DEFECT #2 ("Use recessed optics and deliberate helmet turns for attention"):
  * Deeply recessed dark obsidian optical visor cavity tucked beneath the angled armored brow
    overhang, housing crisp angled luminous cyan-ice T-slit / V-optic sensor lenses (`SIGNAL`
    emissive tile 4, speech-reactive `lamp`) fixed inside `Head` so attention is conveyed cleanly
    through deliberate helmet turns without floating organic eyeballs.
- FLOWING RIM-PATROL MANTLE & SPLIT KUSAZURI PANELS (ZERO CLIPPING):
  * Deeply pleated weathered dark-slate & burnt-copper-trimmed flowing `Cape` / rim-patrol mantle
    (pivot (0, 0.14, 1.38)) draped cleanly behind the dorsal pack + articulated double-sided split
    `Flap0`/`Flap1` armored-cloth kusazuri battle-skirt panels (pivots (±0.095, 0, 0.913)) parted
    wide over the front armor with custom `cloth_keys()` (`Flow`/`Sway`) — ZERO thigh, knee,
    holster, or armor clipping across Stride, Step, Bump, Reply, and Recovery.
- Paired with 2048x1536 Nano Banana Pro (all 4 swatches) + GIMP 3.2 PBR atlases
  (`v30_albedo.png`, `v30_normal.png`, `v30_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v30.py tiles 0..11
PALETTE = "2d3440 828e9c cf8050 5e6875 3cdcf8"
FINISH = ["9ea9b6", "222730", "383336", "343d4b", "0a1824"]
TILE_OVERRIDES = {10: "181d26", 11: "4b5461"}

# Tile indices matching paint_v30.py (4x3 atlas, 2048x1536)
CLOTH = 0        # Weathered dark-slate rim-patrol wool twill (Cape & kusazuri base)
ARMOR = 1        # Primary brushed dark-slate titanium exo-armor plates
COPPER = 2       # Burnished hammered copper-bronze trim, temple inlays, latches & fasteners
FACEPLATE = 3    # Continuous dark brushed-titanium & obsidian tactical faceplate alloy
SIGNAL = 4       # Emissive luminous cyan-ice recessed optics & sternum/wrist telemetry strips
STEEL = 5        # Machined satin gunmetal-steel hardware, buckle, bevel trim & hinge hubs
UNDERSUIT = 6    # Ribbed matte obsidian-charcoal ballistic undersuit, bellows & boot soles
LEATHER = 7      # Weathered charcoal-umber tactical saddle leather belt, pouches & holster
TRIM_CLOTH = 8   # Burnt-copper-trimmed weathered tactical chevron mantle/kusazuri border weave
VISOR_GLASS = 9  # Glossy dark obsidian-cyan recessed optical visor cavity housing
LINING = 10      # Deep void-slate matte inner mantle & kusazuri lining
DARK_ARMOR = 11  # Dark anodized gunmetal-obsidian secondary armor lames & dorsal pack

SURFACE_KINDS = {
    0: "cloth",
    1: "metal",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "cloth",
    9: "glass",
    10: "cloth",
    11: "plate",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
CAPE_PIVOT = (0.0, 0.14, 1.38)


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (stride billow & zero-clip clearance) and Sway (turn-lag drape wave) shape keys."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.075 if group_name == "Cape" else 0.050
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        # Deeply pleated weathered rim-patrol mantle billows cleanly backward (+Y) clear of legs & pack
        ripple = (0.015 * np.sin(x * 15.0 + t * 4.8) + 0.007 * np.cos(x * 24.0 - t * 3.6)) * pin
        dx = 0.028 * np.sign(x) * np.clip(np.abs(x) / 0.30, 0.0, 1.0) * pin
        dy = 0.145 * pin + 0.024 * (t ** 2) * np.cos(x * 10.0) + ripple
        dz = 0.038 * pin * t + 0.008 * np.cos(x * 12.0 + t * 4.0) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.112 * pin * (0.76 + 0.24 * np.cos(t * 4.2))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.5)
        sz = 0.014 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Articulated split kusazuri battle-skirt panels flare cleanly outward & rearward clear of thighs/knees/holster
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        ripple = 0.007 * np.sin(x * 16.0 + t * 4.2) * pin
        dx = side * 0.046 * pin + 0.004 * np.sin(y * 12.0 + t * 3.6) * pin
        dy = (0.022 + 0.038 * is_rear) * pin + ripple
        dz = 0.016 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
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
    """Circular ring lying strictly in the YZ plane (flush around lateral ear, shoulder, elbow, knee & ankle hubs!)."""
    x, y, z = p
    pts = [(x, y + radius * cos(tau * j / n), z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _armor_strap(s, path, half_w, half_t, tile, trim_tile=None):
    """Flat machined beveled titanium armor strap hugging the torso cleanly (no round hoses!)."""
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


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0032):
    """Double-sided cloth sheet with true thickness and optional burnt-copper hem trim."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _curved_lame(s, rows, thickness, outer_tile, inner_tile=UNDERSUIT, smooth=True, rim_tile=None, rim_r=0.0028):
    """Solid double-sided curved armor lame with inner backing and optional metallic trim."""
    s.rings(rows, outer_tile, smooth, False)
    back = []
    for row in rows:
        b_row = []
        for px, py, pz in row:
            r_xy = sqrt(px * px + py * py) + 1e-6
            b_row.append((px - thickness * (px / r_xy), py - thickness * (py / r_xy), pz))
        back.append(b_row[::-1])
    s.rings(back, inner_tile, smooth, False)
    if rim_tile is not None:
        s.line(rows[0], rim_r, rim_tile, n=6)
        s.line(rows[-1], rim_r, rim_tile, n=6)


def _bevel_plate_cyl(s, cx, cy, z0, z1, r0, r1, a0, a1, thickness, tile,
                     nu=18, nv=8, y_scale=1.0, ridge_amp=0.0, side=1, smooth=True):
    """Sculpted beveled curved titanium armor plate around vertical axis (cx, cy)."""
    rows = []
    for iv, v in enumerate(np.linspace(0.0, 1.0, nv)):
        z = z0 + (z1 - z0) * v
        r_base = r0 + (r1 - r0) * v
        # Crisp beveled edge tuck at top & bottom of plate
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
    build_torso_and_pack(s)
    build_cape(s)
    build_kusazuri_flaps(s)
    build_legs_and_boots(s)
    build_arms_and_gauntlets(s)
    build_head_and_visor(s)


def build_torso_and_pack(s):
    """Segmented dark-slate brushed-titanium cyber-samurai cuirass, high tactical gorget with
    copper-bronze clavicle latches, recessed cyan-ice sternum telemetry bar, 3 overlapping
    abdominal lamellar plates, tactical utility belt with 4 armored pouches, armored codpiece,
    and low-profile dorsal power-pack.
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Heroic V-Tapered Ribbed Ballistic Undersuit Torso Core
    s.form([
        (0.778, 0.132, 0.104),
        (0.850, 0.156, 0.120),
        (0.928, 0.154, 0.120),
        (1.015, 0.146, 0.118),
        (1.115, 0.162, 0.128),
        (1.225, 0.188, 0.140),
        (1.335, 0.204, 0.138),
        (1.408, 0.174, 0.112),
        (1.454, 0.102, 0.092),
    ], UNDERSUIT, 40)

    # Ribbed dark armored ballistic throat column (clean sealed neck junction under helmet turns!)
    s.form([
        (1.428, 0.088, 0.084),
        (1.484, 0.068, 0.070),
        (1.546, 0.064, 0.066),
    ], UNDERSUIT, 28)
    for z_r in (1.468, 1.494, 1.520):
        s.hoop((0.0, 0.0, z_r), 0.069, 0.0042, DARK_ARMOR, False, 24)

    # 2. High Armored Tactical Gorget / Collar Guard (signature silhouette from SourceCrops/30.jpg!)
    gorget_rows = []
    for t in np.linspace(0.0, 1.0, 12):
        z_base = 1.385 + 0.098 * t
        rx = 0.154 - 0.044 * (t ** 0.85)
        ry = 0.132 - 0.030 * (t ** 0.85)
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            # Lower front chin-clearance notch so helmet turns freely, higher protective side/rear rim!
            z = z_base - 0.038 * (front ** 1.8) * t + 0.016 * (back ** 1.3) * t
            flare = 0.008 * sin(pi * t)
            row.append(((rx + flare) * ca, (ry + flare) * sa - 0.006 * front, z))
        gorget_rows.append(row)
    s.rings(gorget_rows, DARK_ARMOR, True, True)
    # Crisp beveled front gorget chin-shield tab & machined steel rim highlight
    s.block((0.0, -0.118, 1.414), (0.048, 0.016, 0.022), ARMOR, 0.28)
    s.line(gorget_rows[-1] + gorget_rows[-1][:1], 0.0036, STEEL, n=6)

    # Twin Flat Beveled Clavicle Armor Yoke Straps + Burnished Copper-Bronze Locking Latches (30.jpg!)
    for side in (-1, 1):
        yoke = [
            (side * 0.104, -0.142, 1.372),
            (side * 0.132, -0.096, 1.422),
            (side * 0.142,  0.004, 1.440),
            (side * 0.126,  0.106, 1.416),
        ]
        _armor_strap(s, yoke, 0.026, 0.0085, ARMOR, trim_tile=DARK_ARMOR)
        # Signature copper-bronze rectangular clavicle fastener latch on upper front chest
        s.block((side * 0.102, -0.144, 1.382), (0.018, 0.012, 0.020), COPPER, 0.25)
        s.block((side * 0.102, -0.154, 1.382), (0.010, 0.005, 0.012), STEEL, 0.20)

    # 3. Tiered Sculpted Dark-Slate Brushed-Titanium Split Pectoral Cuirass (EXACT match to 30.jpg!)
    for side in (-1, 1):
        pec_rows = []
        n_v, n_u = 16, 18
        for iv, v in enumerate(np.linspace(0.0, 1.0, n_v)):
            row = []
            # Lower diagonal sweep rises toward outer armpit, upper edge meets clavicle cleanly
            for iu, u in enumerate(np.linspace(0.0, 1.0, n_u)):
                # u=0 near sternum seam (x = side*0.009), u=1 near outer rib flank (x = side*0.188)
                x_in = 0.009 + 0.014 * (1.0 - v) * (1.0 - v)
                x_out = 0.168 + 0.030 * sin(pi * (0.25 + 0.55 * v))
                px = side * (x_in + (x_out - x_in) * u)

                z_lo = 1.216 + 0.038 * (u ** 1.35)
                z_hi = 1.388 - 0.020 * (u ** 1.45)
                pz = z_lo + (z_hi - z_lo) * v

                # Crisp faceted armor curvature wrapping around chest with sculpted pectoral apex
                curve_y = -0.158 + 0.088 * (u ** 1.72) + 0.014 * ((v - 0.45) ** 2)
                bevel = 0.016 * (sin(pi * u) ** 0.38) * (sin(pi * v) ** 0.40)
                apex = 0.010 * exp(-(((u - 0.46) / 0.34) ** 2) - (((v - 0.46) / 0.36) ** 2))
                py = curve_y - bevel - apex
                row.append((px, py, pz))
            pec_rows.append(row if side > 0 else row[::-1])
        s.rings(pec_rows, ARMOR, True, False)
        # Beveled dark-gunmetal armor seam trim framing each pectoral plate
        s.line(pec_rows[0], 0.0038, DARK_ARMOR, n=6)
        s.line(pec_rows[-1], 0.0032, STEEL, n=6)
        # Small burnished copper-bronze rim-warden chest emblem & latch rivet on upper outer pec (30.jpg!)
        s.block((side * 0.110, -0.164, 1.334), (0.015, 0.008, 0.013), COPPER, 0.30)
        s.orb((side * 0.110, -0.171, 1.334), (0.006, 0.004, 0.006), STEEL, 10, 6)
        # Lower outer oblique copper-bronze armored side latch
        s.block((side * 0.140, -0.130, 1.214), (0.014, 0.009, 0.011), COPPER, 0.25)

    # Central Recessed Sternum Channel & Iconic Luminous Cyan-Ice Horizontal Telemetry Bar (EXACT 30.jpg!)
    s.block((0.0, -0.156, 1.298), (0.016, 0.014, 0.072), DARK_ARMOR, 0.24)
    # Beveled dark-titanium sternum telemetry bezel right beneath chest plates (z = 1.196)
    s.block((0.0, -0.152, 1.196), (0.072, 0.022, 0.026), DARK_ARMOR, 0.28)
    s.block((0.0, -0.168, 1.196), (0.048, 0.008, 0.014), VISOR_GLASS, 0.20)
    # Crisp luminous cyan-ice chest indicator bar (tile 4, emissive!)
    s.block((0.0, -0.174, 1.196), (0.036, 0.005, 0.0065), SIGNAL, 0.18)

    # 4. Three Tiered Overlapping Segmented Abdominal Lamellar Armor Plates (z = 1.02..1.18, EXACT 30.jpg!)
    ab_specs = [
        # (z_lo, z_hi, half_w_top, half_w_bot, y_front, tile)
        (1.132, 1.182, 0.122, 0.106, -0.150, ARMOR),
        (1.074, 1.130, 0.108, 0.092, -0.144, DARK_ARMOR),
        (1.016, 1.072, 0.094, 0.080, -0.138, ARMOR),
    ]
    for z_lo, z_hi, w_top, w_bot, y_fr, a_tile in ab_specs:
        ab_rows = []
        for v in np.linspace(0.0, 1.0, 7):
            z = z_lo + (z_hi - z_lo) * v
            hw = w_bot + (w_top - w_bot) * v
            row = []
            for u in np.linspace(-1.0, 1.0, 19):
                ang = u * 0.92
                px = hw * sin(ang) * 1.15
                py = y_fr + 0.056 * (1.0 - cos(ang)) - 0.009 * (sin(pi * v) ** 0.5)
                # Slight downward chevron dip at center of each lamellar abdominal segment
                pz = z - 0.012 * (1.0 - u * u) * (1.0 - 0.35 * v)
                row.append((px, py, pz))
            ab_rows.append(row)
        s.rings(ab_rows, a_tile, True, False)
        s.line(ab_rows[0], 0.0028, UNDERSUIT, n=5)
        s.line(ab_rows[-1], 0.0024, STEEL, n=5)

    # Ribbed Oblique Flank Armor Ribs & Copper Fasteners connecting front plates to rear torso
    for side in (-1, 1):
        for k_rib in range(3):
            zr = 1.045 + 0.056 * k_rib
            pts_rib = [
                (side * (0.094 + 0.010 * k_rib), -0.118 - 0.005 * k_rib, zr),
                (side * (0.148 + 0.012 * k_rib), -0.052, zr + 0.014),
                (side * (0.156 + 0.014 * k_rib),  0.048, zr + 0.022),
            ]
            s.line(pts_rib, 0.012, DARK_ARMOR, 0.010, n=8)
            s.orb((side * (0.120 + 0.010 * k_rib), -0.094, zr + 0.007), (0.0055, 0.0055, 0.0055), COPPER, 8, 5)

    # Sculpted Rear Upper Back Armor Cuirass Shell (under dorsal power-pack)
    s.form([
        (1.040, 0.150, 0.124),
        (1.160, 0.174, 0.138),
        (1.295, 0.196, 0.144),
        (1.385, 0.184, 0.126),
    ], DARK_ARMOR, 32)

    # 5. Heavy Tactical Utility Belt, Machined Buckle & 4 Double-Flap Armored Hip Pouches (EXACT 30.jpg!)
    s.form([
        (0.940, 0.168, 0.134),
        (0.958, 0.173, 0.138),
        (1.002, 0.173, 0.138),
        (1.018, 0.166, 0.132),
    ], LEATHER, 40)
    for h_rim in (0.946, 1.012):
        s.hoop((0.0, 0.0, h_rim), 0.158, 0.0024, DARK_ARMOR, False, 32)
    # Beveled machined titanium rectangular tactical belt buckle at center front
    s.block((0.0, -0.144, 0.980), (0.038, 0.014, 0.030), STEEL, 0.24)
    s.block((0.0, -0.156, 0.980), (0.022, 0.006, 0.018), DARK_ARMOR, 0.20)
    s.block((0.0, -0.160, 0.980), (0.005, 0.004, 0.022), STEEL, 0.18)

    # 4 Sculpted Double-Flap Tactical Utility Pouches around front-outer hips (2 per side, matching 30.jpg!)
    for side in (-1, 1):
        for px_o, py_o, yaw_p, pw in ((0.118, -0.124, 0.42, 0.032), (0.172, -0.068, 1.08, 0.034)):
            ca, sa = cos(side * yaw_p), sin(side * yaw_p)
            cx_p, cy_p, cz_p = side * px_o, py_o, 0.972
            s.block((cx_p, cy_p, cz_p), (pw, 0.026, 0.044), LEATHER, 0.26)
            # Top armored pouch flap & copper-bronze snap clasp
            s.block((cx_p + side * 0.003 * sa, cy_p - 0.010 * ca, cz_p + 0.016), (pw * 1.04, 0.020, 0.020), DARK_ARMOR, 0.26)
            s.orb((cx_p + side * 0.010 * sa, cy_p - 0.026 * ca, cz_p + 0.006), (0.005, 0.004, 0.005), COPPER, 8, 5)

    # 6. Sculpted Armored Tactical Pelvis / Codpiece Guard (EXACT match to 30.jpg!)
    cod_rows = []
    for v in np.linspace(0.0, 1.0, 10):
        z = 0.788 + 0.152 * v
        hw = 0.038 + 0.056 * (v ** 0.78)
        y_c = -0.116 - 0.028 * sin(pi * (0.25 + 0.55 * v))
        row = []
        for u in np.linspace(-1.0, 1.0, 15):
            px = hw * u
            py = y_c + 0.028 * (u * u) - 0.008 * (1.0 - abs(u)) * sin(pi * v)
            row.append((px, py, z))
        cod_rows.append(row)
    s.rings(cod_rows, ARMOR, True, False)
    s.line(cod_rows[0], 0.0032, DARK_ARMOR, n=6)
    s.line(cod_rows[-1], 0.0030, STEEL, n=6)

    # 7. Low-Profile Dorsal Tactical Power-Pack (visible behind left/right shoulder in 30.jpg!)
    # Sleek chamfered dark-titanium housing tucked neatly on upper back (y = +0.13..+0.215, z = 1.13..1.44)
    s.block((0.0, 0.172, 1.280), (0.116, 0.052, 0.138), DARK_ARMOR, 0.32)
    s.block((0.0, 0.214, 1.282), (0.088, 0.016, 0.108), ARMOR, 0.28)
    # Recessed horizontal cooling louver vents + vertical cyan power-cell status bar on pack spine
    for z_v in (1.215, 1.245, 1.275, 1.305, 1.335):
        s.block((0.0, 0.230, z_v), (0.056, 0.005, 0.007), UNDERSUIT, 0.16)
    s.block((0.0, 0.232, 1.280), (0.009, 0.005, 0.068), SIGNAL, 0.18)
    # Twin low-profile dorsal cylindrical power canisters crowning the upper shoulders (signature silhouette of 30.jpg!)
    for side in (-1, 1):
        s.bar((side * 0.090, 0.162, 1.175), (side * 0.094, 0.156, 1.448), 0.036, ARMOR, 0.034, n=20)
        s.orb((side * 0.094, 0.156, 1.450), (0.034, 0.034, 0.022), DARK_ARMOR, 18, 9)
        for z_ring in (1.225, 1.385, 1.434):
            s.hoop((side * 0.093, 0.158, z_ring), 0.037, 0.0045, COPPER if z_ring > 1.40 else STEEL, False, 18)


def build_cape(s):
    """Weathered, deeply pleated dark-slate & burnt-copper-trimmed flowing `Cape` / rim-patrol mantle
    (pivot (0, 0.14, 1.38)) draped cleanly behind the dorsal power-pack & shoulders — ZERO clipping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 40, 54
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = weathered hem, 1 = shoulder/pack collar anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        # Graceful gravity-draped S-curve clearing the dorsal power-pack smoothly and settling naturally downward
        pack_clear = 0.036 * exp(-((drop - 0.14) / 0.18) ** 2)
        y_base = 0.194 + pack_clear + 0.050 * sin(drop * pi * 0.72) + 0.032 * (drop ** 1.35)
        # Sleek tapered patrol mantle width: 0.184 at shoulders -> 0.252 at lower calves (razor-sharp front silhouette!)
        half_w = 0.184 + 0.068 * (drop ** 0.85)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            # Soft forward curve near top shoulders so mantle links naturally under pauldrons
            wrap = -0.044 * (su * su) * (0.20 + 0.80 * (v ** 1.4))

            # 7 deeply sculpted organic wool twill vertical folds cascading naturally under gravity
            pleat_env = (drop ** 1.05) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.026 * cos(7.0 * pi * u + 0.18)
                + 0.011 * sin(13.0 * pi * u - 0.35 * drop)
                + 0.005 * cos(19.0 * pi * u + 0.70 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(7.0 * pi * u) * pleat_env

            # Weathered rim-patrol notched/tapered hem well above boot heels (z = 0.26..0.33)
            center_notch = 0.034 * exp(-((su / 0.17) ** 2))
            weath = 0.010 * sin(9.0 * pi * u + 0.4) + 0.006 * cos(15.0 * pi * u)
            z_hem = 0.262 + 0.038 * (su * su) + center_notch + weath
            z_top = 1.392 - 0.014 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0075, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CLOTH, inner_tile=LINING, hem_tile=COPPER, hem_radius=0.0032)
    # Burnt-copper-trimmed weathered tactical chevron border band along lower rim-patrol hem
    s.rings(outer_rows[:4], TRIM_CLOTH, True, False)
    s.line(outer_rows[3], 0.0024, COPPER, n=6)
    # Reinforced weathered dark-slate side hems & upper copper-pinned mantle yoke rail
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0028, DARK_ARMOR, n=5)
    s.line(outer_rows[-1], 0.0075, DARK_ARMOR, n=8)
    for side in (-1, 1):
        s.orb((side * 0.156, 0.184, 1.376), (0.012, 0.010, 0.012), COPPER, 12, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_kusazuri_flaps(s):
    """Articulated double-sided split `Flap0`/`Flap1` armored-cloth kusazuri battle-skirt panels
    (pivots (±0.095, 0, 0.913)) with burnt-copper trim & embedded dark-titanium lamellar accent ribs.

    Parted wide across the front (`ang` from -0.58 rad outer-front around flank to +1.64 rad rear)
    so the iconic SourceCrops/30.jpg front segmented thigh armor, belt buckle, codpiece, and right-thigh
    holster remain 100% unobstructed — with generous radial clearance and ZERO leg/knee clipping!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        n_v, n_u = 26, 30
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Sweeps cleanly from outer-front flank (-0.58 rad) around hip/outer thigh to rear (+1.64 rad)
                # Leaves front thigh cuisse & right-thigh baton holster completely clear!
                front_part = 0.24 * (drop ** 0.90) * ((1.0 - u) ** 1.30)
                ang = -0.58 + front_part + u * (2.22 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.010 * sin(5.0 * pi * u + 0.35 * drop)
                    + 0.004 * cos(10.0 * pi * u - 0.50 * drop)
                ) * (drop ** 1.10)

                # Tailored radial clearance around armored thighs (sleek silhouette, still +42mm clear of thighs & holster!)
                r_x = 0.126 + 0.038 * (drop ** 0.92) + 0.012 * (drop ** 2.0) + pleat
                r_y = 0.128 + (0.034 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                # Tailored mid-thigh tactical kusazuri hem (z = 0.540..0.605 — sleek & NEVER hits knees!)
                front_lift = 0.052 * ((1.0 - u) ** 1.60)
                z_hem = 0.540 + front_lift + 0.016 * is_back + 0.005 * sin(7.0 * pi * u)
                z_top = 0.946
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.012 * drop)
                cy = 0.008 + 0.008 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.016:
                    px = side * 0.016

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0065) * ca
                if side * ix < 0.018:
                    ix = side * 0.018
                i_row.append((ix, cy + max(0.02, r_y - 0.0065) * sa, z + 0.0020 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CLOTH, inner_tile=LINING, hem_tile=COPPER, hem_radius=0.0034)
        # Burnt-copper chevron border band along lower kusazuri hem
        s.rings(outer_rows[:4], TRIM_CLOTH, True, False)
        s.line(outer_rows[3], 0.0022, COPPER, n=6)
        # Leading front-flank burnt-copper & dark-titanium edge piping
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0036, COPPER, n=6)

        # 3 subtle armored kusazuri titanium lamellar cross-ribs stitched across the upper-mid panel!
        for row_idx in (8, 14, 20):
            rib_pts = outer_rows[row_idx][2:-2]
            s.line(rib_pts, 0.0052, DARK_ARMOR, n=6)
            # Small burnished copper-bronze lacing studs at rib ends
            for ep in (rib_pts[1], rib_pts[len(rib_pts) // 2], rib_pts[-2]):
                s.orb(ep, (0.0055, 0.0055, 0.0055), COPPER, 8, 5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Segmented dark-slate brushed-titanium thigh cuisses, right-thigh hip-slung rim-warden baton &
    datapad holster case, beveled hexagonal armored kneecaps, crested shin greaves with copper/cyan
    micro-accents, and heavy armored tactical boots — faithful to SourceCrops/30.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH (Thigh0 / Thigh1, pivot (±0.095, 0, 0.913))
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Ribbed dark obsidian-charcoal ballistic undersuit thigh base
        s.form([
            (0.468, 0.066, 0.070),
            (0.560, 0.074, 0.078),
            (0.690, 0.080, 0.086),
            (0.820, 0.086, 0.092),
            (0.918, 0.088, 0.094),
        ], UNDERSUIT, 30, x=x)

        # Sculpted Segmented Brushed-Titanium Front & Outer Thigh Cuisse Plate (EXACT 30.jpg!)
        cuisse_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.522 + 0.360 * t
            rx = 0.075 + 0.017 * (t ** 0.72) + 0.004 * sin(pi * t)
            ry = 0.080 + 0.018 * (t ** 0.75) + 0.004 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                # Wraps prominently across front quad & outer flank
                ang = (-2.38 + u * 3.00) if side > 0 else (-0.76 - u * 3.00)
                front_ridge = 0.006 * max(0.0, -sin(ang)) ** 2.8
                bevel = 0.004 * (sin(pi * u) ** 0.4) * (sin(pi * t) ** 0.4)
                row.append((x + (rx + front_ridge + bevel) * cos(ang), (ry + front_ridge + bevel) * sin(ang), z))
            cuisse_rows.append(row if side > 0 else row[::-1])
        s.rings(cuisse_rows, ARMOR, True, False)
        s.line(cuisse_rows[0], 0.0036, DARK_ARMOR, n=6)
        s.line(cuisse_rows[-1], 0.0034, STEEL, n=6)

        # Secondary dark-gunmetal inner-front armored thigh strap & upper retention band (30.jpg!)
        for z_st in (0.648, 0.768):
            s.form([(z_st, 0.086, 0.090), (z_st + 0.018, 0.087, 0.091)], DARK_ARMOR, 26, x=x)

        # RIGHT THIGH (-X, k==0): Hip-Slung Non-Interfering Rim-Warden Baton & Datapad Holster Case!
        # Positioned on outer-front right thigh (EXACT spot visible in SourceCrops/30.jpg!), cleanly ahead of Flap0!
        if k == 0:
            hx, hy, hz = x - 0.086, -0.056, 0.728
            # Armored dark-leather & gunmetal drop-leg holster case
            s.block((hx, hy, hz), (0.022, 0.036, 0.082), LEATHER, 0.26)
            s.block((hx - 0.016, hy - 0.004, hz + 0.014), (0.010, 0.028, 0.052), DARK_ARMOR, 0.24)
            # Clipped rim-warden datapad bezel with subtle cyan status indicator LED
            s.block((hx - 0.024, hy - 0.006, hz + 0.026), (0.005, 0.016, 0.022), VISOR_GLASS, 0.18)
            s.block((hx - 0.028, hy - 0.006, hz + 0.032), (0.003, 0.010, 0.004), SIGNAL, 0.15)
            # Rim-warden tactical enforcement baton handle emerging cleanly at top of holster
            s.bar((hx + 0.002, hy + 0.012, hz + 0.068), (hx - 0.006, hy + 0.014, hz + 0.132), 0.0135, DARK_ARMOR, 0.0125, n=14)
            s.hoop((hx - 0.002, hy + 0.013, hz + 0.098), 0.0145, 0.0026, COPPER, False, 14)
            s.orb((hx - 0.006, hy + 0.014, hz + 0.134), (0.013, 0.013, 0.008), STEEL, 12, 6)
            # Horizontal leg retention strap wrapping cleanly around thigh cuisse
            s.form([(0.708, 0.092, 0.094), (0.728, 0.092, 0.094)], LEATHER, 26, x=x)

        # =====================================================================
        # SHIN & SEGMENTED KNEE GREAVE (Shin0 / Shin1, pivot (±0.095, 0, 0.485))
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Articulated mechanical knee joint & ribbed ballistic calf core
        s.orb((x, 0.0, 0.480), (0.066, 0.072, 0.066), UNDERSUIT, 24, 14)
        # Circular machined titanium & copper-ringed knee hinge pivot hubs on both sides (EXACT 30.jpg!)
        for hs in (-1, 1):
            s.bar((x + hs * 0.062, -0.006, 0.480), (x + hs * 0.075, -0.006, 0.480), 0.021, DARK_ARMOR, n=18)
            s.bar((x + hs * 0.074, -0.006, 0.480), (x + hs * 0.079, -0.006, 0.480), 0.013, STEEL, n=16)
            _yz_hoop(s, (x + hs * 0.076, -0.006, 0.480), 0.017, 0.0024, COPPER, 18)

        s.form([
            (0.066, 0.050, 0.058),
            (0.145, 0.056, 0.064),
            (0.255, 0.066, 0.076, 0.010),
            (0.375, 0.070, 0.078, 0.006),
            (0.455, 0.064, 0.072),
        ], UNDERSUIT, 28, x=x)

        # Sculpted Beveled Hexagonal Titanium Kneecap Poleyn (EXACT silhouette from SourceCrops/30.jpg!)
        kp_outline = [
            (0.0, 1.00), (0.84, 0.56), (0.80, -0.46),
            (0.0, -1.00), (-0.80, -0.46), (-0.84, 0.56),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.066), (1.04, -0.088), (0.80, -0.104), (0.38, -0.110)):
            kp_rows.append([
                (x + 0.052 * rad_s * ux, y_off + 0.016 * (ux * ux), 0.478 + 0.060 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, ARMOR, False, True)
        s.line([kp_rows[1][j] for j in range(6)] + [kp_rows[1][0]], 0.0034, DARK_ARMOR, n=6)

        # Sleek Anatomical Tapered Dark-Titanium Shin Greave with Sharp Front Crest (EXACT 30.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.090 + 0.326 * t
            rx = 0.056 + 0.022 * sin(pi * (0.22 + 0.68 * t))
            ry = 0.064 + 0.024 * sin(pi * (0.18 + 0.72 * t))
            row = []
            for u in np.linspace(0.0, 1.0, 24):
                ang = -pi * 1.24 + u * (pi * 1.48)
                ridge = 0.010 * max(0.0, -sin(ang)) ** 3.0
                row.append((x + rx * cos(ang), (ry + ridge) * sin(ang) + 0.004 * sin(pi * t), z))
            greave_rows.append(row)
        s.rings(greave_rows, ARMOR, True, False)
        # Beveled dark-titanium front shin crest rib & upper/ankle collar seams
        s.line(
            [(x, -(0.075 + 0.024 * sin(pi * (0.18 + 0.72 * t))), 0.098 + 0.312 * t) for t in np.linspace(0.0, 1.0, 10)],
            0.0042, DARK_ARMOR, n=6,
        )
        s.line(greave_rows[-1], 0.0036, STEEL, n=6)
        # Subtle copper-bronze & cyan micro-indicator bevels on upper shin flanks (EXACT detail from 30.jpg!)
        s.block((x + side * 0.036, -0.074, 0.338), (0.009, 0.006, 0.018), COPPER, 0.25)
        s.orb((x - side * 0.024, -0.080, 0.348), (0.0045, 0.003, 0.0045), SIGNAL, 8, 5)
        # Segmented rear calf armor plate
        _bevel_plate_cyl(s, x, 0.008, 0.145, 0.380, 0.062, 0.074, 0.65, 2.49, 0.008, DARK_ARMOR, nu=14, nv=7, y_scale=1.08)

        # =====================================================================
        # FOOT / HEAVY ARMORED TACTICAL BOOT (Foot0 / Foot1, pivot (±0.095, 0, 0.078))
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Heavy treaded matte dark-obsidian combat sole
        s.form([
            (0.002, 0.068, 0.132, -0.052),
            (0.016, 0.072, 0.136, -0.054),
            (0.028, 0.070, 0.132, -0.052),
        ], UNDERSUIT, 28, x=x)
        # Beveled dark-titanium armored tactical boot upper & sloped instep plate
        s.form([
            (0.024, 0.068, 0.128, -0.052),
            (0.052, 0.070, 0.122, -0.050),
            (0.078, 0.064, 0.100, -0.032),
            (0.108, 0.056, 0.076, -0.008),
        ], DARK_ARMOR, 28, x=x)
        # Reinforced beveled dark-obsidian armored toe cap & instep bridge strap (EXACT 30.jpg!)
        s.orb((x, -0.132, 0.042), (0.062, 0.054, 0.030), UNDERSUIT, 22, 12)
        s.block((x, -0.088, 0.076), (0.046, 0.034, 0.018), ARMOR, 0.30)
        # Circular armored ankle joint hub + copper-bronze heel fastener
        s.bar((x + side * 0.056, 0.002, 0.082), (x + side * 0.067, 0.002, 0.082), 0.017, STEEL, n=16)
        _yz_hoop(s, (x + side * 0.068, 0.002, 0.082), 0.013, 0.0024, COPPER, 16)


def build_arms_and_gauntlets(s):
    """Layered 3-tier segmented armored shoulder sode pauldrons (`Upper0/1`), beveled forearm
    gauntlets with recessed cyan-ice wrist telemetry strips (`Fore0/1`), and articulated armored
    cyber-gauntlets (`Palm0/1` + `Digits0/1`) — faithful to SourceCrops/30.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # UPPER ARM & LAYERED SHOULDER SODE PAULDRONS (Upper0 / Upper1)
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Ribbed dark ballistic undersuit upper-arm core
        s.form([
            (1.045, 0.052, 0.056),
            (1.135, 0.058, 0.062),
            (1.255, 0.066, 0.070),
            (1.365, 0.070, 0.074),
        ], UNDERSUIT, 28, x=x)

        # Tier 1 (Top): Sculpted Rounded-Faceted Domed Titanium Shoulder Pauldron Cap (EXACT 30.jpg!)
        p_rows = []
        for iv, v in enumerate(np.linspace(0.0, 1.0, 14)):
            # v=0 bottom rim of cap (z=1.278), v=1 top shoulder crown curving smoothly into clavicle (z=1.446)
            z = 1.278 + 0.168 * (v ** 0.85)
            r_out = 0.094 * sin(pi * (0.18 + 0.74 * v)) + 0.020 * (1.0 - v)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                # Wraps cleanly over outer deltoid from front (-1.42) around outer side (0) to rear (+1.46)
                ang = (-1.42 + u * 2.88)
                ca, sa = cos(ang), sin(ang)
                ridge = 0.007 * (sin(pi * u) ** 2.4) * sin(pi * v)
                px = x + side * (r_out + ridge) * ca - side * 0.036 * (v ** 1.45)
                py = (r_out * 1.03 + ridge * 0.5) * sa
                row.append((px, py, z))
            p_rows.append(row if side > 0 else row[::-1])
        s.rings(p_rows, ARMOR, True, False)
        s.line(p_rows[0], 0.0040, DARK_ARMOR, n=6)
        s.line(p_rows[-1], 0.0034, STEEL, n=6)
        # Signature circular outer shoulder pivot hub & copper-bronze corner accent (EXACT 30.jpg!)
        s.bar((x + side * 0.086, -0.024, 1.350), (x + side * 0.100, -0.028, 1.350), 0.018, DARK_ARMOR, n=18)
        _yz_hoop(s, (x + side * 0.101, -0.028, 1.350), 0.014, 0.0026, STEEL, 18)
        s.block((x + side * 0.044, -0.088, 1.366), (0.014, 0.007, 0.010), COPPER, 0.24)

        # Tier 2: Sleek Fitted Curved Outer-Bicep Sode Armor Plate (athletic tactical taper — no Michelin rings!)
        bicep_lame = _bevel_plate_cyl(
            s, x, 0.0, 1.132, 1.268, 0.060, 0.072,
            (-1.08 if side > 0 else (pi + 1.08)),
            ( 1.08 if side > 0 else (pi - 1.08)),
            0.007, ARMOR, nu=16, nv=8, y_scale=1.04, ridge_amp=0.005, side=side,
        )
        s.line(bicep_lame[0], 0.0028, DARK_ARMOR, n=6)
        s.line(bicep_lame[-1], 0.0028, COPPER, n=6)

        # =====================================================================
        # FOREARM GAUNTLETS (Fore0 / Fore1, pivot (±0.232, 0, 1.060))
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Articulated mechanical elbow joint & outer circular pivot cap (EXACT 30.jpg!)
        s.orb((x, 0.0, 1.058), (0.056, 0.060, 0.058), UNDERSUIT, 22, 12)
        s.bar((x + side * 0.050, 0.004, 1.058), (x + side * 0.065, 0.004, 1.058), 0.021, DARK_ARMOR, n=18)
        s.bar((x + side * 0.064, 0.004, 1.058), (x + side * 0.070, 0.004, 1.058), 0.013, STEEL, n=16)
        _yz_hoop(s, (x + side * 0.067, 0.004, 1.058), 0.017, 0.0024, COPPER, 18)

        # Ribbed dark ballistic forearm core
        s.form([
            (0.790, 0.039, 0.043),
            (0.845, 0.047, 0.051),
            (0.955, 0.058, 0.062),
            (1.032, 0.060, 0.064),
        ], UNDERSUIT, 26, x=x)

        # Beveled Sculpted Dark-Titanium Forearm Vambrace Gauntlet Shell (EXACT 30.jpg!)
        vam_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.808 + 0.218 * t
            r_v = 0.049 + 0.019 * (t ** 0.78) + 0.004 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang_off = (u - 0.5) * 3.85
                ang = (0.0 if side > 0 else pi) + ang_off * side
                ridge = 0.007 * (sin(pi * u) ** 2.6) * sin(pi * t)
                row.append((x + (r_v + ridge) * cos(ang), 1.06 * (r_v + ridge) * sin(ang), z))
            vam_rows.append(row if side > 0 else row[::-1])
        s.rings(vam_rows, ARMOR, True, False)
        s.line(vam_rows[0], 0.0038, DARK_ARMOR, n=6)
        s.line(vam_rows[-1], 0.0038, STEEL, n=6)

        # Beveled outer forearm copper-bronze fastener latch + RECESSED CYAN-ICE WRIST TELEMETRY STRIP!
        s.block((x + side * 0.064, -0.016, 0.946), (0.012, 0.018, 0.022), COPPER, 0.26)
        s.block((x + side * 0.058, -0.022, 0.868), (0.010, 0.018, 0.036), DARK_ARMOR, 0.24)
        s.block((x + side * 0.065, -0.024, 0.868), (0.005, 0.010, 0.026), VISOR_GLASS, 0.18)
        s.block((x + side * 0.068, -0.025, 0.868), (0.003, 0.005, 0.020), SIGNAL, 0.15)
        # Machined wrist cuff collar ring
        s.hoop((x, 0.0, 0.812), 0.049, 0.0040, DARK_ARMOR, False, 24)

        # =====================================================================
        # ARTICULATED ARMORED CYBER-GAUNTLETS (Palm0/1 + Digits0/1)
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Dark ballistic glove core
        s.form([
            (0.712, 0.040, 0.020),
            (0.730, 0.048, 0.024),
            (0.756, 0.045, 0.026, -0.003),
            (0.784, 0.038, 0.028, -0.003),
            (0.806, 0.034, 0.026),
        ], UNDERSUIT, 26, x=x)
        # Sculpted dark-titanium dorsal gauntlet plate & burnished copper-bronze knuckle bar
        s.block((x + side * 0.006, 0.017, 0.756), (0.034, 0.010, 0.030), ARMOR, 0.28)
        s.block((x + side * 0.006, 0.022, 0.728), (0.036, 0.007, 0.009), COPPER, 0.26)

        # Articulated opposable armored cyber-thumb
        s.orb((x - side * 0.025, -0.010, 0.760), (0.018, 0.017, 0.027), DARK_ARMOR, 14, 10, -0.26 * side)
        s.line([
            (x - side * 0.027, -0.009, 0.768),
            (x - side * 0.050, -0.022, 0.744),
            (x - side * 0.060, -0.036, 0.716),
            (x - side * 0.052, -0.048, 0.698),
        ], 0.0140, DARK_ARMOR, 0.0092, 12)
        s.orb((x - side * 0.050, -0.022, 0.744), (0.0115, 0.0115, 0.0115), ARMOR, 10, 6)
        s.orb((x - side * 0.052, -0.048, 0.698), (0.0088, 0.0088, 0.0088), STEEL, 10, 6)

        # Armored knuckle caps
        for j in range(4):
            dx = side * (j - 1.5) * 0.0225
            s.orb((x + dx, 0.014, 0.724), (0.010, 0.010, 0.011), ARMOR if j in (1, 2) else STEEL, 10, 6)

        # Four segmented naturally curled cyber-gauntlet fingers (Digits0 / Digits1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0225
            short = ((j - 1.2) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.008, 0.684 + short),
                (x + dx * 1.08, -0.028, 0.654 + short),
                (x + dx * 1.02, -0.048, 0.646 + short),
            ]
            s.line(f_path, 0.0114, DARK_ARMOR, 0.0082, 12)
            for j_idx, joint in enumerate(f_path[1:3]):
                s.orb(joint, (0.0104, 0.0108, 0.0108), ARMOR if j_idx == 0 else STEEL, 10, 6)


def build_head_and_visor(s):
    """Continuous sculpted dark brushed-titanium & obsidian cyber-ronin tactical helmet (`Head`,
    pivot (0, 0, 1.483)) with deeply recessed luminous electric cyan-ice T-slit / V-optic visor
    sensor lenses beneath an angled armored brow overhang, flush brushed copper-bronze temple & jaw
    trim inlays, louvered cheek vents, flush circular YZ-plane ear-comm pods, and 3-tier armored
    kabuto shikoro neck-guard plates!

    NO scattered floating blobs, NO sideways hoop rings, NO cartoon eyeballs — deliberate helmet
    turns convey attention!
    """
    s.group("Head", HEAD_PIVOT)
    z = 1.650  # Optical visor center height

    # =========================================================================
    # 1. SLEEK CONTINUOUS TACTICAL HELMET CRANIUM DOME (64-segment smooth shell)
    # =========================================================================
    dome_prof = [
        # (dz,     rx,    ry,    y_off)
        (-0.128, 0.068, 0.080, -0.004),  # Neck base seal
        (-0.100, 0.086, 0.102, -0.008),  # Lower jaw/nape curve
        (-0.062, 0.100, 0.118, -0.006),  # Cheekbone level
        (-0.016, 0.110, 0.128, -0.004),  # Optical temple level
        ( 0.032, 0.114, 0.132, -0.004),  # Brow ridge crown
        ( 0.076, 0.110, 0.126, -0.002),  # Forehead dome
        ( 0.114, 0.092, 0.108,  0.000),  # Upper cranium
        ( 0.142, 0.058, 0.070,  0.002),  # Crown cap
        ( 0.158, 0.014, 0.018,  0.002),  # Apex
    ]
    dzs, rxs, rys, yos = zip(*dome_prof)

    def _dome_pt(dz, ang_from_front, r_extra=0.0):
        """Exact point on the smooth helmet dome shell (ang=0 -> -Y front, +pi/2 -> +X left)."""
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        ca = sin(ang_from_front)
        sa = -cos(ang_from_front)
        front = max(0.0, -sa)
        jaw_taper = 1.0 - 0.18 * max(0.0, -dz / 0.128) * (front ** 1.2)
        return ((rx * jaw_taper + r_extra) * ca, yo + (ry + r_extra) * sa, z + dz)

    dome_rows = []
    for dz in np.linspace(-0.128, 0.158, 42):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            jaw_taper = 1.0 - 0.18 * max(0.0, -dz / 0.128) * (front ** 1.2)
            # Subtle flush sagittal crown panel contour
            crown_ridge = 0.0035 * exp(-((ca / 0.24) ** 2)) * max(0.0, dz / 0.14)
            # Smoothly recess the front optical cavity inside the dome so the recessed visor has REAL depth!
            visor_well = (
                0.024
                * exp(-(((dz - 0.002) / 0.022) ** 2))
                * exp(-((ca / 0.54) ** 2))
                * (front ** 2.0)
            )
            px = rx * jaw_taper * ca
            py = yo + (ry + crown_ridge - visor_well) * sa
            row.append((px, py, z + dz))
        dome_rows.append(row)
    s.rings(dome_rows, ARMOR, True, True)

    # =========================================================================
    # 2. CONTINUOUS SCULPTED DARK BRUSHED-TITANIUM & OBSIDIAN TACTICAL FACEPLATE
    #    Seamless forehead V-plate -> angled brow overhang -> tapered nose bridge ->
    #    contoured cheeks -> chiseled chin guard (EXACT silhouette of 30.jpg!)
    # =========================================================================
    # A. Flush-Blended Forehead V-Plate & Angled Armored Brow Overhang (ZERO abrupt step at top!)
    brow_rows = []
    for iv, v in enumerate(np.linspace(0.0, 1.0, 18)):
        row = []
        for u in np.linspace(-1.0, 1.0, 43):
            ang = u * 1.10
            center_v = exp(-((u / 0.25) ** 2))
            dz_lo = 0.022 - 0.015 * center_v + 0.008 * (u * u)
            dz_hi = 0.124 - 0.028 * (u * u)
            dz = dz_lo + (dz_hi - dz_lo) * v

            # Smoothly juts forward at bottom brow overhang (v=0) and seats cleanly 2.6mm proud of dome at hairline (v=1)
            feather = (1.0 - v) ** 1.35
            overhang = 0.0026 + 0.0105 * feather * (cos(ang) ** 1.3) + 0.0020 * sin(pi * v)
            row.append(_dome_pt(dz, ang, r_extra=overhang))
        brow_rows.append(row)
    s.rings(brow_rows, FACEPLATE, True, False)
    # Crisp beveled brow lower shadow lip & clean machined upper forehead seam (zero coplanar Z-fighting!)
    s.line(brow_rows[0], 0.0034, DARK_ARMOR, n=6)
    s.line(brow_rows[-1], 0.0020, DARK_ARMOR, n=5)
    # Twin subtle forehead panel seams sweeping up into the crown (exact motif from SourceCrops/30.jpg!)
    for side in (-1, 1):
        f_seam = [_dome_pt(0.024 + 0.098 * t, side * (0.28 + 0.34 * t), r_extra=0.0035 * (1.0 - 0.65 * t))
                  for t in np.linspace(0.0, 1.0, 14)]
        s.line(f_seam, 0.0022, DARK_ARMOR, n=5)

    # B. Continuous Lower Tactical Faceplate Mask (nose bridge -> tapered cheeks -> chiseled chin guard!)
    mask_rows = []
    for iv, v in enumerate(np.linspace(0.0, 1.0, 22)):
        row = []
        for u in np.linspace(-1.0, 1.0, 47):
            au = abs(u)
            ang = u * 1.08

            # Smoothly sculpted cheek-rim dipping cleanly below each recessed optic slot & meeting nose bridge!
            optic_cutout = 0.021 * exp(-(((au - 0.42) / 0.21) ** 2))
            nose_peak = 0.025 * exp(-((au / 0.17) ** 2))
            dz_top = -0.006 + nose_peak - optic_cutout + 0.014 * (au ** 2.1)
            dz_bot = -0.118 + 0.036 * (au ** 1.50)
            dz = dz_bot + (dz_top - dz_bot) * v

            # Smoothly sculpted continuous faceplate prow & cheekbone bevel, feathering cleanly at temple edges!
            edge_fade = 1.0 - 0.72 * (au ** 2.8)
            prow = 0.012 * exp(-((au / 0.34) ** 2)) * (0.45 + 0.55 * sin(pi * (0.15 + 0.72 * v)))
            cheek_bevel = 0.005 * exp(-(((au - 0.62) / 0.20) ** 2)) * (0.4 + 0.6 * v)
            r_ext = (0.0035 + prow + cheek_bevel) * edge_fade
            row.append(_dome_pt(dz, ang, r_extra=r_ext))
        mask_rows.append(row)
    s.rings(mask_rows, FACEPLATE, True, False)
    s.line(mask_rows[0], 0.0036, DARK_ARMOR, n=6)
    s.line(mask_rows[-1], 0.0028, DARK_ARMOR, n=6)
    # Flush sculpted tactical chin-plate bevel panel
    s.block((0.0, -0.112, z - 0.100), (0.022, 0.010, 0.014), DARK_ARMOR, 0.32)

    # =========================================================================
    # 3. DEEPLY RECESSED LUMINOUS ELECTRIC CYAN-ICE V-OPTIC VISOR CAVITY
    #    Tucked cleanly behind overhanging brow & cheek bevels — ZERO floating blobs!
    # =========================================================================
    # Glossy deep obsidian optical visor trough spanning temple-to-temple inside the brow recess
    visor_rows = []
    for iv, v in enumerate(np.linspace(-1.0, 1.0, 10)):
        row = []
        for u in np.linspace(-1.0, 1.0, 35):
            ang = u * 0.90
            r_v = 0.111
            pz = z + 0.004 + 0.018 * v + 0.004 * (u * u)
            row.append((r_v * sin(ang), -0.004 - r_v * cos(ang), pz))
        visor_rows.append(row)
    s.rings(visor_rows, VISOR_GLASS, True, False)

    # Subtle recessed horizontal cyan-ice T-sensor bridge slit tucked deep under brow overhang
    t_strip = [
        (0.1130 * sin(u * 0.58), -0.004 - 0.1130 * cos(u * 0.58), z + 0.009 + 0.003 * (u * u))
        for u in np.linspace(-1.0, 1.0, 21)
    ]
    s.line(t_strip, 0.0020, SIGNAL, n=6)

    # Twin Sharp, Menacing Angled Luminous Cyan-Ice V-Optic Visor Lenses (EXACT look of SourceCrops/30.jpg!)
    for side in (-1, 1):
        eye_rows = []
        for iv, v in enumerate(np.linspace(-1.0, 1.0, 9)):
            row = []
            for u in np.linspace(-1.0, 1.0, 17):
                env = max(0.0, 1.0 - (u * u)) ** 0.56
                ang_e = side * (0.36 + 0.19 * u)
                tilt_z = 0.0072 * u
                pz = z + 0.003 + tilt_z + 0.0085 * v * env
                r_e = 0.1155 + 0.0022 * env * (1.0 - v * v)
                row.append((r_e * sin(ang_e), -0.004 - r_e * cos(ang_e), pz))
            eye_rows.append(row if side > 0 else row[::-1])
        s.rings(eye_rows, SIGNAL, True, False)

    # =========================================================================
    # 4. FLUSH COPPER-BRONZE TEMPLE INLAYS, CHEEK VENTS & YZ-PLANE EAR-COMM PODS
    # =========================================================================
    for side in (-1, 1):
        # Flush burnished copper-bronze upper temple inlay hugging exact dome contour (EXACT 30.jpg!)
        temple_pts = [
            _dome_pt(0.068 - 0.024 * (t ** 1.4), side * (0.76 + 0.64 * t), r_extra=0.0025)
            for t in np.linspace(0.0, 1.0, 10)
        ]
        s.line(temple_pts, 0.0042, COPPER, 0.0034, n=7)

        # Flush louvered lower cheek vents + subtle copper-bronze jaw-vent trim hugging exact faceplate surface!
        for j_v in range(3):
            dz0 = -0.056 - 0.010 * j_v
            vent_pts = [
                _dome_pt(dz0 - 0.006 * t, side * (0.56 + 0.24 * t), r_extra=0.0040)
                for t in np.linspace(0.0, 1.0, 6)
            ]
            s.line(vent_pts, 0.0020, UNDERSUIT, n=5)
        jaw_copper = [
            _dome_pt(-0.084 + 0.018 * t, side * (0.52 + 0.34 * t), r_extra=0.0046)
            for t in np.linspace(0.0, 1.0, 8)
        ]
        s.line(jaw_copper, 0.0030, COPPER, 0.0024, n=6)

        # Flush-mounted multi-stepped circular armored ear-comm pod with TRUE YZ-plane copper trim ring!
        s.bar((side * 0.098, 0.006, z + 0.006), (side * 0.118, 0.006, z + 0.006), 0.032, DARK_ARMOR, 0.030, n=26)
        s.bar((side * 0.116, 0.006, z + 0.006), (side * 0.123, 0.006, z + 0.006), 0.023, ARMOR, 0.021, n=24)
        _yz_hoop(s, (side * 0.120, 0.006, z + 0.006), 0.025, 0.0030, COPPER, 24)
        s.bar((side * 0.122, 0.006, z + 0.006), (side * 0.126, 0.006, z + 0.006), 0.012, UNDERSUIT, n=18)

    # =========================================================================
    # 5. 3-TIER ARMORED KABUTO SHIKORO NECK-GUARD PLATES (rear & side nape)
    # =========================================================================
    for j_sh, (z_top_s, z_bot_s, r_top_s, r_bot_s, sh_tile) in enumerate((
        (z - 0.058, z - 0.084, 0.108, 0.116, DARK_ARMOR),
        (z - 0.080, z - 0.106, 0.112, 0.121, ARMOR),
        (z - 0.102, z - 0.128, 0.116, 0.125, DARK_ARMOR),
    )):
        sh_rows = []
        for v in np.linspace(0.0, 1.0, 6):
            zs_r = z_bot_s + (z_top_s - z_bot_s) * v
            rs_r = r_bot_s + (r_top_s - r_bot_s) * v
            row = []
            for a in np.linspace(-0.14, pi + 0.14, 28):
                ca, sa = cos(a), sin(a)
                back_drop = 0.008 * max(0.0, sa)
                row.append((rs_r * ca, 0.006 + (rs_r * 1.05) * sa, zs_r - back_drop))
            sh_rows.append(row)
        _curved_lame(
            s, sh_rows, 0.0060, sh_tile, inner_tile=UNDERSUIT,
            smooth=True, rim_tile=COPPER if j_sh == 2 else STEEL, rim_r=0.0022,
        )
