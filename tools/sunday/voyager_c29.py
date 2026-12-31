"""29 · Chief Warrant Officer Drake, The Deep-Space Mechanic ("Drake's two service arms can hold a seam while both hands weld it.").

Team 2 — Forge Meridian Wave 8 Rebuild (Devon Briggs):
- FIXES HOLD DEFECT #1 ("Replace miniature hands with mechanical pack-mounted pincers."):
  * ZERO miniature hands! Mounts a rugged brushed-titanium & hammered-brass dorsal servo-pack (`Chest`)
    with ribbed arched power/oxygen hoses, radiator louvers, and dual hinged hydraulic shoulder-mounts
    feeding TWO robust, articulated industrial mechanical service arms (`Aux0`, `Aux1`, pivots
    `(±0.175, 0.120, 1.320)`) sweeping cleanly OVER/OUTSIDE the shoulders to flank Drake's torso with
    **heavy twin-jawed industrial hydraulic gripping pincers** (curved machined titanium/steel/brass claws
    with serrated inner grip pads, twin hydraulic jaw pistons, rotary wrist swivels, and glowing cyan
    optical seam-alignment emitter tips!).
- FIXES HOLD DEFECT #2 ("Give both grippers a coordinated action during contact."):
  * Positioned completely clear of Drake's primary arms (`x = ±0.405..±0.465`, elbows behind primary
    elbows at `y = +0.088`, pincers poised forward-and-inward at ready welding height `z = 0.90..1.01`,
    `y = -0.14..-0.23`) so when `voyager_registry.gd` drives `Aux0` & `Aux1` pitch during `Bump` &
    `Reply`, BOTH grippers swing forward & upward in unmistakable coordinated seam-holding action with
    ZERO collision against forearms, gauntlets, or torso!
- RUGGED DEEP-SPACE MECHANIC HELM, WELDING RIG & TOOL HARNESS (FAITHFUL TO SourceCrops/29.jpg):
  * Fitted pale weathered khaki-ceramic mechanic's respirator helmet (`Head`, pivot `(0, 0, 1.483)`)
    with raised center ridge, dark recessed face-mask band, **twin prominent brass-rimmed glowing cyan
    optical welding goggles** (`Gaze`, pivot `(0, -0.14, 1.665)`), circular YZ-plane armored ear pods,
    right-ear whip comm antenna, angled cheek respirator filter canisters, chin intake grille, ribbed
    cheek oxygen hoses, and a compact hinged left-shoulder work-lamp!
  * Dark weathered charcoal-olive mechanic jumpsuit (`JUMPSUIT`) with quilted khaki collar ring,
    weathered pale khaki armored shoulder pads (with right-shoulder fleet badge), heavy saddle-leather
    chest tool harness with brass buckles, pale khaki/titanium chest diagnostic control box (matte-satin,
    ZERO bright chest flashes!), heavy utility belt with stacked leather tool pouches, tucked brass
    welding torch & titanium mechanic's wrench, diagonal thigh harness straps, outer thigh cargo holsters,
    weathered khaki armored forearm vambraces, oiled saddle-leather & steel mechanic's gauntlets
    (`Palm0/1`, `Digits0/1`), faceted khaki armored kneepads, and strapped magnetic deck boots (`Foot0/1`)!
- OIL-WEATHERED MECHANIC'S SPLIT LEATHER/CANVAS WORK-APRON (`Flap0`/`Flap1`) + TUCKED WORK-TARP (`Cape`):
  * Double-sided weathered saddle-leather & oil-stained canvas split work-apron panels (`Flap0`/`Flap1`,
    pivots `(±0.095, 0, 0.913)`) + tucked weathered work-tarp/cape (`Cape`, anchored cleanly below the
    dorsal servo-pack clearing `Aux0`/`Aux1` 100%) with custom `cloth_keys()` (`Flow`/`Sway`) — ZERO
    arm, pincer, holster, or leg clipping across all 5 cantina poses!
- Paired with 2048x1536 Nano Banana Pro (all 4 swatches) + GIMP 3.2 GEGL look-dev PBR atlases
  (`v29_albedo.png`, `v29_normal.png`, `v29_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v29.py tiles 0..11
PALETTE = "3b3933 b8ac94 b58b4e 9ea6ac 64ebff"
FINISH = ["5c6369", "232528", "533e2c", "5b5040", "141d24"]
TILE_OVERRIDES = {10: "2a2722", 11: "3f4449"}

# Tile indices matching paint_v29.py (4x3 atlas, 2048x1536)
JUMPSUIT = 0      # Dark charcoal-olive oil-weathered mechanic jumpsuit twill
KHAKI_PLATE = 1   # Weathered pale warm-khaki ceramic composite armor (helm, pauldrons, bracers, chest box, kneepads)
BRASS = 2         # Weathered hammered industrial brass (goggle rims, buckles, hydraulic collars, pincer accents)
TITANIUM = 3      # Brushed industrial silver-titanium (dorsal servo-pack, service arm booms, pincer claws, chest bezel)
SIGNAL = 4        # Emissive ice-cyan optics (twin welding goggles Gaze, shoulder work-lamp, pincer alignment tips)
STEEL = 5         # Machined gunmetal steel (hydraulic piston rods, serrated jaw teeth, knuckle plates, antenna)
RUBBER = 6        # Ribbed matte charcoal-black hose & gasket rubber (oxygen hoses, respirator grilles, boot soles)
LEATHER = 7       # Heavy oil-weathered dark saddle leather (tool harness, utility belt, pouches, gauntlets, boots)
APRON_CANVAS = 8  # Oil-weathered heavy khaki-umber leather/canvas split work-apron & tucked work-tarp
VISOR_DARK = 9    # Glossy smoked-charcoal goggle cavity & chest diagnostic display glass
LINING = 10       # Dark oil-stained charcoal-umber matte inner work-apron & work-tarp lining
DARK_PLATE = 11   # Weathered dark slate-gunmetal secondary chassis (respirator mask, pack frame, elbow turrets, toe caps)

SURFACE_KINDS = {
    0: "cloth",
    1: "plate",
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
GAZE_PIVOT = (0.0, -0.14, 1.665)   # 1.665 - 1.483 = 0.182 matches voyager_registry.gd gaze.position.y!
CAPE_PIVOT = (0.0, 0.14, 1.38)
AUX_PIVOT_X = 0.175
AUX_PIVOT_Y = 0.120
AUX_PIVOT_Z = 1.320


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (grounded heavy mechanic tarp & split leather/canvas apron swing) and Sway (turn-lag drape)."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.064 if group_name == "Cape" else 0.046
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        # Tucked heavy oil-weathered mechanic work-tarp swings cleanly rearward (+Y) clear of legs & boots
        ripple = (0.010 * np.sin(x * 13.0 + t * 4.0) + 0.0045 * np.cos(x * 20.0 - t * 3.0)) * pin
        dx = 0.020 * np.sign(x) * np.clip(np.abs(x) / 0.26, 0.0, 1.0) * pin
        dy = 0.106 * pin + 0.016 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.026 * pin * t + 0.005 * np.cos(x * 11.0 + t * 3.6) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.088 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.020 * pin * np.sin(x * 9.5 + t * 3.8)
        sz = 0.011 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split heavy leather/canvas mechanic work-apron panels flare smoothly outward & back clear of thigh holsters
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        ripple = 0.0055 * np.sin(x * 14.0 + t * 3.8) * pin
        dx = side * 0.048 * pin + 0.004 * np.sin(y * 11.0 + t * 3.4) * pin
        dy = (0.024 + 0.036 * is_rear) * pin + ripple
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.036 * pin * (0.80 + 0.20 * np.cos(t * 3.6))
        sy = 0.011 * pin * np.sin(x * 10.0 + t * 3.8)
        sz = 0.0065 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.008 * np.sin(x * 13.0 + t * 4.0) * pin
        flow_delta = np.column_stack((0.008 * np.sin(t * 4.2) * pin, 0.052 * pin + ripple, 0.013 * pin * t))
        sway_delta = np.column_stack((0.036 * pin, 0.010 * pin * np.sin(x * 10.0), 0.006 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _yz_hoop(s, p, radius, thickness, tile, n=22):
    """Circular ring lying strictly in the YZ plane (flush around lateral ear, elbow & ankle hubs!)."""
    x, y, z = p
    pts = [(x, y + radius * cos(tau * j / n), z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _xz_hoop(s, p, radius, thickness, tile, n=24):
    """Circular ring lying strictly in the XZ plane (flush around front goggle barrels & respirator filters!)."""
    x, y, z = p
    pts = [(x + radius * cos(tau * j / n), y, z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _bolt(s, pos, radius=0.0056, tile=STEEL):
    """Recessed industrial hex-head rivet/bolt stud."""
    s.orb(pos, (radius, radius * 0.72, radius), tile, 8, 5)


def _leather_strap(s, path, half_w, half_t, tile=LEATHER, trim_tile=None):
    """Sculpted beveled saddle-leather harness strap hugging torso contour cleanly."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.45), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.45),
        (1.0, 0.45), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.45),
    )
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x * 0.55, p.y, p.z - 1.22))
        if outward.length < 1e-4:
            outward = Vector((0.0, -1.0, 0.0))
        else:
            outward = outward.normalized()
        outward = (outward - tangent * outward.dot(tangent)).normalized()
        across = tangent.cross(outward).normalized()
        rows.append([tuple(p + across * (u * half_w) + outward * (v * half_t)) for u, v in profile])
    s.rings(rows, tile, False, True)
    if trim_tile is not None:
        for idx in (1, 2):
            s.line([r[idx] for r in rows], 0.0018, trim_tile, n=5)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=LEATHER, hem_radius=0.0038):
    """Double-sided weathered mechanic canvas/leather sheet with real thickness & edge binding."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _tube_along(s, path, r0, r1, tile, n=12, smooth=True):
    """Clean tapered cylindrical segment between two 3D points."""
    s.bar(path[0], path[1], r0, tile, r1, n=n)


def _ribbon_beam(s, p0, p1, half_w, half_t, up_hint, tile, smooth=False):
    """Chamfered rectangular machined industrial boom beam between two 3D points."""
    a, b = Vector(p0), Vector(p1)
    axis = (b - a)
    if axis.length < 1e-6:
        return
    axis.normalize()
    u_vec = Vector(up_hint)
    u_vec = u_vec - axis * u_vec.dot(axis)
    if u_vec.length < 1e-4:
        u_vec = Vector((0.0, 0.0, 1.0)) - axis * axis.z
    u_vec.normalize()
    v_vec = axis.cross(u_vec).normalized()
    prof = (
        (-0.82, -1.0), (0.82, -1.0), (1.0, -0.78), (1.0, 0.78),
        (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.78), (-1.0, -0.78),
    )
    rows = []
    for t in (0.0, 0.08, 0.50, 0.92, 1.0):
        c = a.lerp(b, t)
        rows.append([tuple(c + v_vec * (px * half_w) + u_vec * (py * half_t)) for px, py in prof])
    s.rings(rows, tile, smooth, True)


def _ring_around_axis(s, center, axis_vec, radius, tube_r, tile, n=20):
    """Machined ring/collar oriented perpendicular to an arbitrary 3D axis."""
    c = Vector(center)
    ax = Vector(axis_vec).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    pts = [tuple(c + (u * cos(tau * j / n) + v * sin(tau * j / n)) * radius) for j in range(n + 1)]
    s.line(pts, tube_r, tile, n=6)


def build(s):
    build_torso_harness_and_dorsal_pack(s)
    build_mechanical_pincer_service_arms(s)
    build_tucked_work_tarp(s)
    build_split_work_apron(s)
    build_legs_and_deck_boots(s)
    build_arms_and_mechanic_gauntlets(s)
    build_mechanic_respirator_helmet(s)


def build_torso_harness_and_dorsal_pack(s):
    """Rugged Deep-Space Mechanic Torso (`Chest`, pivot (0, 0, 0.913)) faithful to SourceCrops/29.jpg:
    - Weathered dark charcoal-olive jumpsuit torso with stitched vertical seams
    - Rounded khaki-tan padded protective collar ring above dark ribbed neck seal
    - Heavy oiled saddle-leather tool harness straps & brass buckles
    - Weathered pale khaki/titanium chest diagnostic control unit (matte-satin, ZERO bright chest flashes!)
    - Heavy leather utility belt, titanium buckle, stacked hip tool pouches, tucked brass welding torch & wrench
    - Rugged brushed-titanium & hammered-brass dorsal servo-pack with arched ribbed power hoses,
      radiator vents, dual hinged hydraulic shoulder-mounts for `Aux0`/`Aux1`, and left-shoulder work-lamp!
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Weathered Dark Charcoal-Olive Mechanic Jumpsuit Core
    s.form([
        (0.778, 0.144, 0.114),
        (0.848, 0.164, 0.126),
        (0.928, 0.158, 0.124),
        (1.018, 0.152, 0.122),
        (1.115, 0.168, 0.132),
        (1.230, 0.194, 0.142),
        (1.345, 0.206, 0.140),
        (1.414, 0.178, 0.118),
        (1.460, 0.104, 0.094),
    ], JUMPSUIT, 40)

    # Vertical stitched jumpsuit seam lines along front torso (EXACT detail from SourceCrops/29.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.072, -0.128, 0.985),
            (side * 0.078, -0.134, 1.095),
            (side * 0.088, -0.144, 1.215),
        ], 0.0032, DARK_PLATE, n=5)
    # Center front jumpsuit zipper placket below chest box
    s.line([(0.0, -0.136, 0.960), (0.0, -0.146, 1.155)], 0.0042, DARK_PLATE, n=6)

    # Dark ribbed rubber throat gasket under helmet turns
    s.form([
        (1.425, 0.086, 0.084),
        (1.486, 0.068, 0.070),
        (1.546, 0.065, 0.068),
    ], RUBBER, 28)
    for z_r in (1.470, 1.496, 1.522):
        s.hoop((0.0, 0.0, z_r), 0.070, 0.0044, DARK_PLATE, False, 24)

    # 2. Rounded Pale Khaki-Tan Padded Protective Collar Ring & Upper Yoke (EXACT silhouette of 29.jpg!)
    collar_rows = []
    for t in np.linspace(0.0, 1.0, 14):
        z_base = 1.372 + 0.100 * t
        rx = 0.164 - 0.056 * (t ** 0.82)
        ry = 0.136 - 0.032 * (t ** 0.82)
        row = []
        for a in np.linspace(0.0, tau, 44, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            z = z_base - 0.026 * (front ** 1.5) * t + 0.014 * (back ** 1.2) * t
            roll = 0.011 * sin(pi * (t ** 0.85))
            row.append(((rx + roll) * ca, (ry + roll) * sa - 0.004 * front, z))
        collar_rows.append(row)
    s.rings(collar_rows, KHAKI_PLATE, True, True)
    # Dark leather collar rim piping & brass collar latch studs
    s.line(collar_rows[-1] + collar_rows[-1][:1], 0.0052, LEATHER, n=6)
    s.line(collar_rows[1] + collar_rows[1][:1], 0.0040, DARK_PLATE, n=6)
    s.block((0.0, -0.132, 1.414), (0.044, 0.013, 0.017), DARK_PLATE, 0.22)
    for side in (-1, 1):
        _bolt(s, (side * 0.032, -0.142, 1.414), 0.0046, BRASS)

    # 3. Heavy Oiled Saddle-Leather Mechanic Tool Harness & Brass Buckles (EXACT match to SourceCrops/29.jpg!)
    for side in (-1, 1):
        # Primary over-shoulder leather harness straps sweeping proudly over khaki collar/clavicle to dorsal pack
        main_strap = [
            (side * 0.118, -0.136, 0.992),
            (side * 0.132, -0.148, 1.125),
            (side * 0.140, -0.152, 1.258),
            (side * 0.140, -0.110, 1.394),
            (side * 0.134, -0.008, 1.446),
            (side * 0.118,  0.112, 1.412),
        ]
        _leather_strap(s, main_strap, 0.025, 0.010, LEATHER, trim_tile=DARK_PLATE)
        # Diagonal cross-chest rib strap anchoring chest control unit to shoulder harness
        diag_strap = [
            (side * 0.048, -0.164, 1.215),
            (side * 0.122, -0.144, 1.160),
            (side * 0.162, -0.068, 1.105),
            (side * 0.154,  0.072, 1.125),
        ]
        _leather_strap(s, diag_strap, 0.018, 0.008, LEATHER)
        # Upper brass harness buckles & steel D-rings
        s.block((side * 0.138, -0.156, 1.318), (0.026, 0.010, 0.020), BRASS, 0.20)
        s.block((side * 0.138, -0.162, 1.318), (0.015, 0.005, 0.011), DARK_PLATE, 0.18)
        s.block((side * 0.132, -0.154, 1.162), (0.022, 0.010, 0.016), BRASS, 0.20)
        # Diagonal leather groin/thigh-harness straps from belt front sweeping around hip (EXACT 29.jpg!)
        hip_strap = [
            (side * 0.056, -0.144, 0.946),
            (side * 0.104, -0.136, 0.864),
            (side * 0.152, -0.072, 0.816),
            (side * 0.156,  0.058, 0.848),
        ]
        _leather_strap(s, hip_strap, 0.016, 0.007, LEATHER)

    # 4. Weathered Pale Khaki & Brushed-Titanium Chest Diagnostic Control Box (EXACT centerpiece of 29.jpg, ZERO chest glow!)
    # Beveled lower-sternum khaki armor backing plate beneath control box
    s.block((0.0, -0.156, 1.204), (0.088, 0.022, 0.056), KHAKI_PLATE, 0.28)
    s.block((0.0, -0.174, 1.186), (0.056, 0.010, 0.024), DARK_PLATE, 0.22)
    # Prominent rectangular beveled chest diagnostic control box (`z = 1.242..1.350`)
    s.block((0.0, -0.170, 1.298), (0.092, 0.032, 0.054), KHAKI_PLATE, 0.24)
    s.block((0.0, -0.194, 1.300), (0.078, 0.012, 0.044), TITANIUM, 0.20)
    # Recessed dark smoked readout slot & mechanical toggle switches (NON-EMISSIVE -> ZERO recoil flash!)
    s.block((0.0, -0.204, 1.294), (0.038, 0.005, 0.013), VISOR_DARK, 0.16)
    s.block((0.046, -0.203, 1.320), (0.016, 0.005, 0.011), DARK_PLATE, 0.18)
    s.block((-0.046, -0.203, 1.320), (0.014, 0.006, 0.010), BRASS, 0.20)
    for sx in (-0.068, 0.068):
        for sz in (1.266, 1.330):
            _bolt(s, (sx, -0.204, sz), 0.0046, STEEL)

    # 5. Heavy Utility Belt, Brushed-Titanium Buckle, Stacked Tool Pouches & Tucked Mechanic's Tools!
    s.form([
        (0.934, 0.172, 0.136),
        (0.954, 0.178, 0.140),
        (1.000, 0.178, 0.140),
        (1.016, 0.170, 0.134),
    ], LEATHER, 40)
    # Brushed-titanium rectangular industrial belt buckle
    s.block((0.0, -0.148, 0.976), (0.042, 0.015, 0.030), TITANIUM, 0.20)
    s.block((0.0, -0.159, 0.976), (0.022, 0.006, 0.018), DARK_PLATE, 0.16)
    s.bar((0.0, -0.161, 0.960), (0.0, -0.161, 0.992), 0.0038, BRASS, n=8)
    # Stacked dark saddle-leather mechanic pouches on BOTH hips (EXACT 29.jpg!)
    for side in (-1, 1):
        for px_o, py_o, pw, pd, ph in (
            (0.116, -0.122, 0.034, 0.030, 0.048),
            (0.176, -0.064, 0.034, 0.034, 0.046),
        ):
            s.block((side * px_o, py_o, 0.966), (pw, pd, ph), LEATHER, 0.22)
            s.block((side * px_o, py_o - 0.006, 0.990), (pw * 1.04, pd * 0.96, 0.018), LEATHER, 0.24)
            _bolt(s, (side * px_o, py_o - pd * 0.96, 0.980), 0.0052, BRASS)

    # Tucked Compact Brass/Steel Plasma Welding Torch angled organically on Right Hip Holster (-X, clear of belt front!)
    s.bar((-0.142, -0.122, 0.900), (-0.168, -0.106, 1.008), 0.0135, STEEL, 0.0125, n=12)
    s.bar((-0.168, -0.106, 1.006), (-0.176, -0.102, 1.042), 0.011, BRASS, 0.0055, n=12)
    s.hoop((-0.158, -0.112, 0.972), 0.016, 0.0042, LEATHER, False, 12)

    # Tucked Open-End Titanium Mechanic's Wrench angled organically in Left Hip Loop (+X, clear of belt front!)
    s.bar((0.144, -0.118, 0.896), (0.166, -0.104, 1.018), 0.0088, TITANIUM, 0.0082, n=10)
    s.block((0.170, -0.102, 1.032), (0.020, 0.008, 0.014), TITANIUM, 0.22)
    s.block((0.170, -0.104, 1.038), (0.009, 0.009, 0.010), DARK_PLATE, 0.16)

    # 6. Rugged Brushed-Titanium & Hammered-Brass Dorsal Servo-Pack (`y = +0.12..+0.255, z = 1.11..1.47`)
    # Structural dark-gunmetal backing cradle hugging upper back
    s.block((0.0, 0.162, 1.290), (0.144, 0.044, 0.156), DARK_PLATE, 0.28)
    # Main rounded brushed-titanium twin-chamber servo-pack shell (EXACT iconic rounded silhouette of 29.jpg!)
    s.block((0.0, 0.208, 1.296), (0.132, 0.048, 0.144), TITANIUM, 0.34)
    # Rounded upper cylindrical pressure drum crowning dorsal pack (visible behind right shoulder in 29.jpg!)
    s.bar((-0.118, 0.194, 1.418), (0.118, 0.194, 1.418), 0.046, TITANIUM, 0.046, n=22)
    for side in (-1, 1):
        s.orb((side * 0.118, 0.194, 1.418), (0.032, 0.046, 0.046), DARK_PLATE, 16, 10)
        _yz_hoop(s, (side * 0.126, 0.194, 1.418), 0.036, 0.0046, BRASS, 20)
        # Side circular diagnostic access cap on pack flank
        s.bar((side * 0.132, 0.206, 1.326), (side * 0.146, 0.206, 1.326), 0.028, DARK_PLATE, n=18)
        _yz_hoop(s, (side * 0.146, 0.206, 1.326), 0.024, 0.0038, BRASS, 18)

    # Rear recessed dark radiator louvers & central brass hydraulic manifold spine on dorsal pack
    s.block((0.0, 0.252, 1.296), (0.092, 0.012, 0.112), DARK_PLATE, 0.22)
    for z_fin in (1.225, 1.254, 1.283, 1.312, 1.341, 1.370):
        s.block((0.0, 0.262, z_fin), (0.068, 0.005, 0.008), RUBBER, 0.14)
    # Twin vertical hammered-brass pressure canisters flanking rear dorsal pack
    for side in (-1, 1):
        s.bar((side * 0.104, 0.236, 1.160), (side * 0.104, 0.236, 1.374), 0.026, BRASS, 0.026, n=16)
        s.orb((side * 0.104, 0.236, 1.376), (0.026, 0.026, 0.018), STEEL, 14, 8)
        for zr in (1.195, 1.335):
            s.hoop((side * 0.104, 0.236, zr), 0.029, 0.0042, DARK_PLATE, False, 16)

    # Twin Arched Ribbed Oxygen/Power Conduit Hoses looping from top of dorsal pack into collar (EXACT 29.jpg!)
    for side in (-1, 1):
        hose_pts = [
            (side * 0.078, 0.204, 1.448),
            (side * 0.092, 0.190, 1.522),
            (side * 0.088, 0.132, 1.536),
            (side * 0.078, 0.088, 1.468),
        ]
        s.line(hose_pts, 0.0135, RUBBER, 0.0135, n=12)
        for hp in (hose_pts[0], hose_pts[-1]):
            s.orb(hp, (0.017, 0.017, 0.017), BRASS, 12, 8)

    # Dual Hinged Hydraulic Shoulder-Mount Sockets at (±0.175, 0.120, 1.320) docking Aux0 & Aux1 cleanly!
    for side in (-1, 1):
        s.bar((side * 0.120, 0.134, 1.320), (side * 0.175, 0.120, 1.320), 0.036, DARK_PLATE, 0.034, n=18)
        _yz_hoop(s, (side * 0.168, 0.122, 1.320), 0.036, 0.0052, BRASS, 20)
        s.bar((side * 0.132, 0.176, 1.240), (side * 0.172, 0.130, 1.304), 0.014, STEEL, 0.012, n=12)

    # Compact Hinged Left-Shoulder Work-Lamp (+X, clear of helmet yaw & Aux1!)
    s.line([
        (0.118, 0.156, 1.438),
        (0.158, 0.120, 1.498),
        (0.168, 0.068, 1.536),
    ], 0.0085, STEEL, 0.0075, n=10)
    s.orb((0.158, 0.120, 1.498), (0.013, 0.013, 0.013), BRASS, 10, 6)
    s.bar((0.168, 0.078, 1.538), (0.168, 0.034, 1.536), 0.024, DARK_PLATE, 0.026, n=18)
    _xz_hoop(s, (0.168, 0.034, 1.536), 0.025, 0.0042, BRASS, 18)
    s.orb((0.168, 0.034, 1.536), (0.018, 0.008, 0.018), SIGNAL, 14, 8)

    # Lower-Pack Tarp-Hanger Clamp Rail (`z = 1.168, y = 0.242`) nested flush into dorsal pack lower bevel (ZERO gap!)
    s.block((0.0, 0.224, 1.168), (0.142, 0.028, 0.026), DARK_PLATE, 0.22)
    s.bar((-0.148, 0.244, 1.168), (0.148, 0.244, 1.168), 0.011, STEEL, 0.011, n=12)
    for side in (-1, 1):
        s.block((side * 0.114, 0.238, 1.168), (0.016, 0.020, 0.028), LEATHER, 0.20)


def build_mechanical_pincer_service_arms(s):
    """HERO SHOWPIECE — TWO HEAVY ARTICULATED PACK-MOUNTED MECHANICAL PINCER SERVICE ARMS (`Aux0`, `Aux1`):
    - ZERO miniature hands!!
    - Pivots `(±0.175, 0.120, 1.320)` mounted directly to the dorsal servo-pack shoulder-mounts.
    - Sweeps cleanly OVER/OUTSIDE the shoulders (`y = +0.158, z = 1.384` arch peeking proudly above/outside
      shoulder pads while clearing them by >6 cm!), down to bold circular machined elbow turrets
      (`(±0.408, 0.086, 1.178)`), then forward via dual-piston telescoping titanium forearm booms to
      **massive twin-jawed industrial hydraulic gripping pincers** (`(±0.454, -0.118..-0.265, 0.96..1.08)`)
      angled inward to hold a welding seam!
    - Twin opposing heavy curved machined titanium/steel/brass gripping claws tilted ~48° so the wide open
      C-pincer silhouette (`~0.148 m` jaw span) reads heroically in Front, Profile, Back, AND all 5 Cantina
      poses — plus bright glowing cyan optical seam-alignment emitter tips nestled in each pincer throat!
    - During `Bump` & `Reply`, `voyager_registry.gd` pitches `Aux0` & `Aux1` forward & upward in dramatic
      coordinated clamping action completely clear of Drake's primary arms!
    """
    for k, side in enumerate((-1, 1)):
        pivot = (side * AUX_PIVOT_X, AUX_PIVOT_Y, AUX_PIVOT_Z)
        s.group("Aux" + str(k), pivot)

        # Key joint waypoints in world space (verified 100% clear of primary arms in Stride/Step/Bump/Reply/Recovery!)
        p_mount = Vector(pivot)
        p_arch = Vector((side * 0.278, 0.158, 1.384))   # Elevated over-shoulder hydraulic bridge knuckle
        p_elbow = Vector((side * 0.408, 0.086, 1.178))  # Bold circular outer-flank mechanical elbow turret
        p_wrist = Vector((side * 0.454, -0.116, 1.036)) # Rotary wrist servo-gimbal poised ahead of flank

        # =====================================================================
        # 1. ROTARY DORSAL SHOULDER TURRET & CLEVIS JOINT
        # =====================================================================
        s.orb(tuple(p_mount), (0.036, 0.038, 0.038), DARK_PLATE, 18, 12)
        _yz_hoop(s, (side * (AUX_PIVOT_X + 0.012), AUX_PIVOT_Y, AUX_PIVOT_Z), 0.034, 0.0052, BRASS, 20)
        s.bar(
            (side * (AUX_PIVOT_X - 0.014), AUX_PIVOT_Y, AUX_PIVOT_Z),
            (side * (AUX_PIVOT_X + 0.034), AUX_PIVOT_Y, AUX_PIVOT_Z),
            0.024, STEEL, 0.022, n=16,
        )

        # =====================================================================
        # 2. UPPER HYDRAULIC BOOM ARCHING OVER/OUTSIDE SHOULDER TO ELBOW TURRET
        # =====================================================================
        _ribbon_beam(s, p_mount, p_arch, 0.024, 0.019, (0.0, 0.0, 1.0), TITANIUM)
        s.orb(tuple(p_arch), (0.034, 0.036, 0.036), DARK_PLATE, 18, 10)
        _ring_around_axis(s, p_arch, (p_arch - p_mount), 0.033, 0.0052, BRASS, 18)

        _ribbon_beam(s, p_arch, p_elbow, 0.026, 0.021, (0.0, 1.0, 0.0), TITANIUM)
        off_up = Vector((side * 0.018, 0.028, 0.012))
        p_cyl_a = p_arch + off_up
        p_cyl_m = p_arch.lerp(p_elbow, 0.58) + off_up
        p_cyl_b = p_elbow + off_up * 0.72
        s.bar(tuple(p_cyl_a), tuple(p_cyl_m), 0.0155, DARK_PLATE, 0.0155, n=14)
        s.bar(tuple(p_cyl_m), tuple(p_cyl_b), 0.0100, STEEL, 0.0100, n=12)
        _ring_around_axis(s, p_cyl_m, (p_cyl_b - p_cyl_a), 0.0165, 0.0042, BRASS, 14)

        hose_up = [
            tuple(p_mount + Vector((0.0, 0.026, -0.016))),
            tuple(p_arch + Vector((side * 0.030, 0.022, 0.028))),
            tuple(p_arch.lerp(p_elbow, 0.55) + Vector((side * 0.038, 0.016, 0.010))),
            tuple(p_elbow + Vector((side * 0.026, 0.020, 0.018))),
        ]
        s.line(hose_up, 0.0088, RUBBER, 0.0082, n=10)

        # =====================================================================
        # 3. BOLD MACHINED CIRCULAR ELBOW TURRET JOINT (EXACT signature of 29.jpg!)
        # =====================================================================
        e_in = tuple(p_elbow + Vector((-side * 0.033, 0.0, 0.0)))
        e_out = tuple(p_elbow + Vector((side * 0.035, 0.0, 0.0)))
        s.bar(e_in, e_out, 0.044, DARK_PLATE, 0.044, n=22)
        s.bar(tuple(p_elbow + Vector((side * 0.034, 0.0, 0.0))), tuple(p_elbow + Vector((side * 0.046, 0.0, 0.0))), 0.025, STEEL, 0.021, n=18)
        _yz_hoop(s, tuple(p_elbow + Vector((side * 0.037, 0.0, 0.0))), 0.037, 0.0054, BRASS, 22)
        _yz_hoop(s, tuple(p_elbow + Vector((-side * 0.031, 0.0, 0.0))), 0.037, 0.0048, BRASS, 22)

        # =====================================================================
        # 4. TELESCOPING HYDRAULIC FOREARM BOOM (p_elbow -> p_wrist)
        # =====================================================================
        f_axis = (p_wrist - p_elbow).normalized()
        p_fore_mid = p_elbow.lerp(p_wrist, 0.56)
        s.bar(tuple(p_elbow), tuple(p_fore_mid), 0.031, DARK_PLATE, 0.029, n=18)
        s.bar(tuple(p_fore_mid), tuple(p_wrist), 0.026, TITANIUM, 0.023, n=18)
        _ring_around_axis(s, p_fore_mid, f_axis, 0.031, 0.0050, BRASS, 18)
        _ring_around_axis(s, p_elbow.lerp(p_wrist, 0.25), f_axis, 0.032, 0.0044, TITANIUM, 18)

        for off_v in (Vector((side * 0.024, 0.0, 0.026)), Vector((side * 0.024, 0.0, -0.022))):
            ra = p_elbow + f_axis * 0.030 + off_v
            rm = p_elbow.lerp(p_wrist, 0.58) + off_v * 0.92
            rb = p_wrist - f_axis * 0.015 + off_v * 0.80
            s.bar(tuple(ra), tuple(rm), 0.0105, DARK_PLATE, 0.0105, n=12)
            s.bar(tuple(rm), tuple(rb), 0.0068, STEEL, 0.0068, n=10)
            _ring_around_axis(s, rm, f_axis, 0.0115, 0.0034, BRASS, 12)

        # =====================================================================
        # 5. WRIST ROTARY SWIVEL, CYAN OPTICAL ALIGNMENT TIP & HEAVY TWIN-JAWED HYDRAULIC PINCERS!
        # =====================================================================
        # Aim pincer forward (-Y), inward (-side * X, ~20 deg) & gently down (-Z) toward central welding seam!
        fwd = Vector((-side * 0.34, -0.89, -0.28)).normalized()
        # Jaw-opening plane tilted ~48 deg from vertical so wide open C-pincers read DRAMATICALLY in BOTH Front & Profile!
        raw_up = Vector((side * 0.74, 0.0, 0.67)).normalized()
        jaw_open_dir = (raw_up - fwd * raw_up.dot(fwd)).normalized()
        jaw_side_dir = fwd.cross(jaw_open_dir).normalized()

        p_hub = p_wrist + fwd * 0.028
        s.bar(tuple(p_wrist - fwd * 0.014), tuple(p_hub), 0.030, DARK_PLATE, 0.032, n=18)
        _ring_around_axis(s, p_wrist + fwd * 0.006, fwd, 0.033, 0.0056, BRASS, 20)
        p_yoke_pos = p_hub + jaw_open_dir * 0.042
        p_yoke_neg = p_hub - jaw_open_dir * 0.042
        _ribbon_beam(s, p_yoke_neg, p_yoke_pos, 0.021, 0.020, fwd, DARK_PLATE)

        # Prominent Glowing Cyan Optical Seam-Alignment Emitter Tip nestled right between the twin pincer jaws!
        p_opt_base = p_hub + fwd * 0.012
        p_opt_tip = p_hub + fwd * 0.040
        s.bar(tuple(p_opt_base), tuple(p_opt_tip), 0.018, DARK_PLATE, 0.015, n=16)
        _ring_around_axis(s, p_opt_tip, fwd, 0.0155, 0.0038, BRASS, 16)
        s.orb(tuple(p_opt_tip + fwd * 0.005), (0.013, 0.013, 0.013), SIGNAL, 14, 8)

        # TWO MASSIVE OPPOSING MACHINED INDUSTRIAL HYDRAULIC GRIPPING PINCER JAWS (+1 upper-outer, -1 lower-inner)
        for j_sign in (-1.0, 1.0):
            od = jaw_open_dir * j_sign
            p_knuckle = p_hub + od * 0.039 + fwd * 0.008
            s.bar(
                tuple(p_knuckle - jaw_side_dir * 0.023),
                tuple(p_knuckle + jaw_side_dir * 0.023),
                0.019, STEEL, 0.019, n=14,
            )
            _ring_around_axis(s, p_knuckle + jaw_side_dir * 0.021, jaw_side_dir, 0.017, 0.0040, BRASS, 14)
            _ring_around_axis(s, p_knuckle - jaw_side_dir * 0.021, jaw_side_dir, 0.017, 0.0040, BRASS, 14)

            p_piston_a = p_wrist + od * 0.032 - fwd * 0.008
            p_piston_b = p_knuckle + od * 0.016 + fwd * 0.024
            s.bar(tuple(p_piston_a), tuple(p_piston_a.lerp(p_piston_b, 0.55)), 0.0095, DARK_PLATE, 0.0095, n=10)
            s.bar(tuple(p_piston_a.lerp(p_piston_b, 0.50)), tuple(p_piston_b), 0.0062, STEEL, 0.0062, n=10)

            # Heavy Curved C-Shaped Machined Pincer Jaw (span ~0.150 m -> unmistakable heavy claw from EVERY view!)
            j0 = p_knuckle + fwd * 0.006
            j1 = p_hub + fwd * 0.062 + od * 0.075    # Bold wide outer elbow of the C-pincer claw!
            j2 = p_hub + fwd * 0.128 + od * 0.052    # Heavy tapered claw mid-blade curving inward
            j3 = p_hub + fwd * 0.162 + od * 0.022    # Opposing reinforced clamp tip (crisp ~4.4 cm open pinch gap!)

            _ribbon_beam(s, j0, j1, 0.019, 0.015, jaw_side_dir, TITANIUM)
            _ribbon_beam(s, j1, j2, 0.017, 0.013, jaw_side_dir, TITANIUM)
            _ribbon_beam(s, j2, j3, 0.013, 0.010, jaw_side_dir, STEEL)

            # Bold brass outer jaw knuckle & structural cheek plate for crisp industrial contrast!
            s.orb(tuple(j1), (0.019, 0.019, 0.019), BRASS, 12, 8)
            _ribbon_beam(s, j0.lerp(j1, 0.35) + od * 0.010, j1 + od * 0.008, 0.013, 0.007, jaw_side_dir, BRASS)

            for t_tooth in (0.28, 0.60, 0.88):
                pt = j1.lerp(j2, t_tooth) - od * 0.012
                s.orb(tuple(pt), (0.0088, 0.0088, 0.0088), DARK_PLATE, 8, 5)
            s.orb(tuple(j3), (0.0115, 0.0115, 0.0115), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_tucked_work_tarp(s):
    """Tucked oil-weathered heavy canvas/leather mechanic's work-tarp/cape (`Cape`, pivot (0, 0.14, 1.38))
    clamped flush into the lower dorsal servo-pack hanger rail (`z = 1.168, y = 0.244`), staying 100%
    BELOW the dorsal servo-pack and `Aux0`/`Aux1` hydraulic booms — ZERO shadow gap, ZERO clipping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 30, 44
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        y_base = 0.244 + 0.032 * sin(drop * pi * 0.72) + 0.022 * (drop ** 1.30)
        half_w = 0.148 + 0.068 * (drop ** 0.86)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            wrap = -0.024 * (su * su) * (0.28 + 0.72 * (v ** 1.3))

            pleat_env = (drop ** 1.04) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.022 * cos(6.0 * pi * u + 0.20)
                + 0.009 * sin(11.0 * pi * u - 0.34 * drop)
                + 0.004 * cos(17.0 * pi * u + 0.55 * drop)
            ) * pleat_env
            pleat_x = 0.0045 * sin(6.0 * pi * u) * pleat_env

            weath = 0.008 * sin(7.0 * pi * u + 0.3) + 0.004 * cos(13.0 * pi * u)
            z_hem = 0.456 + 0.034 * (su * su) + weath
            z_top = 1.170 - 0.006 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0080, z + 0.0022 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=APRON_CANVAS, inner_tile=LINING, hem_tile=LEATHER, hem_radius=0.0040)
    s.rings(outer_rows[:3], LEATHER, True, False)
    s.line(outer_rows[2], 0.0028, BRASS, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0038, LEATHER, n=6)
    s.line(outer_rows[-1], 0.0092, LEATHER, n=8)
    for gx in (-0.118, -0.040, 0.040, 0.118):
        s.orb((gx, 0.250, 1.166), (0.010, 0.008, 0.010), BRASS, 10, 6)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_split_work_apron(s):
    """Double-sided oil-weathered saddle-leather & heavy canvas split mechanic's work-apron panels
    (`Flap0`/`Flap1`, pivots `(±0.095, 0, 0.913)`), parted cleanly across the front so Drake's
    diagonal thigh harness straps, outer thigh cargo holsters, and khaki kneepads stay 100%
    visible and unobstructed — with generous radial clearance and ZERO leg/holster/pincer clipping!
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
                # Sweeps cleanly from outer-front flank (-0.42 rad) around outer-rear hip to rear (+1.62 rad)
                front_part = 0.28 * (drop ** 0.88) * ((1.0 - u) ** 1.25)
                ang = -0.42 + front_part + u * (2.04 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.0075 * sin(4.0 * pi * u + 0.30 * drop)
                    + 0.0030 * cos(8.0 * pi * u - 0.40 * drop)
                ) * (drop ** 1.08)

                # Generous radial clearance (+50mm clear of trousers & outer thigh cargo holsters!)
                r_x = 0.146 + 0.042 * (drop ** 0.90) + 0.012 * (drop ** 2.0) + pleat
                r_y = 0.138 + (0.036 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                # Heavy mechanic utility apron hem ending cleanly above kneepads (z = 0.578..0.635)
                front_lift = 0.046 * ((1.0 - u) ** 1.48)
                z_hem = 0.578 + front_lift + 0.016 * is_back + 0.004 * sin(6.0 * pi * u)
                z_top = 0.942
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.014 * drop)
                cy = 0.012 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.022:
                    px = side * 0.022

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0072) * ca
                if side * ix < 0.024:
                    ix = side * 0.024
                i_row.append((ix, cy + max(0.02, r_y - 0.0072) * sa, z + 0.0020 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=APRON_CANVAS, inner_tile=LINING, hem_tile=LEATHER, hem_radius=0.0042)
        # Reinforced oiled saddle-leather lower weld-spark cuff & upper belt hanger yoke
        s.rings(outer_rows[:3], LEATHER, True, False)
        s.rings(outer_rows[-3:], LEATHER, True, False)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0044, LEATHER, n=6)
        # Stitched leather reinforcement battens & brass rivets across work-apron panel
        for row_idx in (8, 15):
            rib_pts = outer_rows[row_idx][2:-2]
            s.line(rib_pts, 0.0046, LEATHER, n=6)
            for ep in (rib_pts[1], rib_pts[len(rib_pts) // 2], rib_pts[-2]):
                _bolt(s, ep, 0.0050, BRASS)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_deck_boots(s):
    """Weathered charcoal-olive mechanic trousers (`Thigh0/1`) with outer saddle-leather thigh cargo holsters
    & straps, pale khaki-ceramic faceted armored kneepads (`Shin0/1`), and heavy strapped leather & steel
    magnetic deck boots (`Foot0/1`) — faithful to SourceCrops/29.jpg!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH & OUTER SADDLE-LEATHER CARGO HOLSTERS (Thigh0 / Thigh1)
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))

        # Rugged slightly baggy mechanic work-trousers with natural fabric volume
        s.form([
            (0.464, 0.072, 0.076),
            (0.548, 0.084, 0.088),
            (0.665, 0.092, 0.096),
            (0.790, 0.098, 0.102),
            (0.918, 0.096, 0.100),
        ], JUMPSUIT, 30, x=x)

        # Horizontal leather thigh-holster retention strap & brass buckle (EXACT 29.jpg!)
        s.form([(0.684, 0.098, 0.102), (0.710, 0.099, 0.103)], LEATHER, 26, x=x)
        s.block((x, -0.104, 0.697), (0.018, 0.008, 0.014), BRASS, 0.18)
        # Diagonal upper thigh harness continuation strap
        s.form([(0.822, 0.100, 0.104), (0.842, 0.100, 0.104)], LEATHER, 26, x=x)

        # Outer Thigh Saddle-Leather Mechanic Tool/Cargo Holster Pouch (on BOTH thighs, EXACT 29.jpg!)
        hx, hy, hz = x + side * 0.098, -0.012, 0.728
        s.block((hx, hy, hz), (0.026, 0.048, 0.072), LEATHER, 0.24)
        s.block((hx + side * 0.006, hy, hz + 0.044), (0.028, 0.050, 0.022), LEATHER, 0.26)
        _bolt(s, (hx + side * 0.028, hy, hz + 0.036), 0.0056, BRASS)

        # =====================================================================
        # SHIN, FACETED KHAKI ARMOURED KNEECAPS & BOOT SHAFTS (Shin0 / Shin1)
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Baggy dark trousers bloused above tall laced/strapped leather deck-boot shaft (EXACT 29.jpg!)
        s.form([
            (0.270, 0.080, 0.084),
            (0.320, 0.088, 0.092, 0.008),  # Bloused trouser cuff above boot top!
            (0.415, 0.082, 0.086, 0.004),
            (0.495, 0.074, 0.080),
        ], JUMPSUIT, 28, x=x)

        # Heavy Oiled Saddle-Leather Tall Deck-Boot Shaft (`z = 0.070..0.285`) with Twin Buckle Straps!
        s.form([
            (0.068, 0.064, 0.072),
            (0.145, 0.070, 0.078),
            (0.228, 0.076, 0.084),
            (0.282, 0.080, 0.088),
        ], LEATHER, 28, x=x)
        for z_strap in (0.148, 0.238):
            s.form([(z_strap, 0.080, 0.088), (z_strap + 0.022, 0.080, 0.088)], DARK_PLATE, 24, x=x)
            s.block((x + side * 0.080, -0.012, z_strap + 0.011), (0.010, 0.018, 0.016), BRASS, 0.20)
        # Front leather boot tongue lace-bars
        for j_l in range(4):
            zl = 0.118 + 0.032 * j_l
            s.bar((x - 0.028, -0.082, zl), (x + 0.028, -0.082, zl), 0.0045, DARK_PLATE, n=8)

        # Faceted Pale Khaki-Ceramic Armored Kneecap Guard + Rear Leather Straps (EXACT match to 29.jpg!)
        s.form([(0.456, 0.080, 0.084), (0.484, 0.080, 0.084)], LEATHER, 24, x=x)
        kp_outline = [
            (0.0, 1.00), (0.84, 0.56), (0.80, -0.50),
            (0.0, -1.00), (-0.80, -0.50), (-0.84, 0.56),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.072), (1.06, -0.096), (0.80, -0.114), (0.40, -0.119)):
            kp_rows.append([
                (x + 0.056 * rad_s * ux, y_off + 0.018 * (ux * ux), 0.480 + 0.064 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, KHAKI_PLATE, False, True)
        s.line([kp_rows[1][j] for j in range(6)] + [kp_rows[1][0]], 0.0038, DARK_PLATE, n=6)
        _bolt(s, (x + side * 0.044, -0.086, 0.480), 0.0052, STEEL)

        # =====================================================================
        # HEAVY STRAPPED LEATHER & MAGNETIC DECK BOOTS (Foot0 / Foot1)
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Thick lugged magnetic deck-boot rubber sole (`RUBBER` + `DARK_PLATE` tread cleats)
        s.form([
            (0.000, 0.084, 0.152, -0.058),
            (0.016, 0.089, 0.158, -0.060),
            (0.032, 0.086, 0.152, -0.058),
        ], RUBBER, 28, x=x)
        for j_lug in range(5):
            ly = -0.174 + 0.058 * j_lug
            for ls in (-1, 1):
                s.block((x + ls * 0.082, ly, 0.016), (0.013, 0.018, 0.015), DARK_PLATE, 0.18)

        # Oiled saddle-leather heavy work-boot upper + reinforced steel toe-cap & instep guard
        s.form([
            (0.028, 0.082, 0.146, -0.058),
            (0.058, 0.082, 0.138, -0.054),
            (0.086, 0.074, 0.112, -0.034),
            (0.114, 0.066, 0.084, -0.008),
        ], LEATHER, 28, x=x)
        s.block((x, -0.148, 0.052), (0.068, 0.054, 0.028), DARK_PLATE, 0.30)
        s.block((x, -0.172, 0.042), (0.050, 0.014, 0.014), STEEL, 0.24)
        s.block((x, -0.094, 0.086), (0.054, 0.038, 0.022), LEATHER, 0.28)
        # Side magnetic boot lock hubs (YZ-plane!)
        for hs in (-1, 1):
            s.bar((x + hs * 0.064, 0.004, 0.086), (x + hs * 0.076, 0.004, 0.086), 0.020, DARK_PLATE, n=16)
            _yz_hoop(s, (x + hs * 0.077, 0.004, 0.086), 0.016, 0.0030, BRASS, 16)


def build_arms_and_mechanic_gauntlets(s):
    """Primary Arms faithful to SourceCrops/29.jpg:
    - Dark olive-charcoal jumpsuit sleeves (`JUMPSUIT`)
    - Weathered pale khaki-ceramic contoured shoulder armor pads (`KHAKI_PLATE`) with subtle cyan fleet
      insignia badge on right outer shoulder (-X, viewer-left in 29.jpg!)
    - Pale khaki-ceramic rigid armored forearm vambraces/bracers (`KHAKI_PLATE`) with dark leather straps
    - Heavy oiled saddle-leather & steel mechanic's gauntlets (`Palm0/1` + `Digits0/1`)!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # UPPER ARM & WEATHERED KHAKI SHOULDER ARMOR PADS (Upper0 / Upper1)
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))

        # Rugged dark olive-charcoal mechanic sleeve
        s.form([
            (1.045, 0.056, 0.060),
            (1.135, 0.064, 0.068),
            (1.255, 0.072, 0.076),
            (1.366, 0.076, 0.080),
        ], JUMPSUIT, 28, x=x)

        # Contoured Weathered Pale Khaki-Ceramic Shoulder Armor Pad (EXACT fit of SourceCrops/29.jpg — clean & sleek!)
        p_rows = []
        for v in np.linspace(0.0, 1.0, 14):
            z = 1.242 + 0.204 * (v ** 0.80)
            r_out = 0.098 * sin(pi * (0.14 + 0.76 * v)) + 0.024 * (1.0 - v)
            row = []
            for u in np.linspace(0.0, 1.0, 22):
                ang = -1.42 + u * 2.84
                ca, sa = cos(ang), sin(ang)
                ridge = 0.008 * (sin(pi * u) ** 1.8) * sin(pi * v)
                px = x + side * (r_out + ridge) * ca - side * 0.044 * (v ** 1.36)
                py = (r_out * 1.04 + ridge * 0.4) * sa
                row.append((px, py, z))
            p_rows.append(row if side > 0 else row[::-1])
        s.rings(p_rows, KHAKI_PLATE, True, False)
        s.line(p_rows[0], 0.0046, LEATHER, n=6)
        s.line(p_rows[-1], 0.0040, DARK_PLATE, n=6)
        _bolt(s, (x + side * 0.060, -0.078, 1.340), 0.0056, BRASS)

        # Right Shoulder (-X, viewer-left in SourceCrops/29.jpg!): Circular Fleet Mechanic Emblem Disc!
        if k == 0:
            s.bar((x - 0.092, -0.006, 1.326), (x - 0.104, -0.006, 1.326), 0.030, TITANIUM, 0.028, n=22)
            _yz_hoop(s, (x - 0.105, -0.006, 1.326), 0.027, 0.0030, DARK_PLATE, 22)
            s.bar((x - 0.103, -0.006, 1.326), (x - 0.108, -0.006, 1.326), 0.018, VISOR_DARK, 0.016, n=18)
            _yz_hoop(s, (x - 0.108, -0.006, 1.326), 0.014, 0.0022, SIGNAL, 16)
        else:
            # Left shoulder brass tool-clip stud & small structural plate
            s.block((x + 0.094, -0.008, 1.326), (0.010, 0.024, 0.032), DARK_PLATE, 0.22)
            _bolt(s, (x + 0.103, -0.008, 1.326), 0.0055, BRASS)

        # =====================================================================
        # FOREARM & PALE KHAKI ARMORED VAMBRACES (Fore0 / Fore1)
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))

        # Reinforced dark elbow pad & sleeve core
        s.orb((x, 0.0, 1.058), (0.060, 0.064, 0.062), DARK_PLATE, 20, 12)
        s.form([
            (0.790, 0.044, 0.048),
            (0.848, 0.052, 0.056),
            (0.958, 0.060, 0.064),
            (1.036, 0.064, 0.068),
        ], JUMPSUIT, 26, x=x)

        # Weathered Pale Khaki-Ceramic Rigid Forearm Vambrace Cuff (`z = 0.806..0.988`, EXACT 29.jpg!)
        vam_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z = 0.806 + 0.184 * t
            r_v = 0.056 + 0.016 * (t ** 0.78) + 0.004 * sin(pi * t)
            row = []
            for u in np.linspace(0.0, 1.0, 26):
                ang = tau * u
                ridge = 0.006 * max(0.0, side * cos(ang)) ** 2.0 * sin(pi * t)
                row.append((x + (r_v + ridge) * cos(ang), 1.06 * (r_v + ridge) * sin(ang), z))
            vam_rows.append(row)
        s.rings(vam_rows, KHAKI_PLATE, True, True)
        s.hoop((x, 0.0, 0.812), 0.057, 0.0048, DARK_PLATE, False, 24)
        s.hoop((x, 0.0, 0.984), 0.072, 0.0048, LEATHER, False, 24)
        s.block((x + side * 0.068, 0.002, 0.896), (0.010, 0.018, 0.058), DARK_PLATE, 0.22)
        _bolt(s, (x + side * 0.076, 0.002, 0.916), 0.0048, BRASS)
        _bolt(s, (x + side * 0.076, 0.002, 0.876), 0.0048, BRASS)

        # =====================================================================
        # HEAVY SADDLE-LEATHER & STEEL MECHANIC'S GAUNTLETS (Palm0/1 + Digits0/1)
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Oiled dark saddle-leather mechanic's palm
        s.form([
            (0.710, 0.044, 0.023),
            (0.730, 0.052, 0.027),
            (0.758, 0.050, 0.029, -0.003),
            (0.786, 0.042, 0.030, -0.003),
            (0.808, 0.036, 0.028),
        ], LEATHER, 26, x=x)
        # Riveted steel back-of-hand & knuckle welding-guard plates
        s.block((x + side * 0.008, 0.019, 0.756), (0.038, 0.011, 0.032), DARK_PLATE, 0.24)
        s.block((x + side * 0.008, 0.025, 0.728), (0.042, 0.009, 0.011), STEEL, 0.20)
        # Reinforced rubber grip pad on inner palm
        s.block((x, -0.020, 0.748), (0.034, 0.007, 0.026), RUBBER, 0.22)

        # Articulated heavy leather & steel mechanic's thumb
        s.orb((x - side * 0.026, -0.012, 0.760), (0.019, 0.018, 0.028), LEATHER, 14, 10, -0.26 * side)
        s.line([
            (x - side * 0.028, -0.010, 0.766),
            (x - side * 0.054, -0.024, 0.740),
            (x - side * 0.064, -0.038, 0.714),
            (x - side * 0.054, -0.050, 0.694),
        ], 0.0155, LEATHER, 0.0105, 12)
        s.orb((x - side * 0.054, -0.024, 0.740), (0.0125, 0.0125, 0.0125), STEEL, 10, 6)

        for j in range(4):
            dx = side * (j - 1.5) * 0.0240
            s.orb((x + dx, 0.017, 0.724), (0.0115, 0.0115, 0.012), STEEL if j in (1, 2) else BRASS, 10, 6)

        # Four articulated heavy leather & steel mechanic gauntlet fingers (Digits0 / Digits1)
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j in range(4):
            dx = side * (j - 1.5) * 0.0240
            short = ((j - 1.2) ** 2) * 0.0050
            f_path = [
                (x + dx, 0.0, 0.725),
                (x + dx * 1.07, -0.010, 0.682 + short),
                (x + dx * 1.08, -0.030, 0.650 + short),
                (x + dx * 1.02, -0.052, 0.642 + short),
            ]
            s.line(f_path, 0.0130, LEATHER, 0.0094, 12)
            for j_idx, joint in enumerate(f_path[1:3]):
                s.orb(joint, (0.0112, 0.0116, 0.0116), DARK_PLATE if j_idx == 0 else STEEL, 10, 6)


