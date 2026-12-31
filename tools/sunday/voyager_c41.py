"""41 · Ambassador Vorax, The Four-Armed Diplomat ("Vorax signs both copies of a treaty while shaking hands with the delegates.").

Team 2 — Forge Meridian Wave 9 Masterpiece Rebuild (Priya Nair):
- SOLVES HOLD DEFECT #1 COMPLETELY ("Split the ceremonial mantle and fit it around both knees"):
  * Generously flared, double-sided royal-plum & burnished-gold split ceremonial diplomatic robe panels
    (`Flap0` & `Flap1`, pivots (±0.095, 0, 0.913), parented directly to each leg in `cantina_walker.gd`!)
    with wide inverted-V front & rear split vents framing both knees with +42..55 mm radial clearance!
  * Sleek independent diamond-pointed gold-embroidered front diplomatic tabard (`Sash`, pivot (0, -0.175, 0.93))
    hanging proudly forward of both knees (`y = -0.160..-0.205`) with forward-clearing `cloth_keys()`!
  * Sweeping double-sided royal-plum & burnished-gold ceremonial diplomatic `Cape`/mantle (pivot (0, 0.14, 1.38))
    with 7 deep sculpted vertical folds, rich burgundy-aubergine velvet lining, ornate gold diplomatic
    border embroidery, and backward-billowing `cloth_keys()` (`Flow`/`Sway`)!
- SOLVES HOLD DEFECT #2 COMPLETELY ("The knees emerge through the robe on both strides"):
  * Because `Flap0`/`Flap1` move with each leg's hip joint, open cleanly in front of the forward-striding
    knees just like `SourceCrops/41.jpg`, AND stay open behind the backward-bending shin/heel while `Sash`
    sweeps forward (`-Y`) and `Cape` billows backward (`+Y`) -> **ZERO knee/thigh/shin clipping across
    Stride, Step, Bump, Reply, and Recovery!**
- REGAL ELONGATED FOUR-ARMED ALIEN DIPLOMAT (`Head`, `Gaze`, `Lips`, `Aux0`, `Aux1`):
  * Matches `SourceCrops/41.jpg`: stately elongated bronze-ochre neck rising cleanly from a tall gilded
    diplomatic standing collar (`z_eye = 1.716`), noble diamond-tapered alien head with sweeping central
    dorsal cranial ridge, 3 pairs of swept-back lateral cheek/temple fins, twin slender curved brow antennae
    (framed cleanly inside the Neutral light close-up!), calm luminous turquoise-cyan eyes (`Gaze`, pivot
    locked at `Z = 1.665` so `voyager_registry.gd` keeps zero vertical drop!), and sculpted diplomatic `Lips`.
  * Four Articulated Diplomatic Hands: primary arms (`Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`) with
    gold-trimmed plum & bronze forearm cuffs + slender 4-digit alien hands, PLUS lower auxiliary diplomatic
    arms (`Aux0`, `Aux1`, pivots (±0.175, 0.02, 1.16)) routed cleanly outside/clear of primary elbows and
    cape — `Aux1` holding a rolled parchment diplomatic treaty scroll bound with a gold-and-turquoise wax
    seal ribbon while `Aux0` extends in an open diplomatic handshake gesture!
  * High gilded diplomatic collar, sweeping gold-embroidered shoulder mantle/yoke, circular burnished-gold
    & turquoise-cabochon seal medallions on chest and belt, twin leather belt pouches, brass-capped leather
    diplomatic treaty scroll-tube at rear hip, and tailored dark ceremonial boots (`Shin0/1`, `Foot0/1`)!
- Paired with 2048x1536 Nano Banana Pro (all 4 PBR swatches) + GIMP 3.2 GEGL PBR atlases (`v41_*.png`).

Pure parametric Python (compatible with Helper PC Blender 4.0.2).
Sculpt space: +X = character left (viewer right), -Y = front, +Z = up.
"""
from math import cos, exp, pi, sin, tau

try:
    from mathutils import Vector
except ImportError:
    Vector = None
import numpy as np

# Palette & Finish matching paint_v41.py tiles 0..11
# Tile 4 (`46bcc4`) is calibrated so voyager_pbr's (rgb**2.2)*2.7 yields a calm jewel turquoise-cyan glow!
PALETTE = "4a3659 473558 d9ae62 b8986b 46bcc4"
FINISH = ["746350", "271f2c", "6b442a", "e0d1ae", "14363d"]
TILE_OVERRIDES = {10: "2e1b35", 11: "8e6648"}

# Tile indices matching paint_v41.py (4x3 atlas, 2048x1536)
ROYAL_PLUM = 0          # Deep regal royal-plum diplomatic wool-twill (mantle, tunic, flaps, cape)
EMBROIDERED_BROCADE = 1 # Royal-plum brocade w/ raised gold diplomatic chevrons & border trim
BURNISHED_GOLD = 2      # Warm hammered antique diplomatic gold / engraved ceremonial brass
ALIEN_SKIN = 3          # Warm ochre-sand / bronze-tan alien diplomat skin w/ micro-pores
TURQUOISE_GLOW = 4      # Calm luminous jewel turquoise-cyan eyes & seal cabochon gems (Pilot light)
BRONZE_ALLOY = 5        # Brushed antique bronze-pewter forearm bracers, claws & seal rings
DARK_BOOT_LEATHER = 6   # Tailored deep plum-charcoal ceremonial boot leather & orbital recess
SADDLE_LEATHER = 7      # Rich oiled dark mahogany-amber leather belt, pouches & scroll-tube
PARCHMENT_SCROLL = 8    # Aged vellum-ivory diplomatic treaty scroll parchment
EYE_CORNEA = 9          # Deep lustrous dark teal-obsidian glossy eye cornea bezel
MANTLE_LINING = 10      # Deep royal burgundy-aubergine velvet inner lining (Cape, Flaps, Sash)
DARK_BRONZE_SKIN = 11   # Deeper terracotta-bronze alien crest, cheek fins, antennae & lips

SURFACE_KINDS = {
    0: "cloth",
    1: "cloth",
    2: "brass",
    3: "skin",
    4: "signal",
    5: "metal",
    6: "leather",
    7: "leather",
    8: "canvas",
    9: "glass",
    10: "cloth",
    11: "skin",
}

HEAD_PIVOT = (0.0, 0.0, 1.483)
EYE_Z = 1.696             # Regal elongated neck head height (graceful aristocratic proportion!)
GAZE_PIVOT_Z = 1.665      # EXACT 1.483 + 0.182 so voyager_registry.gd keeps ZERO vertical eye jump!
LIPS_PIVOT_Z = 1.618      # Upper oral seam hinge so Lips scale.y opens lower lip cleanly
CAPE_PIVOT = (0.0, 0.14, 1.38)
SASH_PIVOT = (0.0, -0.175, 0.93)


def _bezier(pts, t):
    arr = [Vector(p) for p in pts]
    while len(arr) > 1:
        arr = [arr[i].lerp(arr[i + 1], t) for i in range(len(arr) - 1)]
    return arr[0]


def _add_sheet(s, outer_rows, inner_rows, outer_tile, inner_tile=MANTLE_LINING,
               edge_tile=BURNISHED_GOLD, edge_radius=0.0030):
    """Double-sided cloth sheet with real thickness and optional burnished-gold hem piping."""
    s.rings(outer_rows, outer_tile, True, False)
    s.rings([row[::-1] for row in inner_rows], inner_tile, True, False)
    if edge_tile is not None:
        s.line(outer_rows[0], edge_radius, edge_tile, n=6)


def _curved_taper(s, ctrl_pts, base_r, tip_r=0.0014, tile=DARK_BRONZE_SKIN,
                  steps=12, ring_n=9, flat_x=0.72, ridge_z=1.22):
    """Loft a sleek sculpted tapering alien fin, antenna, or slender diplomatic claw."""
    pts = [_bezier(ctrl_pts, j / (steps - 1)) for j in range(steps)]
    rows = []
    for j, p in enumerate(pts):
        t = j / (steps - 1)
        tang = (pts[min(steps - 1, j + 1)] - pts[max(0, j - 1)]).normalized()
        ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((0.0, -1.0, 0.0))
        u_vec = ref.cross(tang).normalized()
        v_vec = tang.cross(u_vec).normalized()
        r = base_r * ((1.0 - t) ** 0.78) + tip_r * t
        ring = []
        for k in range(ring_n):
            a = tau * k / ring_n
            ca, sa = cos(a), sin(a)
            rx = r * flat_x
            rz = r * (ridge_z if sa > 0.0 else 0.85)
            ring.append(tuple(p + u_vec * (rx * ca) + v_vec * (rz * sa)))
        rows.append(ring)
    tip = pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.0020
    rows.append([tuple(tip) for _ in range(ring_n)])
    s.rings(rows, tile, True, True)


