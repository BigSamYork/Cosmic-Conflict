"""27 · Ironclad Vance, The Heavy Exo-Breaker ("A salvage frame built to shear steel now opens jammed clinic doors.").

Team 2 — Forge Meridian Wave 7 Rebuild (Devon Briggs):
- FIXES HOLD DEFECT #1 ("Replace scale shapes with broad overlapping industrial plates, shoulders and boots"):
  * Completely replaces all reptilian/diamond chest scales & boxy low-poly limbs with imposing,
    broad-shouldered heavy rescue/salvage exo-breaker industrial armor faithful to SourceCrops/27.jpg:
    - Thick beveled matte-satin olive-graphite & dark-iron overlapping chest cuirass (`Chest`),
      over-shoulder bolted harness yokes with warm bronze clasps, recessed mechanical tie-down
      ports, central bronze lower-chest latch trapezoid, twin diagonal oblique hydraulic piston
      struts, 3 broad overlapping horizontal dark-graphite abdominal plates, chunky utility belt
      with 4 riveted salvage pouches, heavy trapezoidal codpiece, and imposing dorsal hydraulic
      power-pack with twin upper pressure canisters.
    - Massive broad domed/beveled overlapping industrial shoulder pauldrons (`Upper0/1`) with
      recessed bolts, subtle weathered hazard stencil trim, and visible hydraulic actuators;
      heavy mechanical elbows & reinforced hydraulic forearm bracers (`Fore0/1`) with recessed
      right-forearm cyan diagnostic display; and heavy steel door-prying gauntlets (`Palm0/1`
      + `Digits0/1`) with reinforced knuckle bars and articulated armored fingers.
    - Broad overlapping thigh armor cuisses (`Thigh0/1`) with outer left-thigh salvage breaker
      tool holster, circular YZ-plane bolted knee hubs, thick faceted hexagonal kneecaps, massive
      overlapping industrial shin greaves with rear hydraulic calf pistons (`Shin0/1`), and heavy
      wide-tread lugged armored industrial mag-boots (`Foot0/1`).
    - Rugged welded industrial salvage visor helmet (`Head`, pivot (0, 0, 1.483)) with stepped
      central bronze-capped dorsal crest, deeply recessed horizontal optical trough (`Gaze`,
      pivot (0, -0.14, 1.665)) housing luminous ice-cyan dual optic lenses & sensor slit bar,
      heavy armored chin-guard bumper with vertical breather grille, flush YZ-plane circular ear
      pods with side warning beacons, right-side whip comm antenna, left-brow sensor lamp pod,
      and sealed hydraulic collar ring.
- FIXES HOLD DEFECT #2 ("Remove bright chest flashes during recoil"):
  * ZERO emissive (`tile == 4`) panels or gems anywhere on the chest! Chest cuirass plates use
    matte-satin weathered industrial steel (`roughness 0.50-0.56`) with flat/beveled planes so
    ZERO bright chest flashes occur during `Bump` recoil or `Reply`!
- WEATHERED HEAVY SALVAGE TARP / HALF-CAPE & SPLIT INDUSTRIAL HIP-APRON PANELS (ZERO CLIPPING):
  * Oil-weathered heavy canvas dorsal salvage tarp/half-cape (`Cape`, pivot (0, 0.14, 1.38))
    clearing the dorsal hydraulic pack cleanly + split heavy reinforced canvas/leather industrial
    hip-apron panels (`Flap0`/`Flap1`, pivots (±0.095, 0, 0.913)) with custom `cloth_keys()`
    (`Flow`/`Sway`) — ZERO thigh, knee, tool-holster, or armor clipping across all 5 cantina poses!
- Paired with 2048x1536 Nano Banana Pro (all 4 swatches) + GIMP 3.2 GEGL look-dev PBR atlases
  (`v27_albedo.png`, `v27_normal.png`, `v27_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v27.py tiles 0..11
PALETTE = "3f443d 82867e 9f7d5d 8a8e86 5ee6ff"
FINISH = ["a0a5a8", "24272b", "4c443a", "6e726a", "121b22"]
TILE_OVERRIDES = {10: "242823", 11: "494e50"}

# Tile indices matching paint_v27.py (4x3 atlas, 2048x1536)
CANVAS = 0       # Oil-weathered heavy salvage tarp & industrial hip apron canvas
ARMOR = 1        # Primary broad weathered olive-graphite industrial steel plates (matte-satin)
BRONZE = 2       # Weathered hammered industrial bronze clasps, latch, brow bumper & pivot rings
HELM_ALLOY = 3   # Continuous brushed olive-titanium helmet dome & welded faceplate alloy
SIGNAL = 4       # Emissive ice-cyan helmet Gaze optics, brow lamp lens & right-forearm readout (ZERO on chest!)
STEEL = 5        # Machined bare satin steel hydraulic pistons, buckle, knuckles & whip antenna
UNDERSUIT = 6    # Ribbed matte charcoal-graphite hydraulic undersuit, joint bellows & mag-boot soles
LEATHER = 7      # Heavy oiled olive-umber industrial saddle leather belt, pouches & straps
HAZARD = 8       # Weathered industrial salvage hazard warning chevron stencil trim
VISOR_DARK = 9   # Glossy smoked-graphite recessed optical trough & forearm display glass
LINING = 10      # Dark charcoal-olive matte inner tarp & hip-apron canvas lining
DARK_ARMOR = 11  # Heavy dark weathered graphite-iron secondary plates (ab lames, collar, pack, chin bumper)

SURFACE_KINDS = {
    0: "cloth",
    1: "plate",
    2: "brass",
    3: "metal",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "plate",
    9: "glass",
    10: "cloth",
    11: "plate",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
GAZE_PIVOT = (0.0, -0.14, 1.665)  # 1.665 - 1.483 = 0.182 matches voyager_registry.gd gaze.position.y!
CAPE_PIVOT = (0.0, 0.14, 1.38)


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (heavy salvage canvas stride sway & zero-clip clearance) and Sway (turn-lag drape)."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.070 if group_name == "Cape" else 0.048
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        # Heavy oil-weathered salvage canvas tarp has weighted, grounded swing rearward (+Y) well clear of pack & legs
        ripple = (0.011 * np.sin(x * 13.0 + t * 4.2) + 0.005 * np.cos(x * 21.0 - t * 3.2)) * pin
        dx = 0.022 * np.sign(x) * np.clip(np.abs(x) / 0.28, 0.0, 1.0) * pin
        dy = 0.118 * pin + 0.018 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.030 * pin * t + 0.006 * np.cos(x * 11.0 + t * 3.8) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.094 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.022 * pin * np.sin(x * 9.5 + t * 4.0)
        sz = 0.012 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split heavy canvas/leather industrial hip-apron panels flare cleanly outward & back clear of thighs & holster
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        ripple = 0.006 * np.sin(x * 14.0 + t * 3.8) * pin
        dx = side * 0.048 * pin + 0.004 * np.sin(y * 11.0 + t * 3.4) * pin
        dy = (0.024 + 0.038 * is_rear) * pin + ripple
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.038 * pin * (0.80 + 0.20 * np.cos(t * 3.6))
        sy = 0.012 * pin * np.sin(x * 10.0 + t * 3.8)
        sz = 0.007 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.009 * np.sin(x * 13.0 + t * 4.0) * pin
        flow_delta = np.column_stack((0.008 * np.sin(t * 4.2) * pin, 0.055 * pin + ripple, 0.014 * pin * t))
        sway_delta = np.column_stack((0.038 * pin, 0.010 * pin * np.sin(x * 10.0), 0.007 * pin * t))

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


def _armor_strap(s, path, half_w, half_t, tile, trim_tile=None):
    """Heavy beveled industrial harness yoke/strap hugging torso contour cleanly."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.50), (-0.80, -1.0), (0.80, -1.0), (1.0, -0.50),
        (1.0, 0.50), (0.80, 1.0), (-0.80, 1.0), (-1.0, 0.50),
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
            s.line([r[idx] for r in rows], 0.0020, trim_tile, n=5)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=None, hem_radius=0.0036):
    """Double-sided heavy industrial canvas sheet with real thickness & optional reinforced binding."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _bevel_plate_cyl(s, cx, cy, z0, z1, r0, r1, a0, a1, thickness, tile,
                     nu=18, nv=8, y_scale=1.0, ridge_amp=0.0, side=1, smooth=True):
    """Thick beveled curved industrial steel armor plate around vertical axis (cx, cy)."""
    rows = []
    for v in np.linspace(0.0, 1.0, nv):
        z = z0 + (z1 - z0) * v
        r_base = r0 + (r1 - r0) * v
        edge_v = sin(pi * v) ** 0.32
        row = []
        for u in np.linspace(0.0, 1.0, nu):
            ang = a0 + (a1 - a0) * u
            edge_u = sin(pi * u) ** 0.26
            bevel = thickness * edge_v * edge_u
            ridge = ridge_amp * (sin(pi * u) ** 2.0) * (0.4 + 0.6 * sin(pi * v))
            r = r_base + bevel + ridge
            row.append((cx + r * cos(ang), cy + r * y_scale * sin(ang), z))
        rows.append(row if side > 0 else row[::-1])
    s.rings(rows, tile, smooth, False)
    return rows


def _bolt(s, pos, radius=0.006, tile=STEEL):
    """Recessed industrial hex-head rivet/bolt stud."""
    s.orb(pos, (radius, radius * 0.72, radius), tile, 8, 5)


def build(s):
    build_torso_and_hydraulic_pack(s)
    build_salvage_tarp_cape(s)
    build_industrial_hip_aprons(s)
    build_legs_and_mag_boots(s)
    build_arms_and_breaker_gauntlets(s)
    build_heavy_salvage_helmet(s)


def build_torso_and_hydraulic_pack(s):
    """Imposing broad-shouldered heavy exo-breaker cuirass (ZERO reptilian scales, ZERO chest emissives!):
    - Thick beveled overlapping olive-graphite industrial breastplate with recessed bolts & structural ribs
    - Bolted over-shoulder harness yokes with weathered bronze clasps
    - Central bronze lower-chest latch trapezoid + twin diagonal hydraulic oblique piston struts
    - 3 broad overlapping horizontal dark-graphite abdominal plates
    - Heavy industrial utility belt with chunky rectangular salvage pouches & trapezoidal codpiece
    - Imposing dorsal hydraulic power-pack with twin vertical pressure cylinders & radiator vents
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Broad, Muscular Ribbed Hydraulic Undersuit Torso Core
    s.form([
        (0.775, 0.146, 0.114),
        (0.848, 0.168, 0.128),
        (0.928, 0.164, 0.126),
        (1.018, 0.156, 0.124),
        (1.115, 0.174, 0.136),
        (1.230, 0.204, 0.148),
        (1.345, 0.220, 0.146),
        (1.418, 0.188, 0.120),
        (1.464, 0.108, 0.098),
    ], UNDERSUIT, 40)

    # Ribbed dark hydraulic throat seal & heavy circular neck gasket (clean under helmet turns!)
    s.form([
        (1.430, 0.094, 0.090),
        (1.488, 0.072, 0.074),
        (1.550, 0.068, 0.070),
    ], UNDERSUIT, 28)
    for z_r in (1.470, 1.498, 1.524):
        s.hoop((0.0, 0.0, z_r), 0.074, 0.0048, DARK_ARMOR, False, 24)

    # 2. Heavy Sealed Hydraulic Collar Ring / Bolted Gorget Flange (EXACT silhouette of 27.jpg!)
    gorget_rows = []
    for t in np.linspace(0.0, 1.0, 12):
        z_base = 1.388 + 0.094 * t
        rx = 0.166 - 0.048 * (t ** 0.85)
        ry = 0.140 - 0.032 * (t ** 0.85)
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            z = z_base - 0.036 * (front ** 1.7) * t + 0.018 * (back ** 1.2) * t
            flare = 0.010 * sin(pi * t)
            row.append(((rx + flare) * ca, (ry + flare) * sa - 0.006 * front, z))
        gorget_rows.append(row)
    s.rings(gorget_rows, DARK_ARMOR, True, True)
    # Chunky beveled front collar guard block & machined steel pressure seal lip
    s.block((0.0, -0.128, 1.416), (0.058, 0.020, 0.024), ARMOR, 0.24)
    s.line(gorget_rows[-1] + gorget_rows[-1][:1], 0.0042, STEEL, n=6)

    # Twin Heavy Over-Shoulder Bolted Harness Yokes + Bronze Latch Clasps (EXACT match to 27.jpg!)
    for side in (-1, 1):
        yoke = [
            (side * 0.114, -0.156, 1.380),
            (side * 0.144, -0.104, 1.434),
            (side * 0.156,  0.006, 1.454),
            (side * 0.138,  0.118, 1.428),
        ]
        _armor_strap(s, yoke, 0.032, 0.012, ARMOR, trim_tile=DARK_ARMOR)
        # Heavy bronze latch plate & steel retaining pin on upper front yoke
        s.block((side * 0.116, -0.156, 1.392), (0.024, 0.014, 0.022), BRONZE, 0.22)
        s.block((side * 0.116, -0.168, 1.392), (0.014, 0.006, 0.010), STEEL, 0.20)
        _bolt(s, (side * 0.132, -0.134, 1.422), 0.0065, STEEL)

    # 3. Broad Overlapping Industrial Steel Breastplate Cuirass (ZERO scales, ZERO chest glow!)
    # Sculpted as ONE thick, crisp beveled industrial trapezoidal chest armor hood (z = 1.215..1.402)
    chest_rows = []
    n_v, n_u = 16, 33
    for v in np.linspace(0.0, 1.0, n_v):
        row = []
        for u in np.linspace(-1.0, 1.0, n_u):
            au = abs(u)
            # Broad trapezoidal industrial plate: wider at upper chest, tapering crisply toward sternum latch
            hw = 0.164 + 0.044 * (v ** 0.72)
            px = hw * u

            # Lower edge dips sharply around center bronze latch and steps up toward ribcage sides
            center_dip = 0.020 * exp(-((au / 0.28) ** 2))
            z_lo = 1.224 - center_dip + 0.030 * (au ** 1.45)
            z_hi = 1.398 - 0.024 * (au ** 1.50)
            pz = z_lo + (z_hi - z_lo) * v

            # Thick flat-beveled industrial steel curvature (nearly vertical front face -> ZERO upward mirror flash!)
            wrap_y = -0.172 + 0.102 * (au ** 1.85)
            # Crisp trapezoidal industrial bevel plateau (thick matte-satin plate!)
            edge_u = max(0.0, 1.0 - (au ** 4.0)) ** 0.45
            edge_v = sin(pi * v) ** 0.34
            plate_thick = 0.018 * edge_u * edge_v
            # Subtle vertical sternum crease & upper horizontal armor step
            sternum_groove = 0.004 * exp(-((au / 0.08) ** 2))
            py = wrap_y - plate_thick + sternum_groove
            row.append((px, py, pz))
        chest_rows.append(row)
    s.rings(chest_rows, ARMOR, False, False)
    # Heavy bolted dark-iron structural trim borders framing the broad cuirass
    s.line(chest_rows[0], 0.0050, DARK_ARMOR, n=6)
    s.line(chest_rows[-1], 0.0046, DARK_ARMOR, n=6)

    # Raised upper-center rectangular beveled weld plate & recessed horizontal rivet bar (EXACT 27.jpg!)
    s.block((0.0, -0.184, 1.356), (0.068, 0.012, 0.024), ARMOR, 0.26)
    s.block((0.0, -0.192, 1.356), (0.044, 0.005, 0.009), DARK_ARMOR, 0.20)
    # Recessed circular mechanical tie-down ports & perimeter hex bolts on chest cuirass (NON-EMISSIVE!)
    for side in (-1, 1):
        # Outer chest dark mechanical tie-down ring (matches dark hex-bolt socket on 27.jpg!)
        s.bar((side * 0.108, -0.168, 1.298), (side * 0.114, -0.182, 1.298), 0.017, DARK_ARMOR, 0.015, n=12)
        s.bar((side * 0.113, -0.180, 1.298), (side * 0.116, -0.186, 1.298), 0.009, UNDERSUIT, n=10)
        # Perimeter industrial bolts across chest plate
        for bx, by, bz in (
            (0.082, -0.186, 1.368),
            (0.152, -0.158, 1.344),
            (0.146, -0.156, 1.262),
            (0.066, -0.186, 1.256),
        ):
            _bolt(s, (side * bx, by, bz), 0.0060, STEEL)
        # Side oblique bronze mechanical bumper bracket beneath lower pec edge (EXACT 27.jpg!)
        s.block((side * 0.138, -0.146, 1.236), (0.022, 0.014, 0.018), BRONZE, 0.26)
        s.block((side * 0.148, -0.152, 1.236), (0.009, 0.008, 0.010), DARK_ARMOR, 0.20)

    # Central Lower-Chest Weathered Bronze Trapezoidal Latch Plate (EXACT centerpiece from SourceCrops/27.jpg!)
    s.block((0.0, -0.174, 1.202), (0.056, 0.020, 0.028), DARK_ARMOR, 0.26)
    s.block((0.0, -0.188, 1.202), (0.042, 0.012, 0.020), BRONZE, 0.24)
    s.block((0.0, -0.197, 1.206), (0.028, 0.004, 0.006), DARK_ARMOR, 0.18)

    # 4. Three Broad Overlapping Horizontal Dark-Graphite Abdominal Armor Plates (z = 1.018..1.182, ZERO scales!)
    ab_specs = [
        (1.132, 1.184, 0.128, 0.114, -0.164, DARK_ARMOR),
        (1.074, 1.132, 0.116, 0.102, -0.158, DARK_ARMOR),
        (1.016, 1.074, 0.104, 0.090, -0.152, DARK_ARMOR),
    ]
    for z_lo, z_hi, w_top, w_bot, y_fr, a_tile in ab_specs:
        ab_rows = []
        for v in np.linspace(0.0, 1.0, 6):
            z = z_lo + (z_hi - z_lo) * v
            hw = w_bot + (w_top - w_bot) * v
            row = []
            for u in np.linspace(-1.0, 1.0, 17):
                ang = u * 0.88
                px = hw * sin(ang) * 1.16
                # Step outward slightly at top edge so plates overlap like heavy overlapping roof/industrial lames!
                overlap = 0.007 * (1.0 - v)
                py = y_fr + 0.058 * (1.0 - cos(ang)) - overlap
                pz = z - 0.009 * (1.0 - u * u)
                row.append((px, py, pz))
            ab_rows.append(row)
        s.rings(ab_rows, a_tile, False, False)
        s.line(ab_rows[0], 0.0036, UNDERSUIT, n=5)
        s.line(ab_rows[-1], 0.0028, ARMOR, n=5)

    # Twin Diagonal Oblique Hydraulic Strut Pistons & Flank Armor Ribs (EXACT detail from 27.jpg!)
    for side in (-1, 1):
        # Heavy hydraulic oblique piston running from lower pec bracket down to front hip belt
        p_top = (side * 0.132, -0.138, 1.216)
        p_mid = (side * 0.104, -0.144, 1.118)
        p_bot = (side * 0.086, -0.142, 1.018)
        s.bar(p_top, p_mid, 0.014, DARK_ARMOR, 0.013, n=12)
        s.bar(p_mid, p_bot, 0.009, STEEL, 0.009, n=10)
        s.orb(p_mid, (0.016, 0.016, 0.014), BRONZE, 10, 6)
        # Side armored rib bars wrapping flank
        for k_rib in range(3):
            zr = 1.046 + 0.056 * k_rib
            s.line([
                (side * (0.112 + 0.008 * k_rib), -0.112, zr),
                (side * (0.164 + 0.012 * k_rib), -0.042, zr + 0.012),
                (side * (0.168 + 0.012 * k_rib),  0.056, zr + 0.020),
            ], 0.013, DARK_ARMOR, 0.011, n=8)

    # Heavy Rear Upper Back Armor Shell (under dorsal hydraulic power-pack)
    s.form([
        (1.035, 0.164, 0.134),
        (1.165, 0.188, 0.146),
        (1.305, 0.212, 0.152),
        (1.395, 0.196, 0.134),
    ], DARK_ARMOR, 32)

    # 5. Heavy Industrial Utility Belt, Steel Buckle & Chunky Rectangular Salvage Pouches (EXACT 27.jpg!)
    s.form([
        (0.938, 0.178, 0.142),
        (0.958, 0.184, 0.146),
        (1.004, 0.184, 0.146),
        (1.020, 0.176, 0.140),
    ], DARK_ARMOR, 40)
    # Center wide machined steel industrial belt buckle + vertical webbing keepers
    s.block((0.0, -0.154, 0.980), (0.044, 0.016, 0.032), STEEL, 0.22)
    s.block((0.0, -0.166, 0.980), (0.026, 0.006, 0.020), DARK_ARMOR, 0.18)
    for side in (-1, 1):
        for kx_o in (0.058, 0.094):
            s.block((side * kx_o, -0.148 + 0.012 * (kx_o > 0.07), 0.980), (0.010, 0.014, 0.036), ARMOR, 0.20)
        # 2 Chunky Heavy Salvage Pouches per side on hips (EXACT match to 27.jpg!)
        for px_o, py_o, pw, pd in ((0.142, -0.118, 0.036, 0.032), (0.190, -0.052, 0.038, 0.036)):
            s.block((side * px_o, py_o, 0.974), (pw, pd, 0.048), LEATHER, 0.22)
            s.block((side * px_o, py_o - 0.008, 0.994), (pw * 1.05, pd * 0.96, 0.020), DARK_ARMOR, 0.24)
            _bolt(s, (side * px_o, py_o - pd * 0.95, 0.984), 0.0055, BRONZE)

    # 6. Heavy Trapezoidal Industrial Pelvis / Codpiece Plate (EXACT 27.jpg!)
    cod_rows = []
    for v in np.linspace(0.0, 1.0, 9):
        z = 0.780 + 0.160 * v
        hw = 0.046 + 0.062 * (v ** 0.75)
        y_c = -0.124 - 0.030 * sin(pi * (0.25 + 0.55 * v))
        row = []
        for u in np.linspace(-1.0, 1.0, 15):
            px = hw * u
            py = y_c + 0.030 * (u * u) - 0.008 * (1.0 - abs(u)) * sin(pi * v)
            row.append((px, py, z))
        cod_rows.append(row)
    s.rings(cod_rows, ARMOR, False, False)
    s.line(cod_rows[0], 0.0040, DARK_ARMOR, n=6)
    s.line(cod_rows[-1], 0.0036, STEEL, n=6)

    # 7. Imposing Dorsal Hydraulic Power-Pack & Twin Pressure Canisters (Profile/Back hero silhouette!)
    # Beveled heavy steel exo-frame housing on upper back (y = +0.135..+0.238, z = 1.12..1.45)
    s.block((0.0, 0.184, 1.285), (0.136, 0.056, 0.148), DARK_ARMOR, 0.28)
    s.block((0.0, 0.228, 1.288), (0.106, 0.020, 0.118), ARMOR, 0.24)
    # Recessed horizontal armored radiator fins + subtle weathered hazard stripe bar on dorsal pack
    for z_v in (1.210, 1.242, 1.274, 1.306, 1.338):
        s.block((0.0, 0.246, z_v), (0.072, 0.006, 0.009), UNDERSUIT, 0.16)
    s.block((0.0, 0.244, 1.182), (0.088, 0.008, 0.016), HAZARD, 0.20)
    # Twin Heavy Vertical Hydraulic Pressure Cylinders flanking upper back (peeking behind shoulders in 27.jpg!)
    for side in (-1, 1):
        s.bar((side * 0.104, 0.172, 1.160), (side * 0.108, 0.160, 1.468), 0.042, ARMOR, 0.040, n=20)
        s.orb((side * 0.108, 0.160, 1.470), (0.040, 0.040, 0.026), DARK_ARMOR, 18, 9)
        for z_ring in (1.210, 1.370, 1.450):
            s.hoop((side * 0.107, 0.164, z_ring), 0.044, 0.0055, BRONZE if z_ring > 1.40 else STEEL, False, 18)
        # Exposed hydraulic side actuator piston rod on outer pack wall
        s.bar((side * 0.136, 0.194, 1.168), (side * 0.136, 0.194, 1.385), 0.010, STEEL, 0.010, n=12)
        s.hoop((side * 0.136, 0.194, 1.268), 0.014, 0.004, DARK_ARMOR, False, 12)
    # Heavy bolted tarp-hanger clamp rail mounted flush onto dorsal pack rear housing (ZERO air gap in Profile!)
    s.block((0.0, 0.240, 1.346), (0.142, 0.018, 0.022), DARK_ARMOR, 0.22)
    s.bar((-0.150, 0.252, 1.346), (0.150, 0.252, 1.346), 0.011, STEEL, 0.011, n=12)
    for side in (-1, 1):
        s.block((side * 0.118, 0.244, 1.346), (0.018, 0.020, 0.028), LEATHER, 0.20)