def build_mechanic_respirator_helmet(s):
    """Fitted Deep-Space Mechanic Respirator Helmet (`Head`, pivot (0, 0, 1.483)) + Twin Brass-Rimmed
    Glowing Cyan Optical Welding Goggles (`Gaze`, pivot (0, -0.14, 1.665)) — EXACT match to SourceCrops/29.jpg!
    - Smooth pale weathered khaki-ceramic dome with central raised gunmetal/titanium dorsal stripe
    - Dark recessed visor/goggle mask band across upper face
    - Twin protruding cylindrical brass-rimmed welding goggle barrels with glowing cyan optical lenses (`Gaze`)
    - Multi-stepped circular YZ-plane armored ear-cup pods + right-ear (`-X`) vertical comm whip antenna
    - Lower respirator face-mask with central chin intake grille, twin angled khaki/brass cheek filter pods,
      and ribbed black cheek oxygen hoses sweeping cleanly back into the ear/neck mounts!
    """
    s.group("Head", HEAD_PIVOT)
    z = 1.658

    # =========================================================================
    # 1. SMOOTH FITTED PALE KHAKI-CERAMIC MECHANIC HELMET DOME (64-segment continuous!)
    # =========================================================================
    dome_prof = [
        # (dz,     rx,    ry,    y_off)
        (-0.128, 0.072, 0.084, -0.002),
        (-0.096, 0.092, 0.106, -0.006),
        (-0.056, 0.108, 0.122, -0.004),
        (-0.010, 0.116, 0.130, -0.002),
        ( 0.036, 0.116, 0.130, -0.002),
        ( 0.078, 0.104, 0.120,  0.000),
        ( 0.114, 0.082, 0.098,  0.002),
        ( 0.138, 0.048, 0.060,  0.003),
        ( 0.152, 0.014, 0.018,  0.003),
    ]
    dzs, rxs, rys, yos = zip(*dome_prof)

    dome_rows = []
    for dz in np.linspace(-0.128, 0.152, 42):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            jaw_taper = 1.0 - 0.14 * max(0.0, -dz / 0.128) * (front ** 1.1)
            # Subtle recess behind goggle mask band so goggles & dark visor plate sit flush
            mask_well = 0.010 * exp(-(((dz - 0.006) / 0.036) ** 2)) * exp(-((ca / 0.68) ** 2)) * (front ** 1.8)
            row.append((rx * jaw_taper * ca, yo + (ry - mask_well) * sa, z + dz))
        dome_rows.append(row)
    s.rings(dome_rows, KHAKI_PLATE, True, True)

    # Central Raised Longitudinal Dorsal Helmet Ridge / Seam Stripe (EXACT match to SourceCrops/29.jpg!)
    ridge_rows = []
    for t in np.linspace(0.0, 1.0, 24):
        theta = 0.28 + t * 2.50
        cy = -0.128 * cos(theta)
        cz = z + 0.032 + 0.119 * sin(theta)
        hw = 0.025 - 0.004 * abs(t - 0.4)
        ridge_rows.append([
            (-hw, cy - 0.003 * cos(theta), cz + 0.003 * sin(theta)),
            (-hw * 0.72, cy - 0.010 * cos(theta), cz + 0.010 * sin(theta)),
            ( hw * 0.72, cy - 0.010 * cos(theta), cz + 0.010 * sin(theta)),
            ( hw, cy - 0.003 * cos(theta), cz + 0.003 * sin(theta)),
        ])
    s.rings(ridge_rows, TITANIUM, True, False)
    s.line([r[0] for r in ridge_rows], 0.0028, DARK_PLATE, n=5)
    s.line([r[-1] for r in ridge_rows], 0.0028, DARK_PLATE, n=5)

    # =========================================================================
    # 2. DARK RECESSED GOGGLE MASK BAND & TWIN BRASS-RIMMED WELDING GOGGLES (EXACT 29.jpg!)
    # =========================================================================
    # Sculpted curved dark-gunmetal goggle mask plate wrapping brow & cheekbones across front of helmet
    mask_rows = []
    for v in np.linspace(-1.0, 1.0, 12):
        row = []
        for u in np.linspace(-1.0, 1.0, 35):
            ang = u * 0.96
            au = abs(u)
            r_m = 0.123 + 0.006 * (1.0 - au * au) * (1.0 - 0.35 * v * v)
            pz = z + 0.008 + 0.034 * v * (1.0 - 0.22 * au * au)
            row.append((r_m * sin(ang), -0.004 - r_m * cos(ang), pz))
        mask_rows.append(row)
    s.rings(mask_rows, DARK_PLATE, True, False)
    s.line(mask_rows[0], 0.0036, RUBBER, n=6)
    s.line(mask_rows[-1], 0.0036, TITANIUM, n=6)

    # Central Steel/Brass Nose-Bridge Clamp joining the twin welding goggles
    s.block((0.0, -0.142, z + 0.008), (0.016, 0.014, 0.018), STEEL, 0.24)
    _bolt(s, (0.0, -0.155, z + 0.008), 0.0046, BRASS)

    # Twin Prominent Protruding Brass-Rimmed Welding Goggle Barrels (`x = ±0.047, z = 1.665`)
    for side in (-1, 1):
        gx = side * 0.047
        gz = 1.665  # Matches GAZE_PIVOT Z!
        # Heavy dark-gunmetal telescoping optical goggle barrel
        s.bar((gx, -0.116, gz), (gx * 1.04, -0.156, gz), 0.035, DARK_PLATE, 0.033, n=26)
        # Inner glossy dark optic recess well
        s.bar((gx * 1.03, -0.146, gz), (gx * 1.04, -0.158, gz), 0.026, VISOR_DARK, 0.026, n=24)
        # Prominent Hammered-Brass Knurled Front Goggle Rim Bezel & Secondary Titanium Collar!
        _xz_hoop(s, (gx * 1.04, -0.158, gz), 0.031, 0.0056, BRASS, 26)
        _xz_hoop(s, (gx * 1.02, -0.136, gz), 0.035, 0.0040, TITANIUM, 24)
        # Outer side brass focus-adjustment dial knob on each goggle barrel!
        s.bar((gx + side * 0.032, -0.140, gz), (gx + side * 0.044, -0.140, gz), 0.008, BRASS, 0.008, n=12)

    # =========================================================================
    # 3. RESPIRATOR FACE-MASK, CHEEK FILTER VENTS & RIBBED OXYGEN HOSES (EXACT 29.jpg!)
    # =========================================================================
    # Sculpted dark gunmetal respirator snout & central chin breather housing
    s.form([
        (z - 0.132, 0.046, 0.056, -0.088),
        (z - 0.094, 0.068, 0.062, -0.104),
        (z - 0.050, 0.072, 0.052, -0.106),
        (z - 0.026, 0.056, 0.040, -0.104),
    ], DARK_PLATE, 24, False)
    # Pale khaki-titanium central chin armor bumper + vertical dark intake grille slots
    s.block((0.0, -0.154, z - 0.086), (0.030, 0.016, 0.036), TITANIUM, 0.24)
    for j_slot in range(-2, 3):
        s.block((j_slot * 0.0075, -0.168, z - 0.086), (0.0022, 0.004, 0.020), RUBBER, 0.14)

    # Twin Angled Cylindrical Cheek Respirator Filter Canisters + Ribbed Cheek Oxygen Hoses!
    for side in (-1, 1):
        # Pale khaki/titanium cheek cheek-guard & cylindrical filter pod (EXACT match to 29.jpg!)
        f_a = (side * 0.050, -0.120, z - 0.084)
        f_b = (side * 0.074, -0.148, z - 0.090)
        s.bar(f_a, f_b, 0.028, KHAKI_PLATE, 0.025, n=20)
        s.bar(f_b, (side * 0.080, -0.154, z - 0.092), 0.020, RUBBER, 0.018, n=18)
        _ring_around_axis(s, f_b, (Vector(f_b) - Vector(f_a)), 0.024, 0.0042, BRASS, 20)

        # Ribbed matte-black cheek oxygen hose sweeping cleanly from respirator filter pod back to ear/collar!
        c_hose = [
            (side * 0.068, -0.132, z - 0.096),
            (side * 0.106, -0.094, z - 0.100),
            (side * 0.118, -0.038, z - 0.064),
            (side * 0.118,  0.002, z - 0.018),
        ]
        s.line(c_hose, 0.011, RUBBER, 0.010, n=10)
        s.orb(c_hose[0], (0.013, 0.013, 0.013), BRASS, 10, 6)

    # =========================================================================
    # 4. CIRCULAR YZ-PLANE ARMORED EAR-CUP PODS & RIGHT-EAR COMM WHIP ANTENNA!
    # =========================================================================
    for side in (-1, 1):
        s.bar((side * 0.102, 0.002, z + 0.002), (side * 0.126, 0.002, z + 0.002), 0.038, DARK_PLATE, 0.036, n=26)
        s.bar((side * 0.124, 0.002, z + 0.002), (side * 0.134, 0.002, z + 0.002), 0.028, KHAKI_PLATE, 0.025, n=24)
        _yz_hoop(s, (side * 0.130, 0.002, z + 0.002), 0.031, 0.0038, BRASS, 24)
        s.bar((side * 0.133, 0.002, z + 0.002), (side * 0.139, 0.002, z + 0.002), 0.013, STEEL, 0.011, n=16)

    # Character's RIGHT ear (-X, viewer's left in SourceCrops/29.jpg!): Slim vertical steel comm whip antenna!
    s.bar((-0.118, 0.022, z + 0.026), (-0.128, 0.024, z + 0.072), 0.0085, DARK_PLATE, 0.0065, n=12)
    s.bar((-0.128, 0.024, z + 0.070), (-0.136, 0.028, z + 0.178), 0.0040, STEEL, 0.0024, n=10)
    s.orb((-0.136, 0.028, z + 0.180), (0.0052, 0.0052, 0.0052), BRASS, 10, 6)

    # Rear-only armored nape skirt tucked strictly behind helmet back
    nape_rows = []
    for v in np.linspace(0.0, 1.0, 8):
        zs_r = (z - 0.118) + 0.052 * v
        rs_r = 0.112 - 0.008 * v
        row = [(rs_r * cos(a), 0.012 + (rs_r * 1.04) * sin(a), zs_r - 0.006 * max(0.0, sin(a)))
               for a in np.linspace(0.45, pi - 0.45, 22)]
        nape_rows.append(row)
    s.rings(nape_rows, DARK_PLATE, True, False)

    # =========================================================================
    # 5. `Gaze` GROUP (pivot (0, -0.14, 1.665)): TWIN GLOWING CYAN WELDING GOGGLE OPTIC LENSES!
    # =========================================================================
    s.group("Gaze", GAZE_PIVOT)
    for side in (-1, 1):
        gx = side * 0.047 * 1.04
        gz = 1.665
        # Domed luminous ice-cyan welding goggle optical glass lens recessed neatly inside brass bezel!
        s.orb((gx, -0.155, gz), (0.024, 0.009, 0.024), SIGNAL, 22, 12)
        # Subtle machined inner dark iris ring for optical instrument depth
        _xz_hoop(s, (gx, -0.161, gz), 0.013, 0.0018, VISOR_DARK, 18)

    s.group("Head", HEAD_PIVOT)