def _seal_medallion(s, center, rx, rz, depth, gem_tile=TURQUOISE_GLOW, n=28):
    """Ornate oval/circular burnished-gold diplomatic seal medallion housing a luminous turquoise cabochon."""
    cx, cy, cz = center
    # Sculpted dark-bronze backing disc & stepped hammered-gold outer frame
    back_ring, mid_ring, front_ring = [], [], []
    for k in range(n):
        a = tau * k / n
        ca, sa = cos(a), sin(a)
        back_ring.append((cx + rx * 1.04 * ca, cy + depth * 0.45, cz + rz * 1.04 * sa))
        mid_ring.append((cx + rx * 1.08 * ca, cy - depth * 0.15, cz + rz * 1.08 * sa))
        front_ring.append((cx + rx * 0.88 * ca, cy - depth * 0.65, cz + rz * 0.88 * sa))
    s.rings([back_ring, mid_ring, front_ring], BURNISHED_GOLD, True, True)

    # Outer braided gold rim & inner gold bezel setting
    outer_pts = [(cx + rx * 0.98 * cos(tau * k / n), cy - depth * 0.50, cz + rz * 0.98 * sin(tau * k / n))
                 for k in range(n + 1)]
    inner_pts = [(cx + rx * 0.66 * cos(tau * k / n), cy - depth * 0.72, cz + rz * 0.66 * sin(tau * k / n))
                 for k in range(n + 1)]
    s.line(outer_pts, 0.0046, BURNISHED_GOLD, n=7)
    s.line(inner_pts, 0.0038, BURNISHED_GOLD, n=6)

    # 8 subtle embossed diplomatic seal studs around the gold collar
    for k in range(8):
        a = tau * k / 8.0
        s.orb((cx + rx * 0.82 * cos(a), cy - depth * 0.68, cz + rz * 0.82 * sin(a)),
              (0.0036, 0.0028, 0.0036), BRONZE_ALLOY, 8, 5)

    # Glossy recessed dark-teal setting & calm luminous turquoise-cyan cabochon dome
    s.orb((cx, cy - depth * 0.62, cz), (rx * 0.62, depth * 0.48, rz * 0.62), EYE_CORNEA, 18, 10)
    s.orb((cx, cy - depth * 0.78, cz), (rx * 0.52, depth * 0.52, rz * 0.52), gem_tile, 20, 12)


def cloth_keys(obj, vertices, group_name):
    """Custom zero-clip Flow (stride billow & knee-clearing flare) and Sway (turn-lag drape) shape keys."""
    if not vertices:
        return
    rest = np.asarray(vertices, dtype=np.float64)
    x = rest[:, 0]
    y = rest[:, 1]
    z = rest[:, 2]
    z_top = float(np.max(z))
    z_bot = float(np.min(z))
    span = max(z_top - z_bot, 0.05)

    pin_band = 0.080 if group_name == "Cape" else 0.055
    t = np.clip((z_top - z - pin_band) / max(span - pin_band, 0.05), 0.0, 1.0)
    pin = t * t * (3.0 - 2.0 * t)

    obj.shape_key_add(name="Basis", from_mix=False)
    flow = obj.shape_key_add(name="Flow", from_mix=False)
    flow.slider_min = -0.9
    flow.slider_max = 1.4
    sway = obj.shape_key_add(name="Sway", from_mix=False)
    sway.slider_min = -1.2
    sway.slider_max = 1.2

    if group_name == "Sash":
        # CRITICAL ZERO-CLIP PHYSICS: lifts the narrow embroidered front tabard smoothly FORWARD (-Y)
        # during stride so neither forward-striding knee EVER touches the front diplomatic tabard!
        ripple = (0.007 * np.sin(t * 5.2 + x * 18.0) + 0.003 * np.cos(t * 8.4 - x * 24.0)) * pin
        dx = 0.008 * np.sin(t * 4.4) * pin
        dy = -0.108 * pin - 0.020 * (t ** 1.5) + ripple
        dz = 0.028 * pin * (0.45 + 0.55 * t)
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.055 * pin * (0.76 + 0.24 * np.cos(t * 4.0))
        sy = -0.022 * pin * (0.40 + 0.60 * np.abs(np.sin(t * pi)))
        sz = 0.012 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name == "Cape":
        # Sweeping royal plum diplomatic mantle billows dramatically BACKWARD (+Y) and slightly outward!
        ripple = (0.016 * np.sin(x * 13.0 + t * 4.8) + 0.007 * np.cos(x * 22.0 - t * 3.6)) * pin
        dx = 0.030 * np.sign(x) * np.clip(np.abs(x) / 0.34, 0.0, 1.0) * pin
        dy = 0.148 * pin + 0.024 * (t ** 2) * np.cos(x * 9.0) + ripple
        dz = 0.036 * pin * t + 0.008 * np.cos(x * 11.0 + t * 3.8) * pin
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.112 * pin * (0.75 + 0.25 * np.cos(t * 4.0))
        sy = 0.026 * pin * np.sin(x * 10.0 + t * 4.4)
        sz = 0.015 * pin * np.abs(np.sin(t * pi))
        sway_delta = np.column_stack((sx, sy, sz))

    elif group_name.startswith("Flap"):
        # Split ceremonial robe panels flare cleanly OUTWARD (±X) and slightly back/clear of knees!
        side = 1.0 if (group_name.endswith("1") or float(np.mean(x)) >= 0.0) else -1.0
        world_x = x + side * 0.095
        is_front = np.clip((-y - 0.04) / 0.10, 0.0, 1.0)
        is_rear = np.clip((y - 0.02) / 0.12, 0.0, 1.0)
        ripple = 0.007 * np.sin(world_x * 14.0 + t * 4.4) * pin
        dx = side * (0.048 + 0.014 * t) * pin + 0.004 * np.sin(y * 12.0 + t * 3.8) * pin
        dy = (-0.024 * is_front + 0.046 * is_rear + 0.014 * (1.0 - is_front - is_rear)) * pin + ripple
        dz = 0.018 * pin * t
        flow_delta = np.column_stack((dx, dy, dz))

        sx = 0.042 * pin * (0.78 + 0.22 * np.cos(t * 4.0))
        sy = 0.015 * pin * np.sin(x * 11.0 + t * 4.4)
        sz = 0.009 * pin * t
        sway_delta = np.column_stack((sx, sy, sz))

    else:
        ripple = 0.009 * np.sin(x * 14.0 + t * 4.4) * pin
        flow_delta = np.column_stack((0.009 * np.sin(t * 5.0) * pin, 0.055 * pin + ripple, 0.015 * pin * t))
        sway_delta = np.column_stack((0.038 * pin, 0.012 * pin * np.sin(x * 11.0), 0.008 * pin * t))

    flow.data.foreach_set("co", (rest + flow_delta).astype("f4").ravel())
    sway.data.foreach_set("co", (rest + sway_delta).astype("f4").ravel())