def build_salvage_tarp_cape(s):
    """Rugged, oil-weathered heavy canvas dorsal salvage utility half-cape / tarp (`Cape`,
    pivot (0, 0.14, 1.38)) clamped flush onto the dorsal pack rail (`y = 0.252`), draping cleanly
    behind the heavy dorsal hydraulic pack and legs with weighty folds — ZERO gap, ZERO clipping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 36, 48
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = weathered hem, 1 = dorsal pack clamp rail anchor
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X, 1 = +X

    for v in vs:
        drop = 1.0 - v
        # Clamped flush onto pack rail at top (y=0.252), curving smoothly outward over lower pack & draping down!
        pack_clear = 0.020 * exp(-((drop - 0.16) / 0.24) ** 2)
        y_base = 0.252 + pack_clear + 0.044 * sin(drop * pi * 0.72) + 0.028 * (drop ** 1.30)
        # Natural heavy utility salvage half-cape taper: tucked behind shoulders, broadening smoothly toward hem
        half_w = 0.166 + 0.078 * (drop ** 0.85)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.028 * (su * su) * (0.28 + 0.72 * (v ** 1.3))

            # Deep, weighty oil-weathered duck-canvas structural folds cascading naturally under gravity
            pleat_env = (drop ** 1.02) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.026 * cos(6.0 * pi * u + 0.18)
                + 0.011 * sin(11.0 * pi * u - 0.34 * drop)
                + 0.005 * cos(17.0 * pi * u + 0.55 * drop)
            ) * pleat_env
            pleat_x = 0.005 * sin(6.0 * pi * u) * pleat_env

            # Rugged industrial half-cape hem ending at mid-calf (z = 0.41..0.46, well clear of mag-boots!)
            weath = 0.009 * sin(7.0 * pi * u + 0.3) + 0.005 * cos(13.0 * pi * u)
            z_hem = 0.418 + 0.036 * (su * su) + weath
            z_top = 1.348 - 0.008 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0085, z + 0.0025 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS, inner_tile=LINING, hem_tile=LEATHER, hem_radius=0.0042)
    # Weathered industrial hazard stencil safety stripe band along lower salvage tarp hem!
    s.rings(outer_rows[:4], HAZARD, True, False)
    s.line(outer_rows[3], 0.0032, LEATHER, n=6)
    # Heavy leather side reinforcement edging & bronze grommet clamp straps flush onto pack rail
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0038, LEATHER, n=6)
    s.line(outer_rows[-1], 0.0095, LEATHER, n=8)
    for gx in (-0.130, -0.044, 0.044, 0.130):
        s.orb((gx, 0.258, 1.344), (0.011, 0.009, 0.011), BRONZE, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_industrial_hip_aprons(s):
    """Split heavy reinforced canvas/leather industrial hip-apron weld-guard panels (`Flap0`/`Flap1`,
    pivots (±0.095, 0, 0.913)) parted wide across the front so Vance's iconic SourceCrops/27.jpg
    codpiece, thigh armor, kneecaps, and left-thigh salvage holster stay 100% unobstructed —
    with generous radial clearance and ZERO leg/knee/holster clipping across all 5 poses!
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
                # Sweeps cleanly from outer-flank (-0.48 rad) around hip/outer-rear thigh to rear (+1.62 rad)
                # Leaves front thigh cuisse & left-thigh tool holster 100% clear!
                front_part = 0.26 * (drop ** 0.90) * ((1.0 - u) ** 1.25)
                ang = -0.48 + front_part + u * (2.10 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.008 * sin(4.0 * pi * u + 0.30 * drop)
                    + 0.003 * cos(8.0 * pi * u - 0.40 * drop)
                ) * (drop ** 1.10)

                # Generous radial clearance (+48mm clear of broad heavy thighs & left-thigh tool holster!)
                r_x = 0.144 + 0.042 * (drop ** 0.92) + 0.012 * (drop ** 2.0) + pleat
                r_y = 0.140 + (0.036 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                # Heavy utility mid-thigh industrial apron hem (z = 0.568..0.628 — NEVER touches kneecaps!)
                front_lift = 0.048 * ((1.0 - u) ** 1.50)
                z_hem = 0.568 + front_lift + 0.016 * is_back + 0.004 * sin(6.0 * pi * u)
                z_top = 0.946
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.014 * drop)
                cy = 0.010 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.020:
                    px = side * 0.020

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0075) * ca
                if side * ix < 0.022:
                    ix = side * 0.022
                i_row.append((ix, cy + max(0.02, r_y - 0.0075) * sa, z + 0.0020 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=CANVAS, inner_tile=LINING, hem_tile=LEATHER, hem_radius=0.0042)
        # Weathered hazard chevron trim cuff along lower apron hem + reinforced leather upper belt hanger
        s.rings(outer_rows[:3], HAZARD, True, False)
        s.line(outer_rows[2], 0.0030, LEATHER, n=6)
        s.rings(outer_rows[-3:], LEATHER, True, False)
        # Heavy leather leading front-flank edge binding
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0044, LEATHER, n=6)
        # Riveted horizontal dark-iron reinforcement stiffener battens & bronze bolts
        for row_idx in (9, 16):
            rib_pts = outer_rows[row_idx][2:-2]
            s.line(rib_pts, 0.0056, DARK_ARMOR, n=6)
            for ep in (rib_pts[1], rib_pts[len(rib_pts) // 2], rib_pts[-2]):
                _bolt(s, ep, 0.0055, BRONZE)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_mag_boots(s):
    """Broad overlapping industrial thigh armor plates (`Thigh0/1`) with outer left-thigh salvage
    breaker holster, heavy circular bolted knee hinges & faceted hexagonal kneecaps, thick overlapping
    industrial shin greaves with rear calf hydraulic actuators (`Shin0/1`), and heavy wide-tread
    lugged armored industrial mag-boots (`Foot0/1`) — faithful to SourceCrops/27.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH (Thigh0 / Thigh1, pivot (±0.095, 0, 0.913))
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Thick ribbed hydraulic undersuit thigh core
        s.form([
            (0.466, 0.072, 0.076),
            (0.560, 0.080, 0.084),
            (0.690, 0.088, 0.092),
            (0.820, 0.094, 0.098),
            (0.920, 0.096, 0.100),
        ], UNDERSUIT, 30, x=x)

        # Broad Overlapping Heavy Industrial Thigh Armor Cuisse (EXACT tapered heavy silhouette of 27.jpg!)
        cuisse_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.526 + 0.362 * t
            # Stronger heroic outer-hip quad flare tapering crisply toward knee!
            rx = 0.082 + 0.028 * (t ** 0.78) + 0.006 * sin(pi * t)
            ry = 0.088 + 0.022 * (t ** 0.75) + 0.006 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang = (-2.38 + u * 3.04) if side > 0 else (-0.76 - u * 3.04)
                front_ridge = 0.010 * max(0.0, -sin(ang)) ** 2.2
                outer_flare = 0.008 * max(0.0, side * cos(ang)) ** 1.8 * (t ** 0.7)
                bevel = 0.006 * (sin(pi * u) ** 0.36) * (sin(pi * t) ** 0.36)
                row.append((x + (rx + front_ridge + outer_flare + bevel) * cos(ang), (ry + front_ridge + bevel) * sin(ang), z))
            cuisse_rows.append(row if side > 0 else row[::-1])
        s.rings(cuisse_rows, ARMOR, False, False)
        s.line(cuisse_rows[0], 0.0044, DARK_ARMOR, n=6)
        s.line(cuisse_rows[-1], 0.0042, DARK_ARMOR, n=6)
        # Upper front thigh recessed bolt accents & subtle hazard stencil plate on right outer thigh
        _bolt(s, (x + side * 0.052, -0.090, 0.842), 0.0060, STEEL)
        _bolt(s, (x + side * 0.056, -0.078, 0.592), 0.0055, STEEL)
        if k == 0:
            s.block((x - 0.092, -0.044, 0.782), (0.010, 0.026, 0.016), HAZARD, 0.20)
        # Secondary horizontal dark-iron retention band around mid-thigh
        s.form([(0.692, 0.096, 0.099), (0.716, 0.097, 0.100)], DARK_ARMOR, 26, x=x)

        # LEFT OUTER THIGH (+X, k == 1, viewer's right in SourceCrops/27.jpg!):
        # Chunky armored salvage breaker-bar & hydraulic-wedge holster box!
        if k == 1:
            hx, hy, hz = x + 0.104, -0.048, 0.722
            s.block((hx, hy, hz), (0.024, 0.038, 0.086), DARK_ARMOR, 0.24)
            s.block((hx + 0.016, hy - 0.002, hz + 0.010), (0.010, 0.028, 0.058), ARMOR, 0.22)
            _bolt(s, (hx + 0.025, hy - 0.002, hz + 0.046), 0.0055, BRONZE)
            _bolt(s, (hx + 0.025, hy - 0.002, hz - 0.028), 0.0055, BRONZE)
            s.form([(0.706, 0.102, 0.102), (0.728, 0.102, 0.102)], LEATHER, 26, x=x)

        # =====================================================================
        # SHIN & HEAVY OVERLAPPING INDUSTRIAL GREAVE (Shin0 / Shin1, pivot (±0.095, 0, 0.485))
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Heavy articulated mechanical knee drum & circular YZ-plane bolted pivot hubs (EXACT 27.jpg!)
        s.orb((x, 0.0, 0.480), (0.072, 0.078, 0.070), UNDERSUIT, 24, 14)
        for hs in (-1, 1):
            s.bar((x + hs * 0.068, -0.004, 0.480), (x + hs * 0.084, -0.004, 0.480), 0.026, DARK_ARMOR, n=18)
            s.bar((x + hs * 0.083, -0.004, 0.480), (x + hs * 0.089, -0.004, 0.480), 0.015, STEEL, n=16)
            _yz_hoop(s, (x + hs * 0.085, -0.004, 0.480), 0.021, 0.0032, BRONZE, 18)

        # Heavy ribbed calf undersuit core
        s.form([
            (0.070, 0.058, 0.066),
            (0.155, 0.066, 0.074),
            (0.265, 0.076, 0.084, 0.010),
            (0.380, 0.078, 0.086, 0.006),
            (0.455, 0.070, 0.078),
        ], UNDERSUIT, 28, x=x)

        # Broad Thick Faceted Hexagonal Industrial Kneecap Guard (EXACT match to SourceCrops/27.jpg!)
        kp_outline = [
            (0.0, 1.00), (0.86, 0.56), (0.84, -0.48),
            (0.0, -1.00), (-0.84, -0.48), (-0.86, 0.56),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.072), (1.06, -0.098), (0.82, -0.118), (0.42, -0.124)):
            kp_rows.append([
                (x + 0.060 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.480 + 0.066 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, ARMOR, False, True)
        s.line([kp_rows[1][j] for j in range(6)] + [kp_rows[1][0]], 0.0042, DARK_ARMOR, n=6)

        # Massive Broad Overlapping Industrial Shin Greave Flaring Down to Mag-Boot (EXACT 27.jpg!)
        greave_rows = []
        for t in np.linspace(0.0, 1.0, 18):
            z = 0.088 + 0.326 * t
            # Bold industrial armor flare at ankle & upper shin bulkhead with athletic mid-shin taper!
            ankle_flare = 0.015 * ((1.0 - t) ** 1.7)
            knee_flare = 0.012 * (t ** 1.6)
            rx = 0.074 + 0.014 * sin(pi * (0.20 + 0.65 * t)) + ankle_flare + knee_flare
            ry = 0.080 + 0.018 * sin(pi * (0.18 + 0.68 * t)) + ankle_flare * 1.2 + knee_flare
            row = []
            for u in np.linspace(0.0, 1.0, 24):
                ang = -pi * 1.28 + u * (pi * 1.56)
                ridge = 0.014 * max(0.0, -sin(ang)) ** 2.2
                row.append((x + rx * cos(ang), (ry + ridge) * sin(ang) + 0.004 * sin(pi * t), z))
            greave_rows.append(row)
        s.rings(greave_rows, ARMOR, False, False)
        s.line(greave_rows[0], 0.0048, DARK_ARMOR, n=6)
        s.line(greave_rows[-1], 0.0044, DARK_ARMOR, n=6)
        # Beveled dark-iron front vertical shin reinforcement bar + side bolts
        s.block((x, -0.098, 0.258), (0.026, 0.014, 0.118), DARK_ARMOR, 0.26)
        for zb in (0.165, 0.345):
            _bolt(s, (x + side * 0.058, -0.074, zb), 0.0058, STEEL)
        # Heavy rear calf hydraulic actuator housing & bare steel piston rod!
        _bevel_plate_cyl(s, x, 0.012, 0.138, 0.388, 0.072, 0.084, 0.62, 2.52, 0.010, DARK_ARMOR, nu=14, nv=7, y_scale=1.08, smooth=False)
        s.bar((x, 0.094, 0.145), (x, 0.098, 0.365), 0.011, STEEL, 0.011, n=12)
        s.bar((x, 0.095, 0.230), (x, 0.097, 0.345), 0.017, DARK_ARMOR, 0.017, n=12)

        # =====================================================================
        # HEAVY WIDE-TREAD ARMORED INDUSTRIAL MAG-BOOTS (Foot0 / Foot1, pivot (±0.095, 0, 0.078))
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Extra-wide heavy lugged industrial mag-boot rubber/steel base sole (EXACT 27.jpg!)
        s.form([
            (0.000, 0.088, 0.156, -0.060),
            (0.016, 0.093, 0.162, -0.062),
            (0.034, 0.090, 0.156, -0.060),
        ], UNDERSUIT, 28, x=x)
        # Sculpted perimeter rubber/steel mag-boot tread lugs along sides & front bumper!
        for j_lug in range(5):
            ly = -0.180 + 0.060 * j_lug
            for ls in (-1, 1):
                s.block((x + ls * 0.086, ly, 0.017), (0.015, 0.020, 0.017), DARK_ARMOR, 0.18)
        s.block((x, -0.214, 0.019), (0.068, 0.016, 0.019), DARK_ARMOR, 0.22)

        # Thick overlapping beveled armored boot upper & heavy sloped instep guard
        s.form([
            (0.030, 0.086, 0.150, -0.060),
            (0.060, 0.088, 0.142, -0.056),
            (0.088, 0.078, 0.116, -0.036),
            (0.118, 0.070, 0.088, -0.008),
        ], DARK_ARMOR, 28, x=x)
        # Chunky heavy beveled industrial armored toe-cap hood & steel bumper ridges (EXACT 27.jpg!)
        s.block((x, -0.152, 0.054), (0.074, 0.060, 0.030), ARMOR, 0.30)
        s.block((x, -0.096, 0.090), (0.062, 0.044, 0.026), ARMOR, 0.28)
        s.block((x, -0.178, 0.044), (0.054, 0.016, 0.015), DARK_ARMOR, 0.24)
        # Heavy ankle lock collar strap & circular YZ-plane bolted ankle lock hubs!
        for hs in (-1, 1):
            s.bar((x + hs * 0.068, 0.004, 0.090), (x + hs * 0.082, 0.004, 0.090), 0.023, DARK_ARMOR, n=16)
            s.bar((x + hs * 0.081, 0.004, 0.090), (x + hs * 0.088, 0.004, 0.090), 0.013, STEEL, n=14)
            _yz_hoop(s, (x + hs * 0.084, 0.004, 0.090), 0.018, 0.0032, BRONZE, 16)


def build_arms_and_breaker_gauntlets(s):
    """Massive broad domed/beveled overlapping industrial shoulder pauldrons with hydraulic actuators
    (`Upper0/1`), heavy reinforced hydraulic forearm bracers (`Fore0/1`, right outer forearm recessed
    cyan diagnostic display matching 27.jpg!), and steel door-prying gauntlets (`Palm0/1` + `Digits0/1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # UPPER ARM & MASSIVE DOMED OVERLAPPING INDUSTRIAL PAULDRONS (Upper0 / Upper1)
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Thick ribbed hydraulic undersuit upper-arm core
        s.form([
            (1.045, 0.058, 0.062),
            (1.135, 0.064, 0.068),
            (1.255, 0.074, 0.078),
            (1.368, 0.078, 0.082),
        ], UNDERSUIT, 28, x=x)

        # MASSIVE Broad Domed-Beveled Industrial Shoulder Pauldron Main Hood (EXACT silhouette of 27.jpg!)
        p_rows = []
        for v in np.linspace(0.0, 1.0, 14):
            # Broad commanding shoulder profile: z = 1.248 bottom skirt -> 1.460 domed top crown curving smoothly into clavicle!
            z = 1.248 + 0.212 * (v ** 0.80)
            r_out = 0.118 * sin(pi * (0.14 + 0.76 * v)) + 0.028 * (1.0 - v)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang = (-1.44 + u * 2.88)
                ca, sa = cos(ang), sin(ang)
                ridge = 0.012 * (sin(pi * u) ** 1.8) * sin(pi * v)
                px = x + side * (r_out + ridge) * ca - side * 0.046 * (v ** 1.38)
                py = (r_out * 1.04 + ridge * 0.5) * sa
                row.append((px, py, z))
            p_rows.append(row if side > 0 else row[::-1])
        s.rings(p_rows, ARMOR, False, False)
        s.line(p_rows[0], 0.0052, DARK_ARMOR, n=6)
        s.line(p_rows[-1], 0.0046, DARK_ARMOR, n=6)

        # Curved Stepped Overlapping Outer Pauldron Cheek Plate hugging exact hood contour (ZERO sticking-out corner!)
        cap_rows = []
        for v in np.linspace(0.0, 1.0, 9):
            # Covers mid-to-upper outer deltoid seamlessly: v=0 -> z=1.284, v=1 -> z=1.428
            pv = 0.18 + 0.66 * v
            z = 1.248 + 0.212 * (pv ** 0.80)
            r_out = 0.118 * sin(pi * (0.14 + 0.76 * pv)) + 0.028 * (1.0 - pv)
            bevel_v = 0.011 * (sin(pi * v) ** 0.35)
            row = []
            for u in np.linspace(0.0, 1.0, 15):
                ang = (-0.98 + u * 1.96)
                ca, sa = cos(ang), sin(ang)
                bevel_u = sin(pi * u) ** 0.32
                r_c = r_out + 0.010 * (sin(pi * (0.2 + 0.6 * u)) ** 1.6) * sin(pi * pv) + bevel_v * bevel_u
                px = x + side * r_c * ca - side * 0.046 * (pv ** 1.38)
                py = r_c * 1.02 * sa
                row.append((px, py, z))
            cap_rows.append(row if side > 0 else row[::-1])
        s.rings(cap_rows, ARMOR, False, False)
        s.line(cap_rows[0], 0.0042, DARK_ARMOR, n=6)
        s.line(cap_rows[-1], 0.0036, DARK_ARMOR, n=6)
        # Flush weathered industrial hazard stencil accent strip along lower-outer pauldron skirt!
        s.rings(p_rows[1:3], HAZARD, False, False)
        # Recessed bolts on pauldron front/outer cheek & circular YZ-plane shoulder pivot hub
        _bolt(s, (x + side * 0.068, -0.094, 1.348), 0.0068, STEEL)
        _bolt(s, (x + side * 0.094, -0.064, 1.298), 0.0064, BRONZE)
        s.bar((x + side * 0.096, 0.004, 1.348), (x + side * 0.118, 0.004, 1.348), 0.022, DARK_ARMOR, n=16)
        _yz_hoop(s, (x + side * 0.119, 0.004, 1.348), 0.016, 0.0030, STEEL, 16)

        # Visible Heavy Hydraulic Shoulder Actuator Cylinder & Broad Bicep Armor Sleeve!
        s.bar((x + side * 0.068, 0.046, 1.135), (x + side * 0.078, 0.048, 1.275), 0.015, DARK_ARMOR, 0.014, n=12)
        s.bar((x + side * 0.066, 0.046, 1.075), (x + side * 0.070, 0.047, 1.165), 0.009, STEEL, 0.009, n=10)
        bicep_lame = _bevel_plate_cyl(
            s, x, 0.0, 1.124, 1.262, 0.066, 0.078,
            (-1.14 if side > 0 else (pi + 1.14)),
            ( 1.14 if side > 0 else (pi - 1.14)),
            0.009, ARMOR, nu=16, nv=8, y_scale=1.05, ridge_amp=0.006, side=side, smooth=False,
        )
        s.line(bicep_lame[0], 0.0036, DARK_ARMOR, n=6)
        s.line(bicep_lame[-1], 0.0036, DARK_ARMOR, n=6)

        # =====================================================================
        # HEAVY REINFORCED HYDRAULIC FOREARMS (Fore0 / Fore1, pivot (±0.232, 0, 1.060))
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Heavy mechanical elbow joint drum with circular YZ-plane bronze pivot ring (EXACT 27.jpg!)
        s.orb((x, 0.0, 1.058), (0.062, 0.066, 0.064), UNDERSUIT, 22, 12)
        s.bar((x + side * 0.056, 0.004, 1.058), (x + side * 0.074, 0.004, 1.058), 0.024, DARK_ARMOR, n=18)
        s.bar((x + side * 0.073, 0.004, 1.058), (x + side * 0.080, 0.004, 1.058), 0.014, STEEL, n=16)
        _yz_hoop(s, (x + side * 0.076, 0.004, 1.058), 0.020, 0.0032, BRONZE, 18)

        # Heavy ribbed hydraulic forearm core
        s.form([
            (0.790, 0.044, 0.048),
            (0.848, 0.054, 0.058),
            (0.958, 0.064, 0.068),
            (1.036, 0.066, 0.070),
        ], UNDERSUIT, 26, x=x)

        # Chunky Beveled Overlapping Industrial Forearm Gauntlet Bracer Shell (EXACT 27.jpg!)
        vam_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.806 + 0.222 * t
            r_v = 0.058 + 0.022 * (t ** 0.75) + 0.005 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang_off = (u - 0.5) * 4.05
                ang = (0.0 if side > 0 else pi) + ang_off * side
                ridge = 0.010 * (sin(pi * u) ** 2.2) * sin(pi * t)
                row.append((x + (r_v + ridge) * cos(ang), 1.06 * (r_v + ridge) * sin(ang), z))
            vam_rows.append(row if side > 0 else row[::-1])
        s.rings(vam_rows, ARMOR, False, False)
        s.line(vam_rows[0], 0.0046, DARK_ARMOR, n=6)
        s.line(vam_rows[-1], 0.0046, DARK_ARMOR, n=6)
        # Raised outer hydraulic steel door-prying ridge & dual rear forearm hydraulic rods!
        s.block((x + side * 0.072, 0.008, 0.922), (0.014, 0.024, 0.092), DARK_ARMOR, 0.24)
        s.bar((x + side * 0.044, 0.064, 0.832), (x + side * 0.048, 0.068, 1.022), 0.009, STEEL, 0.009, n=10)
        s.bar((x + side * 0.046, 0.066, 0.892), (x + side * 0.048, 0.068, 0.985), 0.014, DARK_ARMOR, 0.014, n=10)
        # Heavy wrist cuff bumper collar
        s.hoop((x, 0.0, 0.812), 0.056, 0.0052, DARK_ARMOR, False, 24)

        # RIGHT OUTER FOREARM (k == 0, -X, viewer's left in SourceCrops/27.jpg!):
        # Recessed armored cyan diagnostic readout display!
        if k == 0:
            s.block((x - 0.074, -0.026, 0.896), (0.012, 0.022, 0.046), DARK_ARMOR, 0.24)
            s.block((x - 0.082, -0.028, 0.896), (0.005, 0.014, 0.036), VISOR_DARK, 0.18)
            s.block((x - 0.086, -0.028, 0.896), (0.003, 0.008, 0.026), SIGNAL, 0.15)
        else:
            # Left outer forearm reinforced bronze hydraulic pressure cap
            s.block((x + 0.074, -0.022, 0.910), (0.012, 0.020, 0.036), DARK_ARMOR, 0.24)
            _bolt(s, (x + 0.084, -0.022, 0.910), 0.0070, BRONZE)

        # =====================================================================
        # HEAVY STEEL DOOR-PRYING GAUNTLETS (Palm0/1 + Digits0/1)
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Heavy armored hydraulic palm core
        s.form([
            (0.710, 0.046, 0.024),
            (0.730, 0.054, 0.028),
            (0.758, 0.052, 0.030, -0.003),
            (0.786, 0.044, 0.032, -0.003),
            (0.808, 0.038, 0.030),
        ], UNDERSUIT, 26, x=x)
        # Thick armored steel back-of-hand bash plate & machined steel door-prying knuckle bar!
        s.block((x + side * 0.008, 0.020, 0.756), (0.040, 0.013, 0.034), ARMOR, 0.26)
        s.block((x + side * 0.008, 0.026, 0.728), (0.044, 0.010, 0.012), STEEL, 0.22)

        # Heavy articulated armored hydraulic thumb
        s.orb((x - side * 0.028, -0.012, 0.760), (0.021, 0.020, 0.030), DARK_ARMOR, 14, 10, -0.26 * side)
        s.line([
            (x - side * 0.030, -0.010, 0.768),
            (x - side * 0.056, -0.024, 0.742),
            (x - side * 0.066, -0.038, 0.714),
            (x - side * 0.056, -0.052, 0.694),
        ], 0.0165, DARK_ARMOR, 0.0110, 12)
        s.orb((x - side * 0.056, -0.024, 0.742), (0.0135, 0.0135, 0.0135), ARMOR, 10, 6)
        s.orb((x - side * 0.056, -0.052, 0.694), (0.0105, 0.0105, 0.0105), STEEL, 10, 6)

        # Heavy armored steel knuckle caps
        for j in range(4):
            dx = side * (j - 1.5) * 0.0250
            s.orb((x + dx, 0.018, 0.724), (0.0125, 0.0125, 0.013), ARMOR if j in (1, 2) else STEEL, 10, 6)

        # Four chunky articulated steel door-prying gauntlet fingers (Digits0 / Digits1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0250
            short = ((j - 1.2) ** 2) * 0.0052
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.010, 0.682 + short),
                (x + dx * 1.08, -0.030, 0.650 + short),
                (x + dx * 1.02, -0.052, 0.642 + short),
            ]
            s.line(f_path, 0.0136, DARK_ARMOR, 0.0098, 12)
            for j_idx, joint in enumerate(f_path[1:3]):
                s.orb(joint, (0.0122, 0.0126, 0.0126), ARMOR if j_idx == 0 else STEEL, 10, 6)


def build_heavy_salvage_helmet(s):
    """Rugged welded industrial salvage visor helmet (`Head`, pivot (0, 0, 1.483)) matching SourceCrops/27.jpg:
    - Thick rounded-faceted olive-titanium dome with stepped central bronze-capped dorsal crest
    - Heavy overhanging armored brow & cheek armor framing a deeply recessed dark optical trough
    - `Gaze` group (pivot (0, -0.14, 1.665)) housing twin luminous ice-cyan optical lenses + recessed
      horizontal optical sensor slit bar (clean depth, zero clipping during gaze shifts!)
    - Heavy armored chin-guard bumper with vertical breather grille slots & angled cheek vents
    - Multi-stepped circular YZ-plane armored ear pods with bronze/steel bolt rings & side beacons
    - Right-side (`-X`) thin steel whip comm antenna & left-brow (`+X`) rectangular sensor lamp pod!
    """
    s.group("Head", HEAD_PIVOT)
    z = 1.658  # Optical center height

    # =========================================================================
    # 1. HEAVY WELDED INDUSTRIAL SALVAGE HELMET DOME (64-segment continuous shell)
    # =========================================================================
    dome_prof = [
        # (dz,     rx,    ry,    y_off)
        (-0.130, 0.074, 0.086, -0.004),  # Neck base seal
        (-0.100, 0.094, 0.108, -0.008),  # Jaw/nape base
        (-0.060, 0.108, 0.124, -0.006),  # Cheek armor level
        (-0.014, 0.118, 0.134, -0.004),  # Optical temple level
        ( 0.036, 0.120, 0.136, -0.004),  # Armored brow crown
        ( 0.080, 0.114, 0.130, -0.002),  # Forehead dome
        ( 0.118, 0.094, 0.110,  0.000),  # Upper cranium
        ( 0.146, 0.058, 0.070,  0.002),  # Crown cap
        ( 0.162, 0.014, 0.018,  0.002),  # Apex
    ]
    dzs, rxs, rys, yos = zip(*dome_prof)

    def _dome_pt(dz, ang_from_front, r_extra=0.0):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        ca = sin(ang_from_front)
        sa = -cos(ang_from_front)
        front = max(0.0, -sa)
        jaw_taper = 1.0 - 0.14 * max(0.0, -dz / 0.130) * (front ** 1.1)
        return ((rx * jaw_taper + r_extra) * ca, yo + (ry + r_extra) * sa, z + dz)

    dome_rows = []
    for dz in np.linspace(-0.130, 0.162, 42):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            jaw_taper = 1.0 - 0.14 * max(0.0, -dz / 0.130) * (front ** 1.1)
            # Deeply recessed horizontal optical visor cavity inside front dome!
            visor_well = (
                0.028
                * exp(-(((dz - 0.002) / 0.028) ** 2))
                * exp(-((ca / 0.56) ** 2))
                * (front ** 2.0)
            )
            px = rx * jaw_taper * ca
            py = yo + (ry - visor_well) * sa
            row.append((px, py, z + dz))
        dome_rows.append(row)
    s.rings(dome_rows, HELM_ALLOY, True, True)

    # =========================================================================
    # 2. STEPPED CENTRAL DORSAL HELMET CREST & BRONZE FOREHEAD BUMPER (EXACT 27.jpg!)
    # =========================================================================
    crest_rows = []
    for t in np.linspace(0.0, 1.0, 22):
        # Sweeps from forehead brow (ang_elev ~ 0.35) over top crown to rear nape!
        theta = 0.24 + t * 2.48  # 0=front horizontal, pi/2=top, pi=back horizontal
        cy = -0.134 * cos(theta)
        cz = z + 0.036 + 0.128 * sin(theta)
        hw = 0.034 - 0.006 * abs(t - 0.35)
        crest_rows.append([
            (-hw, cy - 0.004 * cos(theta), cz + 0.004 * sin(theta)),
            (-hw * 0.78, cy - 0.015 * cos(theta), cz + 0.015 * sin(theta)),
            ( hw * 0.78, cy - 0.015 * cos(theta), cz + 0.015 * sin(theta)),
            ( hw, cy - 0.004 * cos(theta), cz + 0.004 * sin(theta)),
        ])
    s.rings(crest_rows, ARMOR, False, False)
    s.line([r[0] for r in crest_rows], 0.0028, DARK_ARMOR, n=5)
    s.line([r[-1] for r in crest_rows], 0.0028, DARK_ARMOR, n=5)
    # Warm weathered bronze forehead bumper plate set into the front of the dorsal crest (EXACT 27.jpg!)
    s.block((0.0, -0.116, z + 0.098), (0.024, 0.016, 0.022), BRONZE, 0.26)

    # =========================================================================
    # 3. HEAVY WELDED BROW OVERHANG, ANGULAR CHEEK ARMOR & CHIN-GUARD BUMPER
    # =========================================================================
    # A. Seamless Overhanging Armored Brow Hood above straight industrial visor slot (ZERO mid-forehead seam!)
    brow_rows = []
    for v in np.linspace(0.0, 1.0, 14):
        row = []
        for u in np.linspace(-1.0, 1.0, 41):
            ang = u * 1.12
            # Tough straight industrial brow line with subtle stern center dip (EXACT 27.jpg!)
            dz_lo = 0.022 - 0.005 * exp(-((u / 0.22) ** 2)) + 0.004 * (u * u)
            dz_hi = 0.114 - 0.022 * (u * u)
            dz = dz_lo + (dz_hi - dz_lo) * v
            # Feathers flush into dome at top (v=1 -> 0.0005), juts crisply at brow overhang (v=0 -> 0.014)!
            feather = (1.0 - v) ** 1.65
            overhang = 0.0006 + 0.0138 * feather * (cos(ang) ** 1.2)
            row.append(_dome_pt(dz, ang, r_extra=overhang))
        brow_rows.append(row)
    s.rings(brow_rows, HELM_ALLOY, True, False)
    s.line(brow_rows[0], 0.0036, DARK_ARMOR, n=6)

    # B. Tough Angular Welded Cheek Plates & Lower Faceplate framing a crisp horizontal visor slit!
    mask_rows = []
    for v in np.linspace(0.0, 1.0, 18):
        row = []
        for u in np.linspace(-1.0, 1.0, 45):
            au = abs(u)
            ang = u * 1.10
            # Crisp straighter horizontal industrial visor slot (NO exaggerated owl swoop!) + subtle center nose-guard
            slot_dip = 0.010 * exp(-(((au - 0.34) / 0.32) ** 2))
            nose_guard = 0.008 * exp(-((au / 0.13) ** 2))
            dz_top = -0.010 + nose_guard - slot_dip + 0.010 * (au ** 2.2)
            dz_bot = -0.122 + 0.032 * (au ** 1.50)
            dz = dz_bot + (dz_top - dz_bot) * v

            edge_fade = 1.0 - 0.65 * (au ** 2.8)
            prow = 0.013 * exp(-((au / 0.40) ** 2)) * (0.45 + 0.55 * sin(pi * (0.18 + 0.68 * v)))
            cheek_bulge = 0.007 * exp(-(((au - 0.62) / 0.24) ** 2)) * (0.4 + 0.6 * v)
            r_ext = (0.0040 + prow + cheek_bulge) * edge_fade
            row.append(_dome_pt(dz, ang, r_extra=r_ext))
        mask_rows.append(row)
    s.rings(mask_rows, HELM_ALLOY, True, False)
    s.line(mask_rows[0], 0.0040, DARK_ARMOR, n=6)
    s.line(mask_rows[-1], 0.0032, DARK_ARMOR, n=6)

    # C. Heavy Armored Chin-Guard Bumper with Vertical Breather Grille & Side Cheek Vents (EXACT 27.jpg!)
    s.block((0.0, -0.126, z - 0.088), (0.040, 0.020, 0.036), ARMOR, 0.28)
    s.block((0.0, -0.138, z - 0.106), (0.034, 0.012, 0.016), DARK_ARMOR, 0.26)
    for j_slot in range(-2, 3):
        s.block((j_slot * 0.0095, -0.145, z - 0.084), (0.0028, 0.005, 0.018), UNDERSUIT, 0.14)
    # Angled dark cheek vent slots & chin-guard rivets
    for side in (-1, 1):
        for j_v in range(3):
            dz_v = -0.068 - 0.012 * j_v
            v_pts = [_dome_pt(dz_v - 0.005 * t, side * (0.44 + 0.24 * t), r_extra=0.0058) for t in np.linspace(0.0, 1.0, 6)]
            s.line(v_pts, 0.0026, UNDERSUIT, n=5)
        _bolt(s, _dome_pt(-0.082, side * 0.34, r_extra=0.012), 0.0048, STEEL)

    # =========================================================================
    # 4. DEEPLY RECESSED DARK OPTICAL VISOR TROUGH (Head) + LUMINOUS OPTICS (Gaze)
    # =========================================================================
    visor_rows = []
    for v in np.linspace(-1.0, 1.0, 10):
        row = []
        for u in np.linspace(-1.0, 1.0, 35):
            ang = u * 0.88
            r_v = 0.114
            pz = z + 0.002 + 0.022 * v + 0.003 * (u * u)
            row.append((r_v * sin(ang), -0.004 - r_v * cos(ang), pz))
        visor_rows.append(row)
    s.rings(visor_rows, VISOR_DARK, True, False)

    # Multi-stepped circular YZ-plane armored ear pods, side warning beacons, antenna & left-brow lamp pod!
    for side in (-1, 1):
        s.bar((side * 0.104, 0.004, z + 0.004), (side * 0.128, 0.004, z + 0.004), 0.036, DARK_ARMOR, 0.034, n=26)
        s.bar((side * 0.126, 0.004, z + 0.004), (side * 0.135, 0.004, z + 0.004), 0.026, ARMOR, 0.024, n=24)
        _yz_hoop(s, (side * 0.131, 0.004, z + 0.004), 0.028, 0.0034, BRONZE, 24)
        # Side industrial amber-bronze warning beacon hub cap on outer ear pod
        s.bar((side * 0.134, 0.004, z + 0.004), (side * 0.140, 0.004, z + 0.004), 0.012, BRONZE, 0.010, n=16)

    # Character's RIGHT side (-X, viewer's left in SourceCrops/27.jpg!): Short machined steel whip comm antenna!
    s.bar((-0.118, 0.024, z + 0.024), (-0.128, 0.026, z + 0.072), 0.0085, DARK_ARMOR, 0.0065, n=12)
    s.bar((-0.128, 0.026, z + 0.070), (-0.136, 0.032, z + 0.188), 0.0042, STEEL, 0.0024, n=10)
    s.orb((-0.136, 0.032, z + 0.190), (0.0050, 0.0050, 0.0050), BRONZE, 10, 6)

    # Character's LEFT brow (+X, viewer's right in SourceCrops/27.jpg!): Armored rectangular helmet lamp/camera pod!
    s.bar((0.086, -0.024, z + 0.098), (0.116, -0.028, z + 0.128), 0.009, DARK_ARMOR, 0.008, n=10)
    s.block((0.118, -0.032, z + 0.136), (0.026, 0.022, 0.018), DARK_ARMOR, 0.24)
    s.block((0.118, -0.052, z + 0.136), (0.018, 0.005, 0.012), VISOR_DARK, 0.18)
    s.block((0.118, -0.056, z + 0.136), (0.012, 0.003, 0.008), SIGNAL, 0.15)

    # Rear-only armored nape guard plate tucked strictly behind helmet back (ZERO protrusion in front view!)
    nape_rows = []
    for v in np.linspace(0.0, 1.0, 8):
        zs_r = (z - 0.120) + 0.054 * v
        rs_r = 0.114 - 0.008 * v
        row = [(rs_r * cos(a), 0.012 + (rs_r * 1.04) * sin(a), zs_r - 0.006 * max(0.0, sin(a)))
               for a in np.linspace(0.45, pi - 0.45, 22)]
        nape_rows.append(row)
    s.rings(nape_rows, DARK_ARMOR, True, False)
    s.line(nape_rows[0], 0.0030, DARK_ARMOR, n=6)

    # =========================================================================
    # 5. `Gaze` GROUP (pivot (0, -0.14, 1.665)): RECESSED HORIZONTAL OPTICAL SLIT & DUAL CYAN LENSES!
    # =========================================================================
    s.group("Gaze", GAZE_PIVOT)
    # Recessed dark-framed horizontal optical visor bar + crisp luminous ice-cyan dual armored eye lenses!
    slit_pts = [
        (0.1155 * sin(u * 0.50), -0.004 - 0.1155 * cos(u * 0.50), z + 0.004)
        for u in np.linspace(-1.0, 1.0, 21)
    ]
    s.line(slit_pts, 0.0014, SIGNAL, n=6)

    for side in (-1, 1):
        eye_rows = []
        for v in np.linspace(-1.0, 1.0, 9):
            row = []
            for u in np.linspace(-1.0, 1.0, 17):
                env = max(0.0, 1.0 - (u * u)) ** 0.46
                ang_e = side * (0.36 + 0.16 * u)
                pz = z + 0.004 + 0.002 * u + 0.0105 * v * env
                r_e = 0.1180 + 0.0022 * env * (1.0 - v * v)
                row.append((r_e * sin(ang_e), -0.004 - r_e * cos(ang_e), pz))
            eye_rows.append(row if side > 0 else row[::-1])
        s.rings(eye_rows, SIGNAL, True, False)

    s.group("Head", HEAD_PIVOT)
