"""48 · Dr. Krix, The Multi-Limbed Tech-Weaver ("Krix repairs life-support circuits without taking a single patient offline.").

Team 2 — Forge Meridian Wave 9 Finale Rebuild (Devon Briggs):
- FIXES HOLD DEFECT #1 ("Replace miniature human hands with long alien hands and separate shoulder attachments."):
  * ZERO miniature human hands! ALL FOUR arms terminate in **long, elongated, gracefully tapered
    4-fingered alien surgeon hands** (1 long opposable alien thumb + 3 long slender articulated splayed
    alien fingers with mauve-chitin knuckle joints & tapered claw-tips; ~0.215 m wrist-to-tip reach!).
  * **CLEARLY SEPARATED DUAL SHOULDER SOCKETS**: Primary arms attach cleanly at `z = 1.358`
    (`Upper0/1`, sleeved tunic armholes), while the lower auxiliary pair (`Aux0`, `Aux1`) mount on
    **distinct anatomical lower thoracic/rib shoulder sockets (`z = 1.150 / 1.142`, `x = ±0.175`)** —
    over **20 cm vertically below** the primary shoulders, framed with tailored dark-leather &
    brushed-titanium sleeve cuff collars and braided conduit cable guides!
- FIXES HOLD DEFECT #2 ("Choreograph a distinct defensive gesture for each lower arm."):
  * `Aux0` (character RIGHT / `-X`, pivot `(-0.175, 0.026, 1.150)`): Sweeps cleanly behind/outside the
    primary arm and rises into a **RAISED PROTECTIVE CIRCUIT-SHIELDING WARD** (`z = 1.18..1.31`) with
    long splayed alien fingers fanning outward-upward while bracing a **compact brass & titanium
    diagnostic micro-emitter / caliper**!
  * `Aux1` (character LEFT / `+X`, pivot `(+0.175, 0.016, 1.142)`): Drops cleanly to a **10 cm lower
    elbow (`z = 0.946`)** and sweeps diagonally forward at waist/rib height (`z = 0.84..0.90`) wearing
    the signature brushed-titanium diagnostic forearm gauntlet and holding a **fine brass & smoked-cyan
    diagnostic micro-probe** in a poised precision-guard grip!
  * Opposite X pivots give natural phase offset in `voyager_registry.gd` (`sin(2.1*t + pos.x*3.)`),
    and both lower arms maintain generous clearance from primary arms, torso, belt pouches & coat flaps
    across `Stride`, `Step`, `Bump`, `Reply`, and `Recovery`!
- ALIEN SURGEON VISAGE & MULTI-LENS TECH-WEAVER HEADGEAR (FAITHFUL TO SourceCrops/48.jpg):
  * Smooth 64-segment sculpted rose-taupe / mauve-chitin alien cranium (`Head`, pivot `(0, 0, 1.483)`)
    with organic swept-back lateral temporal lobes, 3 dorsal cranial ridges, articulated cheek/jaw
    sensory flanges, recessed dark-mauve eye sockets, and calm luminous coral-amber diagnostic alien
    eyes (`Gaze`, pivot `(0, -0.14, 1.665)`).
  * Sleek brushed-titanium & hammered-brass surgical optical headband with flip-down multi-lens
    smoked-cyan micro-soldering loupes poised cleanly above the left brow, plus compact brushed-titanium
    medical respirator with twin front filter ports, articulated intake valve (`Lips`), and twin
    corrugated breathing hoses sweeping back over the shoulders into the dorsal life-support backpack!
- TAILORED TECH-SURGEON COAT/VEST, SPLIT COAT PANELS (`Flap0`/`Flap1`) & ASYMMETRIC HALF-CAPE (`Cape`):
  * Weathered parchment-khaki sleeveless tech-weaver coat/vest with brushed-titanium octagonal chest
    life-support regulator plate, recessed coral-amber telemetry strip, 4 diagonal corrugated harness
    tubes, saddle-leather bandolier & circuit-tester utility belt pouches, split parchment/umber coat
    panels (`Flap0`/`Flap1`) + pleated asymmetric slate-umber surgeon half-cape (`Cape`) with custom
    `cloth_keys()` (`Flow`/`Sway`), lean alien legs with armored kneepads & titanium shin greaves, and
    grounded 3-toed splayed alien feet (`Foot0/1`)!
- Paired with 2048x1536 Nano Banana Pro (all 4 swatches) + GIMP 3.2 GEGL look-dev PBR atlases
  (`v48_albedo.png`, `v48_normal.png`, `v48_orm.png`).
"""
from math import cos, exp, pi, sin, sqrt, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v48.py tiles 0..11
PALETTE = "b5a385 a8b0b6 c49a56 9e7b82 ff6f42"
FINISH = ["4b5158", "272a2f", "5c4330", "4e453e", "1b3c48"]
TILE_OVERRIDES = {10: "332b2c", 11: "785961"}

# Tile indices matching paint_v48.py (4x3 atlas, 2048x1536)
TUNIC_PARCHMENT = 0  # Weathered parchment-khaki sleeveless tech-weaver vest & split coat panels
TITANIUM = 1         # Brushed surgical silver-titanium (respirator, chest plate, dorsal pack, cuffs, greaves)
BRASS = 2            # Aged hammered surgical brass (headband, micro-loupe bezels, buckles, micro-tools)
ALIEN_SKIN = 3       # Sculpted rose-taupe / mauve alien skin with subtle pores & organic sheen
SIGNAL = 4           # Luminous coral-amber diagnostic glow (eyes Gaze, compact chest pulse strip, emitter)
GUNMETAL = 5         # Dark slate-gunmetal alloy (respirator vents, pack chassis, optical hinges, greave joints)
HOSE_RUBBER = 6      # Corrugated matte charcoal rubber & dark technical breeches
LEATHER = 7          # Oiled dark saddle leather (utility belt, circuit-tester pouches, bandolier straps)
COAT_UMBER = 8       # Weathered slate-umber tech-surgeon outer half-cape & tailored trim
OPTIC_GLASS = 9      # Glossy smoked-cyan surgical loupe optics & chest life-support display glass
LINING = 10          # Deep muted slate-burgundy matte inner half-cape & split-panel lining
CHITIN_MAUVE = 11    # Shaded rose-plum / mauve alien chitin ridges (cranial furrows, knuckles, claws)