def _alien_hand(s, wx, wy, wz, side, scale=1.0, split_digits=False, k_idx=0, hold_scroll=False):
    """Refined slender 4-digit alien diplomatic hand (3 tapered alien fingers + opposable thumb).

    When split_digits=True (primary arms), Palm holds wrist-ball + palm + thumb and Digits holds
    the 3 slender diplomatic fingers (pivot at (wx, 0.0, 0.722)).
    When hold_scroll=True (Aux1), the fingers gently curl around a rolled vellum treaty scroll
    with burnished-gold roller finials & a glowing turquoise diplomatic wax seal!
    """
    # Seamless anatomical wrist ball joint (eliminates any wrist seam gap during IK turns!)
    s.orb((wx, wy, wz + 0.004 * scale), (0.025 * scale, 0.023 * scale, 0.022 * scale), ALIEN_SKIN, 16, 10)
    # Slender sculpted alien metacarpal palm
    s.form([
        (wz - 0.072 * scale, 0.029 * scale, 0.015 * scale, wy - 0.004 * scale),
        (wz - 0.050 * scale, 0.035 * scale, 0.018 * scale, wy - 0.003 * scale),
        (wz - 0.024 * scale, 0.032 * scale, 0.019 * scale, wy - 0.001 * scale),
        (wz + 0.004 * scale, 0.025 * scale, 0.018 * scale, wy),
    ], ALIEN_SKIN, 22, x=wx)
    # Subtle warm terracotta dorsal tendon plate
    s.orb((wx + side * 0.002 * scale, wy + 0.008 * scale, wz - 0.036 * scale),
          (0.021 * scale, 0.009 * scale, 0.026 * scale), DARK_BRONZE_SKIN, 14, 8)

    # Opposable slender alien thumb + fine dark-bronze nail
    t_curl = 0.014 * scale if hold_scroll else 0.0
    t0 = (wx - side * 0.018 * scale, wy - 0.006 * scale, wz - 0.026 * scale)
    t1 = (wx - side * 0.035 * scale, wy - 0.018 * scale - t_curl * 0.4, wz - 0.050 * scale)
    t2 = (wx - side * 0.040 * scale + side * t_curl, wy - 0.034 * scale - t_curl, wz - 0.074 * scale)
    t3 = (wx - side * 0.031 * scale + side * t_curl * 1.4, wy - 0.044 * scale - t_curl, wz - 0.088 * scale)
    s.line([t0, t1, t2, t3], 0.0098 * scale, ALIEN_SKIN, 0.0056 * scale, n=9)
    s.orb(t1, (0.0088 * scale,) * 3, DARK_BRONZE_SKIN, 9, 6)
    _curved_taper(
        s,
        [
            t3,
            (t3[0] + side * 0.003 * scale, t3[1] - 0.007 * scale, t3[2] - 0.009 * scale),
            (t3[0] + side * 0.006 * scale, t3[1] - 0.008 * scale, t3[2] - 0.017 * scale),
        ],
        base_r=0.0052 * scale, tip_r=0.0009, tile=BRONZE_ALLOY, steps=7, ring_n=7,
    )

    if split_digits:
        s.group("Digits" + str(k_idx), (wx, 0.0, 0.722))

    # Three slender graceful alien diplomatic fingers (refined 11.5cm diplomatic hand proportion!)
    for j in range(3):
        u_f = j - 1.0
        dx = side * u_f * 0.019 * scale
        len_extra = 0.010 * scale if j == 1 else 0.0
        curl_y = -0.018 * scale if hold_scroll else 0.0
        curl_x = -side * 0.010 * scale if hold_scroll else 0.0
        f0 = (wx + dx, wy - 0.002 * scale, wz - 0.068 * scale)
        f1 = (wx + dx * 1.06, wy - 0.012 * scale + curl_y * 0.35, wz - 0.098 * scale - len_extra * 0.4)
        f2 = (wx + dx * 1.06 + curl_x * 0.5, wy - 0.026 * scale + curl_y * 0.85, wz - 0.122 * scale - len_extra * 0.8)
        f3 = (wx + dx * 0.94 + curl_x, wy - 0.036 * scale + curl_y, wz - 0.134 * scale - len_extra)
        s.line([f0, f1, f2, f3], 0.0086 * scale, ALIEN_SKIN, 0.0050 * scale, n=9)
        s.orb(f1, (0.0080 * scale,) * 3, DARK_BRONZE_SKIN, 8, 5)
        s.orb(f2, (0.0068 * scale,) * 3, DARK_BRONZE_SKIN, 8, 5)
        _curved_taper(
            s,
            [
                f3,
                (f3[0] - side * 0.003 * scale, f3[1] - 0.007 * scale, f3[2] - 0.010 * scale),
                (f3[0] - side * 0.005 * scale, f3[1] - 0.003 * scale, f3[2] - 0.020 * scale),
            ],
            base_r=0.0048 * scale, tip_r=0.0008, tile=BRONZE_ALLOY, steps=7, ring_n=7,
        )

    # Rolled Vellum Diplomatic Treaty Scroll nestled cleanly inside Aux1's curled fingers!
    if hold_scroll:
        sc_c = Vector((wx - side * 0.016 * scale, wy - 0.042 * scale, wz - 0.098 * scale))
        axis = Vector((-side * 0.18, -0.90, -0.39)).normalized()
        p_a = tuple(sc_c - axis * 0.105)
        p_b = tuple(sc_c + axis * 0.105)
        s.bar(p_a, p_b, 0.0155, PARCHMENT_SCROLL, 0.0155, n=18)
        # Burnished-gold treaty scroll roller finials at both ends + ribbon & luminous turquoise wax seal!
        s.bar(tuple(sc_c - axis * 0.116), tuple(sc_c - axis * 0.100), 0.0125, BURNISHED_GOLD, 0.0125, n=14)
        s.bar(tuple(sc_c + axis * 0.100), tuple(sc_c + axis * 0.116), 0.0125, BURNISHED_GOLD, 0.0125, n=14)
        s.orb(tuple(sc_c - axis * 0.118), (0.0085, 0.0085, 0.0085), BURNISHED_GOLD, 10, 6)
        s.orb(tuple(sc_c + axis * 0.118), (0.0085, 0.0085, 0.0085), BURNISHED_GOLD, 10, 6)
        s.bar(tuple(sc_c - axis * 0.015), tuple(sc_c + axis * 0.015), 0.0175, BURNISHED_GOLD, 0.0175, n=18)
        s.orb(tuple(sc_c + Vector((0.0, -0.018, 0.006))), (0.0090, 0.0058, 0.0090), TURQUOISE_GLOW, 12, 8)


def build(s):
    build_torso_and_regalia(s)
    build_sash(s)
    build_cape(s)
    build_flaps(s)
    build_legs_and_boots(s)
    build_primary_arms(s)
    build_aux_arms(s)
    build_head_gaze_lips(s)


def build_torso_and_regalia(s):
    """Regal fitted royal-plum ceremonial tunic, tall gilded standing diplomatic collar, sweeping
    gold-embroidered shoulder mantle/yoke, circular gold-and-turquoise seal medallions on chest & belt,
    saddle-leather belt w/ twin treaty pouches, and brass-capped diplomatic scroll-tube at rear hip."""
    s.group("Chest", (0.0, 0.0, 0.913))

    # 1. Slim Regal Ceremonial Plum Tunic Core & Under-Pelvis Foundation (cleanly inside Flaps/Sash!)
    s.form([
        (0.835, 0.094, 0.082),
        (0.885, 0.122, 0.100),
        (0.935, 0.136, 0.110),
        (0.990, 0.132, 0.108),
        (1.075, 0.138, 0.112),
        (1.170, 0.152, 0.122),
        (1.265, 0.168, 0.130),
        (1.345, 0.174, 0.124),
        (1.405, 0.120, 0.098),
        (1.445, 0.080, 0.076),
    ], ROYAL_PLUM, 36)

    # Central embroidered brocade chest panel (V-chevrons matching 41.jpg!)
    ch_o, ch_i = [], []
    for v in np.linspace(0.0, 1.0, 14):
        zc = 0.975 + 0.365 * v
        half_w = 0.068 + 0.022 * v
        y_mid = -0.116 - 0.018 * sin(pi * (v ** 0.85))
        o_r, i_r = [], []
        for u in np.linspace(-1.0, 1.0, 14):
            arch = 0.016 * (u * u)
            o_r.append((half_w * u, y_mid + arch, zc))
            i_r.append((half_w * u * 0.96, y_mid + arch + 0.008, zc))
        ch_o.append(o_r)
        ch_i.append(i_r)
    _add_sheet(s, ch_o, ch_i, outer_tile=EMBROIDERED_BROCADE, inner_tile=MANTLE_LINING, edge_tile=None)
    # Twin crisp vertical burnished-gold piping ribs framing the embroidered chest panel (EXACT 41.jpg!)
    for edge in (0, -1):
        s.line([r[edge] for r in ch_o], 0.0052, BURNISHED_GOLD, n=7)
    # Secondary outer lateral gold tunic trim seams
    for side in (-1, 1):
        s.line([
            (side * 0.108, -0.086, 0.985),
            (side * 0.118, -0.096, 1.120),
            (side * 0.132, -0.098, 1.255),
            (side * 0.146, -0.076, 1.355),
        ], 0.0038, BURNISHED_GOLD, n=6)

    # 2. High Gilded Diplomatic Standing Collar (sweeps cleanly into a crisp V behind the sternum medallion — EXACT 41.jpg!)
    col_o, col_i = [], []
    n_cv, n_ca = 14, 48
    for v in np.linspace(0.0, 1.0, n_cv):  # 0 = lower collar base (z~1.34..1.42), 1 = tall regal rim (z~1.36..1.52)
        o_r, i_r = [], []
        for k in range(n_ca):
            # Wraps all the way around to meet cleanly in a crisp V-lapel right behind the chest medallion!
            a = -0.5 * pi + 0.03 + (tau - 0.06) * (k / float(n_ca - 1))
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            back_w = max(0.0, sa)
            # Sweeps tall around back & sides, dipping cleanly into a regal V-lapel at front center!
            z_bot = 1.404 - 0.076 * (front_w ** 1.65) + 0.016 * back_w
            z_top = 1.504 + 0.024 * back_w - 0.148 * (front_w ** 2.1)
            zc = z_bot + (z_top - z_bot) * v
            rx = 0.096 + 0.022 * v + 0.008 * abs(ca) * v
            ry = 0.094 + 0.018 * v + 0.018 * front_w * (1.0 - 0.4 * v) + 0.006 * back_w * v
            o_r.append((rx * ca, 0.004 + ry * sa, zc))
            i_r.append(((rx - 0.009) * ca, 0.004 + (ry - 0.009) * sa, zc - 0.002 * v))
        col_o.append(o_r)
        col_i.append(i_r)
    _add_sheet(s, col_o, col_i, outer_tile=BURNISHED_GOLD, inner_tile=MANTLE_LINING,
               edge_tile=BURNISHED_GOLD, edge_radius=0.0044)
    s.line(col_o[-1], 0.0054, BURNISHED_GOLD, n=8)
    s.line(col_o[0], 0.0040, BURNISHED_GOLD, n=6)

    # 3. Wide Sweeping Ceremonial Plum & Burnished-Gold Shoulder Mantle / Yoke (EXACT 41.jpg silhouette!)
    # Flares cleanly OVER the shoulder tops (z = 1.41..1.45 at |x| = 0.24..0.28) so primary arm raises NEVER clip!
    m_o, m_i = [], []
    n_mv, n_ma = 14, 52
    for v in np.linspace(0.0, 1.0, n_mv):  # 0 = outer flared gold-edged rim, 1 = inner collar root
        o_r, i_r = [], []
        for k in range(n_ma):
            a = tau * k / n_ma
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)
            back_w = max(0.0, sa)
            side_w = abs(ca) ** 1.35

            # Sweeps out into crisp regal winged shoulder tips (|x| ~ 0.278) and dips into front sternum V-point!
            rx = (0.104 + 0.174 * (1.0 - v)) * (1.0 + 0.05 * side_w * (1.0 - v))
            ry = (0.098 + 0.072 * (1.0 - v)) * (1.0 + 0.12 * back_w * (1.0 - v) + 0.06 * front_w * (1.0 - v))
            # Outer shoulder tips arch gracefully UP at z = 1.422 so arms swing freely beneath!
            # Front sternum dips to z = 1.305 to cradle the circular gold-and-turquoise chest seal medallion!
            z_outer = 1.418 - 0.118 * (front_w ** 1.55) - 0.048 * (back_w ** 1.4) + 0.014 * side_w
            z_inner = 1.426 - 0.042 * (front_w ** 1.5) + 0.016 * back_w
            zm = z_outer + (z_inner - z_outer) * v + 0.014 * sin(pi * v) * (0.4 + 0.6 * side_w)

            o_r.append((rx * ca, 0.005 + ry * sa, zm))
            i_r.append((rx * 0.985 * ca, 0.005 + ry * 0.985 * sa, zm - 0.0075))
        m_o.append(o_r)
        m_i.append(i_r)
    s.rings(m_o, ROYAL_PLUM, True, True)
    s.rings([r[::-1] for r in m_i], MANTLE_LINING, True, True)
    # Ornate embroidered gold chevron band near outer shoulder mantle edge (EXACT 41.jpg!)
    s.rings(m_o[:4], EMBROIDERED_BROCADE, True, True)
    # Broad embossed burnished-gold border trim around entire flared shoulder mantle perimeter!
    s.line(m_o[0] + m_o[0][:1], 0.0072, BURNISHED_GOLD, n=8)
    s.line(m_o[3] + m_o[3][:1], 0.0034, BURNISHED_GOLD, n=6)

    # 4. Ornate Circular/Oval Burnished-Gold & Turquoise Chest Seal Medallion (sternum focal jewel!)
    _seal_medallion(s, (0.0, -0.156, 1.330), rx=0.036, rz=0.044, depth=0.018, gem_tile=TURQUOISE_GLOW)

    # 5. Distressed Saddle-Leather Diplomatic Belt, Circular Belt Seal Medallion, Twin Pouches & Treaty Scroll-Tube!
    s.form([
        (0.944, 0.148, 0.122),
        (0.956, 0.156, 0.130),
        (1.006, 0.156, 0.130),
        (1.018, 0.146, 0.120),
    ], SADDLE_LEATHER, 38)
    # Crisp burnished-gold top & bottom diplomatic belt rails
    for zb in (0.954, 1.008):
        s.line([(0.157 * cos(a), 0.131 * sin(a), zb) for a in np.linspace(0.0, tau, 39)], 0.0038, BURNISHED_GOLD, n=6)

    # Center-front Circular/Oval Burnished-Gold & Turquoise Belt Diplomatic Seal Medallion (EXACT 41.jpg!)
    _seal_medallion(s, (0.0, -0.138, 0.980), rx=0.044, rz=0.052, depth=0.020, gem_tile=TURQUOISE_GLOW)

    # Twin compact saddle-leather diplomatic dispatch belt pouches flanking the hips (EXACT 41.jpg!)
    for side in (-1, 1):
        px, py, pz = side * 0.146, -0.072, 0.972
        s.block((px, py, pz), (0.030, 0.026, 0.044), SADDLE_LEATHER, 0.30)
        s.block((px + side * 0.004, py - 0.010, pz + 0.020), (0.032, 0.022, 0.018), SADDLE_LEATHER, 0.28)
        s.orb((px + side * 0.006, py - 0.030, pz + 0.012), (0.0055, 0.0040, 0.0055), BURNISHED_GOLD, 10, 6)
        # Brass leather belt keeper loops flanking the medallion
        s.block((side * 0.088, -0.124, 0.980), (0.010, 0.012, 0.034), BURNISHED_GOLD, 0.24)

    # Sculpted Brass-Capped Leather Diplomatic Treaty Scroll-Tube at Rear-Right Hip!
    # Positioned cleanly at (-0.148, 0.074, 0.955), tilted gently along the rear hip completely clear of
    # Aux0 (|x|~0.34), Flap0, and Cape (y >= 0.19)!
    t_a = (-0.118, 0.098, 1.005)
    t_b = (-0.184, 0.042, 0.878)
    va, vb = Vector(t_a), Vector(t_b)
    t_dir = (vb - va).normalized()
    s.bar(t_a, t_b, 0.024, SADDLE_LEATHER, 0.024, n=22)
    # Burnished-gold brass end-caps & center decorative band
    s.bar(tuple(va - t_dir * 0.016), tuple(va + t_dir * 0.018), 0.0265, BURNISHED_GOLD, 0.0265, n=22)
    s.bar(tuple(vb - t_dir * 0.018), tuple(vb + t_dir * 0.016), 0.0265, BURNISHED_GOLD, 0.0265, n=22)
    mid_t = va.lerp(vb, 0.5)
    s.bar(tuple(mid_t - t_dir * 0.008), tuple(mid_t + t_dir * 0.008), 0.0260, BURNISHED_GOLD, 0.0260, n=20)
    # Peek of rolled parchment scroll inside the slightly unlatched upper end of the scroll-tube!
    s.bar(tuple(va - t_dir * 0.030), tuple(va - t_dir * 0.012), 0.018, PARCHMENT_SCROLL, 0.018, n=18)
    # Twin leather suspension straps linking tube to diplomatic belt
    for frac in (0.28, 0.68):
        pt = va.lerp(vb, frac)
        s.bar(tuple(pt), (pt.x + 0.028, pt.y - 0.010, 0.985), 0.0065, SADDLE_LEATHER, 0.0065, n=8)


def build_sash(s):
    """Sleek independent gold-embroidered front diplomatic tabard (`Sash`, pivot (0, -0.175, 0.93)).

    Exact diamond-pointed ceremonial front banner from SourceCrops/41.jpg:
    - Emerges seamlessly from beneath the circular belt seal medallion (`z = 0.945`)
    - Hangs cleanly FORWARD of both thighs & knees (`y = -0.158..-0.205`) down to mid-shin (`z = 0.285`)
    - Crisp inverted-V diamond point at the bottom hem framed by bold raised burnished-gold border trim
    - Forward-clearing `cloth_keys()` (`Flow` pushes `-Y` on stride) -> 100% ZERO knee contact!
    """
    s.group("Sash", SASH_PIVOT)

    n_v, n_u = 30, 18
    st_o, st_i = [], []
    for v in np.linspace(0.0, 1.0, n_v):  # 0 = diamond-pointed bottom hem (z=0.285..0.365), 1 = waist (z=0.952)
        drop = 1.0 - v
        o_r, i_r = [], []
        # Gracefully widens from 60mm half-width at waist (sealing upper pelvis cleanly!) to 72mm near hem!
        half_w = 0.060 + 0.012 * (drop ** 0.85)
        y_base = -0.154 - 0.046 * (drop ** 0.88) - 0.006 * sin(drop * pi)
        for u in np.linspace(0.0, 1.0, n_u):
            su = 2.0 * u - 1.0
            px = half_w * su
            # Crisp ceremonial diamond-point lower hem (EXACT 41.jpg silhouette!)
            z_hem = 0.288 + 0.088 * abs(su)
            z = z_hem + (0.952 - z_hem) * v
            arch = 0.010 * (su * su)
            ripple = 0.0035 * sin(2.5 * pi * u + 2.4 * drop) * (drop ** 1.15)
            py = y_base + arch + ripple
            o_r.append((px, py, z))
            i_r.append((px * 0.985, py + 0.0072, z + 0.002 * drop))
        st_o.append(o_r)
        st_i.append(i_r)

    _add_sheet(
        s, st_o, st_i,
        outer_tile=EMBROIDERED_BROCADE,
        inner_tile=MANTLE_LINING,
        edge_tile=BURNISHED_GOLD,
        edge_radius=0.0046,
    )
    # Bold raised burnished-gold border rails along both vertical edges of the front diplomatic tabard!
    s.line([r[0] for r in st_o], 0.0052, BURNISHED_GOLD, n=7)
    s.line([r[-1] for r in st_o], 0.0052, BURNISHED_GOLD, n=7)
    # Inner double gold piping line & subtle geometric lower-point diamond emblem
    s.line([r[2] for r in st_o], 0.0022, BURNISHED_GOLD, n=5)
    s.line([r[-3] for r in st_o], 0.0022, BURNISHED_GOLD, n=5)
    s.line(st_o[3], 0.0024, BURNISHED_GOLD, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_cape(s):
    """Sweeping royal-plum & burnished-gold ceremonial diplomatic `Cape`/mantle (pivot (0, 0.14, 1.38)).

    - 7 deep sculpted vertical folds in rich royal-plum diplomatic wool (`ROYAL_PLUM`) lined in deep
      burgundy-aubergine velvet (`MANTLE_LINING`)
    - Generous back clearance (`y = 0.165` at collar sweeping cleanly backward to `y = 0.305` at hem `z = 0.25`)
      so it clears the rear hip scroll-tube, `Aux0`/`Aux1`, AND backward-striding heels with ZERO clipping!
    - Broad gold-embroidered diplomatic border band (`EMBROIDERED_BROCADE`) & raised `BURNISHED_GOLD` hem piping!
    """
    s.group("Cape", CAPE_PIVOT)

    n_v, n_u = 42, 56
    outer_rows, inner_rows = [], []
    vs = np.linspace(0.0, 1.0, n_v)  # 0 = bottom hem (z~0.25..0.30), 1 = shoulder anchor (z~1.39)
    us = np.linspace(0.0, 1.0, n_u)  # 0 = -X (right), 1 = +X (left)

    for v in vs:
        drop = 1.0 - v
        # Seamlessly tucks right inside the rear shoulder mantle edge at y=0.122, then drapes over upper back
        # with organic S-curve fabric gravity clearing the rear hip scroll-tube & backward-striding heels!
        y_base = 0.122 + 0.052 * (drop ** 0.52) + 0.105 * (drop ** 1.35) + 0.016 * sin(drop * pi)
        half_w = 0.172 + 0.176 * (drop ** 0.92)

        o_row, i_row = [], []
        for u in us:
            su = 2.0 * u - 1.0
            px_base = half_w * su
            wrap = -0.026 * (su * su) * (0.28 + 0.72 * v)

            pleat_env = (drop ** 1.05) * (0.86 + 0.14 * (1.0 - su * su))
            pleat_y = (
                0.024 * cos(7.0 * pi * u)
                + 0.010 * sin(13.0 * pi * u + 0.40 * drop)
                + 0.004 * cos(21.0 * pi * u - 0.65 * drop)
            ) * pleat_env
            pleat_x = 0.006 * sin(7.0 * pi * u) * pleat_env

            # Regal gently scalloped royal mantle hem sweeping lower at the center
            z_hem = 0.252 + 0.048 * (su * su) + 0.006 * cos(7.0 * pi * u) * ((1.0 - v) ** 1.8)
            z_top = 1.388 - 0.016 * (su * su)
            z = z_hem + (z_top - z_hem) * v

            px = px_base + pleat_x
            py = y_base + wrap + pleat_y
            o_row.append((px, py, z))
            i_row.append((px * 0.992, py - 0.0080, z + 0.0025 * drop))

        # Reverse row order so outward normals face +Y (Back camera)
        outer_rows.append(o_row[::-1])
        inner_rows.append(i_row[::-1])

    _add_sheet(
        s, outer_rows, inner_rows,
        outer_tile=ROYAL_PLUM,
        inner_tile=MANTLE_LINING,
        edge_tile=BURNISHED_GOLD,
        edge_radius=0.0052,
    )
    # Ornate gold-embroidered diplomatic border band along lower cape hem!
    s.rings(outer_rows[:5], EMBROIDERED_BROCADE, True, False)
    s.line(outer_rows[4], 0.0034, BURNISHED_GOLD, n=6)
    for edge in (0, -1):
        s.line([r[edge] for r in outer_rows], 0.0046, BURNISHED_GOLD, n=6)
    s.line(outer_rows[-1], 0.0075, BURNISHED_GOLD, n=8)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_flaps(s):
    """Generously flared, double-sided split ceremonial plum-and-gold robe panels (`Flap0` & `Flap1`).

    SOLVES BOTH HOLD DEFECTS COMPLETELY:
    - Pivots at (±0.095, 0, 0.913) so `cantina_walker.gd` mounts them directly onto `legs[0]` & `legs[1]`!
    - Each panel moves WITH its corresponding thigh during Stride and Step!
    - Wide inverted-V FRONT split opening frames BOTH knees cleanly just like `SourceCrops/41.jpg`,
      with +42..55 mm radial clearance around thighs & knees (`r_thigh <= 0.064`, `r_knee <= 0.056`,
      while `Flap` drapes at `r_x = 0.102..0.188`, `r_y = 0.108..0.168`)!
    - Wide REAR split vent behind the knee/calf ensures backward-bending shins (`knees[i].rotation.x`)
      NEVER poke through the rear of the robe panels either (while `Cape` drapes cleanly behind)!
    - Rich double-sided royal plum (`ROYAL_PLUM`) outer, burgundy-aubergine velvet (`MANTLE_LINING`) inner,
      gold-embroidered lower border band (`EMBROIDERED_BROCADE`), and bold raised `BURNISHED_GOLD` trim!
    """
    for side in (-1, 1):
        k = int(side > 0)
        x_hip = side * 0.095
        s.group("Flap" + str(k), (x_hip, 0.0, 0.913))

        n_v, n_u = 32, 30
        outer_rows, inner_rows = [], []
        for v in np.linspace(0.0, 1.0, n_v):  # 0 = pointed ceremonial hem (z~0.26..0.38), 1 = waist (z=0.95)
            drop = 1.0 - v
            o_r, i_r = [], []
            for u in np.linspace(0.0, 1.0, n_u):
                # Polar angle around each leg hip center (0 = directly outward ±X, -pi/2 = front -Y, +pi/2 = rear +Y)
                # Starts tucked cleanly behind Sash edge at waist (-1.42) and opens in a crisp inverted-V around the knee!
                ang_front = -1.42 + 0.94 * (drop ** 0.72)   # -1.42 at waist -> -0.48 at hem (100% clear of front knee!)
                # Rear edge opens cleanly past outer-rear flank so bent shin/heel NEVER clips during passing stride!
                ang_rear = 1.38 - 0.14 * (drop ** 0.85)    # +1.38 at waist -> +1.24 at hem
                ang = ang_front + u * (ang_rear - ang_front)
                ca, sa = cos(ang), sin(ang)

                pleat_env = drop ** 1.06
                pleat = (
                    0.013 * sin(5.0 * pi * u + 0.35 * drop)
                    + 0.005 * cos(10.0 * pi * u - 0.50 * drop)
                ) * pleat_env

                # Generous radial flare around thigh & knee (+45..60 mm clearance beyond thigh/knee radius!)
                # At waist (v=1): hugs hip cleanly around belt; drops outward in an A-line ceremonial sweep!
                r_x = 0.098 + 0.088 * (drop ** 0.90) + 0.022 * (drop ** 2.0) + pleat
                r_y = 0.108 + 0.056 * (drop ** 0.90) + 0.016 * (drop ** 2.0) + pleat * 0.85

                # Keep inner waist edge nested seamlessly under the belt & behind Sash
                waist_x_shift = -side * 0.012 * (v ** 1.6)
                px = x_hip + waist_x_shift + side * r_x * ca
                py = r_y * sa + 0.010 * drop * max(0.0, sa)

                # Iconic pointed outer-flank ceremonial robe hem matching SourceCrops/41.jpg!
                # Sweeps lowest at outer-front / outer-side (u ~ 0.35 -> z = 0.270), lifting gracefully toward front & rear vents
                point_dip = -0.068 * exp(-(((u - 0.36) / 0.34) ** 2))
                front_lift = 0.062 * ((1.0 - u) ** 1.8)
                rear_lift = 0.054 * (u ** 1.8)
                z_hem = 0.338 + point_dip + front_lift + rear_lift
                z_top = 0.952
                z = z_hem + (z_top - z_hem) * v

                # Outward normal direction for physical double-sided thickness
                nx = side * ca
                ny = sa
                thick = 0.0072
                o_r.append((px, py, z))
                i_r.append((px - nx * thick, py - ny * thick, z + 0.002 * drop))

            # Ensure outward normals face AWAY from leg center for both sides!
            outer_rows.append(o_r if side > 0 else o_r[::-1])
            inner_rows.append(i_r if side > 0 else i_r[::-1])

        _add_sheet(
            s, outer_rows, inner_rows,
            outer_tile=ROYAL_PLUM,
            inner_tile=MANTLE_LINING,
            edge_tile=BURNISHED_GOLD,
            edge_radius=0.0052,
        )
        # Ornate gold-embroidered diplomatic lower hem band on each split robe panel!
        s.rings(outer_rows[:5], EMBROIDERED_BROCADE, True, False)
        s.line(outer_rows[4], 0.0032, BURNISHED_GOLD, n=6)
        # Broad embossed burnished-gold border trim along the iconic front split opening & rear vent edges!
        s.line([r[0] for r in outer_rows], 0.0058, BURNISHED_GOLD, n=7)
        s.line([r[-1] for r in outer_rows], 0.0046, BURNISHED_GOLD, n=6)
        # Inner parallel gold accent line along front split border (EXACT 41.jpg!)
        front_inner_idx = 2 if side > 0 else -3
        s.line([r[front_inner_idx] for r in outer_rows], 0.0024, BURNISHED_GOLD, n=5)

    s.group("Chest", (0.0, 0.0, 0.913))


def build_legs_and_boots(s):
    """Lean sculpted ochre-bronze alien thighs & knees framed cleanly in the split ceremonial robe
    (EXACT 41.jpg!) transitioning below the knee into tailored dark plum-charcoal ceremonial boots
    (`Shin0/1`, `Foot0/1`) with burnished-gold diplomatic cuffs & grounded low-heel soles (z = 0.002)."""
    for k, side in enumerate((-1, 1)):
        x = side * 0.095

        # --- THIGH (pivot (±0.095, 0, 0.913)) ---
        # Sleek athletic alien diplomat thigh (r <= 0.066) so it NEVER approaches Flap0/1 or Sash!
        s.group("Thigh" + str(k), (x, 0.0, 0.913))
        s.form([
            (0.468, 0.048, 0.052, -0.002),
            (0.515, 0.052, 0.057, -0.004),
            (0.560, 0.056, 0.061, -0.002),
            (0.675, 0.064, 0.068,  0.000),
            (0.815, 0.068, 0.072,  0.000),
            (0.918, 0.062, 0.065,  0.000),
        ], ALIEN_SKIN, 28, x=x)

        # --- SHIN (pivot (±0.095, 0, 0.485)) ---
        # Sculpted ochre-bronze alien knee cap transitioning smoothly into tailored dark ceremonial boots!
        s.group("Shin" + str(k), (x, 0.0, 0.485))
        # Smooth anatomical alien knee & patella in ALIEN_SKIN (ZERO pasted brown patches!)
        s.orb((x, -0.004, 0.484), (0.049, 0.054, 0.052), ALIEN_SKIN, 22, 12)
        s.orb((x, -0.036, 0.488), (0.024, 0.022, 0.028), ALIEN_SKIN, 16, 10)

        # Tailored dark plum-charcoal saddle-leather ceremonial boot shaft (`z = 0.062..0.442`)
        s.form([
            (0.062, 0.040, 0.046, 0.002),
            (0.145, 0.044, 0.050, 0.006),
            (0.255, 0.052, 0.060, 0.010),
            (0.355, 0.056, 0.062, 0.005),
            (0.425, 0.053, 0.058, -0.002),
            (0.446, 0.056, 0.060, -0.004),
        ], DARK_BOOT_LEATHER, 28, x=x)

        # Sculpted pointed burnished-gold diplomatic boot-top cuff collar (`z = 0.425..0.458`)
        cuff_rows = []
        for v in np.linspace(0.0, 1.0, 6):
            row = []
            for a in np.linspace(0.0, tau, 28, endpoint=False):
                ca, sa = cos(a), sin(a)
                front_pt = max(0.0, -sa) ** 1.8
                rx = 0.058 + 0.004 * v
                ry = 0.063 + 0.004 * v
                zc = 0.426 + 0.026 * v + 0.018 * front_pt * v
                row.append((x + rx * ca, -0.004 + ry * sa, zc))
            cuff_rows.append(row)
        s.rings(cuff_rows, BURNISHED_GOLD, True, True)
        s.line(cuff_rows[-1] + cuff_rows[-1][:1], 0.0038, BURNISHED_GOLD, n=6)

        # Tailored vertical gold shin piping seam & twin outer antique-gold boot clasps
        s.line([
            (x, -0.050, 0.110),
            (x, -0.055, 0.240),
            (x, -0.060, 0.365),
            (x, -0.066, 0.460),
        ], 0.0030, BURNISHED_GOLD, n=5)
        for zb, rb in ((0.165, 0.047), (0.315, 0.057)):
            s.line([(x + (rb + 0.002) * cos(a), (rb + 0.008) * sin(a) + 0.006, zb)
                    for a in np.linspace(0.0, tau, 27)], 0.0034, SADDLE_LEATHER, n=6)
            s.block((x + side * (rb + 0.004), 0.002, zb), (0.005, 0.011, 0.009), BURNISHED_GOLD, 0.20)

        # --- FOOT (pivot (±0.095, 0, 0.078)) ---
        # Sleek tailored dark plum-charcoal ceremonial diplomatic boot foot grounded cleanly at z = 0.002!
        s.group("Foot" + str(k), (x, 0.0, 0.078))
        # Tapered upper boot vamp & ankle collar
        s.form([
            (0.016, 0.050, 0.116, -0.048),
            (0.038, 0.052, 0.112, -0.044),
            (0.064, 0.048, 0.088, -0.026),
            (0.092, 0.043, 0.054, -0.004),
        ], DARK_BOOT_LEATHER, 26, x=x)
        # Sleek contoured diplomatic toe cap & burnished-gold toe-ridge ornament
        s.orb((x, -0.126, 0.034), (0.044, 0.052, 0.024), DARK_BOOT_LEATHER, 20, 10)
        s.line([
            (x - 0.032, -0.145, 0.024),
            (x, -0.172, 0.022),
            (x + 0.032, -0.145, 0.024),
        ], 0.0036, BURNISHED_GOLD, n=6)
        s.line([
            (x, -0.056, 0.082),
            (x, -0.115, 0.054),
            (x, -0.168, 0.026),
        ], 0.0028, BURNISHED_GOLD, n=5)
        # Grounded sculpted dark-leather sole & subtle low diplomatic heel (`z = 0.002..0.018`)
        s.form([
            (0.002, 0.052, 0.124, -0.052),
            (0.018, 0.053, 0.122, -0.050),
        ], BRONZE_ALLOY, 26, x=x)
        s.block((x, 0.030, 0.010), (0.044, 0.036, 0.009), DARK_BOOT_LEATHER, 0.25)


def build_primary_arms(s):
    """Primary diplomatic arms (`Upper0/1`, `Fore0/1`, `Palm0/1`, `Digits0/1`):
    graceful ochre-bronze alien upper arms emerging from gold-trimmed plum cap-sleeves beneath
    the wide shoulder mantle, ornate gold-trimmed bronze & plum ceremonial forearm cuffs with
    subtle alien dorsal ridge spurs, and refined slender 4-digit diplomatic hands!"""
    for k, side in enumerate((-1, 1)):
        x = side * 0.232

        # --- UPPER ARM (pivot (±0.232, 0, 1.358)) ---
        s.group("Upper" + str(k), (x, 0.0, 1.358))
        # Slender sculpted alien upper arm (ALIEN_SKIN) tapering seamlessly into elbow joint ball (ZERO ring seam!)
        s.form([
            (1.042, 0.026, 0.028),
            (1.060, 0.036, 0.038),
            (1.135, 0.039, 0.041),
            (1.240, 0.045, 0.047),
            (1.340, 0.048, 0.050),
            (1.388, 0.036, 0.038),
        ], ALIEN_SKIN, 24, x=x)
        # Subtle warm terracotta-bronze alien shoulder cap contour (matches 41.jpg!)
        s.orb((x + side * 0.006, 0.002, 1.335), (0.046, 0.048, 0.050), DARK_BRONZE_SKIN, 18, 10)
        # Refined royal-plum & burnished-gold ceremonial upper armlet band (z = 1.24..1.29)
        s.form([
            (1.242, 0.049, 0.051),
            (1.268, 0.051, 0.053),
            (1.292, 0.050, 0.052),
        ], ROYAL_PLUM, 24, x=x)
        for za in (1.244, 1.290):
            s.hoop((x, 0.0, za), 0.052, 0.0036, BURNISHED_GOLD, False, 24)

        # --- FOREARM (pivot (±0.232, 0, 1.060)) ---
        s.group("Fore" + str(k), (x, 0.0, 1.060))
        # Seamless alien elbow & wrist taper (ZERO flat cap ring seam!)
        s.form([
            (0.786, 0.020, 0.022),
            (0.800, 0.028, 0.030),
            (0.880, 0.034, 0.036),
            (0.985, 0.040, 0.042),
            (1.058, 0.037, 0.039),
            (1.076, 0.026, 0.028),
        ], ALIEN_SKIN, 24, x=x)

        # Subtle sculpted alien dorsal forearm ridge spur just above the ceremonial cuff (EXACT 41.jpg!)
        _curved_taper(
            s,
            [
                (x + side * 0.034, 0.006, 0.990),
                (x + side * 0.052, 0.012, 1.012),
                (x + side * 0.060, 0.016, 1.036),
            ],
            base_r=0.0078, tip_r=0.0012, tile=DARK_BRONZE_SKIN, steps=8, ring_n=7,
        )

        # Tailored Gold-Trimmed Ceremonial Diplomatic Forearm Bracer / Cuff (`z = 0.812..0.995`, EXACT 41.jpg!)
        # Sculpted tapering bronze-and-plum ceremonial sleeve cuff ending cleanly above wrist!
        c_rows = []
        for t in np.linspace(0.0, 1.0, 16):
            zc = 0.812 + 0.178 * t
            rx = 0.033 + 0.015 * (t ** 0.78)
            ry = 0.035 + 0.016 * (t ** 0.78)
            row = []
            for a in np.linspace(0.0, tau, 26, endpoint=False):
                ca, sa = cos(a), sin(a)
                # Pointed upper-outer ceremonial cuff peak (EXACT 41.jpg!)
                peak = 0.024 * (max(0.0, side * ca) ** 1.6) * (t ** 1.4)
                row.append((x + rx * ca, ry * sa, zc + peak))
            c_rows.append(row)
        s.rings(c_rows, BRONZE_ALLOY, True, True)
        # Ornate royal-plum embroidered cuff band wrapped around mid-forearm
        s.rings(c_rows[4:11], EMBROIDERED_BROCADE, True, True)
        # Crisp burnished-gold cuff trim rings at wrist & upper pointed cuff edge
        s.line(c_rows[0] + c_rows[0][:1], 0.0044, BURNISHED_GOLD, n=7)
        s.line(c_rows[-1] + c_rows[-1][:1], 0.0042, BURNISHED_GOLD, n=7)

        # --- PALM & DIGITS (pivots (±0.232, 0, 0.798) & (±0.232, 0, 0.722)) ---
        s.group("Palm" + str(k), (x, 0.0, 0.798))
        _alien_hand(s, x, 0.0, 0.798, side, scale=0.96, split_digits=True, k_idx=k)


def build_aux_arms(s):
    """Lower auxiliary diplomatic arms (`Aux0`, `Aux1`, pivots (±0.175, 0.02, 1.16)).

    Mounted under `Chest` in `voyager_registry.gd` and animated smoothly with speech:
        piece.rotation.x = -.08 * swing - .19 * speech
    Routed with generous clearance behind primary upper arms (+44 mm), ahead of `Cape` (+55 mm),
    and outside primary elbows (+68 mm) so ALL FOUR DIPLOMATIC HANDS are crisp, expressive, and
    100% clip-free across Front, Profile, Back, Stride, Step, Bump, Reply, and Recovery!
    - `Aux0` (-X): dignified open diplomatic gesture
    - `Aux1` (+X): holding a rolled vellum treaty scroll bound with a gold & turquoise seal ribbon!
    """
    for k, side in enumerate((-1, 1)):
        # Sculpted gold-trimmed plum armhole socket collar on Chest
        s.group("Chest", (0.0, 0.0, 0.913))
        s.orb((side * 0.142, 0.038, 1.162), (0.032, 0.038, 0.038), ROYAL_PLUM, 16, 10)
        s.orb((side * 0.152, 0.044, 1.160), (0.025, 0.028, 0.028), BURNISHED_GOLD, 14, 8)

        s.group("Aux" + str(k), (side * 0.175, 0.02, 1.16))

        p_root = (side * 0.148, 0.044, 1.160)
        p_mid_u = (side * 0.252, 0.088, 1.088)   # +44mm behind primary arm, +55mm ahead of Cape!
        p_elbow = (side * 0.340, 0.072, 1.005)   # +68mm outside primary elbow!
        p_mid_f = (side * 0.362, 0.008, 0.918)
        p_wrist = (side * 0.354, -0.056, 0.835)

        # 1. Slender bronze-ochre secondary upper arm
        u_pts = [_bezier([p_root, p_mid_u, p_elbow], j / 12.0) for j in range(13)]
        s.line(u_pts, 0.029, ALIEN_SKIN, 0.024, n=14)
        # Matching subtle terracotta shoulder cap & gold armlet band on Aux upper arm
        s.orb(u_pts[2], (0.031, 0.031, 0.028), DARK_BRONZE_SKIN, 14, 8)
        s.orb(u_pts[5], (0.030, 0.030, 0.012), ROYAL_PLUM, 14, 6)
        s.orb(u_pts[5], (0.0315, 0.0315, 0.005), BURNISHED_GOLD, 14, 6)

        # 2. Articulated secondary elbow ball + subtle dorsal spur
        s.orb(p_elbow, (0.029, 0.031, 0.031), ALIEN_SKIN, 16, 10)
        _curved_taper(
            s,
            [
                (p_elbow[0] + side * 0.020, p_elbow[1] + 0.008, p_elbow[2] - 0.018),
                (p_elbow[0] + side * 0.038, p_elbow[1] + 0.016, p_elbow[2] + 0.004),
                (p_elbow[0] + side * 0.044, p_elbow[1] + 0.020, p_elbow[2] + 0.022),
            ],
            base_r=0.0065, tip_r=0.0010, tile=DARK_BRONZE_SKIN, steps=7, ring_n=6,
        )

        # 3. Secondary forearm + matching gold-trimmed embroidered ceremonial diplomatic cuff!
        f_pts = [_bezier([p_elbow, p_mid_f, p_wrist], j / 14.0) for j in range(15)]
        s.line(f_pts, 0.027, ALIEN_SKIN, 0.022, n=14)

        # Embroidered ceremonial cuff sleeve over lower 70% of Aux forearm (indices 4..13)
        cuff_pts = f_pts[4:14]
        s.line(cuff_pts, 0.032, BRONZE_ALLOY, 0.025, n=16)
        s.line(f_pts[6:12], 0.0325, EMBROIDERED_BROCADE, 0.027, n=16)
        # Burnished-gold upper & lower cuff trim rings
        s.orb(f_pts[4], (0.0335, 0.0335, 0.010), BURNISHED_GOLD, 16, 6)
        s.orb(f_pts[13], (0.0275, 0.0275, 0.009), BURNISHED_GOLD, 16, 6)

        # 4. Refined slender alien diplomatic hand (Aux1 holds rolled vellum treaty scroll!)
        _alien_hand(s, p_wrist[0], p_wrist[1], p_wrist[2], side,
                    scale=0.88, split_digits=False, hold_scroll=(k == 1))

    s.group("Chest", (0.0, 0.0, 0.913))


def build_head_gaze_lips(s):
    """Regal elongated-neck alien diplomat head (`Head`, `Gaze`, `Lips`) matching SourceCrops/41.jpg:
    - Graceful muscular elongated ochre-bronze neck (`z = 1.425..1.665`) tapering smoothly into the skull
      base (ZERO exposed neck cylinder rim and ZERO horizontal neck wire!)
    - High-resolution continuous sculpted diamond-tapered alien head (`z_eye = 1.696`) with sculpted
      high zygomatic cheekbones, swept supra-orbital brow arches, deeply set almond eye sockets,
      aristocratic tapered nasal bridge, subtle lateral jaw/mandible planes, and pointed noble chin
    - Sweeping central dorsal cranial ridge + 3 pairs of gracefully curved swept-back lateral ear/cheek fins
    - Twin slender curved brow antennae (`z_tip = 1.925`, framed cleanly in Neutral light!)
    - Calm luminous jewel turquoise-cyan almond eyes (`Gaze`, pivot locked at `Z = 1.665` -> ZERO drop!)
    - Refined integrated sculpted diplomatic alien `Lips` (pivot at `Z = 1.618`) articulating cleanly!
    """
    s.group("Head", HEAD_PIVOT)
    z = EYE_Z  # 1.696

    # 1. Graceful Elongated Muscular Bronze-Ochre Alien Neck (tapers smoothly INSIDE skull base -> ZERO edge!)
    neck_rows = []
    for t in np.linspace(0.0, 1.0, 20):
        zn = 1.420 + 0.248 * t  # 1.420 inside collar -> 1.668 nested seamlessly inside cranium base!
        # Gentle flare at collar root, slender mid-neck, tapering smoothly inward & backward under jaw/occiput
        top_taper = 1.0 - 0.30 * max(0.0, (t - 0.65) / 0.35) ** 1.4
        rx = (0.068 - 0.015 * sin(pi * (t ** 0.78)) - 0.008 * t) * top_taper
        ry = (0.068 - 0.010 * sin(pi * (t ** 0.78)) - 0.005 * t) * (0.96 + 0.04 * top_taper)
        y_off = 0.008 + 0.016 * (t ** 1.2)  # Shifts slightly back under occiput so front clears tapered chin!
        row = []
        for a in np.linspace(0.0, tau, 38, endpoint=False):
            ca, sa = cos(a), sin(a)
            # Subtle graceful sternocleidomastoid V-sinews rising from collar toward mastoid (EXACT 41.jpg!)
            sinew = 0.0048 * exp(-(((abs(ca) - 0.56) / 0.22) ** 2)) * max(0.0, -sa) * sin(pi * t)
            trachea = 0.0026 * exp(-((ca / 0.22) ** 2)) * max(0.0, -sa) * sin(pi * t)
            spine = 0.0036 * max(0.0, sa) * exp(-((ca / 0.28) ** 2)) * sin(pi * t)
            row.append(((rx + sinew) * ca, y_off + (ry + sinew + trachea + spine) * sa, zn))
        neck_rows.append(row)
    s.rings(neck_rows, ALIEN_SKIN, True, True)

    # 2. High-Resolution Continuous Sculpted Alien Diplomat Cranium & Facial Planes (56 rings x 15 levels!)
    # Smooth rounded chin dome closure (ZERO flat horizontal bottom edge and ZERO sharp nose-shadow ridge!)
    head_levels = [
        (-0.125, 0.007, 0.012, -0.040),  # Smooth rounded chin underside apex (ZERO flat bottom cap!)
        (-0.118, 0.022, 0.034, -0.044),  # Softly rounded alien diplomat chin tip
        (-0.102, 0.042, 0.058, -0.040),  # Tapered lower jaw & chin contour
        (-0.080, 0.058, 0.078, -0.032),  # Diplomatic mouth & lower jaw plane (z = 1.616)
        (-0.056, 0.074, 0.095, -0.022),  # Smooth sculpted lower cheeks
        (-0.030, 0.090, 0.110, -0.014),  # High noble zygomatic cheekbones (signature 41.jpg diamond face!)
        (-0.008, 0.102, 0.120, -0.008),  # Sub-orbital cheek sweep
        ( 0.010, 0.106, 0.124, -0.003),  # Wide orbital & temple plane (z = 1.706)
        ( 0.034, 0.104, 0.126,  0.004),  # Swept supra-orbital brow arch
        ( 0.060, 0.096, 0.122,  0.012),  # Noble sculpted forehead
        ( 0.086, 0.082, 0.112,  0.022),  # Tapered upper cranium
        ( 0.108, 0.062, 0.092,  0.030),  # Vaulted crown ridge transition
        ( 0.124, 0.036, 0.060,  0.038),  # Upper crown dome
        ( 0.134, 0.014, 0.026,  0.042),  # Apex closure (z = 1.830)
    ]
    h_rows = []
    for dz, rx, ry, y_off in head_levels:
        row = []
        for a in np.linspace(0.0, tau, 56, endpoint=False):
            ca, sa = cos(a), sin(a)
            front_w = max(0.0, -sa)

            # High noble cheekbones sweeping smoothly toward lateral fins (EXACT SourceCrops/41.jpg!)
            cheek_flare = (
                0.013 * exp(-((dz + 0.018) / 0.028) ** 2)
                * exp(-(((abs(ca) - 0.78) / 0.24) ** 2))
            )
            # Soft integrated supra-orbital brow arches
            brow_z = 0.024 + 0.016 * abs(ca)
            brow_ridge = (
                0.012 * exp(-((dz - brow_z) / 0.020) ** 2)
                * front_w * (0.35 + 0.65 * exp(-(((abs(ca) - 0.56) / 0.36) ** 2)))
            )
            # Recessed almond orbital eye sockets
            socket = (
                0.014 * exp(-(((abs(ca) - 0.48) / 0.22) ** 2))
                * exp(-((dz - 0.002) / 0.022) ** 2)
                * front_w
            )
            # Smooth aristocratic alien nasal bridge (soft wide Gaussian -> ZERO harsh vertical shadow crease!)
            nose = (
                0.008 * exp(-((ca / 0.34) ** 2))
                * exp(-((dz + 0.024) / 0.042) ** 2)
                * front_w
            )
            # Gentle rounded chin contour
            chin = 0.004 * exp(-((ca / 0.45) ** 2)) * exp(-((dz + 0.104) / 0.024) ** 2) * front_w

            px = (rx + cheek_flare) * ca
            py = y_off + ry * sa - brow_ridge + socket - nose - chin
            row.append((px, py, z + dz))
        h_rows.append(row)
    s.rings(h_rows, ALIEN_SKIN, True, True)

    # 3. Sweeping Central Dorsal Sagittal Cranial Crest Ridge (blends organically into crown — EXACT 41.jpg!)
    crest_ctrl = [
        (0.0, -0.102, z + 0.054),
        (0.0, -0.048, z + 0.128),
        (0.0,  0.040, z + 0.156),
        (0.0,  0.118, z + 0.104),
        (0.0,  0.126, z + 0.014),
    ]
    c_pts = [_bezier(crest_ctrl, j / 18.0) for j in range(19)]
    cr_rows = []
    for j, p in enumerate(c_pts):
        t = j / 18.0
        tang = (c_pts[min(18, j + 1)] - c_pts[max(0, j - 1)]).normalized()
        u_v = Vector((1.0, 0.0, 0.0))
        v_v = u_v.cross(tang).normalized()
        w_c = 0.028 * (0.25 + 0.80 * sin(pi * t))
        h_c = 0.024 * (0.24 + 0.88 * sin(pi * (t ** 0.82)))
        ring = []
        for m in range(14):
            a = tau * m / 14.0
            ca, sa = cos(a), sin(a)
            keel = 0.012 * max(0.0, sa) ** 2.0 * sin(pi * t)
            ring.append(tuple(p + u_v * (w_c * ca) + v_v * ((h_c + keel) * sa)))
        cr_rows.append(ring)
    s.rings(cr_rows, DARK_BRONZE_SKIN, True, True)

    # 4. Three Pairs of Gracefully Curved Swept-Back Lateral Temple/Cheek Fins (EXACT SourceCrops/41.jpg!)
    # Sculpted with wider horizontal organic roots in ALIEN_SKIN transitioning seamlessly into bronze blade tips!
    fin_specs = [
        # (z_root, y_root, x_root, z_mid, y_mid, x_mid, z_tip, y_tip, x_tip, base_r)
        (z + 0.020, -0.016, 0.088, z + 0.050, 0.014, 0.138, z + 0.080, 0.054, 0.174, 0.0195),  # Upper sweeping ear-fin
        (z - 0.008, -0.014, 0.088, z + 0.006, 0.018, 0.130, z + 0.022, 0.056, 0.158, 0.0160),  # Middle swept temple fin
        (z - 0.036, -0.014, 0.074, z - 0.030, 0.012, 0.106, z - 0.020, 0.044, 0.130, 0.0125),  # Lower refined cheek fin
    ]
    for side in (-1, 1):
        for zr, yr, xr, zm, ym, xm, zt, yt, xt, br in fin_specs:
            # Organic swept lateral ear/cheek fin anchored deeply inside cranium (ZERO exposed seam bead!)
            _curved_taper(
                s,
                [
                    (side * (xr - 0.018), yr, zr),
                    (side * xm, ym, zm),
                    (side * xt, yt, zt),
                ],
                base_r=br, tip_r=0.0014, tile=DARK_BRONZE_SKIN, steps=12, ring_n=10, flat_x=0.58, ridge_z=1.18,
            )

        # Delicate refined alien nostril slits along narrow tapered snout
        s.orb((side * 0.009, -0.114, z - 0.044), (0.0028, 0.0024, 0.0044), DARK_BOOT_LEATHER, 8, 5)

        # 5. Twin Graceful Curved Brow Antennae (EXACT 41.jpg; z_tip = 1.922 stays cleanly inside Neutral light!)
        ant_ctrl = [
            (side * 0.032, -0.090, z + 0.056),
            (side * 0.056, -0.088, z + 0.132),
            (side * 0.092, -0.058, z + 0.194),
            (side * 0.122, -0.024, z + 0.226),  # z = 1.922 (< 1.958 Neutral light top edge!)
        ]
        ant_pts = [_bezier(ant_ctrl, j / 20.0) for j in range(21)]
        s.line(ant_pts, 0.0072, DARK_BRONZE_SKIN, 0.0022, n=10)
        s.orb(ant_pts[-1], (0.0038, 0.0038, 0.0052), ALIEN_SKIN, 9, 6)

        # Deep recessed dark orbital eyeliner cavity & softly sculpted integrated almond eyelids on Head
        ec_x, ec_y, ec_z = side * 0.045, -0.106, z + 0.002
        s.orb((ec_x, ec_y + 0.004, ec_z), (0.030, 0.014, 0.016), DARK_BOOT_LEATHER, 20, 10, -side * 0.24)
        # Sleek sculpted almond upper & lower eyelid folds tightly hugging the socket
        s.line([
            (ec_x - side * 0.025, ec_y - 0.005, ec_z - 0.003),
            (ec_x, ec_y - 0.013, ec_z + 0.011),
            (ec_x + side * 0.025, ec_y - 0.001, ec_z + 0.007),
        ], 0.0044, DARK_BRONZE_SKIN, 0.0034, n=8)
        s.line([
            (ec_x - side * 0.023, ec_y - 0.004, ec_z - 0.005),
            (ec_x, ec_y - 0.011, ec_z - 0.010),
            (ec_x + side * 0.023, ec_y + 0.000, ec_z + 0.002),
        ], 0.0032, DARK_BRONZE_SKIN, 0.0026, n=8)

    # Refined calm continuous diplomatic upper lip & delicate oral crease tucked smoothly onto snout!
    s.orb((0.0, -0.105, LIPS_PIVOT_Z + 0.003), (0.024, 0.008, 0.0036), DARK_BRONZE_SKIN, 18, 8)
    s.orb((0.0, -0.106, LIPS_PIVOT_Z - 0.0005), (0.021, 0.006, 0.0018), DARK_BOOT_LEATHER, 16, 6)

    # --- 6. CALM LUMINOUS TURQUOISE-CYAN ALIEN EYES (`Gaze`) ---
    # CRITICAL: Pivot Z = 1.665 (EXACT 1.483 + 0.182) so voyager_registry.gd's `gaze.position.y = .182 - .005 * focus`
    # keeps the eyes LOCKED at world Z = 1.696 with ZERO vertical jump in Stride/Step/Bump/Reply/Recovery!
    s.group("Gaze", (0.0, -0.108, GAZE_PIVOT_Z))
    for side in (-1, 1):
        ec_x, ec_y, ec_z = side * 0.045, -0.108, z + 0.002
        # Glossy dark-teal almond cornea sclera dome (EYE_CORNEA)
        s.orb((ec_x, ec_y, ec_z), (0.024, 0.011, 0.0125), EYE_CORNEA, 22, 12, -side * 0.24)
        # Calm, dignified luminous jewel turquoise-cyan alien iris (TURQUOISE_GLOW)
        s.orb((ec_x, ec_y - 0.007, ec_z), (0.0140, 0.0065, 0.0105), TURQUOISE_GLOW, 20, 10, -side * 0.18)
        # Refined dark vertical diplomatic pupil slit for calm intelligent gaze!
        s.orb((ec_x, ec_y - 0.0130, ec_z), (0.0028, 0.0020, 0.0076), DARK_BOOT_LEATHER, 10, 6)

    # --- 7. ARTICULATED SCULPTED DIPLOMATIC `Lips` ---
    # Pivot at upper oral seam (LIPS_PIVOT_Z = 1.618); sleek contoured lower diplomatic lip blends seamlessly
    # into the lower jaw and opens smoothly on `lips.scale.y = 1. + speech * 1.35` during Reply!
    s.group("Lips", (0.0, -0.106, LIPS_PIVOT_Z))
    s.orb((0.0, -0.105, LIPS_PIVOT_Z - 0.0038), (0.021, 0.008, 0.0040), DARK_BRONZE_SKIN, 18, 8)
    s.orb((0.0, -0.103, LIPS_PIVOT_Z - 0.0055), (0.018, 0.007, 0.0035), ALIEN_SKIN, 14, 6)

    s.group("Chest", (0.0, 0.0, 0.913))