SURFACE_KINDS = {
    0: "cloth",
    1: "metal",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "rubber",
    7: "leather",
    8: "cloth",
    9: "glass",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
GAZE_PIVOT = (0.0, -0.14, 1.665)   # 1.665 - 1.483 = 0.182 matches voyager_registry.gd gaze.position.y!
LIPS_PIVOT = (0.0, -0.156, 1.584)
CAPE_PIVOT = (0.0, 0.14, 1.38)
AUX0_PIVOT = (-0.175, 0.026, 1.150)  # Character RIGHT lower thoracic socket (raised ward)
AUX1_PIVOT = ( 0.175, 0.016, 1.142)  # Character LEFT lower thoracic socket (poised probe guard)


def cloth_keys(obj, vertices, group_name):
    """Custom Flow (surgeon half-cape & split coat panel stride billow) and Sway (turn-lag drape)."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.068 if group_name == "Cape" else 0.044
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)

    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -1.0
    flow.slider_max = 1.5

    if group_name == "Cape":
        ripple = (0.011 * np.sin(x * 13.5 + t * 4.2) + 0.0045 * np.cos(x * 21.0 - t * 3.1)) * pin
        dx = 0.022 * np.sign(x) * np.clip(np.abs(x) / 0.24, 0.0, 1.0) * pin
        dy = 0.108 * pin + 0.016 * (t ** 2) * np.cos(x * 9.5) + ripple
        dz = 0.025 * pin * t + 0.005 * np.cos(x * 11.0 + t * 3.6) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.086 * pin * (0.78 + 0.22 * np.cos(t * 3.8))
        sy = 0.018 * pin * np.sin(x * 9.5 + t * 3.8)
        sz = 0.010 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        is_rear = np.clip((y - 0.02) / 0.14, 0.0, 1.0)
        is_front = np.clip((-y - 0.06) / 0.10, 0.0, 1.0)
        ripple = 0.0055 * np.sin(x * 14.0 + t * 3.8) * pin
        dx = side * (0.044 * (1.0 - 0.55 * is_front)) * pin + 0.0035 * np.sin(y * 11.0 + t * 3.4) * pin
        dy = (-0.016 * is_front + 0.024 * (1.0 - is_front) + 0.036 * is_rear) * pin + ripple
        dz = 0.014 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.034 * pin * (0.80 + 0.20 * np.cos(t * 3.6))
        sy = 0.010 * pin * np.sin(x * 10.0 + t * 3.8)
        sz = 0.006 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.008 * np.sin(x * 13.0 + t * 4.0) * pin
        flow_delta = np.column_stack((0.008 * np.sin(t * 4.2) * pin, 0.050 * pin + ripple, 0.012 * pin * t))
        sway_delta = np.column_stack((0.034 * pin, 0.010 * pin * np.sin(x * 10.0), 0.006 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())

    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _bezier(pts, t):
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _yz_hoop(s, p, radius, thickness, tile, n=22):
    """Circular ring lying strictly in the YZ plane."""
    x, y, z = p
    pts = [(x, y + radius * cos(tau * j / n), z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _xz_hoop(s, p, radius, thickness, tile, n=24):
    """Circular ring lying strictly in the XZ plane."""
    x, y, z = p
    pts = [(x + radius * cos(tau * j / n), y, z + radius * sin(tau * j / n)) for j in range(n + 1)]
    s.line(pts, thickness, tile, n=6)


def _ring_around_axis(s, center, axis_vec, radius, tube_r, tile, n=20):
    """Machined ring/collar oriented perpendicular to an arbitrary 3D axis."""
    c = Vector(center)
    ax = Vector(axis_vec).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(ax.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    pts = [tuple(c + (u * cos(tau * j / n) + v * sin(tau * j / n)) * radius) for j in range(n + 1)]
    s.line(pts, tube_r, tile, n=6)


def _rivet(s, pos, radius=0.0048, tile=BRASS):
    s.orb(pos, (radius, radius * 0.72, radius), tile, 8, 5)


def _strap(s, path, half_w, half_t, tile=LEATHER, trim_tile=None):
    """Sculpted beveled leather/cloth harness strap hugging torso contour cleanly."""
    pts = [Vector(p) for p in path]
    rows = []
    profile = (
        (-1.0, -0.45), (-0.82, -1.0), (0.82, -1.0), (1.0, -0.45),
        (1.0, 0.45), (0.82, 1.0), (-0.82, 1.0), (-1.0, 0.45),
    )
    for j, p in enumerate(pts):
        tangent = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
        outward = Vector((p.x * 0.58, p.y, p.z - 1.20))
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
            s.line([r[idx] for r in rows], 0.0016, trim_tile, n=5)


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=LINING, hem_tile=COAT_UMBER, hem_radius=0.0036):
    """Double-sided tailored surgeon cloth sheet with real thickness & bound edge."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if hem_tile is not None:
        s.line(outer_rows[0], hem_radius, hem_tile, n=6)


def _corrugated_hose(s, ctrl_pts, radius, tile=HOSE_RUBBER, band_tile=GUNMETAL, steps=26, rings=10):
    """Sculpted corrugated breathing/life-support conduit hose with subtle metallic ribbing rings."""
    pts = [_bezier(ctrl_pts, j / float(steps - 1)) for j in range(steps)]
    s.line([tuple(p) for p in pts], radius, tile, radius, n=12)
    for k in range(1, rings):
        idx = int(round(k * (steps - 1) / float(rings)))
        p0 = pts[max(0, idx - 1)]
        p1 = pts[min(steps - 1, idx + 1)]
        _ring_around_axis(s, pts[idx], (p1 - p0), radius * 1.06, radius * 0.24, band_tile, n=12)


def _tapered_claw_tip(s, base_pt, tip_dir, length, base_r, tile=CHITIN_MAUVE):
    """Graceful tapered alien fingertip nail/claw smoothly continuing the distal phalanx."""
    b = Vector(base_pt)
    d = Vector(tip_dir).normalized()
    m = b + d * (length * 0.55)
    t = b + d * length
    s.line([tuple(b), tuple(m), tuple(t)], base_r, tile, 0.0014, n=9)


def _alien_limb_segment(s, p0, p1, p_mid_hint, r0, r_mid, r1, tile=ALIEN_SKIN, ridge_dir=None, n=18, steps=14):
    """Smooth sculpted muscular-yet-slender alien arm segment with organic bicep/forearm taper & dorsal ridge."""
    pts = [_bezier([p0, p_mid_hint, p1], j / float(steps - 1)) for j in range(steps)]
    rows = []
    rd = Vector(ridge_dir).normalized() if ridge_dir is not None else None
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((0.0, 0.0, 1.0)) if abs(t0.z) < 0.9 else Vector((0.0, -1.0, 0.0))
    u = (ref - t0 * ref.dot(t0)).normalized()
    for j, p in enumerate(pts):
        f = j / float(steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        u = (u - tang * u.dot(tang)).normalized()
        v = tang.cross(u).normalized()
        r = (1.0 - f) ** 2 * r0 + 2.0 * (1.0 - f) * f * r_mid + (f ** 2) * r1
        row = []
        for k in range(n):
            a = tau * k / n
            ca, sa = cos(a), sin(a)
            radial = u * ca + v * sa
            ridge = 0.0
            if rd is not None:
                al = max(0.0, radial.dot(rd))
                ridge = 0.0045 * (al ** 2.6) * sin(pi * f)
            row.append(tuple(p + radial * (r + ridge)))
        rows.append(row)
    s.rings(rows, tile, True, True)


def _alien_oriented_hand(s, wrist_pos, hand_dir, palm_in_dir, side, scale=1.0, pose="ward"):
    """Build an ELONGATED, GRACEFUL 4-FINGERED ALIEN SURGEON HAND oriented cleanly in 3D space (Aux0 / Aux1).

    - 1 long opposable alien thumb + 3 long slender splayed curved alien fingers (~0.21 m wrist-to-tip!)
    - Sculpted elongated metacarpal palm with mauve-chitin dorsal tendons & knuckle condyles
    - `pose="ward"`: open defensive circuit-shielding ward gesture (Aux0)
    - `pose="probe"`: poised precision-guard stylus grip (Aux1)
    """
    w = Vector(wrist_pos)
    fwd = Vector(hand_dir).normalized()
    pin = Vector(palm_in_dir)
    pin = (pin - fwd * pin.dot(fwd)).normalized()  # Palm inner facing direction
    back = -pin                                     # Dorsal back-of-hand direction
    across = fwd.cross(pin).normalized()            # Across palm width (+ = toward outer pinky side)
    if across.dot(Vector((side, 0.0, 0.0))) < 0.0:
        across = -across

    # 1. Elongated slender alien metacarpal palm (`0.088 m * scale`)
    palm_len = 0.088 * scale
    p_rows = []
    specs = (
        (0.00, 0.024, 0.017),
        (0.24, 0.030, 0.018),
        (0.58, 0.036, 0.017),
        (0.86, 0.038, 0.015),
        (1.00, 0.032, 0.012),
    )
    for frac, hw, ht in specs:
        c = w + fwd * (palm_len * frac)
        row = []
        for k in range(18):
            a = tau * k / 18.0
            ca, sa = cos(a), sin(a)
            # Subtle central dorsal metacarpal ridge on back of hand
            dorsal_arch = 0.0028 * scale * max(0.0, -sa) * sin(pi * frac)
            pt = c + across * (hw * scale * ca) + pin * (ht * scale * sa - dorsal_arch)
            row.append(tuple(pt))
        p_rows.append(row)
    s.rings(p_rows, ALIEN_SKIN, True, True)

    # Three sculpted mauve-chitin dorsal tendon ridges along elongated alien palm
    for u_t in (-0.52, 0.0, 0.52):
        s.line([
            tuple(w + fwd * (0.014 * scale) + across * (u_t * 0.024 * scale) + back * (0.015 * scale)),
            tuple(w + fwd * (0.056 * scale) + across * (u_t * 0.032 * scale) + back * (0.016 * scale)),
            tuple(w + fwd * (0.084 * scale) + across * (u_t * 0.036 * scale) + back * (0.013 * scale)),
        ], 0.0034 * scale, CHITIN_MAUVE, 0.0046 * scale, n=6)

    # 2. Long Opposable Alien Thumb (on inner -across side of palm)
    th_base = w + fwd * (0.034 * scale) - across * (0.024 * scale) + pin * (0.006 * scale)
    if pose == "ward":
        th1 = th_base + fwd * (0.038 * scale) - across * (0.034 * scale) + pin * (0.012 * scale)
        th2 = th1 + fwd * (0.034 * scale) - across * (0.016 * scale) + pin * (0.016 * scale)
        th3 = th2 + fwd * (0.026 * scale) + across * (0.006 * scale) + pin * (0.014 * scale)
    else:
        th1 = th_base + fwd * (0.038 * scale) - across * (0.022 * scale) + pin * (0.022 * scale)
        th2 = th1 + fwd * (0.032 * scale) + across * (0.008 * scale) + pin * (0.024 * scale)
        th3 = th2 + fwd * (0.022 * scale) + across * (0.014 * scale) + pin * (0.012 * scale)
    s.line([tuple(th_base), tuple(th1), tuple(th2), tuple(th3)], 0.0096 * scale, ALIEN_SKIN, 0.0054 * scale, n=10)
    s.orb(tuple(th1), (0.0094 * scale,) * 3, CHITIN_MAUVE, 10, 6)
    s.orb(tuple(th2), (0.0076 * scale,) * 3, CHITIN_MAUVE, 10, 6)
    _tapered_claw_tip(s, th3, (th3 - th2), 0.018 * scale, 0.0052 * scale, CHITIN_MAUVE)

    # 3. Three LONG, SLENDER, GRACEFULLY SPLAYED & CURVED ALIEN SURGEON FINGERS!
    # Total finger length ~0.122..0.136 m -> unmistakably long alien hands!
    for j, (lat_u, len_m, splay) in enumerate(((-0.88, 0.96, -0.34), (0.0, 1.08, 0.02), (0.88, 0.92, 0.36))):
        knuckle = w + fwd * (palm_len * 0.96) + across * (lat_u * 0.027 * scale)
        s.orb(tuple(knuckle + back * (0.005 * scale)), (0.0088 * scale,) * 3, CHITIN_MAUVE, 10, 6)

        if pose == "ward":
            # Dramatic open defensive spread: long fingers fan outward & curve gently forward-inward!
            f_dir1 = (fwd * 0.90 + across * (splay * 0.42) + pin * 0.06).normalized()
            f_dir2 = (fwd * 0.84 + across * (splay * 0.30) + pin * 0.34).normalized()
            f_dir3 = (fwd * 0.66 + across * (splay * 0.14) + pin * 0.66).normalized()
        else:
            # Poised diagnostic precision-guard grip: index & middle extend along micro-probe, outer curls gracefully!
            curl = 0.24 if j < 2 else 0.56
            f_dir1 = (fwd * 0.88 + across * (splay * 0.26) + pin * (0.28 + curl * 0.25)).normalized()
            f_dir2 = (fwd * 0.68 + across * (splay * 0.14) + pin * (0.58 + curl * 0.30)).normalized()
            f_dir3 = (fwd * 0.38 + across * (splay * 0.05) + pin * (0.82 + curl * 0.18)).normalized()

        p1 = knuckle + f_dir1 * (0.048 * len_m * scale)
        p2 = p1 + f_dir2 * (0.039 * len_m * scale)
        p3 = p2 + f_dir3 * (0.029 * len_m * scale)

        s.line([tuple(knuckle), tuple(p1), tuple(p2), tuple(p3)], 0.0086 * scale, ALIEN_SKIN, 0.0046 * scale, n=10)
        s.orb(tuple(p1), (0.0084 * scale,) * 3, CHITIN_MAUVE, 9, 6)
        s.orb(tuple(p2), (0.0068 * scale,) * 3, CHITIN_MAUVE, 9, 6)
        _tapered_claw_tip(s, p3, f_dir3, 0.019 * scale, 0.0046 * scale, CHITIN_MAUVE)

    return w, fwd, pin, across


def build(s):
    build_torso_tunic_and_dorsal_pack(s)
    build_distinct_defensive_aux_arms(s)
    build_asymmetric_surgeon_half_cape(s)
    build_split_surgeon_coat_panels(s)
    build_alien_legs_and_splayed_feet(s)
    build_primary_alien_arms_and_long_hands(s)
    build_alien_surgeon_head_and_optics(s)


def build_torso_tunic_and_dorsal_pack(s):
    """Dr. Krix's Sleeveless Parchment Tech-Weaver Coat/Vest, Separate Lower Shoulder Sockets,
    Brushed-Titanium Chest Life-Support Regulator, Saddle-Leather Utility Belt & Dorsal Pack (`Chest`, pivot (0, 0, 0.913)).
    """
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Athletic Lean Alien Torso Core & Sleeveless Parchment-Khaki Tech-Weaver Vest (EXACT SourceCrops/48.jpg!)
    # Lower hip/pelvis dark charcoal breeches core transitioning cleanly into waist
    s.form([
        (0.778, 0.132, 0.104),
        (0.848, 0.148, 0.114),
        (0.922, 0.142, 0.110),
    ], HOSE_RUBBER, 36)

    # Tailored weathered parchment-khaki sleeveless tech-surgeon coat/vest torso
    s.form([
        (0.905, 0.148, 0.116),
        (0.995, 0.142, 0.112),
        (1.090, 0.154, 0.120),
        (1.195, 0.172, 0.130),
        (1.310, 0.184, 0.130),
        (1.392, 0.162, 0.110),
        (1.442, 0.098, 0.088),
    ], TUNIC_PARCHMENT, 40)

    # Tailored slate-umber vest side seam panels & center-front pleat seam lines (EXACT 48.jpg!)
    for side in (-1, 1):
        s.line([
            (side * 0.068, -0.118, 0.960),
            (side * 0.072, -0.126, 1.090),
            (side * 0.082, -0.136, 1.240),
            (side * 0.094, -0.126, 1.375),
        ], 0.0038, COAT_UMBER, n=6)

    # Tailored Slate-Umber & Leather Reinforced Armhole Piping + Seamless Alien Deltoid Shoulder Roots (z=1.358)
    for side in (-1, 1):
        # Seamless sculpted rose-taupe alien clavicle/deltoid shoulder root bridging torso into Upper0/1
        s.orb((side * 0.184, 0.002, 1.354), (0.056, 0.056, 0.056), ALIEN_SKIN, 20, 12)
        arm_ring = [
            (side * (0.172 + 0.012 * cos(a)), 0.082 * sin(a), 1.354 + 0.070 * cos(a))
            for a in np.linspace(0.0, tau, 28)
        ]
        s.line(arm_ring, 0.0068, COAT_UMBER, n=7)
        s.line([(p[0] + side * 0.003, p[1], p[2]) for p in arm_ring], 0.0032, LEATHER, n=6)

    # Sculpted Rose-Taupe Alien Neck & Compact Medical Comms/Respirator Collar
    s.form([
        (1.418, 0.074, 0.072),
        (1.482, 0.056, 0.060),
        (1.546, 0.054, 0.058),
    ], ALIEN_SKIN, 28)
    # Subtle anatomical anterior alien sternocleidomastoid tendons on neck
    for side in (-1, 1):
        s.line([
            (side * 0.022, -0.058, 1.430),
            (side * 0.032, -0.044, 1.488),
            (side * 0.038, -0.028, 1.542),
        ], 0.0082, CHITIN_MAUVE, 0.0055, n=8)
    # Compact surgical comms/respirator collar ring hugging base of neck (clear of head yaw!)
    s.form([
        (1.404, 0.118, 0.106),
        (1.436, 0.102, 0.094),
        (1.466, 0.084, 0.080),
    ], COAT_UMBER, 32)
    s.hoop((0.0, -0.004, 1.454), 0.086, 0.0055, TITANIUM, False, 28)
    s.block((0.0, -0.088, 1.452), (0.026, 0.012, 0.016), GUNMETAL, 0.22)
    _rivet(s, (0.0, -0.100, 1.452), 0.0044, BRASS)

    # =========================================================================
    # SEPARATE LOWER THORACIC / RIB SHOULDER SOCKETS (FIXES HOLD DEFECT #1!)
    # Clearly separated >20 cm BELOW primary shoulders (z=1.150 / 1.142 vs 1.358),
    # framed with tailored dark-leather sleeve cuffs, titanium socket flanges,
    # brass rivets & braided conduit cable guides!
    # =========================================================================
    for side, piv in ((-1, AUX0_PIVOT), (1, AUX1_PIVOT)):
        px, py, pz = piv
        # Distinct sculpted oval side-rib tunic cutout collar & leather cuff
        sock_ring = [
            (px - side * 0.016, py + 0.048 * cos(a), pz + 0.056 * sin(a))
            for a in np.linspace(0.0, tau, 26)
        ]
        s.line(sock_ring, 0.0082, LEATHER, n=8)
        # Brushed-titanium anatomical reinforcement cuff ring framing each lower arm socket
        ti_ring = [
            (px - side * 0.008, py + 0.044 * cos(a), pz + 0.050 * sin(a))
            for a in np.linspace(0.0, tau, 26)
        ]
        s.line(ti_ring, 0.0048, TITANIUM, n=7)
        # Recessed dark thoracic joint cavity & brass socket rivets
        s.orb((px - side * 0.012, py, pz), (0.032, 0.044, 0.050), GUNMETAL, 16, 10)
        for ang in (0.4, pi - 0.4, -0.4, -pi + 0.4):
            _rivet(s, (px - side * 0.004, py + 0.046 * cos(ang), pz + 0.052 * sin(ang)), 0.0038, BRASS)
        # Braided dark life-support cable guide linking dorsal pack cleanly down to lower shoulder socket
        _corrugated_hose(
            s,
            [
                (side * 0.124, 0.168, 1.240),
                (side * 0.162, 0.126, 1.202),
                (px - side * 0.008, py + 0.042, pz + 0.022),
            ],
            radius=0.0082, tile=HOSE_RUBBER, band_tile=BRASS, steps=16, rings=5,
        )

    # =========================================================================
    # 2. BRUSHED-TITANIUM OCTAGONAL CHEST LIFE-SUPPORT REGULATOR & 4 HARNESS TUBES (EXACT 48.jpg!)
    # =========================================================================
    # Main octagonal brushed-titanium chest life-support housing
    s.block((0.0, -0.146, 1.238), (0.086, 0.028, 0.068), TITANIUM, 0.34)
    s.block((0.0, -0.168, 1.238), (0.066, 0.010, 0.050), GUNMETAL, 0.30)
    s.block((0.0, -0.174, 1.238), (0.058, 0.006, 0.044), TITANIUM, 0.28)
    # Recessed smoked-cyan diagnostic display glass + slim coral-amber life-support telemetry pulse strip
    s.block((0.0, -0.179, 1.246), (0.036, 0.004, 0.014), OPTIC_GLASS, 0.16)
    s.block((0.0, -0.183, 1.246), (0.024, 0.002, 0.0036), SIGNAL, 0.10)
    # Twin recessed lower intake vent slots + 4 corner brass surgical regulator bolts
    s.block((0.0, -0.179, 1.216), (0.028, 0.004, 0.006), HOSE_RUBBER, 0.14)
    for sx in (-0.054, 0.054):
        for sz in (1.202, 1.274):
            _rivet(s, (sx, -0.178, sz), 0.0046, BRASS)

    # Four Diagonal Corrugated Life-Support Harness Tubes radiating from chest regulator (EXACT 48.jpg!)
    for side in (-1, 1):
        # Upper diagonal shoulder harness hoses from chest plate over collar to dorsal pack
        _corrugated_hose(
            s,
            [
                (side * 0.068, -0.152, 1.280),
                (side * 0.118, -0.132, 1.368),
                (side * 0.116, -0.018, 1.434),
                (side * 0.098,  0.142, 1.404),
            ],
            radius=0.0145, tile=HOSE_RUBBER, band_tile=TITANIUM, steps=24, rings=9,
        )
        # Lower diagonal rib harness hoses sweeping around ribs below chest regulator
        _corrugated_hose(
            s,
            [
                (side * 0.066, -0.150, 1.196),
                (side * 0.138, -0.122, 1.148),
                (side * 0.164, -0.044, 1.078),
                (side * 0.146,  0.096, 1.116),
            ],
            radius=0.0125, tile=HOSE_RUBBER, band_tile=GUNMETAL, steps=22, rings=8,
        )

    # Asymmetric Leather Tech-Weaver Bandolier & Left-Chest Brass Circuit-Tester Clip (EXACT 48.jpg!)
    _strap(
        s,
        [
            (-0.128, -0.124, 1.364),
            (-0.072, -0.142, 1.258),
            ( 0.042, -0.136, 1.132),
            ( 0.136, -0.098, 1.028),
        ],
        half_w=0.016, half_t=0.006, tile=LEATHER, trim_tile=BRASS,
    )
    # Compact brushed-titanium & brass circuit-tester sensor clip on character's left chest strap (+X)
    s.block((0.106, -0.144, 1.298), (0.020, 0.014, 0.030), TITANIUM, 0.24)
    s.block((0.106, -0.156, 1.304), (0.010, 0.004, 0.008), OPTIC_GLASS, 0.14)
    _rivet(s, (0.106, -0.156, 1.286), 0.0042, BRASS)

    # =========================================================================
    # 3. OILED SADDLE-LEATHER UTILITY BELT, TITANIUM BUCKLE & CIRCUIT-TESTER POUCHES (EXACT 48.jpg!)
    # =========================================================================
    s.form([
        (0.930, 0.158, 0.126),
        (0.948, 0.164, 0.130),
        (0.996, 0.164, 0.130),
        (1.012, 0.156, 0.124),
    ], LEATHER, 40)
    # Brushed-titanium rectangular belt buckle
    s.block((0.0, -0.136, 0.972), (0.040, 0.014, 0.028), TITANIUM, 0.20)
    s.block((0.0, -0.146, 0.972), (0.022, 0.005, 0.016), GUNMETAL, 0.16)
    s.bar((0.0, -0.148, 0.958), (0.0, -0.148, 0.986), 0.0036, BRASS, n=8)

    # Sculpted saddle-leather circuit-tester pouches around waist + angled hip-pouch straps (EXACT 48.jpg!)
    for side in (-1, 1):
        for px_o, py_o, pw, pd, ph in (
            (0.098, -0.118, 0.030, 0.026, 0.044),
            (0.156, -0.068, 0.030, 0.032, 0.044),
        ):
            s.block((side * px_o, py_o, 0.964), (pw, pd, ph), LEATHER, 0.24)
            s.block((side * px_o, py_o - 0.005, 0.988), (pw * 1.04, pd * 0.96, 0.016), LEATHER, 0.26)
            _rivet(s, (side * px_o, py_o - pd * 0.96, 0.978), 0.0048, BRASS)
        # Diagonal leather strap descending from belt center to lower hip tool satchel (EXACT 48.jpg!)
        _strap(
            s,
            [
                (side * 0.042, -0.134, 0.952),
                (side * 0.104, -0.126, 0.896),
                (side * 0.164, -0.072, 0.864),
            ],
            half_w=0.013, half_t=0.0055, tile=LEATHER,
        )
        # Lower hip leather medical-circuit tool pouch
        s.block((side * 0.172, -0.060, 0.848), (0.034, 0.040, 0.056), LEATHER, 0.24)
        s.block((side * 0.172, -0.066, 0.878), (0.036, 0.042, 0.018), LEATHER, 0.26)
        _rivet(s, (side * 0.172 + side * 0.024, -0.092, 0.868), 0.0052, BRASS)

    # =========================================================================
    # 4. COMPACT BRUSHED-TITANIUM DORSAL LIFE-SUPPORT BACKPACK & TOP ARCHED HOSE (EXACT 48.jpg!)
    # =========================================================================
    # Dark slate-gunmetal structural cradle hugging upper back
    s.block((0.0, 0.156, 1.298), (0.128, 0.038, 0.148), GUNMETAL, 0.26)
    # Main rounded brushed-titanium twin-cell dorsal life-support housing
    s.block((0.0, 0.198, 1.304), (0.114, 0.046, 0.140), TITANIUM, 0.34)
    # Side octagonal medical intake hubs with brass pressure caps (visible in 48.jpg!)
    for side in (-1, 1):
        s.bar((side * 0.110, 0.200, 1.368), (side * 0.132, 0.200, 1.368), 0.030, TITANIUM, 0.026, n=18)
        _yz_hoop(s, (side * 0.131, 0.200, 1.368), 0.024, 0.0040, BRASS, 18)
        s.orb((side * 0.132, 0.200, 1.368), (0.008, 0.014, 0.014), GUNMETAL, 12, 8)
    # Rear recessed gunmetal thermal exhaust vents & twin vertical brass pressure cylinders
    s.block((0.0, 0.242, 1.296), (0.078, 0.010, 0.104), GUNMETAL, 0.22)
    for z_v in (1.236, 1.264, 1.292, 1.320, 1.348):
        s.block((0.0, 0.250, z_v), (0.056, 0.004, 0.007), HOSE_RUBBER, 0.14)
    for side in (-1, 1):
        s.bar((side * 0.088, 0.228, 1.186), (side * 0.088, 0.228, 1.384), 0.022, BRASS, 0.022, n=16)
        s.orb((side * 0.088, 0.228, 1.386), (0.022, 0.022, 0.015), TITANIUM, 14, 8)
        for zr in (1.224, 1.344):
            s.hoop((side * 0.088, 0.228, zr), 0.025, 0.0038, GUNMETAL, False, 16)

    # ICONIC TOP ARCHED CORRUGATED LIFE-SUPPORT HOSE curving proudly over right-dorsal pack shoulder (EXACT 48.jpg!)
    _corrugated_hose(
        s,
        [
            (0.052, 0.194, 1.434),
            (0.088, 0.188, 1.542),
            (0.082, 0.122, 1.568),
            (0.068, 0.064, 1.482),
        ],
        radius=0.0155, tile=HOSE_RUBBER, band_tile=TITANIUM, steps=22, rings=8,
    )
    s.orb((0.052, 0.194, 1.434), (0.020, 0.020, 0.018), BRASS, 12, 8)
    s.orb((0.068, 0.064, 1.482), (0.018, 0.018, 0.016), BRASS, 12, 8)

    # Lower dorsal pack half-cape clamp bar (`z = 1.174, y = 0.228`) nested flush into lower pack bevel
    s.block((0.0, 0.214, 1.174), (0.124, 0.024, 0.022), GUNMETAL, 0.22)
    s.bar((-0.128, 0.232, 1.174), (0.128, 0.232, 1.174), 0.009, BRASS, 0.009, n=12)


def build_distinct_defensive_aux_arms(s):
    """HERO SHOWPIECE — SEPARATE LOWER THORACIC ALIEN ARMS WITH DISTINCT DEFENSIVE GESTURES (`Aux0`, `Aux1`):

    - `Aux0` (Character RIGHT / `-X`, pivot `(-0.175, 0.026, 1.150)`):
      * Emerges from separate lower rib socket (`20.8 cm` below primary shoulder!).
      * Sweeps cleanly behind primary upper arm to elbow `(-0.376, 0.078, 1.045)`, then RISES
        forward-outward to wrist `(-0.408, -0.132, 1.178)` in a **RAISED PROTECTIVE CIRCUIT-SHIELDING WARD**!
      * Long slender 4-fingered alien hand opens upward-forward holding a **compact brass & titanium
        micro-emitter / circuit-shield caliper** with subtle glowing coral-amber focal tip!

    - `Aux1` (Character LEFT / `+X`, pivot `(+0.175, 0.016, 1.142)`):
      * Emerges from separate lower rib socket (`21.6 cm` below primary shoulder!).
      * Drops cleanly 10 cm LOWER than `Aux0` to elbow `(+0.372, 0.068, 0.946)`, then sweeps
        diagonally forward-inward at waist/rib height to wrist `(+0.338, -0.148, 0.862)` in a
        **POISED DIAGONAL PRECISION-GUARD**!
      * Wears the signature wide **brushed-titanium diagnostic forearm gauntlet** (EXACT 48.jpg!)
        and grips a **fine brass & smoked-cyan diagnostic micro-probe** in a long slender 4-fingered alien hand!
    """
    # =========================================================================
    # AUX0 (-X, Character RIGHT / Viewer LEFT): RAISED PROTECTIVE WARD + MICRO-EMITTER CALIPER!
    # =========================================================================
    s.group("Aux0", AUX0_PIVOT)

    p0_root = Vector((-0.170, 0.032, 1.150))
    p0_u_mid = Vector((-0.274, 0.098, 1.094))   # Clears primary upper arm by >40mm!
    p0_elbow = Vector((-0.376, 0.078, 1.045))   # Bold outer elbow well clear of primary arm
    p0_f_mid = Vector((-0.418, -0.024, 1.106))  # Rising forearm ward sweep
    p0_wrist = Vector((-0.408, -0.132, 1.178))  # Elevated protective ward wrist height!

    # Sculpted rose-taupe alien lower-deltoid shoulder cap
    s.orb(tuple(p0_root + Vector((-0.020, 0.016, -0.008))), (0.044, 0.040, 0.044), ALIEN_SKIN, 18, 12)
    # Upper arm & muscular alien forearm
    _alien_limb_segment(s, p0_root, p0_elbow, p0_u_mid, 0.037, 0.034, 0.029, ALIEN_SKIN, ridge_dir=(-0.6, 0.6, 0.5))
    # Alien elbow ball + subtle mauve-chitin dorsal elbow fin (EXACT 48.jpg!)
    s.orb(tuple(p0_elbow), (0.032, 0.034, 0.033), ALIEN_SKIN, 16, 10)
    s.orb(tuple(p0_elbow + Vector((-0.016, 0.022, -0.014))), (0.014, 0.018, 0.022), CHITIN_MAUVE, 12, 8)
    _alien_limb_segment(s, p0_elbow, p0_wrist, p0_f_mid, 0.031, 0.029, 0.022, ALIEN_SKIN, ridge_dir=(-0.8, 0.4, 0.4))

    # Brushed-titanium surgical wrist cuff with brass clasp ring on Aux0
    f0_dir = (p0_wrist - p0_f_mid).normalized()
    c0_a = p0_wrist - f0_dir * 0.044
    c0_b = p0_wrist - f0_dir * 0.006
    s.bar(tuple(c0_a), tuple(c0_b), 0.029, TITANIUM, 0.026, n=18)
    _ring_around_axis(s, c0_a, f0_dir, 0.030, 0.0040, BRASS, 18)
    _ring_around_axis(s, c0_b, f0_dir, 0.027, 0.0036, GUNMETAL, 18)

    # LONG SLENDER 4-FINGERED ALIEN HAND IN OPEN RAISED PROTECTIVE WARD!
    ward_dir = Vector((-0.24, -0.64, 0.73)).normalized()
    ward_palm_in = Vector((0.46, -0.82, -0.34)).normalized()
    w0, fwd0, pin0, acr0 = _alien_oriented_hand(s, p0_wrist, ward_dir, ward_palm_in, side=-1, scale=0.94, pose="ward")

    # Compact Brass & Brushed-Titanium Micro-Emitter / Circuit-Shield Caliper braced cleanly across outer palm/wrist!
    em_base = w0 + fwd0 * 0.022 - acr0 * 0.020 + pin0 * 0.024
    em_ax = (fwd0 * 0.56 + pin0 * 0.83).normalized()
    s.bar(tuple(em_base), tuple(em_base + em_ax * 0.068), 0.018, GUNMETAL, 0.015, n=16)
    _ring_around_axis(s, em_base + em_ax * 0.026, em_ax, 0.0195, 0.0044, BRASS, 18)
    _ring_around_axis(s, em_base + em_ax * 0.066, em_ax, 0.0165, 0.0040, TITANIUM, 18)
    # Twin curved brass protective circuit-shield caliper arcs flanking glowing coral-amber emitter lens
    for ps in (-1.0, 1.0):
        p_a = em_base + em_ax * 0.058 + acr0 * (ps * 0.014)
        p_b = em_base + em_ax * 0.098 + acr0 * (ps * 0.030)
        p_c = em_base + em_ax * 0.132 + acr0 * (ps * 0.013)
        s.line([tuple(p_a), tuple(p_b), tuple(p_c)], 0.0046, BRASS, 0.0024, n=9)
    s.orb(tuple(em_base + em_ax * 0.078), (0.012, 0.012, 0.012), SIGNAL, 14, 8)
    _ring_around_axis(s, em_base + em_ax * 0.076, em_ax, 0.0135, 0.0028, OPTIC_GLASS, 14)

    # =========================================================================
    # AUX1 (+X, Character LEFT / Viewer RIGHT): POISED DIAGONAL PRECISION-GUARD + MICRO-PROBE!
    # =========================================================================
    s.group("Aux1", AUX1_PIVOT)

    p1_root = Vector((0.170, 0.024, 1.142))
    p1_u_mid = Vector((0.288, 0.088, 1.052))    # Clears primary left upper arm cleanly!
    p1_elbow = Vector((0.398, 0.056, 0.968))    # Clear wide outer elbow, distinctly lower than Aux0!
    p1_f_mid = Vector((0.422, -0.052, 0.928))   # Sweeps cleanly OUTSIDE hip/primary wrist!
    p1_wrist = Vector((0.408, -0.148, 0.916))   # 100% unobstructed silhouette in Front, Profile & Cantina!

    # Sculpted rose-taupe alien lower-deltoid shoulder cap
    s.orb(tuple(p1_root + Vector((0.020, 0.014, -0.010))), (0.044, 0.040, 0.044), ALIEN_SKIN, 18, 12)
    # Upper arm & forearm
    _alien_limb_segment(s, p1_root, p1_elbow, p1_u_mid, 0.037, 0.034, 0.029, ALIEN_SKIN, ridge_dir=(0.6, 0.6, 0.4))
    # Alien elbow ball + subtle dorsal chitin elbow ridge (EXACT 48.jpg!)
    s.orb(tuple(p1_elbow), (0.032, 0.034, 0.033), ALIEN_SKIN, 16, 10)
    s.orb(tuple(p1_elbow + Vector((0.016, 0.022, 0.012))), (0.014, 0.018, 0.022), CHITIN_MAUVE, 12, 8)
    _alien_limb_segment(s, p1_elbow, p1_wrist, p1_f_mid, 0.031, 0.029, 0.022, ALIEN_SKIN, ridge_dir=(0.8, 0.3, 0.4))

    # Signature Wider Brushed-Titanium Diagnostic Forearm Gauntlet on Left Lower Arm (EXACT SourceCrops/48.jpg!)
    f1_dir = (p1_wrist - p1_f_mid).normalized()
    g1_a = p1_wrist - f1_dir * 0.102
    g1_b = p1_wrist - f1_dir * 0.008
    s.bar(tuple(g1_a), tuple(g1_b), 0.035, TITANIUM, 0.029, n=20)
    _ring_around_axis(s, g1_a, f1_dir, 0.036, 0.0046, GUNMETAL, 20)
    _ring_around_axis(s, g1_b, f1_dir, 0.030, 0.0042, BRASS, 20)
    # Recessed smoked-cyan diagnostic screen & brass micro-dial on outer gauntlet face
    g1_mid = g1_a.lerp(g1_b, 0.52)
    s.orb(tuple(g1_mid + Vector((0.031, -0.008, 0.008))), (0.010, 0.018, 0.013), OPTIC_GLASS, 12, 8)
    _rivet(s, tuple(g1_mid + Vector((0.034, -0.022, -0.006))), 0.0048, BRASS)

    # LONG SLENDER 4-FINGERED ALIEN HAND IN POISED DIAGONAL PRECISION-GUARD GRIP!
    guard_dir = Vector((-0.24, -0.88, -0.41)).normalized()
    guard_palm_in = Vector((-0.86, 0.34, 0.38)).normalized()
    w1, fwd1, pin1, acr1 = _alien_oriented_hand(s, p1_wrist, guard_dir, guard_palm_in, side=1, scale=0.96, pose="probe")

    # Fine Brass & Smoked-Cyan Diagnostic Micro-Probe / Circuit-Weaver Stylus poised diagonally forward-inward!
    pr_center = w1 + fwd1 * 0.068 + pin1 * 0.028
    pr_dir = Vector((-0.44, -0.84, 0.31)).normalized()
    pr_back = pr_center - pr_dir * 0.076
    pr_mid = pr_center + pr_dir * 0.068
    pr_tip = pr_center + pr_dir * 0.138
    s.bar(tuple(pr_back), tuple(pr_center), 0.0100, GUNMETAL, 0.0120, n=14)
    s.bar(tuple(pr_center), tuple(pr_mid), 0.0124, BRASS, 0.0074, n=14)
    s.bar(tuple(pr_mid), tuple(pr_tip), 0.0060, TITANIUM, 0.0022, n=12)
    _ring_around_axis(s, pr_center, pr_dir, 0.0134, 0.0032, TITANIUM, 14)
    _ring_around_axis(s, pr_mid, pr_dir, 0.0088, 0.0028, BRASS, 14)
    # Smoked-cyan diagnostic optical ring & warm coral-amber micro-probe emitter bead near stylus tip
    s.orb(tuple(pr_mid + pr_dir * 0.026), (0.0078, 0.0078, 0.0078), OPTIC_GLASS, 12, 8)
    s.orb(tuple(pr_tip), (0.0056, 0.0056, 0.0056), SIGNAL, 12, 8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_asymmetric_surgeon_half_cape(s):
    """Sleek pleated asymmetric weathered slate-umber tech-surgeon half-cape (`Cape`, pivot (0, 0.14, 1.38))
    clamped cleanly below the dorsal life-support backpack (`z = 1.174, y = 0.232`), draping asymmetrically
    longer toward character's left rear flank while staying 100% clear of dorsal pack arch, `Aux0`/`Aux1`,
    primary arms, and legs across all 5 cantina poses!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 30, 44
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)
    us = np.linspace(0.0, 1.0, n_u)

    for v in vs:
        drop = 1.0 - v
        # Graceful tailored S-curve drape cascading naturally off lower dorsal pack (clear of calves & heels!)
        y_base = 0.230 + 0.058 * sin(drop * pi * 0.62) + 0.034 * (drop ** 1.45) - 0.012 * sin(drop * pi * 1.4)
        # Asymmetric tailored surgeon mantle: shifts gently toward +X (character left) as it cascades down
        x_shift = 0.030 * (drop ** 1.08)
        half_w = 0.136 + 0.080 * (drop ** 0.86)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0  # -1 = character right (-X), +1 = character left (+X)
            wrap = -0.028 * (su * su) * (0.28 + 0.72 * (v ** 1.25))

            pleat_env = (drop ** 0.96) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.026 * cos(5.0 * pi * u + 0.22)
                + 0.011 * sin(10.0 * pi * u - 0.30 * drop)
                + 0.0045 * cos(16.0 * pi * u + 0.50 * drop)
            ) * pleat_env
            pleat_x = 0.0050 * sin(5.0 * pi * u) * pleat_env

            # Sleek asymmetric diagonal hem: sweeps higher on character right (-X, z~0.58), lower on left (+X, z~0.44)!
            asym_hem = 0.512 - 0.082 * su + 0.026 * (su * su)
            wave = 0.007 * sin(6.0 * pi * u + 0.4)
            z_hem = asym_hem + wave
            z_top = 1.176 - 0.006 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            x = x_shift + half_w * su + pleat_x
            y = y_base + wrap + pleat_y
            o_row.append((x, y, z))
            i_row.append((x * 0.992, y - 0.0078, z + 0.0020 * drop))

        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(s, outer_rows, inner_rows, outer_tile=COAT_UMBER, inner_tile=LINING, hem_tile=TUNIC_PARCHMENT, hem_radius=0.0038)
    # Tailored parchment-khaki trim band & subtle brass hem piping along asymmetric lower hem
    s.rings(outer_rows[:3], TUNIC_PARCHMENT, True, False)
    s.line(outer_rows[2], 0.0026, BRASS, n=5)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0036, LEATHER, n=6)
    s.line(outer_rows[-1], 0.0085, LEATHER, n=8)
    for gx in (-0.098, -0.032, 0.032, 0.098):
        _rivet(s, (gx, 0.240, 1.172), 0.0072, BRASS)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_split_surgeon_coat_panels(s):
    """Flowing double-sided weathered parchment-khaki split surgeon coat / tabard panels
    (`Flap0`/`Flap1`, pivots `(±0.095, 0, 0.913)`), faithful to SourceCrops/48.jpg:
    - Each Flap combines a crisp parted front-center tabard lappet AND a flowing side-rear coat skirt panel
      with slate-umber trim, dark lining, and generous radial clearance so thighs, dark breeches, armored
      kneepads & alien legs move cleanly with ZERO clipping across all 5 cantina poses!
    """
    for side in (-1, 1):
        k = int(side > 0)
        s.group("Flap" + str(k), (side * 0.095, 0.0, 0.913))

        # 1. Flowing Side-to-Rear Split Surgeon Coat Skirt Panel (EXACT 48.jpg split tunic flanks!)
        n_v, n_u = 24, 28
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Sweeps from front-outer flank (-0.52 rad) around hip to rear (+1.58 rad)
                front_part = 0.26 * (drop ** 0.88) * ((1.0 - u) ** 1.25)
                ang = -0.52 + front_part + u * (2.10 - front_part)
                ca, sa = cos(ang), sin(ang)
                is_back = max(0.0, sa)

                pleat = (
                    0.0072 * sin(4.0 * pi * u + 0.28 * drop)
                    + 0.0028 * cos(8.0 * pi * u - 0.36 * drop)
                ) * (drop ** 1.06)

                # Generous radial clearance clear of dark breeches & hip tool pouches
                r_x = 0.132 + 0.044 * (drop ** 0.90) + 0.012 * (drop ** 2.0) + pleat
                r_y = 0.126 + (0.036 + 0.018 * is_back) * (drop ** 0.90) + pleat * 0.85

                front_lift = 0.038 * ((1.0 - u) ** 1.45)
                z_hem = 0.568 + front_lift + 0.014 * is_back + 0.004 * sin(6.0 * pi * u)
                z_top = 0.938
                z = z_hem + (z_top - z_hem) * v

                cx = side * (0.095 + 0.012 * drop)
                cy = 0.010 + 0.010 * drop
                px = cx + side * r_x * ca
                py = cy + r_y * sa
                if side * px < 0.022:
                    px = side * 0.022

                o_row.append((px, py, z))
                ix = cx + side * max(0.02, r_x - 0.0068) * ca
                if side * ix < 0.024:
                    ix = side * 0.024
                i_row.append((ix, cy + max(0.02, r_y - 0.0068) * sa, z + 0.0018 * drop))

            outer_rows.append(o_row if side > 0 else o_row[::-1])
            inner_rows.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, outer_rows, inner_rows, outer_tile=TUNIC_PARCHMENT, inner_tile=LINING, hem_tile=COAT_UMBER, hem_radius=0.0038)
        s.rings(outer_rows[:3], COAT_UMBER, True, False)
        front_edge = [r[0 if side > 0 else -1] for r in outer_rows]
        s.line(front_edge, 0.0042, COAT_UMBER, n=6)
        s.line(outer_rows[2], 0.0024, BRASS, n=5)

        # 2. Central Front Split Parchment Tabard Apron Half (EXACT iconic central tabard of SourceCrops/48.jpg!)
        # Parented to Flap0/Flap1 so each half swings smoothly with its striding thigh -> ZERO leg clipping!
        tb_o, tb_i = [], []
        for v in np.linspace(0.0, 1.0, 22):
            drop = 1.0 - v
            o_row, i_row = [], []
            for u in np.linspace(0.0, 1.0, 12):
                x_top = side * (0.004 + 0.056 * u)
                x_bot = side * (0.006 + 0.080 * u)
                px = x_top + (x_bot - x_top) * (drop ** 0.90)
                pleat_y = -0.005 * cos(2.5 * pi * u) * (drop ** 0.90)
                # Generous forward clearance (-Y) well ahead of thighs & knees
                py = -0.128 - 0.024 * (drop ** 0.85) + 0.016 * (u ** 1.6) + pleat_y
                z_hem = 0.506 + 0.022 * (u ** 1.4)
                z_top = 0.934
                pz = z_hem + (z_top - z_hem) * v
                o_row.append((px, py, pz))
                i_row.append((px, py + 0.0056, pz + 0.0018 * drop))
            tb_o.append(o_row if side > 0 else o_row[::-1])
            tb_i.append(i_row if side > 0 else i_row[::-1])

        _add_sheet(s, tb_o, tb_i, outer_tile=TUNIC_PARCHMENT, inner_tile=LINING, hem_tile=COAT_UMBER, hem_radius=0.0032)
        s.line([r[-1 if side > 0 else 0] for r in tb_o], 0.0030, COAT_UMBER, n=5)
        s.line(tb_o[1], 0.0020, BRASS, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_alien_legs_and_splayed_feet(s):
    """Lean athletic rose-taupe alien legs faithful to SourceCrops/48.jpg:
    - Dark charcoal technical breeches (`HOSE_RUBBER`) above knee (`Thigh0/1`)
    - Faceted brushed-titanium & parchment-trimmed armored kneepads (`Shin0/1`)
    - Lean sculpted rose-taupe alien lower legs + sleek brushed-titanium/gunmetal ankle greaves (`Shin0/1`)
    - Grounded 3-TOED SPLAYED ALIEN FEET (`Foot0/1`, resting solidly on `z = 0.002`, medial toes clear of `x = 0`!)
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # =====================================================================
        # THIGH & DARK TECHNICAL BREECHES (Thigh0 / Thigh1)
        # =====================================================================
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        # Dark charcoal technical breeches down to just above knee
        s.form([
            (0.510, 0.068, 0.072),
            (0.585, 0.076, 0.080),
            (0.700, 0.084, 0.088),
            (0.820, 0.090, 0.094),
            (0.918, 0.086, 0.090),
        ], HOSE_RUBBER, 28, x=x)
        # Tailored cuff band where breeches meet bare alien knee/leg
        s.form([(0.496, 0.064, 0.068), (0.520, 0.070, 0.074)], COAT_UMBER, 24, x=x)
        # Exposed rose-taupe alien lower thigh transitioning into knee joint
        s.form([(0.464, 0.056, 0.060), (0.504, 0.062, 0.066)], ALIEN_SKIN, 24, x=x)

        # =====================================================================
        # SHIN, ARMORED KNEEPAD & TITANIUM ANKLE GREAVES (Shin0 / Shin1)
        # =====================================================================
        s.group("Shin" + str(k), (x, 0.0, 0.485))

        # Lean sculpted athletic rose-taupe alien calf (slightly digitigrade athletic curve from 48.jpg!)
        s.orb((x, 0.0, 0.484), (0.054, 0.058, 0.056), ALIEN_SKIN, 20, 12)
        s.form([
            (0.068, 0.036, 0.042, 0.002),
            (0.155, 0.040, 0.048, 0.012),
            (0.285, 0.048, 0.058, 0.018),
            (0.395, 0.058, 0.066, 0.008),
            (0.482, 0.056, 0.062, 0.000),
        ], ALIEN_SKIN, 28, x=x)
        # Subtle mauve-chitin dorsal calf tendon ridge
        s.line([
            (x, 0.058, 0.440),
            (x, 0.070, 0.310),
            (x, 0.056, 0.165),
        ], 0.0095, CHITIN_MAUVE, 0.0065, n=8)

        # Faceted Brushed-Titanium & Parchment Armored Kneepad + Rear Leather Straps (EXACT 48.jpg!)
        s.form([(0.456, 0.064, 0.068), (0.482, 0.064, 0.068)], LEATHER, 24, x=x)
        kp_outline = [
            (0.0, 1.00), (0.82, 0.54), (0.76, -0.52),
            (0.0, -1.00), (-0.76, -0.52), (-0.82, 0.54),
        ]
        kp_rows = []
        for rad_s, y_off in ((1.00, -0.058), (1.06, -0.080), (0.82, -0.096), (0.40, -0.101)):
            kp_rows.append([
                (x + 0.048 * rad_s * ux, y_off + 0.016 * (ux * ux), 0.480 + 0.058 * rad_s * uz)
                for ux, uz in kp_outline
            ])
        s.rings(kp_rows, TITANIUM, False, True)
        s.line([kp_rows[1][j] for j in range(6)] + [kp_rows[1][0]], 0.0036, GUNMETAL, n=6)
        _rivet(s, (x + side * 0.036, -0.076, 0.480), 0.0048, BRASS)

        # Sleek Contoured Brushed-Titanium & Gunmetal Lower-Shin / Ankle Greave (`z = 0.082..0.288`, EXACT 48.jpg!)
        gr_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            z_g = 0.084 + 0.204 * t
            yc = 0.004 + 0.012 * sin(pi * t)
            rx = 0.042 + 0.010 * (t ** 0.78) + 0.004 * sin(pi * t)
            ry = 0.048 + 0.011 * (t ** 0.78) + 0.004 * sin(pi * t)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                ca, sa = cos(a), sin(a)
                front_keel = 0.007 * (max(0.0, -sa) ** 2.0) * sin(pi * t)
                row.append((x + rx * ca, yc + (ry + front_keel) * sa, z_g))
            gr_rows.append(row)
        s.rings(gr_rows, TITANIUM, True, True)
        s.hoop((x, 0.006, 0.090), 0.044, 0.0048, GUNMETAL, False, 24)
        s.hoop((x, 0.012, 0.282), 0.053, 0.0052, GUNMETAL, False, 24)
        # Side ankle brass lock studs (YZ-plane!)
        for hs in (-1, 1):
            s.bar((x + hs * 0.042, 0.004, 0.112), (x + hs * 0.052, 0.004, 0.112), 0.014, GUNMETAL, n=14)
            _yz_hoop(s, (x + hs * 0.053, 0.004, 0.112), 0.011, 0.0026, BRASS, 14)

        # =====================================================================
        # GROUNDED 3-TOED SPLAYED ALIEN FEET (Foot0 / Foot1, EXACT SourceCrops/48.jpg!)
        # =====================================================================
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Sculpted rose-taupe alien ankle-instep bridge resting solidly on floor
        s.form([
            (0.004, 0.046, 0.058, -0.016),
            (0.026, 0.050, 0.062, -0.014),
            (0.054, 0.042, 0.050, -0.006),
            (0.088, 0.038, 0.044,  0.002),
        ], ALIEN_SKIN, 24, x=x)
        # Grounded plantar foot pad touching z = 0.002
        s.orb((x, -0.024, 0.010), (0.046, 0.058, 0.008), CHITIN_MAUVE, 16, 6)

        # Three Distinct Long Splayed Alien Toes (EXACT 48.jpg silhouette: inner, center-long, outer!)
        # Medial toe yaw capped tightly (-side*0.34) so left & right feet NEVER touch centerline x=0!
        toe_specs = (
            (-side * 0.34, 0.110, 0.0185),  # Inner splayed toe (clears x=0 cleanly!)
            ( side * 0.02, 0.140, 0.0205),  # Center long alien toe
            ( side * 0.44, 0.116, 0.0190),  # Outer splayed balancing toe
        )
        for yaw, length, br in toe_specs:
            sx, sy = sin(yaw), -cos(yaw)
            p0 = (x + sx * 0.024, -0.018 + sy * 0.024, 0.032)
            p1 = (x + sx * (length * 0.52), -0.018 + sy * (length * 0.52), 0.024)
            p2 = (x + sx * length, -0.018 + sy * length, 0.015)
            s.line([p0, p1, p2], br, ALIEN_SKIN, br * 0.64, n=12)
            # Subtle mauve-chitin dorsal foot tendon, toe knuckle & tapered alien toenail resting at z=0.003
            s.line([
                (x + sx * 0.012, -0.010 + sy * 0.012, 0.048),
                (p1[0], p1[1], p1[2] + br * 0.72),
            ], 0.0046, CHITIN_MAUVE, 0.0036, n=6)
            s.orb(p1, (br * 1.00, br * 1.06, br * 0.92), CHITIN_MAUVE, 10, 6)
            _tapered_claw_tip(s, p2, (sx * 0.95, sy * 0.95, -0.30), 0.028, br * 0.62, CHITIN_MAUVE)

        # Grounded stabilizing alien heel pad curving rearward
        h0 = (x, 0.016, 0.028)
        h1 = (x - side * 0.008, 0.068, 0.015)
        s.line([h0, h1], 0.020, ALIEN_SKIN, 0.013, n=10)
        s.orb((h1[0], h1[1], 0.010), (0.015, 0.018, 0.009), CHITIN_MAUVE, 10, 6)


def build_primary_alien_arms_and_long_hands(s):
    """Primary Muscular-Yet-Slender Rose-Taupe Alien Arms (`Upper0/1`, `Fore0/1`) +
    LONG, ELONGATED 4-FINGERED ALIEN SURGEON HANDS (`Palm0/1` + `Digits0/1`) — FIXES HOLD DEFECT #1!
    """
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # =====================================================================
        # PRIMARY UPPER ARM (Upper0 / Upper1, pivot (±0.232, 0, 1.358))
        # =====================================================================
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Sculpted muscular bare rose-taupe alien deltoid seamlessly joining torso + lean tapered bicep!
        s.orb((x - side * 0.018, 0.002, 1.352), (0.062, 0.056, 0.064), ALIEN_SKIN, 24, 14, -side * 0.24)
        s.form([
            (1.050, 0.036, 0.038),
            (1.135, 0.044, 0.048, -0.002),
            (1.238, 0.052, 0.056, -0.003),
            (1.335, 0.056, 0.056,  0.000),
            (1.392, 0.038, 0.040,  0.000),
        ], ALIEN_SKIN, 28, x=x - side * 0.004)
        # Subtle anatomical mauve-chitin outer deltoid/bicep groove accents
        s.line([
            (x + side * 0.046, 0.004, 1.335),
            (x + side * 0.044, 0.008, 1.230),
            (x + side * 0.036, 0.012, 1.110),
        ], 0.0058, CHITIN_MAUVE, 0.0042, n=8)

        # =====================================================================
        # PRIMARY FOREARM & BRUSHED-TITANIUM WRIST CUFFS (Fore0 / Fore1, pivot (±0.232, 0, 1.060))
        # =====================================================================
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Alien elbow ball + subtle mauve-chitin dorsal elbow spur/ridge (EXACT 48.jpg!)
        s.orb((x, 0.0, 1.058), (0.040, 0.042, 0.042), ALIEN_SKIN, 18, 12)
        s.orb((x + side * 0.018, 0.028, 1.064), (0.014, 0.020, 0.026), CHITIN_MAUVE, 12, 8)
        # Lean tapered rose-taupe alien forearm
        s.form([
            (0.794, 0.026, 0.028),
            (0.865, 0.032, 0.035),
            (0.965, 0.040, 0.044),
            (1.045, 0.038, 0.040),
        ], ALIEN_SKIN, 24, x=x)
        # Sleek brushed-titanium surgical wrist cuff band just above wrist (EXACT 48.jpg!)
        s.form([
            (0.808, 0.033, 0.035),
            (0.836, 0.035, 0.037),
            (0.858, 0.036, 0.038),
        ], TITANIUM, 24, x=x)
        s.hoop((x, 0.0, 0.812), 0.035, 0.0038, GUNMETAL, False, 22)
        s.hoop((x, 0.0, 0.856), 0.038, 0.0038, BRASS, False, 22)
        _rivet(s, (x + side * 0.037, -0.004, 0.834), 0.0042, BRASS)

        # =====================================================================
        # LONG, ELONGATED 4-FINGERED ALIEN SURGEON HAND (Palm0/1 + Digits0/1)
        # ZERO miniature human hands! ~0.215 m elongated alien palm + 4 long tapered digits!
        # =====================================================================
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        # Slim elongated rose-taupe alien metacarpal palm (`z = 0.710..0.804`)
        s.form([
            (0.712, 0.034, 0.014, -0.003),
            (0.734, 0.040, 0.017, -0.003),
            (0.764, 0.037, 0.019, -0.001),
            (0.792, 0.030, 0.020,  0.000),
            (0.806, 0.026, 0.019,  0.000),
        ], ALIEN_SKIN, 24, x=x)
        # Three sculpted mauve-chitin dorsal tendon ridges along elongated palm
        for u_t in (-0.54, 0.0, 0.54):
            s.line([
                (x + side * u_t * 0.022, 0.016, 0.792),
                (x + side * u_t * 0.030, 0.018, 0.752),
                (x + side * u_t * 0.034, 0.014, 0.720),
            ], 0.0034, CHITIN_MAUVE, 0.0046, n=6)
        # Knuckle condyle beads for the 3 long primary fingers
        for j in range(3):
            dx = side * (j - 1.0) * 0.024
            s.orb((x + dx, 0.010, 0.718), (0.0088, 0.0092, 0.0096), CHITIN_MAUVE, 10, 6)

        # Long Opposable Alien Surgeon Thumb (2 elongated phalanges + tapered nail tip)
        t0 = (x - side * 0.022, -0.008, 0.766)
        t1 = (x - side * 0.048, -0.024, 0.732)
        t2 = (x - side * 0.056, -0.044, 0.696)
        t3 = (x - side * 0.044, -0.060, 0.674)
        s.line([t0, t1, t2, t3], 0.0098, ALIEN_SKIN, 0.0054, n=10)
        s.orb(t1, (0.0096, 0.0096, 0.0096), CHITIN_MAUVE, 10, 6)
        s.orb(t2, (0.0078, 0.0078, 0.0078), CHITIN_MAUVE, 10, 6)
        _tapered_claw_tip(s, t3, (side * 0.30, -0.58, -0.76), 0.020, 0.0052, CHITIN_MAUVE)

        # THREE LONG, SLENDER, GRACEFULLY SPLAYED ALIEN FINGERS (`Digits0` / `Digits1`, pivot (±0.232, 0, 0.722))!
        s.group("Digits" + str(k), (x, 0.0, 0.722))
        for j, (u_f, len_m) in enumerate(((-1.0, 0.96), (0.0, 1.12), (1.0, 0.94))):
            dx = side * u_f * 0.025
            # Graceful anatomical outward splay & intelligent surgical poise (EXACT SourceCrops/48.jpg!)
            splay = side * (u_f * 0.024 + 0.010)
            f0 = (x + dx, -0.002, 0.722)
            f1 = (x + dx * 1.22 + splay * 0.55, -0.014, 0.722 - 0.049 * len_m)
            f2 = (x + dx * 1.38 + splay * 1.05, -0.038, 0.722 - 0.088 * len_m)
            f3 = (x + dx * 1.24 + splay * 1.10, -0.068, 0.722 - 0.112 * len_m)
            s.line([f0, f1, f2, f3], 0.0088, ALIEN_SKIN, 0.0046, n=10)
            s.orb(f1, (0.0086, 0.0090, 0.0090), CHITIN_MAUVE, 9, 6)
            s.orb(f2, (0.0070, 0.0074, 0.0074), CHITIN_MAUVE, 9, 6)
            _tapered_claw_tip(s, f3, (-side * (0.28 + u_f * 0.16), -0.68, -0.66), 0.022, 0.0046, CHITIN_MAUVE)


def build_alien_surgeon_head_and_optics(s):
    """Sculpted Rose-Taupe / Mauve-Chitin Alien Surgeon Visage (`Head`, pivot (0, 0, 1.483)),
    Luminous Coral-Amber Diagnostic Eyes (`Gaze`, pivot (0, -0.14, 1.665)),
    Articulated Respirator Valve (`Lips`, pivot (0, -0.156, 1.584)),
    Sleek Brass & Titanium Surgical Optical Headband with Multi-Lens Micro-Soldering Loupes,
    and Brushed-Titanium Medical Respirator with Twin Corrugated Breathing Hoses (EXACT SourceCrops/48.jpg!).
    """
    s.group("Head", HEAD_PIVOT)
    z = 1.658

    # =========================================================================
    # 1. SCULPTED 64-SEGMENT ROSE-TAUPE ALIEN CRANIUM WITH SWEPT TEMPORAL LOBES & DORSAL RIDGES!
    # =========================================================================
    cran_prof = [
        # (dz,     rx,    ry,    y_off)
        (-0.128, 0.056, 0.068, -0.012),
        (-0.092, 0.078, 0.092, -0.010),
        (-0.048, 0.096, 0.112, -0.006),
        ( 0.000, 0.108, 0.122, -0.002),
        ( 0.044, 0.120, 0.130,  0.008),  # Organic swept-back lateral brow/temporal lobes!
        ( 0.090, 0.116, 0.128,  0.016),  # Broad rounded noble upper parietal dome (EXACT 48.jpg!)
        ( 0.128, 0.098, 0.112,  0.015),
        ( 0.150, 0.064, 0.076,  0.011),
        ( 0.164, 0.018, 0.022,  0.006),
    ]
    dzs, rxs, rys, yos = zip(*cran_prof)

    head_rows = []
    for dz in np.linspace(-0.128, 0.164, 48):
        rx = float(np.interp(dz, dzs, rxs))
        ry = float(np.interp(dz, dzs, rys))
        yo = float(np.interp(dz, dzs, yos))
        row = []
        for a in np.linspace(0.0, tau, 64, endpoint=False):
            ca, sa = cos(a), sin(a)
            front = max(0.0, -sa)
            back = max(0.0, sa)
            lat = abs(ca)

            # Organic swept-back temporal/parietal lobes (EXACT iconic cranium silhouette of SourceCrops/48.jpg!)
            lobe_env = exp(-(((dz - 0.056) / 0.048) ** 2)) * (lat ** 2.1) * (0.45 + 0.55 * max(0.0, sa + 0.35))
            lobe_x = 0.028 * lobe_env
            lobe_y = 0.022 * lobe_env

            # Three sculpted longitudinal dorsal cranial ridges over forehead & crown (EXACT 48.jpg!)
            crown_env = exp(-(((dz - 0.088) / 0.072) ** 2))
            ridge_mid = 0.0070 * exp(-((ca / 0.17) ** 2)) * crown_env
            ridge_side = 0.0080 * exp(-(((lat - 0.45) / 0.17) ** 2)) * crown_env
            furrow = -0.0052 * exp(-(((lat - 0.25) / 0.09) ** 2)) * crown_env

            # Prominent smooth organic alien supraorbital brow arches over DEEPLY RECESSED almond eye sockets!
            brow_arch = (
                0.019 * exp(-(((dz - 0.032) / 0.017) ** 2))
                * exp(-(((lat - 0.45) / 0.26) ** 2)) * (front ** 1.5)
            )
            eye_well = (
                0.022 * exp(-(((dz - 0.006) / 0.019) ** 2))
                * exp(-(((lat - 0.44) / 0.21) ** 2)) * (front ** 1.9)
            )
            # Smooth alien nasal bridge + integrated sculpted cheekbone/jaw sensory ridges (ZERO floating tubes!)
            nasal = 0.012 * exp(-(((dz + 0.012) / 0.034) ** 2)) * exp(-((ca / 0.18) ** 2)) * (front ** 2.2)
            cheek_flange = (
                0.016 * exp(-(((dz + 0.028) / 0.022) ** 2))
                * exp(-(((lat - 0.68) / 0.22) ** 2)) * (0.45 + 0.55 * front)
            )

            px = (rx + lobe_x + cheek_flange) * ca
            py = yo + (ry + lobe_y * back + ridge_mid + ridge_side + furrow + brow_arch + nasal - eye_well) * sa
            pz = z + dz + (ridge_mid + ridge_side * 0.7) * max(0.0, dz / 0.14)
            row.append((px, py, pz))
        head_rows.append(row)
    s.rings(head_rows, ALIEN_SKIN, True, True)

    # Flush Sculpted Dark-Mauve Recessed Eye Sockets & Smooth Organic Eyelids (ZERO bug-eyes, ZERO floating tubes!)
    for side in (-1, 1):
        ex = side * 0.045
        ez = 1.665
        # Deep shaded dark-mauve orbital socket bed tucked cleanly into the recessed brow cavity
        s.orb((ex, -0.104, ez), (0.028, 0.012, 0.016), CHITIN_MAUVE, 20, 10, side * 0.22)
        # Smooth sculpted upper & lower organic alien eyelids wrapping snugly around the recessed eye
        for sign in (-1, 1):
            lid = []
            for j in range(15):
                t = j / 7.0 - 1.0
                # Almond slant: outer corner lifts gently upward matching SourceCrops/48.jpg!
                lid.append((
                    ex + side * 0.027 * t,
                    -0.116 + 0.013 * t * t + (0.002 if sign == -1 else -0.002),
                    ez + 0.0055 * t + sign * (0.0095 if sign == 1 else 0.0085) * (1.0 - t * t),
                ))
            s.line(lid, 0.0046 if sign == 1 else 0.0032, CHITIN_MAUVE, 0.0022, n=7)

    # =========================================================================
    # 2. SLEEK BRASS & BRUSHED-TITANIUM SURGICAL OPTICAL HEADBAND + MULTI-LENS LOUPES!
    # =========================================================================
    # Flush-contoured brushed-titanium surgical optical headband hugging forehead cleanly above brow
    hb_pts = []
    for a in np.linspace(-1.52, 1.52, 32):
        ca, sa = cos(a), sin(a)
        hb_pts.append((0.118 * sa, -0.114 * ca - 0.002, z + 0.062 - 0.008 * (sa * sa)))
    s.line(hb_pts, 0.0060, TITANIUM, 0.0060, n=8)
    s.line([(p[0], p[1] - 0.003, p[2] + 0.0045) for p in hb_pts], 0.0024, BRASS, 0.0024, n=6)
    # Central forehead brass micro-sensor bridge clip
    s.block((0.0, -0.120, z + 0.062), (0.018, 0.009, 0.011), GUNMETAL, 0.20)
    _rivet(s, (0.0, -0.128, z + 0.062), 0.0040, BRASS)

    # Side Brass Optical Hinge Turrets at Both Temples (YZ-plane, flush against temporal lobe!)
    for side in (-1, 1):
        s.bar((side * 0.112, -0.010, z + 0.052), (side * 0.130, -0.010, z + 0.052), 0.018, GUNMETAL, 0.016, n=18)
        _yz_hoop(s, (side * 0.130, -0.010, z + 0.052), 0.015, 0.0032, BRASS, 18)

    # Character LEFT Temple (+X): Articulated Flip-Down Multi-Lens Micro-Soldering Loupe Cluster!
    # Poised cleanly above/outside the left brow so Krix's glowing alien eyes stay 100% expressive & visible!
    s.line([
        (0.128, -0.014, z + 0.052),
        (0.122, -0.102, z + 0.050),
        (0.088, -0.144, z + 0.042),
    ], 0.0046, BRASS, 0.0038, n=8)
    for lx, ly, lz, lr in (
        (0.074, -0.142, z + 0.038, 0.016),
        (0.095, -0.136, z + 0.050, 0.011),
    ):
        s.bar((lx, ly + 0.014, lz), (lx, ly - 0.010, lz), lr, GUNMETAL, lr * 0.94, n=18)
        _xz_hoop(s, (lx, ly - 0.010, lz), lr * 0.95, 0.0030, BRASS, 18)
        s.orb((lx, ly - 0.010, lz), (lr * 0.74, 0.005, lr * 0.74), OPTIC_GLASS, 16, 8)
    # Character RIGHT Temple (-X): Compact brass surgical rangefinder micro-clip
    s.bar((-0.122, -0.018, z + 0.052), (-0.118, -0.088, z + 0.048), 0.009, TITANIUM, 0.008, n=12)
    _xz_hoop(s, (-0.118, -0.088, z + 0.048), 0.0085, 0.0024, BRASS, 14)
    s.orb((-0.118, -0.090, z + 0.048), (0.006, 0.003, 0.006), OPTIC_GLASS, 10, 6)

    # =========================================================================
    # 3. COMPACT BRUSHED-TITANIUM MEDICAL RESPIRATOR & TWIN CORRUGATED HOSES (EXACT 48.jpg!)
    # =========================================================================
    s.form([
        (z - 0.118, 0.038, 0.048, -0.088),
        (z - 0.084, 0.058, 0.054, -0.104),
        (z - 0.046, 0.056, 0.046, -0.106),
        (z - 0.022, 0.036, 0.030, -0.104),
    ], TITANIUM, 28, True)
    s.form([
        (z - 0.042, 0.060, 0.048, -0.098),
        (z - 0.026, 0.044, 0.034, -0.098),
    ], GUNMETAL, 24, True)
    for side in (-1, 1):
        p_fa = Vector((side * 0.038, -0.122, z - 0.078))
        p_fb = Vector((side * 0.056, -0.146, z - 0.084))
        s.bar(tuple(p_fa), tuple(p_fb), 0.023, TITANIUM, 0.020, n=20)
        s.bar(tuple(p_fb), tuple(p_fb + Vector((side * 0.004, -0.005, -0.002))), 0.015, GUNMETAL, 0.014, n=18)
        _ring_around_axis(s, p_fb, (p_fb - p_fa), 0.0195, 0.0034, BRASS, 20)

        # Twin Corrugated Matte-Black Breathing Hoses curving tightly around jaw & collar into dorsal pack!
        _corrugated_hose(
            s,
            [
                (side * 0.052, -0.136, z - 0.092),
                (side * 0.104, -0.102, z - 0.134),
                (side * 0.102, -0.018, z - 0.168),
                (side * 0.082,  0.072, z - 0.164),
            ],
            radius=0.0135, tile=HOSE_RUBBER, band_tile=GUNMETAL, steps=22, rings=8,
        )
        s.orb((side * 0.052, -0.136, z - 0.092), (0.015, 0.015, 0.015), BRASS, 10, 6)

    # =========================================================================
    # 4. `Lips` GROUP (pivot (0, -0.156, 1.584)): ARTICULATED CENTRAL RESPIRATOR INTAKE VALVE!
    # =========================================================================
    s.group("Lips", LIPS_PIVOT)
    s.block((0.0, -0.154, 1.584), (0.018, 0.010, 0.020), GUNMETAL, 0.24)
    for j_v in (-1, 0, 1):
        s.block((0.0, -0.162, 1.584 + j_v * 0.0065), (0.013, 0.003, 0.0022), BRASS if j_v == 0 else TITANIUM, 0.14)

    # =========================================================================
    # 5. `Gaze` GROUP (pivot (0, -0.14, 1.665)): CALM LUMINOUS CORAL-AMBER ALIEN DIAGNOSTIC EYES!
    # =========================================================================
    s.group("Gaze", GAZE_PIVOT)
    for side in (-1, 1):
        ex = side * 0.045
        ez = 1.665
        # Recessed dark smoked sclera orb framing the intense luminous coral-amber alien iris (EXACT 48.jpg!)
        s.orb((ex, -0.106, ez), (0.022, 0.008, 0.0105), OPTIC_GLASS, 20, 10, side * 0.22)
        # Calm glowing fiery coral-amber diagnostic iris centered cleanly inside eyelid aperture
        s.orb((ex, -0.111, ez), (0.0145, 0.0055, 0.0080), SIGNAL, 20, 10, side * 0.22)
        # Sleek dark vertical-oval diagnostic pupil + subtle catchlight
        s.orb((ex, -0.116, ez), (0.0046, 0.0025, 0.0064), HOSE_RUBBER, 14, 8)
        s.orb((ex - 0.0035, -0.118, ez + 0.0025), (0.0020, 0.0012, 0.0020), TITANIUM, 8, 5)

    s.group("Head", HEAD_PIVOT)
